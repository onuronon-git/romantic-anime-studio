"""geo.py: the data of the maps. Loaded once from free sources and kept beside the models (ONURONON_MODELS/geo).
Coasts, borders, rivers, lakes, towns: Natural Earth (public domain). Height of land and sea: Terrain Tiles on AWS (credit needed). Old borders: historical-basemaps by A. Ourednik (GPL-3.0, approximate: compare with a second source)."""
import threading, concurrent.futures as cf, json, math, os, urllib.request
import cv2, numpy as np
import words as W

HOME = W.MODELS / 'geo'; NE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_{}.geojson'; OLD = 'https://raw.githubusercontent.com/aourednik/historical-basemaps/master/'; TILE = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{}/{}/{}.png'
CREDIT = {'land': dict(title='Natural Earth map data', licence='Public domain', url='https://www.naturalearthdata.com'), 'relief': dict(title='Terrain Tiles on AWS (Mapzen; ETOPO1 and GMTED2010: NOAA and USGS; SRTM: NASA; EU-DEM: Copernicus and others)', licence='Attribution', url='https://github.com/tilezen/joerd/blob/master/docs/attribution.md'), 'old': dict(title='historical-basemaps, A. Ourednik and contributors', licence='GPL-3.0 data', url='https://github.com/aourednik/historical-basemaps')}


def get(url, f):
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True); t = f.with_name(f'{f.name}.{os.getpid()}_{threading.get_ident()}.part'); q = urllib.request.Request(url, headers={'User-Agent': 'film-tool'})
        for n in range(4):
            try:
                with urllib.request.urlopen(q, timeout=60) as r: t.write_bytes(r.read())
                break
            except OSError as e:
                if n == 3: raise SystemExit(f'Map data could not be loaded: {url} ({e})')
        try: os.replace(t, f)
        except OSError:      # another process was faster and is reading the same file (Windows)
            if not f.exists(): raise
            t.unlink(missing_ok=True)
    return f


def dense(P, step=1.5):
    """Long straight edges get points between, so that they bend with the globe."""
    d = np.abs(np.diff(P, axis=0)).max(1); n = np.maximum(1, np.ceil(d / step).astype(int))
    if n.max(initial=1) == 1: return P
    i = np.repeat(np.arange(len(n)), n); f = (np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)) / np.repeat(n, n); return np.vstack([P[i] + (P[i + 1] - P[i]) * f[:, None], P[-1:]])


class Shapes:
    """Many lines or rings in one array. P: unit vectors, L: longitude and latitude, a, b: where each begins and ends, who: to which thing it belongs."""
    def __init__(s, R, who, names):
        R = [np.asarray(r, np.float64)[:, :2] for r in R]; keep = [i for i, r in enumerate(R) if len(r) > 1]; R = [dense(R[i]) for i in keep]; s.who = np.array([who[i] for i in keep], int); s.names = names; n = np.array([len(r) for r in R], int); s.b = np.cumsum(n); s.a = s.b - n; s.L = np.radians(np.vstack(R) if R else np.zeros((0, 2))).astype(np.float32); lo, la = s.L.T; c = np.cos(la); s.P = np.stack([c * np.cos(lo), c * np.sin(lo), np.sin(la)], 1); m = np.add.reduceat(s.P, s.a) if len(s.a) else np.zeros((0, 3)); m = m / np.maximum(1e-6, np.linalg.norm(m, axis=1))[:, None]; s.mid = m; d = np.einsum('ij,ij->i', s.P, np.repeat(m, n, 0)); s.far = np.arccos(np.clip(np.minimum.reduceat(d, s.a) if len(s.a) else d, -1, 1))


def rings(g):
    t, c = g['type'], g['coordinates']; return [] if not c else c if t == 'Polygon' else [r for p in c for r in p] if t == 'MultiPolygon' else [c] if t == 'LineString' else c if t == 'MultiLineString' else []
_have = {}
def shapes(name):
    """Natural Earth by its name (50m_land), or a year of the old borders ("old_1492")."""
    if name in _have: return _have[name]
    f = get(OLD + f"geojson/world_{name[4:].replace('-', 'bc')}.geojson" if name.startswith('old_') else NE.format(name), HOME / f'{name}.json'); z = HOME / f'{name}_2.npz'
    if not z.exists():
        F = json.loads(f.read_text('utf8'))['features']; R, who, names = [], [], []
        for q in F:
            if not q.get('geometry'): continue
            p = {k.lower(): v for k, v in q['properties'].items()}; r = rings(q['geometry'])
            if not r: continue
            R += r; who += [len(names)] * len(r); names.append(dict(name=p.get('name') or '', long=p.get('name_long') or p.get('admin') or p.get('subjecto') or '', iso=p.get('adm0_a3') or p.get('iso_a3') or '', rank=p.get('scalerank', 0) or 0, x=p.get('label_x'), y=p.get('label_y'), hue=p.get('mapcolor7') or (sum(map(ord, p.get('subjecto') or p.get('name') or '')) % 7 + 1), sure=p.get('borderprecision') or 3, part=p.get('continent') or p.get('partof') or ''))
        n = [len(r) for r in R]; t = z.with_name(f'{z.stem}_{os.getpid()}.npz'); np.savez_compressed(t, P=np.vstack([np.asarray(r, np.float64)[:, :2] for r in R]).astype(np.float32), n=n, who=who, names=json.dumps(names)); os.replace(t, z)
    d = np.load(z); b = np.cumsum(d['n']); P = d['P']; _have[name] = Shapes([P[y - x:y] for x, y in zip(d['n'], b)], list(d['who']), json.loads(str(d['names']))); return _have[name]


def years(): return [q['year'] for q in json.loads(get(OLD + 'index.json', HOME / 'old_index.json').read_text('utf8'))['years']] if isinstance(json.loads((HOME / 'old_index.json').read_text('utf8')) if (HOME / 'old_index.json').exists() else json.loads(get(OLD + 'index.json', HOME / 'old_index.json').read_text('utf8')), dict) else [q['year'] for q in json.loads((HOME / 'old_index.json').read_text('utf8'))]
def old(year):
    """The nearest year not later than the asked one."""
    Y = sorted(years()); y = max([v for v in Y if v <= year], default=Y[0]); return y, f'old_{y}'


def towns():
    if 'towns' not in _have:
        f = get(NE.format('10m_populated_places_simple'), HOME / '10m_populated_places_simple.json'); _have['towns'] = sorted(((q['properties'].get('nameascii') or q['properties']['name'], q['properties']['name'], q['properties']['adm0name'], *q['geometry']['coordinates'][:2], q['properties'].get('pop_max') or 0) for q in json.loads(f.read_text('utf8'))['features']), key=lambda q: -q[5])
    return _have['towns']
low = lambda s: ''.join(c for c in str(s).lower() if c.isalnum())
def find(name, year=None):
    """[longitude, latitude, extent in degrees] of a town, a country, an old realm, or a point [lon, lat]."""
    if isinstance(name, (list, tuple)): return [float(name[0]), float(name[1]), 0.]
    n, _, land = str(name).partition(','); k = low(n)
    for S in ([shapes(old(year)[1])] if year is not None else []) + [shapes('50m_admin_0_countries')]:
        for i, q in enumerate(S.names):
            if not land and k and k in (low(q['name']), low(q['long']), low(q['iso'])):
                J = [j for j in range(len(S.a)) if S.who[j] == i]; big = max(J, key=lambda j: S.far[j]); near = [j for j in J if np.degrees(np.arccos(np.clip(S.mid[j] @ S.mid[big], -1, 1))) < 1.8 * np.degrees(S.far[big]) + 3]; V = np.vstack([S.P[S.a[j]:S.b[j]] for j in near]); m = S.mid[big]; m = [q['x'], q['y']] if q.get('x') is not None else [math.degrees(math.atan2(m[1], m[0])), math.degrees(math.asin(m[2]))]; lo, la = map(math.radians, m); u = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)]); return [*m, float(2 * np.degrees(np.arccos(np.clip((V @ u).min(), -1, 1))))]
    for a, b, c, x, y, _ in towns():
        if k in (low(a), low(b)) and (not land or low(land) in low(c)): return [x, y, 0.]
    raise SystemExit(f'No place "{name}" on the map. Give its point: [longitude, latitude], or "Town, Country"' + (f'. Realms of {old(year)[0]}: ' + ', '.join(sorted({q["name"] for q in shapes(old(year)[1]).names if q["name"]}))[:900] if year is not None else ''))


def tile(z, x, y): return get(TILE.format(z, x % 2 ** z, y), HOME / 'height' / str(z) / f'{x % 2 ** z}_{y}.png')
def height(z, x0, y0, x1, y1):
    """Metres above the sea for tiles x0..x1, y0..y1 of level z (Mercator)."""
    J = [(x, y) for y in range(y0, y1) for x in range(x0, x1)]
    U = list({(x % 2 ** z, y) for x, y in J})      # round the whole world a tile stands twice: load it once
    with cf.ThreadPoolExecutor(16) as X: T = dict(zip(U, X.map(lambda q: tile(z, *q), U)))
    F = [T[x % 2 ** z, y] for x, y in J]
    H = np.zeros(((y1 - y0) * 256, (x1 - x0) * 256), np.float32)
    for (x, y), f in zip(J, F): t = cv2.imdecode(np.fromfile(str(f), np.uint8), 1).astype(np.float32); H[(y - y0) * 256:(y - y0 + 1) * 256, (x - x0) * 256:(x - x0 + 1) * 256] = t[..., 2] * 256 + t[..., 1] + t[..., 0] / 256 - 32768
    return H
