"""Makes a drawing file ready for Manim: styles become plain attributes, used parts are copied in, typed letters become outlines,
every colour run (gradient) is remembered with its true place. What cannot be drawn is named in `missing`."""
import copy
import functools
import hashlib
import math
import re
import tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np
from manim import ManimColor

SHAPES = {'path', 'rect', 'circle', 'ellipse', 'polygon', 'polyline', 'line'}
HANDED = ('fill', 'stroke', 'stroke-width', 'fill-opacity', 'stroke-opacity', 'fill-rule', 'stroke-linecap', 'stroke-linejoin', 'font-family', 'font-size', 'font-weight', 'font-style', 'text-anchor', 'letter-spacing', 'color', 'visibility', 'dominant-baseline')
BOOK, PLAIN, FIXED = ('Latin Modern Roman', 'Times New Roman', 'Liberation Serif'), ('Helvetica', 'Arial', 'Liberation Sans', 'Noto Sans', 'DejaVu Sans'), ('Consolas', 'Courier New', 'Liberation Mono', 'DejaVu Sans Mono', 'Noto Sans Mono')
GENERIC = {'serif': BOOK, 'times': BOOK, 'times new roman': BOOK, 'georgia': ('Georgia', *BOOK), 'sans-serif': PLAIN, 'sans': PLAIN, 'arial': ('Arial', *PLAIN), 'helvetica': PLAIN, 'system-ui': PLAIN, 'monospace': FIXED, 'courier': FIXED, 'courier new': ('Courier New', *FIXED)}


def bare(q):
    return q.split('}')[-1]


def number(v, whole=1., base=0., em=16.):
    """A length: 12, 12px, 1.5em, 30%."""
    if v is None:
        return base
    m = re.match(r'\s*([-+.\deE]*[\d.])\s*([a-z%]*)', str(v))
    if not m:
        return base
    return float(m[1]) * {'%': whole / 100, 'em': em, 'pt': 4 / 3, 'pc': 16., 'mm': 96 / 25.4, 'cm': 96 / 2.54, 'in': 96.}.get(m[2], 1.)


def matrix(text):
    """transform="..." as a 3 x 3 matrix."""
    M = np.eye(3)
    for name, v in re.findall(r'(\w+)\s*\(([^)]*)\)', text or ''):
        q = [float(x) for x in re.findall(r'[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?', v)]
        A = np.eye(3)
        if name == 'matrix':
            A[0], A[1] = (q[0], q[2], q[4]), (q[1], q[3], q[5])
        elif name == 'translate':
            A[0, 2], A[1, 2] = q[0], q[1] if len(q) > 1 else 0.
        elif name == 'scale':
            A[0, 0], A[1, 1] = q[0], q[-1]
        elif name == 'rotate':
            c, s = math.cos(math.radians(q[0])), math.sin(math.radians(q[0]))
            A[:2, :2] = (c, -s), (s, c)
            if len(q) > 2:
                p = np.array(q[1:3])
                A[:2, 2] = p - A[:2, :2] @ p
        elif name in ('skewX', 'skewY'):
            A[(0, 1) if name == 'skewX' else (1, 0)] = math.tan(math.radians(q[0]))
        M = M @ A
    return M


def written(M):
    return 'matrix({:.9g} {:.9g} {:.9g} {:.9g} {:.9g} {:.9g})'.format(M[0, 0], M[1, 0], M[0, 1], M[1, 1], M[0, 2], M[1, 2])


def styles(root):
    """The rules of <style>: [(what, {name: value})]."""
    out = []
    for q in root.iter():
        if bare(q.tag) == 'style' and q.text:
            t = re.sub(r'/\*.*?\*/', '', q.text, flags=re.S)
            for who, body in re.findall(r'([^{}@]+)\{([^{}]*)\}', t):
                d = {a.strip(): b.replace('!important', '').strip() for a, b in re.findall(r'([\w-]+)\s*:\s*([^;]+)', body)}
                out += [(w.strip(), d) for w in who.split(',')]
    return sorted(out, key=lambda r: (r[0].count('#'), r[0].count('.')))


def look(q, rules):
    """All settings of one element, the strongest last: attributes, rules, style=\"\"."""
    a = {k: v for k, v in q.attrib.items() if '}' not in k}
    names, tag = set((a.get('class') or '').split()), bare(q.tag)
    for who, d in rules:
        w = who.split()[-1] if who else ''
        m = re.match(r'^([\w*-]*)((?:[.#][\w-]+)*)$', w)
        if not m or m[1] not in ('', '*', tag):
            continue
        p = re.findall(r'([.#])([\w-]+)', m[2])
        if (p or m[1]) and all(n in names if c == '.' else n == a.get('id') for c, n in p):
            a.update(d)
    a.update({k.strip(): v.replace('!important', '').strip() for k, v in re.findall(r'([\w-]+)\s*:\s*([^;]+)', a.pop('style', ''))})
    return a


# ---- colour runs
class Run:
    """One colour run on one shape. kind, coordinates and the stops are those of the file; to: from the file's coordinates into those of the run."""

    def __init__(s, kind, geo, stops, spread, to):
        s.kind, s.geo, s.stops, s.spread, s.to = kind, geo, stops, spread, to

    def __deepcopy__(s, memo):
        return s

    def where(s, xy):
        """How far along the run (0 to 1) lie these points of the file?"""
        q = np.asarray(xy, float) @ s.to[:2, :2].T + s.to[:2, 2]
        if s.kind == 'linear':
            a, b = np.array(s.geo[:2]), np.array(s.geo[2:4])
            t = (q - a) @ (b - a) / max((b - a) @ (b - a), 1e-12)
        else:
            c, r, f, r0 = np.array(s.geo[:2]), max(s.geo[2], 1e-9), np.array(s.geo[3:5]), s.geo[5]
            d, e, dr = q - f, c - f, r - r0                             # circles that grow from the focus to the rim
            A = max(1e-12, dr * dr - e @ e)
            B, C = d @ e + r0 * dr, (d * d).sum(-1) - r0 * r0
            t = (-B + np.sqrt(np.maximum(B * B + A * C, 0))) / A
            t = np.where(np.isfinite(t), t, 1.)
        return t if s.spread == 'pad' else t % 1. if s.spread == 'repeat' else 1 - np.abs(t % 2. - 1)

    def colour(s, xy):
        """Red, green, blue, opacity (0 to 1) at points of the file."""
        t = np.clip(s.where(xy), 0, 1)
        x = np.array([q[0] for q in s.stops])
        return np.stack([np.interp(t, x, [q[1][k] for q in s.stops]) for k in range(4)], -1)

    def picture(s, lo, hi, n=384):
        """The run as a small picture over a box of the file, bottom line first."""
        w = np.maximum(np.asarray(hi, float) - lo, 1e-9)
        nx, ny = (n, n) if s.kind == 'radial' or s.spread != 'pad' else (512, 512)
        g = (np.arange(nx) + .5) / nx, (np.arange(ny) + .5) / ny
        X_, Y_ = np.meshgrid(*g)
        return np.rint(s.colour(np.stack([lo[0] + X_ * w[0], lo[1] + Y_ * w[1]], -1)) * 255).astype(np.uint8)


class Laid:
    """A colour run that lies on one Manim shape and follows it when it moves, turns, grows or bends evenly."""

    def __init__(s, run, xy, own):
        lo, hi = xy.min(0), xy.max(0)
        pad = (hi - lo) * .02 + 1e-6
        s.run, s.lo, s.hi = run, lo - pad, hi + pad
        s.uv = (own - s.lo) / (s.hi - s.lo)
        s.img = run.picture(s.lo, s.hi)
        s.key = hashlib.md5(s.img.tobytes()).hexdigest()
        s.mid = run.colour(xy.mean(0)[None])[0]

    def __deepcopy__(s, memo):
        return s

    def fit(s, points):
        """From points in space to the picture of the run."""
        if len(points) != len(s.uv):
            return None
        Q = np.hstack([points, np.ones((len(points), 1))])
        return np.linalg.lstsq(Q, s.uv, rcond=1e-7)[0]


def stops_of(g, byid, rules):
    q, seen = g, set()
    while q is not None and id(q) not in seen:
        seen.add(id(q))
        S = [e for e in q if bare(e.tag) == 'stop']
        if S:
            out, last = [], 0.
            for e in S:
                a = look(e, rules)
                last = max(last, min(1., number(a.get('offset'), 1.)))
                c, o = paint(a.get('stop-color', '#000000'), a.get('color'))
                out.append((last, (*c, o * number(a.get('stop-opacity'), 1., 1.))))
            return out
        q = byid.get(link(q))
    return []


def link(q):
    return next((v[1:] for k, v in q.attrib.items() if bare(k) == 'href' and v.startswith('#')), None)


NAMES = dict(orange='#FFA500', gold='#FFD700', navy='#000080', teal='#008080', silver='#C0C0C0', gray='#808080', grey='#808080', brown='#A52A2A', cyan='#00FFFF', magenta='#FF00FF', lime='#00FF00', purple='#800080', pink='#FFC0CB', skyblue='#87CEEB', green='#008000', red='#FF0000', blue='#0000FF', yellow='#FFFF00', maroon='#800000')


@functools.lru_cache(None)
def paint(text, now=None):
    """A colour of the file as ((r, g, b), opacity)."""
    t = (text or 'black').strip().lower()
    if t == 'currentcolor':
        t = (now or 'black').strip().lower()
    if t == 'transparent':
        return (0., 0., 0.), 0.
    m = re.match(r'rgba?\(([^)]*)\)', t)
    if m:
        q = re.findall(r'([\d.]+)(%?)', m[1])
        v = [float(a) / (100 if p else 255) for a, p in q[:3]]
        return tuple(v), (float(q[3][0]) / (100 if q[3][1] else 1) if len(q) > 3 else 1.)
    if t in NAMES:
        t = NAMES[t]
    if re.match(r'^#[0-9a-f]{3,4}$', t):
        t = '#' + ''.join(c * 2 for c in t[1:])
    if re.match(r'^#[0-9a-f]{6}([0-9a-f]{2})?$', t):
        v = [int(t[i:i + 2], 16) / 255 for i in range(1, len(t), 2)]
        return tuple(v[:3]), (v[3] if len(v) > 3 else 1.)
    try:
        import svgelements
        c = svgelements.Color(t)
        return (c.red / 255, c.green / 255, c.blue / 255), 1.
    except Exception:
        return (0., 0., 0.), 1.


# ---- letters
@functools.lru_cache(4096)
def outlines(text, family, bold, slant):
    """The letters as outlines for a type size of 1: [(x, path)], and how wide the text is."""
    import manimpango
    from .drawing import book_font
    book_font()
    have = {q.lower(): q for q in manimpango.list_fonts()}
    want = [f.strip().strip('\'"') for f in (family or 'serif').split(',')]
    font = next((have[q.lower()] for f in [*want, 'serif'] for q in GENERIC.get(f.lower(), (f,)) if q.lower() in have), '')
    full = text + '.'                                                    # the point tells where the last letter ends
    p = Path(tempfile.mkdtemp(prefix='onuronon_')) / 't.svg'
    q = manimpango.TextSetting(0, len(full.encode()), font, slant, 'BOLD' if bold else 'NORMAL', color='#000000')
    manimpango.text2svg([q], 100, 0, False, str(p), 0, 0, 100000, 400, full)
    R = ET.fromstring(p.read_text('utf8'))
    p.unlink(), p.parent.rmdir()
    D = {g.get('id'): ' '.join(e.get('d', '') for e in g.iter() if bare(e.tag) == 'path') for g in R.iter() if (g.get('id') or '').startswith('glyph')}
    U = [(float(u.get('x', 0)) * .0075, D.get(link(u), '')) for u in R.iter() if bare(u.tag) == 'use']
    return [q for q in U[:-1] if q[1].strip()], U[-1][0] if U else 0.


def letters(q, a, rules, W, H):
    """A <text> element becomes a group of outlines."""
    G, line = ET.Element('g'), []
    at = [number(re.split(r'[\s,]+', a.get('x', '0').strip())[0], W), number(re.split(r'[\s,]+', a.get('y', '0').strip())[0], H)]

    def flush():
        if line:
            wide = sum(w for *_, w in line)
            x = line[0][1] - {'middle': wide / 2, 'end': wide}.get(line[0][0].get('text-anchor'), 0.)
            for b, _, y, dx, L, size, w in line:
                y += {'middle': .3, 'central': .3, 'hanging': .72, 'text-before-edge': .8}.get(b.get('dominant-baseline'), 0.) * size
                space = number(b.get('letter-spacing'), 1., 0., size)
                g = ET.SubElement(G, 'g', {k: b[k] for k in HANDED if k in b and not k.startswith('font')})
                for i, (gx, d) in enumerate(L):
                    ET.SubElement(g, 'path', {'d': d, 'transform': written(np.array([[size * .0075, 0, x + dx + gx * size + i * space], [0, size * .0075, y], [0, 0, 1]])), 'data-letter': '1'})
                x += w
            line.clear()

    def words(t, b, first, last):
        t = re.sub(r'\s+', ' ', t or '')
        t = t.lstrip() if first and not line else t
        t = t.rstrip() if last else t
        if not t:
            return
        size = number(b.get('font-size'), 16., 16.)
        w = b.get('font-weight', '400')
        L, wide = outlines(t, b.get('font-family'), w in ('bold', 'bolder') or w.isdigit() and int(w) >= 600, 'ITALIC' if b.get('font-style') in ('italic', 'oblique') else 'NORMAL')
        line.append((b, at[0], at[1], 0., L, size, wide * size + number(b.get('letter-spacing'), 1., 0., size) * len(L)))

    def go(e, b):
        size = number(b.get('font-size'), 16., 16.)
        own = look(e, rules)
        if e is not q and ('x' in own or 'y' in own or 'dy' in own or 'dx' in own):
            wide = sum(w for *_, w in line)
            if 'x' in own or 'dy' in own and 'x' in own:
                flush()
                at[0] = number(own['x'], W)
            elif line:
                base = at[0]
                keep = {'middle': 0, 'end': 0}.get(line[0][0].get('text-anchor'), None)
                if keep is None:
                    flush()
                    at[0] = base + wide
            if 'y' in own:
                at[1] = number(own['y'], H)
        if e is q:
            at[0] += number(own.get('dx'), 1., 0., size)
            at[1] += number(own.get('dy'), 1., 0., size)
        else:
            at[0] += number(own.get('dx'), 1., 0., size)
            at[1] += number(own.get('dy'), 1., 0., size)
        kids = list(e)
        words(e.text, b, True, not kids and e is q)
        for i, k in enumerate(kids):
            if bare(k.tag) in ('tspan', 'textPath', 'a'):
                c = look(k, rules)
                go(k, {**b, **{n: v for n, v in c.items() if n in HANDED}})
            words(k.tail, b, False, i == len(kids) - 1 and e is q)
    go(q, a)
    flush()
    return G


def read(text):
    """(clean text of the file, {colour code: Run}, what could not be drawn)."""
    text = re.sub(r'<!DOCTYPE[^>\[]*(\[[^\]]*\])?[^>]*>', '', text)
    root = ET.fromstring(text.strip().encode())
    rules, missing, runs = styles(root), [], {}
    byid = {q.get('id'): q for q in root.iter() if q.get('id')}
    box = [float(x) for x in re.findall(r'[-+.\deE]+', root.get('viewBox', ''))]
    W, H = (box[2], box[3]) if len(box) == 4 else (number(root.get('width'), 100., 100.), number(root.get('height'), 100., 100.))

    def lack(what):
        if what not in missing:
            missing.append(what)

    def run_for(name, M, whole=None, to=None):
        """A code colour for one shape: the run needs the box and the place of just this shape."""
        g = byid.get(name)
        if g is None or bare(g.tag) not in ('linearGradient', 'radialGradient'):
            lack('patterns')
            return None
        a, q, seen = {}, g, set()
        while q is not None and id(q) not in seen:
            seen.add(id(q))
            a = {**{k: v for k, v in q.attrib.items() if '}' not in k}, **a}
            q = byid.get(link(q))
        S = stops_of(g, byid, rules)
        if not S:
            return None
        if len(S) == 1:
            S = S * 2
        T = matrix(a.get('gradientTransform'))
        user = a.get('gradientUnits') == 'userSpaceOnUse'
        w, h = (W, H) if user else (1., 1.)
        kind = 'linear' if bare(g.tag) == 'linearGradient' else 'radial'
        if kind == 'linear':
            geo = number(a.get('x1'), w), number(a.get('y1'), h), number(a.get('x2'), w, w), number(a.get('y2'), h)
        else:
            d = math.sqrt((w * w + h * h) / 2)
            c = number(a.get('cx'), w, w / 2), number(a.get('cy'), h, h / 2)
            geo = (*c, number(a.get('r'), d, d / 2), number(a.get('fx'), w, c[0]), number(a.get('fy'), h, c[1]), number(a.get('fr'), d))
        code = f'#{len(runs) // 200 + 1:02x}{len(runs) % 200 + 20:02x}07'
        runs[code] = dict(kind=kind, geo=geo, stops=S, spread=a.get('spreadMethod', 'pad'), T=T, user=user, M=M, whole=whole, to=to)
        return code

    def go(q, given, M, into, deep=0):
        tag = bare(q.tag) if isinstance(q.tag, str) else ''
        if deep > 40 or tag not in SHAPES | {'g', 'svg', 'a', 'switch', 'use', 'symbol', 'text', 'image', 'foreignObject'}:
            return
        if tag in ('image', 'foreignObject'):
            return lack('pictures' if tag == 'image' else 'pieces of a web page')
        a = look(q, rules)
        if a.get('display') == 'none':
            return
        now = {**given, **{k: a[k] for k in HANDED if k in a and a[k] != 'inherit'}}
        now['opacity'] = given.get('opacity', 1.) * number(a.get('opacity'), 1., 1.)
        for k in ('clip-path', 'mask', 'filter'):
            if a.get(k, 'none') != 'none':
                lack({'clip-path': 'cut-out shapes (clip-path)', 'mask': 'masks', 'filter': 'filters'}[k])
        A = M @ matrix(a.get('transform'))
        if tag == 'use':
            p = byid.get(link(q))
            if p is None:
                return
            S = np.eye(3)
            S[0, 2], S[1, 2] = number(a.get('x'), W), number(a.get('y'), H)
            return go(p, now, A @ S, into, deep + 1)
        if tag == 'text':
            return go(letters(q, {**a, **{k: v for k, v in now.items() if k != 'opacity'}}, rules, W, H), now, A, into, deep + 1)
        if tag not in SHAPES:
            if tag == 'svg' and deep or tag == 'symbol':
                S, b = np.eye(3), [float(x) for x in re.findall(r'[-+.\deE]+', a.get('viewBox', ''))]
                if len(b) == 4 and a.get('width'):
                    f = min(number(a.get('width'), W) / b[2], number(a.get('height'), H, b[3]) / b[3])
                    S = np.array([[f, 0, -b[0] * f], [0, f, -b[1] * f], [0, 0, 1.]])
                S[0, 2] += number(a.get('x'), W) if tag == 'svg' else 0.
                S[1, 2] += number(a.get('y'), H) if tag == 'svg' else 0.
                A = A @ S
            g = ET.SubElement(into, 'g', {k: v for k, v in (('id', a.get('id')),) if v})
            for k in q:
                go(k, now, A, g, deep + 1)
            return
        if now.get('visibility') in ('hidden', 'collapse'):
            return
        e = ET.SubElement(into, tag, {k: v for k, v in a.items() if k in ('id', 'd', 'x', 'y', 'width', 'height', 'rx', 'ry', 'cx', 'cy', 'r', 'points', 'x1', 'y1', 'x2', 'y2')})
        e.set('transform', written(A))
        for part in ('fill', 'stroke'):
            v = now.get(part, 'black' if part == 'fill' else 'none').strip()
            o = number(now.get(part + '-opacity'), 1., 1.) * now['opacity']
            m = re.match(r'url\(\s*[\'"]?#([^\'")]+)[\'"]?\s*\)\s*(.*)', v)
            if m:
                code = run_for(m[1], A, into if a.get('data-letter') else None, M)
                v = code or m[2] or 'none'
            if v != 'none' and not m:
                c, o2 = paint(v, now.get('color'))
                v, o = '#%02x%02x%02x' % tuple(int(round(min(max(x, 0), 1) * 255)) for x in c), o * o2
            e.set(part, v)
            e.set(part + '-opacity', f'{o:.4f}')
        e.set('stroke-width', '1')
        for k in ('stroke-width', 'fill-rule', 'stroke-linecap', 'stroke-linejoin'):
            if k in now:
                e.set(k, now[k])
        if number(now.get('stroke-width'), W, 1.) <= 0:
            e.set('stroke', 'none')
    new = ET.Element('svg', {'xmlns': 'http://www.w3.org/2000/svg', **{k: root.get(k) for k in ('viewBox', 'width', 'height') if root.get(k)}})
    for q in root:
        go(q, {k: v for k, v in look(root, rules).items() if k in HANDED}, np.eye(3), new)
    return new, runs, missing


def lay_runs(codes, members, own):
    """Gives the Manim shapes their colour runs, if their colour is one of the codes. own: their points in the coordinates of the file."""
    found, box = [], {}
    for m, xy in zip(members, own):
        for part in ('fill', 'stroke'):
            R = getattr(m, f'{part}_rgbas')
            r = codes.get('#%02x%02x%02x' % tuple(int(round(x * 255)) for x in R[0][:3])) if len(R) else None
            if r is None:
                continue
            k = np.vstack([(1 - t) ** 3 * xy[0::4] + 3 * (1 - t) ** 2 * t * xy[1::4] + 3 * (1 - t) * t * t * xy[2::4] + t ** 3 * xy[3::4] for t in np.linspace(0, 1, 9)])
            M = r['M'] if r['whole'] is None else r['to']               # the letters of one text share their run
            I = np.linalg.inv(M)
            q = k @ I[:2, :2].T + I[:2, 2]
            key = id(r['whole']) if r['whole'] is not None else (id(m), part)
            b = box.setdefault(key, [q.min(0), q.max(0)])
            b[0], b[1] = np.minimum(b[0], q.min(0)), np.maximum(b[1], q.max(0))
            found.append((m, part, r, xy, k, I, key))
    for m, part, r, xy, k, I, key in found:
        lo, hi = box[key]
        U = np.eye(3)
        if not r['user']:                                               # places in shares of the box of the shape
            w = np.maximum(hi - lo, 1e-9)
            U[0, 0], U[1, 1], U[0, 2], U[1, 2] = w[0], w[1], lo[0], lo[1]
        to = np.linalg.inv(U @ r['T']) @ I
        L = Laid(Run(r['kind'], r['geo'], r['stops'], r['spread'], to), k, xy)
        setattr(m, f'cine_run_{part}', L)
        setattr(m, f'cine_key_{part}', L.key)
        q = getattr(m, f'{part}_rgbas').copy()
        q[:, :3] = L.mid[:3]
        setattr(m, f'{part}_rgbas', q)
