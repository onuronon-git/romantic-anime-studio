"""Learns the style of a reference film: how long its shots are, its colours and its accent. Numbers only, no picture of it is used."""
import json, math, pathlib, subprocess
import cv2
import numpy as np
import compose as C
Y = np.array([.114, .587, .299], np.float32)


def frames(p, a, b, fps=8, w=160):
    i = C.info(str(p)); h = max(2, round(i['h'] * w / i['w'] / 2) * 2); r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-i', str(p), '-t', str(b - a), '-vf', f'fps={fps},scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout; return np.frombuffer(r, np.uint8).reshape(-1, h, w, 3)


def cuts(F, fps):
    """A cut: the picture and its colours change far more than just before and after."""
    g = np.stack([cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (32, 18), interpolation=cv2.INTER_AREA) for f in F]).astype(np.float32); d = np.abs(np.diff(g, axis=0)).mean((1, 2)); O = []
    for i in range(len(d)):
        n = np.r_[d[max(0, i - 4):i], d[i + 1:i + 5]]
        if d[i] > 9 and d[i] > 2.6 * (np.median(n) + 1) and (not O or i + 1 - O[-1] > .35 * fps): O.append(i + 1)
    # soft changes: two seconds later nothing of the picture is left, but there was no hard cut
    z = g.reshape(len(g), -1); z = (z - z.mean(1, keepdims=True)) / (z.std(1, keepdims=True) + 3); n = 2 * fps; c = np.array([float((z[i] * z[i + n]).mean()) for i in range(len(z) - n)]); W = []; i = 0
    while i < len(c):
        if c[i] < .3:
            j = i + int(c[i:i + n].argmin()); t = j + n // 2
            if all(abs(t - o) > 1.2 * n for o in O + W): W.append(t)
            i = j + n
        else: i += 1
    return sorted(o / fps for o in O), sorted(o / fps for o in W)


def tone(x):
    """Colours of many pixels as the numbers of a grade."""
    y = x @ Y; lo, mid, hi = np.percentile(y, [2, 50, 98]); c = x - y[:, None]; D = (y > lo + 4) & (y < lo + .3 * (hi - lo)); L = (y > lo + .55 * (hi - lo)) & (y < hi - 3); m = lambda q: c[q].mean(0) if q.sum() > 200 else np.zeros(3)
    chroma = float(np.sqrt((c ** 2).sum(1)).mean()); return dict(lo=float(lo), mid=float(mid), hi=float(hi), sh=m(D), li=m(L), chroma=chroma, spread=float(y.std()))


def accent(x):
    """The strongest pure colour of the graphics: (hex, share of the pictures)."""
    h = cv2.cvtColor(x[None].astype(np.uint8), cv2.COLOR_BGR2HSV)[0]; m = (h[:, 1] > 150) & (h[:, 2] > 120); s = float(m.mean())
    if s < .002: return None, s
    q = np.bincount(h[m, 0] // 6, minlength=30); k = int((q + np.roll(q, 1) * .5 + np.roll(q, -1) * .5).argmax()); z = m & (np.abs((h[:, 0].astype(int) // 6 - k + 15) % 30 - 15) <= 1); b = x[z]; b = b[np.argsort(h[z, 1].astype(int) + h[z, 2])[-max(20, len(b) // 3):]].mean(0); return '#%02X%02X%02X' % tuple(int(v) for v in b[::-1]), float(z.mean())


def learn(p, a=0, b=0):
    i = C.info(str(p)); b = min(b or i['dur'], a + 300); fps = 8; F = frames(p, a, b, fps)
    if len(F) < 16: raise SystemExit(f'{p}: too short to learn from')
    lum = F.max(3).max(0); rows = np.flatnonzero(np.percentile(lum, 95, axis=1) > 26); bar = max(int(rows[0]), F.shape[1] - 1 - int(rows[-1])) / F.shape[1] if len(rows) else 0.; f0, f1 = (int(rows[0]), int(rows[-1]) + 1) if len(rows) else (0, F.shape[1])
    H, W = cuts(F, fps); K = sorted(H + W); S = np.diff([0, *K, len(F) / fps]); x = F[::max(1, len(F) // 160), f0:f1:2, ::2].reshape(-1, 3).astype(np.float32); t = tone(x); move = np.abs(np.diff(F[:, f0:f1:3, ::3].astype(np.float32), axis=0)).mean((1, 2, 3))
    cr = t['chroma']; sat = 0. if cr < 4 else round(float(np.clip(cr / 24, .15, 1.2)), 2); mono = sat == 0
    sh, li = ([0, 0, 0], [0, 0, 0]) if mono else ([round(float(np.clip(v * .8, -18, 18)), 1) for v in t['sh']], [round(float(np.clip(v * .55, -24, 18)), 1) for v in t['li']])
    g = dict(con=round(float(np.clip(.8 + t['spread'] / 190, .95, 1.3)), 2), sat=sat, sh=sh, li=li, lift=round(float(np.clip(t['lo'] - 4, 0, 14)), 1), gam=round(float(np.clip(1 + .4 * math.log(.36 / max(.06, (t['mid'] - t['lo']) / max(30, t['hi'] - t['lo']))), .85, 1.35)), 2)); col, share = accent(x)
    q = [round(float(v), 1) for v in np.percentile(S, [20, 50, 80])]; return dict(learned_from=pathlib.Path(p).name, seconds=round(b - a, 1), shots=len(S), soft_changes=len(W), shot_length=dict(short=q[0], middle=q[1], long=q[2]), still_share=round(float((move < .35).mean()), 2), bars=round(bar, 3) if bar > .03 else 0, grade=g, accent=col, accent_share=round(share, 3))


def words_of(s):
    q = s['shot_length']; g = s['grade']; warm = lambda v: 'neutral' if max(abs(x) for x in v) < 3 else ['blue', 'green', 'red'][int(np.argmax(v))] if v[0] > 0 or v[2] <= v[1] else 'warm'
    return f"{s['shots']} shots in {s['seconds']:.0f} s: usual length {q['middle']} s (from {q['short']} to {q['long']}), {s['soft_changes']} of {s['shots'] - 1} changes are soft. Colours: {'black and white' if not g['sat'] else f'saturation {g['sat']}, shadows {warm(g['sh'])}, lights {warm(g['li'])}'}, contrast {g['con']}. Accent {s['accent'] or 'none'}." + (f" Black bars above and below: {s['bars']:.0%}." if s['bars'] else '')
