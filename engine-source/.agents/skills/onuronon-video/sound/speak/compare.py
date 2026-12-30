"""Runs inside Colab after train.py: speaks the lines that were kept apart with the voice before and after the training, measures them against the real recordings and chooses. Writes work/compare (sounds, list.json) and work/voice (what is saved)."""
import json, os, shutil, sys, subprocess
import numpy as np, soundfile as sf
W = os.environ.get('SPEAK_WORK', '/content/work'); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); T, OUT = f'{W}/trained', f'{W}/compare'
WAYS = {'before': 0., 'half': .6, 'full': 1.}


def speak(way):
    """One way in its own process, so the graphics card is empty again afterwards."""
    import lora, hear, takes
    from choose import choose
    from maya3 import Maya3TTS, hub
    from concurrent.futures import ThreadPoolExecutor
    M = 'maya-research/maya2-native'; d = os.environ.get('SPEAK_TRAINED', '/content/model_trained')
    if WAYS[way]: M = lora.merge(hub.resolve(M)['ckpt'], f'{T}/adapter.safetensors', d, WAYS[way])
    tts = Maya3TTS.from_pretrained(M, max_seats=4); have = sorted(n[:-4] for n in os.listdir(f'{T}/voice') if n.endswith('.wav')); ears = os.environ.get('SPEAK_EARS', '/content/ears')
    for n in have: tts.register_voice('own_' + n, ref_audio=f'{T}/voice/{n}.wav', ref_text=open(f'{T}/voice/{n}.txt', encoding='utf-8').read(), lang=n[:2])
    face = lambda x: tts.engine.call(lambda: tts._embed(np.asarray(x, np.float32))); Q = json.load(open(f'{T}/train.json', encoding='utf-8'))['test']; os.makedirs(OUT, exist_ok=True)
    def one(job):
        i, k = job; q = Q[i]; said = f"[{q['feeling']}] {q['text']}" if q['feeling'] else q['text']
        try:
            x, _ = tts.generate(said, lang=q['lang'], voice='own_' + choose(have, q['lang'], q['feeling']), normalize=True, seed=100 * k + i, return_info=True); x = np.asarray(x, np.float32); f = f'{i:02d}_{way}_{k}.flac'; sf.write(f'{OUT}/{f}', x, 24000); return dict(line=i, way=way, take=k, file=f, x=x)
        except Exception as e: return dict(line=i, way=way, take=k, error=f'{type(e).__name__}: {e}'[:200])
    with ThreadPoolExecutor(4) as p: R = list(p.map(one, [(i, k) for i in range(len(Q)) for k in (1, 2)]))
    listen = {l: takes.whisper(ears) if l == 'en' else hear.ear(ears) for l in {q['lang'] for q in Q}}      # the small recogniser writes English in other letters at times
    for r in R:
        if 'x' not in r: continue
        x = r.pop('x'); q = Q[r['line']]; real, _ = sf.read(f"{W}/clips/{q['file']}", dtype='float32'); y = np.interp(np.arange(0, len(x), 1.5), np.arange(len(x)), x).astype(np.float32)
        r.update(like=round(float(np.dot(face(x), face(real))), 3), words=round(hear.alike(takes.flat(listen[q['lang']](y), q['lang']), takes.flat(q['text'], q['lang'])), 3), melody=hear.melody(x), real_melody=hear.melody(real), pace=round(len(x) / max(1, len(real)), 2))
    tts.close(); json.dump(R, open(f'{OUT}/{way}.json', 'w', encoding='utf-8'), ensure_ascii=False)


def decide(R):
    """Clear words come first; then likeness, then a melody and a speed near the real recording. The trained voice must be better, not only different."""
    S = {}
    for w in WAYS:
        A = [r for r in R if r['way'] == w]; G = [r for r in A if 'like' in r]
        if not G: continue
        d = [abs(r['melody'] - r['real_melody']) for r in G if r['melody'] is not None and r['real_melody'] is not None]
        S[w] = dict(like=round(float(np.mean([r['like'] for r in G])), 3), words=round(float(np.mean([r['words'] for r in G])), 3), melody_off=round(float(np.mean(d)), 2) if d else None, pace_off=round(float(np.mean([abs(np.log(max(.05, r['pace']))) for r in G])), 3), failed=len(A) - len(G))
        S[w]['score'] = round(S[w]['like'] + S[w]['words'] - .05 * (S[w]['melody_off'] or 0) - .2 * S[w]['pace_off'] - S[w]['failed'] / len(A), 3)
    b = S.get('before'); ok = [w for w in S if w != 'before' and (not b or S[w]['words'] >= b['words'] - .03)]
    top = max(ok, key=lambda w: S[w]['score']) if ok else 'before'
    return (top if top != 'before' and (not b or S[top]['score'] > b['score'] + .01) else 'before'), S
def use(way):
    """Puts the chosen way into work/voice."""
    V = f'{W}/voice'; os.makedirs(V, exist_ok=True)
    for n in os.listdir(V): os.remove(f'{V}/{n}')
    for n in os.listdir(f'{T}/voice'): shutil.copy(f'{T}/voice/{n}', V)
    J = json.load(open(f'{T}/train.json', encoding='utf-8')); L = json.load(open(f'{OUT}/list.json', encoding='utf-8')); J.update(way=way, strength=WAYS[way], compared=L['summary'])
    if WAYS[way]: shutil.copy(f'{T}/adapter.safetensors', f'{V}/trained.safetensors')
    json.dump(J, open(f'{V}/train.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
if __name__ == '__main__':
    if sys.argv[1:2] == ['speak']: speak(sys.argv[2])
    elif sys.argv[1:2] == ['use']: use(sys.argv[2])
    else:
        shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT); R = []
        ways = list(WAYS) if json.load(open(f'{T}/train.json', encoding='utf-8'))['best']['epoch'] else ['before']      # nothing was trained, or no round was better
        for w in ways:
            print(f'Speaking the test lines: {w}', flush=True); subprocess.run([sys.executable, os.path.abspath(__file__), 'speak', w], check=True); R += json.load(open(f'{OUT}/{w}.json', encoding='utf-8'))
        top, S = decide(R); json.dump(dict(chosen=top, summary=S, takes=R), open(f'{OUT}/list.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1); use(top); print('Chosen:', top, json.dumps(S), flush=True)
