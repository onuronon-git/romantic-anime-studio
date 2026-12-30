"""Drawings from the web and from our own shelf: SVG and transparent PNG that may be in a film that earns money.
Icon collections (Tabler, Phosphor, Game icons, Fluent and Noto emoji, Health icons ...) are loaded once from the npm registry and then searched on this computer. Own drawings stand in media/drawn and are always shown beside the found ones."""
import io, json, pathlib, re, sys, tarfile, urllib.request
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent; DRAWN = HERE / 'drawn'
SETS = {      # name on npm: (what it looks like, licence, author)
    'tabler': ('line', 'MIT', 'Tabler Icons'), 'ph': ('line', 'MIT', 'Phosphor Icons'), 'healthicons': ('solid', 'MIT', 'Health Icons'), 'game-icons': ('solid', 'CC BY 3.0', 'game-icons.net (Lorc, Delapouite and others)'), 'maki': ('solid', 'CC0', 'Mapbox Maki'), 'mdi': ('solid', 'Apache 2.0', 'Material Design Icons'),
    'fluent-emoji-flat': ('color', 'MIT', 'Microsoft Fluent Emoji'), 'flat-color-icons': ('color', 'MIT', 'Icons8 Flat Color Icons'), 'noto': ('color', 'Apache 2.0', 'Google Noto Emoji'), 'circle-flags': ('color', 'MIT', 'Circle Flags')}
SAME = {'car': 'automobile', 'plane': 'airplane', 'moon': 'full moon', 'boat': 'sailboat', 'ship': 'sailboat', 'phone': 'telephone', 'brain': 'brain', 'pc': 'computer', 'astronaut': 'cosmonaut', 'bulb': 'lightbulb', 'atom': 'atom', 'fire': 'flame', 'house': 'home', 'people': 'users', 'person': 'user', 'time': 'clock', 'money': 'coin', 'electricity': 'bolt', 'warning': 'alert'}


def shelf():
    sys.path.insert(0, str(SKILL / 'edit')); import words; return words.MODELS / 'icons'
def collection(k, get):
    p = shelf() / f'{k}.json'
    if not p.exists():
        d = json.loads(get(f'https://registry.npmjs.org/@iconify-json/{k}/latest')); lic = str(d.get('license', '')); want = SETS[k][1].replace(' ', '-').upper()
        if want.split('-')[0] not in lic.upper(): raise ValueError(f'the licence of {k} is now {lic}: read it before use')
        print(f'  loading the drawings of {SETS[k][2]} once ...', flush=True)
        with tarfile.open(fileobj=io.BytesIO(get(d['dist']['tarball'])), mode='r:gz') as t: b = t.extractfile('package/icons.json').read()
        p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
    return json.loads(p.read_text('utf8'))
def svg_of(J, name):
    i = J['icons'].get(name); a = J.get('aliases', {}).get(name)
    if not i and a: i = {**J['icons'].get(a['parent'], {}), **{k: v for k, v in a.items() if k != 'parent'}}
    if not i or 'body' not in i or any(k in (a or {}) for k in ('rotate', 'hFlip', 'vFlip')): return ''
    w, h = i.get('width', J.get('width', 16)), i.get('height', J.get('height', 16)); return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="{i.get("left", 0)} {i.get("top", 0)} {w} {h}">{i["body"]}</svg>'
def near(q, name):
    """How well a name fits the words: every word counts, additions in the name count against it."""
    N = re.split(r'[^a-z0-9]+', name.lower()); s = 0.
    for w in re.findall(r'[a-z0-9]{2,}', q.lower()): s += max([3. if w == n or w + 's' == n or w == n + 's' else 1.2 if len(w) > 3 and (n.startswith(w) or w.startswith(n) and len(n) > 3) else 0 for n in N] + [1.9 if SAME.get(w) and all(x in N for x in SAME[w].split()) else 0])
    return s - min(.6, .12 * (len(N) - 1)) if s else 0.


def icons(q, kind, n, long, get, style=''):
    O, no = [], []
    for k, (look_, lic, who) in SETS.items():
        if style and look_ != style: continue
        try: J = collection(k, get)
        except Exception as e: no.append(f'{who}: {e}'); continue
        names = [x for x in J['icons'] if not J['icons'][x].get('hidden') and not re.search(r'-(thin|light|duotone|off|negative|outline-24px|24px)$|^brand-|-logo', x)] + list(J.get('aliases', {}))
        for s, x in sorted(((near(q, x), x) for x in names), key=lambda v: (-v[0], len(v[1])))[:3]:
            if s < 1: break
            v = svg_of(J, x)
            if v: O.append(dict(source='Icons', id=f'{k}:{x}', title=f"{x.replace('-', ' ')} ({look_})", author=who, licence=lic, url=f'https://icon-sets.iconify.design/{k}/{x}/', svg=v, look=look_, fits=s, w=1600, h=1600, text=q))
    if no and not O: raise ValueError('; '.join(no))
    best = max([e['fits'] for e in O], default=0); return sorted([e for e in O if e['fits'] > .5 * best], key=lambda e: -e['fits'])
def own(q):
    """Drawings we made ourselves, with the words they are found by in media/drawn/drawn.json."""
    p = DRAWN / 'drawn.json'; B = json.loads(p.read_text('utf8')) if p.exists() else {}; O = []
    for f, e in B.items():
        s = max(near(q, f), near(q, ' '.join(e.get('words', []))))
        if s >= 1.2: O.append(dict(source='Own drawing', id=f, title=f"{f} ({e.get('look', 'color')})", author='', licence='OWN', url='', svg=(DRAWN / f'{f}.svg').read_text('utf8'), look=e.get('look', 'color'), fits=s + .3, w=1600, h=1600, text=q))
    return sorted(O, key=lambda e: -e['fits'])


def raster(svg, px=1600, color=''):
    """An SVG as a picture with transparency (blue, green, red, alpha). Drawn by resvg: scripts and links inside the file do nothing."""
    import cv2
    try: import resvg_py
    except ImportError: raise SystemExit('For SVG drawings: python -m pip install resvg-py svgelements')
    s = svg if '<svg' in svg[:4000] else pathlib.Path(svg).read_text('utf8', 'replace'); s = s.replace('currentColor', color or '#ffffff'); m = re.search(r'viewBox\s*=\s*["\']\s*[-\d.eE]+[\s,]+[-\d.eE]+[\s,]+([\d.eE]+)[\s,]+([\d.eE]+)', s); w, h = (float(m[1]), float(m[2])) if m else (1, 1); k = dict(width=int(px)) if w >= h else dict(height=int(px)); b = resvg_py.svg_to_bytes(svg_string=s, **k); return cv2.imdecode(np.frombuffer(bytes(b), np.uint8), cv2.IMREAD_UNCHANGED)
def facts(x):
    """What a drawing is like, measured: how much of it is free ground, how many colours, how rich in detail."""
    import cv2
    a = x[..., 3] if x.shape[2] == 4 else np.full(x.shape[:2], 255, np.uint8); on = a > 128
    if not on.any(): return dict(free=1., colours=0, detail=0., light=0.)
    c = x[..., :3][on]; q, n = np.unique((c // 48).astype(np.int32) @ (1, 8, 64), return_counts=True); g = cv2.Canny(cv2.resize(cv2.cvtColor(x[..., :3], cv2.COLOR_BGR2GRAY) & np.where(on, 255, 0).astype(np.uint8), (256, 256)), 60, 160); return dict(free=round(float(1 - on.mean()), 2), colours=int((n > .01 * n.sum()).sum()), detail=round(float((g > 0).mean()), 3), light=round(float(c.mean() / 255), 2))
def judge(e, x, want='', ground=.1):
    """One number for a drawing in this film: fits the words, fits the style, stands free, can be seen on the ground of the film (light 0..1), is sharp enough. Taste is not measured: look at the sheet."""
    f = facts(x); look_ = 'color' if f['colours'] > 2 else e.get('look') if e.get('look') in ('line', 'solid') else 'solid'; s = 40 * min(1, max(0, e.get('fits', near(e.get('text', ''), e['title']))) / 3) + (25 if not want or look_ == want else 5) + (15 if .08 < f['free'] < .97 else 0) + (10 if look_ != 'color' or abs(f['light'] - ground) > .18 else 2) + 10 * min(1, min(e.get('h') or 640, e.get('w') or 640) / 1000); return round(s), {**f, 'look': look_}
