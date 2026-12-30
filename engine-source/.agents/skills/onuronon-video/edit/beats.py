"""beats.py: where the beats of a music lie, so that cuts, flights and blows can fall on them. For own music the grid is known exactly; for a file it is measured.
  python beats.py MUSIC.mp3 [--from 0 --to 60]        shows speed, how sure it is, and the first bars"""
import functools, json, os, pathlib, sys
import numpy as np
SR = 22050; HOP = 256; FPS = SR / HOP


@functools.lru_cache(8)
def measure(path, _=0):
    """{bpm, sure 0..1, beats [s], first: which beat begins a bar}. Onsets of all pitches, speed from their repetition, then the best chain of beats."""
    import subprocess; x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    if len(x) < SR * 4: raise SystemExit(f'{path}: too short or silent, no beat can be found')
    n = 1024; W = np.hanning(n); N = (len(x) - n) // HOP; f = np.fft.rfftfreq(n, 1 / SR); E = np.unique(np.round(np.interp(np.linspace(0, 1, 41), [0, 1], [np.log(40), np.log(10000)]), 3)); idx = np.digitize(np.log(np.maximum(f, 1)), E); B = np.zeros((N, 42), np.float32)
    for a in range(0, N, 4000):
        b = min(N, a + 4000); F = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x[a * HOP:(b - 1) * HOP + n], n)[::HOP] * W, axis=1)) ** 2
        for k in range(1, 41): m = idx == k; B[a:b, k] = F[:, m].sum(1) if m.any() else 0
    L = np.log1p(B[:, 1:41] * 100 / max(1e-9, np.percentile(B, 95))); D = np.maximum(0, L[2:] - L[:-2]); o = np.concatenate([[0, 0], D.mean(1)]); low = np.concatenate([[0, 0], D[:, :10].mean(1)]); o = o - np.convolve(o, np.ones(87) / 87, 'same'); o = np.maximum(0, o); o /= o.std() + 1e-9; g = np.exp(-.5 * (np.arange(-3, 4) / 1.2) ** 2); o = np.convolve(o, g / g.sum(), 'same')
    M = 1 << (2 * len(o) - 1).bit_length(); c = np.fft.irfft(np.abs(np.fft.rfft(o - o.mean(), M)) ** 2)[:int(FPS * 4)]; c /= c[0] + 1e-9; lag = np.arange(int(FPS * 60 / 190), int(FPS * 60 / 48)); s = np.array([sum(np.interp(l * k, np.arange(len(c)), c) / k ** .5 for k in (1, 2, 4) if l * k < len(c)) for l in lag]) * np.exp(-.5 * (np.log2(60 * FPS / lag / 112) / .9) ** 2); T = lag[int(s.argmax())]; u = np.linspace(T - 1, T + 1, 81); v = [sum(np.interp(l * k, np.arange(len(c)), c) for k in (1, 2, 3, 4)) for l in u]; T = float(u[int(np.argmax(v))]); sure = float(np.clip(np.interp(T, np.arange(len(c)), c) * 1.6, 0, 1))
    C = o.copy(); P = np.full(len(o), -1); w = np.arange(-int(1.6 * T), -int(.6 * T)); pen = -260. * np.log(-w / T) ** 2 / 10
    for i in range(int(1.6 * T) + 1, len(o)): q = C[i + w] + pen; j = int(q.argmax()); C[i] = o[i] + q[j]; P[i] = i + w[j]
    i = int(len(o) - 1.2 * T + np.argmax(C[-int(1.2 * T):])) if len(o) > 2 * T else int(C.argmax()); K = []
    while i >= 0: K.append(i); i = int(P[i])
    K = np.array(K[::-1]); t = (K * HOP + n / 2) / SR; e = np.array([low[max(0, k - 2):k + 3].max() for k in K]); bar = int(np.argmax([e[j::4].mean() for j in range(4)])); return dict(bpm=round(60 * FPS / T, 1), sure=round(sure, 2), beats=[round(float(v), 3) for v in t], first=bar)


def grid(q, film, end, place):
    """The beats of the film: [[second, 1 for the beginning of a bar]]. q: "beat" of edit.json."""
    O = []
    if q.get('file'):
        f = place(film, q['file']); store = pathlib.Path(film) / '.edit' / f'beats_{pathlib.Path(f).stem}_{os.path.getsize(f)}.json'; m = json.loads(store.read_text()) if store.exists() else measure(f); store.parent.mkdir(exist_ok=True); store.write_text(json.dumps(m))
        if m['sure'] < .12: print(f"  The beat of {pathlib.Path(f).name} is not clear ({m['sure']}). Give \"bpm\" and \"first\" (second of the first beat), or choose other music.")
        O = [[b - q.get('start', 0) + q.get('t', 0), int((i - m['first']) % q.get('bar', 4) == 0)] for i, b in enumerate(m['beats'])]
    elif q.get('bpm'): d = 60 / q['bpm']; O = [[q.get('first', 0) + i * d, int(i % q.get('bar', 4) == 0)] for i in range(int(end / d) + 2)]
    else:      # the music that the sound engine will write: its grid is exact
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'sound')); import composer; p = pathlib.Path(film) / 'sound.json'; L = q.get('music') or (json.loads(p.read_text('utf8')).get('music') if p.exists() else None) or []
        for m in L:
            if m.get('file') or not m.get('mood'): continue
            M = composer.MOODS[m['mood']]; d = m['to'] - m['from']; B = M['beats']; n = max(1, round(d * m.get('bpm', M['bpm']) / 60 / B)); O += [[m['from'] + i * d / (n * B), int(i % B == 0)] for i in range(n * B)]
        if not O: raise SystemExit('"beat" needs a "file" of music, "bpm", or a sound.json with music that has a "mood"')
    return sorted([round(t, 4), b] for t, b in O if t >= -.01)
def near(t, G, room, bar=False):
    """The beat for a moment, if one lies close enough."""
    L = [b for b in G if b[1]] if bar else G; b = min(L, key=lambda b: abs(b[0] - t), default=None); return b[0] if b and abs(b[0] - t) <= room else t


if __name__ == '__main__':
    m = measure(sys.argv[1]); print(f"{m['bpm']} beats a minute, sure {m['sure']}, first bars at", [b for i, b in enumerate(m['beats']) if (i - m['first']) % 4 == 0][:12])
