"""Cuts a real reading into clean clips. People stop, repeat half a line and start again: every phrase is written down by a recogniser, found in the script, and joined with the next one only when it really goes on. Each clip gets exactly the words that are heard in it."""
import collections, difflib, os, re, tarfile, tempfile, urllib.request
import numpy as np
import hear
WHISPER = 'sherpa-onnx-whisper-turbo'; WURL = f'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{WHISPER}.tar.bz2'; FILES = ('turbo-encoder.int8.onnx', 'turbo-decoder.int8.onnx', 'turbo-tokens.txt')
SR = 24000; NEED = dict(en=.86, bn=.72)
NUM = {'2000': 'two thousand', '2,000': 'two thousand', '400': 'four hundred', '1665': 'sixteen sixty five', '1000': 'thousand', '1,000': 'thousand', '90': 'ninety', '86': 'eighty six', '80': 'eighty', '70': 'seventy', '5': 'five', '3': 'three', '2': 'two', '1': 'one', '8': 'eight', '%': ' percent'}


def whisper(folder, threads=0):
    """The recogniser for English (Whisper turbo, MIT licence), loaded once, 560 MB."""
    import sherpa_onnx
    d = os.path.join(folder, WHISPER)
    if not all(os.path.exists(os.path.join(d, n)) for n in FILES):
        os.makedirs(d, exist_ok=True); print('Downloading the recogniser for English (560 MB) ...', flush=True)
        with tempfile.TemporaryDirectory(dir=folder) as T:
            f, _ = urllib.request.urlretrieve(WURL, os.path.join(T, 'a'))
            with tarfile.open(f) as t:
                for n in FILES:
                    with open(os.path.join(T, n), 'wb') as o:
                        s = t.extractfile(f'{WHISPER}/{n}')
                        while (b := s.read(1 << 22)): o.write(b)
                    os.replace(os.path.join(T, n), os.path.join(d, n))
    R = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=os.path.join(d, FILES[0]), decoder=os.path.join(d, FILES[1]), tokens=os.path.join(d, FILES[2]), language='en', num_threads=threads or min(8, os.cpu_count() or 4))
    def listen(x):
        s = R.create_stream(); s.accept_waveform(16000, np.asarray(x, np.float32) * (.5 / max(1e-4, np.abs(x).max()))); R.decode_stream(s); return s.result.text
    return listen
def flat(s, lang):
    if lang != 'en': return hear.simple(s)
    s = re.sub(r'\*[^*]*\*|\[[^\]]*\]', ' ', s.lower()); s = re.sub(r'\d[\d,]*|%', lambda m: ' ' + NUM.get(m[0], NUM.get(m[0].rstrip(','), m[0])) + ' ', s); return re.sub(r'[^a-z]', '', s)


class Script:
    """All words of one language in a row, to find where a phrase belongs."""
    def __init__(s, L, lang):
        s.lang = lang; s.W = [(i, w, flat(w, lang)) for i, q in enumerate(L) if q['lang'] == lang for w in re.sub(r'\[[^\]]*\]', ' ', q['text']).split()]; s.at = np.cumsum([0] + [len(w[2]) for w in s.W]); s.all = ''.join(w[2] for w in s.W)
        s.pos = collections.defaultdict(list)
        for k in range(len(s.all) - 2): s.pos[s.all[k:k + 3]].append(k)
    def edge(s, k): return k in (0, len(s.W)) or s.W[k - 1][1][-1] in '.!?।,;:' or s.W[k][0] != s.W[k - 1][0]
    def span(s, line): k = [n for n, w in enumerate(s.W) if w[0] == line]; return k[0], k[-1] + 1
    def find(s, text):
        """(first word, last word + 1, likeness) of the best place, or None."""
        t = flat(text, s.lang); n = len(t)
        if n < 6 or not s.W: return None
        votes = collections.Counter(int(np.searchsorted(s.at, max(0, p - k), 'right')) - 1 for k in range(n - 2) for p in s.pos.get(t[k:k + 3], ())); best = None
        for a in {b for v, _ in votes.most_common(8) for b in (v - 1, v, v + 1) if 0 <= b < len(s.W)}:
            e = int(np.searchsorted(s.at, s.at[a] + n))
            for b in {e - 1, e, e + 1}:
                if a < b <= len(s.W):
                    r = hear.alike(t, s.all[s.at[a]:s.at[b]]); v = r + .035 * (s.edge(a) + s.edge(b))      # people begin and stop at the edge of a sentence much more often than one word beside it
                    if best is None or v > best[3]: best = (a, b, r, v)
        return best and best[:3]


def collect(x, y, L, listen, lang, say=print, spans=None):
    """x: sound at 24 kHz, y at 16 kHz. Returns clips [{a, b, parts, text, line, lines, feeling, match}] and the lines that were only heard unclearly."""
    S = Script(L, lang); P, floor, loud = hear.pieces(x, SR, .30); P = [p for p in P if not spans or any(a - .05 <= p[0] < b - .05 for a, b in spans)]; e = hear.level(x, SR // 100); need = NEED[lang]; good, weak = [], {}
    def text(a, b): return listen(y[int(max(0, a - .08) * 16000):int((b + .12) * 16000)])
    def ends_fit(w, f): t = flat(w, lang); u = S.all[S.at[f[0]]:S.at[f[1]]]; n = 6 if lang == 'en' else 9; return min(hear.alike(t[:n], u[:n]), hear.alike(t[-n:], u[-n:])) > (.5 if lang == 'en' else .4)      # one extra word at the begin or end hides in a long phrase
    def one(a, b, deep=0):
        if b - a < .45: return
        w = text(a, b); f = S.find(w)
        if f:
            v = len(flat(w, lang)) / (b - a)
            if f[2] >= need and v > 4.5 and ends_fit(w, f): good.append(dict(a=a, b=b, w0=f[0], w1=f[1], match=f[2], pace=v)); return
            if f[2] > .6: weak[S.W[f[0]][0]] = w
        if b - a < 1.6 or deep > 3: return      # several tries in one breath: cut at the quietest moment and listen again
        halves(a, b, deep)
    def halves(a, b, deep):
        i, j = int((a + .18 * (b - a)) * 100), int((a + .82 * (b - a)) * 100); q = np.convolve(e, np.ones(7) / 7, 'same')[i:j]
        if not len(q): return
        c = (i + int(q.argmin())) / 100; one(a, c, deep + 1); one(c, b, deep + 1)
    for n, (a, b) in enumerate(P):
        one(float(a), float(b))
        if n % 25 == 24: say(f'  {n + 1} of {len(P)} pieces', flush=True)
    # Whisper writes a phrase that was said twice only once: such a piece looks very slow. Cut it and listen again
    usual = np.median([g['pace'] for g in good] or [0]); late = [g for g in good if g['pace'] < .6 * usual and g['b'] - g['a'] > 2]; good[:] = [g for g in good if g not in late]
    for g in late: halves(g['a'], g['b'], 3)
    good[:] = sorted((g for g in good if g['pace'] >= .6 * usual), key=lambda g: g['a']); out = []
    for g in good:
        o = out[-1] if out else None; l = S.W[g['w0']][0]
        if o and g['w0'] == o['w1'] and g['a'] - o['b'] < 1.1 and g['b'] - o['a'] < 15 and L[l]['feeling'] == o['feeling'] and l - o['line'] <= 1: o.update(b=g['b'], w1=g['w1'], match=min(o['match'], g['match'])); o['parts'].append((g['a'], g['b'])); o['at'].append(g['w1'])
        else: out.append(dict(a=g['a'], b=g['b'], w0=g['w0'], w1=g['w1'], match=g['match'], parts=[(g['a'], g['b'])], at=[g['w1']], line=l, feeling=L[l]['feeling']))
    ends = S.edge
    for o in out:       # a sentence that was given up in the middle does not teach a good ending
        while len(o['at']) > 1 and not ends(o['w1']): o['at'].pop(); o['parts'].pop(); o['w1'] = o['at'][-1]; o['b'] = o['parts'][-1][1]
        o['lines'] = {S.W[k][0] for k in range(o['w0'], o['w1'])}
    def spare(o):       # begins in the middle of a sentence, and the rest is there in another clip
        k = o['w0']
        while k < o['w1'] and not ends(k): k += 1
        return k > o['w0'] and any(p is not o and p['w0'] <= k and p['w1'] >= o['w1'] for p in out)
    out = [o for o in out if ends(o['w1']) and not spare(o)]
    C, seen = [], collections.Counter()
    for o in sorted(out, key=lambda o: -(o['w1'] - o['w0'])):
        o['text'] = re.sub(r'[,;:]$', '', ' '.join(w[1] for w in S.W[o['w0']:o['w1']])); k = o['text']
        o['words'] = (o['w0'], o['w1'])
        if o['w1'] - o['w0'] < 3 and o['words'] != S.span(o['line']) or sum(b - a for a, b in o['parts']) < .9 or seen[k] >= 3: continue
        seen[k] += 1; C.append(o)
    sure = {l for o in C for l in o['lines']}; return sorted(C, key=lambda o: o['a']), {k: v for k, v in weak.items() if k not in sure}, (floor, loud, P)
def sound(x, o):
    """The sound of one clip. Pauses inside are at most 0.45 s long."""
    out = []; P = o['parts']; f = int(.012 * SR)
    for n, (a, b) in enumerate(P):
        gap0 = min(.225, (a - P[n - 1][1]) / 2) if n else .10; gap1 = min(.225, (P[n + 1][0] - b) / 2) if n + 1 < len(P) else .16; z = x[int(max(0, a - gap0) * SR):int((b + gap1) * SR)].copy(); m = min(f, len(z) // 2); w = np.linspace(0, 1, m); z[:m] *= w; z[-m:] *= w[::-1]; out.append(z)
    return np.concatenate(out)
