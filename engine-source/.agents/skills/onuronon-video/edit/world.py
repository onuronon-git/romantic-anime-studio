"""A composition with layers in depth, as in After Effects: photos, cut-out things, films, letters, paper, smoke and dust stand at different distances;
one camera drifts through a station and shoots to the next. Lens blur, colour split, motion blur and light belong to the camera. Every picture depends on the time alone.
Manual: references/world.md. A layer is placed as it is seen when the camera has arrived: "at" [x, y] from 0 to 1, "w" or "h" part of the picture, "z" depth (0 sharp, + behind, - in front)."""
import functools, json, math, pathlib, random
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import compose as C
F4 = np.float32; D = 1.6; FONTS = pathlib.Path(__file__).resolve().parent.parent / 'assets/fonts'; clip01 = C.clip01; smooth = C.smooth
FONT = dict(bold=('Montserrat-Variable.ttf', 800), wide=('Montserrat-Variable.ttf', 900), light=('Montserrat-Variable.ttf', 300), sans=('Inter-Variable.ttf', 600), tall=('Oswald-Bold.woff2', 0), poster=('Anton.woff2', 0), serif=('PlayfairDisplay-Variable.ttf', 700), italic=('PlayfairDisplay-Italic-Variable.ttf', 600), type=('SpecialElite.woff2', 0), slab=('ZillaSlab-Medium.woff2', 0), mono=('JetBrainsMono-Variable.ttf', 500), script=('MrDeHaviland.ttf', 0), hand=('Sacramento.ttf', 0), bn=('HindSiliguri-Bold.ttf', 0), bnserif=('NotoSerifBengali-Variable.ttf', 700))
GROUND = dict(paper=((172, 208, 214), 30), white=((222, 226, 228), 16), dark=((20, 18, 17), 13), black=((9, 8, 8), 6), navy=((44, 24, 14), 17), rust=((26, 32, 52), 17), parchment=((92, 152, 206), 40), slate=((44, 40, 36), 16), olive=((44, 62, 58), 18), red=((24, 20, 120), 24))
TONE = dict(mono=dict(con=1.28, sat=0, lift=3), cream=dict(con=1.22, sat=0, lift=6, li=(-34, -6, 4), sh=(-2, 2, 2)), green=dict(con=1.3, sat=0, lift=4, li=(-26, 2, -14)), sepia=dict(con=1.12, sat=0, lift=8, li=(-70, -24, 4), sh=(-10, 0, 8)), blue=dict(con=1.2, sat=0, li=(10, -4, -22), sh=(18, 4, -6)), film=dict(C.LOOKS['film']), color={}, faded=dict(con=1.05, sat=.45, lift=10, li=(-18, -2, 2)))
def hexc(v, d=(255, 255, 255)):
    if v is None: return d
    if isinstance(v, str) and v.startswith('#'): v = v.lstrip('#'); v = ''.join(c * 2 for c in v) if len(v) == 3 else v; return tuple(int(v[i:i + 2], 16) for i in (4, 2, 0))
    N = dict(white=(244, 248, 250), black=(14, 13, 12), cream=(196, 226, 232), red=(52, 48, 190), gold='gold', yellow=(30, 236, 232), blue=(200, 110, 40)); return N.get(v, d) if isinstance(v, str) else tuple(v)
def back(x, s=1.5): x -= 1; return 1 + x * x * ((s + 1) * x + s)
def expo(x): return 0. if x <= 0 else 1. if x >= 1 else (1 - 2 ** (-9 * x)) / (1 - 2 ** -9)
def soften(x, s):
    """Gaussian blur that costs the same for every strength: strong blur is made on a small copy."""
    if s < .45: return x
    if s < 3: return cv2.GaussianBlur(x, (0, 0), s)
    k = min(32, 2 ** int(math.log2(s / 1.5))); h, w = x.shape[:2]; a, b = max(2, w // k), max(2, h // k); return cv2.resize(cv2.GaussianBlur(cv2.resize(x, (a, b), interpolation=cv2.INTER_AREA), (0, 0), s / k), (w, h), interpolation=cv2.INTER_LINEAR)
def lay(X, x, a=None, how='normal'):
    """x has its alpha multiplied in already (4 planes). X is changed in place."""
    m = x[..., 3]; c = x[..., :3]
    if how in ('add', 'screen'): X[:] = cv2.add(X, c) if how == 'add' else 255 - cv2.multiply(255 - X, 255 - c, scale=1 / 255); return
    i = 255 - m; i = cv2.merge([i, i, i])
    if how == 'multiply': X[:] = cv2.add(cv2.multiply(X, i, scale=1 / 255), cv2.multiply(X, c, scale=1 / 255)); return
    if how == 'negative': X[:] = cv2.absdiff(X, c); return
    X[:] = cv2.add(cv2.multiply(X, i, scale=1 / 255), c)
def noise(w, h, seed, fine=1.):
    """C.cloud, made only as large as its finest grain needs."""
    k = min(1., 60 * max(1., fine) / w); return C.cloud(w, h, seed, fine) if k > .8 else cv2.resize(C.cloud(max(8, round(w * k)), max(8, round(h * k)), seed, fine), (w, h), interpolation=cv2.INTER_LINEAR)
def premul(c, a): a3 = cv2.merge([a, a, a]); return np.dstack([cv2.multiply(c, a3, scale=1 / 255), a])


# ---- grounds and edges, made by numbers once
@functools.lru_cache(24)
def ground(kind, w, h, seed=1):
    """An endless surface (its edges are mirrored): paper, plaster, dark board, scratched metal ..."""
    base, amp = GROUND[kind]; R = np.random.default_rng(seed + 31); big = noise(w, h, seed, 1.); mid = noise(w, h, seed + 1, 4.); fine = cv2.GaussianBlur(R.normal(0, 1, (h, w)).astype(F4), (0, 0), .8); y = (big - .5) * 1.5 * amp + (mid - .5) * .9 * amp + fine * amp * .16; x = np.stack([np.full((h, w), b, F4) + y for b in base], -1); st = np.clip((noise(w, h, seed + 5, 2.) - .6) * 3.4, 0, 1)
    if kind in ('paper', 'parchment'): x += st[..., None] * F4((-52, -26, -4)) * (.8 if kind == 'paper' else 1.3); f = np.clip((noise(w, h, seed + 9, 9.) - .74) * 7, 0, 1); x -= f[..., None] * F4((40, 34, 26)) * .5
    elif kind == 'rust': x += st[..., None] * F4((2, 6, 24))
    elif kind == 'navy': x += (st * (.3 + big))[..., None] * F4((46, 14, 2))
    elif kind not in ('white', 'black'): x += st[..., None] * amp * .7
    if kind in ('rust', 'dark', 'slate', 'navy', 'paper', 'parchment'):      # scratches and specks
        q = np.zeros((h, w), np.uint8); n = {'rust': 130, 'paper': 26, 'parchment': 30}.get(kind, 44)
        for _ in range(n): a = R.normal(-.5, .35); l = R.exponential(.09) * w; p = R.random(2) * (w, h); cv2.line(q, tuple(int(v) for v in p), (int(p[0] + l * math.cos(a)), int(p[1] + l * math.sin(a))), int(R.integers(60, 200)), 1, cv2.LINE_AA)
        for _ in range(n * 5): cv2.circle(q, tuple(int(v) for v in R.random(2) * (w, h)), int(R.choice([1, 1, 1, 2, 3])), int(R.integers(70, 230)), -1, cv2.LINE_AA)
        x += cv2.GaussianBlur(q, (0, 0), .7)[..., None].astype(F4) * (.42 if kind == 'rust' else -.16 if kind in ('paper', 'parchment') else .13)
    return np.clip(x, 0, 255).astype(np.uint8)
@functools.lru_cache(48)
def edge_field(kind, w, h, seed):
    """0 where a picture begins to be seen, 1 where it is seen last, above 1 never: ink, brush, torn paper, burn ..."""
    y, x = np.mgrid[0:h, 0:w].astype(F4); u, v = x / w, y / h; n = noise(w, h, seed, 2.5); f = noise(w, h, seed + 3, 9.); side = np.minimum(np.minimum(u, 1 - u) * w, np.minimum(v, 1 - v) * h) / min(w, h)
    if kind == 'ink': r = np.hypot((u - .5) * 1.02, (v - .5) * 1.04) / .5; return r * 1.02 + (n - .5) * .7 + (f - .5) * .16 + .06 + np.clip(.05 - side, 0, 1) * 12
    if kind == 'brush': return np.maximum(C.brush(w, h, seed), (np.clip(.10 + .10 * (n - .5) + .05 * (f - .5) - side, 0, 1) * 30))
    if kind == 'wipe': return u + (n - .5) * .16 + (f - .5) * .04
    if kind == 'rise': return 1 - v + (n - .5) * .1
    if kind == 'burn': return .75 * n + .25 * f
    if kind == 'light': return (u * .8 + v * .3) / 1.1 + (n - .5) * .25
    raise SystemExit(f'No way to appear "{kind}"')
def torn(w, h, seed, d=.02, sides=(1, 1, 1, 1)):
    """A mask with torn edges, and the white fibres beside them."""
    r = min(w, h); n = (noise(w, h, seed, 5.) - .5) * 1.5 + (noise(w, h, seed + 1, 22.) - .5) * .55; y, x = np.mgrid[0:h, 0:w].astype(F4); s = np.minimum(np.minimum(np.where(sides[0], x, r), np.where(sides[2], w - x, r)), np.minimum(np.where(sides[1], y, r), np.where(sides[3], h - y, r))) / r; q = s - d * (1 + n); return (np.clip(q * r * .8, 0, 1) * 255).astype(np.uint8), (np.clip((q - d * (.45 + .8 * (noise(w, h, seed + 2, 6.)))) * r * .5, 0, 1) * 255).astype(np.uint8)


# ---- text
@functools.lru_cache(64)
def font(name, px):
    if name not in FONT: raise SystemExit(f'No font "{name}". Fonts: ' + ', '.join(FONT))
    f, w = FONT[name]; t = ImageFont.truetype(str(FONTS / f), px)
    if w:
        try: ax = t.get_variation_axes(); t.set_variation_by_axes([min(max(w, a['minimum']), a['maximum']) if b'eight' in a.get('name', b'Weight') or a['maximum'] >= 700 else a['default'] for a in ax])
        except OSError: pass
    return t
bangla = lambda s: any('\u0980' <= c <= '\u09ff' for c in s)
def letters(s, name, px, gap=0.):
    """Pieces of one line with their places: letters, for Bengali and joined writing whole words. [(text, x, width)], width"""
    f = font(name, px); O = []; x = 0.
    if bangla(s) or name in ('script', 'hand'):
        for i, w in enumerate(s.split(' ')): O.append((w, x, f.getlength(w))); x += f.getlength(w + ' ')
        return O, x - f.getlength(' ')
    for i, c in enumerate(s):
        x0 = f.getlength(s[:i + 1]) - f.getlength(c) + i * gap * px
        if c != ' ': O.append((c, x0, f.getlength(c)))
        x = x0 + f.getlength(c)
    return O, x
def glyph(s, name, px, color, stroke=0):
    """A piece of text as picture with alpha multiplied in, and the distance of its middle from the start of the line and the base line."""
    f = font(name, px); a, b, c, d = f.getbbox(s, stroke_width=stroke, anchor='ls'); p = 3 + px // 24; w, h = max(1, math.ceil(c - a)) + 2 * p, max(1, math.ceil(d - b)) + 2 * p; m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).text((p - a, p - b), s, 255, f, anchor='ls', stroke_width=stroke); m = np.array(m)
    if stroke: k = Image.new('L', (w, h), 0); ImageDraw.Draw(k).text((p - a, p - b), s, 255, f, anchor='ls'); m = cv2.subtract(m, np.array(k))
    if color == 'gold':      # a metal gradient
        top = -px * .74; g = np.linspace(0, 1, h)[:, None]; yy = np.clip(((np.arange(h) - p + b) - top) / (px * .78), 0, 1); q = np.interp(yy, [0, .42, .5, 1], [0, .55, .45, 1]); A, B, G = F4((150, 226, 248)), F4((66, 166, 206)), F4((38, 112, 158)); c3 = np.where(q[:, None] < .5, A + (B - A) * q[:, None] * 2, B + (G - B) * (q[:, None] - .5) * 2); x = np.repeat(c3[:, None], w, 1).astype(np.uint8)
    else: x = np.full((h, w, 3), color, np.uint8)
    return premul(x, m), (w / 2 - p + a, h / 2 - p + b)


def line_picture(s, name, px, color, halo=None):
    """A line of text as one picture, with a soft light around it that keeps it readable on any ground."""
    f = font(name, px); a, b, c, d = f.getbbox(s, anchor='ls'); p = max(4, px // 3); w, h = math.ceil(c - min(0, a)) + 2 * p, round(px * 1.05) + 2 * p; m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).text((p - min(0, a), p + px * .8), s, 255, f, anchor='ls'); m = np.array(m); T = premul(np.full((h, w, 3), color, np.uint8), m)
    if halo is None: return T
    g = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, px // 9) | 1,) * 2)); g = cv2.convertScaleAbs(cv2.GaussianBlur(g, (0, 0), max(1., px / 16)), alpha=.92); return over4(premul(np.full((h, w, 3), halo, np.uint8), g), T)


class Tex:
    """A picture with smaller copies of itself, so that far things do not flicker."""
    def __init__(s, x): s.L = [x]
    def pick(s, ratio):      # a smaller copy is made when it is needed for the first time
        n = max(0, int(math.log2(max(1., 1 / max(ratio, 1e-3))) + .25))
        while len(s.L) <= n and min(s.L[-1].shape[:2]) > 24: q = s.L[-1]; s.L.append(cv2.resize(q, (max(1, q.shape[1] // 2), max(1, q.shape[0] // 2)), interpolation=cv2.INTER_AREA))
        return s.L[min(n, len(s.L) - 1)]


class Layer:
    def __init__(s, W, st, q, i):
        s.W, s.st, s.q, s.i = W, st, q, i
        if q.get('full'): u = W.P.get('room', 0.); q['w'] = 1.3 * (1 + u) / (1 - u); q.setdefault('shape', W.asp); q.setdefault('shadow', 0)      # covers the whole picture, also when the camera wanders
        s.z = q.get('z', 0.); s.t0 = q['t0']; s.t1 = q.get('t1', 1e9); s.how = q.get('in', 'fade'); s.dur = q.get('dur', .7); s.blend = q.get('blend', 'normal'); s.rot = q.get('rot', 0.); s.rx, s.ry = q.get('tilt', [0, 0]); s.op = q.get('opacity', 1.); s.seed = q.get('seed', i * 7 + 3 + 101 * st['n']); s.memo = {}; s.tex = None; s.clip = None; s.sway = q.get('sway', .5); x, y = q.get('at', [.5, .5]); k = (D + s.z) / D if q.get('fit', True) else 1.; s.k = k; s.x, s.y = (x - .5) * W.asp * k, (y - .5) * k; s.build()
    def tie(s, o):
        """This layer rides on a point of the layer o (follow). The point comes from edit/track.py, or stands still in a photo."""
        f = s.q['follow']; s.on = o; s.track = json.loads(pathlib.Path(f['track']).read_text('utf8')) if f.get('track') else None; s.z = o.z + s.q.get('z', -.02); s.off = s.q.get('offset', [0, 0]); s.k = (D + s.z) / D
        if hasattr(s, 'px'): s.unit *= s.k / ((D + s.q.get('z', 0.)) / D) if s.q.get('fit', True) else 1.
    def aside(s, t):
        """Where the label stands beside its thing. A label that would leave the picture swings to the other side; all labels of one thing move together."""
        c = getattr(s, '_aside', None)
        if c and c[0] == t: return c[1]
        a = s.W.asp; G = [l for l in getattr(s, 'mates', [s]) if any(l.off)] or [s]; B = s.base(t)[0] - F4(s.st['O']); mx, my = .475 * a * s.k, .475 * s.k; box = []
        for l in G: w, h = getattr(l, 'ws', (getattr(l, 'w', 0), getattr(l, 'h', 0))); box.append((l.off[0] * a * l.k, l.off[1] * l.k, w / 2, h / 2))
        def turn(i, m):      # 1: the side that was asked for, -1: the other side
            d = sum(b[i] for b in box); side = 1 if d > 0 else -1 if d < 0 else 0
            if not side or s.q.get('hold'): return 1.
            over = max(side * (B[i] + b[i]) + b[i + 2] for b in box) - m; return 1 - 2 * smooth(clip01(over / (.1 * s.k)))
        fx = turn(0, mx); fy = turn(1, my) if len(G) == 1 else 1.; lo = [min(B[i] + b[i] * f - b[i + 2] for b in box) for i, f in ((0, fx), (1, fy))]; hi = [max(B[i] + b[i] * f + b[i + 2] for b in box) for i, f in ((0, fx), (1, fy))]
        push = [0. if s.q.get('hold') else max(0., -m - l) - max(0., h - m) if h - l < 2 * m else 0. for l, h, m in zip(lo, hi, (mx, my))]
        s._aside = (t, (s.off[0] * a * s.k * fx + push[0], s.off[1] * s.k * fy + push[1])); return s._aside[1]
    def spot(s, t):
        """The followed point now: place in the picture of the clip, size, turn, sure."""
        f = s.q['follow']; o = s.on; D_ = s.track
        if hasattr(o, 'map'): return o.map.point(f['at'], t)
        if not D_: p = f['at']; return p[0], p[1], 1., 0., 1.
        a = o.q.get('from', 0.) + max(0., t - o.t0) * o.q.get('speed', 1.); x = a * D_['fps'] - D_.get('k0', 0) if 'P' in D_ else (a - D_['start']) * D_['fps']; L = D_.get('P') or D_['B']; x = min(len(L) - 1., max(0., x)); i = int(x); g = x - i; A, B = L[i], L[min(len(L) - 1, i + 1)]; q = [u * (1 - g) + v * g for u, v in zip(A, B)]
        if 'P' in D_: return q
        import track; X, Y = track.side(q, f['at']); return X, Y, 1., 0., q[4]
    def base(s, t):
        """The followed point in the space of the station."""
        o = s.on; X, Y, sc, turn, sure = s.spot(t); c = o.crop; u, v = (X - c[0]) / (c[2] - c[0]), (Y - c[1]) / (c[3] - c[1]); cx, cy = ((o.org[0] + u * o.cw) / o.TW - .5) * o.w, ((o.org[1] + v * o.ch) / o.TH - .5) * o.h; inside = min(clip01(1 + 25 * min(u, 1 - u)), clip01(1 + 25 * min(v, 1 - v))); return o.quad(t, cx=cx, cy=cy, w=0, h=0)[0], sc, turn, sure * inside
    def leader(s, X, t, cam, A):
        """A thin line from the thing to its label, with a small ring on the thing."""
        P = s.base(t)[0]; O = F4(s.st['O']); g = expo(clip01((t - s.t0) / .45)); col = hexc(s.q['leader'] if isinstance(s.q['leader'], str) else s.st.get('accent', s.W.P.get('accent', 'white'))); dx, dy = s.aside(t); hw, hh = (s.ws[0] / 2, s.ws[1] / 2) if hasattr(s, 'ws') else (s.w / 2, s.h / 2); n = math.hypot(dx, dy) or 1
        cut = min((hw + .012) / abs(dx) if dx else 9, (hh + .012) / abs(dy) if dy else 9, 1.); r = .012 * s.k; a, b = r / n, max(r / n, (1 - cut) * g); p, q = np.array([dx * a, dy * a]), np.array([dx * b, dy * b]); u = np.array([-dy, dx]) / n * .0016 * s.k; im = np.zeros((8, 8, 4), np.uint8); im[...] = (*col, 255); Q = np.zeros((4, 3), F4); Q[:, :2] = [p + u, q + u, q - u, p - u]; Q += P; Q[:, 2] += s.z - s.on.z; s.W.put(X, Tex(im), Q, cam, A, 'normal')
        if not hasattr(s, 'ringT'): x = np.zeros((96, 96), np.uint8); cv2.circle(x, (48, 48), 38, 255, 7, cv2.LINE_AA); cv2.circle(x, (48, 48), 13, 255, -1, cv2.LINE_AA); s.ringT = Tex(premul(np.full((96, 96, 3), col, np.uint8), x))
        e = r * (1.25 + .8 * (1 - g)); Q = F4([[-e, -e, 0], [e, -e, 0], [e, e, 0], [-e, e, 0]]) + P; Q[:, 2] += s.z - s.on.z; s.W.put(X, s.ringT, Q, cam, A * clip01(g * 3), 'normal')
    def size(s, iw, ih):      # height of the picture is 1
        q = s.q; w = q['w'] * s.W.asp if 'w' in q else q['h'] * iw / ih if 'h' in q else .4 * s.W.asp; return w * s.k, w * ih / iw * s.k
    # what it is
    def build(s):
        q = s.q
        if 'text' in q or 'count' in q: s.words()
        elif 'draw' in q: s.w, s.h = s.size(*(q.get('shape') or DRAWN[q['draw']][1])); s.live = True
        elif 'thing' in q: x = THING[q['thing']](s); s.w, s.h = s.size(x.shape[1], x.shape[0]); s.tex = Tex(x)
        elif 'file' in q: s.photo()
        elif 'map' in q: s.atlas()
        elif 'chart' in q: s.chart()
        else: raise SystemExit(f"{s.st['id']}, layer {s.i + 1}: it needs \"file\", \"map\", \"chart\", \"text\", \"count\", \"draw\" or \"thing\"")
    def atlas(s):
        """A living map (edit/atlas.py). "frame": none, border, torn, feather."""
        import atlas; q = s.q; W = s.W; q.setdefault('w', 1.3); w = min(3000, round(q['w'] * W.w * (1.06 if not q.get('bare') else 1)) // 2 * 2); h = round(w / q.get('shape', W.asp)) // 2 * 2; s.map = atlas.Map({**q['map'], 't0': s.t0, 't1': q.get('t1', s.st['t1'] + .6)}, w, h, W.k * min(1.2, max(.6, q['w'])), line_picture); f = q.get('frame', 'none'); al = np.full((h, w), 255, np.uint8); fib = None; m = 0
        if f == 'torn': al, fib = torn(w, h, s.seed)
        elif f == 'border': m = int(h * .025)
        elif f == 'feather': y, x = np.mgrid[0:h, 0:w].astype(F4); al = (smooth_a(np.clip(np.minimum(np.minimum(x, w - x) / w, np.minimum(y, h - y) / h) / q.get('soft', .14), 0, 1)) * 255).astype(np.uint8)
        elif f != 'none': raise SystemExit(f'No frame "{f}" for a map. Frames: none, border, torn, feather')
        sh = q.get('shadow', .55 if f in ('torn', 'border') else 0); p = int(h * .08) if sh else 0; s.TW, s.TH = w + 2 * (p + m), h + 2 * (p + m); U = np.zeros((s.TH, s.TW, 4), np.uint8); full = np.zeros((s.TH, s.TW), np.uint8); full[p:p + h + 2 * m, p:p + w + 2 * m] = 255 if m else 0
        if not m: full[p:p + h, p:p + w] = al
        if sh: g = soften(np.roll(full, (int(p * .28), int(p * .16)), (0, 1)), p * .3); g[:3] = 0; g[-3:] = 0; g[:, :3] = 0; g[:, -3:] = 0; U[..., 3] = cv2.convertScaleAbs(g, alpha=sh)
        if m or fib is not None: pc = np.clip(ground('white', 512, 512, 3).astype(F4) * F4((.94, .98, 1.02)), 0, 255).astype(np.uint8); U = over4(U, premul(cv2.resize(pc, (s.TW, s.TH)), full))
        s.under, s.mask, s.org = U, fib if fib is not None else al, (p + m, p + m); s.cw, s.ch = w, h; s.crop = (0, 0, 1, 1); s.w, s.h = s.size(w, h); s.w *= s.TW / w; s.h *= s.TH / h; s.plain = f == 'none' and not sh
    def chart(s):
        """A living chart (edit/graph.py). Its letters keep their size on the screen, however large the chart is."""
        import graph; q = s.q; W = s.W; q.setdefault('w', .8); c = min(1.6, max(1., 1.12)); w = round(q['w'] * W.w * c) // 2 * 2; h = round(w / q.get('shape', 1.78)) // 2 * 2; d = {**q['chart'], 't0': s.t0, 't1': q.get('t1', s.st['t1'] + .6)}; d.setdefault('look', s.st.get('look', W.P.get('look', 'dark'))); s.map = graph.Graph(d, w, h, .046 * min(W.w * .9, W.h) * c, line_picture, font, C.picture); s.TW, s.TH, s.cw, s.ch, s.org, s.crop, s.plain = w, h, w, h, (0, 0), (0, 0, 1, 1), True; s.w, s.h = s.size(w, h)
    def sheet(s, t):
        """The map now, on its paper."""
        k = round(t * 240)
        if getattr(s, '_sheet', (None,))[0] == k: return s._sheet[1]
        x = s.map.frame(t)
        if not s.plain: m = cv2.merge([s.mask] * 4); x = cv2.multiply(x, m, scale=1 / 255); U = s.under.copy(); a, b = s.org; q = U[b:b + s.ch, a:a + s.cw]; q[:] = over4(q, x); x = U
        s._sheet = (k, Tex(x)); return s._sheet[1]
    def photo(s):
        q = s.q; p = q['file']; film = not p.lower().endswith(C.PHOTO); W = s.W; px = q.get('px') or min(2600, int((q.get("w") or q.get("h", .5) * 1.2) * W.w * (1. if film else 1.5)) + 8)
        if film: i = C.info(p); iw, ih = i['w'], i['h']
        else:
            x = C.picture(p, '#%02x%02x%02x' % tuple(hexc(q.get('color', s.st.get('ink', 'white'))))[::-1]) if p.lower().endswith('.svg') else C.picture(p); b = (0, 0, x.shape[1], x.shape[0]); full_ = x.shape[:2]
            if x.shape[2] == 4 and q.get('trim', True): b = cv2.boundingRect((x[..., 3] > 20).astype(np.uint8)); x = x[b[1]:b[1] + b[3], b[0]:b[0] + b[2]]      # a cut-out is as large as the thing itself
            ih, iw = x.shape[:2]
        c = q.get('crop') or (0, 0, 0, 0); f = q.get('frame', 'none'); ar = q.get('shape'); X0, Y0, X1, Y1 = c[0] * iw, c[1] * ih, (1 - c[2]) * iw, (1 - c[3]) * ih
        if ar:      # cut to a shape: width / height
            fx, fy = q.get('focus', [.5, .5]); w, h = X1 - X0, Y1 - Y0
            if w / h > ar: n = h * ar; X0 = min(max(X0, X0 + w * fx - n / 2), X1 - n); X1 = X0 + n
            else: n = w / ar; Y0 = min(max(Y0, Y0 + h * fy - n / 2), Y1 - n); Y1 = Y0 + n
        cw = max(8, min(px, int((X1 - X0) * 1.6))); ch = max(8, round(cw * (Y1 - Y0) / (X1 - X0))); s.crop = (X0 / iw, Y0 / ih, X1 / iw, Y1 / ih); r = min(cw, ch); s.cm = C.curve({**(TONE.get(q.get('tone', s.st.get('tone', W.P.get('tone', 'mono'))), None) if isinstance(q.get('tone', ''), str) else q['tone']), **q.get('grade', {})}, {}) if q.get('tone', s.st.get('tone', W.P.get('tone', 'mono'))) != 'color' or q.get('grade') else None
        al = np.full((ch, cw), 255, np.uint8); fib = None; m = 0; bot = 0
        if f == 'polaroid': m = int(r * .055); bot = int(r * .17)
        elif f == 'border': m = int(r * .03)
        elif f == 'torn': al, fib = torn(cw, ch, s.seed)
        elif f in ('ink', 'brush'): e = edge_field(f, cw // 2, ch // 2, s.seed); al = cv2.resize((np.clip((.98 - e) / (.10 if f == 'ink' else .03), 0, 1) * 255).astype(np.uint8), (cw, ch))
        elif f == 'feather': y, x2 = np.mgrid[0:ch, 0:cw].astype(F4); d = np.minimum(np.minimum(x2, cw - x2) / cw, np.minimum(y, ch - y) / ch); al = (smooth_a(np.clip(d / q.get('soft', .22), 0, 1)) * 255).astype(np.uint8)
        elif f == 'circle': al = np.zeros((ch, cw), np.uint8); cv2.ellipse(al, (cw // 2, ch // 2), (cw // 2 - 2, ch // 2 - 2), 0, 0, 360, 255, -1, cv2.LINE_AA)
        elif f != 'none': raise SystemExit(f'No frame "{f}". Frames: none, border, polaroid, torn, ink, brush, feather, circle')
        if not film:
            if x.shape[2] == 4 and f == 'none': al = cv2.resize(x[int(Y0):int(Y1), int(X0):int(X1), 3], (cw, ch), interpolation=cv2.INTER_AREA)
            x = cv2.resize(x[int(Y0):int(Y1), int(X0):int(X1), :3], (cw, ch), interpolation=cv2.INTER_AREA if X1 - X0 > cw else cv2.INTER_CUBIC); x = s.colour(x)
        sh = q.get('shadow', .55 if f in ('none', 'border', 'polaroid', 'torn') and not q.get('flat') and not q.get('mask') else 0); pad = int(r * .11) if sh or q.get('outline') else 2; TW, TH = cw + 2 * m + 2 * pad, ch + 2 * m + bot + 2 * pad; U = np.zeros((TH, TW, 4), np.uint8); full = np.zeros((TH, TW), np.uint8); full[pad:pad + ch + 2 * m + bot, pad:pad + cw + 2 * m] = 255 if m else 0
        if not m: full[pad:pad + ch, pad:pad + cw] = al
        if sh: g = soften(np.roll(full, (int(pad * .28), int(pad * .16)), (0, 1)), pad * .3); g[:3] = 0; g[-3:] = 0; g[:, :3] = 0; g[:, -3:] = 0; U[..., 3] = cv2.convertScaleAbs(g, alpha=sh)
        if q.get('outline'): o = cv2.dilate(full, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(r * .02) | 1,) * 2)); lay(U[..., :3], premul(np.full((TH, TW, 3), hexc(q['outline']), np.uint8), soften(o, r * .02)), how='add'); U[..., 3] = cv2.max(U[..., 3], cv2.convertScaleAbs(soften(o, r * .02), alpha=.5)); z = premul(np.full((TH, TW, 3), hexc(q['outline']), np.uint8), o); U = over4(U, z)
        if m or fib is not None: pc = np.clip(ground('white', 512, 512, 3).astype(F4) * F4((.94, .98, 1.02)), 0, 255).astype(np.uint8); pc = cv2.resize(pc, (TW, TH)); U = over4(U, premul(pc, full))
        s.TW, s.TH, s.cw, s.ch = TW, TH, cw, ch; s.under, s.mask, s.org = U, (fib if fib is not None else al), (pad + m, pad + m); s.w, s.h = s.size(cw, ch); s.w *= TW / cw; s.h *= TH / ch
        if film: s.clip = C.Clip(p, max(2, round(iw * cw / (X1 - X0))), max(2, round(ih * cw / (X1 - X0)))); s.mclip = C.Clip(q['mask'], max(2, round(iw * cw / (X1 - X0))), max(2, round(ih * cw / (X1 - X0))), gray=True) if q.get('mask') else None
        else:
            if q.get('depth') and q.get('near'):      # a photo with room in it (edit/depth.py)
                import depth; d = cv2.imread(q['near'], -1).astype(F4) / 65535; d = cv2.resize(d, (iw, ih), interpolation=cv2.INTER_LINEAR)[int(Y0):int(Y1), int(X0):int(X1)]; o = q['depth'] if isinstance(q['depth'], dict) else {}; s.deep = depth.Deep(x, d); s.room = {'move': o.get('move', [.022 * (1 if s.seed % 2 else -1), 0]), 'zoom': o.get('zoom', .1), 'focus': o.get('focus'), 'k': o.get('amount', 1.)}
            s.tex = Tex(s.fill(x))
            if q.get('in') == 'trace': k = cw / (X1 - X0); s.strokes = [((P * (full_[1], full_[0]) - (b[0] + X0, b[1] + Y0)) * k + s.org, c) for P, c in strokes(p, al, x, hexc(q['line']) if q.get('line') else None, (b, full_))]
    def colour(s, x):
        q = s.q
        if q.get('auto', True):      # full black and white; a clip keeps the level of its first picture, so it does not flicker
            if not hasattr(s, 'lev'): y = cv2.cvtColor(cv2.resize(x, (96, 96), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY); lo, mid, hi = np.percentile(y, [1, 50, 98]); a = min(1.6, 232 / max(60, hi - lo * .8)); m = float(np.clip((mid - lo * .8) * a / 255, .05, .95)); s.lev = np.clip(255 * np.clip((np.arange(256) - lo * .8) * a / 255, 0, 1) ** float(np.clip(1 + .8 * math.log(m / .42), .8, 1.7)), 0, 255).astype(np.uint8)
            x = cv2.LUT(x, s.lev)
        if s.cm: x = C.paint(x, s.cm)
        if q.get('tint'): x = cv2.multiply(x, np.full_like(x, hexc(q['tint'])), scale=1 / 255 * q.get('tint_light', 1.35))
        if q.get('light'): x = cv2.convertScaleAbs(x, alpha=q['light'])
        return x
    def fill(s, x):
        U = s.under.copy(); a, b = s.org; h, w = x.shape[:2]; U[b:b + h, a:a + w] = over4(U[b:b + h, a:a + w], premul(x, s.mask)); return U
    def words(s):
        q = s.q; W = s.W; name = q.get('font', 'bold'); size = q.get('size', .1); up = q.get('upper', name in ('bold', 'wide', 'poster', 'tall', 'light') and 'count' not in q); s.px = max(10, int(size * W.h * 1.6)); s.unit = size * s.k / s.px; s.color = hexc(q.get('color', s.st.get('ink', 'white'))); s.live = 'count' in q; s.name = name
        if 'count' in q: s.how = q.get('in', 'fade'); s.G = []; big = max((s.number(v) for v in q['count']), key=len); s.w, s.h = font(name, s.px).getlength(big) * s.unit, size * s.k; return s.keep()
        T = q['text']; T = T.split('\n') if isinstance(T, str) else T; T = [t.upper() if up else t for t in T]; s.G = []; lead = q.get('lead', 1.02 if name not in ('script', 'hand') else 1.1) * s.px; s.name = name = 'bn' if bangla(' '.join(T)) and not name.startswith('bn') else name; rows = [letters(t, name, s.px, q.get('gap', 0)) for t in T]; wide = max(r[1] for r in rows); al = q.get('align', 'center'); R = random.Random(s.seed); y0 = -(len(T) - 1) * lead / 2 + s.px * .35; n = 0; s.plates = []
        for li, (row, w) in enumerate(rows):
            x0 = {'center': -w / 2, 'left': -wide / 2, 'right': wide / 2 - w}[al]
            if q.get('plate'): s.plates.append((x0 - s.px * .28, y0 + li * lead - s.px * .92, w + s.px * .56, s.px * 1.16, li))
            for c, x, gw in row: im, (dx, dy) = glyph(c, name, s.px, s.color, int(q.get('stroke', 0) * s.px)); s.G.append([Tex(im), x0 + x + dx, y0 + li * lead + dy, im.shape[1], im.shape[0], n]); n += 1
        s.w, s.h = wide * s.unit, len(T) * lead * s.unit; s.keep(); o = list(range(n))
        if s.how in ('flip', 'focus', 'pop', 'scatter'): R.shuffle(o)
        for g, k in zip(s.G, o): g.append(k)
        s.n = max(1, n); s.spread = q.get('spread', min(.9, .055 * n) if s.how != 'type' else n / q.get('speed', 22)); s.shade = q.get('shade', 0)
        pad = s.px * .5; w, h = int(wide + 2 * pad), int(len(T) * lead + 2 * pad); B = np.zeros((h, w, 4), np.uint8)
        for x, y, pw, ph, li in s.plates: s.plate(B, (x + w / 2, y + h / 2, pw, ph), 1.)
        for g in s.G: gx, gy = int(round(g[1] + w / 2 - g[3] / 2)), int(round(g[2] + h / 2 - g[4] / 2)); im = g[0].L[0]; a, b, c, d = max(0, gx), max(0, gy), min(w, gx + g[3]), min(h, gy + g[4]); B[b:d, a:c] = over4(B[b:d, a:c], im[b - gy:d - gy, a - gx:c - gx])
        if q.get('worn'):      # printed on rough paper
            f = noise(w, h, s.seed, 14.) * .5 + noise(w, h, s.seed + 1, 3.) * .5; f = (np.clip(1 - np.clip(f - .56, 0, 1) * 3.2 * q['worn'], 0, 1) * 255).astype(np.uint8); B = cv2.multiply(B, cv2.merge([f] * 4), scale=1 / 255)
        s.whole = Tex(glow4(B, q['glow'], s.px * .3) if q.get('glow') else B); s.ws = (w * s.unit, h * s.unit)
        s.ws = (w * s.unit, h * s.unit)
        if s.how in EDGE or s.how not in LETTERS: s.tex = s.whole; s.w, s.h = s.ws
        if s.how not in LETTERS: del s.G      # moves as one piece, like a picture
    def number(s, v): q = s.q; return q.get('prefix', '') + f"{v:{',' if q.get('comma', abs(q['count'][1]) > 9999) else ''}.{q.get('digits', 0)}f}" + q.get('suffix', '')
    def keep(s):
        """Text stays inside the picture: too wide text gets smaller, text at the edge moves in. "bleed": true leaves it alone."""
        q = s.q; a = s.W.asp * s.k; al = q.get('align', 'center')
        if al != 'center' and 'count' not in q: s.x += s.w / 2 if al == 'left' else -s.w / 2      # "at" is the edge where the lines begin
        if q.get('bleed') or abs(s.rx) > 30 or abs(s.ry) > 30: return
        f = min(1., .9 * a / s.w, .92 * s.k / s.h)
        if f < 1: s.unit *= f; s.w *= f; s.h *= f
        mx, my = max(0, a * .45 - s.w / 2), max(0, s.k * .45 - s.h / 2); s.x = min(max(s.x, -mx), mx); s.y = min(max(s.y, -my), my)
    def plate(s, B, r, p):
        x, y, w, h = r; e = int(w * p); x, y, h = int(x), int(y), int(h)
        if e > 2: c = hexc(s.q['plate']); m = np.zeros(B.shape[:2], np.uint8); cv2.rectangle(m, (max(0, x), max(0, y)), (x + e, y + h), 255, -1); n = (noise(B.shape[1], B.shape[0], s.seed, 12.) * 60 + 196).astype(np.uint8); m = cv2.multiply(m, n, scale=1 / 255); B[:] = over4(B, premul(np.full(B.shape[:2] + (3,), c, np.uint8), m))
    # where it is
    def quad(s, t, cx=0., cy=0., w=None, h=None, rx=0., ry=0., rz=0., dz=0., sc=1.):
        """Four corners in the space of the camera. cx, cy: a piece of the layer, from its middle."""
        W = s.W; O = s.st['O']; w, h = (s.w if w is None else w) * sc, (s.h if h is None else h) * sc; a = math.radians(s.rot + (s.sway * .8 * math.sin(t * .7 + s.seed) if s.sway else 0)); ax, ay = math.radians(s.rx), math.radians(s.ry); q = F4([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]]); P = np.zeros((4, 3), F4); P[:, :2] = q
        if rx: r = math.radians(rx); P[:, 2] = P[:, 1] * math.sin(r); P[:, 1] *= math.cos(r)
        if ry: r = math.radians(ry); P[:, 2] += P[:, 0] * math.sin(r); P[:, 0] *= math.cos(r)
        if rz: r = math.radians(rz); c, d = math.cos(r), math.sin(r); P[:, 0], P[:, 1] = P[:, 0] * c - P[:, 1] * d, P[:, 0] * d + P[:, 1] * c
        P[:, 0] += cx; P[:, 1] += cy; c, d = math.cos(a), math.sin(a); P[:, 0], P[:, 1] = P[:, 0] * c - P[:, 1] * d, P[:, 0] * d + P[:, 1] * c
        if ax: c, d = math.cos(ax), math.sin(ax); P[:, 1], P[:, 2] = P[:, 1] * c - P[:, 2] * d, P[:, 1] * d + P[:, 2] * c
        if ay: c, d = math.cos(ay), math.sin(ay); P[:, 0], P[:, 2] = P[:, 0] * c + P[:, 2] * d, -P[:, 0] * d + P[:, 2] * c
        x = s.x + s.sway * .004 * math.sin(t * .53 + s.seed * 2); y = s.y + s.sway * .005 * math.sin(t * .61 + s.seed * 3); mv = s.q.get('move')
        if mv: u = t - s.t0; x += mv[0] * u; y += mv[1] * u; P[:, 2] += (mv[2] if len(mv) > 2 else 0) * u
        if hasattr(s, 'on'):
            B, k, turn, _ = s.base(t); f = s.q['follow']
            if f.get('scale'): P *= k
            if f.get('turn'): c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn)); P[:, 0], P[:, 1] = P[:, 0] * c - P[:, 1] * d, P[:, 0] * d + P[:, 1] * c
            dx, dy = s.aside(t) if any(s.off) else (0., 0.); return P + F4((B[0] + dx, B[1] + dy, B[2] + s.z - s.on.z + dz))
        return P + F4((x + O[0], y + O[1], s.z + O[2] + dz))
    def paint(s, X, t, cam, A, more=0.):
        """Draws the layer into X as this camera sees it."""
        if hasattr(s, 'old') and s.travel(X, t, cam, A): return
        if t < s.t0 - 1e-6 or t > s.t1 + .45 or A < .01 or t > getattr(s, 'gone', 1e9): return
        u = t - s.t0; p = clip01(u / s.dur); A = A * s.op; out = 0.
        if t > s.t1: out = clip01((t - s.t1) / .45); A *= 1 - out; more += out * 16
        if s.q.get('flicker') and u < .5: A *= .25 + .75 * (C.h01(int(t * 24), s.seed) > .42)
        if hasattr(s, 'on'):
            A *= smooth(clip01((s.base(t)[3] - .25) / .35))      # lost, or out of the picture: the label goes
            if A < .01: return
            if s.q.get('leader') and any(s.off): s.leader(X, t, cam, A)
        if hasattr(s, 'G'): return s.paint_text(X, t, u, cam, A, more)
        sc = 1.; kw = {}; e = expo(p); tex = s.tex; h = s.how
        if s.q.get('draw'): tex = Tex(DRAWN[s.q['draw']][0](s, u, t)); 
        elif s.clip: tex = Tex(s.frame(t))
        elif hasattr(s, 'deep'): tex = s.walk(t)
        elif hasattr(s, 'map'): tex = s.sheet(t if 'map' in s.q and s.map.moving(t) >= 3 else round(t * s.W.fps) / s.W.fps)
        if h == 'fade': A *= smooth(clip01(u / min(s.dur, .5)))
        elif h == 'focus': A *= clip01(u / .3); more += 26 * (1 - e)
        elif h == 'pop': sc = .55 + .45 * back(p) if p < 1 else 1.; A *= clip01(u / .12)
        elif h == 'slam': sc = 1 + 1.1 * (1 - e); A *= clip01(u / .1); more += 14 * (1 - e)
        elif h == 'drop': kw = dict(dz=-.9 * (1 - e), rz=14 * (1 - e) * (1 if s.seed % 2 else -1)); A *= clip01(u / .12)
        elif h == 'zoomout': kw = dict(dz=-.7 * (1 - e)); A *= clip01(u / .25)
        elif h.startswith('from-'): g = (1 - e) * 1.15; kw = dict(cx={'left': -g, 'right': g}.get(h[5:], 0) * s.W.asp, cy={'top': -g, 'bottom': g}.get(h[5:], 0), rz=9 * (1 - e) * (1 if s.seed % 2 else -1))
        elif h == 'swing': kw = dict(ry=80 * (1 - back(p, 1.1)) if p < 1 else 0); A *= clip01(u / .15)
        elif h in EDGE:
            if p < 1: tex = s.shown(tex, EDGE[h], C.EASE['soft'](p) if h not in ('ink', 'burn') else 1 - (1 - p) ** 1.8, h)
        elif h == 'trace': tex = Tex(s.traced(p)) if p < 1 and getattr(s, 'strokes', None) else tex
        elif h != 'cut': raise SystemExit(f'No way to appear "{h}". Ways: ' + ', '.join(WAYS))
        s.W.put(X, tex, s.quad(t, sc=sc, **kw), cam, A, s.blend, more + s.q.get('blur', 0))
    def walk(s, t):
        """The camera goes a few steps inside the photo; it follows the turning of the world camera too."""
        k = round(t * s.W.fps)
        if getattr(s, '_walk', (None,))[0] == k: return s._walk[1]
        r = s.room; end = min(s.q.get('t1', 1e9), s.st['t1']); u = (t - s.t0) / max(1.5, end - s.t0); u = min(1.15, u) - .5; f = r['focus']
        if f: v = smooth(clip01((t - s.t0) / max(1., end - s.t0) * 1.4 - .2)); f = [f[0] + (f[1] - f[0]) * v if len(f) > 1 and f[1] is not None else f[0], f[2] if len(f) > 2 else 1.]
        s._walk = (k, Tex(s.fill(s.deep.at(2 * u * r['move'][0] * r['k'], 2 * u * r['move'][1] * r['k'], max(0., u + .5) * r['zoom'] * r['k'] + .02, f)))); return s._walk[1]
    def inner(s, t):
        """The four corners of the picture itself, without its paper and shadow."""
        Q = s.quad(t)
        if not hasattr(s, 'cw'): return Q
        a, b, c, d = s.org[0] / s.TW, s.org[1] / s.TH, (s.org[0] + s.cw) / s.TW, (s.org[1] + s.ch) / s.TH; at = lambda u, v: (Q[0] * (1 - u) + Q[1] * u) * (1 - v) + (Q[3] * (1 - u) + Q[2] * u) * v; return F4([at(a, b), at(c, b), at(c, d), at(a, d)])
    def now(s, t): return s.walk(t) if hasattr(s, 'deep') else s.sheet(round(t * s.W.fps) / s.W.fps) if hasattr(s, 'map') else Tex(s.frame(t)) if s.clip else s.tex if not s.q.get('draw') else Tex(DRAWN[s.q['draw']][0](s, t - s.t0, t))
    def travel(s, X, t, cam, A):
        """A thing goes from its place in the last station to its place in this one, without a cut: its old face turns into the new one on the way."""
        a = s.old.gone; T = 1.05 * s.st.get('slow', 1.); u = (t - a) / T
        if u < 0 or u >= 1: return u < 0
        g = u * u * u * (u * (6 * u - 15) + 10); Q0, Q1 = s.old.quad(t), s.quad(t); Q = Q0 * (1 - g) + Q1 * g; Q[:, 1] -= math.sin(math.pi * g) * .06; f = smooth(clip01((g - .3) / .4))
        if f < 1: s.W.put(X, s.old.now(t), Q, cam, A if f < .5 else A * 2 * (1 - f), 'normal')
        if f > 0: s.W.put(X, s.now(max(t, s.t0)), Q, cam, A * min(1, 2 * f) * s.op, 'normal')
        return True
    def shown(s, tex, kind, p, h):
        x = tex.pick(.7 if tex.L[0].shape[1] > 900 else 1.); f = edge_field(kind, max(8, x.shape[1] // 3), max(8, x.shape[0] // 3), s.seed); k = {'ink': .09, 'burn': .05, 'brush': .03, 'wipe': .05, 'rise': .04, 'light': .5}[kind]; m = np.clip((p * (1.02 + 2 * k) - k - f) / k + .5, 0, 1)
        if kind == 'light': m = .10 * min(1, p * 4) + (1 - .10 * min(1, p * 4)) * smooth_a(m); g = cv2.resize((m * 255).astype(np.uint8), (x.shape[1], x.shape[0])); y = x.copy(); y[..., :3] = cv2.multiply(x[..., :3], cv2.merge([g] * 3), scale=1 / 255); return Tex(y)
        g = cv2.resize((m * 255).astype(np.uint8), (x.shape[1], x.shape[0])); y = cv2.multiply(x, cv2.merge([g] * 4), scale=1 / 255)
        if kind == 'burn': r = cv2.resize((np.clip(1 - np.abs(m - .5) * 2.4, 0, 1) * 255).astype(np.uint8), (x.shape[1], x.shape[0])); r = cv2.multiply(r, x[..., 3], scale=1 / 255); y[..., :3] = cv2.add(y[..., :3], cv2.merge([cv2.convertScaleAbs(r, alpha=.12), cv2.convertScaleAbs(r, alpha=.5), r])); y[..., 3] = cv2.max(y[..., 3], r)
        return Tex(y)
    def traced(s, p):
        """The drawing draws itself: first its lines, then its colours."""
        F = s.tex.L[0]; h, w = F.shape[:2]; U = np.zeros((h, w, 4), np.uint8); n = max(1, len(s.strokes)); u = C.EASE['soft'](min(1., p / .72)); th = max(2, round(min(h, w) / 260)); M = {}
        for i, (P, c) in enumerate(s.strokes):
            g = clip01(u * (1 + .6) - .6 * i / n); m = M.setdefault(c, np.zeros((h, w), np.uint8)); k = int(len(P) * g)
            if k > 1: cv2.polylines(m, [np.int32(np.round(P[:k] * 16))], False, 255, th, cv2.LINE_AA, 4)
        for c, m in M.items(): U = over4(U, premul(np.full((h, w, 3), c, np.uint8), m))
        a = smooth(clip01((p - .6) / .4)); return cv2.addWeighted(cv2.convertScaleAbs(U, alpha=1 - a), 1, cv2.convertScaleAbs(F, alpha=a), 1, 0) if a else U
    def frame(s, t):
        q = s.q; a = q.get('from', 0.) + max(0., t - s.t0) * q.get('speed', 1.); x = s.clip.at(a, q.get('speed', 1.), s.W.fps)[..., :3]; h, w = x.shape[:2]; X = int(s.crop[0] * w); Y = int(s.crop[1] * h); x = x[Y:Y + s.ch, X:X + s.cw]; x = x if x.shape[:2] == (s.ch, s.cw) else cv2.resize(x, (s.cw, s.ch))
        if q.get('screen') and q['screen'].get('track'):
            import screen; s.scr = getattr(s, 'scr', None) or screen.Screen(q['screen'], q['file'], s.W.fps); x = s.scr.put(x, a, max(0., t - s.t0), s.crop)
        if s.mclip:      # a moving thing without its background; the rim takes the colour of the thing
            m = s.mclip.at(max(0., a - q['mask_from']), q.get('speed', 1.), s.W.fps); m = m[Y:Y + s.ch, X:X + s.cw]; m = m if m.shape == (s.ch, s.cw) else cv2.resize(m, (s.cw, s.ch)); g = np.clip(m.astype(np.int16) * 5 // 4 - 32, 0, 255).astype(np.uint8); core = cv2.erode(g, np.ones((5, 5), np.uint8)); n = cv2.blur(cv2.multiply(x, cv2.merge([core] * 3), scale=1 / 255), (15, 15)); d = cv2.blur(core, (15, 15)); rim = (g > 8) & (core < 200) & (d > 12); x = x.copy(); x[rim] = np.clip(n[rim].astype(F4) * 255 / d[rim][:, None], 0, 255).astype(np.uint8); s.mask = g
        return s.fill(s.colour(x))
    def paint_text(s, X, t, u, cam, A, more):
        q = s.q; W = s.W; un = s.unit
        if 'count' in q:
            v0, v1 = q['count']; p = clip01(u / q.get('dur', 1.2)); v = v0 + (v1 - v0) * (1 - (1 - p) ** 3); txt = s.number(v); k = txt
            if k not in s.memo: s.memo = {k: glyph(txt, s.name, s.px, s.color)}
            im, _ = s.memo[k]; A *= clip01(u / .15); s.ws = (im.shape[1] * un, im.shape[0] * un); return W.put(X, Tex(im), s.quad(t, w=s.ws[0], h=s.ws[1], sc=1 + .25 * (1 - expo(clip01(u / .5)))), cam, A, s.blend, more)
        h = s.how; one = s.dur; last = s.spread + one
        if h in EDGE: p = clip01(u / one); tex = s.whole if p >= 1 else s.shown(s.whole, EDGE[h], C.EASE['soft'](p), h); return W.put(X, tex, s.quad(t, w=s.ws[0], h=s.ws[1]), cam, A, s.blend, more)
        if h == 'fade': A *= smooth(clip01(u / .5)); last = 0
        if u >= last or h == 'cut': return W.put(X, s.whole, s.quad(t, w=s.ws[0], h=s.ws[1], sc=1 + q.get('grow', 0.) * u), cam, A, s.blend, more)
        if h == 'slam': p = expo(clip01(u / .5)); return W.put(X, s.whole, s.quad(t, w=s.ws[0], h=s.ws[1], sc=1 + 1.3 * (1 - p)), cam, A * clip01(u / .08), s.blend, more + 22 * (1 - p))
        for x, y, pw, ph, li in s.plates:
            p = expo(clip01((u - li * .1) / .5))
            if p > .02: c = hexc(q['plate']); im = np.zeros((8, 8, 4), np.uint8); im[...] = (*c, 255); W.put(X, Tex(im), s.quad(t, cx=(x + pw * p / 2) * un, cy=(y + ph / 2) * un, w=pw * p * un, h=ph * un), cam, A * .86, 'normal', more)
        for T, gx, gy, gw, gh, n, o in s.G:
            v = u - .1 * bool(s.plates) - s.spread * o / s.n
            if v <= 0: continue
            p = clip01(v / one); e = expo(p); a = A; kw = {}; b = more; sc = 1.
            if h == 'flip': kw = dict(rx=88 * (1 - e)); a *= clip01(v / .12)
            elif h == 'focus': b += 22 * (1 - e); a *= smooth(clip01(v / .35))
            elif h == 'type': a *= 1. if v > 0 else 0.
            elif h == 'rise': kw = dict(cy=(gy + (1 - e) * s.px * .9) * un, rx=-50 * (1 - e)); a *= clip01(v / .18)
            elif h == 'pop': sc = .3 + .7 * back(p, 2.) if p < 1 else 1.; a *= clip01(v / .08)
            elif h == 'scatter': r = random.Random(n + s.seed); kw = dict(cx=(gx + (1 - e) * r.uniform(-1.6, 1.6) * s.px) * un, cy=(gy + (1 - e) * r.uniform(-1.6, 1.6) * s.px) * un, dz=-(1 - e) * r.uniform(0, .8), rz=(1 - e) * r.uniform(-90, 90)); a *= clip01(v / .2); b += 10 * (1 - e)
            elif h == 'track': kw = dict(cx=gx * (1 + .8 * (1 - e)) * un); a *= smooth(clip01(v / .3)); b += 8 * (1 - e)
            else: raise SystemExit(f'No way for letters "{h}". Ways: ' + ', '.join(LETTERS))
            kw = {'cx': gx * un, 'cy': gy * un, **kw}; W.put(X, T, s.quad(t, w=gw * un, h=gh * un, sc=sc, **kw), cam, a, s.blend, b)
        if h == 'type' and int(t * 3) % 2 == 0 or h == 'type' and u < s.spread:
            g = max((g for g in s.G if s.spread * g[6] / s.n <= u), key=lambda g: g[6], default=None)
            if g: im = np.zeros((8, 4, 4), np.uint8); im[...] = (*(s.color if s.color != 'gold' else (66, 166, 206)), 255); W.put(X, Tex(im), s.quad(t, cx=(g[1] + g[3] / 2 + s.px * .1) * un, cy=(g[2]) * un, w=.05 * s.px * un, h=.8 * s.px * un), cam, A, 'normal', more)


def strokes(p, al, x, line, frame):
    """The lines of a drawing: from the paths of an SVG, or the outline of a cut-out. Points as parts of the whole picture, 0 to 1."""
    if p.lower().endswith('.svg'):
        try: from svgelements import SVG, Shape, Path, Color
        except ImportError: raise SystemExit('For drawings that draw themselves: python -m pip install svgelements')
        t = pathlib.Path(p).read_text('utf8', 'replace').replace('currentColor', '#%02x%02x%02x' % tuple(int(v) for v in x[al > 128][:, :3].mean(0)[::-1]) if (al > 128).any() else '#ffffff'); import io; d = SVG.parse(io.StringIO(t)); vb = d.viewbox; W0, H0 = float(d.width), float(d.height); O = []
        for e in d.elements():
            if not isinstance(e, Shape): continue
            c = next((q for q in (e.stroke, e.fill) if q is not None and q.value is not None and q.alpha), None)
            if c is None: continue
            for q in Path(e).as_subpaths():
                q = Path(q); L = q.length(error=1e-2) if len(q) else 0
                if L <= W0 * .004: continue
                n = int(min(400, max(12, L / W0 * 220))); P = np.array([(z.x / W0, z.y / H0) for z in (q.point(k / (n - 1)) for k in range(n))], float); O.append((L, P, line or (c.blue, c.green, c.red)))
        return [(P, tuple(c)) for _, P, c in sorted(O, key=lambda v: -v[0])[:260]]
    (b, f) = frame; C_, _ = cv2.findContours((al > 128).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); h, w = al.shape; O = []
    for c in sorted(C_, key=len, reverse=True)[:6]:
        if len(c) > .05 * w: O.append(((c[:, 0].astype(float) / (w, h) * (b[2], b[3]) + (b[0], b[1])) / (f[1], f[0]), tuple(line or hexc('white'))))
    return O
def smooth_a(x): return x * x * (3 - 2 * x)
def over4(A, B):
    """B on A, both with alpha multiplied in."""
    i = 255 - B[..., 3]; return cv2.add(cv2.multiply(A, cv2.merge([i] * 4), scale=1 / 255), B)
def glow4(B, col, s): g = soften(B[..., 3], s); y = np.zeros_like(B); c = np.full(B.shape[:2] + (3,), hexc(col), np.uint8); y[..., :3] = cv2.multiply(c, cv2.merge([g] * 3), scale=.9 / 255); y[..., 3] = cv2.convertScaleAbs(g, alpha=.35); return over4(y, B)


# ---- drawn by hand: grow with the time
def _pen(s, w, h, P, p, th):
    x = np.zeros((h, w), np.uint8); n = max(2, int(len(P) * p)); cv2.polylines(x, [np.int32(np.round(np.array(P[:n]) * 16))], False, 255, max(1, int(th * h)), cv2.LINE_AA, 4); return x
def _ink(s, x): return premul(np.full(x.shape + (3,), hexc(s.q.get('color', s.st.get('accent', 'red'))) if s.q.get('color', '') != 'gold' else (66, 166, 206), np.uint8), x)
def d_circle(s, u, t):
    w, h = 720, 420; a = np.linspace(-2.2, -2.2 + 2 * math.pi * 1.12, 140); r = 1 + .035 * np.sin(a * 2.3 + s.seed) + np.linspace(.05, -.05, 140); return _ink(s, _pen(s, w, h, np.stack([w / 2 + .45 * w * r * np.cos(a), h / 2 + .42 * h * r * np.sin(a)], 1), C.EASE['soft'](clip01(u / s.dur)), .022))
def d_arrow(s, u, t):
    w, h = 640, 420; p = clip01(u / s.dur); a = np.linspace(0, 1, 80); P = np.stack([40 + a * 540, 360 - 250 * a - 150 * np.sin(a * math.pi)], 1); x = _pen(s, w, h, P, C.EASE['soft'](min(1, p * 1.25)), .03)
    if p > .75: q = (p - .75) * 4; e = P[-1]; d = P[-1] - P[-9]; g = math.atan2(d[1], d[0]); [cv2.line(x, tuple(int(v) for v in e), (int(e[0] - 74 * q * math.cos(g + k)), int(e[1] - 74 * q * math.sin(g + k))), 255, 13, cv2.LINE_AA) for k in (.55, -.55)]
    return _ink(s, x)
def d_underline(s, u, t): w, h = 900, 90; a = np.linspace(0, 1, 90); P = np.stack([20 + a * 860, 45 + 9 * np.sin(a * 5 + s.seed) + 6 * a], 1); return _ink(s, _pen(s, w, h, P, C.EASE['soft'](clip01(u / s.dur)), .13))
def d_line(s, u, t): w, h = 1200, 12; x = np.zeros((h, w), np.uint8); e = int(w / 2 * expo(clip01(u / s.dur))); x[4:8, w // 2 - e:w // 2 + e] = 255; return _ink(s, x)
def d_cross(s, u, t): w = h = 420; p = clip01(u / s.dur); x = np.zeros((h, w), np.uint8); a = min(1, p * 2); b = max(0, p * 2 - 1); cv2.line(x, (40, 40), (int(40 + 340 * a), int(40 + 340 * a)), 255, 22, cv2.LINE_AA); b and cv2.line(x, (380, 40), (int(380 - 340 * b), int(40 + 340 * b)), 255, 22, cv2.LINE_AA); return _ink(s, x)
def d_ring(s, u, t):
    w = h = 640; x = np.zeros((h, w), np.uint8); p = expo(clip01(u / s.dur)); a = t * 14
    for r, th, n, g in ((300, 2, 1, 340), (270, 7, 24, 7), (228, 2, 3, 84), (200, 4, 60, 2)):
        for i in range(n): b = 360 / n * i + a * (1 if r % 4 else -.7); cv2.ellipse(x, (w // 2, h // 2), (r, r), b, 0, g * p, 255, th, cv2.LINE_AA)
    return _ink(s, x)
def d_radar(s, u, t):
    n = 700; x = np.zeros((n, n), np.uint8); c = n // 2; [cv2.circle(x, (c, c), r, 90, 2, cv2.LINE_AA) for r in (110, 220, 330)]; cv2.line(x, (c, 20), (c, n - 20), 70, 1); cv2.line(x, (20, c), (n - 20, c), 70, 1); a = t * 150 % 360; [cv2.ellipse(x, (c, c), (330, 330), a, -k * 3 - 3, -k * 3, max(0, 190 - k * 12), -1, cv2.LINE_AA) for k in range(15, -1, -1)]; return _ink(s, x)
def d_bar(s, u, t): w, h = 1000, 60; x = np.full((h, w), 40, np.uint8); x[:, :int(w * s.q.get('value', 1.) * (1 - (1 - clip01(u / s.dur)) ** 3))] = 255; return _ink(s, x)
def d_graph(s, u, t):
    V = np.array(s.q['values'], float); w, h = 1000, 520; lo, hi = min(0, V.min()), V.max(); X = np.linspace(30, w - 30, len(V)); Y = h - 40 - (V - lo) / (hi - lo or 1) * (h - 90); g = np.linspace(X[0], X[-1], 200); P = np.stack([g, np.interp(g, X, Y)], 1); p = C.EASE['soft'](clip01(u / s.dur)); x = _pen(s, w, h, P, p, .016); k = max(1, int(200 * p)) - 1; m = np.zeros_like(x); cv2.fillPoly(m, [np.int32(np.r_[P[:k + 1], [[P[k][0], h - 40], [P[0][0], h - 40]]])], 46, cv2.LINE_AA); x = cv2.max(x, m); cv2.circle(x, tuple(int(v) for v in P[k]), 12, 255, -1, cv2.LINE_AA); cv2.line(x, (30, h - 40), (w - 30, h - 40), 90, 2); return _ink(s, x)
DRAWN = dict(circle=(d_circle, (720, 420)), arrow=(d_arrow, (640, 420)), underline=(d_underline, (900, 90)), line=(d_line, (1200, 12)), cross=(d_cross, (420, 420)), ring=(d_ring, (640, 640)), radar=(d_radar, (700, 700)), bar=(d_bar, (1000, 60)), graph=(d_graph, (1000, 520)))
# ---- things that lie around
def th_filmstrip(s):
    w, h = 1500, 210; a = np.full((h, w), 235, np.uint8); x = np.full((h, w, 3), (20, 20, 21), np.uint8)
    for i in range(0, w, 42): cv2.rectangle(a, (i + 10, 12), (i + 30, 34), 0, -1); cv2.rectangle(a, (i + 10, h - 34), (i + 30, h - 12), 0, -1)
    for i in range(0, w, 250): cv2.rectangle(x, (i + 8, 48), (i + 242, h - 48), (38, 38, 40), -1)
    return premul(x, a)
def th_paper(s): w, h = 900, int(900 / s.q.get('shape', 1.3)); a, f = torn(w, h, s.seed, .025); x = cv2.resize(ground(s.q.get('ground', 'parchment'), 900, 700, s.seed), (w, h)); y = np.clip(x.astype(F4) * (.9 + .2 * noise(w, h, s.seed + 4, 1.5))[..., None], 0, 255).astype(np.uint8); p = 46; U = np.zeros((h + 2 * p, w + 2 * p, 4), np.uint8); g = np.zeros(U.shape[:2], np.uint8); g[p + 12:p + 12 + h, p + 8:p + 8 + w] = a; U[..., 3] = cv2.convertScaleAbs(soften(g, 14), alpha=.6); U[p:p + h, p:p + w] = over4(U[p:p + h, p:p + w], premul(cv2.convertScaleAbs(y, alpha=1.12), a)); U[p:p + h, p:p + w] = over4(U[p:p + h, p:p + w], premul(y, f)); return U
def th_tape(s): w, h = 420, 120; a, _ = torn(w, h, s.seed, .02, (1, 0, 1, 0)); x = np.full((h, w, 3), (120, 176, 196), np.uint8); x = np.clip(x + (noise(w, h, s.seed, 3.)[..., None] - .5) * 50, 0, 255).astype(np.uint8); return premul(x, cv2.convertScaleAbs(a, alpha=.78))
def th_ink(s): w, h = 1100, 760; e = edge_field('ink', w, h, s.seed); a = np.clip((.98 - e) / .16, 0, 1); return premul(np.full((h, w, 3), hexc(s.q.get('color', 'black')), np.uint8), (a * 255).astype(np.uint8))
def th_splash(s):
    w = h = 900; R = np.random.default_rng(s.seed); a = np.zeros((h, w), np.uint8)
    for _ in range(170): r = R.exponential(130); b = R.random() * 6.283; cv2.circle(a, (int(w / 2 + r * math.cos(b)), int(h / 2 + r * math.sin(b))), int(max(1, R.exponential(9) * (1 if r > 90 else 3))), 255, -1, cv2.LINE_AA)
    return premul(np.full((h, w, 3), hexc(s.q.get('color', s.st.get('accent', 'red'))), np.uint8), a)
def th_notes(s):
    """Lines of small writing, as from an old letter or a report."""
    w, h = 900, int(900 / s.q.get('shape', 1.5)); T = (s.q.get('words') or s.W.P.get('notes') or 'the quick brown fox jumps over the lazy dog').split(); R = random.Random(s.seed); m = Image.new('L', (w, h), 0); d = ImageDraw.Draw(m); f = font(s.q.get('font', 'type'), s.q.get('px_text', 30)); y = 6; i = R.randrange(len(T)); lead = int(f.size * 1.5)
    while y < h - lead:
        L = ''
        while f.getlength(L + T[i % len(T)]) < w - 20: L += T[i % len(T)] + ' '; i += 1
        d.text((8, y), L, 255, f); y += lead
    return premul(np.full((h, w, 3), hexc(s.q.get('color', s.st.get('ink', 'white'))), np.uint8), np.array(m))
def th_marks(s):
    w, h = 1600, 900; x = np.zeros((h, w), np.uint8)
    for a in range(100, w, 280):
        for b in range(90, h, 240): cv2.line(x, (a - 9, b), (a + 9, b), 200, 2); cv2.line(x, (a, b - 9), (a, b + 9), 200, 2)
    return premul(np.full((h, w, 3), hexc(s.q.get('color', s.st.get('ink', 'white'))), np.uint8), x)
def th_grid(s):
    w, h = 1600, 900; x = np.zeros((h, w), np.uint8); [cv2.line(x, (a, 0), (a, h), 120 if a % 400 else 220, 1) for a in range(0, w, 80)]; [cv2.line(x, (0, b), (w, b), 120 if b % 400 else 220, 1) for b in range(0, h, 80)]; y, z = np.mgrid[0:h, 0:w].astype(F4); r = np.hypot(z / w - .5, y / h - .5) * 2; return premul(np.full((h, w, 3), hexc(s.q.get('color', s.st.get('ink', 'white'))), np.uint8), (x * np.clip(1.1 - r, 0, 1)).astype(np.uint8))
def th_plate(s): w, h = 600, max(20, int(600 / s.q.get('shape', 6))); n = (noise(w, h, s.seed, 8.) * 50 + 205).astype(np.uint8); return premul(np.full((h, w, 3), hexc(s.q.get('color', s.st.get('accent', 'red'))), np.uint8), n)
THING = dict(filmstrip=th_filmstrip, paper=th_paper, tape=th_tape, ink=th_ink, splash=th_splash, notes=th_notes, marks=th_marks, grid=th_grid, plate=th_plate)
EDGE = {k: k for k in ('ink', 'brush', 'burn', 'wipe', 'rise-in', 'light')}; EDGE['rise-in'] = 'rise'; LETTERS = ('flip', 'focus', 'type', 'rise', 'pop', 'scatter', 'track', 'slam', 'fade', 'cut', *EDGE); WAYS = ('fade', 'focus', 'pop', 'slam', 'drop', 'swing', 'zoomout', 'from-left', 'from-right', 'from-top', 'from-bottom', 'trace', 'cut', *EDGE)
FLY = dict(out=(0, 0, -3.4), left=(3.1, .25, 0), right=(-3.1, -.2, 0), up=(.2, 2.1, 0), down=(-.2, -2.1, 0), **{'in': (.0, 0, 3.3)}, diagonal=(2.6, 1.6, 0), dive=(1.1, .5, 3.2), far=(-1.4, .5, -3.4))


class World:
    """P: {"w": pixels, "h":, "fps":, "stations": [...]} with exact times, made by edit.py."""
    def __init__(s, P, w, h, fps=30):
        s.P = P; s.w, s.h, s.asp, s.fps = w, h, w / h, fps; s.k = h / 1080 if w >= h else w / 1080; s.S = []; O = np.zeros(3); s.L = {}; s.g = {}; s.alpha = False; s.still = False
        for n, q in enumerate(P['stations']):
            q = dict(q, n=n, id=q.get('id', f'station {n + 1}')); f = q.get('fly', 'in')
            if isinstance(f, dict):      # one take: through a thing of the station before, or out of it into a thing of this one
                k = next(iter(f), None)
                if k not in ('through', 'into') or not n: raise SystemExit(f"{q['id']}: \"fly\" can be {{\"through\": name of a layer in the station before}} or {{\"into\": name of a layer in this station}}")
                L_ = P['stations'][n - 1 if k == 'through' else n]['layers']; q['door'] = (k, next((i for i, l in enumerate(L_) if l.get('name') == f[k]), None)); q['slow'] = f.get('slow', q.get('slow', 1.)); q['fly'] = f = 'cut'
                if q['door'][1] is None: raise SystemExit(f"{q['id']}: no layer with the \"name\" \"{q['door'] and P['stations'][n]['fly'][k]}\"")
            if n and f != 'cut': O = O + np.array(FLY[f] if isinstance(f, str) else f, float) * (1, 1, 1)
            elif n: O = O + (0, 0, 60)
            q['O'] = tuple(O); s.S.append(q)
        s.smoke = [cv2.merge([(np.clip(noise(480, 270, 60 + i, 1.4) - .42, 0, 1) ** 1.4 * 255 * 1.6).clip(0, 255).astype(np.uint8)] * 3) for i in range(2)]; R = np.random.default_rng(4); s.dust = R.random((150, 5)).astype(F4)
        y, x = np.mgrid[0:h, 0:w].astype(F4); r = ((x / w - .5) ** 2 * 1.1 + (y / h - .5) ** 2) * 2; s.vig = {}; s.r = np.clip(r, 0, 1)
    def close(s):
        for L in s.L.values(): [l.clip.close() for l in L if getattr(l, 'clip', None)]
        s.L = {}
    def layers(s, n):
        if n not in s.L:
            for k in [k for k in s.L if abs(k - n) > 2]: [c.close() for l in s.L[k] for c in (getattr(l, 'clip', None), getattr(l, 'mclip', None), getattr(l, 'scr', None)) if c]; del s.L[k]
            A = [Layer(s, s.S[n], q, i) for i, q in enumerate(s.S[n]['layers'])]
            for l in A:      # what sticks to a point of another layer
                if l.q.get('follow'): l.tie(next(o for o in A if o.q.get('name') == l.q['follow']['layer']))
            for l in A:
                if hasattr(l, 'on'): l.mates = [o for o in A if getattr(o, 'on', None) is l.on and o.q['follow']['at'] == l.q['follow']['at']]
            for l in A:      # a thing that goes along from the station before
                if l.q.get('carry') and n:
                    l.old = next((o for o in s.layers(n - 1) if o.q.get('name') == l.q['carry']), None)
                    if l.old is None or hasattr(l.old, 'G') or hasattr(l, 'G'): raise SystemExit(f"{s.S[n]['id']}: \"carry\": \"{l.q['carry']}\" is no photo, clip, map or chart with that \"name\" in the station before")
                    l.old.gone = s.S[n]['t0'] - .5 * s.S[n].get('slow', 1.)
            s.L[n] = sorted(A, key=lambda l: -l.z)
        return s.L[n]
    # ---- the camera
    def way(s, t):
        """Which stations are seen, how far the flight is (0..1) and how fast the camera is now (0..1)."""
        n = max([i for i, q in enumerate(s.S) if q['t0'] <= t + 1e-6], default=0); nxt = s.S[n + 1] if n + 1 < len(s.S) else None
        if nxt and nxt.get('fly', 'in') != 'cut':
            pre = .5 * nxt.get('slow', 1.)
            if t > nxt['t0'] - pre: u = (t - nxt['t0'] + pre) / pre; return n, n + 1, .36 * u ** 3.4, u ** 2.4
        if n and s.S[n].get('fly', 'in') != 'cut':
            pre = .5 * s.S[n].get('slow', 1.); v0 = .36 * 3.4 / pre; tau = .64 / v0; u = t - s.S[n]['t0'] + 1e-6; e = math.exp(-u / tau)
            if u < 2.2 * s.S[n].get('slow', 1.): return n - 1, n, 1 - .64 * e, e
        return n, n, 1., 0.
    def rest(s, n, t):
        """Where the camera of a station is without a flight: it never stands still."""
        q = s.S[n]; O = np.array(q['O'], float); u = t - q['t0']; d = q.get('drift') or [(.012, .004, .055, .25), (-.014, .003, .05, -.3), (.010, -.006, -.045, .28), (-.010, -.004, .06, .22)][n % 4]; h = q.get('hand', .5) * .0035; L = max(1., q['t1'] - q['t0']); mid = min(u, 14) - min(4., L) * .5; d = [v * min(1., 7 / L) for v in d]      # a long station drifts more slowly, or it would show its edges
        return O + (d[0] * mid + h * C.wave(t, 1), d[1] * mid + h * C.wave(t, 2), -D + d[2] * (min(u, L) - (L if d[2] > 0 else 0))), q.get('roll', 0.) + d[3] * mid + h * 40 * C.wave(t, 3)
    def turned(s, n, t):
        """How the camera of a station looks from the side: it goes slowly round the layers, so that near and far ones shift against each other. "orbit": [degrees sideways, degrees up], 0 for none."""
        q = s.S[n]; o = q.get('orbit', s.P.get('orbit', [2.4, .9])); o = [o, o * .35] if isinstance(o, (int, float)) else o; u = clip01((t - q['t0']) / max(2., min(9., q['t1'] - q['t0']))); g = (1 if n % 2 else -1) * (1 - 1.7 * (.5 * u + .5 * smooth(u))); return np.array([o[0] * g, o[1] * g * (1 if n % 3 else -1)])
    def door(s, t):
        """One take: (station that is seen, station in the door, layer that is the door, 0 far .. 1 the door fills the picture)."""
        n = max([i for i, q in enumerate(s.S) if q['t0'] <= t + 1e-6], default=0); T = lambda q: 1.15 * q.get('slow', 1.); g = lambda u: (lambda x: x * x * x * (x * (6 * x - 15) + 10))(clip01(u))
        if n + 1 < len(s.S) and s.S[n + 1].get('door', (0,))[0] == 'through' and t > s.S[n + 1]['t0'] - T(s.S[n + 1]): q = s.S[n + 1]; i = q['door'][1]; return n, n + 1, next(l for l in s.layers(n) if l.i == i), g((t - q['t0'] + T(q)) / T(q))
        if n and s.S[n].get('door', (0,))[0] == 'into' and t < s.S[n]['t0'] + T(s.S[n]): q = s.S[n]; i = q['door'][1]; return n, n - 1, next(l for l in s.layers(n) if l.i == i), 1 - g((t - q['t0']) / T(q))
    def cam(s, t):
        d = s.door(t)
        if d:      # the camera goes to the door until it fills the picture; far away and close by it seems equally fast
            a, b, l, u = d; P0, r0 = s.rest(a, t); Q = l.inner(t); C_ = Q.mean(0).astype(float); hh = float(np.linalg.norm(Q[3] - Q[0])); ww = float(np.linalg.norm(Q[1] - Q[0])); z0 = C_[2] - P0[2]; z1 = D * min(hh, ww / s.asp) * .985; z = z0 ** (1 - u) * z1 ** u; f = z / z0 * (1 - smooth(u)); e = Q[1] - Q[0]; r1 = math.degrees(math.atan2(e[1], e[0])); w = s.turned(a, t) * (1 - smooth(u)); return dict(P=np.array([C_[0] - (C_[0] - P0[0]) * f, C_[1] - (C_[1] - P0[1]) * f, C_[2] - z]), r=r0 + (r1 - r0) * u, a=a, b=a, p=1., v=.35 * 4 * u * (1 - u), w=w, door=(b, l, u))
        a, b, p, v = s.way(t); P, r = s.rest(b, t)
        if a != b: Q, q = s.rest(a, t); f = s.S[b].get('spin', 0.); g = p; P = Q + (P - Q) * g; r = q + (r - q) * g + f * (p if p < .5 else p - 1) * 2 * min(1, v * 1.6)
        w = s.turned(b, t)
        if a != b: w = s.turned(a, t) * (1 - p) + w * p + np.array([(-1 if FLY.get(s.S[b].get('fly', 'in'), (0,))[0] < 0 else 1) * 7. if FLY.get(s.S[b].get('fly', 'in'), (0,))[0] else 0, 0]) * min(1, v) * (1 - abs(2 * p - 1)) * .8
        for q in s.P.get('shakes', []):      # a blow shakes the camera for a moment
            u = t - q
            if 0 <= u < .5: e = math.exp(-u * 9) * .02; P = P + (e * math.sin(u * 70), e * math.cos(u * 83), 0)
        k = s.P.get('pulse', 0)
        if k:      # the camera breathes with the music: a small push on every beat, a larger one on the first of a bar
            for q, bar in s.P.get('pulses', []):
                u = t - q
                if 0 <= u < .6: P = P + (0, 0, .022 * k * (1. if bar else .45) * math.exp(-u * 7) * min(1, u * 30))
        return dict(P=P, r=r, a=a, b=b, p=p, v=v, w=w)
    def project(s, Q, cam):
        q = Q - cam['P'].astype(F4); y_, p_ = (math.radians(v) for v in cam.get('w', (0, 0)))
        if y_ or p_:      # round the point the camera looks at
            z = q[:, 2] - D; c, d = math.cos(y_), math.sin(y_); X, z = q[:, 0] * c + z * d, z * c - q[:, 0] * d; c, d = math.cos(p_), math.sin(p_); Y, z = q[:, 1] * c - z * d, q[:, 1] * d + z * c; q = np.stack([X, Y, z + D], 1).astype(F4)
        z = q[:, 2]; r = math.radians(-cam['r']); c, d = math.cos(r), math.sin(r); up = s.P.get('room', 0.); f = D * s.H * (1 - up) / np.maximum(z, 1e-3); x, y = q[:, 0] * c - q[:, 1] * d, q[:, 0] * d + q[:, 1] * c; return np.stack([x * f + s.Wd / 2, y * f + s.H * (.5 - up / 2)], 1).astype(F4), z
    def put(s, X, tex, Q, cam, A, how, more=0.):
        P, z = s.project(Q, cam); zm = float(z.mean())
        if z.min() < .1 or A < .008: return
        A *= clip01((zm - .22) / .3); sig = (abs(1 / zm - 1 / D) * D * s.ap * (1 + 9 * cam['v']) + more * (.0011 if more else 0) * 1.0) * s.H; x0, y0 = P.min(0); x1, y1 = P.max(0); m = 2.6 * sig + 2; X0, Y0, X1, Y1 = max(0, int(x0 - m)), max(0, int(y0 - m)), min(s.Wd, int(x1 + m) + 1), min(s.H, int(y1 + m) + 1)
        if X1 - X0 < 2 or Y1 - Y0 < 2 or A < .008: return
        k = 1 if sig < 3 else 2 if sig < 7 else 4 if sig < 16 else 8; w, h = max(2, (X1 - X0 + k - 1) // k), max(2, (Y1 - Y0 + k - 1) // k); e = max(np.hypot(*(P[1] - P[0])), np.hypot(*(P[2] - P[3]))) / k; T = tex.pick(max(e / tex.L[0].shape[1], max(np.hypot(*(P[3] - P[0])), np.hypot(*(P[2] - P[1]))) / k / tex.L[0].shape[0])); th, tw = T.shape[:2]
        H = cv2.getPerspectiveTransform(F4([[0, 0], [tw, 0], [tw, th], [0, th]]), (P - F4((X0, Y0))) / k); x = cv2.warpPerspective(T, H, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        if sig / k >= .5: x = cv2.GaussianBlur(x, (0, 0), sig / k)
        if k > 1: x = cv2.resize(x, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_LINEAR)
        if A < .996: x = cv2.convertScaleAbs(x, alpha=A)
        lay(X[Y0:Y1, X0:X1], x, how=how)
    def shade(s, X, Q, cam, a):
        P, z = s.project(Q, cam)
        if z.min() < .2: return
        w, h = 160, round(160 * s.H / s.Wd); m = np.zeros((h, w), np.uint8); cv2.fillConvexPoly(m, np.int32(P * w / s.Wd), 255); m = cv2.GaussianBlur(m, (0, 0), 9); m = cv2.resize(cv2.convertScaleAbs(m, alpha=.7 * a), (s.Wd, s.H)); X[:] = cv2.multiply(X, cv2.merge([255 - m] * 3), scale=1 / 255)
    # ---- one picture
    def scene(s, t, W, H):
        s.Wd, s.H = W, H; s.ap = s.P.get('aperture', .0062); cam = s.cam(t); a, b, p, v = cam['a'], cam['b'], cam['p'], cam['v']; X = s.floor(b, cam, W, H)
        if a != b:
            A = s.floor(a, cam, W, H); g = smooth(clip01((p - .12) / .42)); X = cv2.addWeighted(A, 1 - g, X, g, 0) if g < 1 else X
            deep = s.S[b]['O'][2] - s.S[a]['O'][2]; out = 1 - smooth(clip01((p - (.45 if deep >= 0 else .42)) / .5)); L = [(l, out) for l in s.layers(a)] + [(l, smooth(clip01((p - .1) / .3))) for l in s.layers(b)]; L.sort(key=lambda q: -(q[0].z + q[0].st['O'][2])); q = [(l, k) for l, k in L]
        else: q = [(l, 1.) for l in s.layers(b)]
        lit = [(l, k) for l, k in q if l.q.get('shade') and l.t0 <= t <= l.t1 + .4]; first = next((i for i, (l, _) in enumerate(q) if l.q.get('shade')), None)
        for i, (l, k) in enumerate(q):
            if i == first:      # soft dark places behind all texts come first, so that none lies on another text
                for o, g in lit: s.shade(X, o.quad(t, w=o.w * 1.2 + .1, h=o.h * 1.4 + .08), cam, g * o.op * o.q['shade'] * clip01((t - o.t0) / .4))
            if hasattr(l, 'old'): k = 1.
            l.paint(X, t, cam, k)
        if cam.get('door'):      # the other station, seen in the door
            n, l, u = cam['door']; Q = s.project(l.inner(t), cam)[0]; g = smooth(clip01((u - .55) / .45)); Q = F4(Q * (1 - g) + F4([[0, 0], [W, 0], [W, H], [0, H]]) * g); g = smooth(clip01((u - .12) / .4)); f = getattr(s, '_door', None)
            if g > .01:
                c2 = dict(zip(('P', 'r'), s.rest(n, t)), a=n, b=n, p=1., v=0., w=s.turned(n, t)); Y = s.floor(n, c2, W, H); t2 = max(t, s.S[n]['t0'] + .001); [o.paint(Y, t2, c2, 1.) for o in s.layers(n)]; x0, y0 = np.maximum(0, np.floor(Q.min(0)).astype(int)); x1, y1 = np.minimum((W, H), np.ceil(Q.max(0)).astype(int) + 1)
                if x1 - x0 > 2 and y1 - y0 > 2:
                    k = max(np.hypot(*(Q[1] - Q[0])) / W, 1 / 16); j = 1
                    while k < .5 and j < 8: Y = cv2.resize(Y, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); k *= 2; j *= 2
                    h, w = Y.shape[:2]; M = cv2.getPerspectiveTransform(F4([[0, 0], [w, 0], [w, h], [0, h]]), Q - F4([x0, y0])); y = cv2.warpPerspective(Y, M, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); m = np.zeros(y.shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(np.round((Q - F4([x0, y0])) * 16))], 255, cv2.LINE_AA, 4); m = cv2.convertScaleAbs(m, alpha=g); m = cv2.merge([m] * 3); q = X[y0:y1, x0:x1]; q[:] = cv2.add(cv2.multiply(q, 255 - m, scale=1 / 255), cv2.multiply(y, m, scale=1 / 255))
        return X, cam
    def floor(s, n, cam, W, H):
        q = s.S[n]; g = q.get('ground', s.P.get('ground', 'dark'))
        if isinstance(g, str) and g not in GROUND: raise SystemExit(f'No ground "{g}". Grounds: ' + ', '.join(GROUND))
        T = s.g.get(g) or s.g.setdefault(g, Tex(ground(g, 1600, 1000, 1 + sorted(GROUND).index(g)))); d = cam['P'] - np.array(q['O']); z = max(.55, 3.2 - (d[2] + D)); z = min(z, 9.); f = D * H / z; wd = 5.6; k = f * wd / 1600; r = math.radians(-cam['r']); c, e = k * math.cos(r), k * math.sin(r); t = T.pick(k); m = 1600 / t.shape[1]; c *= m; e *= m; cx, cy = t.shape[1] / 2 + d[0] / wd * t.shape[1], t.shape[0] / 2 + d[1] / wd * t.shape[1]
        X = cv2.warpAffine(t, F4([[c, -e, W / 2 - c * cx + e * cy], [e, c, H / 2 - e * cx - c * cy]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        lit = q.get('light', s.P.get('light'))
        if lit:      # a lamp: [x, y, strength, colour]
            y, x = np.mgrid[0:27, 0:48].astype(F4); g = np.exp(-(((x / 48 - lit[0]) * 1.6) ** 2 + (y / 27 - lit[1]) ** 2) * 5); c3 = F4(hexc(lit[3] if len(lit) > 3 else None)); g = cv2.resize((g[..., None] * c3 * lit[2]).clip(0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_CUBIC); X = cv2.add(X, g)
        return X
    def at(s, t, speed=1., out_fps=30.):
        w, h = s.w, s.h; c0 = s.cam(t); c1 = s.cam(t + .5 / s.fps); d = float(np.hypot(*((c1['P'] - c0['P'])[:2]))) * h + abs((c1['P'] - c0['P'])[2]) * h * .35 + abs(c1['r'] - c0['r']) * .01 * h
        if d > 2.5 * s.k:      # half open shutter: the ways of all things during this picture are added up
            n = int(min(9, 3 + d / (9 * s.k))); q = 2 if d > 9 * s.k else 1; A = np.zeros((h // q, w // q, 3), F4)
            for i in range(n): cv2.accumulate(s.scene(t + .5 / s.fps * i / n, w // q, h // q)[0], A)
            X = cv2.convertScaleAbs(A, alpha=1 / n); X = cv2.resize(X, (w, h), interpolation=cv2.INTER_LINEAR) if q > 1 else X; cam = c0
        else: X, cam = s.scene(t, w, h)
        return s.lens(X, t, cam)
    def lens(s, X, t, cam):
        w, h = s.w, s.h; P = s.P; st = s.S[cam['b']]; air = st.get('air', P.get('air', ['dust', 'smoke', 'leak'])); air = {a: 1. for a in air} if isinstance(air, list) else air; sw, sh = 480, round(480 * h / w); O = np.zeros((sh, sw, 3), np.uint8); light = X[::40, ::40].mean() > 110
        if air.get('smoke'):
            for i, m in enumerate(s.smoke): dx, dy = t * (13 - 22 * i) - cam['P'][0] * 160, t * (-5 + 3 * i) - cam['P'][1] * 160; z = 1.7 + .5 * i; O = cv2.add(O, cv2.convertScaleAbs(cv2.warpAffine(m, F4([[z, 0, dx % 1632 - 800], [0, z, dy % 918 - 440]]), (sw, sh), borderMode=cv2.BORDER_REFLECT), alpha=.17 * air['smoke']))
        if air.get('leak'):
            y, x = np.mgrid[0:18, 0:32].astype(F4); c = hexc(P.get('leak', '#ff7a2a')); g = np.zeros((18, 32), F4)
            for i, (a, b) in enumerate(((.23, .9), (.17, .1))): px = .5 + .72 * math.sin(t * a * 2.1 + 2.4 * i); g += np.exp(-(((x / 32 - px) * 1.5) ** 2 + ((y / 18 - b) * .9) ** 2) * 6) * (.55 + .45 * math.sin(t * .9 + i * 2))
            g = g * .30 * air['leak'] + g * cam['v'] * .9; O = cv2.add(O, cv2.resize((g[..., None] * F4(c)).clip(0, 255).astype(np.uint8), (sw, sh), interpolation=cv2.INTER_CUBIC))
        if air.get('dust'):
            Q = s.dust[:int(90 * air['dust'])]; z = (Q[:, 2] * 3 + .5 - cam['P'][2] * .9) % 3 + .35; x = ((Q[:, 0] - cam['P'][0] * .5 / z + t * .012 * (Q[:, 3] - .5)) % 1) * sw * 4; y = ((Q[:, 1] - cam['P'][1] * .5 / z - t * .02 * Q[:, 4]) % 1) * sh * 4; q = np.zeros((sh * 2, sw * 2), np.uint8)
            for a, b, c, e in zip(x, y, z, Q[:, 4]): r = max(.6, abs(1 / c - .62) * 5); cv2.circle(q, (int(a * 2), int(b * 2)), int(r * 4), int((120 + 135 * e) / (1 + r * r * .35) * (.7 + .3 * math.sin(t * 2 + e * 9))), -1, cv2.LINE_AA, 2)
            q = cv2.GaussianBlur(q, (0, 0), .8); q = cv2.resize(q, (w, h), interpolation=cv2.INTER_LINEAR); q = cv2.merge([q] * 3); X = cv2.subtract(X, cv2.convertScaleAbs(q, alpha=.35)) if light else cv2.add(X, cv2.convertScaleAbs(q, alpha=.55))
        if O.any(): O = cv2.resize(O, (w, h), interpolation=cv2.INTER_LINEAR); X = 255 - cv2.multiply(255 - X, 255 - O, scale=1 / 255)
        g = P.get('glow', .22)      # bright things shine
        if g: q = cv2.resize(X, (w // 6, h // 6), interpolation=cv2.INTER_AREA); q = cv2.convertScaleAbs(cv2.subtract(q, np.full_like(q, 120)), alpha=1.8); q = cv2.resize(cv2.GaussianBlur(q, (0, 0), 9 * s.k), (w, h), interpolation=cv2.INTER_LINEAR); X = cv2.add(X, cv2.convertScaleAbs(q, alpha=g))
        for q in P.get('flashes', []):
            u = t - q['t']
            if -.02 <= u < .4: a = math.exp(-max(0, u) * 11); k = q.get('kind', 'white'); X = cv2.convertScaleAbs(X, alpha=1 + 1.2 * a, beta=90 * a) if k == 'white' else cv2.addWeighted(X, 1 - a * .85, 255 - X, a * .85, 0) if k == 'negative' else cv2.addWeighted(X, 1 - .7 * a, np.full_like(X, hexc(P.get('leak', '#ff5a2a'))), .7 * a, 0)
        c = P.get('split', 1.) * (1.1 + 9 * cam['v']) * s.k      # the lens parts red and blue towards the edge
        if c > .4:
            B, G, R = cv2.split(X); z = c / (w / 2); m = lambda q, e: cv2.warpAffine(q, F4([[1 + e, 0, -e * w / 2], [0, 1 + e, -e * h / 2]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); X = cv2.merge([m(B, -z), G, m(R, z)])
        v = st.get('vignette', P.get('vignette', .42)); k = round(v, 2)
        if k:
            if k not in s.vig: s.vig[k] = cv2.merge([(255 * (1 - k * s.r ** 1.15)).astype(np.uint8)] * 3)
            X = cv2.multiply(X, s.vig[k], scale=1 / 255)
        j = P.get('grade')
        if j: s.cm = getattr(s, 'cm', None) or C.curve(C.grade_of(j), {}); X = C.paint(X, s.cm)
        return X
    def go(s, k): return s.at(k / s.fps)


    def hidden(s, n):
        """Letters of a station that stand behind something when the camera has arrived. [(text, hidden letters, all letters)]"""
        q = s.S[n]; W, H = 640, round(640 * s.h / s.w); O = []; nxt = s.S[n + 1]['t0'] - .52 if n + 1 < len(s.S) else q['t1'] - .3
        s.Wd, s.H, s.ap = W, H, 0.; L = s.layers(n)
        for l in L:
            if 'text' not in l.q or l.q.get('hide') or l.op < .5 or abs(l.rx) > 30 or l.t0 > nxt: continue
            t = min(nxt, l.t1); cam = s.cam(t); m = np.zeros((H, W, 3), np.uint8); c = l.whole.L[0]; keep = l.op; l.op = 1.; w = c.copy(); w[..., :3] = c[..., 3:]; s.put(m, Tex(w), l.quad(t, w=l.ws[0], h=l.ws[1]), cam, 1., 'normal'); l.op = keep; m = m[..., 0] > 120
            A, B = np.zeros((H, W, 3), np.uint8), np.full((H, W, 3), 255, np.uint8)
            for o in L[L.index(l) + 1:]:
                if o.q.get('opacity', 1) > .5 and o.blend == 'normal' and 'text' not in o.q and 'count' not in o.q and 'draw' not in o.q:
                    for X in (A, B): o.paint(X, t, cam, 1.)
            free = cv2.absdiff(A, B).max(2) > 110; k, C1 = cv2.connectedComponents(m.astype(np.uint8)); big = [i for i in range(1, k) if (C1 == i).sum() > 25]
            if len(big) > 1 or big: O.append((' '.join(l.q['text'].split()) if isinstance(l.q['text'], str) else ' '.join(l.q['text']), round(sum(max(0., 1 - 1.6 * free[C1 == i].mean()) for i in big), 1), len(big)))
        return O

    def stuck(s, n):
        """Labels that follow a thing: [text, part of the time it is lost, part of the time it stands outside the picture]."""
        q = s.S[n]; O = []; end = s.S[n + 1]['t0'] - .55 if n + 1 < len(s.S) else q['t1'] - .3; s.Wd, s.H = 640, round(640 * s.h / s.w); L = s.layers(n)
        for l in L:
            if not l.q.get('follow'): continue
            T = np.arange(l.t0 + .4, max(l.t0 + .5, min(end, l.t1)), .2); lost = out = 0
            for t in T:
                sure = l.base(t)[3]; lost += sure < .5
                if sure >= .5: w, h = getattr(l, 'ws', (l.w if hasattr(l, 'w') else .1, l.h if hasattr(l, 'h') else .1)); P, z = s.project(l.quad(t, w=w, h=h), s.cam(t)); out += P[:, 0].min() < -.01 * s.Wd or P[:, 0].max() > 1.01 * s.Wd or P[:, 1].min() < -.01 * s.H or P[:, 1].max() > 1.01 * s.H
            name = l.q.get('text') or l.q.get('draw') or 'layer'; O.append([' '.join(name) if isinstance(name, list) else str(name), round(lost / len(T), 2), round(out / len(T), 2) if 'text' in l.q else 0.])
        return O

def map_times(l):
    """When something new comes on the map of a layer."""
    if l.get('chart'): import graph; return graph.times(l['chart'])
    m = l.get('map') or {}; return sorted({x['t0'] for k in ('moves', 'routes', 'places', 'areas', 'names', 'borders') if isinstance(m.get(k), list) for x in m[k] if 't0' in x} | {m['clock']['t0'] for _ in [0] if m.get('clock')} | {a + b for r in m.get('routes', []) for a, b in [(r['t0'], r.get('dur', 2.5))]})
def events(P):
    """What can be heard: flights, blows, letters. [(time, kind, strength)] for the sound list."""
    O = []
    for n, q in enumerate(P['stations']):
        if n and q.get('fly', 'in') != 'cut': O.append((q['t0'], 'flight', 1.))
        for l in q['layers']:
            for m in (l.get('map') or {}).get('moves', []): O.append((m['t0'], 'flight', .8))
            if l.get('in') == 'slam': O.append((l['t0'], 'blow', 1.))
            elif l.get('in') in ('drop', 'pop') and 'file' in l: O.append((l['t0'], 'paper', .6))
            elif l.get('in') == 'type': O.append((l['t0'], 'keys', .5))
    return O
