"""The narrator: a script becomes speech in your own cloned voice, Bengali and English, with feelings. Free (Maya 2 Native, Apache 2.0); it runs on Google Colab, not on this computer.
  python speak.py train PAGE.ipynb                        a Colab page that trains on uploaded recordings of the reading script (sound/speak/reading_script.txt)
  python speak.py check FOLDER [--script FILE]            tests recordings before that: finds every line, lists what to read again, writes FOLDER/check/training.zip (needs sherpa-onnx)
  python speak.py record PAGE.ipynb                       a Colab page for a quick voice without training, from a few short files
  python speak.py keep NAME voice.zip --proof "..."       stores the samples as Voices/NAME (the proof says whose voice it is and where the permission is)
  python speak.py page FILM/narration.txt --voice NAME    checks the script and writes FILM/narration_page.ipynb; the owner runs it in Colab. Later only new or changed lines are made; --lines 4,12 makes more tries of these
  python speak.py back FILM narration.zip [--take 12=2]   joins the best tries: narration.wav, narration.srt, times, and the voice in sound.json with its rights
How to write narration.txt: references/voice.md"""
import argparse, base64, hashlib, io, json, os, re, shutil, subprocess, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, *['..'] * 4))
SR = 48000
FEELINGS = ('calm serious amazed excited happy cheerful surprised curious sad worried tired crying nervous scared fearful angry shouting '
            'whispers whispering softly loudly laughs sighs').split()
QUIET = {'whispers': -7, 'whispering': -7, 'softly': -4, 'sad': -2, 'tired': -2}      # these feelings stay a little quieter in the film
SAMPLE = re.compile(r'^(bn|en)_(plain|lively|sad|whisper|' + '|'.join(FEELINGS) + ')$')
TRAINED = ('trained.safetensors', 'train.json')
RIGHTS = dict(licence='CLONED VOICE', url='https://huggingface.co/maya-research/maya2-native')


def say(*a): print(*a)
def stop(text): raise SystemExit(text)
def load(p):
    with open(p, encoding='utf8') as f: return json.load(f)
def save(p, d):
    with open(p, 'w', encoding='utf8') as f: json.dump(d, f, ensure_ascii=False, indent=1)
def text_of(p):
    with open(p, encoding='utf-8-sig') as f: return f.read()


# ---- the script
def script(text):
    """Lines to speak: [{lang, feeling, text, before}]; before = seconds of silence in front of the line."""
    L, wait, gap = [], 0., 0.
    for n, raw in enumerate(text.splitlines(), 1):
        s = raw.strip()
        if s.startswith('#'): continue
        if not s: gap = .9; continue
        m = re.fullmatch(r'\[pause\s+([\d.]+)\]', s)
        if m: wait += float(m[1]); continue
        tags = re.findall(r'\[([^\]]*)\]', s); bad = [t for t in tags if t not in FEELINGS]
        if bad: stop(f'Line {n}: [{bad[0]}] is not known. Feelings: {", ".join(FEELINGS)}; a line of its own: [pause 1.5]')
        m = re.match(r'\[([a-z]+)\]\s*', s); feeling = m[1] if m else ''; s = s[m.end():] if m else s
        spoken = re.sub(r'\[[^\]]*\]', '', s).strip()
        if not re.search(r'\w', spoken): stop(f'Line {n} has no words to speak.')
        if len(spoken) > 300: say(f'Line {n} is long ({len(spoken)} characters). One or two sentences in a line sound better and are easier to repeat.')
        if len(spoken.split()) < 3: say(f'Line {n} is very short: the voice can drift. Three words or more are safer.')
        L.append(dict(lang='bn' if re.search('[\u0980-\u09ff]', spoken) else 'en', feeling=feeling, text=s, before=round((wait or gap or .35) if L else wait, 2))); wait = gap = 0.
    if not L: stop('The script has no lines to speak.')
    return L
def key(q, stamp): return hashlib.sha256(json.dumps([stamp, q['lang'], q['feeling'], q['text']], ensure_ascii=False).encode()).hexdigest()[:12]      # the same words in the same voice


# ---- the voice
def voice_folder(name, base=None): return os.path.join(base or os.path.join(ROOT, 'Voices'), name)
def samples(folder):
    """{'bn_calm': (wav path, text)} of a stored voice."""
    if not os.path.isdir(folder): stop(f'No voice in {folder}. Make one: speak.py record, then speak.py keep.')
    return {n[:-4]: (os.path.join(folder, n), text_of(os.path.join(folder, n[:-4] + '.txt')).strip()) for n in sorted(os.listdir(folder)) if n.endswith('.wav') and SAMPLE.match(n[:-4]) and os.path.exists(os.path.join(folder, n[:-4] + '.txt'))}
def stamp(folder):
    h = hashlib.sha256()
    for n, (w, t) in samples(folder).items():
        with open(w, 'rb') as f: h.update(n.encode() + t.encode() + f.read())
    if trained(folder): h.update(repr(trained(folder)).encode())
    return h.hexdigest()[:12]
def trained(folder):
    """(sha256, strength) of the trained part of a voice, or None."""
    p = os.path.join(folder, 'trained.safetensors')
    if not os.path.exists(p): return None
    with open(p, 'rb') as f: return hashlib.sha256(f.read()).hexdigest(), float(load(os.path.join(folder, 'train.json'))['strength'])
def made(film):
    p = os.path.join(film, 'narration', 'list.json'); return load(p) if os.path.exists(p) else dict(takes=[])
def keep(name, source, proof, credit, base=None):
    if not re.fullmatch(r'[\w-]+', name): stop('The name of a voice has only letters, numbers, - and _.')
    if not (proof or '').strip(): stop('Whose voice is it, and where is the permission? For example --proof "my own voice" or --proof "contract with NAME, 2026-12-24, Voices/NAME/contract.pdf"')
    out = voice_folder(name, base)
    with tempfile.TemporaryDirectory() as T:
        if os.path.isfile(source):
            with zipfile.ZipFile(source) as z:
                for i in z.infolist():
                    b = os.path.basename(i.filename)
                    if 'voice/' in i.filename.replace('\\', '/') and (SAMPLE.match(os.path.splitext(b)[0]) and b.endswith(('.wav', '.txt')) and i.file_size < 2e7 or b in TRAINED and i.file_size < 5e8):
                        with open(os.path.join(T, b), 'wb') as f: f.write(z.read(i))      # only known names, never paths out of the archive
            source = T
        S = samples(source)
        if not S: stop('No samples found. Names: bn_calm.wav with bn_calm.txt, also en_, and _lively, _sad, _whisper.')
        os.makedirs(out, exist_ok=True); new = trained(source)
        if new:      # a trained voice is one whole: nothing of the old one stays between its samples
            for n in os.listdir(out):
                if n in TRAINED or SAMPLE.match(os.path.splitext(n)[0]): os.makedirs(os.path.join(out, 'older'), exist_ok=True); os.replace(os.path.join(out, n), os.path.join(out, 'older', n))
            for n in TRAINED: shutil.copyfile(os.path.join(source, n), os.path.join(out, n))
        for n, (w, t) in S.items():
            for e in ('.wav', '.txt'):
                old = os.path.join(out, n + e)
                if os.path.exists(old): os.makedirs(os.path.join(out, 'older'), exist_ok=True); shutil.copy2(old, os.path.join(out, 'older', n + e))
                shutil.copyfile(w[:-4] + e, old)
    p = os.path.join(out, 'voice.json'); old = load(p).get('finish') if os.path.exists(p) else None
    save(p, dict(name=name, proof=proof.strip(), credit=credit or f'Narration: AI voice, cloned with permission ({name}), made with Maya 2 Native', finish=old or dict(on=True, lively=1.)))
    H = samples(out); say(f'Stored: {out} with {", ".join(H)}'); miss = [m for m, l in (('Bengali', 'bn'), ('English', 'en')) if not {l + '_calm', l + '_plain'} & set(H)]
    if trained(out): say('This voice is trained.', json.dumps(load(os.path.join(out, 'train.json')).get('compared', {})))
    if miss: say(f'No calm sample: {", ".join(miss)}. That language would be spoken with the accent of the other one.')


# ---- the Colab pages
def part(name): return text_of(os.path.join(HERE, 'speak', name)).strip('\n')
def notebook(path, cells):
    C = [dict(cell_type='markdown', metadata={}, source=s) if t is None else dict(cell_type='code', metadata={'cellView': 'form'}, execution_count=None, outputs=[], source=f'#@title {t}\n{s}') for t, s in cells]
    save(path, dict(nbformat=4, nbformat_minor=0, metadata=dict(accelerator='GPU', colab=dict(provenance=[], gpuType='L4'), kernelspec=dict(name='python3', display_name='Python 3')), cells=C))
def pack(d):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        for n, x in d.items(): z.writestr(n, x)
    s = base64.b64encode(b.getvalue()).decode(); return '\n'.join(s[i:i + 160] for i in range(0, len(s), 160))
def unpack_cell(d): return f'import base64, io, zipfile\nDATA = """\n{pack(d)}\n"""\nzipfile.ZipFile(io.BytesIO(base64.b64decode(DATA))).extractall("/content/work")\n'
def record(path):
    d = {'worker.py': part('worker.py'), 'choose.py': part('choose.py'), 'jobs.json': part('test_lines.json')}
    notebook(path, [(None, part('record.md')), ('Step 1: Prepare (a few minutes)', unpack_cell(d) + part('prepare.py')), ('Step 2: Upload your samples (3 to 12 seconds each)', part('record.py')),
                    ('Step 3: Make the test and listen', part('make.py') + '\nmake()'), ('Step 4: Save voice and test on your computer', part('save.py').replace('NAME', 'voice'))])
    say('written:', path, '| open it in Colab, then: speak.py keep NAME voice.zip --proof "..."')
def train(path, text):
    L = script(text_of(text)); d = {n: part(n) for n in ('hear.py', 'takes.py', 'polish.py', 'check.py', 'lora.py', 'train.py', 'choose.py', 'compare.py')}; d['lines.json'] = json.dumps(L, ensure_ascii=False)
    notebook(path, [(None, part('train.md')), ('Step 1: Prepare (a few minutes)', unpack_cell(d) + part('prepare.py')), ('Step 2: Upload and check your recordings', part('recordings.py')),
                    ('Step 3: Train and compare', part('training.py')), ('Step 4: Save your voice', part('choice.py'))]); say('written:', path, f'| {len(L)} lines in the script | afterwards: speak.py keep NAME voice.zip --proof "..."')
def check(folder, text):
    sys.path.insert(0, os.path.join(HERE, 'speak')); import check as c
    R = c.folder(folder, script(text_of(text)), os.path.join(folder, 'check'), os.path.join(HERE, 'speak', 'ears')); say(f'{R["found"]} of {R["lines"]} lines can be used, read again: {R["again"] or "nothing"}. Report and training.zip: {os.path.join(folder, "check")}'); say(*R['tips'], sep='\n')
def page(path, name, takes, only=None, base=None):
    L = script(text_of(path)); V = voice_folder(name, base); S = samples(V); film = os.path.dirname(os.path.abspath(path)); out = os.path.join(film, 'narration_page.ipynb')
    if not S: stop(f'The voice {name} has no samples.')
    if not os.path.exists(os.path.join(V, 'voice.json')): stop(f'{V} has no voice.json. Store the voice with speak.py keep.')
    K, have, todo, new = stamp(V), {}, [], trained(V)
    for r in made(film)['takes']:
        if r.get('file'): have[r['key']] = max(have.get(r['key'], 0), r['take'])
    for i, q in enumerate(L, 1):
        k = key(q, K)
        if (i in only) if only else k not in have: todo.append(dict(q, id=i, key=k, first=have.get(k, 0) + 1))
    if only and set(only) - set(range(1, len(L) + 1)): stop(f'The script has the lines 1 to {len(L)}.')
    if not todo: stop('Every line has its speech already. More tries: --lines 4,12')
    jobs = dict(voice=name, stamp=K, finish=load(os.path.join(V, 'voice.json')).get('finish'), takes=takes, lines=todo, **(dict(trained=new[0], strength=new[1]) if new else {})); d = {**{n: part(n) for n in ('worker.py', 'choose.py', 'lora.py', 'judge.py', 'finish.py', 'polish.py', 'hear.py', 'takes.py')}, 'jobs.json': json.dumps(jobs, ensure_ascii=False)}
    for n, (w, t) in S.items():
        with open(w, 'rb') as f: d[f'voice/{n}.wav'] = f.read()
        d[f'voice/{n}.txt'] = t
    notebook(out, [(None, part('page.md').replace('COUNT', str(len(todo))).replace('START', f'Press the round play button of "Make the narration". It asks for one file: choose `Voices/{name}/trained.safetensors`. Then wait.' if new else 'Press the round play button of "Make the narration" and wait.')), ('Make the narration', unpack_cell(d) + (part('bring.py') + '\n' if new else '') + part('prepare.py') + '\n' + part('make.py') + '\nmake()\n' + part('save.py').replace('NAME', 'narration')),
                   ('Only if some lines are not good: make them again', part('again.py') + '\n' + part('save.py').replace('NAME', 'narration'))])
    n = sum(len(q['text']) for q in L); langs = sorted({q['lang'] for q in L}); say(f'written: {out} | {len(todo)} of {len(L)} lines to make, {n} characters in all, {" and ".join(langs)}, about {n / 14 / 60 + sum(q["before"] for q in L) / 60:.1f} minutes of film')
    for l in langs:
        if not any(k in S for k in (l + '_calm', l + '_plain')): say(f'The voice has no sample in "{l}": these lines get a foreign accent.')
    say('The page holds the voice samples: do not share it.')


# ---- back into the film
def cues(L):
    """Subtitles of at most 84 characters; times inside a line are shared by length (exact word times: scripts/srt_sync.py)."""
    C = []
    for q in L:
        W, P = re.sub(r'\[[^\]]*\]\s*', '', q['text']).split(), ['']
        for w in W:
            if P[-1] and len(P[-1]) + 1 + len(w) > 84: P.append('')
            P[-1] = (P[-1] + ' ' + w).strip()
        n = sum(map(len, P)); t = q['t']
        for p in P: d = (q['end'] - q['t']) * len(p) / n; C.append((t, t + d - .02, p)); t += d
    f = lambda s: '%02d:%02d:%02d,%03d' % (s // 3600, s % 3600 // 60, s % 60, round(s % 1 * 1000) % 1000)
    return ''.join(f'{i}\n{f(a)} --> {f(b)}\n{p}\n\n' for i, (a, b, p) in enumerate(C, 1))
def back(film, source, wish, base=None):
    import numpy as np
    sys.path.insert(0, HERE); import sound
    dst = os.path.join(film, 'narration'); os.makedirs(dst, exist_ok=True); J = made(film)
    if source:
        with zipfile.ZipFile(source) as z:
            N = next((i for i in z.infolist() if os.path.basename(i.filename) == 'list.json'), None)
            if not N: stop('This is not a narration.zip of the narration page.')
            new = json.loads(z.read(N).decode('utf8'))
            if not new.get('stamp'): stop('This is the zip of a voice test. Store it with speak.py keep.')
            for i in z.infolist():
                b = os.path.basename(i.filename)
                if re.fullmatch(r'[0-9a-f]{12}_\d+(\.raw)?\.flac', b):
                    with open(os.path.join(dst, b), 'wb') as f: f.write(z.read(i))
        fresh = {(r['key'], r['take']) for r in new['takes']}; J = dict(new, takes=[r for r in J['takes'] if (r['key'], r['take']) not in fresh] + new['takes']); save(os.path.join(dst, 'list.json'), J)
    if not J['takes']: stop('No speech is here yet. Give the narration.zip of the narration page.')
    L = script(text_of(os.path.join(film, 'narration.txt'))); own = os.path.join(voice_folder(J['voice'], base), 'voice.json')
    if not os.path.exists(own): stop(f'The voice {J["voice"]} is not stored here, so its permission is unknown.')
    p = os.path.join(film, 'narration_takes.json'); W = load(p) if os.path.exists(p) else {}      # the owner's choice, kept by the words of the line
    if stamp(os.path.dirname(own)) != J['stamp']: say('The samples of this voice were changed after this speech was made. For the new voice make the page again.')
    for w in wish or []:
        m = re.fullmatch(r'(\d+)=(\d+)', w)
        if not m: stop('Write --take LINE=TRY, for example --take 12=2')
        if not 1 <= int(m[1]) <= len(L): stop(f'The script has the lines 1 to {len(L)}.')
        W[key(L[int(m[1]) - 1], J['stamp'])] = int(m[2])
    miss = [i for i, q in enumerate(L, 1) if not any(r['key'] == key(q, J['stamp']) and r.get('file') for r in J['takes'])]
    if miss: stop(f'No speech yet for line {", ".join(map(str, miss))}. Run speak.py page again: it makes only these lines.')
    save(p, W); out, at, weak = [], 0., []
    for i, q in enumerate(L, 1):
        k = key(q, J['stamp']); T = [r for r in J['takes'] if r['key'] == k and r.get('file')]; r = next((r for r in T if r['take'] == W.get(k)), None)
        if k in W and not r: stop(f'Line {i} has no try {W[k]}. It has: {", ".join(str(x["take"]) for x in T)}')
        r = r or max(T, key=lambda r: r['score']); x = sound.read(os.path.join(dst, r['file'])).mean(1); e = np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, 'same')); on = np.flatnonzero(e > max(.0015, e.max() * .02))
        if not len(on): stop(f'Line {i}, try {r["take"]} is silent. Choose another try.')
        x = x[max(0, on[0] - 1900):on[-1] + 4800].copy(); g = np.sqrt((x[e[max(0, on[0] - 1900):on[-1] + 4800] > e.max() * .15] ** 2).mean()); x *= min(.08 / g, .9 / np.abs(x).max()) * 10 ** (QUIET.get(q['feeling'], 0) / 20)
        k = 480; x[:k] *= np.linspace(0, 1, k); x[-k:] *= np.linspace(1, 0, k); at += q['before']; out += [np.zeros(int(round(at * SR)) - sum(map(len, out)), 'f4'), x.astype('f4')]
        q.update(id=i, take=r['take'], t=round(at, 3), end=round(at + len(x) / SR, 3)); at += len(x) / SR
        if r['score'] < J.get('weak', 0): weak.append(i)
    y = np.concatenate(out); w = os.path.join(film, 'narration.wav'); sound.write(w, np.stack([y, y], 1))
    with open(os.path.join(film, 'narration.srt'), 'w', encoding='utf8') as f: f.write(cues(L))
    save(os.path.join(film, 'narration_times.json'), dict(length=round(len(y) / SR, 3), voice=J['voice'], lines=L)); V = load(own); s = os.path.join(film, 'sound.json')
    if not os.path.exists(s): sound.new(film, None, w, RIGHTS['licence'])
    P = load(s); P['voice'] = [v for v in P.get('voice', []) if os.path.basename(v['file']) != 'narration.wav'] + [dict(file='narration.wav', t=next((v['t'] for v in P.get('voice', []) if os.path.basename(v['file']) == 'narration.wav'), 0), proof=V['proof'], credit=V['credit'], **RIGHTS)]; save(s, P)
    say(f'written: {w} ({len(y) / SR:.1f} s), narration.srt, narration_times.json, voice in sound.json'); say('Try used for each line:', ' '.join(f'{q["id"]}={q["take"]}' for q in L))
    if len(y) / SR > P['length'] + .05: say(f'The narration is longer than "length" in sound.json ({P["length"]} s).')
    if weak: say('Listen closely to these lines, no try was convincing:', *weak)


def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf8')
    if len(sys.argv) < 2: return say(__doc__)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest='c', required=True); q = s.add_parser('record'); q.add_argument('page'); text = os.path.join(HERE, 'speak', 'reading_script.txt')
    q = s.add_parser('train'); q.add_argument('page'); q.add_argument('--script', default=text); q = s.add_parser('check'); q.add_argument('folder'); q.add_argument('--script', default=text)
    q = s.add_parser('keep'); q.add_argument('name'); q.add_argument('source'); q.add_argument('--proof'); q.add_argument('--credit'); q.add_argument('--voices')
    q = s.add_parser('page'); q.add_argument('script'); q.add_argument('--voice', required=True); q.add_argument('--takes', type=int, default=5); q.add_argument('--lines', default=''); q.add_argument('--voices')
    q = s.add_parser('back'); q.add_argument('film'); q.add_argument('zip', nargs='?'); q.add_argument('--take', nargs='*'); q.add_argument('--voices'); o = p.parse_args()
    if o.c == 'record': return record(o.page)
    if o.c == 'train': return train(o.page, o.script)
    if o.c == 'check': return check(o.folder, o.script)
    if o.c == 'keep': return keep(o.name, o.source, o.proof, o.credit, o.voices)
    if o.c == 'page': return page(o.script, o.voice, max(1, min(8, o.takes)), [int(n) for n in re.findall(r'\d+', o.lines)], o.voices)
    back(o.film, o.zip, o.take, o.voices)
if __name__ == '__main__': main()
