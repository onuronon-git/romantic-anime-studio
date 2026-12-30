"""Runs inside Colab. Trains small layers of Maya 2 Native on the clips of one voice (work/clips), keeps the state that is best on lines it has never seen, and writes work/trained: adapter.safetensors, voice samples, train.json."""
import json, math, os, random, sys, time
import numpy as np, soundfile as sf, torch
import torch.nn.functional as F
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lora
from maya3 import hub
from maya3.api import Ecapa
from tts.data.packing_v2 import PackerV2, collate_v2
from tts.model.load_s3 import load_model_for_eval
from tts.tokens import AEOS_CLASS, AEOS_LOSS_WEIGHT, N_CODES
W = os.environ.get('SPEAK_WORK', '/content/work'); C = dict(rank=16, lr=2e-4, epochs=14, patience=3, rows=4, join=2, warm=15, seed=7, depth_part=.5); C.update(json.loads(os.environ.get('SPEAK_TRAIN', '{}')))
DEV = 'cuda' if torch.cuda.is_available() else 'cpu'


def material():
    """Every clip as sound codes and voice print."""
    from transformers import MimiModel
    P = hub.resolve(os.environ.get('SPEAK_MODEL', 'maya-research/maya2-native')); mimi = MimiModel.from_pretrained(P['mimi_dir']).to(DEV).eval(); ec = Ecapa(P['ecapa_dir'], DEV); M = json.load(open(f'{W}/clips/meta.json', encoding='utf-8'))
    for m in M:
        x, sr = sf.read(f"{W}/clips/{m['file']}", dtype='float32'); assert sr == 24000
        with torch.inference_mode(): m['codes'] = mimi.encode(torch.as_tensor(x, device=DEV)[None, None], num_quantizers=32).audio_codes[0].cpu().numpy().astype(np.int64)
        m['print'] = np.asarray(ec(x), np.float32)
    return P, M
def split(M, rng):
    """About one clip in ten is never trained: one of every feeling and language where there are enough. A repeat of the same words is not trained either, or the test would be too easy."""
    meet = lambda i, j: M[i]['lang'] == M[j]['lang'] and M[i]['words'][0] < M[j]['words'][1] and M[j]['words'][0] < M[i]['words'][1]
    near = [[j for j in range(len(M)) if j != i and meet(i, j)] for i in range(len(M))]; G = {}
    for i, m in enumerate(M): G.setdefault((m['lang'], m['feeling']), []).append(i)
    test, gone = [], set()
    def take(g, n, most):
        for i in g:
            if n < 1 or len(gone | {i, *near[i]}) > most: break
            if i not in gone: test.append(i); gone.update({i, *near[i]}); n -= 1
    for k in sorted(G): rng.shuffle(G[k]); G[k].sort(key=lambda i: len(near[i]) + 2 * (M[i]['seconds'] < 2))
    for k in sorted(G):
        if len(G[k]) >= 4: take(G[k], max(1, len(G[k]) // 10), len(M) // 6)
    for k in sorted(G, key=lambda k: -len(G[k])): take(G[k], min(3, len(M) // 4) - len(test), len(M) // 4)      # a short recording: three test clips where possible
    if not test: test = [len(M) - 1]; gone = {len(M) - 1}
    return [i for i in range(len(M)) if i not in gone], sorted(test)
def cut(m):
    said = f"[{m['feeling']}] {m['text']}" if m['feeling'] else m['text']
    return dict(text_final=said, lang_final=m['lang'], codes=m['codes'], row=0, speaker_key='voice')
def example(packer, M, i, pool, rng):
    """The same form that the finished engine uses: a sample of the voice in front (nearest feeling), then the line; sometimes only the voice print."""
    m = M[i]; near = [j for j in pool if j != i and M[j]['lang'] == m['lang'] and M[j]['feeling'] == m['feeling']]; same = [j for j in pool if j != i and M[j]['lang'] == m['lang']]
    R = near if near and rng.random() < .7 else same
    if not R or rng.random() < .3: j = rng.choice(R or [i]); refs, mode = dict(cuts=[], embs=M[j]['print'][None], rows=[]), 'spk_only'
    else: j = rng.choice(R); refs, mode = dict(cuts=[cut(M[j])], embs=M[j]['print'][None], rows=[0]), 'icl_spk'
    e = packer.build([cut(m)], refs, mode); e['loss_mask'][:e['target_start']] = False; return e
def loss(model, batch, gen=None):
    batch = {k: v.to(DEV) if torch.is_tensor(v) else v for k, v in batch.items()}; batch['compute_text_logits'] = False
    with torch.autocast(DEV, dtype=torch.bfloat16): o = model(batch, sel_generator=gen)
    w = torch.ones(N_CODES + 1, device=DEV); w[AEOS_CLASS] = AEOS_LOSS_WEIGHT; first = F.cross_entropy(o['cb0_logits'].float(), o['cb0_targets'], weight=w)
    return first, torch.stack([F.cross_entropy(l.float(), o['depth_targets'][:, k]) for k, l in enumerate(o['depth_logits'])]).mean()


def main():
    t0 = time.time(); rng = random.Random(C['seed']); torch.manual_seed(C['seed']); P, M = material(); A, B = split(M, rng); print(f'{len(M)} clips, {sum(m["seconds"] for m in M) / 60:.1f} minutes; {len(A)} for training, {len(B)} kept apart as a test, {len(M) - len(A) - len(B)} repeats of the test left out', flush=True)
    minutes = sum(m['seconds'] for m in M) / 60; short = len({i for m in M for i in m['lines']}) < 60 or minutes < 6
    if short: C.update(dict(rank=8, lr=1e-4, epochs=20, patience=4), **json.loads(os.environ.get('SPEAK_TRAIN', '{}')))      # little material: smaller layers and slower steps, so that the voice does not learn the few lines by heart
    if len(M) < 25 or minutes < 2: print('Short recording: the samples are used without training.', flush=True); samples(M, A if len(A) > 2 else list(range(len(M)))); done(M, B, dict(epoch=0), []); return
    model, _ = load_model_for_eval(P['ckpt'], device=DEV, dtype=torch.bfloat16, cfg={'model': {'backbone': P['backbone_dir'], 'attn': 'sdpa'}}, config=os.environ.get('SPEAK_CONFIG') or os.path.join(os.path.dirname(os.path.abspath(hub.__file__)), '..', 'configs', 's3_fresh_v1.yaml'), require_anchor=True, verbose=False)
    model.depth.float(); packer = PackerV2(model.backbone.tokenizer, model.backbone.token_ids, max_tokens=4096); L = lora.put(model, C['rank'], C['rank']); T = [p for m in L.values() for p in (m.a, m.b)]; print(f'{sum(p.numel() for p in T) / 1e6:.1f} million new weights', flush=True)
    if model.speaker_anchor is not None: model.speaker_anchor.dropout_p = 0.
    opt = torch.optim.AdamW(T, lr=C['lr'], weight_decay=.01, betas=(.9, .98)); per = math.ceil(len(A) / (C['rows'] * C['join'])); total = per * C['epochs']; warm = min(C['warm'], 2 * per)
    lr = torch.optim.lr_scheduler.LambdaLR(opt, lambda n: min(1, (n + 1) / warm) * (.1 + .45 * (1 + math.cos(math.pi * min(1, n / total))))); fix = random.Random(1); exam = [example(packer, M, i, A, fix) for i in B]; q32 = dict(q_choices=(32,))
    def test():
        model.eval(); model.amortize_frac = 1.; S = []
        with torch.no_grad():
            for i in range(0, len(exam), 4): S.append([float(v) for v in loss(model, collate_v2(exam[i:i + 4], **q32))])
        return np.mean(S, 0)
    os.makedirs(f'{W}/trained/voice', exist_ok=True); a, b = test(); H = [dict(epoch=0, test=round(a + b, 4), first=round(a, 4), rest=round(b, 4))]; best, wait = a + b, 0; step = 0; print(f'before: {a + b:.3f} on the test lines', flush=True)
    if not np.isfinite(best): raise SystemExit('The model gives no usable numbers on these clips.')
    lora.write(f'{W}/trained/adapter.safetensors', L, dict(epoch=0))
    for ep in range(1, C['epochs'] + 1):
        model.train(); model.amortize_frac = C['depth_part']; O = A[:]; rng.shuffle(O); G = [O[i:i + C['rows']] for i in range(0, len(O), C['rows'])]; run = []
        for g in range(0, len(G), C['join']):
            K = G[g:g + C['join']]
            for k in K: x, y = loss(model, collate_v2([example(packer, M, i, A, rng) for i in k], **q32)); ((x + y) / len(K)).backward(); run.append(float((x + y).detach()))
            n = torch.nn.utils.clip_grad_norm_(T, 1.)
            if torch.isfinite(n): opt.step()
            opt.zero_grad(set_to_none=True); lr.step(); step += 1
        a, b = test(); H.append(dict(epoch=ep, train=round(float(np.mean(run)), 4), test=round(a + b, 4), first=round(a, 4), rest=round(b, 4), minutes=round((time.time() - t0) / 60, 1))); good = a + b < best - .002; print(f'round {ep}: training {np.mean(run):.3f}, test {a + b:.3f}{"  <- best" if good else ""}', flush=True)
        if good: best, wait = a + b, 0; lora.write(f'{W}/trained/adapter.safetensors', L, dict(epoch=ep))
        else:
            wait += 1
            if wait >= C['patience']: print('It no longer gets better: finished.', flush=True); break
    keep = max((h for h in H), key=lambda h: -h['test'])
    samples(M, A); done(M, B, keep, H); print(f"Best state: round {keep['epoch']}. {(time.time() - t0) / 60:.0f} minutes.", flush=True)


def samples(M, A):
    # One good clip of every feeling becomes the sample that stands in front of a line
    os.makedirs(f'{W}/trained/voice', exist_ok=True); mid = {l: np.mean([m['print'] for m in M if m['lang'] == l], 0) for l in {m['lang'] for m in M}}
    for k in sorted({(m['lang'], m['feeling'] or 'plain') for m in M}):
        Q = [M[i] for i in A if (M[i]['lang'], M[i]['feeling'] or 'plain') == k]
        if not Q: continue
        m = max(Q, key=lambda m: m['match'] + float(m['print'] @ mid[k[0]]) - .08 * max(0, 4 - m['seconds']) - .08 * max(0, m['seconds'] - 10)); x, sr = sf.read(f"{W}/clips/{m['file']}", dtype='float32'); sf.write(f'{W}/trained/voice/{k[0]}_{k[1]}.wav', x, sr, subtype='PCM_16'); open(f'{W}/trained/voice/{k[0]}_{k[1]}.txt', 'w', encoding='utf-8').write(m['text'])
def done(M, B, keep, H):
    json.dump(dict(setting=C, clips=len(M), minutes=round(sum(m['seconds'] for m in M) / 60, 1), best=keep, history=H, test=[dict(lang=M[i]['lang'], feeling=M[i]['feeling'], text=M[i]['text'], file=M[i]['file']) for i in B]), open(f'{W}/trained/train.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if __name__ == '__main__': main()
