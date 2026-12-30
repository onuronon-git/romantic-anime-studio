"""Used by speak.py check: long recordings of the reading script become clips for the training, with a list of lines to read again."""
import json, os, re, sys, wave, zipfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hear
SR = 24000; dB = lambda v: 20 * np.log10(v + 1e-9)
GOOD, WEAK = .72, .55


def tongues(S, said, P, end):
    """Which language is spoken when: [(begin, end)] for every language, from the pieces that are clearly found in the script; pieces between them follow their neighbour."""
    V = []
    for (a, b), t in zip(P, said):
        f = {l: s.find(t) for l, s in S.items()}; f = {l: v[2] for l, v in f.items() if v}
        if f and max(f.values()) > .6: V.append((a, max(f, key=f.get)))
    T = {}
    for k, (a, l) in enumerate(V): T.setdefault(l, []).append((0 if not k else a, end if k + 1 == len(V) else V[k + 1][0]))
    return T
def check(files, L, out, ears, clean=True):
    """L: the script (speak.script). Writes out/clips, report.md, training.zip; returns the report."""
    import polish, takes
    listen = hear.ear(ears); english = None; K, weak, F = [], {}, []; texts = [q['text'] for q in L]; S = {l: takes.Script(L, l) for l in ('bn', 'en')}
    def cutting(z, i):
        e = hear.level(z, 480); r = np.sqrt((e[e > e.max() * .15] ** 2).mean()); want = -29 if L[i]['feeling'].startswith('whisper') else -21; return z * min(10 ** ((want - dB(r)) / 20), .9 / np.abs(z).max())
    for n, f in enumerate(files):
        x = hear.decode(f, SR); y = hear.decode(f, 16000); P, floor, loud = hear.pieces(x, SR); name = os.path.basename(f); print(f'{name}: {len(x) / SR / 60:.1f} minutes', flush=True)
        F.append(dict(file=name, minutes=round(len(x) / SR / 60, 1), lines=0, speech=round(float(dB(loud)), 1), noise=round(float(dB(floor)), 1), room=round(float(dB(loud) - dB(floor)), 1), broken=round(float((np.abs(x) > .985).mean() * 1e4), 1)))
        said = [listen(y[int(max(0, a - .1) * 16000):int((b + .15) * 16000)]) for a, b in P]; T = tongues(S, said, P, len(x) / SR); nice = polish.polish(x, SR)[0] if clean else x; got = set()
        def keep(o, z, placed=False):
            a, b = o['a'], o['b']; K.append(dict(o, file=n, wave=cutting(z, o['line']), place=placed, sharp=bool((np.abs(x[int(a * SR):int(b * SR)]) > .985).sum() > 8))); got.update(o['lines'])
        for l, spans in T.items():
            if l == 'en' and english is None: english = takes.whisper(ears)
            C, W, _ = takes.collect(x, y, L, english if l == 'en' else listen, l, spans=spans); weak.update({i: w for i, w in W.items()})
            for o in C: keep(o, takes.sound(nice, o))
        # whispers, and Bengali lines that were not found in parts: the whole line at once
        hit = hear.match(said, texts); own = [i for i, q in enumerate(L) if q['lang'] in T]; hush = [L[i]['feeling'].startswith('whisper') for i in own]
        placed = {own[k]: (*v, GOOD) for k, v in hear.by_place({own.index(i): h for i, h in hit.items() if i in own}, P, [texts[i] for i in own], hush).items()}; hit.update(placed)
        for i, (a, b, s) in hit.items():
            if i in got or i not in own or not (L[i]['lang'] == 'bn' or L[i]['feeling'].startswith('whisper')): continue
            if s < GOOD: weak.setdefault(i, ' '.join(said[a:b + 1])) if s > WEAK else None; continue
            o = dict(a=P[a][0], b=P[b][1], parts=P[a:b + 1], line=i, lines={i}, feeling=L[i]['feeling'], text=texts[i], match=s, words=S[L[i]['lang']].span(i)); keep(o, takes.sound(nice, o), i in placed)
        F[-1]['lines'] = len(got)
    os.makedirs(os.path.join(out, 'clips'), exist_ok=True); meta = []; count = {}; same = {}; broken = {}
    for o in sorted(K, key=lambda o: (o['line'], -o['file'], -o['match'])):      # a newer file comes first
        z = o['wave']; q = L[o['line']]; k = (q['lang'], tuple(o['words'])); sec = len(z) / SR
        if o['sharp']: broken[o['line']] = 1; continue
        if not 1 < sec < 24 or same.get(k, 0) >= 3: continue
        same[k] = same.get(k, 0) + 1; c = count[o['line']] = count.get(o['line'], 0) + 1; n = f"{o['line'] + 1:03d}_{q['lang']}_{q['feeling'] or 'plain'}{'' if c == 1 else f'_{c}'}.wav"; speak = sum(b - a for a, b in o['parts'])
        with wave.open(os.path.join(out, 'clips', n), 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(z, -1, 1) * 32767).astype('<i2').tobytes())
        meta.append(dict(file=n, text=o['text'], lang=q['lang'], feeling=q['feeling'], seconds=round(sec, 2), match=round(o['match'], 3), by_place=o['place'], lines=sorted(i + 1 for i in o['lines']), words=[int(v) for v in o['words']], source=F[o['file']]['file'], at=round(float(o['a']), 2), pace=round(len(o['text'].split()) / speak * 60), melody=hear.melody(z)))
    found = {i for m in meta for i in m['lines']}
    told = {m['lang'] for m in meta} or {'bn', 'en'}      # a language that was not recorded at all is one remark, not a long list
    again = [(i + 1, L[i], 'too loud, the sound is broken' if i in broken else 'unclear, or other words') for i in sorted({*(i for i in weak if {i, i + 2} & found), *broken}) if i + 1 not in found]      # an unclear piece counts only beside lines that were read
    mins = {l: sum(m['seconds'] for m in meta if m['lang'] == l) / 60 for l in ('bn', 'en')}; tips = [f'No {n} line was found. A film in {n} then has the accent of the other language.' for l, n in (('bn', 'Bengali'), ('en', 'English')) if l not in told]
    for f in F:
        if f['room'] < 35: tips.append(f"{f['file']}: the room is noisy ({f['room']} dB between voice and silence, 45 or more is good). Fan, computer, street or echo?")
        if f['broken'] > .5: tips.append(f"{f['file']}: the voice was too loud for the microphone in places. Lower the level a little.")
        if f['speech'] < -45: tips.append(f"{f['file']}: very quiet recording. Raise the level or go closer.")
    D = {}      # delivery: how the main voice and the lively lines were spoken
    for l, name in (('bn', 'Bengali'), ('en', 'English')):
        for kind, T in (('main voice', ('', 'calm', 'serious')), ('lively lines', ('curious', 'amazed', 'excited', 'happy'))):
            A = [m for m in meta if m['lang'] == l and m['feeling'] in T]; mel = [m['melody'] for m in A if m['melody'] is not None]
            if len(A) >= 5 and mel: D[f'{name}, {kind}'] = dict(words_a_minute=int(np.median([m['pace'] for m in A])), melody=round(float(np.median(mel)), 1))
    for k, v in D.items():
        if v['melody'] < (2.2 if 'main' in k else 2.8): tips.append(f"{k}: the voice stays on nearly one note ({v['melody']} semitones). The trained voice will be as flat as this. Tell it to a friend instead of reading it, and let the important word jump up.")
        if k == 'English, main voice' and v['words_a_minute'] < 135: tips.append(f"{k}: slow, like reading aloud ({v['words_a_minute']} words a minute). Relaxed talking is about 150 to 180.")
    if any(m['by_place'] for m in meta): tips.append(f"Whispered lines taken by their place in the recording, please listen to them: {', '.join(str(int(m['file'][:3])) for m in meta if m['by_place'])}.")
    R = dict(delivery=D, lines=len(L), found=len(found), clips=len(meta), minutes={k: round(v, 1) for k, v in mins.items()}, files=F, tips=tips, again=[a[0] for a in again], level=('full' if len(found) >= 60 and sum(mins.values()) >= 6 else 'light' if len(meta) >= 25 and sum(mins.values()) >= 2 else 'quick' if len(meta) >= 3 else 'none'), not_read=len(L) - len(found | {a[0] for a in again}))
    with open(os.path.join(out, 'report.md'), 'w', encoding='utf8') as f:
        f.write(f"# Check of the recordings\n\n{len(meta)} good clips from {len(found)} of {len(L)} lines: {mins['bn']:.1f} minutes Bengali, {mins['en']:.1f} minutes English. Repeated and half sentences were cut out; good repeats are kept as more takes. {R['not_read']} lines were not in the recording; that is allowed, you may read any part.\n\n" + ''.join(f'- {t}\n' for t in tips) + ('\n## Delivery\n\n| | Words a minute | Melody in semitones |\n|---|---|---|\n' + ''.join(f"| {k} | {v['words_a_minute']} | {v['melody']} |\n" for k, v in D.items()) if D else '') + '\n## Unclear lines\n\n' + ('Nothing.\n' if not again else 'These lines were read, but cannot be used well. Read them again in one new file only if you like.\n\n| Line | Feeling | Text | Why |\n|---|---|---|---|\n') + ''.join(f"| {n} | {q['feeling']} | {q['text']} | {w} |\n" for n, q, w in again))
    with open(os.path.join(out, 'clips', 'meta.json'), 'w', encoding='utf8') as f: json.dump(meta, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'report.json'), 'w', encoding='utf8') as f: json.dump(dict(R, unclear={i + 1: w for i, w in sorted(weak.items()) if i + 1 not in found}), f, ensure_ascii=False, indent=1)
    with zipfile.ZipFile(os.path.join(out, 'training.zip'), 'w', zipfile.ZIP_DEFLATED) as z:       # the page takes this file too, then nothing is checked twice
        for n in ['meta.json'] + [m['file'] for m in meta]: z.write(os.path.join(out, 'clips', n), 'clips/' + n)
        for n in ('report.md', 'report.json'): z.write(os.path.join(out, n), n)
    return R


def sounds(folder, tmp):
    """The recordings in a folder, oldest name first; zips are opened, only sound files are taken out of them. A training.zip of an earlier check is not a recording."""
    KINDS = ('.wav', '.mp3', '.m4a', '.flac', '.aac', '.ogg', '.opus', '.wma', '.aif', '.aiff', '.mp4', '.webm'); F = []
    for n in sorted(os.listdir(folder)):
        p = os.path.join(folder, n)
        if n.lower().endswith(KINDS): F.append(p)
        elif n.lower().endswith('.zip') and n != 'training.zip':
            with zipfile.ZipFile(p) as z:
                for i in sorted(z.infolist(), key=lambda i: i.filename):
                    b = os.path.basename(i.filename)
                    if not b.lower().endswith(KINDS) or b.startswith('._'): continue
                    q = os.path.join(tmp, f'{len(F):03d}_{b}'); F.append(q)
                    with z.open(i) as s, open(q, 'wb') as o:
                        while (c := s.read(1 << 22)): o.write(c)
    return F
def ready(path, out):
    """Takes the clips of an earlier check from training.zip; only names that this program writes are unpacked."""
    with zipfile.ZipFile(path) as z:
        N = [n for n in z.namelist() if re.fullmatch(r'clips/(\d{3}_[a-z]{2}_[a-z]+(_\d+)?\.wav|meta\.json)|report\.(md|json)', n)]
        if not {'clips/meta.json', 'report.md', 'report.json'} <= set(N): raise SystemExit('This training.zip was not made by the check.')
        os.makedirs(os.path.join(out, 'clips'), exist_ok=True)
        for n in N:
            with open(os.path.join(out, n), 'wb') as f: f.write(z.read(n))
def folder(src, L, out, ears):
    import shutil, tempfile
    with tempfile.TemporaryDirectory() as T:
        F = sounds(src, T); z = os.path.join(src, 'training.zip')
        if not F and os.path.exists(z):
            for n in ('clips', 'trained'): shutil.rmtree(os.path.join(out, n), ignore_errors=True)
            return ready(z, out)
        if not F: raise SystemExit(f'No sound files in {src}.')
        shutil.rmtree(os.path.join(out, 'clips'), ignore_errors=True); shutil.rmtree(os.path.join(out, 'trained'), ignore_errors=True); return check(F, L, out, ears)
if __name__ == '__main__':
    with open(sys.argv[2], encoding='utf8') as f: folder(sys.argv[1], json.load(f), *sys.argv[3:5])
