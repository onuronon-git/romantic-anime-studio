#!/usr/bin/env python3
"""edit.py: cuts a film from footage, photos, talking heads, animations and text cards after one list, FILM/edit.json. Manual: references/edit.md
  words FILE [--lang en|bn|..]     who says which word when: FILE.words.json, and the sentences with their times
  rough FILE --film FOLDER         first cut of a recording: without silence, um, repeated beginnings. Writes edit.json
  new FOLDER --voice FILE [--licence "OWN"]     first list for a film with a narrator: one shot for every sentence, to be filled
  show FOLDER                      the film as a table: time, shot, words; and what is still missing
  like VIDEO --film FOLDER         learns shot length, colours and accent of a reference film: style.json
  still FOLDER 1.5,4,9             finished pictures of these moments (the cheapest way to look)
  strip FOLDER 12-14 [--every .1]  many small pictures in a row: for movement and transitions
  render FOLDER [--draft] [--part 10-20]     the film without sound; only changed parts are drawn again
  sound FOLDER                     writes or refreshes FOLDER/sound.json; then: sound.py FOLDER/sound.json --video FILM
  anatomy VIDEO [--film FILM]      takes a film apart: cuts, camera, what moves, beats; with --film your own finished film (MP4) is compared with it
  cut PHOTO                        the main thing of a photo without its ground: PHOTO_cut.png"""
import argparse, copy, hashlib, json, os, pathlib, re, subprocess, sys, time
import concurrent.futures as cf
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent; sys.path.insert(0, str(HERE))
import compose as C, words as W
LEAD = .08; rd = lambda x: round(x, 4)


def load(film):
    film = pathlib.Path(film); p = film / 'edit.json' if film.is_dir() else film
    if not p.exists(): raise SystemExit(f'{p} does not exist. Start with: edit.py new or edit.py rough')
    try: return p.parent, json.loads(p.read_text('utf8'))
    except ValueError as e: raise SystemExit(f'{p}: {e}')
def place(film, f):
    p = pathlib.Path(f); q = p if p.is_absolute() else next((film / d / f for d in ('', 'media', 'clips', 'scenes') if (film / d / f).exists()), film / f)
    if not q.exists(): raise SystemExit(f'Not found: {f} (looked in {film}, media, clips, scenes)')
    return str(q.resolve())
def box(v, W0, H0):
    """Fractions of the picture, or words like "right third"."""
    N = {'left half': (0, 0, .5, 1), 'right half': (.5, 0, .5, 1), 'left third': (0, 0, 1 / 3, 1), 'right third': (2 / 3, 0, 1 / 3, 1), 'top half': (0, 0, 1, .5), 'bottom half': (0, .5, 1, .5), 'small right': (.63, .1, .32, .32), 'small left': (.05, .1, .32, .32), 'window': (.14, .12, .72, .72)}
    if isinstance(v, str):
        if v not in N: raise SystemExit(f'No place "{v}". Places: ' + ', '.join(N) + ', or [x, y, width, height] from 0 to 1')
        return N[v]
    return tuple(x / (W0 if i % 2 == 0 else H0) if max(v) > 2 else x for i, x in enumerate(v)) if v else None


def borrow(film, P):
    """"like": "style.json" (from edit.py like): colours and accent of a reference film. What the list itself says wins."""
    if P.get('like'): q = json.loads(pathlib.Path(place(film, P['like'])).read_text('utf8')); P.setdefault('grade', q['grade']); P['style'] = {**({'accent': q['accent']} if q.get('accent') else {}), **(P.get('style') or {})}
def resolve(film, P, prepare=True, only=None):
    """The list as people write it becomes a plan with exact times and files."""
    film = pathlib.Path(film).resolve(); P = copy.deepcopy(P); P.setdefault('size', [1920, 1080]); borrow(film, P); fps = P.setdefault('fps', 30); store = film / '.edit'; store.mkdir(exist_ok=True); V = P.get('voice'); V = {'file': V} if isinstance(V, str) else V; vw = []; fr = lambda t: round(t * fps) / fps; M = []; t = 0.; errors = []
    if V: vf = place(film, V['file']); vt = V.get('t', 0); vw = [[w, a + vt, b + vt] for w, a, b in W.words(vf, V.get('lang', 'en'))]
    L = P.get('main') or []; own = []; G = []; room = 0.
    if P.get('beat'): import beats; b = P['beat'] if isinstance(P['beat'], dict) else {}; G = beats.grid(b, film, max(600., vw[-1][2] + 60 if vw else 0), place); d_ = sorted(y[0] - x[0] for x, y in zip(G, G[1:])); room = b.get('snap', min(.35, .52 * d_[len(d_) // 2]) if d_ else .22)      # cuts fall on the beat of the music when one is near
    snap = lambda t, e, k=1.: beats.near(t, G, room * k, e.get('on_beat') == 'bar') if G and e.get('on_beat', True) else t
    if not L: raise SystemExit('"main" is empty: it needs at least one shot')
    for i, e in enumerate(L):
        e = dict(e); e['id'] = e.get('id') or f'shot{i + 1}'; at = f"shot {i + 1} ({e['id']})"
        if e.get('file'): e['file'] = place(film, e['file'])
        photo = bool(e.get('file')) and e['file'].lower().endswith(C.PHOTO); v = e.get('speed', 1.); mean = v if not hasattr(v, '__len__') else float(np.trapezoid([q[1] for q in v], [q[0] for q in v]))
        if 'until' in e:
            u = e['until']; f0 = e.get('from', 0)
            if not isinstance(u, str): t1 = float(u)
            elif e.get('voice') and e.get('file') and not vw: Y = W.words(e['file'], e.get('lang', 'en')); y = W.when(Y, u, f0)[0]; t1 = t - f0 + min(y, max([y - e.get('lead', LEAD)] + [q[2] for q in Y if q[1] < y - .001]))      # the word is in the recording of this shot; the word before it stays whole
            else: t1 = W.when(vw or own, u, t)[0] - e.get('lead', LEAD)
        elif 'beats' in e:
            if not G: raise SystemExit(f'{at}: "beats" needs "beat" in the list: a music file, "bpm", or a sound.json with music')
            after = [b for b, _ in G if b > t + .05]; t1 = after[min(len(after), e['beats']) - 1] if after else t + e['beats'] * .5
        elif 'dur' in e: t1 = t + e['dur']
        elif 'to' in e and e.get('file') and not photo: t1 = t + (e['to'] - e.get('from', 0)) / mean
        elif e.get('file') and not photo: t1 = t + (C.info(e['file'])['dur'] - e.get('from', 0)) / mean
        elif i == len(L) - 1 and vw: t1 = vw[-1][2] + 1.
        else: raise SystemExit(f'{at}: how long? Give "until": "a spoken word", "dur": seconds, or "from" and "to"')
        if i < len(L) - 1 and not (e.get('voice') and e.get('file')): t1 = max(t + .2, snap(t1, L[i + 1], .7 if isinstance(e.get('until'), str) else 1.))
        e['t0'], e['t1'] = fr(t), fr(t1)
        if e['t1'] - e['t0'] < 2 / fps: raise SystemExit(f"{at}: it would last {e['t1'] - e['t0']:.2f} s. Its end lies before its beginning at {t:.2f} s: check the word in \"until\"")
        if photo and 'zoom' not in e and not e.get('at') and not e.get('still'): e['zoom'] = (1.0, 1 + min(.12, .018 * (t1 - t))) if i % 2 == 0 else (1 + min(.12, .018 * (t1 - t)), 1.0); e.setdefault('ease', 'linear')
        elif isinstance(e.get('zoom'), (int, float)): e['zoom'] = (e['zoom'], e['zoom'])
        j = e.get('join', P.get('join') if i else None); j = {'kind': j} if isinstance(j, str) else j
        if j and j['kind'] != 'cut' and i:
            if j['kind'] not in C.JOIN: raise SystemExit(f"{at}: no join \"{j['kind']}\". Joins: cut, " + ', '.join(C.JOIN))
            j = {**j}; j['dur'] = min(j.get('dur', C.LENGTH.get(j['kind'], .5)), 1.6 * (e['t1'] - e['t0']), 1.6 * (M[-1]['t1'] - M[-1]['t0'])); e['join'] = j
        else: e.pop('join', None)
        if e.get('voice') and e.get('file'):      # words of a person in the picture move with the shot
            own += [[w, e['t0'] + a - e.get('from', 0), e['t0'] + b - e.get('from', 0)] for w, a, b in W.words(e['file'], e.get('lang', 'en')) if a >= e.get('from', 0) - .05 and b <= e.get('from', 0) + (e['t1'] - e['t0']) + .1]
        M.append(e); t = e['t1']
    says = vw or own; end = M[-1]['t1']; O = []
    def moment(e, k, after=0.):
        v = e.get(k); return None if v is None else (float(v) if not isinstance(v, str) else W.when(says, v, after)[0] - e.get('lead', LEAD))
    ids = {e['id']: e for e in M}
    for i, e in enumerate(P.get('over') or []):
        e = dict(e); e['id'] = e.get('id') or f'over{i + 1}'; at = f"layer {i + 1} ({e['id']})"; a = moment(e, 'on') if 'on' in e else ids[e['shot']]['t0'] + e.get('t', 0) if e.get('shot') in ids else e.get('t')
        if a is None: raise SystemExit(f'{at}: when? Give "on": "a spoken word", "t": seconds, or "shot": id')
        b = moment(e, 'until', a) if 'until' in e else ids[e['shot']]['t1'] if e.get('shot') in ids and 'dur' not in e else a + e.get('dur', 2.5); e['t0'], e['t1'] = fr(max(0, a)), fr(min(end, b))
        if e['t1'] - e['t0'] < 3 / fps: raise SystemExit(f"{at}: it would last {b - a:.2f} s")
        if e.get('file'): e['file'] = place(film, e['file'])
        e['box'] = box(e.get('box'), *P['size'])
        if not e['box'] and e.get('file') and not e.get('behind') and not C.info(e['file'])['alpha'] and e.get('blend', 'normal') == 'normal' and e.get('opacity', 1) == 1: e['full'] = True; e.setdefault('fit', 'cover')
        if e.get('file') and e['file'].lower().endswith(C.PHOTO) and 'zoom' not in e and not e.get('at') and e.get('full'): e['zoom'] = (1.0, 1 + min(.1, .018 * (e['t1'] - e['t0']))); e['ease'] = 'linear'
        if e.get('card') and says and 'times' not in e['card'] and e['card'].get('style') in ('key', 'strip', 'marker', 'quote') and e['card'].get('voice', e['card']['style'] == 'key'): e['card'] = dict(e['card'], times=spoken(e, says))
        if e.get('card') and not e['card'].get('ground') and not e.get('behind') and e['card'].get('style') not in ('strip', 'stamp'): e.setdefault('shade', e['card'].get('shade', 1.))      # text without a ground gets a soft dark place behind it; "shade": 0 takes it away
        O.append(e)
    c = P.get('captions')
    if c: O += captions(says, {} if c is True else c, P, M, end)
    for e in M:      # a world: its stations and layers begin on spoken words too
        if e.get('world'):
            e['world'] = stations(film, e, says, moment, end, snap)
            if e['world'].get('pulse'): e['world']['pulses'] = [[rd(b - e['t0']), k] for b, k in G if e['t0'] - .5 < b < e['t1']]
            if P.get('captions') and P['size'][0] >= P['size'][1]: e['world'].setdefault('room', .12)      # the subtitles get a strip of their own below
    P.update(main=M, over=O, dur=end, words=says, film=str(film), errors=errors)
    f = P.get('fade', [0, .6]); P['fades'] = ([[0, f[0], 'in']] if f[0] else []) + ([[end - f[1], end, 'out']] if f[1] else [])
    if prepare: ready(film, P, store, only)
    return P


def stations(film, e, says, moment, end, snap=lambda t, e, k=1.: t):
    """Times of a world (edit/world.py), counted from the beginning of its shot. A station and a layer begin with "on": a spoken word, or "t": seconds after what holds them."""
    w = copy.deepcopy(e['world']); S = w.get('stations') or []; a0 = e['t0']; last = a0
    if not S: raise SystemExit(f"{e['id']}: a world needs \"stations\"")
    if any(q.get('ready') for q in S): import ready; S = w['stations'] = copy.deepcopy(ready.expand(S, w))
    for i, q in enumerate(S):
        q['id'] = q.get('id') or f"{e['id']}.{i + 1}"; v = moment(q, 'on', last - .01) if 'on' in q else a0 + q['t'] if 't' in q else a0 if not i else None
        if v is None: raise SystemExit(f"{q['id']}: when? Give \"on\": \"a spoken word\" or \"t\": seconds")
        if i and v > last + .6: v = max(last + .4, snap(v, q, .7 if 'on' in q else 1.))      # the camera arrives on the beat
        if i and v <= last + .2: raise SystemExit(f"{q['id']}: it would begin at {v:.2f} s, before the station in front of it has been seen")
        q['t0'] = rd(max(0, v - a0)) if i else 0.; last = a0 + q['t0']
    for i, q in enumerate(S):
        q['t1'] = S[i + 1]['t0'] if i + 1 < len(S) else rd(e['t1'] - a0); L = []
        for j, l in enumerate(q.get('layers') or []):
            who = f"{q['id']}, layer {j + 1}"; v = moment(l, 'on', a0 + q['t0'] - .6) if 'on' in l else a0 + q['t0'] + l.get('t', 0); v = snap(v, l, .4) if l.get('in') in ('slam', 'pop', 'drop', 'cut', 'zoomout') else v; l['t0'] = rd(v - a0)
            if l['t0'] > q['t1'] - .1: raise SystemExit(f"{who}: it begins at {v:.2f} s, when its station is over")
            if 'until' in l: l['t1'] = rd(moment(l, 'until', v) - a0) if isinstance(l['until'], str) else rd(q['t0'] + l['until'])      # a number counts from the station, like "t"
            if l.get('t1', 1e9) < l['t0'] + .2: raise SystemExit(f"{who}: it ends at {l['t1']} s, before it begins at {l['t0']} s")
            if l.get('file'): l['file'] = place(film, l['file'])
            if l.get('screen'): l['screen']['file'] = place(film, l['screen']['file'])
            if l.get('page'): l['page'] = place(film, l['page'])
            for m in [l[k] for k in ('map', 'chart') if l.get(k)]:      # what happens on a map or in a chart begins on words too; "t" counts from the layer
                for k in ('moves', 'routes', 'places', 'areas', 'names', 'borders', 'clock', 'series', 'items', 'marks', 'nodes', 'links', 'parts', 'stops'):
                    last = v
                    for z in (m[k] if isinstance(m.get(k), list) else [m[k]] if isinstance(m.get(k), dict) else []):
                        if 'on' in z: last = moment(z, 'on', last if k == 'moves' else v); z['t0'] = rd(last - a0)
                        elif 't' in z or k in ('moves', 'routes', 'places', 'areas', 'names', 'clock'): z['t0'] = rd(l['t0'] + z.get('t', 0))
                        if 'until' in z: z['t1'] = rd(moment(z, 'until', a0 + z['t0']) - a0) if isinstance(z['until'], str) else rd(l['t0'] + z['until'])
                        for y in z.get('from', []) if k == 'areas' and isinstance(z.get('from'), list) else []:      # each place of a front may have its own word
                            if isinstance(y, dict) and ('on' in y or 't' in y): y['t0'] = rd(moment(y, 'on', v) - a0 if 'on' in y else l['t0'] + y['t']); y.pop('on', None); y.pop('t', None)
                        for x in ('on', 't', 'until'): z.pop(x, None)
                for z in m.get('series', []) + m.get('items', []) + m.get('nodes', []):
                    if z.get('file'): z['file'] = place(film, z['file'])
                    for x in z.get('stops', []) if m.get('kind') == 'line' else []: x['t0'] = rd(moment(x, 'on', v) - a0 if 'on' in x else l['t0'] + x['t']); x.pop('on', None); x.pop('t', None)
                if l.get('map'): m['moves'] = sorted(m.get('moves', []), key=lambda z: z['t0'])
            L.append({k: x for k, x in l.items() if k not in ('on', 't', 'until', 'on_beat')})
        q['layers'] = L
        for k in ('on', 't'): q.pop(k, None)
    for f in w.get('flashes', []): f['t'] = rd((moment(f, 'on') if 'on' in f else a0 + f['t']) - a0)
    w['shakes'] = [rd((moment({'on': x}, 'on') if isinstance(x, str) else a0 + x) - a0) for x in w.get('shakes', [])]; w.setdefault('notes', ' '.join(q[0] for q in says[:160]) or None); return w


def spoken(e, says):
    """The words of a card come when they are said. A word that is not said comes with its neighbour."""
    t = e['card']['text']; T = (' '.join(t) if isinstance(t, list) else t).replace('!', ' ').replace('*', '').split(); O = []; a = e['t0'] - .3
    for w in T:
        k = W.clean(w); h = next((s for s in says if s[1] >= a and s[1] < e['t1'] and k and (W.clean(s[0]) == k or len(k) > 3 and W.clean(s[0]).startswith(k[:4]))), None)
        if h: a = h[1]; O.append(rd(max(0, h[1] - LEAD - e['t0'])))
        else: O.append(rd(O[-1] + .12) if O else 0.)
    return O


def spelled(says, read):
    """Words as they are written: "read": {"twelve o two": "1202", "july": "July"}."""
    key = lambda w: re.sub(r"[^\w']", '', w).lower(); R = sorted(((k.lower().split(), v) for k, v in read.items()), key=lambda q: -len(q[0])); O, i = [], 0
    while i < len(says):
        for k, v in R:
            if [key(w[0]) for w in says[i:i + len(k)]] == k: last = says[i + len(k) - 1]; O.append([v + re.search(r'[.,!?;:]*$', last[0])[0], says[i][1], last[2]]); i += len(k); break
        else: O.append(list(says[i])); i += 1
    return O
def srt(film, P, says, end):
    """The subtitles as a file for YouTube and Facebook, with the original voices of the clips ("extra": [[from, to, "text"]])."""
    c = P['captions']; c = {} if c is True else c; T = [(o['t0'], o['t1'], ' '.join(w[0] for w in o['card']['words'])) for o in captions(says, dict(c, words=10, letters=42), P, None, end)] + [tuple(q) for q in c.get('extra', [])]; at = lambda t: f'{int(t // 3600):02}:{int(t // 60 % 60):02}:{int(t % 60):02},{int(round(t % 1 * 1000)) % 1000:03}'; f = pathlib.Path(film); f = f / f'{f.name}.srt'
    f.write_text('\n'.join(f'{i + 1}\n{at(a)} --> {at(b)}\n{x}\n' for i, (a, b, x) in enumerate(sorted(T))), 'utf8'); return f
def phrases(g, n, letters):
    """A sentence in as few pieces as fit, all about equally long, cut at a comma or a breath where possible."""
    m = len(g); size = lambda i, j: sum(len(w[0]) + 1 for w in g[i:j]) - 1; best = [(0, 0., [])] + [None] * m
    for j in range(1, m + 1):
        for i in range(max(0, j - n), j):
            if best[i] is None or size(i, j) > letters and j - i > 1: continue
            gap = 0. if j == m else g[j][1] - g[j - 1][2]; v = (best[i][0] + 1 - (gap > .6 and j - i > 1), best[i][1] + (size(i, j) / letters) ** 2 - .25 * (j < m and (g[j - 1][0][-1] in ',;:' or gap > .25)) + .3 * (g[j - 1][0].lower() in ('the', 'a', 'an', 'of', 'to', 'and', 'in', 'is', 'for')) * (j < m), best[i][2] + [g[i:j]])
            if best[j] is None or v[:2] < best[j][:2]: best[j] = v
    return best[m][2]
def captions(says, c, P, M, end):
    """Every group of words is one small card, so a change draws only that card again."""
    says = spelled(says, c.get('read') or {}); n = c.get('words', 5); G, g = [], []; S = {a for a, *_ in W.sentences(says)}; H = P['size'][1]; up = P['size'][1] > P['size'][0]; hide = [(float(a), float(b)) for a, b in c.get('without', [])]
    if c.get('whole', True):      # a phrase stands complete, no word alone at the end
        for a, b, *_ in W.sentences(says, 99): G += phrases(says[a:b + 1], n, c.get('letters', 30))
    else:
        for i, w in enumerate(says):
            if g and (len(g) >= n or i in S or w[1] - g[-1][2] > .6 or sum(len(q[0]) for q in g) + len(w[0]) > c.get('letters', 30)): G.append(g); g = []
            g.append(w)
        if g: G.append(g)
    raised = not up and any(e.get('world') for e in M or []); O = []; h = .12 if raised or up else .16; y = c.get('y', .62 if up else .872 if raised else .80)
    for i, g in enumerate(G):
        a, b = g[0][1] - .03, min(max(g[-1][2] + .25, g[0][1] + .9), G[i + 1][0][1] - .03 if i + 1 < len(G) else end)
        if any(x <= a < z for x, z in hide) or b - a < .1: continue
        f = lambda t: round(t * P['fps']) / P['fps']; O.append(dict(id=f'cap{i + 1}', t0=f(max(0, a)), t1=f(min(end, b)), layer=90, box=(0, y, 1, h), caption=1, shade=c.get('shade', .8), card=dict(style='caption', look=c.get('style', 'plain'), accent=c.get('accent'), words=[[w, rd(s - a), rd(e - a)] for w, s, e in g], keys=c.get('keys', []), size=c.get('size', 1.), whole=c.get('whole', True))))
    return O


def digest(*k): return hashlib.sha256(json.dumps(k, sort_keys=True, default=str).encode()).hexdigest()[:16]
stamp = lambda p: [os.path.basename(p), os.path.getsize(p), int(os.path.getmtime(p))] if p and os.path.exists(p) else None
def code_stamp(*f): return [hashlib.sha256((SKILL / x).read_bytes()).hexdigest()[:10] for x in f if (SKILL / x).exists()]


def ready(film, P, store, only=None):
    """Makes what the composer needs as files: cards, looks and pages as films, masks of people, the colour level of every clip. "only": times of stills, then only what is seen at these times is made."""
    seen = lambda e: only is None or any(e['t0'] - 1 <= x <= e['t1'] + 1 for x in only); masks = []
    W0, H0 = P['size']; jobs = {}; T = P.get('style') or {}
    for e in P['main'] + P['over']:
        d = rd(e['t1'] - e['t0'])
        if e.get('join') or any(q.get('join') and abs(q['t0'] - e['t1']) < 1e-6 for q in P['main']): d += .9 if e in P['main'] else 0
        if not seen(e): continue
        if e.get('card') or e.get('look'):
            kind = 'card' if e.get('card') else 'look'; q = {**T, **e[kind], 'dur': d, 'real': rd(e['t1'] - e['t0'])}; bx = e.get('box') or (0, 0, 1, 1); w, h = round(bx[2] * W0 / 2) * 2, round(bx[3] * H0 / 2) * 2; q.update(w=w, h=h, fps=P['fps'], film_w=W0, film_h=H0, film_up=H0 > W0); F = [place(film, f) for f in files_in(q)]
            if kind == 'look':
                import matte
                for ph in q.get('photos', []):
                    if ph.get('cut'): ph['cutfile'] = os.path.relpath(matte.photo(place(film, ph['file']), store), film).replace('\\', '/')
                    ph['file'] = os.path.relpath(place(film, ph['file']), film).replace('\\', '/')
            clear = kind == 'card' and not q.get('ground'); page = HERE / ('card.html' if kind == 'card' else 'look.html'); key = digest(q, [stamp(f) for f in F], code_stamp('edit/film_page.js', f'edit/{kind}.html', 'assets/onuronon_titles.js', 'assets/onuronon_titles.css', *(['assets/onuronon_looks.js', 'assets/onuronon_looks.css'] if kind == 'look' else [])))
        elif e.get('page'): page = pathlib.Path(place(film, e['page'])); page = page / 'index.html' if page.is_dir() else page; q = None; clear = bool(e.get('clear')); w, h = W0, H0; key = digest([stamp(str(f)) for f in sorted(page.parent.glob('*')) if f.is_file()], e.get('from', 0), d, clear, code_stamp('edit/film_page.js'))
        else: continue
        out = store / f"{'card' if q else 'page'}_{key}.{'mov' if clear else 'mp4'}"; e['file'] = str(out); a = e.pop('from', 0) if e.get('page') else 0
        if not out.exists(): jobs[key] = (page, out, q, clear, a, d, w, h, e['id'])
    for e in P['main']:
        for q in (e.get('world') or {}).get('stations', []) if seen(e) else []:
            for l in q['layers']:      # a web scene as a layer: filmed first, then it hangs in the world like a clip
                if not l.get('page'): continue
                page = pathlib.Path(l.pop('page')); page = page / 'index.html' if page.is_dir() else page; a = l.pop('from', 0); d = rd(q['t1'] - l['t0'] + 1.2); w, h = l.pop('screen', [1280, 720]); clear = bool(l.pop('clear', False)); key = digest([stamp(str(f)) for f in sorted(page.parent.glob('*')) if f.is_file()], a, d, w, h, clear, code_stamp('edit/film_page.js')); out = store / f"page_{key}.{'mov' if clear else 'mp4'}"; l['file'] = str(out); l.setdefault('tone', 'color'); l.setdefault('auto', False)
                if not out.exists(): jobs[key] = (page, out, None, clear, a, d, w, h, q['id'])
    def film_it(j):
        page, out, q, clear, a, d, w, h, who = j; sp = out.with_suffix('.json'); tmp = out.with_name(out.stem + '.part' + out.suffix)
        if q: sp.write_text(json.dumps(q, ensure_ascii=False), 'utf8')
        r = subprocess.run(['node', str(HERE / 'film_page.js'), str(page), str(tmp), *(['--spec', str(sp)] if q else []), '--film', str(film), '--from', str(a), '--to', str(a + d), '--fps', str(P['fps']), '--size', f'{w}x{h}', *(['--clear'] if clear else []), '--tabs', '1' if len(jobs) > 2 else '3'], capture_output=True, text=True, encoding='utf8')
        if r.returncode or not tmp.exists(): raise SystemExit(f'{who}: {(r.stderr or r.stdout).strip()[-600:]}')
        if r.stdout.strip(): print(f'  {who}: {r.stdout.strip()[:300]}')
        tmp.replace(out)
    if jobs:
        print(f'{len(jobs)} cards and scenes to draw ...', flush=True); t = time.time()
        with cf.ThreadPoolExecutor(3) as X: [None for _ in X.map(film_it, jobs.values())]
        print(f'  done in {time.time() - t:.0f} s', flush=True)
    for e in P['main']:
        if not e.get('world') or not seen(e): continue
        w = copy.deepcopy(e['world']); F = []
        for q in w['stations']:
            if only is not None and not any(e['t0'] + q['t0'] - 1.2 <= x <= e['t0'] + q['t1'] + .6 for x in only): [l.pop(k, None) for l in q['layers'] for k in ('cut', 'follow', 'screen', 'depth')]      # a still of another moment needs no cutting out
            for l in q['layers']:
                if not l.get('file'): continue
                cut = l.pop('cut', None); film_ = not l['file'].lower().endswith(C.PHOTO); a = l.get('from', 0.); b = a + (min(q['t1'] + .6, l.get('t1', 1e9)) - l['t0']) * l.get('speed', 1.)      # what is seen of a clip
                if cut:
                    import matte; o = cut if isinstance(cut, dict) else {}
                    if film_: l['mask'], l['mask_from'] = matte.thing(l['file'], a, b, store, o.get('keep', ()), o.get('drop', ()), o.get('t')); l['mask'] = str(l['mask'])
                    else: l['file'] = matte.photo(l['file'], store, warn=True, keep=o.get('keep', ()), drop=o.get('drop', ()))
                l['seen'] = [a, b]
                if l.get('depth') and not film_ and not cut: import depth; l['near'] = str(depth.of(l['file'], store))
                if l.get('screen'):      # a new picture on a flat thing in the clip
                    if not film_: raise SystemExit(f"{q['id']}: \"screen\" needs a moving clip")
                    import screen; screen.find(l['screen'], l['file'], a, b, store); F.append(stamp(l['screen']['file']))
                F.append(stamp(l['file']))
            for l in q['layers']:
                f = l.get('follow')
                if not f: continue
                o = next((x for x in q['layers'] if x.get('name') == f.get('layer') and (x.get('file') or x.get('map') or x.get('chart'))), None)
                if not o: raise SystemExit(f"{q['id']}: \"follow\" needs \"layer\": the \"name\" of a photo, clip, map or chart in the same station")
                if not o.get('file'): continue
                if o['file'].lower().endswith(C.PHOTO): continue
                import track; u = f.get('t', o.get('from', 0.) + max(0, l['t0'] - o['t0']) * o.get('speed', 1.))
                if isinstance(f.get('at'), str):
                    if not o.get('mask'): raise SystemExit(f"{q['id']}: \"at\": \"{f['at']}\" needs a clip with \"cut\"; or give a point [x, y]")
                    track.outline(o['mask'], o['mask_from'], store); f['track'] = str(store / (pathlib.Path(o['mask']).stem + '_box.json'))
                else: f['track'] = track.follow(o['file'], u, f['at'], *o['seen'], store, f.get('size', .09))['file']
        out = store / f"world_{digest(w, F, code_stamp(*WORLD_CODE))}.json"; e['file'] = str(out)
        if not out.exists(): out.write_text(json.dumps(w, ensure_ascii=False), 'utf8')
    book = store / 'levels.json'; B = json.loads(book.read_text('utf8')) if book.exists() else {}; n = len(B)
    for i, e in enumerate(P['main'] + P['over']):
        if not e.get('file') or not seen(e): continue
        made = e.get('card') or e.get('look') or e.get('page') or e.get('world')
        if not made and e.get('auto', P.get('auto', True)): s = e['t1'] - e['t0']; k = digest(stamp(e['file']), e.get('from', 0), rd(s)); B[k] = B.get(k) if k in B else C.level(e['file'], e.get('from', 0), e.get('from', 0) + s); e['auto'] = B[k]
        else: e['auto'] = {}
        e.setdefault('grade', None if made else P.get('grade'))
        need = e.get('person') or any(o.get('behind') and o['t0'] < e['t1'] and o['t1'] > e['t0'] for o in P['over']) and e in P['main'] and not made
        if need:
            import matte; a = e.get('from', 0); b = a + (e['t1'] - e['t0'] + .8) * (max(q[1] for q in e['speed']) if hasattr(e.get('speed', 1), '__len__') else e.get('speed', 1.))
            if e['file'].lower().endswith(C.PHOTO): e['mask'] = alpha_of(matte.photo(e['file'], store), store)
            elif only is None or matte.kept(e['file'], a, b, store): masks.append((e, a, b))
            else:      # stills: only a short piece around each moment, long enough for the model to know the person
                v = e.get('speed', 1.); T = [a + (x - e['t0']) * v for x in only if e['t0'] - 1 <= x <= e['t1'] + 1] if isinstance(v, (int, float)) else [a, b]; masks.append((e, max(a, min(T) - .5), min(b, max(a, max(T)) + .3)))
    todo = [m for m in masks if not matte.kept(m[0]['file'], m[1], m[2], store)] if masks else []
    if todo: print(f"  cutting out the person of {', '.join(m[0]['id'] for m in todo)} ...", flush=True); matte.models(); n0 = max(1, min(len(todo), (os.cpu_count() or 4) // 2))
    if len(todo) > 1:
        with cf.ProcessPoolExecutor(n0) as X: list(X.map(matte.person, *zip(*[(m[0]['file'], m[1], m[2], store, max(1, (os.cpu_count() or 4) // n0)) for m in todo])))
    for e, a, b in masks: e['mask'], e['mask_from'] = matte.person(e['file'], a, b, store)
    if len(B) != n: book.write_text(json.dumps(B), 'utf8')
def alpha_of(p, store):
    out = store / (pathlib.Path(p).stem + '_mask.png')
    if not out.exists(): import cv2; cv2.imencode('.png', C.picture(p)[..., 3])[1].tofile(str(out))
    return str(out)
def files_in(q): return [q['file']] if isinstance(q, dict) and isinstance(q.get('file'), str) and len(q) < 14 and 'style' not in q else [f for v in (q.values() if isinstance(q, dict) else q if isinstance(q, list) else []) for f in files_in(v)]


def parts(P, fps):
    """The film in pieces of about four seconds, cut where the shots change."""
    N = round(P['dur'] * fps); J = [(e['t0'] - e['join']['dur'] / 2, e['t0'] + e['join']['dur'] / 2) for e in P['main'] if e.get('join')]; K = [0]
    for t in sorted({round(e['t0'] * fps) for e in P['main'][1:] if not e.get('join')} | {round((e['t0'] + e['join']['dur'] / 2 + .05) * fps) for e in P['main'] if e.get('join')}):
        if t - K[-1] >= 2.5 * fps and N - t > fps and not any(a < t / fps < b for a, b in J): K.append(t)
    O = []
    for a, b in zip(K, K[1:] + [N]): n = max(1, round((b - a) / (5 * fps))); O += [(a + (b - a) * i // n, a + (b - a) * (i + 1) // n) for i in range(n)]
    return O
WORLD_CODE = ('edit/world.py', 'edit/atlas.py', 'edit/geo.py', 'edit/graph.py', 'edit/screen.py', 'edit/depth.py')
def world_key(e, x, y):
    """What a world shows between two moments: only the stations near them count, so that a changed station draws only its own seconds again."""
    w = json.loads(pathlib.Path(e['file']).read_text('utf8')); S = w.pop('stations'); a = e['t0']; N = [i for i, q in enumerate(S) if a + q['t0'] < y + 1 and a + q['t1'] > x - 1]; N = sorted({j for i in N for j in (i - 1, i, i + 1) if 0 <= j < len(S)})
    files = sorted({v for i in N for l in S[i]['layers'] for k, v in l.items() if isinstance(v, str) and k in ('file', 'mask', 'near') and os.path.exists(v)}); return digest(w, [(i, S[i]) for i in N], [q.get('fly') for q in S[:N[-1] + 1]] if N else [], [stamp(f) for f in files], code_stamp(*WORLD_CODE))
def part_key(P, a, b, k, fps):
    x, y = a / fps - 1.7, b / fps + 1.7; near = lambda L: [{**{q: v for q, v in e.items() if q not in ('file', 'mask', 'world')}, 'f': world_key(e, x, y) if e.get('world') else stamp(e.get('file')), 'm': stamp(e.get('mask'))} for e in L if e['t0'] < y and e['t1'] > x]; return digest(near(P['main']), near(P['over']), [f for f in P['fades'] if f[0] < y and f[1] > x], [P.get(q) for q in ('size', 'fps', 'grain', 'vignette')], a, b, k, code_stamp('edit/compose.py', *(['edit/world.py'] if any(e.get('world') for e in P['main']) else [])))
def one(j): P, a, b, out, k, crf = j; t = out + '.part.mp4'; C.draw(P, a, b, t, k, crf); os.replace(t, out); return b - a


def map_credits(P):
    """Who made the maps of the film: FILM/map_credits.txt, ready for the description of the video."""
    M = [l['map'] for e in P['main'] for q in ((e.get('world') or {}).get('stations') or []) for l in q['layers'] if l.get('map')]
    if not M: return
    import atlas; O = list(dict.fromkeys(f"{c['title']}. {c['licence']}. {c['url']}" for m in M for c in atlas.credits(m))); f = pathlib.Path(P['film']) / 'map_credits.txt'; f.write_text('Maps\n' + '\n'.join(O) + '\n', 'utf8'); print(f)
def render(film, P, draft=False, part='', out=None, jobs=0):
    fps = P['fps']; store = pathlib.Path(P['film']) / '.edit'; k = .5 if draft else 1.; L = parts(P, fps); lean = {q: P[q] for q in P if q not in ('words',)}
    if part: x, y = (float(v) for v in part.split('-')); L = [(max(a, round(x * fps)), min(b, round(y * fps))) for a, b in L if a < y * fps and b > x * fps]
    F = [store / f"part_{part_key(P, a, b, k, fps)}.mp4" for a, b in L]; todo = [(lean, a, b, str(f), k, 23 if draft else 16) for (a, b), f in zip(L, F) if not f.exists()]; n = sum(b - a for _, a, b, *_ in todo); print(f"{P['dur']:.1f} s, {len(L)} parts, {len(todo)} to draw ({n / fps:.0f} s)", flush=True); t = time.time(); done = 0
    if todo:
        with cf.ProcessPoolExecutor(jobs or max(1, min(4, (os.cpu_count() or 4) - (0 if draft else 1)))) as X:
            for f in cf.as_completed([X.submit(one, j) for j in todo]): done += f.result(); s = time.time() - t; print(f'  {done / n:.0%}, {s:.0f} s, about {s / done * (n - done):.0f} s left', flush=True)
    name = pathlib.Path(out) if out else pathlib.Path(P['film']) / f"{pathlib.Path(P['film']).name}{'_draft' if draft else ''}{'_part' if part else ''}.mp4"; lst = store / 'parts.txt'; lst.write_text(''.join(f"file '{f.name}'\n" for f in F), 'utf8'); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-c', 'copy', '-movflags', '+faststart', str(name)], check=True)
    now = {f.name for f in F}; old = sorted((f for f in store.glob('part_*.mp4') if f.name not in now), key=lambda f: f.stat().st_mtime)[:-120]; [f.unlink() for f in old]; print(name)
    if P.get('captions') and P.get('words') and not part: print(srt(P['film'], P, P['words'], P['dur']))
    if not part: map_credits(P)
    return name


def stills(P, T, folder, k=1.):
    import cv2
    f = C.Film(P, k); O = []
    for t in T: x = f.picture(min(t, P['dur'] - .02)); q = pathlib.Path(folder) / f'still_{t:06.2f}.jpg'; cv2.imencode('.jpg', x, [1, 92])[1].tofile(str(q)); O.append(q)
    f.close(); return O
def strip(P, a, b, every, out, cols=6):
    import cv2
    f = C.Film(P, .25 if P['size'][0] >= P['size'][1] else .3); I = []; t = a
    while t < b - 1e-6 and len(I) < 72: x = f.picture(t); cv2.putText(x, f'{t:.2f}', (6, 18), 0, .5, (0, 0, 0), 3, cv2.LINE_AA); cv2.putText(x, f'{t:.2f}', (6, 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA); I.append(x); t += every
    f.close(); I += [np.zeros_like(I[0])] * (-len(I) % cols); cv2.imencode('.jpg', np.vstack([np.hstack(I[i:i + cols]) for i in range(0, len(I), cols)]), [1, 88])[1].tofile(str(out)); return out


def show(P):
    says = P['words']
    for i, e in enumerate(P['main']):
        txt = ' '.join(w[0] for w in says if e['t0'] - .05 <= w[1] < e['t1'] - .05); what = os.path.basename(e.get('file') or '') if not (e.get('look') or e.get('card') or e.get('page') or e.get('world')) else f"world of {len(e['world']['stations'])} stations" if e.get('world') else f"{'look ' + str(e['look'].get('style')) if e.get('look') else 'card ' + e['card']['style'] if e.get('card') else 'page ' + str(e['page'])}"; print(f"{i + 1:>3} {e['t0']:7.2f}-{e['t1']:7.2f} {e['t1'] - e['t0']:4.1f} s  {e['id'][:14]:14} {('[' + e['join']['kind'] + '] ') if e.get('join') else ''}{what or 'NO PICTURE YET'}  | {txt[:110]}")
        for q in (e.get('world') or {}).get('stations', []): print(f"      > {e['t0'] + q['t0']:7.2f}-{e['t0'] + q['t1']:7.2f} {q['id'][:14]:14} fly {q.get('fly', 'in')}, {len(q['layers'])} layers | {' '.join(w[0] for w in says if e['t0'] + q['t0'] - .05 <= w[1] < e['t0'] + q['t1'] - .05)[:90]}")
        for o in P['over']:
            if e['t0'] <= o['t0'] < e['t1'] and not o.get('caption'): print(f"      + {o['t0']:7.2f}-{o['t1']:7.2f} {o['id'][:14]:14} {'card ' + o['card']['style'] + ': ' + str(o['card'].get('text', ''))[:50] if o.get('card') else os.path.basename(o.get('file') or '')}{' (behind the person)' if o.get('behind') else ''}")


def sound(film, P):
    """The voice and the own sound of clips go to the sound engine. What a person wrote into sound.json stays."""
    import wave; film = pathlib.Path(P['film']); p = film / 'sound.json'; S = json.loads(p.read_text('utf8')) if p.exists() else {'publish': ['youtube', 'facebook'], 'space': .4, 'places': [], 'music': [], 'sounds': []}; S['length'] = rd(P['dur']); V = P.get('voice'); V = {'file': V} if isinstance(V, str) else V; rel = lambda f: os.path.relpath(f, film).replace('\\', '/'); own = [e for e in P['main'] if e.get('voice') and e.get('file')]; media = film / 'media/media.json'; B = json.loads(media.read_text('utf8')) if media.exists() else {}; law = lambda f: {k: v for k, v in dict(licence=B.get(os.path.basename(f), {}).get('licence', ''), credit=B.get(os.path.basename(f), {}).get('author', ''), url=B.get(os.path.basename(f), {}).get('url', ''), proof=B.get(os.path.basename(f), {}).get('proof', '')).items() if v}
    if V: S['voice'] = [{'t': V.get('t', 0), **{k: V[k] for k in ('licence', 'credit', 'url', 'proof', 'db') if k in V}, 'file': rel(place(film, V['file']))}]
    elif own:      # one voice file from all pieces, with joins that cannot be heard
        SR = 48000; X = np.zeros((int(P['dur'] * SR) + SR,), np.float32); n = int(.012 * SR); w = np.sin(np.linspace(0, np.pi / 2, n)) ** 2
        for e in own:
            x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(max(0, e.get('from', 0) - .006)), '-i', e['file'], '-t', str(e['t1'] - e['t0'] + .012), '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32).copy()
            if len(x) > 2 * n: x[:n] *= w; x[-n:] *= w[::-1]; i = max(0, int((e['t0'] - .006) * SR)); X[i:i + len(x)] += x[:len(X) - i]
        with wave.open(str(film / 'voice_cut.wav'), 'wb') as o: o.setnchannels(1); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(X[:int(P['dur'] * SR)], -1, 1) * 32767).astype('<i2').tobytes())
        S['voice'] = [{**law(own[0]['file']), **P.get('voice_rights', {}), 'file': 'voice_cut.wav', 't': 0}]
    K = [c for c in S.get('clips', []) if c.get('by') != 'edit']; N = [c for c in S.get('sounds', []) if c.get('by') != 'edit']
    for e in P['main'] + P['over']:
        s = e.get('sound')
        if isinstance(s, str): N.append(dict(kind=s, t=rd(e['t0']), by='edit', **({'db': e['sound_db']} if 'sound_db' in e else {})))
        elif s and e.get('file') and not e.get('voice'):      # J and L cuts: the sound may come earlier and stay longer than the picture
            q = s if isinstance(s, dict) else {}; a, b = q.get('early', 0), q.get('late', 0); f = e.get('from', 0); a = min(a, f, e['t0']); K.append(dict(file=rel(e['file']), t=rd(e['t0'] - a), start=rd(f - a), dur=rd(e['t1'] - e['t0'] + a + b), bus=q.get('bus', 'place'), db=q.get('db', -4), by='edit', **law(e['file'])))
        if e.get('world'):      # what falls, strikes or is typed in a world can be heard; the camera cannot
            import world; last = -9
            for t, kind, k in world.events(e['world']):
                t += e['t0']; name, db, gap = {'blow': ('impact', -6, .5), 'paper': ('paper', -10, .22), 'keys': ('typewriter', -15, .8), 'flight': ('whoosh', -14, 1.)}[kind]
                if kind == 'flight' and not e['world'].get('flight_sound') or t - last < gap or any(abs(q['t'] - t) < .12 for q in N): continue
                N.append(dict(kind=name, t=rd(t + (.12 if kind == 'blow' else 0)), db=db, by='edit')); last = t
    S['clips'] = K; S['sounds'] = sorted(N, key=lambda e: e['t']); p.write_text(json.dumps(S, indent=1, ensure_ascii=False), 'utf8'); print(f"{p}: {len(S.get('voice', []))} voice, {len(K)} clips, {len(N)} sounds. Now choose places and music in it, then: sound.py {p} --video FILM.mp4")


def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('do', choices=['words', 'rough', 'new', 'show', 'still', 'strip', 'render', 'sound', 'cut', 'like', 'anatomy']); p.add_argument('what'); p.add_argument('more', nargs='?', default=''); p.add_argument('--film', type=pathlib.Path); p.add_argument('--lang', default='en'); p.add_argument('--voice'); p.add_argument('--licence', default='OWN'); p.add_argument('--draft', action='store_true'); p.add_argument('--part', default=''); p.add_argument('--every', type=float, default=.1); p.add_argument('--again', action='store_true'); p.add_argument('--out'); p.add_argument('--jobs', type=int, default=0); a = p.parse_args(); jd = lambda o: json.dumps(o, indent=1, ensure_ascii=False)
    if a.do == 'words':
        L = W.words(a.what, a.lang, a.again); print(f'{len(L)} words. Kept in {pathlib.Path(a.what).stem}.words.json'); [print(f'{s[2]:7.2f}-{s[3]:7.2f}  {s[4]}') for s in W.sentences(L)]; return
    if a.do == 'like':
        import like; q = like.learn(a.what, *((float(v) for v in a.part.split('-')) if a.part else ())); print(like.words_of(q)); o = pathlib.Path(a.out) if a.out else (a.film or pathlib.Path('.')) / 'style.json'; o.write_text(jd(q), 'utf8'); print(f'Written: {o}. Use it with "like": "{o.name}" in edit.json, and cut new pictures about every {q["shot_length"]["middle"]} s.'); return
    if a.do == 'anatomy':
        import anatomy; q = anatomy.study(a.what, *((float(v) for v in a.part.split('-')) if a.part else ())); o = pathlib.Path(a.out or pathlib.Path(a.what).with_suffix('.anatomy.json').name); o.write_text(json.dumps(q), 'utf8'); print(anatomy.words_of(q)); print(f'All numbers: {o}')
        if a.film: print('\nYour film against it:'); [print('  ' + x) for x in anatomy.compare(anatomy.study(a.film), [q])]
        return
    if a.do == 'cut': import matte; print(matte.photo(a.what)); return
    if a.do in ('rough', 'new'):
        film = a.film or pathlib.Path(a.what); film.mkdir(parents=True, exist_ok=True); q = film / 'edit.json'
        if q.exists(): raise SystemExit(f'{q} exists already. Rename it first, so that no work is lost.')
        if a.do == 'rough':
            f = pathlib.Path(a.what); L = W.words(f, a.lang); K, gone = W.rough(f, L); d = W.sound(f); S = W.sentences(L); M = []; near = 0
            for i, (x, y) in enumerate(K):      # a cut inside one picture jumps: so the size of the picture changes at each cut
                near = 1 - near if i else 0; M.append({'file': os.path.relpath(f, film).replace('\\', '/'), 'from': x, 'to': y, 'voice': True, **({'zoom': 1.18, 'at': [.5, .42]} if near else {})})
            q.write_text(jd({'size': [1920, 1080] if C.info(str(f))['w'] >= C.info(str(f))['h'] else [1080, 1920], 'fps': 30, 'grade': 'none', 'captions': False, 'main': M, 'over': []}), 'utf8'); print(f'{len(d) / 16000:.1f} s became {sum(b - a for a, b in K):.1f} s in {len(K)} pieces. Taken out:'); [print(f'  {x:7.2f}-{y:7.2f} {why}: {w}') for x, y, why, w in gone]; print(f'Written: {q}. Listen to every "said again" before you trust it.')
        else:
            if not a.voice: raise SystemExit('--voice FILE is missing')
            v = pathlib.Path(a.voice).resolve(); L = W.words(v, a.lang); S = W.sentences(L); M = [{'id': f's{i + 1}', 'until': rd(S[i + 1][2] - LEAD), 'says': s[4], 'wants': 'what is seen here?'} if i + 1 < len(S) else {'id': f's{i + 1}', 'dur': rd(s[3] - s[2] + 1.5), 'says': s[4], 'wants': 'what is seen here?'} for i, s in enumerate(S)]; q.write_text(jd({'size': [1920, 1080], 'fps': 30, 'voice': {'file': os.path.relpath(v, film.resolve()).replace('\\', '/'), 'licence': a.licence}, 'grade': 'film', 'captions': False, 'main': M, 'over': []}), 'utf8'); print(f'Written: {q} with {len(M)} sentences. Give each one pictures ("file"), split long ones, then: edit.py show {film}')
        return
    film, P = load(a.what)
    if a.do == 'show': P = resolve(film, P, prepare=False); show(P); print(f"{P['dur']:.1f} s"); return
    P = resolve(film, P, prepare=a.do != 'sound', only=[float(x) for x in a.more.split(',')] if a.do == 'still' else None); st = pathlib.Path(P['film']) / '.edit'
    if a.do == 'still': print('\n'.join(map(str, stills(P, [float(x) for x in a.more.split(',')], a.out or st))))
    elif a.do == 'strip': x, y = (float(v) for v in a.more.split('-')); print(strip(P, x, y, a.every, a.out or st / 'strip.jpg'))
    elif a.do == 'sound': sound(film, P)
    else: render(film, P, a.draft, a.part, a.out, a.jobs)


if __name__ == '__main__': main()
