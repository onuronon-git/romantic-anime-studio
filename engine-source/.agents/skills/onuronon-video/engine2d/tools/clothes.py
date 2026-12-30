#!/usr/bin/env python3
"""Clothes drawn by code, no picture model needed.

  clothes.py NAME suit [--color "#4a5160"] [--vest "#5b6372"] [--tie "#5e2733"] [--trousers "#3e4451"]
  clothes.py NAME dress [--color] [--vest = trim and buttons] [--tie = brooch] [--shirt = yoke and collar] [--hem 6] [--wide 25]
  clothes.py NAME doublet           long coat with breeches, 17th and 18th century (drawn, from pattern/)

The garment is described once on a body (angle round the body, height above the floor) and drawn from five angles, so every seam,
lapel and button is at the same place on the cloth in each view and the turn between them is exact. A new garment is a new list of
shapes in GARMENTS."""
import sys, json, pathlib, argparse
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import build_character as B
CH = pathlib.Path(__file__).resolve().parent.parent / 'characters'; PX, TOP, PAD, S = 22.9, 148., 40, 2; INK = (12, 9, 11); VIEWS = {'front': 0, 'view22': 22, 'three_quarter': 45, 'view67': 67, 'profile': 90}
#        height, half width, half depth, middle of the depth
BODY = [(147, 6.7, 6.6, -.2), (143.5, 7.4, 7.0, .2), (141, 11.6, 7.8, -.4), (138, 16.8, 8.6, -1.2), (134.5, 19.0, 9.3, -1.3), (129, 18.7, 10.4, -.8), (120, 17.0, 11.3, 0), (110, 15.4, 11.2, .3), (100, 14.6, 10.9, .3), (92, 15.7, 11.6, .1), (84, 17.0, 12.4, 0), (82, 17.2, 12.5, 0)]
# a woman's bodice: narrower shoulders, a waist, room for the bust
WOMAN = [(147, 5.7, 5.8, -.2), (143.5, 6.3, 6.1, .2), (141, 9.6, 6.9, -.4), (138, 14.4, 7.9, -1.0), (134.5, 16.6, 8.9, -.6), (129, 16.3, 10.6, .5), (122, 15.2, 11.6, 1.2), (114, 13.1, 9.9, .8), (106, 11.6, 8.7, .3), (102, 11.6, 8.7, .2), (92, 14.6, 10.8, 0), (84, 16.8, 12.0, 0), (82, 17.0, 12.1, 0)]
hexbgr = B.hexbgr
mul = lambda c, k: tuple(float(min(255, v * k)) for v in c)


class Body:
    def __init__(s, yaw, H=172., table=BODY):
        s.y = np.radians(yaw); s.k = H / 172; t = np.array(table)[::-1]; ys = np.linspace(82, 147, 400); s.t = [ys] + [np.convolve(np.pad(np.interp(ys, t[:, 0], t[:, i]), 12, mode='edge'), np.ones(25) / 25, 'valid') for i in (1, 2, 3)]
        w = max(abs(s.edge(h)[i][0]) for h in range(82, 147, 3) for i in (0, 1)); s.cx = w * PX + PAD
    def abz(s, h): return [np.interp(h, s.t[0], s.t[i]) for i in (1, 2, 3)]
    def raw(s, th, h, out=0.):
        a, b, z = s.abz(h); X, Z = (a + out) * np.sin(th), (b + out) * np.cos(th) + z; return X * np.cos(s.y) + Z * np.sin(s.y)
    def lim(s, h):      # the angles at the left and right outline
        a, b, _ = s.abz(h); m = np.arctan2(a * np.cos(s.y), b * np.sin(s.y)); return m - np.pi, m
    def edge(s, h): l, r = s.lim(h); return (s.raw(l, h), h), (s.raw(r, h), h)
    def px(s, x, h): return np.stack([np.asarray(x) * PX + s.cx, (TOP - np.asarray(h)) * PX], -1)
    def at(s, deg, h, out=0.):
        th = np.radians(np.asarray(deg, float)); h = np.asarray(h, float); l, r = s.lim(h); return s.px(s.raw(np.clip(th, l, r), h, out), h)
    def seen(s, deg, h): l, r = s.lim(h); return l + .04 < np.radians(deg) < r - .04


class Paint:
    def __init__(s, body, height): s.b = body; s.w = int(body.cx * 2); s.h = height; s.im = np.zeros((height * S, s.w * S, 3), np.float32); s.a = np.zeros((height * S, s.w * S), np.float32)
    def mask(s, P): m = np.zeros(s.a.shape, np.uint8); cv2.fillPoly(m, [np.round(np.asarray(P) * S * 8).astype(np.int32)], 255, cv2.LINE_AA, 3); return m / 255.
    def fill(s, P, col, clip=None):
        m = P if isinstance(P, np.ndarray) and P.shape == s.a.shape else s.mask(P); m = m if clip is None else m * clip; s.im = s.im * (1 - m[..., None]) + np.array(col, np.float32) * m[..., None]; s.a = np.maximum(s.a, m); return m
    def line(s, P, th=5., col=INK, clip=None, taper=True):
        P = np.asarray(P, float) * S; u = np.linspace(0, 1, len(P)); w = th * S * (np.clip(np.sin(np.pi * u) * 2.2, .25, 1) if taper else 1); m = B.taper(s.a.shape, P, w) / 255.; s.fill(m, col, clip)
    def out(s): im = cv2.resize(s.im, (s.w, s.h), interpolation=cv2.INTER_AREA); a = cv2.resize(s.a, (s.w, s.h), interpolation=cv2.INTER_AREA); return np.dstack([np.clip(im, 0, 255), a * 255]).astype(np.uint8)


def curve(b, pts, n=24, out=0.):
    """Points (angle, height) on the cloth -> a smooth line in the picture."""
    P = np.array(B.spline([[p[0] * 10, p[1] * 10] for p in pts], n)) / 10; return b.at(P[:, 0], P[:, 1], out)


def patch(b, *sides): return np.concatenate([curve(b, q) if len(q) > 2 else b.at(*np.array([np.linspace(q[0], q[1], 24)[:, i] for i in (0, 1)])) for q in sides])


def suit(yaw, c, H):
    b = Body(yaw, H); hem = 84.; p = Paint(b, int((TOP - 82) * PX)); hs = np.linspace(143.2, hem, 150); L = np.array([b.px(*b.edge(h)[0]) for h in hs]); R = np.array([b.px(*b.edge(h)[1]) for h in hs]); base, dark = c['color'], mul(c['color'], .62); front = lambda d: d
    # skirt of the jacket: round corners in front, open below the button
    th = np.linspace(*[np.degrees(v) for v in b.lim(hem)], 90); cut = np.clip(1 - np.abs(th) / 20, 0, 1) ** 1.6 * 9; bottom = b.at(th, hem + cut) + np.c_[np.zeros(90), np.where(np.abs(th) < 20, 0, 1.2 * PX * .4 * np.cos(np.radians(th)))]
    # inside of the collar at the back of the neck, then shirt, tie, vest: all seen through the opening of the jacket
    back = b.at(np.linspace(*[np.degrees(v) for v in b.lim(146)], 40), 144.9 + 0 * np.arange(40)); inner = p.fill(np.r_[back + [0, -4], b.at(np.linspace(*[np.degrees(v) for v in b.lim(141)], 40)[::-1], 141 + 0 * np.arange(40))], mul(c['shirt'], .62))
    sil = p.mask(np.r_[L, bottom, R[::-1]]); grow = p.mask(np.r_[L + [-5, 0], bottom + [0, 5], R[::-1] + [5, 0]]); grow = np.maximum(grow, sil); p.fill(grow, INK); body = p.fill(sil, base)
    lapin = [(-52, 144), (-33, 134), (-17, 121), (3, 108)]; lapinR = [(52, 144), (33, 134), (17, 121), (3, 108)]
    V = patch(b, lapin, lapinR[::-1]); v = p.mask(V) * sil; p.fill(v, c['shirt'])
    p.fill(patch(b, [(20, 140), (24, 128), (4, 112)], [(4, 112), (52, 128), (52, 141)]), mul(c['shirt'], .82), v)
    vest = p.fill(patch(b, [(-40, 126), (-16, 119.5), (0, 114.5)], [(0, 114.5), (16, 119.5), (40, 126)], [(40, 126), (3, 104)], [(3, 104), (-40, 126)]), c['vest'], v); p.line(curve(b, [(-40, 126), (-16, 119.5), (0, 114.5)]), 5, INK, v); p.line(curve(b, [(0, 114.5), (16, 119.5), (40, 126)]), 5, INK, v)
    tie = patch(b, [(-4.5, 139), (-7.5, 126), (-8.5, 112)], [(-8.5, 112), (8.5, 112)], [(8.5, 112), (7.5, 126), (4.5, 139)]); tm = v * (1 - vest); p.fill(tie, c['tie'], tm); p.fill(patch(b, [(2, 139), (3, 126), (3, 112)], [(3, 112), (8.5, 112)], [(8.5, 112), (7.5, 126), (4.5, 139)]), mul(c['tie'], .68), tm)
    for q in ([(-4.5, 139), (-7.5, 126), (-8.5, 112)], [(4.5, 139), (7.5, 126), (8.5, 112)]): p.line(curve(b, q), 4.5, INK, tm, False)
    if b.seen(0, 112): q = b.at(0, 112.); m = p.mask([[q[0] + 6 * np.cos(a), q[1] + 6 * np.sin(a)] for a in np.linspace(0, 6.28, 20)]); p.fill(m, mul(c['vest'], .5), v)
    # shade on the side away from the light, and folds
    p.line(back + [0, -4], 5, INK, None, False)
    lo, hi = [np.degrees(b.lim(110.)[i]) for i in (0, 1)]; s0 = hi - 40; sh = patch(b, [(s0 + 6, 144), (s0, 128), (s0 + 9, 112), (s0 + 2, 98), (s0 - 4, 84)], [(s0 - 4, 82.5), (hi + 30, 82.5)], [(hi + 30, 84), (hi + 30, 144)]); shade = cv2.GaussianBlur(p.mask(sh), (0, 0), 1.2) * sil; mult = 1 - .34 * shade; p.im *= mult[..., None]
    jacket = sil * (1 - v)
    for q, w in (([(-62, 113), (-46, 110.5), (-30, 109.5)], 6), ([(-66, 108), (-44, 106.5), (-20, 107)], 5), ([(62, 112), (46, 110), (34, 109.5)], 6), ([(70, 122), (64, 117), (60, 113)], 5), ([(-70, 124), (-62, 119), (-58, 114)], 6), ([(150, 118), (146, 108), (150, 100)], 5), ([(-140, 118), (-146, 106), (-140, 98)], 5)):
        if b.seen(q[1][0], q[1][1]): p.line(curve(b, q), w, mul(base, .5), jacket)
    # light strokes like a brush
    for q, w in (([(-58, 131), (-50, 122), (-50, 114)], 9), ([(-66, 100), (-60, 93), (-58, 88)], 8), ([(20, 100), (22, 94), (24, 88)], 6)):
        if b.seen(q[1][0], q[1][1]): p.line(curve(b, q), w, mul(base, 1.28), jacket)
    # side seam, dart, pockets
    for s in (-1, 1):
        for q, w in (([(s * 100, 124), (s * 98, 104), (s * 98, 84.5)], 3.5), ([(s * 44, 117), (s * 43, 106), (s * 46, 97)], 3)):
            if b.seen(q[1][0], q[1][1]): p.line(curve(b, q), w, mul(base, .45), jacket)
        if b.seen(s * 60, 96): fl = patch(b, [(s * 38, 97.2), (s * 78, 97.8)], [(s * 78, 97.8), (s * 78, 93.4)], [(s * 78, 93.4), (s * 38, 92.8)], [(s * 38, 92.8), (s * 38, 97.2)]); m = p.mask(fl) * jacket; p.fill(m, mul(base, .92 if s < 0 else .72)); p.line(np.r_[fl, fl[:1]], 4, INK, jacket, False)
    # right side laps over left: front edge from the button to the hem
    p.line(curve(b, [(3, 108), (3.5, 101), (2, 94), (-7, 86.5)]), 6, INK, jacket, False)
    for h in (107, 100.5):
        if b.seen(-3, h): q = b.at(-3.5, h); m = p.mask([[q[0] + 10 * np.cos(a) * max(.45, np.cos(b.y + .06)), q[1] + 10 * np.sin(a)] for a in np.linspace(0, 6.28, 24)]); p.fill(m, INK); m = p.mask([[q[0] - 1 + 7 * np.cos(a) * max(.45, np.cos(b.y + .06)), q[1] - 1 + 7 * np.sin(a)] for a in np.linspace(0, 6.28, 24)]); p.fill(m, mul(base, .7))
    # lapels with their notch, and the collar round the neck
    for s, inn in ((1, lapinR), (-1, lapin)):
        out = [(s * 70, 139.5), (s * 58, 134.6), (s * 47, 133.4)]; low = [(s * 60, 131.4), (s * 47, 122), (s * 20, 113), (3, 107.6)]
        lp = patch(b, inn[1:][::-1], [inn[1], (s * 47, 133.4)], [(s * 47, 133.4), (s * 60, 131.4)], low); col = mul(base, 1.14 if s < 0 else .86); m = p.fill(lp, col, sil)
        cl = patch(b, [(s * 53, 144.4), (s * 34, 134.6)], [(s * 34, 134.6), (s * 47, 133.4)], [(s * 47, 133.4), (s * 58, 134.6), (s * 78, 139.2)], [(s * 78, 139.2), (s * 100, 143.6)], [(s * 100, 145.2), (s * 53, 145)]); p.fill(cl, mul(base, 1.05 if s < 0 else .8), np.maximum(sil, 0)); vis = np.maximum(sil, grow)
        p.line(curve(b, low), 6, INK, vis, False); p.line(b.at([s * 47, s * 60], [133.4, 131.4]), 6, INK, vis, False); p.line(b.at([s * 34, s * 47], [134.6, 133.4]), 5, INK, vis, False); p.line(curve(b, [(s * 47, 133.4), (s * 58, 134.6), (s * 78, 139.2), (s * 100, 143.4)]), 6, INK, vis, False); p.line(curve(b, inn), 6, INK, vis, False)
    # back of the jacket collar, then the shirt collar that closes round the neck
    lo, hi = [np.degrees(v) for v in b.lim(143.4)]; t = np.linspace(lo, hi, 60); k = np.abs(t) > 50; 
    if k.any():
        for g in (t[(t < -50)], t[(t > 50)]):
            if len(g) > 2: q = np.r_[b.at(g, 145.3 + 0 * g, .5), b.at(g[::-1], np.interp(np.abs(g[::-1]), [50, 100], [143.2, 140.6]), .5)]; p.fill(np.r_[q], INK); q = np.r_[b.at(g, 145. + 0 * g, .3), b.at(g[::-1], np.interp(np.abs(g[::-1]), [50, 100], [143.4, 141.]), .3)]; p.fill(q, mul(base, 1.05 if g[0] < 0 else .8))
    for s in (1, -1):
        g = np.linspace(s * 3, s * 120, 40); topc = np.interp(np.abs(g), [0, 40, 120], [141.0, 143.6, 145.8]); low = np.interp(np.abs(g), [3, 17, 24, 50, 120], [139.8, 136.2, 137.4, 141.4, 143.8]); q = np.r_[b.at(g, topc, .25), b.at(g[::-1], low[::-1], .35)]; vis = np.ones_like(sil); area = p.mask(q); ink = cv2.dilate((area * 255).astype(np.uint8), cv2.getStructuringElement(2, (11, 11))) / 255.; p.fill(ink, INK); p.fill(area, c['shirt'] if s < 0 else mul(c['shirt'], .86))
    if b.seen(0, 139): kn = patch(b, [(-9, 141.2), (9, 141.2)], [(9, 141.2), (5, 136.6)], [(5, 136.6), (-5, 136.6)], [(-5, 136.6), (-9, 141.2)]); area = p.mask(kn); p.fill(cv2.dilate((area * 255).astype(np.uint8), cv2.getStructuringElement(2, (9, 9))) / 255., INK); p.fill(area, c['tie']); p.fill(patch(b, [(2, 141.2), (9, 141.2)], [(9, 141.2), (5, 136.6)], [(5, 136.6), (2, 136.6)]), mul(c['tie'], .68))
    return finish(p, b, yaw)


def finish(p, b, yaw):
    # landmarks: points of the cloth that every view shares, and the outline
    lm, skip = {}, []
    for i, h in enumerate((144.5, 139, 132, 122, 111, 100, 91, 84)):
        e = b.edge(h); lm[f'oL{i}'], lm[f'oR{i}'] = b.px(*e[0]).tolist(), b.px(*e[1]).tolist()
        for d in (-60, -30, 0, 30, 60):
            n = f'p{d}_{i}'.replace('-', 'm'); lm[n] = b.at(d, h).tolist()
            if not b.seen(d, h) or min(abs(lm[n][0] - lm[f'oL{i}'][0]), abs(lm[n][0] - lm[f'oR{i}'][0])) < 26: skip.append(n)
    g = np.linspace(-75, 75, 30); th = np.linspace(max(-120, np.degrees(b.lim(145.)[0])), min(120, np.degrees(b.lim(145.)[1])), 40); topc = np.interp(np.abs(th), [0, 40, 120], [141.2, 143.8, 146.0]); op = np.r_[b.at(th, topc, .3), [[b.at(th[-1], 146.)[0] + 0, -30], [b.at(th[0], 146.)[0], -30]]]
    f = lambda q: [round(float(q[0]), 1), round(float(q[1]), 1)]
    return p.out(), dict(yaw=yaw, anchor=[round(b.cx, 1), 0], lm={k: f(v) for k, v in lm.items()}, opening=[f(q) for q in op], **({'skip': skip} if skip else {}))


def dress(yaw, c, H):
    """Bodice with a high collar, a yoke, buttons and a waist. The skirt below it is live cloth: core/wear.js."""
    b = Body(yaw, H, WOMAN); p = Paint(b, int((TOP - 82) * PX)); hs = np.linspace(146.4, 83, 170); L = np.array([b.px(*b.edge(h)[0]) for h in hs]); R = np.array([b.px(*b.edge(h)[1]) for h in hs]); base = c['color']; lo_, hi_ = [np.degrees(v) for v in b.lim(120.)]
    grow = p.mask(np.r_[L + [-5, 0], R[::-1] + [5, 0]]); sil = p.mask(np.r_[L, R[::-1]]); p.fill(grow, INK); p.fill(sil, base)
    g = np.linspace(-175, 175, 90)
    # shade away from the light, below the bust and round the waist
    s0 = hi_ - 38; sh = patch(b, [(s0 + 8, 144), (s0, 128), (s0 + 12, 114), (s0 + 2, 98), (s0 - 4, 84)], [(s0 - 4, 82.5), (hi_ + 40, 82.5)], [(hi_ + 40, 84), (hi_ + 40, 144)]); sh = cv2.GaussianBlur(p.mask(sh), (0, 0), 1.2) * sil; p.im *= (1 - .34 * sh)[..., None]
    for s in (-1, 1):
        if b.seen(s * 34, 116): p.line(curve(b, [(s * 62, 119), (s * 40, 114.6), (s * 14, 115.2)]), 7, mul(base, .5), sil)
        for q, w in (([(s * 30, 113), (s * 24, 108), (s * 20, 103)], 5), ([(s * 52, 112), (s * 42, 107), (s * 38, 103)], 4), ([(s * 84, 128), (s * 74, 121), (s * 72, 112)], 5), ([(s * 98, 122), (s * 96, 110), (s * 96, 103)], 3.5)):
            if b.seen(*q[1]): p.line(curve(b, q), w, mul(base, .48), sil)
    for q, w in (([(-52, 131), (-46, 124), (-48, 118)], 9), ([(-30, 111), (-26, 107), (-25, 104)], 7), ([(24, 130), (28, 124), (26, 119)], 6)):
        if b.seen(*q[1]): p.line(curve(b, q), w, mul(base, 1.28), sil)
    # yoke of finer cloth, with its edge, and the row of buttons
    low = np.interp(np.abs(g), [0, 40, 80, 175], [129.5, 131.5, 137.5, 138.5]); yoke = np.r_[b.at(g, low, .1), b.at(g[::-1], 141.6 + 0 * g, .1)]; ym = p.fill(yoke, c['shirt'], sil)
    for a in range(-150, 151, 15):
        if b.seen(a, 137): p.line(b.at([a, a * .9], [140.6, float(np.interp(abs(a), [0, 40, 80, 175], [130.2, 132.2, 138, 139]))]), 3, mul(c['shirt'], .74), ym, False)
    p.im *= (1 - .22 * sh * ym)[..., None]; p.line(b.at(g, low, .1), 7, INK, sil, False); p.line(b.at(g, low - 1.1, .1), 5, c['vest'], sil, False)
    if b.seen(0, 118): p.line(b.at(np.zeros(20), np.linspace(128.5, 103, 20)), 4, mul(base, .4), sil, False)
    for h in np.arange(126.5, 104, -3.6):
        if b.seen(-2, h): q = b.at(-2.4, h); f = max(.45, np.cos(b.y)); m = p.mask([[q[0] + 7.5 * f * np.cos(a), q[1] + 7.5 * np.sin(a)] for a in np.linspace(0, 6.28, 20)]); p.fill(m, INK, sil); m = p.mask([[q[0] - f + 5 * f * np.cos(a), q[1] - 1 + 5 * np.sin(a)] for a in np.linspace(0, 6.28, 20)]); p.fill(m, c['vest'], sil)
    # high collar, a brooch in front
    top = np.interp(np.abs(g), [0, 60, 175], [143.6, 145.2, 146.4]); bot = np.interp(np.abs(g), [0, 60, 175], [138.8, 140.8, 142.2]); band = np.r_[b.at(g, top, .35), b.at(g[::-1], bot[::-1], .45)]; area = p.mask(band); p.fill(cv2.dilate((area * 255).astype(np.uint8), cv2.getStructuringElement(2, (9, 9))) / 255., INK); p.fill(area, c['shirt']); p.im *= (1 - .24 * area * (cv2.GaussianBlur(p.mask(patch(b, [(s0 + 8, 147), (s0, 138)], [(s0, 138), (hi_ + 40, 138)], [(hi_ + 40, 138), (hi_ + 40, 147)])), (0, 0), 1.2)))[..., None]
    p.line(b.at(g, bot + .9, .45), 3, mul(c['shirt'], .7), area, False)
    if b.seen(0, 141): q = b.at(0, 139.6, .5); f = max(.4, np.cos(b.y)); [p.fill(p.mask([[q[0] + r * f * np.cos(a), q[1] + r * 1.2 * np.sin(a)] for a in np.linspace(0, 6.28, 24)]), k) for r, k in ((13, INK), (10, c['tie']), (4, mul(c['tie'], 1.7)))]
    im, v = finish(p, b, yaw); op = np.r_[b.at(g, top - .1, .3), [[b.at(g[-1], 146.)[0], -30], [b.at(g[0], 146.)[0], -30]]]; v['opening'] = [[round(float(a), 1) for a in q] for q in op]; return im, v


GARMENTS = {'suit': suit, 'dress': dress}      # name -> function(angle, colours, height) that draws it


def wear(name, kind, col, figure=None, hem=6., wide=25.):
    d = CH / name; spec = json.loads((d / 'character.json').read_text('utf8')); base = json.loads((CH.parent / 'pattern' / 'character.json').read_text('utf8')); raw = d / 'art' / 'raw'
    c = {k: hexbgr(v) for k, v in col.items()}; views = {}
    for v, yaw in VIEWS.items(): im, views[v] = GARMENTS[kind](yaw, c, spec['heightCm']); cv2.imwrite(str(raw / f'torso_{v}.png'), im)
    figure = figure or ('woman' if kind == 'dress' else spec.get('clothes', {}).get('figure', 'man'))
    hx = lambda c, k=1.: '#%02x%02x%02x' % tuple(int(min(255, x * k)) for x in c[::-1]); J, T, W = c['color'], c['trousers'], c['shirt']; C = json.loads(json.dumps(base['cloth']))
    C['sleeve'].update(base=hx(J), shade=hx(J, .62), light=hx(J, 1.28), radii=[[0, 4.9], [.1, 6.0], [.3, 5.9], [.5, 5.5], [.62, 5.5], [.8, 5.0], [1, 4.7]]); C['sleeve']['fold'] = hx(J, .42); C['cuff'].update(base=hx(W), shade=hx(W, .76), light='#ffffff', r=4.2, len=3.2)
    C['trousers'] = dict(base=hx(T), shade=hx(T, .62), light=hx(T, 1.28), ink='#0b090c', fold=hx(T, .42), radii=[[0, 9.0], [.12, 9.6], [.3, 8.6], [.5, 7.0], [.7, 6.6], [1, 7.0]], folds=[[.05, -.7, .2, -.1, .8], [.46, .8, .53, .1, .8], [.5, -.8, .56, -.1, .7], [.88, .8, .95, .1, .7], [.93, -.7, .97, .2, .7]])
    C['shoe'].update(base='#2b1d18', shade='#160e0b', light='#5a4034', laces='#0a0606', sole='#3a2a20'); C['shoe'].pop('buckle', None); C['shirt'] = col['shirt']
    C.pop('skirt', None); K = spec['skeleton']; K['shoulder'][0] = round(base['skeleton']['shoulder'][0] * spec['heightCm'] / base['heightCm'] * (.88 if figure == 'woman' else 1), 2)
    if kind == 'dress':
        C['skirt'] = dict(color=hx(J), belt=hx(J, .5), trim=hx(c['vest']), hem=hem, r=wide); C['sleeve']['radii'] = [[0, 5.4], [.12, 6.6], [.3, 5.6], [.5, 4.7], [.62, 4.5], [.8, 4.0], [1, 3.8]]; C['cuff'].update(r=3.6, len=3.6)
        C['trousers'].update(base='#d9d2c4', shade='#9b9488', light='#f0ebe0', fold='#8d867b', radii=[[0, 8.4], [.12, 8.8], [.3, 7.6], [.5, 5.6], [.75, 4.9], [1, 4.6]], folds=[])      # stockings, seen only when she sits or runs
    spec['torso'] = dict(pxPerCm=PX, topCm=TOP, views=views); spec['cloth'] = C; spec['clothes'] = dict(kind=kind, figure=figure, **col); (d / 'character.json').write_text(json.dumps(spec, indent=1, ensure_ascii=False), 'utf8'); B.main(d)


def main():
    a = argparse.ArgumentParser(); a.add_argument('name'); a.add_argument('kind', choices=[*GARMENTS, 'doublet'])
    for k, v in (('color', '#4a5160'), ('vest', '#5d6573'), ('tie', '#6a2b36'), ('trousers', '#434957'), ('shirt', '#ece7db')): a.add_argument('--' + k, default=v)
    a.add_argument('--figure', choices=['man', 'woman']); a.add_argument('--hem', type=float, default=6., help='hem of the skirt above the floor, cm'); a.add_argument('--wide', type=float, default=25., help='radius of the skirt at the hem, cm')
    a = vars(a.parse_args()); n, k = a.pop('name'), a.pop('kind')
    if k == 'doublet':
        d = CH / n; s = json.loads((d / 'character.json').read_text('utf8')); b = json.loads((CH.parent / 'pattern' / 'character.json').read_text('utf8')); s['torso'], s['cloth'] = b['torso'], b['cloth']; s.pop('clothes', None)
        s['torso']['views'] = {k: v for k, v in s['torso']['views'].items() if not v.get('back')}
        for v in s['torso']['views']: (d / 'art' / 'raw' / f'torso_{v}.png').write_bytes((CH.parent / 'pattern' / 'art' / 'raw' / f'torso_{v}.png').read_bytes())
        (d / 'character.json').write_text(json.dumps(s, indent=1, ensure_ascii=False), 'utf8'); B.main(d)
    else:
        f, h, w = a.pop('figure'), a.pop('hem'), a.pop('wide'); wear(n, k, a, f, h, w)


if __name__ == '__main__': main()
