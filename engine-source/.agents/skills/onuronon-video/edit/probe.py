"""Turns a film list (edit.json) into numbers for studio.py check: lengths, words, places of text and heads, colours, licences."""
import json, os, pathlib, sys
import cv2
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / 'media'), str(HERE.parent / 'sound')]
import compose as C, edit as E, words as W
from rich_words import plain


def head(m):
    """Where the head is in the mask of a person: from the top of the mask to the shoulders. (x0, y0, x1, y1) in pixels, or None."""
    b = m > 128; w = np.convolve(b.sum(1), np.ones(5) / 5, 'same'); H = np.flatnonzero(w > m.shape[1] * .03)
    if len(H) < 20: return None
    y0 = int(H[0]); wide = w[y0:].max(); y1 = y0 + int(np.argmax(w[y0:] > .62 * wide)); y1 = max(y0 + 8, y1 - (y1 - y0) // 10); xs = [np.flatnonzero(r)[[0, -1]] for r in b[y0 + (y1 - y0) // 5:y1] if r.any()]
    return None if not xs or wide < 1.35 * np.median([b - a for a, b in xs]) else (int(np.median([a for a, _ in xs])), y0, int(np.median([b for _, b in xs])), y1)


def cutouts(q):
    """How much of the outline of every cut-out is a guess, and how much a moving mask jumps from picture to picture."""
    import matte; O = []
    for l in q['layers']:
        f = l.get('file', '')
        if l.get('mask'):
            i = C.info(l['mask']); c = C.Clip(l['mask'], 480, round(480 * i['h'] / i['w']), gray=True); n = max(2, int(i['dur'] * i['fps'])); K = [c.go(k).astype(np.float32) / 255 for k in range(0, n, max(1, n // 40))]; c.close(); A = np.array([k.mean() for k in K]); jump = float(np.max(np.abs(np.diff(A, 2)) / np.maximum(.004, A[1:-1]))) if len(A) > 2 else 0.; O.append([pathlib.Path(f).name, round(max(float(np.median([matte.doubt(k) for k in K])), jump * 1.5, 6 * float(np.median([matte.holes(k) for k in K]))), 2)])
        elif '_cut' in f and f.endswith('.png'): x = C.picture(f); s = min(1., 1300 / x.shape[1]); k = cv2.resize(x[..., 3], None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype(np.float32) / 255; O.append([pathlib.Path(f).name, round(max(matte.doubt(k), 6 * matte.holes(k)), 2)])
    return O
def bare(s, n):
    """Layers that shall fill the picture but let an edge show: [name, part of the picture that stays bare at the worst moment]."""
    import world; q = s.S[n]; O = []; end = s.S[n + 1]['t0'] - .7 if n + 1 < len(s.S) else q['t1'] - .3; s.Wd, s.H = 640, round(640 * s.h / s.w)
    for l in s.layers(n):
        if l.q.get('w', 0) < 1.05 or l.q.get('frame', 'none') != 'none' or l.q.get('cut') or l.q.get('carry') or l.q.get('tilt') or l.z > .5 or not ('file' in l.q or 'map' in l.q or 'chart' in l.q) or l.w < 1: continue
        T = np.arange(max(l.t0 + .3, q['t0'] + (1.1 if n else .1)), min(end, l.t1), .4); w = 0.
        for t in T: m = np.zeros((s.H, s.Wd), np.uint8); cv2.fillConvexPoly(m, np.round(s.project(l.quad(t), s.cam(t))[0]).astype(np.int32), 1); w = max(w, 1 - float(m.mean()))
        O.append([os.path.basename(str(l.q.get('file') or ('map' if l.q.get('map') else 'chart'))), round(w, 3)])
    return O
def clash(s, n):
    """Words of a station that lie on other words of about the same size: [text, other text, hidden part of the smaller one]."""
    import world; q = s.S[n]; O = []; nxt = s.S[n + 1]['t0'] - .52 if n + 1 < len(s.S) else q['t1'] - .3; s.ap = 0.; s.Wd, s.H = 640, round(640 * s.h / s.w); A = []
    for l in s.layers(n):
        if 'text' not in l.q or l.q.get('hide') or l.q.get('opacity', 1) < .5 or abs(l.rx) > 30 or l.t0 > nxt or not l.whole.L: continue
        t = min(nxt, l.t1); m = np.zeros((s.H, s.Wd, 3), np.uint8); c = l.whole.L[0]; w = c.copy(); w[..., :3] = c[..., 3:]; keep, l.op = l.op, 1.; s.put(m, world.Tex(w), l.quad(t, w=l.ws[0], h=l.ws[1]), s.cam(t), 1., 'normal'); l.op = keep; m = (m[..., 0] > 120).astype(np.uint8); A.append((l, cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 7), np.uint8)) > 0))
    for i, (a, m) in enumerate(A):
        for b, k in A[i + 1:]:
            if min(a.t1, b.t1) - max(a.t0, b.t0) < .4 or not m.any() or not k.any() or max(a.q.get('size', .1), b.q.get('size', .1)) > 2.2 * min(a.q.get('size', .1), b.q.get('size', .1)): continue
            c = (m & k).sum() / min(m.sum(), k.sum())
            if c > .01: O.append([str(a.q['text']), str(b.q['text']), round(float(c), 2)])
    return O
def names(s, n):
    """Labels of the maps of a station: [text, height of the letters as part of the picture, how badly it lies (over 10: on another label, on a point or at the edge)]."""
    O = []
    for l in s.layers(n):
        if getattr(l, 'map', None) is not None and l.q.get('map'): O += [[str(p.get('text') or p['at']), round(p.get('size', .046) * l.h, 3), round(float(p.get('_bad', 0)), 1)] for p in l.map.places if p.get('text') is not False]
    return O
def measure(film):
    film, P = E.load(film); raw = P; M = {'kind': 'edit', 'name': film.name, 'errors': [], 'shots': [], 'changes': [], 'cards': [], 'colour': [], 'rights': [], 'bites': [], 'duration': 0.}
    try: Q = E.resolve(film, raw, prepare=False)
    except SystemExit as x: M['errors'].append(str(x)); return M
    film = pathlib.Path(Q['film']); says = Q['words']; M['duration'] = Q['dur']; made = lambda e: 'world' if e.get('world') else 'card' if e.get('card') else 'look' if e.get('look') else 'page' if e.get('page') else ''
    for i, e in enumerate(Q['main']):
        v = e.get('speed', 1.); v = v if isinstance(v, (int, float)) else float(np.mean([q[1] for q in v])); f = e.get('file') or ''; M['shots'].append(dict(id=e['id'], a=E.rd(e['t0']), b=E.rd(e['t1']), file='' if made(e) else os.path.basename(f), made=made(e), still=f.lower().endswith(C.PHOTO), s=E.rd(e.get('from', 0)), e=E.rd(e.get('from', 0) + (e['t1'] - e['t0']) * v), at=str(e.get('at') or '') + str(e.get('crop') or ''), voice=bool(e.get('voice')), join=(e.get('join') or {}).get('kind', '')))
        if e.get('voice') and f:      # a cut in the sound of a person must lie between two words
            for w, a, b in W.words(f, e.get('lang', 'en')):
                for side, t in (('begins', e.get('from', 0)), ('ends', e.get('from', 0) + e['t1'] - e['t0'])):
                    d = min(t - a, b - t)
                    if d > .03: M['bites'].append([e['id'], side, w, round(d, 3)])
    M['changes'] = sorted({E.rd(x) for e in Q['main'] for x in (e['t0'],)} | {E.rd(x) for o in Q['over'] if not o.get('caption') for x in (o['t0'], o['t1'])} | {E.rd(e['t0'] + k * 3) for e in Q['main'] if made(e) in ('look', 'page') for k in range(1, int((e['t1'] - e['t0']) / 3) + 1)})
    if raw.get('beat'):      # how far the cuts lie from the beat of the music
        import beats; G = beats.grid(raw['beat'] if isinstance(raw['beat'], dict) else {}, film, Q['dur'] + 5, E.place); C_ = [e['t0'] for e in Q['main'][1:] if e.get('on_beat', True)] + [e['t0'] + p['t0'] for e in Q['main'] if e.get('world') for p in e['world']['stations'][1:] if p.get('on_beat', True)]; M['beat'] = [[E.rd(t), round(min(abs(t - g[0]) for g in G), 3)] for t in C_] if G else []
    M['hidden'] = []; M['flights'] = []; M['calm'] = []; M['cuts'] = []; M['follow'] = []; M['bare'] = []; M['clash'] = []; M['names'] = []; worlds = [e for e in Q['main'] if e.get('world')]
    if worlds:
        import world
        w0 = E.resolve(film, dict(raw, over=[], captions={**raw['captions'], 'without': [[0, 1e9]]} if isinstance(raw.get('captions'), dict) else raw.get('captions', False)), only=[e['t0'] + (p['t0'] + p['t1']) / 2 for e in worlds for p in e['world']['stations']])
        for e in [e for e in w0['main'] if e.get('world')]:
            S = e['world']['stations']; w = world.World(json.loads(pathlib.Path(e['file']).read_text('utf8')), *Q['size'], Q['fps']); a = e['t0']; M['changes'] = sorted(set(M['changes']) | {E.rd(a + l['t0']) for q in S for l in q['layers']} | {E.rd(a + x) for q in S for l in q['layers'] for x in world.map_times(l)} | {E.rd(a + q['t0']) for q in S}); M['flights'] += [[q['id'], str(q.get('fly', 'in')), str(p.get('fly', 'in'))] for p, q in zip(S[1:], S[2:])]
            for n, q in enumerate(S):
                M['bare'] += [[q['id'], *f] for f in bare(w, n)]; M['clash'] += [[q['id'], *f] for f in clash(w, n)]; M['names'] += [[q['id'], *f] for f in names(w, n)]; M['follow'] += [[q['id'], *f] for f in w.stuck(n)]; M['cuts'] += [[q['id'], *f] for f in cutouts(w.S[n])]
                M['hidden'] += [[q['id'], t, k, m] for t, k, m in w.hidden(n)]; last = q['t1']
                for j, l in enumerate(q['layers']):
                    if 'text' in l and l.get('opacity', 1) > .5: t = ' '.join(l['text'].split()) if isinstance(l['text'], str) else ' '.join(l['text']); M['cards'].append(dict(id=f"{q['id']}/{j + 1}", text=t, n=len(t.split()), a=E.rd(a + l['t0']), b=E.rd(a + min(last, l.get('t1', 1e9))), said=None, on=True, style='world', head=0., con=None))
            w.close(); T = [a] + sorted({E.rd(a + l['t0']) for q in S for l in q['layers']} | {E.rd(a + x) for q in S for l in q['layers'] for x in world.map_times(l)} | {E.rd(a + q['t0']) for q in S}) + [e['t1']]; M['calm'] += [[E.rd(v - u), u] for u, v in zip(T, T[1:]) if v - u > 1.5]
    # colours: the last picture of a shot against the first of the next, without cards
    F = [e for e in Q['main'] if e.get('file')]; T = [t for e in F for t in (e['t0'] + .1, e['t1'] - .1)]; mids = {}
    for o in Q['over']:
        if not o.get('card') or o.get('caption'): continue
        s = next((e for e in Q['main'] if e['t0'] <= o['t0'] + .2 < e['t1']), None); mids[o['id']] = (min(o['t1'], s['t1'] if s else o['t1']) + o['t0']) / 2, s
    talk = {k: v for k, v in mids.items() if v[1] and v[1].get('voice') and v[1].get('file')}; R = E.resolve(film, dict(raw, over=[], captions=False), only=T)
    for e in R['main']: e.pop('join', None); e['person'] = None; e['mask'] = None
    L = C.Film(dict(R, grain=0, vignette=0, fades=[]), .15); lab = {}
    def tone(t):      # the mean of the picture, of its dark half and of its bright half
        q = cv2.cvtColor(L.main(t)[0], cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32); m = q[:, 0] < np.median(q[:, 0]) + .5; return np.array([q.mean(0), q[m].mean(0), q[~m].mean(0) if (~m).any() else q.mean(0)])
    for e in R['main']:
        if e.get('file') and not made(e): lab[e['id']] = [tone(t) for t in (e['t0'] + .1, e['t1'] - .1)]
    for a, b in zip(R['main'], R['main'][1:]):
        if a['id'] in lab and b['id'] in lab: d = lab[b['id']][0] - lab[a['id']][1]; M['colour'].append([E.rd(b['t0']), round(float(abs(d[0, 0]) / 2.55), 1), round(float(np.hypot(d[:, 1], d[:, 2]).max()), 1), a['id'], b['id']])
    L.close()
    # text on a head: both are drawn, the common area is counted
    cover = {}; clear = {}
    if mids:
        import matte
        S = E.resolve(film, dict(raw, captions=False), only=[t for t, _ in mids.values()]); L = C.Film(dict(S, grain=0, vignette=0), .25); O = {o['id']: o for o in S['over']}; Z = {e['id']: e for e in S['main']}
        for k, (t, s) in mids.items():      # can it be read? the letters against the picture right around them
            o = O[k]
            if o['card'].get('ground') or o['card'].get('style') in ('strip', 'stamp') or o.get('full') or o.get('behind') or not s or not s.get('file') and not s.get('look'): continue
            L.P = dict(S, over=[], grain=0, fades=[]); X = L.picture(t); Y = L.layer(X.copy(), dict(o, blend='normal'), t); a = cv2.cvtColor(L.layer(np.zeros_like(X), dict(o, blend='normal', shade=0), t), cv2.COLOR_BGR2GRAY); m = a > 110
            if m.sum() < 40: continue
            ring = (cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) & (cv2.dilate((a > 24).astype(np.uint8), np.ones((3, 3), np.uint8)) == 0); l = lambda q: ((q.astype(np.float32) @ np.array([.0722, .7152, .2126], np.float32)) / 255) ** 2.2
            if ring.sum() > 40: v, g = float(np.median(l(Y[m]))), l(Y[ring]); b = float(np.percentile(g, 85 if v > np.median(g) else 15)); clear[k] = round((max(v, b) + .05) / (min(v, b) + .05), 1)
        L.P = S
        for k, (t, s) in talk.items():
            o, e = O[k], dict(Z[s['id']])
            if o.get('behind') or o.get('full') or o['card'].get('ground'): continue
            u = e.get('from', 0) + (t - e['t0']); e['mask'], e['mask_from'] = matte.person(e['file'], max(0, u - .4), u + .1, film / '.edit'); e['id'] += '#h'; e['person'] = None; m = L.shot(e, t)[1]; h = head(m) if m is not None else None
            if not h: continue
            a = cv2.cvtColor(L.layer(np.zeros((L.H, L.W, 3), np.uint8), dict(o, blend='normal'), t), cv2.COLOR_BGR2GRAY) > 40; x0, y0, x1, y1 = h; cover[k] = round(float(a[y0:y1, x0:x1].mean()), 3)
        L.close()
    for o in Q['over']:
        if not o.get('card') or o.get('caption'): continue
        t = plain(o['card'].get('text', '')); C0 = [W.clean(w) for w in t.split()]; C0 = [w for w in C0 if w]; hit = None
        for n in range(len(C0), 0, -1):      # the longest beginning of the card that is really said; one word only if it is long
            if n < 3 and n < len(C0) or n == 1 and len(C0[0]) < 4: break
            G = [says[i][1] for i in range(len(says) - n + 1) if [W.clean(q[0]) for q in says[i:i + n]] == C0[:n]]
            if G: hit = min(G, key=lambda x: abs(x - o['t0'])); break
        M['cards'].append(dict(id=o['id'], text=t, n=len(t.split()), a=E.rd(o['t0']), b=E.rd(o['t1']), said=hit, on='on' in o, style=o['card'].get('style', ''), head=cover.get(o['id'], 0.), con=clear.get(o['id'])))
    # who owns the pictures
    import media
    B = media.book(film); seen = set()
    for e in Q['main'] + Q['over']:
        for f in ([e['file']] if e.get('file') and not made(e) else []) + [E.place(film, x) for q in (e.get('card'), e.get('look')) if q for x in E.files_in(q)] + [l['file'] for q in (e.get('world') or {}).get('stations', []) for l in q['layers'] if l.get('file')]:
            n = os.path.basename(f)
            if n in seen: continue
            seen.add(n); q = B.get(n); v, why = media.verdict(q) if q else ('no', 'no licence is written down: media.py add'); M['rights'].append([n, v == 'yes' or v == 'ask' and bool(q and q.get('owner_yes')), why])
    return M
