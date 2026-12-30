"""One picture of the edited film at any time: reads the clips, moves, grades, cuts out, blends and joins them. Everything depends on the time alone, so parts can be drawn side by side."""
import functools, json, math, pathlib, subprocess, sys
import cv2
import numpy as np
cv2.setNumThreads(1)
HERE = pathlib.Path(__file__).resolve().parent; F4 = np.float32
clip01 = lambda x: min(1., max(0., x)); smooth = lambda x: x * x * (3 - 2 * x)
def spring(x): return 1 - math.exp(-6.5 * x) * math.cos(9 * x) if x < 1 else 1.
EASE = dict(linear=lambda x: x, smooth=smooth, soft=lambda x: .5 - .5 * math.cos(math.pi * x), out=lambda x: 1 - (1 - x) ** 3, expo=lambda x: 1. if x >= 1 else 1 - 2 ** (-9 * x), spring=spring, **{'in': lambda x: x ** 3, 'inout': lambda x: 4 * x ** 3 if x < .5 else 1 - (2 - 2 * x) ** 3 / 2})
PHOTO = ('.jpg', '.jpeg', '.png', '.webp', '.tif', '.bmp', '.svg')
def h01(*k): return (math.sin(sum(v * p for v, p in zip(k, (127.1, 311.7, 74.7)))) * 43758.5453) % 1
def wave(t, k):      # a hand that holds a camera: slow, never the same
    return .6 * math.sin(t * 1.7 + 9 * h01(k, 1)) + .3 * math.sin(t * 3.1 + 9 * h01(k, 2)) + .15 * math.sin(t * 6.3 + 9 * h01(k, 3))


@functools.lru_cache(None)
def info(p):
    if p.lower().endswith('.svg'): x = picture(p); return dict(w=x.shape[1], h=x.shape[0], fps=30., dur=0., alpha=True, sound=False)
    J = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-of', 'json', '-show_streams', '-show_format', p], capture_output=True, text=True, encoding='utf8').stdout or '{}'); v = next((s for s in J.get('streams', []) if s['codec_type'] == 'video'), None)
    if not v: raise SystemExit(f'{p} has no picture')
    n, d = (int(x) for x in v.get('avg_frame_rate', '30/1').split('/')); sar = v.get('sample_aspect_ratio', '1:1'); a, b = (int(x) for x in sar.split(':')) if ':' in sar and not sar.startswith('0') else (1, 1); w, h = v['width'] * a / b, v['height']; r = abs(int(next((q['rotation'] for q in v.get('side_data_list', []) if 'rotation' in q), 0)))
    if r in (90, 270): w, h = h, w
    return dict(w=round(w), h=h, fps=min(60., n / d) if d and n else 30., dur=float(v.get('duration') or J['format'].get('duration') or 0), alpha=v.get('pix_fmt', '') in ('argb', 'rgba', 'bgra', 'yuva420p', 'yuva444p10le', 'yuva444p12le'), sound=any(s['codec_type'] == 'audio' for s in J['streams']))


def picture(p, color=''):
    if p.lower().endswith('.svg'): sys.path.insert(0, str(HERE.parent / 'media')); import graphics; return graphics.raster(p, 1600, color)
    x = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_UNCHANGED)
    if x is None: raise SystemExit(f'{p} cannot be opened as a picture')
    if x.dtype == np.uint16: x = (x >> 8).astype(np.uint8)
    if x.ndim == 2: x = cv2.cvtColor(x, cv2.COLOR_GRAY2BGR)
    return x


class Clip:
    """Pictures of a file at source times that only go forward."""
    def __init__(s, p, w, h, gray=False):
        s.p, s.w, s.h, s.gray, s.still, s.proc, s.k, s.last, s.pair = p, max(2, int(w)), max(2, int(h)), gray, p.lower().endswith(PHOTO), None, -1, None, None
        if s.still: x = picture(p); s.alpha = x.shape[2] == 4; s.last = cv2.resize(x, (s.w, s.h), interpolation=cv2.INTER_AREA if s.w < x.shape[1] else cv2.INTER_CUBIC)
        else: s.i = info(p); s.alpha = s.i['alpha'] and not gray; s.n = 1 if gray else 4 if s.alpha else 3
    def open(s, k):
        s.close(); f = s.i['fps']; pre = [] if k <= 0 else ['-ss', f'{(k - .5) / f:.5f}']; vf = f'yadif=deint=interlaced,fps={f},scale={s.w}:{s.h}:flags=area+accurate_rnd' + ('' if s.alpha or s.gray else ':out_range=pc')
        s.proc = subprocess.Popen(['ffmpeg', '-v', 'error', *pre, '-i', s.p, '-vf', vf, '-an', '-sn', '-f', 'rawvideo', '-pix_fmt', 'gray' if s.gray else 'bgra' if s.alpha else 'bgr24', '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1 << 22); s.k = k - 1
    def step(s):
        n = s.w * s.h * s.n; b = s.proc.stdout.read(n)
        if len(b) < n: return False
        s.last = np.frombuffer(b, np.uint8).reshape(s.h, s.w, s.n) if s.n > 1 else np.frombuffer(b, np.uint8).reshape(s.h, s.w); s.k += 1; return True
    def go(s, k):
        k = max(0, k)
        if s.proc is None or k < s.k or k > s.k + 90: s.open(k)
        while s.k < k:
            if not s.step(): break      # behind the end: the last picture stays
        if s.last is None: s.open(max(0, int(s.i['dur'] * s.i['fps']) - 3)); [None for _ in iter(s.step, False)]
        if s.last is None: raise SystemExit(f'{s.p}: no picture at second {k / s.i["fps"]:.1f}')
        return s.last
    def at(s, t, speed=1., out_fps=30.):
        if s.still: return s.last
        x = t * s.i['fps']; per = speed * s.i['fps'] / out_fps
        if per < .75 and not s.gray and not s.alpha and s.i['dur'] > .2: return s.between(x)
        if per >= 2.4 and not s.gray and not s.alpha:      # fast: the pictures that are passed over become motion blur
            k = int(x + .5); m = min(8, int(per)); L = [s.go(k - m + 1 + j).astype(np.uint16) for j in range(m)] if s.k <= k - m + 1 or s.proc is None else [s.go(k).astype(np.uint16)]; return (sum(L) // len(L)).astype(np.uint8)
        return s.go(int(x + .5))
    def between(s, x):
        """Slow motion: the pictures between two pictures, along the movement."""
        a, f = int(x), x - int(x)
        if s.pair is None or s.pair[0] != a:
            A = s.pair[2] if s.pair and s.pair[0] == a - 1 else s.go(a).copy(); B = s.go(a + 1).copy(); g = [cv2.cvtColor(cv2.resize(q, None, fx=.33, fy=.33, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for q in (A, B)]; D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); s.pair = (a, A, B, cv2.resize(D.calc(g[0], g[1], None), (s.w, s.h)) * 3.03, float(np.abs(g[0].astype(np.int16) - g[1]).mean()))
        _, A, B, V, far = s.pair
        if f < .02 or far > 45: return A if f < .5 else B      # a cut inside the clip is not mixed
        if not hasattr(s, 'xy'): s.xy = np.stack(np.meshgrid(np.arange(s.w, dtype=F4), np.arange(s.h, dtype=F4)), -1)
        P = lambda q, v: cv2.remap(q, s.xy + v, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return cv2.addWeighted(P(A, -f * V), 1 - f, P(B, (1 - f) * V), f, 0)
    def close(s):
        if s.proc: s.proc.stdout.close(); s.proc.kill(); s.proc.wait(); s.proc = None


# ---- colour. A grade is one matrix and one curve for each colour, so it costs almost nothing
LOOKS = {      # contrast, saturation, warmth, shadow tint (b g r), light tint, lift of black, gamma
    'none': {}, 'film': dict(con=1.08, sat=.94, sh=(6, 1, -4), li=(-7, 0, 5), lift=4), 'warm': dict(con=1.05, sat=1.02, sh=(-2, 0, 3), li=(-14, -1, 7), lift=3), 'cold': dict(con=1.08, sat=.82, sh=(9, 2, -6), li=(4, 1, -5), lift=2), 'mono': dict(con=1.16, sat=0, lift=2), 'archive': dict(con=1.02, sat=.12, sh=(-6, 1, 6), li=(-22, -3, 6), lift=12), 'noir': dict(con=1.32, sat=0, gam=.9), 'bleach': dict(con=1.24, sat=.52, sh=(3, 0, -2), li=(-4, 0, 2)), 'olive': dict(con=1.06, sat=.8, sh=(-5, 3, -1), li=(-9, 2, 0), lift=3), 'navy': dict(con=1.1, sat=.7, sh=(16, 2, -8), li=(-4, 0, 4)), 'tealorange': dict(con=1.12, sat=1.08, sh=(13, 4, -10), li=(-15, -1, 11), lift=2)}
def curve(g, a):
    """[3 curves], matrix from a look and the automatic part (black, white, balance)."""
    x = np.arange(256, dtype=F4) / 255; b, w = a.get('black', 0) / 255, a.get('white', 255) / 255; x0 = np.clip((x - b) / max(.2, w - b), 0, 1); C = []
    for i in range(3):
        y = np.clip(x0 * a.get('bal', (1, 1, 1))[i], 0, 1) ** (a.get('gam', 1.) * g.get('gam', 1.) / 2 ** g.get('light', 0.)); k = g.get('con', 1.); y = np.clip(y + (k - 1) * 1.6 * (y - .5) * (1 - np.abs(2 * y - 1) ** 2) * 1.4 if k >= 1 else .5 + (y - .5) * k, 0, 1); s, l = g.get('sh', (0, 0, 0))[i], g.get('li', (0, 0, 0))[i]; w1 = g.get('warmth', 0) * (-12, 0, 10)[i]
        y = y * 255 + s * (1 - y) ** 2 * np.minimum(1, y * 8 + .35) + l * y ** 1.5 + w1 * y + g.get('lift', 0) * (1 - y) ** 3; C.append(np.clip(y + .5, 0, 255).astype(np.uint8))
    s = g.get('sat', 1.); Y = np.array([.114, .587, .299], F4); M = np.eye(3, dtype=F4) * s + (1 - s) * Y[None]; return np.stack(C, -1)[None], M
def grade_of(v):
    if isinstance(v, str):
        if v not in LOOKS: raise SystemExit(f'No look "{v}". Looks: ' + ', '.join(LOOKS))
        return dict(LOOKS[v])
    return {**LOOKS[v.get('look', 'none')], **{k: q for k, q in v.items() if k != 'look'}} if v else {}
def paint(x, cm): C, M = cm; y = x if np.allclose(M, np.eye(3)) else cv2.transform(x, M); return cv2.LUT(y, C)
def level(p, a, b, crop=None):
    """What a clip needs so that it fits beside others: full black and white, no strong colour cast. Careful, never more than a third."""
    c = Clip(p, 160, 90); S = [c.go(int(t * c.i['fps'])).copy() for t in np.linspace(a, max(a, b - .1), 5)] if not c.still else [c.last]; c.close(); x = np.concatenate([s[..., :3].reshape(-1, 3) for s in S]).astype(F4); y = x @ np.array([.114, .587, .299], F4); lo, mid, hi = np.percentile(y, [1, 50, 99])
    if hi - lo < 25: return {}
    m = x[(y > 30) & (y < 225)]; m = m.mean(0) if len(m) > 50 else np.ones(3); bal = np.clip((m.mean() / np.maximum(m, 1)) ** .45, .93, 1.07); q = (np.clip(mid, 20, 200) - lo) / (hi - lo); gam = float(np.clip(1 + .35 * math.log(max(.05, q) / .4), .8, 1.12)); return dict(black=float(min(lo * .8, 26)), white=float(max(hi + 6, 190) if hi < 246 else 255), bal=[round(float(v), 3) for v in bal], gam=round(gam, 3))


SHADE = .8      # how dark the soft place behind text is
# ---- small tools
def over(A, B, a):
    """B on A with alpha 0..255 (one plane) or a number."""
    if np.isscalar(a): return cv2.addWeighted(A, 1 - a, B, a, 0) if a < .999 else B
    m = cv2.merge([a, a, a]); return cv2.add(cv2.multiply(A, 255 - m, scale=1 / 255), cv2.multiply(B, m, scale=1 / 255))
def blend(A, B, a, how):
    if how == 'screen': B = 255 - cv2.multiply(255 - A, 255 - B, scale=1 / 255)
    elif how == 'multiply': B = cv2.multiply(A, B, scale=1 / 255)
    elif how == 'add': B = cv2.add(A, B)
    elif how == 'light': a1 = A.astype(F4) / 255; b1 = B.astype(F4) / 255; B = (np.clip((1 - 2 * b1) * a1 ** 2 + 2 * b1 * a1, 0, 1) * 255).astype(np.uint8)
    return over(A, B, a)
def streak(x, k, axis=1): k = int(k) | 1; return x if k < 3 else cv2.blur(x, (k, 1) if axis else (1, k), borderType=cv2.BORDER_REFLECT)
def fringe(x, d, axis=1):      # red and blue part a little, as in a fast lens
    d = int(d)
    if abs(d) < 1: return x
    b, g, r = cv2.split(x); return cv2.merge([np.roll(b, d, axis), g, np.roll(r, -d, axis)])
def roll(x, dx, dy=0):
    """The picture shifted, with its mirror beside it: no black edge in a whip."""
    h, w = x.shape[:2]; return cv2.warpAffine(x, F4([[1, 0, dx], [0, 1, dy]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
def zoomed(x, z, r=0., cx=.5, cy=.5): h, w = x.shape[:2]; M = cv2.getRotationMatrix2D((w * cx, h * cy), r, z); return cv2.warpAffine(x, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
def soft(x, s): return x if s < .4 else cv2.GaussianBlur(x, (0, 0), s) if s < 4 else cv2.resize(cv2.GaussianBlur(cv2.resize(x, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), s / 4), (x.shape[1], x.shape[0]), interpolation=cv2.INTER_LINEAR)
@functools.lru_cache(16)
def cloud(w, h, seed, fine=1.):
    """Even noise from 0 to 1, for ink, brush and burning edges."""
    R = np.random.default_rng(seed); O = np.zeros((h, w), F4)
    for i, g in enumerate((1., .5, .28, .16, .08)): n = max(2, int(3 * fine * 2 ** i)); O += g * cv2.resize(R.random((max(2, n * h // w + 2), n + 2)).astype(F4), (w, h), interpolation=cv2.INTER_CUBIC)
    lo, hi = np.percentile(O, [.5, 99.5]); return np.clip((O - lo) / (hi - lo), 0, 1)
@functools.lru_cache(16)
def brush(w, h, seed):
    """A mask that is painted in by strokes: the time (0..1) at which every point is covered."""
    y, x = np.mgrid[0:h, 0:w].astype(F4); R = np.random.default_rng(seed); n = 5; o = np.full((h, w), 1.2, F4); hair = cv2.resize(R.random((h // 3 + 1, 14)).astype(F4), (w, h), interpolation=cv2.INTER_LINEAR); wob = cloud(w, h, seed + 7, 2.)
    for i in range(n):
        c = (i + .5) / n * h + R.uniform(-.03, .03) * h; d = np.abs(y - c + (x / w - .5) * R.uniform(-.12, .12) * h + (wob - .5) * .1 * h) / (h / n * .82); u = x / w if i % 2 == 0 else 1 - x / w; t = (i + u * 1.25 + .5 * hair * u) / (n + .75); o = np.minimum(o, np.where(d < 1 - .25 * hair, t, 1.2))
    return np.minimum(o, .96 + .04 * wob).astype(F4)


# ---- from one shot to the next. p runs from 0 to 1, the cut lies at .5; k is the size of the picture against 1920
def t_dissolve(A, B, p, k, e): return over(A, B, smooth(p))
def t_dip(A, B, p, k, e): c = np.full_like(A, e.get('color', 0)); return over(A, c, smooth(p * 2)) if p < .5 else over(c, B, smooth(p * 2 - 1))
def t_flash(A, B, p, k, e): x = A if p < .35 else B; a = p / .35 if p < .35 else 1 - (p - .35) / .65; return cv2.convertScaleAbs(x, alpha=1 + .9 * a * a, beta=110 * a * a)
def t_whip(A, B, p, k, e):
    d = e.get('to', 'left'); ax = 1 if d in ('left', 'right') else 0; s = -1 if d in ('left', 'up') else 1; n = A.shape[1] if ax else A.shape[0]; q = EASE['inout'](p); v = 1 - abs(2 * p - 1); o = 1.0 * n; x = roll(A, *((s * q * o, 0) if ax else (0, s * q * o))) if p < .5 else roll(B, *((s * (q - 1) * o, 0) if ax else (0, s * (q - 1) * o))); return fringe(streak(x, 260 * k * v ** 1.5, ax), 9 * k * v, ax)
def t_push(A, B, p, k, e): d = e.get('to', 'left'); w, h = A.shape[1], A.shape[0]; q = EASE['inout'](p); v = 4 * p * (1 - p); X = np.concatenate([A, B] if d in ('left', 'up') else [B, A], 1 if d in ('left', 'right') else 0); ax = d in ('left', 'right'); u = q if d in ('left', 'up') else 1 - q; n = w if ax else h; i = int(u * n); x = X[:, i:i + w] if ax else X[i:i + h]; return streak(x, 90 * k * v * v, int(ax))
def t_zoom(A, B, p, k, e):
    s = -1 if e.get('to') == 'out' else 1; v = 1 - abs(2 * p - 1); x = zoomed(A, 1 + s * .45 * (2 * p) ** 3 * (1 if s > 0 else .6)) if p < .5 else zoomed(B, 1 - s * .34 * (2 - 2 * p) ** 3 if s > 0 else 1 + .45 * (2 - 2 * p) ** 3); m = 4 if v > .15 else 1; return fringe(functools.reduce(lambda a, i: cv2.addWeighted(a, i / (i + 1), zoomed(x, 1 + .028 * i * v), 1 / (i + 1), 0), range(1, m), x), 5 * k * v)
def t_tilt(A, B, p, k, e): s = 1 if e.get('to') != 'left' else -1; v = 1 - abs(2 * p - 1); x = zoomed(A, 1 + .5 * (2 * p) ** 2.4, s * 11 * (2 * p) ** 2.4) if p < .5 else zoomed(B, 1 + .5 * (2 - 2 * p) ** 2.4, -s * 11 * (2 - 2 * p) ** 2.4); return fringe(soft(x, 26 * k * v ** 2), 4 * k * v)
def masked(A, B, T, p, edge, color=None):
    a = np.clip((p * (1 + edge) - T) / edge, 0, 1); x = over(A, B, (a * 255).astype(np.uint8))
    if color is not None: g = np.clip(1 - np.abs(a - .45) / .45, 0, 1) * (a > .001); x = over(x, np.full_like(x, color), (g * 235).astype(np.uint8))
    return x
def t_ink(A, B, p, k, e): h, w = A.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(F4); r = np.hypot((x / w - e.get('x', .5)) * 1.6, y / h - e.get('y', .5)) / 1.02; return masked(A, B, np.clip(.58 * r + .42 * cloud(w, h, e.get('seed', 3), 1.6), 0, 1), smooth(p), .05)
def t_brush(A, B, p, k, e): h, w = A.shape[:2]; return masked(A, B, brush(w, h, e.get('seed', 2)), p, .035)
def t_burn(A, B, p, k, e):
    """Fire eats the picture: brown, then a thin glowing rim, then the next picture."""
    h, w = A.shape[:2]; T = cloud(w, h, e.get('seed', 5), 1.3) * .88 + .04; q = p * 1.16; d = (T - q + .06); x = over(A, B, (np.clip(-d / .006 + .5, 0, 1) * 255).astype(np.uint8)); ch = np.clip(1 - np.maximum(d, 0) / .07, 0, 1) * (d > 0) * min(1, p * 8); x = cv2.multiply(x, cv2.merge([1 - .97 * ch, 1 - .92 * ch, 1 - .8 * ch]), dtype=cv2.CV_8U); g = np.exp(-(d / .0065) ** 2) * min(1, p * 8) * min(1, (1 - p) * 8); G = cv2.merge([g * 70, g * 190, g * 255]); G = G + cv2.GaussianBlur(G, (0, 0), 9 * k) * np.float32([.2, .6, 1.3]); return cv2.add(x, np.clip(G, 0, 255).astype(np.uint8))
def t_paper(A, B, p, k, e):
    """A torn paper edge runs over the picture."""
    h, w = A.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(F4); c = cloud(w, h, e.get('seed', 4), 5.); T = np.clip((x / w + .12 * y / h) / 1.12 * .9 + .1 * cv2.resize(cv2.resize(c, (w // 3, h)), (w, h)), 0, 1); q = EASE['soft'](p); a = np.clip((q * 1.12 - T) / .004, 0, 1); b = np.clip((q * 1.12 + .012 * (.4 + c) - T) / .004, 0, 1); s = np.clip((q * 1.12 + .05 - T) / .05, 0, 1); x = cv2.multiply(A, cv2.merge([1 - .45 * s] * 3), dtype=cv2.CV_8U); x = over(x, np.full_like(x, (222, 232, 238)), (b * 255).astype(np.uint8)); return over(x, B, (a * 255).astype(np.uint8))
def t_leak(A, B, p, k, e):
    h, w = A.shape[:2]; x = over(A, B, smooth(clip01((p - .25) / .5))); v = math.sin(math.pi * p) ** 1.5; y, u = np.mgrid[0:27, 0:48].astype(F4); g = np.exp(-((u / 48 - (1.3 * p - .15)) ** 2) / .05 - ((y / 27 - .45) ** 2) / .5) + .6 * np.exp(-((u / 48 - (1.1 - p)) ** 2) / .02); L = cv2.resize(np.clip(np.stack([g * 40, g * 120, g * 255], -1) * v, 0, 255).astype(np.uint8), (w, h), interpolation=cv2.INTER_CUBIC); return 255 - cv2.multiply(255 - x, 255 - L, scale=1 / 255)
def t_glitch(A, B, p, k, e):
    x = (A if p < .5 else B).copy(); v = 1 - abs(2 * p - 1); f = int(p * 9); h = x.shape[0]
    for i in range(9): a = int(h01(f, i, 1) * h); b = a + int(h * .03 + h01(f, i, 2) * h * .12); x[a:b] = np.roll(x[a:b], int((h01(f, i, 3) - .5) * 260 * k * v), 1)
    return fringe(x, 16 * k * v)
def t_wipe(A, B, p, k, e): h, w = A.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(F4); d = e.get('to', 'right'); T = {'right': x / w, 'left': 1 - x / w, 'down': y / h, 'up': 1 - y / h}[d] * .96 + .02; return masked(A, B, T + (y / h - .5) * e.get('slant', .12) * (d in ('left', 'right')), EASE['inout'](p), .008)
JOIN = {k[2:]: v for k, v in list(globals().items()) if k.startswith('t_')}; LENGTH = dict(dissolve=.6, dip=.7, flash=.35, whip=.42, push=.55, zoom=.45, tilt=.4, ink=1.1, brush=.9, burn=.9, paper=.8, leak=.9, glitch=.3, wipe=.6)


class Film:
    """P is a finished plan from edit.py: every shot and every layer has t0, t1 and a file."""
    def __init__(s, P, k=1.):
        s.P = P; s.W, s.H = (int(round(v * k / 2)) * 2 for v in P['size']); s.k = s.W / 1920 if s.W >= s.H else s.W / 1080; s.fps = P['fps']; s.C = {}; s.G = {}
        s.grain = None
        if P.get('grain', .35) > 0: R = np.random.default_rng(1); s.grain = [cv2.merge([cv2.GaussianBlur(np.clip(R.normal(128, 34, (s.H, s.W)), 0, 255).astype(np.uint8), (0, 0), max(.5, .8 * s.k))] * 3) for _ in range(6)]
        y, x = np.mgrid[0:s.H, 0:s.W].astype(F4); v = P.get('vignette', .22); r = ((x / s.W - .5) ** 2 + (y / s.H - .5) ** 2) * 2; s.vig = cv2.merge([(255 * (1 - v * np.clip(r, 0, 1) ** 1.3)).astype(np.uint8)] * 3) if v else None
    def close(s): [c.close() for c in s.C.values()]; s.C.clear()
    def tidy(s, t):      # clips that are over give their memory back
        for q in [q for q, c in s.C.items() if q[1] < t - 1.5]: s.C.pop(q).close()

    def source(s, e, t, w, h):
        """The picture of one shot or layer at film time t, as large as its box. Returns (picture, alpha or None, mask of the person or None)."""
        u = t - e['t0']; d = max(1e-3, e['t1'] - e['t0']); q = clip01(u / d); T = e.get('file')
        if not T: return np.full((h, w, 3), e.get('color', (12, 12, 14)), np.uint8), None, None
        if T.endswith('.json'):      # a world of layers with its own camera
            import world; key = (e['id'], e['t1'], T, w); c1 = s.C.get(key)
            if c1 is None: c1 = s.C[key] = world.World(json.loads(pathlib.Path(T).read_text('utf8')), w, h, s.fps)
            return c1.at(max(0., u)), None, None
        still = T.lower().endswith(PHOTO); iw, ih = (s.dim(T) if still else (info(T)['w'], info(T)['h'])); c = e.get('crop') or (0, 0, 0, 0); cw, ch = iw * (1 - c[0] - c[2]), ih * (1 - c[1] - c[3]); z0, z1 = e.get('zoom', (1, 1)); fit = e.get('fit', 'cover'); base = (max if fit == 'cover' else min)(w / cw, h / ch); big = max(z0, z1) * (1.04 if e.get('shake') else 1); sc = min(base * big, 3 if still else 2.2); W, H = max(2, round(iw * sc)), max(2, round(ih * sc)); W, H = (min(W, iw * 2), min(H, ih * 2)) if not still else (W, H)
        key = (e['id'], e['t1'], T); c1 = s.C.get(key)
        if c1 is None: c1 = s.C[key] = Clip(T, W, H)
        st, v = s.time(e, u); x = c1.at(st, v, s.fps); f = EASE[e.get('ease', 'soft')](q); z = (z0 * (z1 / z0) ** f) * (1.03 if e.get('shake') else 1); g = c1.w / iw; at = e.get('at') or (.5, .5); a0, a1 = at if hasattr(at[0], '__len__') else (at, at); fx, fy = a0[0] + (a1[0] - a0[0]) * f, a0[1] + (a1[1] - a0[1]) * f; m = base * z / g
        if e.get('shake'): fx += .004 * e['shake'] * wave(t, 1); fy += .005 * e['shake'] * wave(t, 2)
        X, Y = c1.w * (c[0] + (1 - c[0] - c[2]) * fx), c1.h * (c[1] + (1 - c[1] - c[3]) * fy)
        if fit == 'cover':      # the focus point goes to the middle as far as the picture reaches
            hw, hh = w / m / 2, h / m / 2; X = min(max(X, c1.w * c[0] + hw), c1.w * (1 - c[2]) - hw) if c1.w * (1 - c[0] - c[2]) > 2 * hw else c1.w * (c[0] + 1 - c[2]) / 2; Y = min(max(Y, c1.h * c[1] + hh), c1.h * (1 - c[3]) - hh) if c1.h * (1 - c[1] - c[3]) > 2 * hh else c1.h * (c[1] + 1 - c[3]) / 2
        r = math.radians(e.get('turn', 0) + (.25 * e['shake'] * wave(t, 3) if e.get('shake') else 0)); co, si = m * math.cos(r), m * math.sin(r); M = F4([[co, -si, w / 2 - co * X + si * Y], [si, co, h / 2 - si * X - co * Y]]); flags = cv2.INTER_LINEAR
        plain = abs(m - 1) < 1e-4 and r == 0 and c1.w == w and c1.h == h; warp = lambda q, bm=cv2.BORDER_REPLICATE: q if plain else cv2.warpAffine(q, M, (w, h), flags=flags, borderMode=bm); a = None
        if c1.alpha: b = warp(x, cv2.BORDER_CONSTANT); x, a = b[..., :3], b[..., 3]
        elif fit == 'cover': x = warp(x)
        else:      # the whole picture, with itself large and soft behind it
            y = warp(x, cv2.BORDER_CONSTANT); fr = cv2.warpAffine(np.full(x.shape[:2], 255, np.uint8), M, (w, h)); bg = cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA) if fit != 'plain' else np.full((h, w, 3), e.get('ground', (14, 14, 16)), np.uint8)
            if fit != 'plain': n = max(w / c1.w, h / c1.h) * 1.15; bg = soft(cv2.warpAffine(x, F4([[n, 0, w / 2 - n * X], [0, n, h / 2 - n * Y]]), (w, h), borderMode=cv2.BORDER_REFLECT_101), 34 * s.k); bg = cv2.convertScaleAbs(bg, alpha=.42)
            x = over(bg, y, fr)
        if e['id'] not in s.G: s.G[e['id']] = curve(grade_of(e.get('grade')), e.get('auto', {})) if e.get('grade') or e.get('auto') else None
        if s.G[e['id']]: x = paint(x, s.G[e['id']])
        pm = None
        if e.get('mask'):
            km = (e['id'] + '#m', e['t1'], e['mask']); c2 = s.C.get(km)
            if c2 is None: c2 = s.C[km] = Clip(e['mask'], c1.w, c1.h, gray=True)
            pm = warp(c2.at(st - e.get('mask_from', 0)), cv2.BORDER_CONSTANT) if not c2.still else warp(c2.last[..., 0])
        return x, a, pm
    @functools.lru_cache(None)
    def dim(s, p): x = picture(p); return x.shape[1], x.shape[0]
    def time(s, e, u):
        """Film time inside a shot to source time, and the speed there. speed: number or [[part of the shot, speed], ...]"""
        v = e.get('speed', 1.); a = e.get('from', 0.)
        if not hasattr(v, '__len__'): return max(0., a + u * v), v
        d = e['t1'] - e['t0']; X = np.array([q[0] for q in v], float) * d; V = np.array([q[1] for q in v], float); g = np.linspace(0, d, 200); y = np.interp(g, X, V); S = np.concatenate([[0], np.cumsum((y[1:] + y[:-1]) / 2 * np.diff(g))]); uu = min(max(u, 0), d); return max(0., a + float(np.interp(uu, g, S)) + (u - uu) * float(np.interp(uu, X, V))), float(np.interp(uu, X, V))

    def shot(s, e, t):
        x, _, m = s.source(e, t, s.W, s.H); P = e.get('person') or {}
        if m is not None and P:
            bg = x; b = P.get('behind')
            if b == 'mono': bg = paint(bg, curve(LOOKS['mono'], {}))
            if P.get('blur'): bg = soft(bg, P['blur'] * s.k)
            if P.get('dim'): bg = cv2.convertScaleAbs(bg, alpha=1 - P['dim'])
            if isinstance(b, (list, tuple)): bg = np.full_like(x, b)
            if P.get('file'): bg = s.source(dict(e, file=P['file'], id=e['id'] + '#b', mask=None, zoom=P.get('zoom', (1.0, 1.06)), at=None, speed=1., **{'from': P.get('from', 0)}, crop=None, auto={}, grade=P.get('grade')), t, s.W, s.H)[0]
            if P.get('outline'): n, col = P['outline']; r = int(n * s.k) * 2 + 1; o = cv2.GaussianBlur(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r))), (0, 0), 1.2 * s.k); bg = over(bg if bg is not x else x.copy(), np.full_like(x, col), o)
            if P.get('shadow'): bg = over(bg, np.zeros_like(bg), cv2.convertScaleAbs(roll(soft(m, 30 * s.k), 18 * s.k, 14 * s.k), alpha=P['shadow']))
            x = over(bg, x, m)
        return x, m
    def main(s, t):
        L = s.P['main']; i = next((i for i, e in enumerate(L) if t < e['t1'] - 1e-6), len(L) - 1); e = L[i]
        for a, b in ((i - 1, i), (i, i + 1)):
            if a < 0 or b >= len(L): continue
            j = L[b].get('join')
            if j and abs(t - L[b]['t0']) < j['dur'] / 2 - 1e-6:
                p = (t - L[b]['t0']) / j['dur'] + .5; A, B = (s.shot(L[a], t)[0] if p < .5 or j['kind'] not in ('whip', 'zoom', 'tilt', 'glitch') else None), (s.shot(L[b], t)[0] if p >= .5 or j['kind'] not in ('whip', 'zoom', 'tilt', 'glitch') else None); return JOIN[j['kind']](A if A is not None else B, B if B is not None else A, p, s.k, j), None
        return s.shot(e, t)

    def layer(s, X, e, t):
        u, d = t - e['t0'], e['t1'] - e['t0']; bx = e.get('box') or (0, 0, 1, 1); w, h = max(2, round(bx[2] * s.W)), max(2, round(bx[3] * s.H)); x0, y0 = bx[0] * s.W, bx[1] * s.H; A = e.get('opacity', 1.); z = 1.; I, O = e.get('in', 'cut'), e.get('out', 'cut'); di, do = min(e.get('in_dur', .4), d / 2), min(e.get('out_dur', .3), d / 2); wipe = 1.
        for kind, q in ((I, clip01(u / di)), (O, clip01((d - u) / do))):
            f = EASE['expo'](q) if kind == I else EASE['out'](q); n, _, side = kind.partition('-')
            if n in ('fade', 'pop', 'slide', 'drop'): A *= clip01(q * (1.6 if n != 'fade' else 1))
            if n == 'pop': z *= .82 + .18 * (EASE['spring'](q) if kind == I else f)
            if n == 'slide': g = (1 - f) * .12 * s.W; x0 += {'left': -g, 'right': g}.get(side, 0); y0 += {'up': g, 'down': -g}.get(side or 'up', 0)
            if n == 'drop': y0 -= (1 - f) * .2 * s.H; z *= 1 + .1 * (1 - f)
            if n == 'wipe': wipe = min(wipe, f)
        if A < .004 or wipe < .004: return X
        x, a, _ = s.source(e, t, w, h); a = a.copy() if a is not None else np.full((h, w), 255, np.uint8)
        if wipe < 1: a[:, int(wipe * w):] = 0
        rd = int(e.get('radius', 0) * s.k)
        if rd: m = np.zeros((h, w), np.uint8); cv2.rectangle(m, (rd, 0), (w - rd - 1, h), 255, -1); cv2.rectangle(m, (0, rd), (w, h - rd - 1), 255, -1); [cv2.circle(m, c, rd, 255, -1, cv2.LINE_AA) for c in ((rd, rd), (w - rd - 1, rd), (rd, h - rd - 1), (w - rd - 1, h - rd - 1))]; a = cv2.min(a, m)
        b = int(e.get('border', 0) * s.k)
        if b: q = np.full((h + 2 * b, w + 2 * b, 3), e.get('border_color', (240, 244, 246)), np.uint8); q[b:b + h, b:b + w] = x; x = q; a = cv2.copyMakeBorder(a, b, b, b, b, cv2.BORDER_CONSTANT, value=255) if not rd else cv2.dilate(cv2.copyMakeBorder(a, b, b, b, b, cv2.BORDER_CONSTANT, value=0), np.ones((2 * b + 1, 2 * b + 1), np.uint8)); x0 -= b; y0 -= b; h, w = a.shape
        r = e.get('tilt', 0); full = (w, h) == (s.W, s.H) and abs(x0) < .5 and abs(y0) < .5 and z == 1 and not r
        if not full: M = cv2.getRotationMatrix2D((w / 2, h / 2), r, z); M[:, 2] += (x0, y0); x = cv2.warpAffine(x, M, (s.W, s.H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); a = cv2.warpAffine(a, M, (s.W, s.H), flags=cv2.INTER_LINEAR)
        if A < .999: a = cv2.convertScaleAbs(a, alpha=A)
        if e.get('shadow'): X = over(X, np.zeros_like(X), cv2.convertScaleAbs(roll(soft(a, 22 * s.k), 0, 14 * s.k), alpha=e['shadow']))
        if e.get('shade'): X = over(X, np.zeros_like(X), s.halo(a, e['shade'] * SHADE))
        return blend(X, x, a, e.get('blend', 'normal'))

    def halo(s, a, v):
        """A wide soft dark place around text, so that it can be read on any picture."""
        q = cv2.resize(a, (240, round(240 * s.H / s.W)), interpolation=cv2.INTER_AREA); n = 25; q = cv2.dilate(q, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n // 2 | 1))); q = cv2.GaussianBlur(q, (0, 0), 13); return cv2.resize(cv2.convertScaleAbs(q, alpha=v), (s.W, s.H), interpolation=cv2.INTER_LINEAR)
    def picture(s, t):
        L = [e for e in s.P['over'] if e['t0'] - 1e-6 <= t < e['t1'] - 1e-6]; hide = next((e for e in L if e.get('full')), None); X, m = (np.zeros((s.H, s.W, 3), np.uint8), None) if hide and hide.get('in', 'cut') == 'cut' and hide.get('out', 'cut') == 'cut' else s.main(t); top = X
        B = [e for e in L if e.get('behind')]; N = [e for e in L if not e.get('behind')]
        if B:
            for e in B: X = s.layer(X, e, t)
            if m is not None: X = over(X, top, m)
        G = [e for e in N if not e.get('card')]; K = [e for e in N if e.get('card')]
        for e in sorted(G, key=lambda e: e.get('layer', 0)): X = s.layer(X, e, t)
        if s.vig is not None: X = cv2.multiply(X, s.vig, scale=1 / 255)
        f = round(t * s.fps)
        if s.grain: g = s.grain[(f * 7) % 6]; X = cv2.addWeighted(X, 1, np.roll(g, (int(h01(f) * 97), int(h01(f, 5) * 113)), (0, 1)), s.P.get('grain', .35) * .16, -128 * s.P.get('grain', .35) * .16)
        for e in sorted(K, key=lambda e: e.get('layer', 0)): X = s.layer(X, e, t)
        for a, b, c in s.P.get('fades', []):      # black at the beginning and the end
            q = clip01((t - a) / (b - a)); v = q if c == 'in' else 1 - q if t >= a else 1
            if v < 1: X = cv2.convertScaleAbs(X, alpha=smooth(v))
        return X


def draw(P, a, b, out, k=1., crf=16):
    """Draws the pictures a to b (numbers) into a film file."""
    f = Film(P, k); q = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{f.W}x{f.H}', '-r', str(f.fps), '-i', '-', '-vf', 'scale=in_range=pc:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd', '-c:v', 'libx264', '-preset', 'veryfast' if k < 1 else 'medium', '-crf', str(crf), '-pix_fmt', 'yuv420p', '-threads', '2', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-video_track_timescale', '90000', str(out)], stdin=subprocess.PIPE)
    try:
        for n in range(a, b): t = n / f.fps; f.tidy(t); q.stdin.write(np.ascontiguousarray(f.picture(t)).tobytes())
    finally: f.close(); q.stdin.close(); q.wait()
    if q.returncode: raise SystemExit('ffmpeg could not write ' + str(out))
