"""Finds the lines of a reading script in long recordings, and says how well every line was spoken. Runs on any computer (no graphics card). Needs: numpy, sherpa-onnx, ffmpeg.
The recogniser (Omnilingual, Apache 2.0) writes Bengali in Devanagari letters, so both sides are brought to one simple spelling before they are compared."""
import collections, difflib, os, re, subprocess, tarfile, tempfile, unicodedata, urllib.request
import numpy as np
MODEL = 'sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-int8-2025-11-12'
URL = f'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{MODEL}.tar.bz2'
SAME = str.maketrans({'ষ': 'স', 'শ': 'স', 'ণ': 'ন', 'ঙ': 'ন', 'ঞ': 'ন', 'ং': 'ন', 'ী': 'ি', 'ূ': 'ু', 'ঈ': 'ই', 'ঊ': 'উ', 'য': 'জ', 'ৎ': 'ত', 'ব': 'ব', '\u09b5': 'ব', '\u09b3': 'ল', '\u09cd': '', '\u0981': '', '\u0983': '', '\u09bc': '', 'ৈ': 'ই', 'ৌ': 'উ', 'ঋ': 'র', 'ৃ': 'র', 'ো': 'ো', '\u09c9': 'া'})


def simple(s):
    s = unicodedata.normalize('NFD', re.sub(r'\[[^\]]*\]', '', s).lower())
    s = ''.join(chr(ord(c) + 0x80) if 0x900 <= ord(c) < 0x964 else c for c in s).replace('\u09af\u09bc', '\u0987')      # Devanagari to Bengali
    return unicodedata.normalize('NFC', ''.join(c for c in s if c.isalnum() or unicodedata.category(c)[0] == 'M')).translate(SAME)
def alike(a, b): return difflib.SequenceMatcher(None, a, b, False).ratio() if a and b else 0.


def ear(folder, threads=4):
    """The recogniser; it is downloaded once (290 MB)."""
    import sherpa_onnx
    d = os.path.join(folder, MODEL)
    if not os.path.exists(os.path.join(d, 'model.int8.onnx')):
        os.makedirs(folder, exist_ok=True); print('Downloading the recogniser (290 MB) ...', flush=True)
        with tempfile.TemporaryDirectory(dir=folder) as T:
            f, _ = urllib.request.urlretrieve(URL, os.path.join(T, 'a.tar.bz2')); os.makedirs(d, exist_ok=True)
            with tarfile.open(f) as t:
                for n in ('model.int8.onnx', 'tokens.txt'):
                    with open(os.path.join(T, n), 'wb') as o:
                        s = t.extractfile(f'{MODEL}/{n}')
                        while (b := s.read(1 << 22)): o.write(b)
                    os.replace(os.path.join(T, n), os.path.join(d, n))
    R = sherpa_onnx.OfflineRecognizer.from_omnilingual_asr_ctc(model=os.path.join(d, 'model.int8.onnx'), tokens=os.path.join(d, 'tokens.txt'), num_threads=threads)
    def listen(x16):
        x = np.asarray(x16, np.float32); s = R.create_stream(); s.accept_waveform(16000, np.concatenate([np.zeros(4800, np.float32), x * (.7 / max(1e-4, np.abs(x).max())), np.zeros(4800, np.float32)])); R.decode_stream(s); return s.result.text
    return listen
def decode(path, rate):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-map', '0:a:0', '-ac', '1', '-ar', str(rate), '-f', 'f32le', '-'], capture_output=True)
    if r.returncode or not r.stdout: raise SystemExit(f'No sound could be read from {path}: ' + r.stderr.decode(errors='replace')[-200:])
    return np.frombuffer(r.stdout, np.float32)


def level(x, n): return np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-7
def pieces(x, sr, pause=.42):
    """Stretches of speech between pauses: [(begin, end)] in seconds. Whispers count too, so the limit follows the noise of the recording."""
    n = sr // 50; e = level(x, n); floor = np.percentile(e, 8); loud = np.percentile(e, 95); on = np.flatnonzero(e > max(floor * 2.2, loud * .012)); P = []
    for i in on:
        if P and i - P[-1][1] <= pause * 50: P[-1][1] = i + 1
        else: P.append([i, i + 1])
    out = []
    for a, b in P:
        if b - a < 8: continue
        if b - a > 25 * 50:      # no pause for 25 seconds: cut at the quietest moments
            c = a
            while b - c > 20 * 50: k = c + 500 + int(np.argmin(e[c + 500:c + 1000])); out.append((c / 50, k / 50)); c = k
            a = c
        out.append((a / 50, b / 50))
    return out, float(floor), float(loud)


def grams(s): return collections.Counter(s[i:i + 2] for i in range(len(s) - 1))
def match(said, lines, most=7):
    """said: texts of the pieces of one file; lines: texts of the script. Returns {line: (first piece, last piece, likeness)}. The last good reading of a line wins, so a mistake is simply read again."""
    S = [simple(t) for t in said]; L = [simple(t) for t in lines]; V = {g: i for i, g in enumerate({g for t in L for g in grams(t)})}; M = np.zeros((len(L), len(V) + 1), np.float32)
    for i, t in enumerate(L):
        for g, c in grams(t).items(): M[i, V[g]] = c
    M /= np.linalg.norm(M, axis=1, keepdims=True) + 1e-9; best = {}
    for a in range(len(S)):
        if not S[a]: continue
        t = ''
        for b in range(a, min(len(S), a + most)):
            t += S[b]
            if not S[b]: continue
            if len(t) > 2.2 * max(map(len, L)): break
            v = np.zeros(len(V) + 1, np.float32); G = grams(t)
            for g, c in G.items():
                if g in V: v[V[g]] = c
            q = M @ v / (np.sqrt(sum(c * c for c in G.values())) + 1e-9)
            for i in np.argsort(-q)[:3]:
                if q[i] < .3 or not .5 < len(t) / max(1, len(L[i])) < 1.8: continue
                s = alike(t, L[i]); best.setdefault(int(i), []).append((a, b, s))
    out = {}
    for i, C in best.items():
        top = max(c[2] for c in C); good = [c for c in C if c[2] >= top - .06]; last = max(c[1] for c in good); out[i] = max((c for c in good if c[1] >= last - 1), key=lambda c: c[2])
    return out


def melody(x, sr=24000):
    """How much the voice moves: spread of the pitch in semitones, without the odd outer tenth on both sides. None when there is no clear pitch (a whisper)."""
    n, h = int(sr * .04), int(sr * .01); x = np.asarray(x, np.float32)
    if len(x) < 4 * n: return None
    f = np.lib.stride_tricks.sliding_window_view(x, n)[::h]; e = np.sqrt((f ** 2).mean(1)); f = f[e > np.percentile(e, 95) * .15]; w = np.hanning(n); S = np.abs(np.fft.rfft((f - f.mean(1, keepdims=True)) * w, 2 * n)) ** 2; r = np.fft.irfft(S)[:, :n]; own = np.fft.irfft(np.abs(np.fft.rfft(w, 2 * n)) ** 2)[:n]
    r = r / (r[:, :1] + 1e-12) / (own / own[0] + 1e-3); a, b = int(sr / 400), int(sr / 65); k = r[:, a:b].argmax(1); p = r[np.arange(len(r)), k + a] > .6
    if p.sum() < 25: return None
    s = 12 * np.log2(sr / (k[p] + a)); s = s - np.median(s); s = s[np.abs(s) < 11]; lo, hi = np.percentile(s, [10, 90]); return round(float(hi - lo) / 2.563, 2)
def by_place(hit, P, lines, quiet):
    """Whispers are hard for the recogniser. A whispered line it did not understand is taken by its place, when the lines before and after it are sure and the pieces between them are as many as the missing lines and as long as such lines are. Returns {line: (first, last)}."""
    out, sure, pace = {}, sorted(i for i, h in hit.items() if h[2] >= .55), []
    for i in sure: pace.append(len(simple(lines[i])) / max(.3, P[hit[i][1]][1] - P[hit[i][0]][0]))
    if len(sure) < 5: return out
    pace = np.median(pace); edge = [(-1, None)] + [(i, hit[i]) for i in sure] + [(len(lines), None)]
    for (i, h), (j, g) in zip(edge, edge[1:]):
        miss = list(range(i + 1, j))
        if not miss or not h and not g or not all(quiet[k] for k in miss): continue
        a, b = (h[1] + 1 if h else g[0] - len(miss)), (g[0] if g else h[1] + 1 + len(miss))
        if a < 0 or b > len(P) or b - a != len(miss) or not h and a > 0 or not g and b < len(P): continue
        if all(.5 < (P[a + n][1] - P[a + n][0]) * pace / max(1, len(simple(lines[k]))) < 1.9 for n, k in enumerate(miss)):
            for n, k in enumerate(miss): out[k] = (a + n, a + n)
    return out
