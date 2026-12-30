"""Takes a film apart, picture by picture: cuts and soft changes, the camera (zoom, turn, slide and how it eases), every thing that appears, leaves or moves by itself,
effects on the whole picture (flash, shake, blur, colour split, grain, dark edge) and the beats of the sound. Numbers and small pictures to look at; nothing of the film is reused.
study(film) -> dict; compare(film, [others]) says in words what is slower, emptier or stiffer than in the others."""
import json, math, pathlib, subprocess, sys
import cv2
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import compose as C
W = 384


def read(p, a, b, fps, w=W):
    """Pictures one after another, small, in colour."""
    i = C.info(str(p)); h = max(2, round(i['h'] * w / i['w'] / 2) * 2)
    q = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(a), '-i', str(p), '-t', str(b - a), '-vf', f'fps={fps},scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], stdout=subprocess.PIPE); n = w * h * 3
    while len(r := q.stdout.read(n)) == n: yield np.frombuffer(r, np.uint8).reshape(h, w, 3)
    q.wait()


def beats(p, a, b):
    """Times and strength of hits in the sound (sudden rise of energy over all pitches)."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-i', str(p), '-t', str(b - a), '-vn', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout; x = np.frombuffer(r, np.int16).astype(np.float32) / 32768
    if len(x) < 8000: return [], None
    n = 512; h = 160; k = 1 + (len(x) - n) // h; w = np.hanning(n).astype(np.float32); S = np.concatenate([np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, n)[i * h:min(k, i + 4000) * h:h] * w)) for i in range(0, k, 4000)]); S = np.log1p(40 * S)
    d = np.maximum(0, S[3:] - S[:-3]).mean(1); m = np.convolve(d, np.ones(101) / 101, 'same'); s = d.std() + 1e-6; O = [i for i in range(5, len(d) - 5) if d[i] == d[i - 5:i + 6].max() and d[i] > m[i] + 2.2 * s]; T = [round((i + 3) * h / 16000 + a, 2) for i in O]
    return T, float(20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9))


def camera(P, Q, pts):
    """The movement of the whole picture between two pictures: 2x3 matrix from P to Q, and how much of the picture follows it."""
    if pts is None or len(pts) < 12: return None, 0.
    q, ok, _ = cv2.calcOpticalFlowPyrLK(P, Q, pts, None, winSize=(17, 17), maxLevel=3); ok = ok.ravel() == 1
    if ok.sum() < 10: return None, 0.
    M, inl = cv2.estimateAffinePartial2D(pts[ok], q[ok], method=cv2.RANSAC, ransacReprojThreshold=.6, maxIters=300)
    return (M, float(inl.mean())) if M is not None else (None, 0.)


def study(p, a=0., b=0., fps=0):
    i = C.info(str(p)); b = min(b or i['dur'], i['dur']); fps = fps or min(30, round(i['fps'])); G0 = None; T = []; t = -1; H = None; keep = []; hist = []
    for F in read(p, a, b, fps):
        t += 1; g = cv2.cvtColor(F, cv2.COLOR_BGR2GRAY); h, w = g.shape; y = float(g.mean()); r = dict(y=y, blur=float(cv2.Laplacian(g, cv2.CV_32F).var()), cut=0., own=0., new=0., M=None, fit=0.)
        ed = cv2.Sobel(g[h // 4:-h // 4], cv2.CV_32F, 1, 0); r['split'] = 0.
        if G0 is not None:
            s0 = cv2.resize(G0, (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32); s1 = cv2.resize(g, (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32); r['cut'] = float(np.abs(s1 - s0).mean()); z = lambda q: (q - q.mean()) / (q.std() + 3); r['like'] = float((z(s0) * z(s1)).mean())
            pts = cv2.goodFeaturesToTrack(G0, 220, .01, 9); M, fit = camera(G0, g, pts)
            if M is not None and fit > .35:
                r['M'] = [math.hypot(M[0, 0], M[1, 0]), math.degrees(math.atan2(M[1, 0], M[0, 0])), float(M[0] @ [w / 2, h / 2, 1] - w / 2), float(M[1] @ [w / 2, h / 2, 1] - h / 2)]; r['fit'] = fit; X = cv2.warpAffine(F0, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
            else: X = F0
            d = cv2.blur(cv2.absdiff(X, F).max(2), (5, 5)); d[:6] = 0; d[-6:] = 0; d[:, :6] = 0; d[:, -6:] = 0; m = d > 14 + .08 * abs(y - y0) * 10; r['own'] = float(m.mean()); r['cells'] = np.packbits(cv2.resize(m.astype(np.uint8) * 255, (16, 9), interpolation=cv2.INTER_AREA) > 40).tobytes()
        T.append(r); G0 = g; F0 = F; y0 = y
    return digest(T, fps, a, beats(p, a, b), p, i)


def runs(m, gap):
    """Stretches where m is true; short holes are closed."""
    O = []; s = None; last = None
    for i, v in enumerate(m):
        if v:
            if s is None: s = i
            last = i
        elif s is not None and i - last > gap: O.append((s, last + 1)); s = None
    if s is not None: O.append((s, last + 1))
    return O


def digest(T, fps, a, sound, p, i):
    n = len(T); cut = np.array([r['cut'] for r in T]); like = np.array([r.get('like', 1.) for r in T]); own = np.array([r['own'] for r in T]); y = np.array([r['y'] for r in T]); K = []
    for k in range(1, n):
        e = np.r_[cut[max(0, k - 5):k], cut[k + 1:k + 6]]
        if cut[k] > 8 and like[k] < .8 and cut[k] > 2.4 * (np.median(e) + 1) and (not K or k - K[-1] > .2 * fps): K.append(k)
    z = np.zeros((n, 4)); z[:, 0] = 1; ok = np.zeros(n, bool)
    for k, r in enumerate(T):
        if r['M'] and k not in K: z[k] = r['M']; ok[k] = True
    sm = lambda v, w: np.convolve(np.pad(v, w, 'edge'), np.ones(2 * w + 1) / (2 * w + 1), 'valid'); zoom = sm(np.log(z[:, 0]) * fps * 100, 2); turn = sm(z[:, 1] * fps, 2); sx = sm(z[:, 2] * fps / W * 100, 2); sy = sm(z[:, 3] * fps / W * 100, 2); speed = np.sqrt(sx ** 2 + sy ** 2) + np.abs(zoom) * .5 + np.abs(turn) * .8
    # things that move by themselves: when a new place of the picture begins to change, something new happens
    grid = np.zeros((n, 144), bool)
    for k, r in enumerate(T):
        if 'cells' in r: grid[k] = np.unpackbits(np.frombuffer(r['cells'], np.uint8))[:144]
    for k in K: grid[k] = False
    E = []; quiet = np.zeros(144) + fps
    for k in range(n):
        new = grid[k] & (quiet > .3 * fps); quiet = np.where(grid[k], 0, quiet + 1)
        if new.sum() >= 2 and k not in K:
            c = np.flatnonzero(new); cx, cy = (c % 16).mean() / 15, (c // 16).mean() / 8
            if E and k - E[-1]['k'] <= .12 * fps: E[-1]['cells'] += int(new.sum()); continue
            E.append(dict(k=k, t=round(k / fps + a, 2), cells=int(new.sum()), at=[round(cx, 2), round(cy, 2)]))
    fl = [k for k in range(2, n - 2) if y[k] - max(y[k - 2], min(y[k + 2:k + 8], default=999)) > 22]; shots = []; B = [0, *K, n]
    for s, e in zip(B, B[1:]):
        q = slice(s + 1, max(s + 2, e - 1)); g = ok[q]; v = speed[q]; third = max(1, len(v) // 3); c = [float(v[j * third:(j + 1) * third].mean()) for j in range(3)] if len(v) >= 3 else [0, 0, 0]; ev = [x for x in E if s <= x['k'] < e]
        shots.append(dict(t=round(s / fps + a, 2), s=round((e - s) / fps, 2), zoom=round(float(zoom[q].mean()), 1), slide=[round(float(sx[q].mean()), 1), round(float(sy[q].mean()), 1)], turn=round(float(turn[q].mean()), 1), speed=round(float(v.mean()), 1), peak=round(float(v.max(initial=0)), 1), curve=[round(x, 1) for x in c], own=round(float(own[q].mean()), 3), events=len(ev), still=round(float(((v < .4) & (own[q] < .004)).mean()), 2)))
    S = np.array([x['s'] for x in shots]); dur = n / fps; hits, lufs = sound; vis = sorted([k / fps + a for k in K] + [e['t'] for e in E if e['cells'] >= 6]); near = lambda A, B2, d: float(np.mean([min((abs(x - v) for v in B2), default=9) < d for x in A])) if len(A) else 0.
    pk = [k for k in range(3, n - 3) if speed[k] > 40 and speed[k] == speed[k - 3:k + 4].max()]
    active = own > .004; calm = runs(~active & (speed < .5), 2); longest = max([(e - s) / fps for s, e in calm], default=0.); every = np.diff([0, *[v - a for v in vis], dur])
    return dict(film=pathlib.Path(p).name, seconds=round(dur, 1), fps=fps, size=[i['w'], i['h']], cuts=len(K), shot=dict(short=round(float(np.percentile(S, 20)), 2), middle=round(float(np.median(S)), 2), long=round(float(np.percentile(S, 80)), 2)),
        events=len(E), events_a_second=round((len(E) + len(K)) / dur, 2), longest_without=round(float(every.max(initial=0)), 1), still_share=round(float(((speed < .4) & (own < .004)).mean()), 2), longest_still=round(longest, 1), camera_moves=round(float((speed > 1).mean()), 2), camera_speed=round(float(np.median(speed[speed > 1])) if (speed > 1).any() else 0., 1), fast_moves=len(pk), own_share=round(float(own.mean()), 3), moving_at_once=round(float(grid.mean()), 3), flashes=len(fl),
        hits_a_second=round(len(hits) / dur, 2), cuts_on_hits=round(near([k / fps + a for k in K], hits, .1), 2), loudness=lufs, shots=shots, happens=[{k: v for k, v in e.items() if k != 'k'} for e in E], cut_times=[round(k / fps + a, 2) for k in K], hits=hits, _speed=[round(float(v), 1) for v in speed], _own=[round(float(v), 3) for v in own])


def words_of(r):
    s = r['shot']; f = r['shots']; big = sorted(r['shots'], key=lambda x: -x['events'] / max(.5, x['s']))[:3]
    return (f"{r['film']}: {r['seconds']} s. {r['cuts']} hard cuts, usual shot {s['middle']} s ({s['short']} to {s['long']}). The camera moves {r['camera_moves']:.0%} of the time, usual speed {r['camera_speed']} % of the width a second, {r['fast_moves']} fast flights ({r['fast_moves'] / r['seconds'] * 60:.0f} a minute). "
        f"Still pictures {r['still_share']:.0%}, longest {r['longest_still']} s. Something new {r['events_a_second']} times a second, never more than {r['longest_without']} s apart; {r['moving_at_once']:.0%} of the picture moves by itself. Sound: {r['hits_a_second']} hits a second, {r['cuts_on_hits']:.0%} of the cuts on one. "
        f"Busiest: " + ', '.join(f"{x['t']} s" for x in big) + '.')


def compare(m, R):
    """What a film lacks beside the references. Empty: the rhythm fits."""
    med = lambda k: float(np.median([r[k] for r in R])); O = []; fl = lambda r: r['fast_moves'] / r['seconds'] * 60
    if m['camera_moves'] < med('camera_moves') - .12: O.append(f"the camera moves only {m['camera_moves']:.0%} of the time, there {med('camera_moves'):.0%}: use a world, or zoom and drift in every shot")
    if m['still_share'] > med('still_share') + .05: O.append(f"{m['still_share']:.0%} still pictures, there {med('still_share'):.0%}")
    if m['longest_still'] > med('longest_still') + .8: O.append(f"stands still for {m['longest_still']} s, there {med('longest_still')} s at most")
    if m['events_a_second'] < .65 * med('events_a_second'): O.append(f"something new only {m['events_a_second']} times a second, there {med('events_a_second')}: more layers that come on words")
    if m['longest_without'] > med('longest_without') + 1.5: O.append(f"nothing new for {m['longest_without']} s, there {med('longest_without')} s")
    if fl(m) < .5 * np.median([fl(r) for r in R]): O.append(f"{fl(m):.0f} fast flights a minute, there {np.median([fl(r) for r in R]):.0f}")
    return O or ['the rhythm fits: camera, new things and calm are like in the reference']


if __name__ == '__main__':
    import argparse; q = argparse.ArgumentParser(); q.add_argument('film'); q.add_argument('--out'); q.add_argument('--a', type=float, default=0); q.add_argument('--b', type=float, default=0); v = q.parse_args(); r = study(v.film, v.a, v.b)
    if v.out: pathlib.Path(v.out).write_text(json.dumps(r))
    print(json.dumps({k: x for k, x in r.items() if k not in ('shots', 'happens', 'cut_times', 'hits') and k[0] != '_'}))
