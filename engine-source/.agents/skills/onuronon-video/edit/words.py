"""Who says which word when. English: the free Parakeet model (NVIDIA, CC BY 4.0, 480 MB, loaded once, 10 times faster than real time). Other languages: Whisper, if it is installed. An .srt or Whisper .json beside the file is used first."""
import json, os, pathlib, re, subprocess, sys, tarfile, urllib.request
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent; NAME = 'sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8'; URL = f'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{NAME}.tar.bz2'
MODELS = pathlib.Path(os.environ.get('ONURONON_MODELS') or ('D:/Onuronon_Models' if os.path.isdir('D:/') else pathlib.Path.home() / '.cache/onuronon'))
clean = lambda w: re.sub(r"[^\w'%\u0980-\u09ff]+", '', w.lower()).strip("'")
FILL = {'um', 'uh', 'uhm', 'erm', 'er', 'hmm', 'mm', 'mhm', 'ah', 'eh'}


def fetch(url, path, say):
    """A model is loaded once and stays in one folder for all films."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists(): return path
    print(f'Loading {say} once ...', flush=True); t = path.with_name(path.name + '.part'); urllib.request.urlretrieve(url, t); t.replace(path); return path
def sound(p, a=0, b=0): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', *(['-ss', str(a)] if a else []), '-i', str(p), *(['-t', str(b - a)] if b else []), '-vn', '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
def level(x, hop=160): n = len(x) // hop; return 20 * np.log10(np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-6)


def parakeet(p):
    import sherpa_onnx as S
    d = MODELS / NAME
    if not (d / 'tokens.txt').exists():
        z = fetch(URL, MODELS / (NAME + '.tar.bz2'), 'the speech model (480 MB)')
        with tarfile.open(z) as t: t.extractall(MODELS, filter='data')
        z.unlink()
    f = lambda n: str(d / f'{n}.int8.onnx'); R = S.OfflineRecognizer.from_transducer(encoder=f('encoder'), decoder=f('decoder'), joiner=f('joiner'), tokens=str(d / 'tokens.txt'), num_threads=4, model_type='nemo_transducer')
    x = sound(p); e = level(x); W = []; a = 0; SR = 16000
    while a < len(x):
        b = min(len(x), a + 28 * SR)
        if b < len(x): i, j = (a + 14 * SR) // 160, b // 160; s = np.convolve(e[i:j], np.ones(25) / 25, 'same'); b = (i + int(s.argmin())) * 160      # cut long recordings at the quietest moment
        s = R.create_stream(); s.accept_waveform(SR, x[a:b]); R.decode_stream(s); r = s.result; o = a / SR
        for t, q, d1 in zip(r.tokens, r.timestamps, r.durations):
            if t.startswith((' ', '▁')) or not W: W.append([t.strip(' ▁'), o + q, o + q + d1])
            else: W[-1][0] += t; W[-1][2] = max(W[-1][2], o + q + d1)
        a = b
    return [w for w in W if w[0]]


def whisper(p, lang, model='small'):
    try: import whisper as K
    except ImportError: raise SystemExit('For this language Whisper is needed: python -m pip install openai-whisper. Or put an .srt with the same name beside the file.')
    r = K.load_model(model).transcribe(str(p), language=lang or None, word_timestamps=True); return [[w['word'].strip(), w['start'], w['end']] for s in r['segments'] for w in s.get('words', [])]


def tidy(W, x):
    """Word edges from the loudness: a word ends where the voice falls, never inside the next word."""
    e = level(x); floor = np.percentile(e, 10); on = e > max(floor + 9, np.percentile(e, 95) - 32)
    for i, w in enumerate(W):      # the model gives the beginning of a word only: the end is where the voice stops for a fifth of a second
        nxt = W[i + 1][1] if i + 1 < len(W) else len(x) / 16000; a, n = int(w[1] * 100), min(len(on), int(nxt * 100)); k = a
        while k < n and not on[k] and k < a + 25: k += 1
        if k < n and on[k] and k > a + 4: w[1] = (k - 2) / 100
        k = last = max(k, a + 5)
        while k < n and k - last < 20: last = k if on[k] else last; k += 1
        w[2] = min(nxt, max(w[1] + .05, (last + 1) / 100 if k - last >= 3 else nxt)); w[1], w[2] = round(w[1], 3), round(w[2], 3)
    return W


def words(p, lang='en', again=False):
    """[[word, start, end], ...], kept in FILE.words.json"""
    p = pathlib.Path(p); out = p.with_name(p.stem + '.words.json')
    if out.exists() and not again: return json.loads(out.read_text('utf8'))['words']
    if not p.exists(): raise SystemExit(f'Not found: {p}')
    side = next((q for q in (p.with_suffix('.srt'), p.with_suffix('.json')) if q.exists()), None)
    if side:
        sys.path.insert(0, str(SKILL / 'scripts')); from srt_sync import SRTTimeline; W = [[w.word, w.start, w.end] for w in SRTTimeline.load(str(side)).words]
    elif len(sound(p)) < 1600: raise SystemExit(f'{p.name} has no sound, so no words can be found in it')
    elif lang == 'en': W = tidy(parakeet(p), sound(p))
    else: W = tidy(whisper(p, lang), sound(p))
    out.write_text(json.dumps({'file': p.name, 'language': lang, 'words': W}, ensure_ascii=False, separators=(',', ':')), 'utf8'); return W


def sentences(W, longest=14):
    """[[first, last word, start, end, text]]: a sentence ends at a point, a long pause or after many words at a comma."""
    S, a = [], 0
    for i, w in enumerate(W):
        stop = i == len(W) - 1 or re.search(r'[.!?।]["”’)]?$', w[0]) and not re.fullmatch(r'(?:[A-Z]|Mr|Mrs|Dr|St)\.', w[0]) or W[i + 1][1] - w[2] > .9 or i - a >= longest and re.search(r'[,;:]$', w[0])
        if stop: S.append([a, i, W[a][1], w[2], ' '.join(q[0] for q in W[a:i + 1])]); a = i + 1
    return S


def when(W, phrase, after=0.):
    """Start and end of a spoken phrase. "moon#2" is the second time it is said."""
    phrase, _, n = phrase.partition('#'); P = [clean(w) for w in phrase.split()]; C = [clean(w[0]) for w in W]; n = int(n or 1)
    for i in range(len(C) - len(P) + 1):
        if W[i][1] >= after - .001 and all(C[i + j] == q or len(q) > 3 and C[i + j].startswith(q) for j, q in enumerate(P)):
            n -= 1
            if not n: return W[i][1], W[i + len(P) - 1][2]
    raise SystemExit(f'"{phrase}" is not said' + (f' after second {after:.1f}' if after else '') + '. Words near it: ' + ', '.join(sorted({w[0] for w in W if P and clean(w[0])[:3] == P[0][:3]})[:8]))


def rough(p, W, pause=.32, keep_fill=False):
    """What stays of a recording: without long silence, um and uh, and sentences that were begun again. Returns ([[from, to]], [[from, to, why, words]])."""
    x = sound(p); e = level(x); D = {}; C = [clean(w[0]) for w in W]
    for i, c in enumerate(C):
        if c in FILL and not keep_fill: D[i] = 'filler'
    # said twice: the same three words begin again within 12 seconds, the last one is the good one
    for i in range(len(C) - 2):
        if C[i:i + 3] == ['', '', ''] or i in D: continue
        j = next((j for j in range(i + 2, min(len(C) - 2, i + 40)) if W[j][1] - W[i][1] < 12 and C[j:j + 3] == C[i:i + 3]), None)
        if j and not any(re.search(r'[.!?]$', W[k][0]) for k in range(i, j - 1)): D.update({k: 'said again after it' for k in range(i, j)})
    for i in range(len(C) - 3):      # "it could, it could"
        if C[i] and C[i + 1] and C[i:i + 2] == C[i + 2:i + 4] and C[i] != C[i + 1] and not {i, i + 1} & set(D): D[i] = D[i + 1] = 'said twice'
    for i in range(1, len(C)):      # "the the"
        if C[i] and C[i] == C[i - 1] and i not in D and i - 1 not in D and C[i] not in ('very', 'that', 'had', 'no', 'so', 'bye'): D[i - 1] = 'said twice'
    K, out = [], []
    def quiet(a, b, want):      # the quietest moment near a time, so that no cut clicks or bites a letter
        i, j = int(max(0, a) * 100), int(max(a + .02, b) * 100); s = e[i:j]; return (i + int(np.argmin(s + .02 * np.abs(np.arange(len(s)) + i - want * 100)))) / 100 if len(s) else want
    for i, w in enumerate(W):
        if i in D: out.append([w[1], w[2], D[i], w[0]]); continue
        pr, nx = (W[i - 1][2] if i else 0), (W[i + 1][1] if i + 1 < len(W) else len(x) / 16000); a = quiet(max(pr, w[1] - .14), w[1] - .01, w[1] - .07) if w[1] - pr > .04 else w[1]; b = quiet(w[2], min(nx, w[2] + .2), w[2] + .12) if nx - w[2] > .04 else w[2]
        if K and a - K[-1][1] < pause and i - 1 not in D: K[-1][1] = b
        else:
            if K and a - K[-1][1] >= pause and i - 1 not in D: out.append([K[-1][1], a, 'pause', ''])
            K.append([a, b])
    return [[round(a, 3), round(b, 3)] for a, b in K if b - a > .12], [[round(a, 2), round(b, 2), y, s] for a, b, y, s in out]
