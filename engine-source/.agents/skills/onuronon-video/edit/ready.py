"""ready.py: ready stations of a world. {"ready": "quote", "on": "word", "text": ..., "who": ...} becomes a full station with layers in depth. What stands in the list wins: "ground", "fly", "layers" (extra ones, on top).
Every part may be a plain value or {"text"/"file": ..., "on": "word"} with any layer setting. Sides and movements change from station to station, so that two of one kind do not look alike. Manual: references/world.md"""
GROUNDS = ['paper', 'dark', 'white', 'navy', 'parchment', 'black']
LIGHT = ('paper', 'white', 'parchment')


def part(v, **k):
    """A value with its usual settings; what the person wrote wins."""
    if v is None: return []
    v = dict(v) if isinstance(v, dict) else {'file' if 'file' in k else 'text': v}; o = {**k, **v}
    if o.get('text') is not None and 'file' in o and 'text' in k: o.pop('file')
    if 'on' in v: o.pop('t', None)
    return [o]
def many(v): return v if isinstance(v, list) else [v] if v is not None else []
def lines(t, n):
    """Text in lines of about n letters, without a lonely last word."""
    W = str(t).split(); O = ['']; k = max(1, round(len(str(t)) / n)); n = max(len(str(t)) / k * 1.06, max(map(len, W), default=1))
    for w in W:
        if O[-1] and len(O[-1]) + len(w) + 1 > n + 2: O.append(w)
        else: O[-1] = (O[-1] + ' ' + w).strip()
    return '\n'.join(O)

def wrapped(v, n): return lines(v, n) if isinstance(v, str) else {**v, 'text': lines(v['text'], n)} if isinstance(v, dict) and '\n' not in v.get('text', '') else v


def title(q, s, ac, lt):      # one giant word on an ink blot, small words above and below
    t = q.get('title', ''); n = max(map(len, (t['text'] if isinstance(t, dict) else t).split('\n')), default=1); z = min(.5, 1.45 / max(3, n)); z = z if z > .15 else .15
    return [dict(thing='ink' if lt else 'marks', at=[.5, .5], w=.85, z=.9, opacity=.9 if lt else .35, **{'in': 'ink' if lt else 'cut'}, dur=1.1)] + part(q.get('photo'), file=None, at=[.5, .5], w=1.25, z=1.6, opacity=.28, frame='feather', **{'in': 'cut'}) + part(q.get('title'), at=[.5, .47], size=z, font='wide', color='white' if lt else ac, z=.2, **{'in': 'flip'}, worn=.35, t=.15) + part(q.get('small'), at=[.5, .47 - z * .78], size=.05, font='type', z=-.05, t=.5, color='white' if lt else None, **{'in': 'type'}) + part(wrapped(q.get('text'), 24), at=[.5, .5 + z * .85], size=.052, font='bold', z=-.1, t=.8, color='white' if lt else None, **{'in': 'rise'})
def chapter(q, s, ac, lt):      # number and name of a part of the film
    return part(str(q.get('number', '')), at=[.5 - .2 * s, .5], size=.9, font='tall', color=ac, z=.8, opacity=.9, **{'in': 'focus'}, worn=.3) + [dict(draw='line', at=[.5, .63], w=.34, z=-.05, t=.5)] + part(q.get('title'), at=[.5, .5], size=.13, font='bold', z=0, t=.25, **{'in': 'track'}) + part(q.get('text'), at=[.5, .71], size=.05, font='type', z=-.05, t=.7, **{'in': 'type'})
def portrait(q, s, ac, lt):      # who is it: cut-out person, name, years, one line
    x = .5 + .21 * s; y = .5 - .23 * s; L = [dict(thing='ink' if lt else 'splash', at=[x, .5], w=.6, z=.7, opacity=.55, **{'in': 'ink'}, dur=1.)]
    L += part(q.get('back'), file=None, at=[.5, .5], w=1.25, z=1.8, opacity=.25, frame='feather', **{'in': 'cut'}) + part(q.get('photo'), file=None, cut=True, h=1.02, at=[x, .56], z=0, **{'in': 'fade'}) + part(q.get('small'), at=[y, .27], size=.046, font='type', z=-.05, t=.6, **{'in': 'type'}) + part(wrapped(q.get('name'), 8), at=[y, .44], size=.13, font='wide', z=-.08, t=.2, **{'in': 'rise'}) + part(q.get('years'), at=[y, .69], size=.075, font='tall', color=ac, z=-.05, t=.5, **{'in': 'slam'})
    return L + part(wrapped(q.get('text'), 24), at=[y, .84], size=.05, font='sans', z=-.05, t=.9, **{'in': 'wipe'})
def quote(q, s, ac, lt):      # a sentence that somebody said
    t = q.get('text', ''); w = t if isinstance(t, str) else t['text']; n = 22 if len(w) < 90 else 30; ph = q.get('photo'); x = .5 - (.17 * s if ph else 0)
    return part(ph, file=None, cut=True, h=.98, at=[.5 + .29 * s, .56], z=.35, opacity=.95, **{'in': 'fade'}) + [dict(text='\u201c', at=[x - .28 if not ph or s > 0 else x - .2, .2], size=.42, font='serif', color=ac, z=.25, opacity=.9, **{'in': 'pop'})] + part(t if isinstance(t, dict) else lines(t, n), at=[x, .48], size=.088 if len(w) < 90 else .066, font='italic', z=0, t=.2, **{'in': 'focus'}, **({'w': .6} if ph else {})) + part(q.get('who'), at=[x, .82], size=.048, font='type', z=-.05, t=1., plate=ac, color='white', **{'in': 'wipe'})
def collage(q, s, ac, lt):      # two to five photos that fall on a table
    P = many(q.get('photos')); n = len(P); A = {1: [(.5, .48, .5)], 2: [(.3, .44, .4), (.68, .55, .42)], 3: [(.24, .4, .34), (.56, .54, .4), (.83, .38, .27)], 4: [(.2, .36, .3), (.5, .5, .36), (.8, .37, .3), (.77, .74, .24)], 5: [(.18, .35, .28), (.44, .5, .34), (.74, .35, .3), (.82, .74, .25), (.2, .75, .24)]}[min(5, max(1, n))]; L = [dict(thing='notes', at=[.5, .5], w=1.1, z=1.4, opacity=.16, **{'in': 'cut'})]
    for i, (v, (x, y, w)) in enumerate(zip(P, A)): L += part(v, file=None, at=[x if s > 0 else 1 - x, y], w=w, z=.45 - .22 * i, rot=[-5, 3, 6, -4, 5][i] * s, frame=['polaroid', 'torn', 'border'][i % 3], shape=[1.2, 1.4, 1.][i % 3], t=.1 + .55 * i, **{'in': 'drop'})
    return L + part(q.get('title'), at=[.5, .87], size=.1, font='wide', z=-.2, t=.4, plate=ac, color='white', **{'in': 'wipe'}) + part(q.get('text'), at=[.5, .12], size=.05, font='type', z=-.15, t=.9, shade=1, **{'in': 'type'})
def evidence(q, s, ac, lt):      # a document or photo, one place on it is marked
    x = .5 - .12 * s if q.get('text') else .5; m = q.get('mark', [.5, .5]); w = .62; L = part(q.get('photo'), file=None, name='sheet', at=[x, .5], w=w, frame='torn', z=.15, rot=-2 * s, tilt=[8, 0], **{'in': 'drop'})
    k = {'on': q['mark_on']} if q.get('mark_on') else {'t': 1.}; L += [dict(draw='circle', w=q.get('mark_w', .17), follow=dict(layer='sheet', at=m), z=-.03, **k)] if q.get('mark') else []
    return L + part(q.get('small'), at=[.5 + .33 * s, .22], size=.045, font='type', z=-.1, t=.5, **{'in': 'type'}) + part(wrapped(q.get('text'), 8), at=[.5 + .345 * s, .55], size=.08, font='wide', z=-.12, t=1.2, **{'in': 'rise'})
def number(q, s, ac, lt):      # one number that counts up
    v = q.get('value', 0); c = {k: q[k] for k in ('prefix', 'suffix', 'digits', 'comma') if k in q}; c.setdefault('comma', True); return part(q.get('photo'), file=None, at=[.5, .5], w=1.25, z=1.6, opacity=.3, frame='feather', **{'in': 'cut'}) + [dict(count=[q.get('start', 0), v], at=[.5, .45], size=q.get('size', .42), font='wide', color=ac, z=.05, dur=1.4, **c), dict(draw='line', at=[.5, .69], w=.4, z=-.03, t=.5)] + part(wrapped(q.get('text'), 28), at=[.5, .79], size=.066, font='bold', z=-.06, t=.5, **{'in': 'rise'}) + part(q.get('small'), at=[.5, .16], size=.046, font='type', z=-.05, t=.2, **{'in': 'type'})
def compare(q, s, ac, lt):      # two things side by side
    a, b = many(q.get('photos'))[:2] if len(many(q.get('photos'))) > 1 else (None, None); n = many(q.get('names')) + [None, None]; v = many(q.get('values')) + [None, None]; L = []
    for i, (p, x) in enumerate(((a, .27), (b, .73))): L += part(p, file=None, at=[x, .42], w=.38, shape=1.25, frame='border', z=.1, rot=-1.5 + 3 * i, t=.05 + .5 * i, **{'in': 'from-left' if not i else 'from-right'}) + part(n[i], at=[x, .8 if p else .6], size=.07, font='wide', z=-.08, t=.4 + .5 * i, **{'in': 'rise'}) + part(v[i], at=[x, .905 if p else .4], size=.062 if p else .24, font='tall' if p else 'wide', color=ac, z=-.08, t=.6 + .5 * i, **{'in': 'slam'})
    return L + [dict(draw='line', at=[.5, .47], w=.5, rot=90, z=.05, t=.3)] + part(q.get('title', 'or'), at=[.5, .47], size=.075, font='italic', z=-.12, t=.7, plate=ac, color='white', **{'in': 'pop'})
def steps(q, s, ac, lt):      # three to five things, one after the other, each on its word
    P = many(q.get('items')); n = max(1, len(P)); L = part(q.get('title'), at=[.5, .14], size=.07, font='bold', z=0, t=.1, **{'in': 'track'})
    for i, v in enumerate(P):
        v = dict(v) if isinstance(v, dict) else {'text': v}; x = .5 + (i - (n - 1) / 2) * .84 / n; w = {'on': v.pop('on')} if 'on' in v else {'t': .4 + .7 * i}; f = v.pop('file', None); g = v.pop('text', '')
        if f: L.append(dict(file=f, at=[x, .46], h=.36, z=.08 * (i % 2), frame=v.pop('frame', 'none'), shadow=0, **{'in': 'pop'}, **w))
        else: L.append(dict(text=str(i + 1), at=[x, .44], size=.34, font='tall', color=ac, z=.1, **{'in': 'slam'}, **w))
        L.append(dict(text=lines(g, max(7, int(30 / n))), at=[x, .77], size=.06 if n < 4 else .048, font='bold', z=-.05, **{'in': 'rise'}, **w, w=.78 / n))
    return L
def place_(q, s, ac, lt):      # the full picture is a map
    m = dict(q.get('map') or {}); m.setdefault('style', 'paper' if lt else 'dark'); return [dict(map=m, name='map', at=[.5, .5], full=True, z=0, **{'in': 'cut'})] + part(q.get('title'), at=[.5 - .28 * s, .16], size=.085, font='wide', z=-.12, t=.4, plate=ac, color='white', **{'in': 'wipe'}) + part(q.get('text'), at=[.5 - .28 * s, .27], size=.046, font='type', z=-.12, t=.8, shade=1, **{'in': 'type'})
def sheet(q, s, ac, lt):      # a map or document lies on the table
    m = dict(q.get('map') or {}); m.setdefault('style', 'paper'); return [dict(map=m, name='map', at=[.5, .5], w=.92, frame='torn', tilt=[14, 0], z=.05, **{'in': 'drop'})] + part(q.get('title'), at=[.5 - .25 * s, .13], size=.085, font='wide', z=-.15, t=.4, plate=ac, color='white', **{'in': 'wipe'})
def chart(q, s, ac, lt):      # a living chart with air around it
    c = dict(q.get('chart') or {}); c.setdefault('look', 'archive' if lt else 'dark'); c.setdefault('title', q.get('title')) if q.get('title') else None; return part(q.get('photo'), file=None, at=[.5, .5], w=1.25, z=1.6, opacity=.22, frame='feather', **{'in': 'cut'}) + [dict(chart=c, name='chart', at=[.5, .5], w=.84, z=0, **{'in': 'cut'})]
def film(q, s, ac, lt):      # a clip fills the picture, a few words stand on it
    return part(q.get('clip'), file=None, name='clip', at=[.5, .5], full=True, z=0, **{'in': 'cut'}) + part(wrapped(q.get('title'), 14), at=[.5 - .2 * s, .72], size=.11, font='wide', z=-.15, t=.3, shade=1, color='white', **{'in': 'rise'}) + part(q.get('small'), at=[.5 - .2 * s, .53], size=.046, font='type', z=-.12, t=.6, plate=ac, color='white', **{'in': 'wipe'})
READY = dict(title=(title, ['title', 'small', 'text', 'photo']), chapter=(chapter, ['number', 'title', 'text']), portrait=(portrait, ['photo', 'name', 'years', 'small', 'text', 'back']), quote=(quote, ['text', 'who', 'photo']), collage=(collage, ['photos', 'title', 'text']), evidence=(evidence, ['photo', 'mark', 'mark_on', 'mark_w', 'small', 'text']), number=(number, ['value', 'start', 'prefix', 'suffix', 'digits', 'comma', 'size', 'text', 'small', 'photo']), compare=(compare, ['photos', 'names', 'values', 'title']), steps=(steps, ['items', 'title']), map=(place_, ['map', 'title', 'text']), sheet=(sheet, ['map', 'title']), chart=(chart, ['chart', 'title', 'photo']), film=(film, ['clip', 'title', 'small']))
FLY = ['in', 'right', 'up', 'left', 'out', 'diagonal', 'down', 'in']


def expand(S, world):
    """All ready stations of a list become full ones."""
    O = []; was = None
    for i, q in enumerate(S):
        k = q.get('ready')
        if not k: O.append(q); was = q.get('ground', was); continue
        if k not in READY: raise SystemExit(f'No ready station "{k}". There are: ' + '; '.join(f'{n} ({", ".join(v[1])})' for n, v in READY.items()))
        f, keys = READY[k]; odd = [x for x in q if x not in keys and x not in ('ready', 'on', 't', 'id', 'fly', 'spin', 'slow', 'ground', 'light', 'ink', 'accent', 'tone', 'look', 'drift', 'orbit', 'air', 'vignette', 'roll', 'hand', 'layers', 'side', 'on_beat')]
        if odd: raise SystemExit(f'Ready station "{k}" does not know {odd}. It knows: ' + ', '.join(keys))
        g = q.get('ground') or next(x for x in GROUNDS[i % 6:] + GROUNDS if x != was and not (k in ('film', 'map') and x in LIGHT)); lt = g in LIGHT; s = q.get('side', 1 if i % 2 == 0 else -1); ac = q.get('accent', world.get('accent', '#d8321f')); n = {x: v for x, v in q.items() if x not in keys and x not in ('ready', 'side')}; n.setdefault('ground', g); n.setdefault('ink', '#1b1917' if lt else '#f3efe8')
        if i: n.setdefault('fly', FLY[(i + len(k)) % 8])
        n['layers'] = [{a: b for a, b in l.items() if b is not None} for l in f({x: q.get(x) for x in keys if x in q}, s, ac, lt)] + list(q.get('layers', [])); was = g; O.append(n)
    return O
