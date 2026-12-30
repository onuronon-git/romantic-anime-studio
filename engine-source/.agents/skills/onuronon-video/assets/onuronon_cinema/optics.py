"""Light rays that obey the law of Snell: n1 sin(a) = n2 sin(b), with total reflection, colours that bend differently, and solid glass or a flat outline.
The same law bends the picture behind the glass (material 'clear', 'prism', 'diamond', 'water'), so ray drawings and the view through the glass agree."""
import math
import numpy as np
from manim import ManimColor, VGroup, VMobject
from .shapes import lines_of
from .solids import Mesh, lathe

# Sellmeier numbers, wavelength in micrometres: how strongly real glass bends each colour (Schott, refractiveindex.info)
GLASSES = {
    'BK7': ((1.03961212, .231792344, 1.01046945), (.00600069867, .0200179144, 103.560653)),
    'SF10': ((1.62153902, .256287842, 1.64447552), (.0122241457, .0595736775, 147.468793)),
    'quartz': ((.6961663, .4079426, .8974794), (.0684043 ** 2, .1162414 ** 2, 9.896161 ** 2)),
    'water': ((.5684027565, .1726177391, .02086189578, .1130748688), (.005101829712, .01821153936, .02620722293, 10.69792721)),
}
unit = lambda v: v / np.linalg.norm(v)


def index(glass, nm=589.3):
    """Refractive index of a glass ('BK7', 'SF10', 'quartz', 'water') or of a plain number, for a wavelength in nanometres."""
    if not isinstance(glass, str):
        return float(glass)
    L = (nm / 1000) ** 2
    return math.sqrt(1 + sum(b * L / (L - c) for b, c in zip(*GLASSES[glass])))


def light(nm):
    """The colour of light of one wavelength (380 to 750 nm)."""
    g = lambda x, m, a, b: math.exp(-.5 * ((x - m) / (a if x < m else b)) ** 2)
    X_ = 1.056 * g(nm, 599.8, 37.9, 31.) + .362 * g(nm, 442., 16., 26.7) - .065 * g(nm, 501.1, 20.4, 26.2)
    Y_ = .821 * g(nm, 568.8, 46.9, 40.5) + .286 * g(nm, 530.9, 16.3, 31.1)
    Z_ = 1.217 * g(nm, 437., 11.8, 36.) + .681 * g(nm, 459., 26., 13.8)
    c = np.array([3.2406 * X_ - 1.5372 * Y_ - .4986 * Z_, -.9689 * X_ + 1.8758 * Y_ + .0415 * Z_, .0557 * X_ - .2040 * Y_ + 1.0570 * Z_])
    c = c - min(c.min(), 0)
    c = c / c.max()
    return ManimColor(np.clip(c, 0, 1) ** (1 / 2.2))


def snell(d, n, n1, n2):
    """Direction after a surface with normal n; None = total reflection."""
    d, n = unit(d), unit(n)
    c = -d @ n
    if c < 0:
        n, c = -n, -c
    r = n1 / n2
    k = 1 - r * r * (1 - c * c)
    return None if k < 0 else r * d + (r * c - math.sqrt(k)) * n


def mirrored(d, n):
    return d - 2 * (d @ n) * n


class _Body:
    """What a ray can hit: a solid (Mesh) or a flat outline (VMobject) in its own plane."""

    def __init__(s, mob, glass):
        s.mob, s.glass = mob, glass
        s.solid = [m for m in mob.get_family() if isinstance(m, Mesh)]
        if s.solid:
            s.A, s.N = [], []
            for m in s.solid:
                q, k = m.normals(), m.closed() or 1
                if getattr(m, 'true_n', None) is not None and len(m.true_n) == len(m.points):       # a lens knows the exact direction of its faces
                    o = m._pts - m._pts.mean(0)
                    M = np.linalg.lstsq(o, m.points - m.points.mean(0), rcond=None)[0].T
                    q, k = m.true_n @ np.linalg.inv(M), 1
                s.A.append(m.points[m.faces])
                s.N.append(k * (q[m.faces] if m.smooth else np.repeat(q[:, None], 3, 1)))
            s.A, s.N = np.concatenate(s.A), np.concatenate(s.N)
        else:
            m = max(mob.get_family(), key=lambda q: len(q.points))
            P = np.asarray(m.points, float)
            t = np.linspace(0, 1, 65)[:, None]
            L, T = [], []
            for i in range(0, len(P) - 3, 4):                               # fine points of every curve with their exact directions
                a, b, c, d = P[i:i + 4]
                q = (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d
                e = 3 * (1 - t) ** 2 * (b - a) + 6 * (1 - t) * t * (c - b) + 3 * t * t * (d - c)
                if np.linalg.norm(d - a) > 1e-9:
                    e = np.where(np.linalg.norm(e, axis=1)[:, None] < 1e-9, d - a, e)
                    L.append(np.stack([q[:-1], q[1:]], 1)), T.append(np.stack([e[:-1], e[1:]], 1))
            s.L, s.T = np.concatenate(L), np.concatenate(T)
            c = np.cross(s.L[:, 0] - s.L[0, 0], s.L[:, 1] - s.L[0, 0]).sum(0)
            s.up = unit(c)

    def hit(s, p, d):
        """(distance, normal) of the next surface, or None."""
        if s.solid:
            a, e1, e2 = s.A[:, 0], s.A[:, 1] - s.A[:, 0], s.A[:, 2] - s.A[:, 0]
            h = np.cross(d, e2)
            k = (e1 * h).sum(1)
            with np.errstate(divide='ignore', invalid='ignore'):
                f = p - a
                u = (f * h).sum(1) / k
                q = np.cross(f, e1)
                v, t = q @ d / k, (e2 * q).sum(1) / k
            ok = (np.abs(k) > 1e-14) & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6)
            if not ok.any():
                return None
            i = np.where(ok)[0][t[ok].argmin()]
            return t[i], unit(s.N[i, 0] * (1 - u[i] - v[i]) + s.N[i, 1] * u[i] + s.N[i, 2] * v[i])
        x = unit(d - s.up * (d @ s.up))
        y = np.cross(s.up, x)
        a, b = s.L[:, 0] - p, s.L[:, 1] - p
        ya, yb = a @ y, b @ y
        with np.errstate(divide='ignore', invalid='ignore'):
            w = ya / (ya - yb)
        t = (a + (b - a) * np.where(np.isfinite(w), w, 0)[:, None]) @ x
        ok = np.isfinite(w) & (w >= -1e-12) & (w <= 1 + 1e-12) & (t > 1e-6)
        if not ok.any():
            return None
        i = np.where(ok)[0][t[ok].argmin()]
        T = s.T[i, 0] * (1 - w[i]) + s.T[i, 1] * w[i]
        return t[i] / (d @ x), unit(np.cross(T, s.up))


class Ray(VMobject):
    """A ray of light: Ray(start, direction, [(glass_body, 'BK7')], length=9, nm=550). bodies: solids or flat outlines, each with a glass name or a number.
    Create(ray) lets it run. ray.path: its corners, ray.bends: [(point, angle in, angle out, n1, n2)] in radians (for angle marks and scene.prove)."""

    def __init__(s, start, direction, bodies=(), length=9., nm=None, color=None, width=2.2, most=12, **k):
        super().__init__(stroke_color=color or (light(nm) if nm else '#FFF4D6'), stroke_width=width, fill_opacity=0, **k)
        p, d, left = np.asarray(start, float), unit(np.asarray(direction, float)), length
        B = [_Body(m, g) for m, g in bodies]
        s.path, s.bends, inside = [p], [], None
        for _ in range(most):
            H = [(h, b) for b in ([inside] if inside else B) for h in [b.hit(p, d)] if h]
            if not H or min(H, key=lambda q: q[0][0])[0][0] >= left:
                break
            (t, n), b = min(H, key=lambda q: q[0][0])
            p = p + d * t
            left -= t
            s.path.append(p)
            g = index(b.glass, nm or 589.3)
            n1, n2 = (g, 1.) if inside else (1., g)
            e = snell(d, n, n1, n2)
            a = math.acos(min(1., abs(d @ n)))
            if e is None:                                                   # total reflection
                e = mirrored(d, n)
                s.bends.append((p, a, None, n1, n1))
            else:
                s.bends.append((p, a, math.acos(min(1., abs(e @ n))), n1, n2))
                inside = None if inside else b
            d = unit(e)
        s.path.append(p + d * left)
        s.out = d
        s.path = np.array(s.path)
        s.set_points_as_corners(s.path)


def rays(starts, direction, bodies=(), **k):
    """Several rays side by side."""
    return VGroup(*[Ray(p, direction(p) if callable(direction) else direction, bodies, **k) for p in starts])


def spectrum(start, direction, bodies, colors=9, span=(405, 680), **k):
    """White light as rays of single colours: together before the glass, apart behind it."""
    return VGroup(*[Ray(start, direction, bodies, nm=w, **k) for w in np.linspace(*span, colors)])


def Lens(radius=1.2, front=2.4, back=None, rim=.06, n=96, **k):
    """A round lens, its axis along Z (turn it as you like). front, back: radii of the two faces, negative = hollow. focal(n) gives its focal length."""
    back = front if back is None else back
    f = lambda R, r: (abs(R) - np.sqrt(R * R - r * r)) * np.sign(R)          # how far the face has fallen back at r
    m = rim / 2 + max(f(front, radius), 0) / 1 if front > 0 else rim / 2 + .0
    top, low = rim / 2 + f(front, radius) if front > 0 else rim / 2, rim / 2 + f(back, radius) if back > 0 else rim / 2
    r = radius * np.sin(np.linspace(0, math.pi / 2, 44))
    up = [(a, top - f(front, a) if front > 0 else rim / 2 - f(front, a)) for a in r]
    dn = [(a, -(low - f(back, a)) if back > 0 else -(rim / 2 - f(back, a))) for a in r]
    L = lathe(dn + up[::-1], n, **{'material': 'clear', 'color': '#FFFFFF', 'cast': False, **k})
    d = up[0][1] - dn[0][1]
    P, N = L._pts, []
    for x, y, z in P:                                                       # straight out of the middle of the sphere each face belongs to
        R, c = (front, up[0][1] - front) if z > 0 else (back, dn[0][1] + back)
        e = np.array([x, y, z - c]) * (1 if R > 0 else -1)
        N.append(e / np.linalg.norm(e))
    L.true_n = np.array(N)
    L.thick = d
    L.focal = lambda q=1.52: 1 / ((q - 1) * (1 / front + 1 / back - (q - 1) * d / (q * front * back)))
    return L
