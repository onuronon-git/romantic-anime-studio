"""atlas.py: a living map as a layer of a world. One projection turns from a globe (seen from space) into a flat world map (Hammer, equal area) and dives down to a town.
Relief, coasts, rivers, borders of today or of a year, coloured lands, spreading fronts, routes over sea and land, labels. Every picture depends on the time alone. Manual: references/maps.md"""
import hashlib, json, math, os
import cv2, numpy as np
import compose as C, geo
F4 = np.float32; clip01 = C.clip01; smooth = C.smooth; rad = math.radians
KM = 6371.
# land and sea: colours by height in metres (BGR as hex), light: strength of the relief, lines: [colour, thickness, strength]
STYLE = dict(
    paper=dict(land={0: '#d9c79c', 300: '#d2ba88', 1200: '#bf9f6c', 3000: '#a98658', 6000: '#e9dfc6'}, sea={0: '#c9c09f', -200: '#bfb693', -4000: '#aca582'}, light=.75, waves='#7a6a46', coast=['#4a3820', 2, .95], border=['#6b3a22', 2, .7], river=['#6d6f58', 1, .75], text='#33220f', halo='#dccb9f', font='serif', area='#a8322a', route='#a01f18', grid=['#6b5a3a', 1, .28], fibre=1, round=.35),
    archive=dict(land={0: '#c9c7c0', 1200: '#aeaba3', 4000: '#e2e0da'}, sea={0: '#8d8d89', -4000: '#74746f'}, light=.8, coast=['#1f1f1d', 2, .9], border=['#1f1f1d', 2, .55], river=['#5d5d5a', 1, .8], text='#161615', halo='#d2d0c9', font='type', area='#b3201c', route='#c01d18', grid=['#1f1f1d', 1, .18], fibre=1, round=.4),
    dark=dict(land={0: '#1d2a31', 800: '#25353d', 2500: '#33464f', 5500: '#6d8088'}, sea={0: '#0c151b', -4000: '#070d11'}, light=1., coast=['#7fb7c9', 1, .85], border=['#9fc3cf', 1, .5], river=['#3f7f96', 1, .8], text='#f3f7f8', halo='#05090c', font='bold', area='#e5383b', route='#ffb703', grid=['#8fb4c2', 1, .12], glow='#4fa3c7', round=.6),
    red=dict(land={0: '#2b2523', 1200: '#3a302d', 4500: '#75625c'}, sea={0: '#120f0f', -4000: '#0b0909'}, light=1., coast=['#d8cfc6', 1, .7], border=['#d8cfc6', 1, .4], river=['#6b5b55', 1, .7], text='#f4ede4', halo='#0a0808', font='bold', area='#d62420', route='#ff4a2e', grid=['#d8cfc6', 1, .10], glow='#b3241e', round=.6),
    relief=dict(land={0: '#7f9f6b', 200: '#a3b57a', 700: '#cfc58e', 1600: '#c39d6b', 3000: '#a67c5b', 4500: '#d9d2cb', 6500: '#ffffff'}, sea={0: '#8fc3d6', -200: '#6aa9c6', -3000: '#3d7ea8', -7000: '#245a86'}, light=.85, coast=['#2f5a72', 1, .7], border=['#5b3b3b', 2, .6], river=['#3f86ad', 1, .85], text='#1b2226', halo='#f2f2ea', font='sans', area='#d1342f', route='#c1121f', grid=['#ffffff', 1, .2], glow='#8fc9ff', round=.5),
    space=dict(photo='earth-blue-marble', land={0: '#7f9f6b', 6500: '#ffffff'}, sea={0: '#17496b', -200: '#0f3558', -3000: '#0a2242', -7000: '#06142b'}, close={0: '#54693f', 300: '#6f7448', 1000: '#8c7c55', 2200: '#8a7560', 3500: '#b9b2aa', 5000: '#ffffff'}, light=.8, coast=['#bfe3f2', 1, .25], border=['#ffffff', 1, .4], river=['#69b6d6', 1, .45], text='#ffffff', halo='#03080d', font='bold', area='#e5383b', route='#ffd166', grid=['#ffffff', 1, .1], glow='#5aa9ff', round=.75),
    night=dict(photo='earth-night', bright=1.45, land={0: '#111', 6500: '#333'}, sea={0: '#0a1a2b', -7000: '#040a14'}, close={0: '#141c22', 2000: '#27323a', 5000: '#5b6a74'}, light=.6, coast=['#6fa6c4', 1, .35], border=['#9cc7dd', 1, .4], river=['#3f7f96', 1, .3], text='#ffffff', halo='#020509', font='bold', area='#e5383b', route='#ffd166', grid=['#ffffff', 1, .08], glow='#3f86d6', round=.5))
def bgr(h): h = h.lstrip('#'); h = ''.join(c * 2 for c in h) if len(h) == 3 else h; return tuple(int(h[i:i + 2], 16) for i in (4, 2, 0))
def vec(lo, la): lo, la = rad(lo), rad(la); return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
def lonlat(v): return math.degrees(math.atan2(v[1], v[0])), math.degrees(math.asin(max(-1, min(1, v[2] / np.linalg.norm(v)))))
def slerp(a, b, f):
    w = math.acos(max(-1., min(1., float(a @ b))))
    if w < 1e-6: return a
    if w > 3.1: m = np.cross(a, [0, 0, 1.]); m = m / np.linalg.norm(m); return slerp(a, m, 2 * f) if f < .5 else slerp(m, b, 2 * f - 1)
    return (math.sin((1 - f) * w) * a + math.sin(f * w) * b) / math.sin(w)


# ---- the ground: pictures in plain longitude and latitude
def mask_of(name, box, w, h, ss=2):
    """Land, or lakes, as a soft mask of a box [west, south, east, north]."""
    S = geo.shapes(name); m = np.zeros((h * ss, w * ss), np.uint8); x0, y0, x1, y1 = box; L = np.degrees(S.L); P = []
    for a, b in zip(S.a, S.b):
        q = L[a:b]; lo, hi = q.min(0), q.max(0)
        if hi[1] < y0 or lo[1] > y1: continue
        for k in (-360, 0, 360):
            if hi[0] + k >= x0 and lo[0] + k <= x1: P.append(np.int32(np.round(np.stack([(q[:, 0] + k - x0) / (x1 - x0) * w, (y1 - q[:, 1]) / (y1 - y0) * h], 1) * ss * 16)))
    if P: cv2.fillPoly(m, P, 255, cv2.LINE_AA, 4)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)
def ground(style, box, w, h):
    """The coloured relief of a box, kept on the disk."""
    st = STYLE[style]; f = geo.HOME / 'ground' / (hashlib.sha1(json.dumps([5, st, [round(v, 4) for v in box], w, h]).encode()).hexdigest()[:16] + '.jpg')
    if f.exists(): return cv2.imdecode(np.fromfile(str(f), np.uint8), 1)
    x0, y0, x1, y1 = box; ppd = w / (x1 - x0); z = int(min(12, max(0, math.ceil(math.log2(ppd * 360 / 256) - .35)))); N = 2 ** z; my = lambda la: (1 - np.arcsinh(np.tan(np.radians(np.clip(la, -85.05, 85.05)))) / math.pi) / 2 * N
    lon = x0 + (np.arange(w) + .5) / w * (x1 - x0); lat = y1 - (np.arange(h) + .5) / h * (y1 - y0); tx, ty = (lon + 180) / 360 * N, my(lat); a, b = math.floor(tx[0] - 2 / 256), math.floor(tx[-1] + 2 / 256) + 1; c, d = max(0, math.floor(ty[0] - 2 / 256)), min(N, math.floor(ty[-1] + 2 / 256) + 1)
    H = geo.height(z, a, c, b, d); H = cv2.remap(H, np.tile(F4((tx - a) * 256 - .5), (h, 1)), np.repeat(F4((ty - c) * 256 - .5)[:, None], w, 1), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    fine = ppd > 14; land = mask_of('10m_land' if fine else '50m_land', box, w, h); lake = mask_of('10m_lakes' if fine else '50m_lakes', box, w, h); land = cv2.subtract(land, lake)
    mpp = 111320 / ppd; ex = 2. * (max(mpp, 30) / 100) ** .40; cosl = np.maximum(.12, np.cos(np.radians(lat)))[:, None].astype(F4); S = np.zeros((h, w), F4)
    for sig, k in ((0, .55), (2.5, .35), (8, .30)):      # small, middle and large forms of the land
        q = cv2.GaussianBlur(H, (0, 0), sig) if sig else H; gx = cv2.Sobel(q, cv2.CV_32F, 1, 0, scale=1 / 8) / (mpp * cosl); gy = cv2.Sobel(q, cv2.CV_32F, 0, 1, scale=1 / 8) / mpp; e = ex * (1 + sig * .22); S += k * ((-.6 * -gx * e + .6 * gy * e + .53) / np.sqrt(1 + (gx * e) ** 2 + (gy * e) ** 2) - .53)
    S = np.where(land > 127, S, S * .45)
    def ramp(R, v): K = sorted(R); return np.stack([np.interp(v, K, [bgr(R[k])[i] for k in K]) for i in range(3)], -1).astype(F4)
    q = np.arange(-8000, 8000, 8.); i = np.clip((H + 8000) / 8, 0, len(q) - 1).astype(np.int32); A, B = ramp(st['land'], np.maximum(q, 0))[i], ramp(st['sea'], np.minimum(q, 0))[i]; g = (land / F4(255))[..., None]
    if st.get('photo'):
        p = geo.get(f"https://raw.githubusercontent.com/vasturiano/three-globe/master/example/img/{st['photo']}.jpg", geo.HOME / (st['photo'] + '.jpg')); P = cv2.convertScaleAbs(cv2.imdecode(np.fromfile(str(p), np.uint8), 1), alpha=st.get('bright', 1.)); pw, ph = P.shape[1], P.shape[0]; A = B = cv2.remap(P, np.tile(F4((lon + 180) / 360 * pw - .5), (h, 1)), np.repeat(F4((90 - lat) / 180 * ph - .5)[:, None], w, 1), cv2.INTER_CUBIC, borderMode=cv2.BORDER_WRAP).astype(F4)
        near = clip01((ppd - 13) / 30)      # close by the picture is only a hint of colour: the height gives the rest, and the coast stays sharp
        if near: A = A * (1 - near) + near * (.45 * cv2.GaussianBlur(A, (0, 0), max(1., ppd * .5)) + .55 * ramp(st['close'], np.maximum(q, 0))[i]); B = B * (1 - near) + near * ramp(st['sea'], np.minimum(q, 0))[i]
    X = B * (1 - g) + A * g; X *= (1 + S * st['light'] * 1.5)[..., None]
    if st.get('waves'):      # an engraver's lines along the coast
        d = cv2.distanceTransform((land < 128).astype(np.uint8), cv2.DIST_L2, 5) * (1600 / w if w < 4000 else 1.); k = np.exp(-d / 15) * (.35 + .65 * (np.cos(d * 2 * math.pi / 6) > .35)) * (land < 128) * .55; k = cv2.GaussianBlur(k.astype(F4), (0, 0), .6)[..., None]; X = X * (1 - k) + F4(bgr(st['waves'])) * k
    X = np.clip(X, 0, 255).astype(np.uint8); f.parent.mkdir(parents=True, exist_ok=True); t = f.with_name(f'{f.stem}_{os.getpid()}.jpg'); cv2.imencode('.jpg', X, [cv2.IMWRITE_JPEG_QUALITY, 96])[1].tofile(str(t)); os.replace(t, f); return X


# ---- ways over the sea
STRAITS = [[(-6.5, 35.95), (-5, 36)], [(25.6, 39.9), (26.4, 40.2), (27.2, 40.6), (28.9, 40.95), (29.2, 41.4)], [(11, 57.8), (11, 56), (10.9, 55.2), (11.5, 54.5), (13, 54.8)], [(43, 13), (43.4, 12.4), (44.5, 12)], [(55, 26), (56.5, 26.5), (57.5, 25)], [(98, 6), (100.5, 3), (103.5, 1.2), (105, 1.5)], [(15.4, 37.6), (15.65, 38.3), (15.4, 38.6)], [(0, 50.2), (1.5, 51), (3, 52)], [(12.3, 45.3), (13, 45)], [(-5.6, 55.5), (-5.3, 54)]]
CANALS = [[(32.4, 31.6), (32.5, 30), (33.6, 28)], [(-80, 9.7), (-79.5, 8.6)]]
def sea_way(a, b, canals=False):
    """A ship's way between two points: it goes round the land. [(lon, lat)]"""
    f = geo.HOME / 'ways' / (hashlib.sha1(json.dumps([3, [round(v, 2) for v in (*a, *b)], canals]).encode()).hexdigest()[:14] + '.json')
    if f.exists(): return json.loads(f.read_text())
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra
    n = 4; w, h = 360 * n, 180 * n; m = mask_of('50m_land', (-180, -90, 180, 90), w, h, 4); free = (m < 110).astype(np.uint8)
    for L in STRAITS + (CANALS if canals else []): cv2.polylines(free, [np.int32([((x + 180) * n, (90 - y) * n) for x, y in L])], False, 1, 1)
    free[:int(12 * n)] = 0; free[int(160 * n):] = 0; d = cv2.distanceTransform(free, cv2.DIST_L2, 5); cost = 1 + 1.4 * np.exp(-d / 2.2); idx = np.arange(w * h).reshape(h, w); cl = np.cos(np.radians(90 - (np.arange(h) + .5) / n)); I, J, V = [], [], []
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1), (1, 2), (2, 1), (1, -2), (2, -1)):
        A = idx[:h - dy]; B = np.roll(idx, -dx, 1)[dy:]; ok = (free.ravel()[A] > 0) & (free.ravel()[B] > 0); l = np.hypot(dy, dx * cl[:h - dy])[:, None] * (cost.ravel()[A] + cost.ravel()[B]) / 2; I.append(A[ok]); J.append(B[ok]); V.append(np.broadcast_to(l, A.shape)[ok])
    G = coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(w * h, w * h)).tocsr(); _, lab = cv2.connectedComponents(free, connectivity=8); big = np.bincount(lab[free > 0]).argmax(); E = []; Y, X = np.nonzero(lab == big)
    for q in (a, b):
        x, y = (q[0] + 180) * n, (90 - q[1]) * n; r = np.hypot((X + .5 - x) * math.cos(rad(q[1])), Y + .5 - y); i = int(r.argmin()); E.append(int(idx[Y[i], X[i]]))
        if r[i] / n * 111 > 220: raise SystemExit(f'A way over the sea needs harbours: {q} lies {r[i] / n * 111:.0f} km from the sea')
    D, pre = dijkstra(G, directed=False, indices=E[0], return_predecessors=True); P = [E[1]]
    while P[-1] != E[0]:
        if pre[P[-1]] < 0: raise SystemExit(f'No way over the sea from {a} to {b}')
        P.append(int(pre[P[-1]]))
    P = [((p % w + .5) / n - 180, 90 - (p // w + .5) / n) for p in P[::-1]]; V = np.array([vec(*p) for p in P])
    for _ in range(6): V[1:-1] = (V[:-2] + 2 * V[1:-1] + V[2:]) / 4
    P = [tuple(a)] + [lonlat(v) for v in V] + [tuple(b)]; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(P)); return P
def way(q):
    """The points of a route, close together, as unit vectors, and how far each lies from the beginning (in radians)."""
    P = [geo.find(p, q.get('year'))[:2] for p in q['through']]; O = []
    for a, b in zip(P, P[1:]): O += (sea_way(a, b, q.get('canals', False)) if q.get('sea') else [a, b])[1 if O else 0:]
    V = np.array([vec(*p) for p in O])
    if not q.get('sea') and len(V) > 2 and q.get('round', True):      # soft bends through every point
        e = np.vstack([2 * V[0] - V[1], V, 2 * V[-1] - V[-2]]); u = np.linspace(0, 1, 24, endpoint=False)[:, None]; V = np.vstack([.5 * (2 * e[i + 1] + (e[i + 2] - e[i]) * u + (2 * e[i] - 5 * e[i + 1] + 4 * e[i + 2] - e[i + 3]) * u ** 2 + (3 * e[i + 1] - e[i] - 3 * e[i + 2] + e[i + 3]) * u ** 3) for i in range(len(V) - 1)] + [V[-1:]])
    if q.get('sea'):
        for _ in range(10): V[1:-1] = (V[:-2] + 2 * V[1:-1] + V[2:]) / 4
    V /= np.linalg.norm(V, axis=1)[:, None]; w = np.arccos(np.clip((V[1:] * V[:-1]).sum(1), -1, 1)); R = [V[:1]]
    for a, b, k in zip(V, V[1:], w): R.append(np.array([slerp(a, b, f) for f in np.linspace(0, 1, max(1, math.ceil(k / .012)) + 1)[1:]]))
    V = np.vstack(R); s = np.concatenate([[0], np.cumsum(np.arccos(np.clip((V[1:] * V[:-1]).sum(1), -1, 1)))]); return V, s


# ---- the camera
def fly(p0, s0, p1, s1, f, bow=1.35):
    """Between two views as a plane would go: out, over, and in (van Wijk and Nuij)."""
    d = math.acos(max(-1., min(1., float(p0 @ p1)))); w0, w1 = rad(s0), rad(s1)
    if d < 1e-4: return p1, math.exp(math.log(s0) + (math.log(s1) - math.log(s0)) * f)
    r = bow; b0 = (w1 * w1 - w0 * w0 + r ** 4 * d * d) / (2 * w0 * r * r * d); b1 = (w1 * w1 - w0 * w0 - r ** 4 * d * d) / (2 * w1 * r * r * d); r0, r1 = -math.asinh(b0), -math.asinh(b1); S = (r1 - r0) / r; s = f * S; u = w0 / (r * r * d) * (math.cosh(r0) * math.tanh(r * s + r0) - math.sinh(r0)); w = w0 * math.cosh(r0) / math.cosh(r * s + r0); return slerp(p0, p1, clip01(u)), min(max(170., s0, s1), math.degrees(w))


class Map:
    """q: the "map" of a layer with exact times. w, h: size in pixels."""
    def __init__(s, q, w, h, k, letters, year=None):
        s.flat = {}
        s.q, s.w, s.h, s.k, s.letters = q, w, h, k, letters; name = q.get('style', 'paper')
        if name not in STYLE: raise SystemExit(f'No map style "{name}". Styles: ' + ', '.join(STYLE))
        s.name = name; s.st = STYLE[name]; s.year = q.get('year'); s.t0 = q.get('t0', 0.); s.pat = []; s.memo = {}; s.R = {}; s.lab = {}
        for i, r in enumerate(q.get('routes', [])): r.setdefault('name', f'route {i + 1}'); s.R[r['name']] = (r, *way({'year': s.year, **r}))
        p = geo.find(q.get('at', [0, 0]), s.year); s.K = [dict(p=vec(p[0], p[1]), span=q.get('span') or (p[2] * 1.5 if p[2] else 30.), flat=float(q.get('flat', 0)), turn=q.get('turn', 0.), t=s.t0, d=0.)]
        for m in q.get('moves', []):
            z = s.K[-1]; p = geo.find(m['at'], m.get('year', s.year)) if 'at' in m else [*lonlat(z['p']), 0]; s.K.append(dict(p=vec(p[0], p[1]), span=m.get('span') or (p[2] * 1.5 if p[2] else z['span']), flat=float(m.get('flat', z['flat'])), turn=m.get('turn', z['turn']), t=m['t0'], d=m.get('dur', 2.4), ride=m.get('ride'), bow=m.get('bow', 1.35)))
        s.places = [dict(p, v=vec(*geo.find(p['at'], p.get('year', s.year))[:2])) for p in q.get('places', [])]; s.spin = q.get('spin', 0.); s.creep = q.get('creep', 0.); s.sides()
    def head(s, name, t):
        """Where the point of a route is now."""
        if name not in s.R: raise SystemExit(f'No route "{name}" on the map. Routes: ' + ', '.join(s.R))
        r, V, L = s.R[name]; p = s.part(r, t) * L[-1]; i = min(len(L) - 2, int(np.searchsorted(L, p, 'right') - 1)); f = clip01((p - L[i]) / max(1e-9, L[i + 1] - L[i])); return slerp(V[i], V[i + 1], f), V[i], V[i + 1]
    def part(s, r, t): return C.EASE['soft'](clip01((t - r.get('t0', s.t0)) / r.get('dur', 2.5))) if r.get('ease', True) else clip01((t - r.get('t0', s.t0)) / r.get('dur', 2.5))
    def view(s, t):
        """The camera at a time: centre, height of the picture in degrees, flat 0..1, turn."""
        a = s.K[0]; p, sp, fl, tu = a['p'], a['span'], a['flat'], a['turn']; j = max([i for i, k in enumerate(s.K) if k['t'] <= t], default=0)
        def goal(i, t):
            k = s.K[i]
            if k.get('ride'):      # with the point of a route
                r = s.R[k['ride']][0]; v = sum(s.head(k['ride'], u)[0] for u in np.linspace(t - .5, t + .5, 7)); return v / np.linalg.norm(v)
            return k['p']
        k = s.K[j]
        if j:
            b = s.K[j - 1]; f = clip01((t - k['t']) / max(.05, k['d'])); f = f * f * f * (f * (6 * f - 15) + 10)
            if f < 1: p, sp = fly(goal(j - 1, t), b['span'], goal(j, t), k['span'], f, k['bow'])
            else: p, sp = goal(j, t), k['span']
            fl = b['flat'] + (k['flat'] - b['flat']) * f; tu = b['turn'] + (k['turn'] - b['turn']) * f
        if s.spin: lo, la = lonlat(p); p = vec(lo + s.spin * (t - s.t0) * clip01((sp - 20) / 60), la)
        if s.creep: sp *= math.exp(-s.creep * (t - s.t0) * .01)
        return p, sp, fl, tu
    # ---- the projection
    def lens(s, V, w, h):
        p, sp, fl, tu = V; lo, lb = lonlat(p); lo, la = rad(lo), rad(lb * (1 - fl)); c, d, e, f = math.cos(lo), math.sin(lo), math.cos(la), math.sin(la); G = dict(R=np.array([[e * c, e * d, f], [-d, c, 0], [-f * c, -f * d, e]]), S=h / rad(sp), k=1 - .5 * fl, tu=rad(tu), w=w, h=h, lo=lo, la=la, lb=rad(lb), sp=sp, ox=0., oy=0.)
        if fl > 0: q = s.spot(G, p[None])[0][0]; G['ox'], G['oy'] = w / 2 - q[0], h / 2 - q[1]      # a flat map keeps its poles above and below; it slides instead of turning
        return G
    def spot(s, G, P, limb=False, lift=None):
        """Unit vectors to pixels, and which are seen. limb: hidden points lie on the edge of the globe, for filled lands."""
        q = np.asarray(P, np.float64) @ G['R'].T; k = G['k']; x, y, z = q.T
        if k < 1: la = np.arcsin(np.clip(z, -1, 1)); lo = np.arctan2(y, x) * k; cl = np.cos(la); x, y = cl * np.cos(lo), cl * np.sin(lo)
        c = np.arccos(np.clip(x, -1, 1)); g = np.hypot(y, z); ok = c * k < math.pi / 2; r = np.where(ok | (not limb), np.sin(np.minimum(k * c, math.pi / 2)) / k, 1 / k) / np.maximum(g, 1e-9); r = np.where(g < 1e-7, 1., r)
        if lift is not None: r = r * (1 + lift); ok = ok | (r * g > 1 / k)
        X, Y = y * r / k, z * r; a, b = math.cos(G['tu']), math.sin(G['tu']); return np.stack([(X * a - Y * b) * G['S'] + G['w'] / 2 + G['ox'], G['h'] / 2 + G['oy'] - (X * b + Y * a) * G['S']], 1), ok
    def inverse(s, G, q=4):
        """For every pixel its place: unit vectors turned so that the middle meridian is zero, and how far inside the map it is (pixels)."""
        w, h, k, S = G['w'], G['h'], G['k'], G['S']; gw, gh = w // q + 2, h // q + 2; y, x = np.mgrid[0:gh, 0:gw].astype(F4) * q; x = (x - w / 2 - G['ox']) / S; y = (h / 2 + G['oy'] - y) / S; a, b = math.cos(G['tu']), math.sin(G['tu']); x, y = (x * a + y * b) * k, y * a - x * b; r = np.sqrt(x * x + y * y); inn = (1 / k - r) * S; r2 = np.minimum(r, .99999 / k); f = r2 / np.maximum(r, 1e-9); c = np.arcsin(k * r2) / k; sc = np.where(r2 < 1e-6, 1., np.sin(c) / np.maximum(r2, 1e-9)); X, Y, Z = np.cos(c), x * f * sc, y * f * sc
        if k < 1:
            la = np.arcsin(np.clip(Z, -1, 1)); lo = np.arctan2(Y, X) / k; over = (math.pi - np.abs(lo)) * np.cos(la) * k * S; inn = np.minimum(inn, over); lo = np.clip(lo, -math.pi, math.pi); X, Y = np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo)
        e, f = math.cos(G['la']), math.sin(G['la']); M = F4([[q, 0, 0], [0, q, 0]])
        up = lambda v: cv2.warpAffine(v.astype(F4), M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); return up(X * e - Z * f), up(Y), up(X * f + Z * e), up(np.clip(inn, -900, 900)), up(r)
    # ---- the ground under this view
    def base(s):
        if not hasattr(s, 'B'): g = ground(s.name, (-180, -90, 180, 90), 4096, 2048); s.B = [g, cv2.resize(g, (2048, 1024), interpolation=cv2.INTER_AREA), cv2.resize(g, (1024, 512), interpolation=cv2.INTER_AREA)]
        return s.B
    def plan(s):
        """All sharper pieces of ground that this map will need, found by going once through its time."""
        T = [k['t'] + x for k in s.K for x in ([0.] if not k['d'] and not k.get('ride') else list(np.arange(0, k['d'] + .05, .06)))]; end = s.q.get('t1', s.t0 + 8); T += [k['t'] + k['d'] + x for k in s.K if k.get('ride') or s.creep for x in np.arange(0, max(0, end - k['t'] - k['d']), .4)]; out = []
        for t in sorted(T, key=lambda t: s.view(t)[1]):
            p, sp, _, _ = s.view(t); need = s.h / sp
            if need < 14: continue
            lo, la = lonlat(p); hw, hh = sp * .5 * s.w / s.h / max(.2, math.cos(rad(min(85, abs(la) + sp / 2)))), sp * .5
            if any(q['ppd'] > need * .62 and q['box'][0] <= lo - hw and q['box'][2] >= lo + hw and q['box'][1] <= max(-89, la - hh) and q['box'][3] >= min(89, la + hh) for q in out): continue
            hw, hh = hw * 1.45, hh * 1.45; box = [lo - hw, max(-90, la - hh), lo + hw, min(90, la + hh)]; W = min(5200, round(2 * hw * need * math.cos(rad(la)))); H = min(3600, round((box[3] - box[1]) * need)); out.append(dict(box=box, ppd=H / (box[3] - box[1]), W=W, H=H))
        s.pat = sorted(out, key=lambda q: q['ppd']); return s.pat
    def earth(s, G, I):
        x, y, z, inn, r = I; lon = cv2.cartToPolar(x, y)[1]; lon = np.where(lon > math.pi, lon - 2 * math.pi, lon) + G['lo']; lat = np.arcsin(np.clip(z, -1, 1)); lon = np.degrees(lon).astype(F4); lat = np.degrees(lat).astype(F4); need = G['h'] / G['sp']; B = s.base(); j = 0 if need > 7 else 1 if need > 3.5 else 2; b = B[j]; k = b.shape[1] / 360; X = None; P = [p for p in s.pat if p['ppd'] < need * 2.6]
        def cover(p, m=0.): lo, la = math.degrees(G['lo']), math.degrees(G['lb']); return p['box'][1] <= max(-89, la - G['sp'] * .5) and p['box'][3] >= min(89, la + G['sp'] * .5) and any(p['box'][0] <= lo + e - G['sp'] * .5 * G['w'] / G['h'] / max(.2, math.cos(rad(min(85, abs(la) + G['sp'] / 2)))) and p['box'][2] >= lo + e + G['sp'] * .5 * G['w'] / G['h'] / max(.2, math.cos(rad(min(85, abs(la) + G['sp'] / 2)))) for e in (-360, 0, 360))
        full = [i for i, p in enumerate(P) if cover(p) and p['ppd'] < need * 1.35]; P = P[full[-1]:] if full else P
        if not full: X = cv2.remap(b, (lon + 180) * k - .5, (90 - lat) * k - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        for n, p in enumerate(P):
            if 'im' not in p: p['im'] = ground(s.name, p['box'], p['W'], p['H'])
            im = p['im']; a, c, d, e = p['box']; hh, ww = im.shape[:2]; off = 360 * round((math.degrees(G['lo']) - (a + d) / 2) / 360); mx = (lon - off - a) * (ww / (d - a)) - .5; my = (e - lat) * (hh / (e - c)) - .5; kk = p['ppd'] / need
            if kk > 1.7: mx, my = mx / 2, my / 2; im = p.setdefault('half', cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
            hh, ww = im.shape[:2]; Y = cv2.remap(im, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            if X is None: X = Y; continue
            m = np.minimum(np.minimum(mx, ww - 1 - mx) / (ww * .07), np.minimum(my + (1e6 if e >= 89.9 else 0), hh - 1 - my + (1e6 if c <= -89.9 else 0)) / (hh * .07)); m = np.clip(m, 0, 1) * smooth(clip01((need * 2.6 - p['ppd']) / (need * .9))); m = (m * 255).astype(np.uint8); m3 = cv2.merge([m] * 3); X = cv2.add(cv2.multiply(X, 255 - m3, scale=1 / 255), cv2.multiply(Y, m3, scale=1 / 255))
        return X
    # ---- lines and lands
    def cut(s, G, S, least=1.2):
        """The pieces that can be seen now: pixels and visible, one after the other."""
        k = G['k']; lo, la = G['lo'], G['lb']; c = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)]); far = math.pi / 2 if k == 1 else math.pi; see = min(far, 1.2 * math.hypot(G['w'], G['h']) / 2 / G['S'] * (1 if G['sp'] < 60 else 2)); d = np.arccos(np.clip(S.mid @ c, -1, 1)); return np.nonzero((d - S.far < see) & (S.far * G['S'] > least))[0]
    def lines(s, m, G, S, th, J=None, least=1.2):
        J = s.cut(G, S, least) if J is None else J
        if not len(J): return m
        n = S.b[J] - S.a[J]; i = np.concatenate([np.arange(a, b) for a, b in zip(S.a[J], S.b[J])]); P, ok = s.spot(G, S.P[i]); e = np.cumsum(n); jump = np.hypot(*(np.diff(P, axis=0).T)) > .25 * G['h'] * (1 if G['k'] < 1 else 9); ok = ok & (np.abs(P[:, 0] - G['w'] / 2) < 4 * G['w']) & (np.abs(P[:, 1] - G['h'] / 2) < 4 * G['h']); Q = np.int32(np.round(P * 16)); brk = np.zeros(len(P), bool); brk[e[:-1]] = True; brk[1:] |= jump; brk |= ~ok; brk[1:] |= ~ok[:-1]; st = np.concatenate([[0], np.nonzero(brk)[0], [len(P)]]); O = [Q[a:b] for a, b in zip(st, st[1:]) if b - a > 1 and ok[a]]; O += [Q[a + 1:b] for a, b in zip(st, st[1:]) if b - a > 2 and not ok[a]]
        if O: cv2.polylines(m, O, False, 255, th, cv2.LINE_AA, 4)
        return m
    def lands(s, G, S, who):
        """Filled lands as a mask."""
        m = np.zeros((G['h'], G['w']), np.uint8); J = [j for j in s.cut(G, S, .4) if S.who[j] in who]; O = []
        for j in J:
            P = S.P[S.a[j]:S.b[j]]
            if G['k'] == 1: O.append(s.spot(G, P, True)[0]); continue
            q = P @ G['R'].T; lo = np.unwrap(np.arctan2(q[:, 1], q[:, 0])); la = np.arcsin(np.clip(q[:, 2], -1, 1))      # the land may go over the edge of a flat map
            for e in (-2 * math.pi, 0, 2 * math.pi):
                if lo.max() + e > -math.pi and lo.min() + e < math.pi: u = np.clip(lo + e, -math.pi + 1e-4, math.pi - 1e-4); O.append(s.spot(G, np.stack([np.cos(la) * np.cos(u), np.cos(la) * np.sin(u), np.sin(la)], 1) @ G['R'], True)[0])
        O = [np.int32(np.round(np.clip(p, -3e4, 3e4) * 16)) for p in O if len(p) > 2]
        if O: cv2.fillPoly(m, O, 255, cv2.LINE_AA, 4)
        return m
    def tint(s, X, m, col, a, how='normal'):
        if a < .01: return X
        m = cv2.convertScaleAbs(m, alpha=a) if a < .999 else m; key = ('flat', X.shape, str(col)); c = s.flat.get(key)
        if c is None:
            if len(s.flat) > 12: s.flat.clear()
            c = s.flat[key] = np.full_like(X, bgr(col))
        if how == 'ink': c = cv2.multiply(X, c, scale=1 / 200) if s.st.get('waves') or s.name in ('relief', 'archive') else cv2.addWeighted(c, .6, cv2.multiply(X, c, scale=1 / 80), 1, 0)      # the relief stays visible under the colour
        m3 = cv2.merge([m] * 3); return cv2.add(cv2.multiply(X, 255 - m3, scale=1 / 255), cv2.multiply(c, m3, scale=1 / 255))
    def names_of(s, a, year):
        S = geo.shapes(geo.old(year)[1]) if year is not None else geo.shapes('50m_admin_0_countries'); want = {geo.low(n) for n in a['lands']}
        if 'all' in want: return S, set(range(len(S.names)))
        W = {i for i, n in enumerate(S.names) if {geo.low(n['name']), geo.low(n['long']), geo.low(n['iso']), geo.low(n['part'])} & want - {''}}; miss = [n for n in a['lands'] if not any(geo.low(n) in (geo.low(q['name']), geo.low(q['long']), geo.low(q['iso']), geo.low(q['part'])) for q in S.names)]
        if miss: raise SystemExit(f'No land {miss} on the map{"" if year is None else " of " + str(geo.old(year)[0])}. Lands: ' + ', '.join(sorted({n["name"] for n in S.names if n["name"]}))[:1500])
        return S, W
    def front(s, G, I, a, t):
        """A front that spreads from one or more places: the reached part as a mask."""
        h, w = I[0].shape; k = 4 if min(h, w) > 500 else 2; x, y, z = (v[::k, ::k] for v in I[:3]); O = a['from'] if isinstance(a['from'], list) and not isinstance(a['from'][0], (int, float)) else [a['from']]; reach = a.get('reach', 2500) / KM; m = np.full(x.shape, -3., F4); lo = G['lo']; c, d = F4(math.cos(lo)), F4(math.sin(lo)); f = a.get('steady')
        X, Y = x * c - y * d, x * d + y * c; n = 1 + F4(.42) * sum(np.sin(X * F4(u) + F4(1.7 * i)) * np.sin(Y * F4(v) + F4(2.3 * i)) * np.sin(z * F4(w_) + F4(i)) * F4(g) for i, (u, v, w_, g) in enumerate(((9, 11, 13, .5), (23, 19, 27, .3), (51, 47, 43, .16), (110, 95, 120, .08))))
        for q in O:
            o = vec(*geo.find(q['at'] if isinstance(q, dict) else q, s.year)[:2]).astype(F4); q = q if isinstance(q, dict) else {}; pp = clip01((t - q['t0']) / q.get('dur', 2.5)) if 't0' in q else clip01((t - a['t0'] - q.get('after', 0.)) / max(.1, a.get('dur', 3.) - q.get('after', 0.))); pp = pp if f else C.EASE['soft'](pp); R = q.get('reach', reach * KM) / KM * pp
            if R <= 0: continue
            g = 2 * np.arcsin(np.minimum(cv2.sqrt((X - o[0]) ** 2 + (Y - o[1]) ** 2 + (z - o[2]) ** 2) / 2, 1)) * n; soft = max(.02 * R, 1.5 / G['S']); cv2.max(m, ((R - g) / F4(soft) + F4(.5)).clip(-3, 4).astype(F4), m)
        m = cv2.warpAffine(m, F4([[k, 0, 0], [0, k, 0]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)      # the way to the front is smooth: a quarter of the points is enough, the edge is cut in full size
        return (m.clip(0, 1) * 255).astype(np.uint8)
    # ---- one picture
    def under(s, t, V, w, h):
        """Everything that belongs to the ground, without labels."""
        G = s.lens(V, w, h); I = s.inverse(G); st = s.st; q = s.q; X = s.earth(G, I); k = h / s.h * s.k; sp = G['sp']; fine = sp < 26 * s.h / 1080 + 0 or sp < 22; T = lambda n: max(1, round(n * k * q.get('line', 1.)))
        pen = lambda X, S, L, a=1., th=None, J=None, least=1.2: s.tint(X, s.lines(np.zeros((h, w), np.uint8), G, S, th or T(L[1]), J, least), L[0], L[2] * a)
        if q.get('rivers', True) and sp < 75:
            S = geo.shapes('10m_rivers_lake_centerlines' if fine else '50m_rivers_lake_centerlines'); most = 3 if sp > 45 else 5 if sp > 22 else 7 if sp > 10 else 9; J = s.cut(G, S); J = J[[S.names[S.who[j]]['rank'] <= most for j in J]] if len(J) else J; X = pen(X, S, st['river'], smooth(clip01((75 - sp) / 25)), T(st['river'][1] + (1 if sp < 14 else 0)), J)
        for i, b in enumerate(s.borders()):      # borders of a year, one after the other
            a = smooth(clip01((t - b['t0']) / .7)); n = s.borders()[i + 1] if i + 1 < len(s.borders()) else None; a *= 1 - smooth(clip01((t - n['t0']) / .7)) if n else 1.
            if a < .01 or b['of'] == 'none': continue
            S = geo.shapes(geo.old(b['of'])[1] if b['of'] != 'now' else '10m_admin_0_countries' if fine else '50m_admin_0_countries')
            if b.get('fill'):
                for hue in range(1, 8): m = s.lands(G, S, {i for i, z in enumerate(S.names) if z['hue'] == hue and z['name']}); X = s.tint(X, m, ('#c9a26a', '#8fa876', '#b77f73', '#7f9fb0', '#c7b562', '#a287a8', '#7fae9f')[hue - 1], a * (.4 if b['fill'] is True else b['fill']), 'ink')
            X = pen(X, S, st['border'], a)
        for a in q.get('areas', []):
            if t < a['t0'] or t > a.get('t1', 1e9) + .5: continue
            y = a.get('year', s.year); S, who = s.names_of(a, y) if a.get('lands') and a['lands'] != ['land'] else (geo.shapes('50m_land' if not fine else '10m_land'), None); m = s.lands(G, S, who if who is not None else set(S.who)); e = clip01((t - a['t0']) / max([a.get('dur', .8)] + [f['t0'] + f.get('dur', 2.5) - a['t0'] for f in a.get('from', []) if isinstance(f, dict) and 't0' in f])); al = a.get('opacity', .62) * (1 - clip01((t - a.get('t1', 1e9)) / .5)); col = a.get('color', st['area'])
            if a.get('from'):
                f = s.front(G, I, a, t); full = m; m = cv2.multiply(m, f, scale=1 / 255); X = s.tint(X, m, col, al, 'ink')
                if e < 1: r = cv2.multiply(cv2.multiply(f, 255 - f, scale=4 / 255), full, scale=1 / 255); X = s.tint(X, r, a.get('edge', '#ffd9a0'), .7)      # the edge glows while it moves
            else: X = s.tint(X, m, col, al * smooth(e), 'ink')
            if who is not None and a.get('line', True) and not a.get('from'): X = pen(X, S, [a.get('line') if isinstance(a.get('line'), str) else col, 3, .95], smooth(e) * (1 - clip01((t - a.get('t1', 1e9)) / .5)), None, np.array([j for j in s.cut(G, S) if S.who[j] in who], int))
        X = pen(X, geo.shapes('10m_land' if fine else '50m_land'), st['coast'], 1., None, None, 2.5)
        if q.get('grid', s.name in ('paper', 'archive')): X = pen(X, s.net(10 if sp < 70 else 20), st['grid'])
        # the globe is round: light from above left, a dark edge, air around it
        inn, r = I[3], I[4]; e = 1 - V[2]; a = np.clip(inn + .5, 0, 1); far = clip01((sp - 35) / 50) * e
        if far > 0:
            y, x = np.mgrid[0:h // 8 + 1, 0:w // 8 + 1].astype(F4) * 8; x = (x - w / 2) / G['S']; y = (y - h / 2) / G['S']; zz = np.sqrt(np.clip(1 - x * x - y * y, 0, 1)); l = np.clip(.42 * -x + .48 * -y + .77 * zz, 0, 1); l = 1 - st['round'] * far * (1 - l ** .75); l = cv2.resize(l, (w, h)); X = cv2.multiply(X, cv2.merge([(l * 255).astype(np.uint8)] * 3), scale=1 / 255)
            if st.get('glow'): g = (np.clip(1 - inn / (.16 * G['S']), 0, 1) ** 2.4 * 150 * far).astype(np.uint8); X = s.tint(X, g, st['glow'], .8)
        A = (a * 255).astype(np.uint8); X = cv2.multiply(X, cv2.merge([A] * 3), scale=1 / 255); X = np.dstack([X, A])
        if far > 0 and st.get('glow') and inn.min() < 0:      # air outside the edge: light without covering
            g = np.exp(-np.maximum(0, -inn) / (.045 * G['S'])) * (1 - a) * .75 * far; X[..., :3] = cv2.add(X[..., :3], np.clip(g[..., None] * F4(bgr(st['glow'])), 0, 255).astype(np.uint8))
        elif inn.min() < 0: g = np.exp(-np.maximum(0, -inn) / (.05 * G['S'])) * (1 - a) * 110; X[..., 3] = cv2.add(X[..., 3], g.astype(np.uint8))      # a paper map throws a shadow
        return X
    def net(s, d):
        k = f'net{d}'
        if k not in geo._have: geo._have[k] = geo.Shapes([[(x, y) for y in range(-80, 81, 2)] for x in range(-180, 180, d)] + [[(x, y) for x in range(-180, 181, 2)] for y in range(-80, 81, d)], [0] * (360 // d + 160 // d + 1), [{}])
        return geo._have[k]
    def borders(s):
        if not hasattr(s, 'bo'):
            b = s.q.get('borders', 'now' if s.year is None else s.year); b = b if isinstance(b, list) else [dict(of=b)]; s.bo = [dict(q, of='none' if q['of'] in (False, None) else q['of'], t0=q.get('t0', s.t0 - 9)) for q in b]
            for b in s.bo:
                if s.q.get('fill'): b.setdefault('fill', s.q['fill'])
        return s.bo
    def moving(s, t): a, b = s.view(t), s.view(t + .017); d = math.acos(max(-1., min(1., float(a[0] @ b[0])))) / rad(a[1]) * s.h + abs(math.log(b[1] / a[1])) * s.h * .4 + abs(a[2] - b[2]) * s.h * .3; return d
    def frame(s, t):
        key = round(t * 240)
        if s.memo.get('t') == key: return s.memo['x']
        if not s.pat and not hasattr(s, 'planned'): s.planned = True; s.plan()
        V = s.view(t); live = any(a['t0'] <= t <= max([a['t0'] + a.get('dur', 3.)] + [f['t0'] + f.get('dur', 2.5) for f in a.get('from', []) if isinstance(f, dict) and 't0' in f]) + .1 or abs(t - a.get('t1', 1e9)) < .7 for a in s.q.get('areas', [])) or any(abs(t - b['t0'] - .4) < .6 for b in s.borders()); state = (tuple(np.round(V[0], 7)), round(V[1], 5), round(V[2], 4), round(V[3], 3), tuple(a['t0'] <= t for a in s.q.get('areas', [])), tuple(a.get('t1', 1e9) < t for a in s.q.get('areas', [])), tuple(b['t0'] <= t for b in s.borders())); d = s.moving(t)
        if s.memo.get('state') == state and not live: X = s.memo['u']
        elif d > 7 * s.k:      # half open shutter
            n = int(min(6, 2 + d / (10 * s.k))); q = 2 if d > 16 * s.k else 1; A = np.zeros((s.h // q, s.w // q, 4), F4)
            for i in range(n): cv2.accumulate(s.under(t, s.view(t + .017 * i / n), s.w // q, s.h // q), A)
            X = cv2.convertScaleAbs(A, alpha=1 / n); X = cv2.resize(X, (s.w, s.h)) if q > 1 else X
        else: X = s.under(t, V, s.w, s.h)
        s.memo.update(state=state if not live else None, u=X); X = X.copy(); s.over(X, t, V); s.memo.update(t=key, x=X); return X
    # ---- what stands on the map
    def over(s, X, t, V):
        G = s.lens(V, s.w, s.h); k = s.k; st = s.st
        for r, P, L in s.R.values():
            if t < r.get('t0', s.t0) or t > r.get('t1', 1e9) + .5: continue
            p = s.part(r, t); n = max(2, int(np.searchsorted(L, p * L[-1], 'right'))); h, a, b = s.head(r['name'], t); Q = np.vstack([P[:n], h[None]]); D = np.append(L[:n], p * L[-1]); lift = r.get('arc', 0) * np.sin(np.pi * D / L[-1]) if r.get('arc') else None; q, ok = s.spot(G, Q, lift=lift); al = 1 - clip01((t - r.get('t1', 1e9)) / .5); col = r.get('color', st['route']); th = max(2, round(r.get('w', 6) * k)); m = np.zeros((s.h, s.w), np.uint8); d = np.concatenate([[0], np.cumsum(np.hypot(*(np.diff(q, axis=0).T)))]); how = r.get('line', 'solid')
            jump = np.concatenate([[False], np.hypot(*(np.diff(q, axis=0).T)) > .3 * s.w]); see = ok & ~jump
            if how == 'solid':
                i = 0
                while i < len(q) - 1:
                    j = i
                    while j + 1 < len(q) and ok[j] and ok[j + 1] and not jump[j + 1]: j += 1
                    if j > i: cv2.polylines(m, [np.int32(np.round(np.clip(q[i:j + 1], -9e3, 9e3) * 16))], False, 255, th, cv2.LINE_AA, 4)
                    i = max(j, i + 1)
            elif d[-1] > 1 and d[-1] < 4e4:      # pieces of the same length along the line
                step = (2.2 if how == 'dots' else 4.4) * th
                for u in np.arange(0, d[-1], step):
                    v = np.linspace(u, min(d[-1], u + (step * .55 if how == 'dash' else .01)), 5); x = np.stack([np.interp(v, d, q[:, 0]), np.interp(v, d, q[:, 1])], 1); i = min(len(q) - 1, int(np.searchsorted(d, u, 'right')))
                    if not see[i] or not (-50 < x[0, 0] < s.w + 50 and -50 < x[0, 1] < s.h + 50): continue
                    cv2.circle(m, tuple(int(c * 16) for c in x[0]), int(th * .62 * 16), 255, -1, cv2.LINE_AA, 4) if how == 'dots' else cv2.polylines(m, [np.int32(np.round(x * 16))], False, 255, th, cv2.LINE_AA, 4)
            s.lay(X, cv2.GaussianBlur(cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=max(1, round(1.5 * k))), (0, 0), 1.2 * k), st['halo'], .55 * al); s.lay(X, m, col, al)
            if r.get('head', 'arrow') != 'none' and ok[-1] and (p < 1 or r.get('head') != 'dot'):
                x, y = q[-1]; j = max(0, int(np.searchsorted(d, d[-1] - 14 * k)) - 1); a = math.atan2(y - q[j][1], x - q[j][0]); m = np.zeros((s.h, s.w), np.uint8); z = th * 2.4
                if r.get('head', 'arrow') == 'dot': cv2.circle(m, (int(x * 16), int(y * 16)), int(z * .6 * 16), 255, -1, cv2.LINE_AA, 4)
                else: cv2.fillPoly(m, [np.int32([(16 * (x + math.cos(a) * u * z - math.sin(a) * v * z), 16 * (y + math.sin(a) * u * z + math.cos(a) * v * z)) for u, v in ((1.1, 0), (-.9, .85), (-.45, 0), (-.9, -.85))])], 255, cv2.LINE_AA, 4)
                if d[-1] > z: s.lay(X, m, col, al)
        for i, p in enumerate(s.places):
            u = t - p.get('t0', s.t0)
            if u < 0 or t > p.get('t1', 1e9) + .4: continue
            q, ok = s.spot(G, p['v'][None])
            if not ok[0]: continue
            x, y = q[0]; al = smooth(clip01(u / .35)) * (1 - clip01((t - p.get('t1', 1e9)) / .4))
            if G['k'] == 1: al *= smooth(clip01((float(p['v'] @ G['R'][0]) - .12) / .15))
            col = p.get('color', st['route'])
            if p.get('dot', True) and al > .01 and -50 < x < s.w + 50 and -50 < y < s.h + 50:
                e = C.EASE['soft'](clip01(u / .4)); r = p.get('r', 8) * k * (1 + .6 * (1 - e)); m = np.zeros((s.h, s.w), np.uint8); c = (int(x * 16), int(y * 16)); cv2.circle(m, c, int((r + 3 * k) * 16), 255, -1, cv2.LINE_AA, 4); s.lay(X, m, st['halo'], al); m[:] = 0; cv2.circle(m, c, int(r * 16), 255, -1, cv2.LINE_AA, 4); s.lay(X, m, col, al); w = (u % 1.8) / 1.1 if p.get('pulse') else u / .9      # one ring when it appears, or again and again
                if 0 < w < 1: m[:] = 0; cv2.circle(m, c, int((r + 46 * k * C.EASE['soft'](w)) * 16), 255, max(2, round(3 * k)), cv2.LINE_AA, 4); s.lay(X, m, col, al * (1 - w))
            if p.get('text') is not False: T = s.label(p); d = 12 * k * (1 - C.EASE['soft'](clip01(u / .5))); ox, oy = s.stand(p, T); s.stamp(X, T, x + ox - d, y + oy, al * clip01((u - .1) / .3))
        for r in s.q.get('names', []):      # a name that lies on the land, letters along the parallel
            u = t - r.get('t0', s.t0); al = smooth(clip01(u / .8)) * (1 - clip01((t - r.get('t1', 1e9)) / .4)) * r.get('opacity', .9)
            if al < .01: continue
            lo, la, _ = geo.find(r['at'], r.get('year', s.year)); wide = r.get('wide', 20.); tx = r['text']; n = max(1, len(tx) - 1); q, ok = s.spot(G, np.array([vec(lo + wide * (i / n - .5), la) for i in range(len(tx))])); f, _ = s.spot(G, np.array([vec(lo + wide * (i / n - .5) + .2, la) for i in range(len(tx))])); gap = np.hypot(*(q[-1] - q[0])) / n; px = int(min(r.get('size', .06) * s.h, gap * 1.25)); px = px // 2 * 2
            if px < 9 or not np.isfinite(gap): continue
            for c, a, b, o in zip(tx, q, f, ok):
                if c == ' ' or not o or not (-60 < a[0] < s.w + 60 and -60 < a[1] < s.h + 60): continue
                T = s.lab.setdefault(('n', c, px, r.get('color')), s.letters(c, r.get('font', 'serif' if st['font'] in ('serif', 'type') else 'light'), px, bgr(r.get('color', st['text'])), None)); s.stamp(X, T, a[0] - T.shape[1] / 2, a[1] - T.shape[0] / 2, al, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
        y = s.q.get('clock')      # the year runs along: {"from": 1346, "to": 1353, "t0":, "dur":, "at": [x, y]}
        if y and t >= y['t0']: v = y['from'] + (y['to'] - y['from']) * clip01((t - y['t0']) / y.get('dur', 5.)); v = str(int(v + 1e-6)) if v >= 0 else f'{-int(v)} BC'; T = s.letters(v, y.get('font', st['font']), int(y.get('size', .11) * s.h), bgr(y.get('color', st['text'])), bgr(st['halo'])); a = y.get('at', [.12, .84]); s.stamp(X, T, a[0] * s.w - T.shape[1] / 2, a[1] * s.h - T.shape[0] / 2, smooth(clip01((t - y['t0']) / .4)))
    def label(s, p):
        key = ('p', id(p))
        if key not in s.lab:
            st = s.st; n = p.get('text') or str(p['at']).split(',')[0]; px = int(p.get('size', .046) * s.h); T = s.letters(n, p.get('font', st['font']), px, bgr(p.get('ink', st['text'])), bgr(st['halo']))
            if p.get('sub'): U = s.letters(p['sub'], p.get('font', st['font']), max(int(.032 * s.h), int(px * .72)), bgr(p.get('subink', st['text'])), bgr(st['halo'])); o = int(px * .42); w = max(T.shape[1], U.shape[1]); Z = np.zeros((T.shape[0] + U.shape[0] - o, w, 4), np.uint8); Z[-U.shape[0]:, :U.shape[1]] = U; q = Z[:T.shape[0], :T.shape[1]]; q[:] = cv2.add(T, cv2.multiply(q, 255 - cv2.merge([T[..., 3]] * 4), scale=1 / 255)); T = Z
            s.lab[key] = T
        return s.lab[key]
    def stand(s, p, T, side=None): g = (p.get('r', 8) + 9) * s.k; h, w = T.shape[:2]; m = .1 * s.h * .3; return {'right': (g - m * .3, -h / 2), 'left': (-g - w + m * .3, -h / 2), 'top': (-w / 2, -g - h + m * .5), 'bottom': (-w / 2, g - m * .5)}[side or p.get('side') or p.get('_side', 'right')]
    def sides(s):
        """Every label takes the first side where it does not lie on another label, a point or the edge."""
        B = []
        for p in sorted(s.places, key=lambda p: p.get('t0', s.t0)):
            t = p.get('t0', s.t0) + 1.2; t = max([t] + [k['t'] + k['d'] for k in s.K if k['t'] <= t]); G = s.lens(s.view(t), s.w, s.h); x, y = s.spot(G, p['v'][None])[0][0]; now = [o for o in s.places if o is not p and o.get('t1', 1e9) > t]; D = [s.spot(G, o['v'][None])[0][0] for o in now]
            if p.get('text') is False: continue
            T = s.label(p); h, w = T.shape[:2]; best = None
            for i, side in enumerate([p['side']] if p.get('side') else ['right', 'left', 'top', 'bottom']):
                ox, oy = s.stand(p, T, side); b = (x + ox + h * .2, y + oy + h * .25, x + ox + w - h * .2, y + oy + h * .75); bad = i * .1 + sum(40 * (b[0] < q[2] and b[2] > q[0] and b[1] < q[3] and b[3] > q[1]) for q in B if q[4] > t - .01) + sum(15 * (b[0] - 8 < d[0] < b[2] + 8 and b[1] - 8 < d[1] < b[3] + 8) for d in D) + 30 * (b[0] < .06 * s.w or b[2] > .94 * s.w or b[1] < .05 * s.h or b[3] > .95 * s.h)
                if best is None or bad < best[0]: best = (bad, side, b)
            p['_side'] = best[1]; p['_bad'] = best[0]; B.append((*best[2], p.get('t1', 1e9)))
    def lay(s, X, m, col, a):
        x, y, w, h = cv2.boundingRect(m)
        if not w or a < .01: return
        q = X[y:y + h, x:x + w]; m = m[y:y + h, x:x + w]; m = cv2.convertScaleAbs(m, alpha=a) if a < .999 else m; m = cv2.min(m, q[..., 3]) if False else m; m4 = cv2.merge([m] * 4); c = np.full_like(q, (*bgr(col), 255)); q[:] = cv2.add(cv2.multiply(q, 255 - m4, scale=1 / 255), cv2.multiply(c, m4, scale=1 / 255))
    def stamp(s, X, T, x, y, a, turn=0.):
        """A small picture with alpha at a place between the pixels."""
        if a < .01: return
        h, w = T.shape[:2]; p = 2 + (int(max(h, w) * .25) if turn else 0); x0, y0 = math.floor(x) - p, math.floor(y) - p; W, H = w + 2 * p + 1, h + 2 * p + 1; M = cv2.getRotationMatrix2D((w / 2, h / 2), -turn, 1.); M[0, 2] += x - x0; M[1, 2] += y - y0; U = cv2.warpAffine(T, M, (W, H)); a0, b0, a1, b1 = max(0, x0), max(0, y0), min(s.w, x0 + W), min(s.h, y0 + H)
        if a1 <= a0 or b1 <= b0: return
        U = U[b0 - y0:b1 - y0, a0 - x0:a1 - x0]; U = cv2.convertScaleAbs(U, alpha=a) if a < .999 else U; q = X[b0:b1, a0:a1]; q[:] = cv2.add(cv2.multiply(q, 255 - cv2.merge([U[..., 3]] * 4), scale=1 / 255), U)
    def point(s, at, t):
        """Where a place, or the point of a route ({"route": name}), stands in this picture (0..1), its direction, and how well it is seen."""
        G = s.lens(s.view(t), s.w, s.h)
        if isinstance(at, dict): h, a, b = s.head(at['route'], t); q, ok = s.spot(G, np.stack([h, a, b])); r = s.R[at['route']][0]; turn = math.degrees(math.atan2(q[2][1] - q[1][1], q[2][0] - q[1][0])); ok = ok[0] and t >= r.get('t0', s.t0) - .01
        else: q, o = s.spot(G, vec(*geo.find(at, s.year)[:2])[None]); turn = 0.; ok = o[0]
        x, y = q[0] / (s.w, s.h); return float(x), float(y), 1., turn, float(ok and -.02 < x < 1.02 and -.02 < y < 1.02)
def credits(q):
    O = [geo.CREDIT['land'], geo.CREDIT['relief']]; b = q.get('borders'); b = b if isinstance(b, list) else [dict(of=b)]
    if q.get('year') is not None or any(isinstance(x.get('of'), int) for x in b) or any(a.get('year') is not None for a in q.get('areas', [])): O.append(geo.CREDIT['old'])
    if STYLE[q.get('style', 'paper')].get('photo'): O.append(dict(title='Earth picture (Blue Marble or Black Marble)', licence='Public domain (NASA)', url='https://visibleearth.nasa.gov'))
    return O
