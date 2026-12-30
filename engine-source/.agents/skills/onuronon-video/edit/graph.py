"""graph.py: living charts and diagrams as a layer of a world: line, bars, race, timeline, flow, people, ring, share. Numbers grow, lines draw themselves, each part comes on its word.
Letters have the size of the film, not of the chart, so that they can be read on a phone. Every picture depends on the time alone. Manual: references/charts.md"""
import functools, json, math
import cv2, numpy as np
import compose as C, atlas
F4 = np.float32; clip01 = C.clip01; smooth = C.smooth; soft = C.EASE['soft']; bgr = atlas.bgr
# ink: letters, dim: axes, faint: grid, hues: the series in this order (checked for colour-blind viewers), hot: the one thing to look at
LOOK = dict(dark=dict(ink='#f4f6f7', dim='#a9b4bb', faint='#39434a', card='#14191d', hues=['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181'], hot='#ff5a36', rest='#5d6b74', font='sans', big='bold'),
            red=dict(ink='#f6efe7', dim='#b9aaa0', faint='#453a36', card='#171212', hues=['#d95926', '#3987e5', '#199e70', '#c98500', '#d55181'], hot='#ff4a2e', rest='#6d5f59', font='sans', big='poster'),
            paper=dict(ink='#2a1d10', dim='#6a553a', faint='#b9a67c', card='#dccb9f', hues=['#b5341f', '#2a5db0', '#0f7a55', '#8a5a00', '#9c2f6b'], hot='#b5241a', rest='#8f7d5a', font='slab', big='serif'),
            archive=dict(ink='#171615', dim='#55534e', faint='#b5b2a9', card='#e2dfd6', hues=['#b5241a', '#2a5db0', '#0f7a55', '#8a5a00', '#9c2f6b'], hot='#c01d18', rest='#8a8880', font='type', big='tall'),
            white=dict(ink='#14181b', dim='#59636a', faint='#d3d8db', card='#f7f8f8', hues=['#2a5db0', '#b5341f', '#0f7a55', '#8a5a00', '#9c2f6b'], hot='#d6281e', rest='#a3adb3', font='sans', big='bold'))
KINDS = ('line', 'bars', 'race', 'timeline', 'flow', 'people', 'ring', 'share')
def nice(v): e = 10 ** math.floor(math.log10(max(v, 1e-9))); return next(k * e for k in (1, 2, 2.5, 5, 10) if k * e >= v * .999)
def wrap(t, f, wide):
    O = ['']
    for w in str(t).split():
        if O[-1] and f.getlength(O[-1] + ' ' + w) > wide: O.append(w)
        else: O[-1] = (O[-1] + ' ' + w).strip()
    return O


class Graph:
    """q: the "chart" of a layer with exact times. w, h: its pixels. px: height of normal letters."""
    lay = atlas.Map.lay; stamp = atlas.Map.stamp
    def __init__(s, q, w, h, px, letters, font, picture=None):
        s.q, s.w, s.h, s.px, s.letters, s.font, s.picture = q, w, h, max(12, int(px * q.get('letters', 1.))), letters, font, picture; s.k = px / 41; s.kind = q.get('kind'); s.t0 = q['t0']; s.T = {}; s.memo = {}; s.P = {}
        if s.kind not in KINDS: raise SystemExit(f'No chart "{s.kind}". Charts: ' + ', '.join(KINDS))
        if q.get('look', 'dark') not in LOOK: raise SystemExit(f'No look "{q["look"]}" for a chart. Looks: ' + ', '.join(LOOK))
        s.L = {**LOOK[q.get('look', 'dark')], **q.get('colors', {})}; gap = {'timeline': 1.2, 'flow': .5, 'share': .6}.get(s.kind, .16)
        for k in ('series', 'items', 'marks', 'nodes', 'links', 'parts'):
            for i, z in enumerate(q.get(k, [])): z.setdefault('t0', s.t0 + .35 + gap * i + (1. if k == 'marks' else 0)); z.setdefault('name', z.get('text', f'{k}{i}'))
        s.base = s.still_(); getattr(s, 'set_' + s.kind, lambda: None)()
    # ---- letters and numbers
    def text(s, t, px=None, col=None, font=None): px = int(px or s.px); key = (t, px, col, font); return s.T.setdefault(key, s.letters(str(t), font or s.L['font'], px, bgr(col or s.L['ink']), None))
    def wide(s, t, px=None, font=None): return s.font(font or s.L['font'], int(px or s.px)).getlength(str(t))
    def say(s, X, t, x, y, px=None, col=None, a=1., font=None, side='left'):
        """x, y: the beginning (or middle, right end) and the middle of the line."""
        if a < .01 or t == '': return
        px = int(px or s.px); T = s.text(t, px, col, font); p = max(4, px // 3); w = T.shape[1] - 2 * p; s.stamp(X, T, x - p - (w / 2 if side == 'mid' else w if side == 'right' else 0), y - T.shape[0] / 2 + px * .02, a)
    def num(s, v, full=None):
        q = s.q; d = q.get('digits', 0 if abs(full if full is not None else v) >= 10 or float(full if full is not None else v).is_integer() else 1); return q.get('before', '') + f'{v:,.{d}f}' + q.get('unit', '')
    def col(s, z, i): return z.get('color') or (s.L['hot'] if z.get('hot') else s.L['rest'] if any(o.get('hot') for o in s.q.get('items', []) + s.q.get('series', [])) else s.L['hues'][i % 5] if s.kind in ('line', 'share', 'race') else s.L['hues'][0])
    def part(s, z, t, d=.8): return soft(clip01((t - z['t0']) / z.get('dur', d)))
    def fade(s, z, t, d=.35): return smooth(clip01((t - z['t0']) / d)) * (1 - clip01((t - z.get('t1', 1e9)) / .35))
    def box(s, X, x, y, w, h, col, a=1., r=0.):
        """A bar with a round end (r) and edges between the pixels."""
        if w < .3 or h < .3: return
        m = np.zeros((s.h, s.w), np.uint8); f = lambda x, y: (int(round(x * 16)), int(round(y * 16))); r = min(r, w / 2, h / 2)
        if r < 1: cv2.fillPoly(m, [np.int32([f(x, y), f(x + w, y), f(x + w, y + h), f(x, y + h)])], 255, cv2.LINE_AA, 4)
        else: a_ = np.linspace(0, math.pi / 2, 9); P = [(x + w - r + r * math.cos(u), y + h - r + r * math.sin(u)) for u in a_] + [(x + r - r * math.sin(u), y + h - r + r * math.cos(u)) for u in a_] + [(x + r - r * math.cos(u), y + r - r * math.sin(u)) for u in a_] + [(x + w - r + r * math.sin(u), y + r - r * math.cos(u)) for u in a_]; cv2.fillPoly(m, [np.int32([f(*p) for p in P])], 255, cv2.LINE_AA, 4)
        s.lay(X, m, col, a)
    def line(s, X, P, col, th, a=1.):
        P = np.asarray(P, float)
        if len(P) > 1 and a > .01: m = np.zeros((s.h, s.w), np.uint8); cv2.polylines(m, [np.int32(np.round(np.clip(P, -9e3, 9e3) * 16))], False, 255, max(1, round(th)), cv2.LINE_AA, 4); s.lay(X, m, col, a)
    def dot(s, X, x, y, r, col, a=1., ring=None):
        for R, c in ([(r + 3 * s.k, ring)] if ring else []) + [(r, col)]: m = np.zeros((s.h, s.w), np.uint8); cv2.circle(m, (int(x * 16), int(y * 16)), int(R * 16), 255, -1, cv2.LINE_AA, 4); s.lay(X, m, c, a)
    def still_(s):
        """What never moves: the card, title and source."""
        X = np.zeros((s.h, s.w, 4), np.uint8); q = s.q; s.top = .02 * s.h; s.low = s.h * .985
        if q.get('card'): s.box(X, 2, 2, s.w - 4, s.h - 4, s.L['card'], q['card'] if isinstance(q['card'], float) else .93, 18 * s.k); s.top = s.px * .8; s.low = s.h - s.px * .6; s.pad = s.px * .9
        else: s.pad = 4.
        if q.get('title'):
            z = int(s.px * 1.5)
            for l in wrap(q['title'], s.font(s.L['big'], z), s.w - 2 * s.pad): s.say(X, l, s.pad, s.top + z * .6, z, font=s.L['big']); s.top += z * 1.15
            if q.get('sub'): s.say(X, q['sub'], s.pad, s.top + s.px * .55, s.px * .9, s.L['dim']); s.top += s.px * 1.2
            s.top += s.px * .5
        if q.get('source'): s.say(X, q['source'], s.pad, s.low - s.px * .35, s.px * .72, s.L['dim']); s.low -= s.px * 1.1
        return X
    def frame(s, t):
        key = round(t * 240)
        if s.memo.get('t') != key: X = s.base.copy(); getattr(s, 'draw_' + s.kind)(X, t); s.memo = dict(t=key, x=X)
        return s.memo['x']
    def busy(s, t): return True
    def point(s, at, t):
        """Where a series, bar, event or box stands now, for labels that follow it."""
        s.frame(t); n = at if isinstance(at, str) else at.get('name') if isinstance(at, dict) else None
        if n not in s.P: raise SystemExit(f'Nothing named "{n}" in the chart. Names: ' + ', '.join(s.P))
        x, y, a = s.P[n]; return x / s.w, y / s.h, 1., 0., float(a)
    # ---- line
    def set_line(s):
        for z in s.q['series']: z['p'] = np.array(z['points'], float); z['p'] = z['p'][np.argsort(z['p'][:, 0])]
        A = np.vstack([z['p'] for z in s.q['series']]); s.x0, s.x1 = s.q.get('x', [A[:, 0].min(), A[:, 0].max()]); s.y0 = s.q.get('from', min(0., A[:, 1].min())); s.y1 = s.q.get('top') or A[:, 1].max() * 1.12; s.step = nice((s.y1 - s.y0) / 4)
        if s.y0 > 0: s.q.setdefault('sub', ''); s.cutaxis = True
        s.right = max(s.wide(z['name']) for z in s.q['series'] if z.get('label', True)) + s.px * .9 if len(s.q['series']) > 1 else s.px * 2.4; s.left = s.pad + max(s.wide(s.num(s.y0 + i * s.step, s.step), s.px * .85) for i in range(6)) + s.px * .5; s.bot = s.low - s.px * 1.5
    def now_x(s, z, t):
        """How far the line has come. "stops": [{"x": 1348, "on": "word"}] ties it to the voice."""
        S = z.get('stops') or s.q.get('stops')
        if S:
            X = [float(z['p'][0, 0])] + [float(p['x']) for p in S]; T = [z['t0']] + [p['t0'] for p in S]
            if t >= T[-1]: return X[-1] + (z['p'][-1, 0] - X[-1]) * soft(clip01((t - T[-1] - .8) / 1.6))
            i = max(0, int(np.searchsorted(T, t, 'right')) - 1); d = min(1.6, max(.1, T[i + 1] - T[i])); return X[i] + (X[i + 1] - X[i]) * smooth(clip01((t - T[i + 1] + d) / d))
        f = clip01((t - z['t0']) / z.get('dur', 3.)); return z['p'][0, 0] + (z['p'][-1, 0] - z['p'][0, 0]) * smooth(f)
    def draw_line(s, X, t):
        q = s.q; L = s.L; a0 = smooth(clip01((t - s.t0) / .5)); heads = [(z, s.now_x(z, t)) for z in q['series'] if t >= z['t0']]; top = max([float(np.interp(np.linspace(z['p'][0, 0], x, 60), z['p'][:, 0], z['p'][:, 1]).max()) for z, x in heads] or [0]); y1 = s.y1 if not q.get('grow', True) else max(s.y0 + .42 * (s.y1 - s.y0), min(s.y1, s.y0 + (top - s.y0) * 1.25)); gx = lambda x: s.left + (x - s.x0) / (s.x1 - s.x0) * (s.w - s.left - s.right); gy = lambda y: s.bot - (y - s.y0) / (y1 - s.y0) * (s.bot - s.top - s.px * .6)
        for i in range(12):
            v = s.y0 + i * s.step; y = gy(v)
            if y < s.top - 1: break
            e = a0 * clip01((y - s.top + s.px * .5) / (s.px * .9)); s.line(X, [(s.left, y), (s.left + (s.w - s.left - s.right) * soft(clip01((t - s.t0) / .7)), y)], L['dim'] if i == 0 else L['faint'], 2 * s.k, e); s.say(X, s.num(v, s.step), s.left - s.px * .4, y, s.px * .85, L['dim'], e, side='right')
        d = nice((s.x1 - s.x0) / q.get('ticks', 5)); d = max(1, round(d)) if s.x1 - s.x0 > 4 else d; v = math.ceil(s.x0 / d - 1e-9) * d
        while v <= s.x1 + 1e-9: s.say(X, f'{v:g}', gx(v), s.bot + s.px * .9, s.px * .85, L['dim'], a0, side='mid'); v += d
        ends = []
        for i, z in enumerate(q['series']):
            if t < z['t0']: s.P[z['name']] = (gx(z['p'][0, 0]), gy(z['p'][0, 1]), 0.); continue
            x = s.now_x(z, t); p = z['p']; j = int(np.searchsorted(p[:, 0], x)); y = float(np.interp(x, p[:, 0], p[:, 1])); P = [(gx(a), gy(b)) for a, b in p[:j]] + [(gx(x), gy(y))]; c = s.col(z, i)
            if len(q['series']) == 1 and q.get('fill', True) and len(P) > 1:      # light under the line, fading down
                m = np.zeros((s.h, s.w), np.uint8); cv2.fillPoly(m, [np.int32(np.round(np.array(P + [(P[-1][0], s.bot), (P[0][0], s.bot)]) * 16))], 255, cv2.LINE_AA, 4); g = np.clip(1 - (np.arange(s.h) - s.top) / max(1, s.bot - s.top), 0, 1) * .42 + .06; m = (m * g[:, None]).astype(np.uint8); s.lay(X, m, c, 1.)
            s.line(X, P, c, 6 * s.k); hx, hy = P[-1]; s.dot(X, hx, hy, 9 * s.k, c, 1., L['card']); s.P[z['name']] = (hx, hy, 1.); ends.append([hx, hy, z, c, y])
        ends.sort(key=lambda e: e[1])
        for e in ends: e.append(e[1])
        for _ in range(20):
            for a, b in zip(ends, ends[1:]):
                g = s.px * (2.3 if q.get('values', True) else 1.15) - (b[5] - a[5])
                if g > 0 and abs(a[0] - b[0]) < 9 * s.px: a[5] -= g / 2; b[5] += g / 2
        for x, y, z, c, v, ly in ends:
            if len(ends) == 1 and len(q['series']) == 1:
                if q.get('values', True): s.say(X, s.num(v, p[:, 1].max()), min(x, s.w - s.wide(s.num(p[:, 1].max(), p[:, 1].max()), s.px * 1.5, L['big']) / 2 - 4), max(s.top, ly - s.px * 1.5), s.px * 1.5, z.get('ink'), font=L['big'], side='mid')
            else:
                s.say(X, z['name'], x + s.px * .55, ly - (s.px * .5 if q.get('values', True) else 0))
                if q.get('values', True): s.say(X, s.num(v, z['p'][:, 1].max()), x + s.px * .55, ly + s.px * .55, s.px * .95, L['dim'])
        for m in q.get('marks', []):      # an event on the line
            a = s.fade(m, t)
            if a < .01: continue
            z = next((z for z in q['series'] if z['name'] == m.get('series')), q['series'][0]); v = float(np.interp(m['x'], z['p'][:, 0], z['p'][:, 1])); x, y = gx(m['x']), gy(v); f = s.part(m, t, .5); up = m.get('up', True); e = max(s.top + s.px, y - s.px * 2.6 * m.get('far', 1.)) if up else min(s.bot - s.px, y + s.px * 2.6 * m.get('far', 1.)); s.line(X, [(x, y), (x, y + (e - y) * f)], L['ink'], 2 * s.k, a); s.dot(X, x, y, 7 * s.k, L['ink'], a, L['card']); s.P[m['name']] = (x, y, a); W = wrap(m['text'], s.font(L['font'], s.px), s.px * 9); side = 'right' if x > s.w * .62 else 'left'; sx = x + (s.px * .3 if side == 'left' else -s.px * .3)
            for i, l in enumerate(W): s.say(X, l, sx, e + (i - (len(W) - 1 if up else 0)) * s.px * 1.05 + (-s.px * .1 if up else s.px * .1), a=a, side=side)
    # ---- bars
    def draw_bars(s, X, t):
        q = s.q; L = s.L; I = q['items']; n = len(I); big = q.get('top') or max(abs(z['value']) for z in I); A = s.top; B = s.low
        if q.get('up'):
            B -= s.px * 1.5 * max(len(wrap(z['name'], s.font(L['font'], s.px), (s.w - 2 * s.pad) / n * .95)) for z in I); A += s.px * 1.6; g = (s.w - 2 * s.pad) / n; wd = min(g * .66, s.px * 3.4); s.line(X, [(s.pad, B), (s.w - s.pad, B)], L['dim'], 2 * s.k, smooth(clip01((t - s.t0) / .4)))
            for i, z in enumerate(I):
                p, a = s.part(z, t), s.fade(z, t); x = s.pad + g * (i + .5); h = (B - A) * abs(z['value']) / big * p; s.box(X, x - wd / 2, B - h, wd, h - 1, s.col(z, i), a, 5 * s.k); s.say(X, s.num(z['value'] * p, z['value']), x, B - h - s.px * .8, s.px * (1.35 if z.get('hot') else 1.1), font=L['big'], a=a, side='mid'); s.P[z['name']] = (x, B - h, a)
                for j, l in enumerate(wrap(z['name'], s.font(L['font'], s.px), g * .95)): s.say(X, l, x, B + s.px * (.9 + 1.05 * j), a=a, side='mid')
        else:
            lw = min(s.w * .36, max(s.wide(z['name']) for z in I) + s.px * .6); vw = max(s.wide(s.num(z['value'], z['value']), s.px * 1.2, L['big']) for z in I) + s.px * .7; g = min((B - A) / n, s.px * 3.); hd = min(g * .56, s.px * 1.3); y0 = A + max(0, (B - A - g * n) / 2)
            for i, z in enumerate(I):
                p, a = s.part(z, t), s.fade(z, t); y = y0 + g * (i + .5); w = (s.w - 2 * s.pad - lw - vw) * abs(z['value']) / big * p; s.box(X, s.pad + lw, y - hd / 2, w, hd, s.col(z, i), a, 5 * s.k); s.say(X, z['name'], s.pad + lw - s.px * .45, y, a=a, side='right'); s.say(X, s.num(z['value'] * p, z['value']), s.pad + lw + w + s.px * .35, y, s.px * (1.3 if z.get('hot') else 1.1), a=a, font=L['big']); s.P[z['name']] = (s.pad + lw + w, y, a)
    # ---- race: bars that overtake each other. "frames": [{"x": 1950, "values": {"Name": 3.4}}]
    def set_race(s):
        F = s.q['frames']; N = sorted({n for f in F for n in f['values']}); s.names = N; V = np.array([[f['values'].get(n, 0.) for n in N] for f in F], float); s.X = np.array([f['x'] for f in F], float); g = np.linspace(s.X[0], s.X[-1], 480); s.V = np.stack([np.interp(g, s.X, v) for v in V.T], 1); R = np.argsort(np.argsort(-s.V, 1, kind='stable'), 1).astype(float); k = max(1, int(480 / s.q.get('dur', 8.) * .28)); R = np.pad(R, ((k, k), (0, 0)), 'edge'); w = np.hanning(2 * k + 1); w /= w.sum(); s.R = np.stack([np.convolve(r, w, 'valid') for r in R.T], 1); s.g = g
    def draw_race(s, X, t):
        q = s.q; L = s.L; f = clip01((t - s.t0 - .4) / q.get('dur', 8.)) * 479; i = min(478, int(f)); f -= i; V = s.V[i] * (1 - f) + s.V[i + 1] * f; R = s.R[i] * (1 - f) + s.R[i + 1] * f; n = q.get('show', min(8, len(s.names))); g = min((s.low - s.top) / n, s.px * 2.6); hd = min(g * .62, s.px * 1.5); big = max(V.max(), 1e-9); lw = min(s.w * .32, max(s.wide(x) for x in s.names) + s.px * .6); vw = max(s.wide(s.num(v, s.V.max()), s.px * 1.05, L['big']) for v in s.V[-1]) + s.px * .8; a0 = smooth(clip01((t - s.t0) / .4)); C_ = q.get('hues', {})
        for j in np.argsort(-R):
            r = R[j]; a = a0 * clip01(n - r - .02) * (V[j] > 0)
            if a <= 0: continue
            y = s.top + g * (r + .5); w = (s.w - 2 * s.pad - lw - vw) * V[j] / big * soft(clip01((t - s.t0) / .8)); s.box(X, s.pad + lw, y - hd / 2, w, hd, C_.get(s.names[j]) or (L['hot'] if s.names[j] == q.get('hot') else L['rest'] if q.get('hot') else L['hues'][0]), a, 5 * s.k); s.say(X, s.names[j], s.pad + lw - s.px * .45, y, a=a, side='right'); s.say(X, s.num(V[j], s.V.max()), s.pad + lw + w + s.px * .35, y, s.px * 1.05, a=a, font=L['big']); s.P[s.names[j]] = (s.pad + lw + w, y, a)
        s.say(X, f'{s.g[i]:.0f}', s.w - s.pad, s.low - s.px * 1.7, s.px * 3.4, L['dim'], a0 * .8, L['big'], 'right')
    # ---- timeline: the line goes from event to event and the picture goes with it
    def draw_timeline(s, X, t):
        q = s.q; L = s.L; I = q['items']; V = [float(z['at']) for z in I]; span = q.get('window') or (max(V) - min(V)) * 1.24 or 1.; even = q.get('even'); V = list(range(len(I))) if even else V; span = q.get('window', len(I)) if even else span; y = (s.top + s.low) / 2
        def middle(u):
            j = max([i for i, z in enumerate(I) if z['t0'] - .7 <= u], default=0); lo, hi = min(V) + span * .38, max(V) - span * .38; g = lambda v: (min(V) + max(V)) / 2 if hi <= lo else min(hi, max(lo, v)); a = g(V[max(0, j - 1)]); return a + (g(V[j]) - a) * smooth(clip01((u - I[j]['t0'] + .7) / 1.1))
        c = middle(t); gx = lambda v: s.w / 2 + (v - c) / span * (s.w - 2 * s.pad); e = gx(V[0]) - s.px; far = max([V[0]] + [(V[i - 1] if i else V[0]) + (V[i] - (V[i - 1] if i else V[0])) * soft(clip01((t - z['t0'] + .5) / .6)) for i, z in enumerate(I) if t > z['t0'] - .5]); s.line(X, [(0, y), (s.w, y)], L['faint'], 3 * s.k, smooth(clip01((t - s.t0) / .4))); s.line(X, [(max(0, e), y), (min(s.w, gx(far)), y)], L['hot'], 6 * s.k)
        for i, z in enumerate(I):
            a = s.fade(z, t)
            if a < .01: continue
            x = gx(V[i])
            if not -s.w * .3 < x < s.w * 1.3: continue
            up = z.get('up', i % 2 == 0); f = s.part(z, t, .5); d = -1 if up else 1; stem = s.px * 1.1; last = i == max([j for j, o in enumerate(I) if o['t0'] <= t]); a *= 1. if last or not q.get('dim', True) else .62; s.line(X, [(x, y), (x, y + d * stem * f)], L['dim'], 2 * s.k, a); s.dot(X, x, y, (12 if last else 8) * s.k, L['hot'], min(1, a * 1.6), L['card']); wd = z.get('wide', min(s.px * 11, max(s.px * 6, (s.w / span) * (min([abs(V[i] - v) for j, v in enumerate(V) if j != i and (I[j].get('up', j % 2 == 0)) == up] or [span])) * .92))); T = wrap(z.get('text', ''), s.font(L['font'], s.px), wd); yy = str(z.get('label', z['at'])); hh = s.px * 1.75; H = hh + len(T) * s.px * 1.08; top = y + d * stem - (H if up else 0) + (1 - f) * d * s.px * .5
            if z.get('file') and s.picture:
                im = s.pic(z['file'], int(z.get('pw', min(wd, s.px * 6)))); iy = top - im.shape[0] - s.px * .3 if up else top + H + s.px * .3; s.stamp(X, im, x - im.shape[1] / 2, iy, a)
            sx = min(max(x, wd / 2 + 4), s.w - wd / 2 - 4) if span * 1.01 >= max(V) - min(V) else x; s.say(X, yy, sx, top + hh / 2, s.px * 1.5, L['hot'] if last else L['ink'], a, L['big'], 'mid'); s.P[z['name']] = (x, y, a)
            for j, l in enumerate(T): s.say(X, l, sx, top + hh + s.px * (.5 + 1.08 * j), a=a, side='mid')
    def pic(s, f, w):
        if (f, w) not in s.T: x = s.picture(f); x = cv2.resize(x, (w, max(2, round(w * x.shape[0] / x.shape[1]))), interpolation=cv2.INTER_AREA); a = x[..., 3] if x.shape[2] == 4 else np.full(x.shape[:2], 255, np.uint8); s.T[(f, w)] = np.dstack([cv2.multiply(x[..., :3], cv2.merge([a] * 3), scale=1 / 255), a])
        return s.T[(f, w)]
    # ---- flow: boxes and arrows, for how something works
    def set_flow(s):
        s.N = {}
        for z in s.q['nodes']:
            z.setdefault('id', z['name']); T = wrap(z.get('text', ''), s.font(s.L['font'], s.px), z.get('wide', .24) * s.w); im = s.pic(z['file'], int(z.get('pw', .12) * s.w)) if z.get('file') and s.picture else None; w = max([s.wide(l) for l in T] + [im.shape[1] if im is not None else 0]) + s.px * (1.3 if T and T[0] else .5); h = len(T) * s.px * 1.12 * bool(T and T[0]) + s.px * .9 + (im.shape[0] + s.px * .2 if im is not None else 0); x, y = z['at'][0] * s.w, s.top + z['at'][1] * (s.low - s.top); x = min(max(x, w / 2 + 4), s.w - w / 2 - 4); y = min(max(y, s.top + h / 2 + 4), s.low - h / 2 - 4); s.N[z['id']] = (z, x, y, w, h, T, im)
        for l in s.q.get('links', []):
            for k in ('from', 'to'):
                if l[k] not in s.N: raise SystemExit(f'Arrow from {l["from"]} to {l["to"]}: no box "{l[k]}". Boxes: ' + ', '.join(s.N))
    def draw_flow(s, X, t):
        L = s.L
        for l in s.q.get('links', []):
            a = s.fade(l, t)
            if a < .01: continue
            _, x0, y0, w0, h0, _, _ = s.N[l['from']]; _, x1, y1, w1, h1, _, _ = s.N[l['to']]; b = l.get('bend', 0.); cx, cy = (x0 + x1) / 2 - (y1 - y0) * b, (y0 + y1) / 2 + (x1 - x0) * b; u = np.linspace(0, 1, 160)[:, None]; P = (1 - u) ** 2 * [x0, y0] + 2 * u * (1 - u) * np.array([cx, cy]) + u ** 2 * [x1, y1]; g = s.px * .3; out = lambda P, x, y, w, h: (np.abs(P[:, 0] - x) > w / 2 + g) | (np.abs(P[:, 1] - y) > h / 2 + g); P = P[out(P, x0, y0, w0, h0) & out(P, x1, y1, w1, h1)]
            if len(P) < 4: continue
            n = max(2, int(len(P) * s.part(l, t, .7))); c = l.get('color') or L['dim']; s.line(X, P[:n], c, 5 * s.k, a); d = P[n - 1] - P[max(0, n - 6)]; d = d / max(1e-6, np.hypot(*d)); e = P[n - 1]; z = 15 * s.k; r = np.array([-d[1], d[0]]); m = np.zeros((s.h, s.w), np.uint8); cv2.fillPoly(m, [np.int32(np.round(np.array([e + d * z * .9, e - d * z + r * z * .8, e - d * z * .5, e - d * z - r * z * .8]) * 16))], 255, cv2.LINE_AA, 4); s.lay(X, m, c, a)
            if l.get('run', True) and n >= len(P) - 1:      # something flows
                for k in range(3): f = ((t - l['t0']) * l.get('speed', .45) + k / 3) % 1; q = P[int(f * (len(P) - 1))]; s.dot(X, q[0], q[1], 6 * s.k, l.get('dots', L['hot']), a * math.sin(math.pi * f) ** .5)
            if l.get('text'): q = P[len(P) // 2]; v = r if r[1] < 0 or (abs(r[1]) < .1 and r[0] > 0) else -r; tw = s.wide(l['text'], s.px * .9); s.say(X, l['text'], q[0] + v[0] * (tw / 2 + s.px * .5), q[1] + v[1] * s.px * .95, s.px * .9, a=a * clip01((t - l['t0'] - .4) / .3), side='mid')
        for z, x, y, w, h, T, im in s.N.values():
            a = s.fade(z, t, .25)
            if a < .01: continue
            f = soft(clip01((t - z['t0']) / .5)); y = y + (1 - f) * s.px * .6; c = z.get('color') or (L['hot'] if z.get('hot') else L['dim']); r = 10 * s.k; s.box(X, x - w / 2, y - h / 2, w, h, c, a, r); b = 3 * s.k
            if not z.get('hot') and not z.get('full'): s.box(X, x - w / 2 + b, y - h / 2 + b, w - 2 * b, h - 2 * b, L['card'], a, r - b)
            yy = y - h / 2 + s.px * .45
            if im is not None: s.stamp(X, im, x - im.shape[1] / 2, yy, a); yy += im.shape[0] + s.px * .2
            for j, l in enumerate(T): s.say(X, l, x, yy + s.px * (.54 + 1.12 * j), col='#ffffff' if z.get('hot') or z.get('full') else None, a=a, side='mid')
            s.P[z['name']] = s.P[z['id']] = (x, y, a)
    # ---- people: "parts": [{"n": 34, "text": "died", "on": "third"}] of "total": 100
    def draw_people(s, X, t):
        q = s.q; L = s.L; N = q.get('total', 100); P = q.get('parts', []); foot = s.px * 1.6 * len(P); W, H = s.w - 2 * s.pad, s.low - s.top - foot; ar = .48 if q.get('shape', 'person') == 'person' else 1.; cols = q.get('cols') or max(1, min(range(1, N + 1), key=lambda c: -min(W / c / ar, H / math.ceil(N / c)))); rows = math.ceil(N / cols); u = min(W / cols / ar, H / rows); x0 = s.pad + (W - cols * u * ar) / 2; m0 = np.zeros((s.h, s.w), np.uint8); M = [np.zeros_like(m0) for _ in P]; f = lambda v: int(round(v * 16))
        def man(m, x, y, g):
            if ar == 1: cv2.circle(m, (f(x), f(y + u / 2)), f(u * .34 * g), 255, -1, cv2.LINE_AA, 4); return
            r = u * .105 * g; cv2.circle(m, (f(x), f(y + u * .2)), f(r), 255, -1, cv2.LINE_AA, 4); b = u * .13 * g; top, end = y + u * .34, y + u * .34 + u * .54 * g; cv2.circle(m, (f(x - b + b * .55), f(top + b * .55)), f(b * .55), 255, -1, cv2.LINE_AA, 4); cv2.circle(m, (f(x + b - b * .55), f(top + b * .55)), f(b * .55), 255, -1, cv2.LINE_AA, 4); cv2.fillPoly(m, [np.int32([(f(a), f(c)) for a, c in ((x - b * .45, top), (x + b * .45, top), (x + b, top + b * .55), (x + b, top + u * .25 * g), (x + b * .62, top + u * .25 * g), (x + b * .55, end), (x + b * .08, end), (x, top + u * .29 * g), (x - b * .08, end), (x - b * .55, end), (x - b * .62, top + u * .25 * g), (x - b, top + u * .25 * g), (x - b, top + b * .55))])], 255, cv2.LINE_AA, 4)
        for i in range(N):
            g = soft(clip01((t - s.t0 - i / N * .7) / .35)); x, y = x0 + (i % cols + .5) * u * ar, s.top + (i // cols) * u; k = 0; hit = None
            for j, p in enumerate(P):
                if k <= i < k + p['n'] and t >= p['t0'] + (i - k) / p['n'] * p.get('dur', 1.2): hit = j
                k += p['n']
            if g > 0: man(m0 if hit is None else M[hit], x, y, g)
        s.lay(X, m0, L['rest'], 1.)
        for j, (p, m) in enumerate(zip(P, M)):
            c = p.get('color') or ([L['hot']] + L['hues'][1:])[j % 5]; s.lay(X, m, c, 1.); a = s.fade(p, t); y = s.low - foot + s.px * (1.6 * j + .95); lx = max(s.pad, min(x0, s.w - s.pad - s.px * 1.6 - s.wide(str(p['n']), s.px * 1.35, L['big']) - s.wide(p.get('text', ''), s.px))); s.box(X, lx, y - s.px * .4, s.px * .8, s.px * .8, c, a, 4 * s.k); v = str(int(round(p['n'] * clip01((t - p['t0']) / p.get('dur', 1.2))))); s.say(X, v, lx + s.px * 1.2, y, s.px * 1.35, a=a, font=L['big']); s.say(X, p.get('text', ''), lx + s.px * 1.5 + s.wide(str(p['n']), s.px * 1.35, L['big']), y, a=a); s.P[p['name']] = (lx, y, a)
    # ---- ring: one part of a whole
    def draw_ring(s, X, t):
        q = s.q; L = s.L; full = q.get('full', 100.); p = soft(clip01((t - s.t0 - .15) / q.get('dur', 1.6))); cx, cy = s.w / 2, (s.top + s.low) / 2; r = min(s.w, s.low - s.top) / 2 * .86; th = max(6, round(r * .17)); a0 = smooth(clip01((t - s.t0) / .3)); m = np.zeros((s.h, s.w), np.uint8); cv2.ellipse(m, (int(cx * 16), int(cy * 16)), (int(r * 16), int(r * 16)), 0, 0, 360, 255, th, cv2.LINE_AA, 4); s.lay(X, m, L['faint'], a0); e = q['value'] / full * p; A = np.linspace(-math.pi / 2, -math.pi / 2 + 2 * math.pi * e, max(2, int(180 * e))); s.line(X, np.stack([cx + r * np.cos(A), cy + r * np.sin(A)], 1), q.get('color', L['hot']), th); z = r * .62; s.say(X, s.num(q['value'] * p, q['value']), cx, cy - (s.px * .5 if q.get('text') else 0), z, a=a0, font=L['big'], side='mid'); s.P['end'] = (cx + r * math.cos(A[-1]), cy + r * math.sin(A[-1]), 1.)
        for j, l in enumerate(wrap(q.get('text', ''), s.font(L['font'], s.px), r * 1.35)): s.say(X, l, cx, cy + z * .5 + s.px * (.35 + 1.05 * j), a=a0, side='mid')
    # ---- share: one bar that is cut into its parts
    def draw_share(s, X, t):
        q = s.q; L = s.L; P = q['parts']; T = sum(p['value'] for p in P); W = s.w - 2 * s.pad; x = s.pad; y = (s.top + s.low) / 2; h = min(s.px * 3.2, (s.low - s.top) * .4); s.box(X, x, y - h / 2, W, h, L['faint'], smooth(clip01((t - s.t0) / .3)), 6 * s.k)
        for i, p in enumerate(P):
            w = W * p['value'] / T; g = s.part(p, t, .7); a = s.fade(p, t); c = s.col(p, i); s.box(X, x, y - h / 2, w * g - 2 * s.k, h, c, a, 5 * s.k); up = p.get('up', i % 2 == 0) if w < s.px * 6 else True; v = s.num(p['value'], p['value']); yy = y - h / 2 - s.px * .75 if up else y + h / 2 + s.px * .75; side = 'right' if x + w * .1 + s.wide(p['name']) > s.w else 'left'; s.say(X, p['name'], x + (w if side == 'right' else 0), yy, a=a, side=side)
            if s.wide(v, s.px * 1.3, L['big']) < w * .86: s.say(X, v, x + w * .5, y, s.px * 1.3, '#ffffff', a * g, L['big'], 'mid')
            else: s.say(X, v, x, yy + (-1 if up else 1) * s.px * 1.2, s.px * 1.2, a=a, font=L['big'])
            s.P[p['name']] = (x + w * g / 2, y - h / 2, a); x += w


def times(q): return sorted({z['t0'] for k in ('series', 'items', 'marks', 'nodes', 'links', 'parts', 'stops') for z in q.get(k, []) if 't0' in z} | {z['t0'] for r in q.get('series', []) for z in r.get('stops', []) if 't0' in z})
