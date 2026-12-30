"""Turns Manim objects into triangles, once per change. Curves become ribbons, filled shapes become triangles, meshes stay meshes."""
import numpy as np
import mapbox_earcut

from manim.mobject.text.tex_mobject import SingleStringMathTex
from manim.mobject.text.text_mobject import Text

GLYPHS = (SingleStringMathTex, Text)
_basis = {}


def basis(n):
    if n not in _basis:
        t = (np.arange(n) / n)[:, None]
        _basis[n] = np.hstack([(1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3]).astype(float)
    return _basis[n]


def lin(rgba):
    c = np.array(rgba, float)
    c[..., :3] = np.clip(c[..., :3], 0, None) ** 2.2
    return c


def lines_of(m):
    """The outlines of one object as lists of points, straight parts stay two points."""
    P = np.asarray(m.points, float)
    k = len(P) // 4
    if not k:
        return []
    B = P[:k * 4].reshape(k, 4, 3)
    chord = np.linalg.norm(B[:, 3] - B[:, 0], axis=1)
    bow = np.linalg.norm(B[:, 1] - (2 * B[:, 0] + B[:, 3]) / 3, axis=1) + np.linalg.norm(B[:, 2] - (B[:, 0] + 2 * B[:, 3]) / 3, axis=1)
    b = float(bow.max())
    n = 1 if b < 1e-4 * max(float(chord.max()), 1e-6) + 1e-7 else int(2 ** np.clip(np.ceil(np.log2(max(2., 22 * np.sqrt(b)))), 1, 5))
    S = np.einsum('ij,kjl->kil', basis(n), B)
    cut = np.flatnonzero(np.abs(B[1:, 0] - B[:-1, 3]).max(1) > 1e-6) + 1
    return [np.vstack([S[a:b].reshape(-1, 3), B[b - 1, 3][None]]) for a, b in zip([0, *cut], [*cut, k])]


def plane(P):
    """Normal of a flat outline (Newell), and two axes in it."""
    Q = np.roll(P, -1, 0)
    n = np.array([((P[:, 1] - Q[:, 1]) * (P[:, 2] + Q[:, 2])).sum(), ((P[:, 2] - Q[:, 2]) * (P[:, 0] + Q[:, 0])).sum(), ((P[:, 0] - Q[:, 0]) * (P[:, 1] + Q[:, 1])).sum()])
    l = np.linalg.norm(n)
    if l < 1e-10:
        return None
    n /= l
    a = np.cross(n, [0, 0, 1.] if abs(n[2]) < .9 else [0, 1., 0])
    a /= np.linalg.norm(a)
    return n, a, np.cross(n, a)


def inside(p, R):
    x, y = R[:, 0], R[:, 1]
    X, Y = np.roll(x, 1), np.roll(y, 1)
    k = (y > p[1]) != (Y > p[1])
    return bool(np.count_nonzero(k & (p[0] < (X - x) * (p[1] - y) / np.where(Y == y, 1e-12, Y - y) + x)) % 2)


def area(R):
    x, y = R[:, 0], R[:, 1]
    return .5 * float(np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y))


class Geo:
    """What one object looks like now, and where its points were one picture ago (for motion blur)."""
    __slots__ = ('tri', 'line', 'plane', 'mid')


def ears(G, ends, want):
    """Triangles of one outline with holes. The method sometimes fills a hole (one letter in a hundred): the area shows it, a turned outline repairs it."""
    best, miss = None, 9e9
    for t in (0., .7, 1.9, 2.8, 4.1):
        c, s = np.cos(t), np.sin(t)
        I = mapbox_earcut.triangulate_float64(G @ np.array([[c, -s], [s, c]]) if t else G, np.asarray(ends, np.uint32)).astype(int)
        q = G[I.reshape(-1, 3)]
        d, e = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
        m = abs(float(np.abs(d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]).sum()) / 2 - want)
        if m < miss:
            best, miss = I, m
        if m <= 2e-3 * want + 1e-12:
            break
    return best


def triangles(L, old):
    """Points and triangles of a filled outline with holes. Old triangles are used again while they still fit."""
    R = [r[:-1] if len(r) > 3 and np.abs(r[0] - r[-1]).max() < 1e-6 else r for r in L]
    R = [r for r in R if len(r) > 2]
    if not R:
        return None
    big = max(R, key=lambda r: np.ptp(r, axis=0).sum())
    pl = plane(big)
    if pl is None:
        return None
    n, a, b = pl
    P = np.vstack(R)
    F = [np.stack([r @ a, r @ b], 1) for r in R]
    sizes = tuple(len(r) for r in R)
    if old is not None and old.rings and old.rings[0] == sizes:
        Q = np.vstack(F)[old.idx.reshape(-1, 3)]
        d, e = Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]
        s = d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]
        A = abs(s.sum()) / 2
        if len(s) and abs(np.abs(s).sum() / 2 - A) < 1e-3 * A + 1e-9 and abs(A - abs(old.rings[1] @ np.array([area(f) for f in F]))) < 1e-3 * A + 1e-9:
            return P, old.idx, (sizes, old.rings[1]), (n, float(n @ P[0]))
    at = np.r_[0, np.cumsum(sizes)]
    if len(R) == 1:
        try:
            I = ears(F[0], [sizes[0]], abs(area(F[0])))
        except Exception:
            return None
        return P, I, (sizes, np.ones(1)), (n, float(n @ P[0]))
    lo, hi = np.array([f.min(0) for f in F]), np.array([f.max(0) for f in F])
    par = [[j for j in range(len(F)) if j != i and (lo[j] <= lo[i] + 1e-9).all() and (hi[j] >= hi[i] - 1e-9).all() and inside(F[i][0] * .999999 + F[i][1] * .000001, F[j])] for i in range(len(F))]
    I, sign = [], np.zeros(len(F))
    for i, p in enumerate(par):
        if len(p) % 2:
            continue
        H = [j for j, q in enumerate(par) if len(q) == len(p) + 1 and i in q]
        ids = [i, *H]
        G = np.vstack([F[j] for j in ids])
        M = np.concatenate([np.arange(at[j], at[j + 1]) for j in ids])
        try:
            I.append(M[ears(G, np.cumsum([sizes[j] for j in ids]), abs(area(F[i])) - sum(abs(area(F[j])) for j in H))])
        except Exception:
            continue
        s0 = np.sign(area(F[i]))
        sign[i] = s0
        for j in H:
            sign[j] = -np.sign(area(F[j]))
    if not I:
        return None
    return P, np.concatenate(I), (sizes, sign), (n, float(n @ P[0]))


def ribbon(L, W):
    """Line pieces: place, direction, side (+w or -w), way along the line. Sharp corners get square ends that overlap."""
    out = []
    for P in L:
        d = np.diff(P, axis=0)
        l = np.linalg.norm(d, axis=1)
        keep = np.r_[True, l > 1e-7]
        if keep.sum() < 2:
            continue
        P = P[keep]
        d = np.diff(P, axis=0)
        l = np.linalg.norm(d, axis=1)
        d /= l[:, None]
        closed = np.abs(P[0] - P[-1]).max() < 1e-6 and len(P) > 3
        turn = (d[1:] * d[:-1]).sum(1) < .82
        T0, T1 = d.copy(), d.copy()                      # direction at the begin and end of every piece
        m = d[1:] + d[:-1]
        m /= np.maximum(np.linalg.norm(m, axis=1), 1e-6)[:, None]
        T1[:-1] = np.where(turn[:, None], d[:-1], m)
        T0[1:] = np.where(turn[:, None], d[1:], m)
        A, B = P[:-1].copy(), P[1:].copy()
        A[1:][turn] -= d[1:][turn] * W * .5
        B[:-1][turn] += d[:-1][turn] * W * .5
        if closed:
            if d[0] @ d[-1] < .82:
                A[0] -= d[0] * W * .5
                B[-1] += d[-1] * W * .5
            else:
                q = d[0] + d[-1]
                q /= np.linalg.norm(q)
                T0[0] = T1[-1] = q
        u = np.r_[0, np.cumsum(l)]
        u /= u[-1]
        out.append((A, T0, B, T1, u))
    return out


def build(m, old):
    """Points of one Manim object ready for the picture: (fill, line) as arrays without colours."""
    g = Geo()
    L = lines_of(m)
    fo = float(m.fill_rgbas[0][3]) if len(m.fill_rgbas) else 0.
    sw = float(np.max(m.stroke_width)) if np.size(m.stroke_width) else 0.
    so = float(m.stroke_rgbas[0][3]) if len(m.stroke_rgbas) else 0.
    g.tri = triangles(L, _Old(old.tri) if old is not None and old.tri else None) if fo > .002 else None
    g.line = ribbon(L, sw * .01) if sw > .02 and so > .002 else None
    g.plane = None
    if g.tri:
        g.plane = g.tri[3]
    elif L and g.line:
        a = max(L, key=len)
        pl = plane(a) if len(a) > 2 else None
        if pl is not None and np.abs((np.vstack(L) - a[0]) @ pl[0]).max() < 1e-3:
            g.plane = pl[0], float(pl[0] @ a[0])
    P = np.vstack(L) if L else np.zeros((1, 3))
    g.mid = (P.min(0) + P.max(0)) / 2
    return g


class _Old:
    __slots__ = ('idx', 'rings')

    def __init__(s, t):
        s.idx, s.rings = t[1], t[2]


def attr(m, name, base):
    return getattr(m, name, base)


def fill_array(m, g, prev, rank, op=1.):
    P, I, _, _ = g.tri
    Q = prev.tri[0] if prev is not None and prev.tri and len(prev.tri[0]) == len(P) else P
    c = lin(m.fill_rgbas[0])
    c[:3] *= attr(m, 'cine_glow', 1.)
    c[3] *= op
    A = np.empty((len(I), 12), 'f4')
    A[:, :3], A[:, 3:6] = Q[I], P[I]
    if len(m.fill_rgbas) > 1:                                                       # a colour run over one shape
        k = lin(m.fill_rgbas)
        x = P @ (m.get_sheen_direction() if hasattr(m, 'get_sheen_direction') else np.array([1., 0, 0]))
        x = (x - x.min()) / max(np.ptp(x), 1e-6) * (len(k) - 1)
        i = np.minimum(x.astype(int), len(k) - 2)
        k = k[i] + (k[i + 1] - k[i]) * (x - i)[:, None]
        k[:, :3] *= attr(m, 'cine_glow', 1.)
        k[:, 3] *= op
        A[:, 6:10] = k[I]
    else:
        A[:, 6:10] = c
    A[:, 10], A[:, 11] = rank, attr(m, 'cine_soft', 0.)
    return A


def line_array(m, g, prev, rank, op=1.):
    w = float(np.max(m.stroke_width)) * .005 * attr(m, 'cine_width', 1.)
    k = lin(m.stroke_rgbas)
    k[:, :3] *= attr(m, 'cine_glow', 1.)
    k[:, 3] *= op
    same = prev is not None and prev.line is not None and len(prev.line) == len(g.line)
    out = []
    for j, (A, T0, B, T1, u) in enumerate(g.line):
        n = len(A)
        old = prev.line[j] if same and len(prev.line[j][0]) == n else (A, T0, B, T1, u)
        R = np.empty((n, 6, 19), 'f4')
        for v, (end, s) in enumerate(((0, 1), (0, -1), (1, 1), (1, 1), (0, -1), (1, -1))):
            R[:, v, 0:3], R[:, v, 3:6] = (old[2], old[3]) if end else (old[0], old[1])
            R[:, v, 6:9], R[:, v, 9:12] = (B, T1) if end else (A, T0)
            R[:, v, 12] = s * w
            if len(k) > 1:
                x = (u[1:] if end else u[:-1]) * (len(k) - 1)
                i = np.minimum(x.astype(int), len(k) - 2)
                R[:, v, 13:17] = k[i] + (k[i + 1] - k[i]) * (x - i)[:, None]
            else:
                R[:, v, 13:17] = k[0]
        R[:, :, 17], R[:, :, 18] = rank, attr(m, 'cine_soft', 0.)
        out.append(R.reshape(-1, 19))
    return np.vstack(out) if out else None


def style_key(m):
    return (m.points.tobytes(), len(m.fill_rgbas) and m.fill_rgbas[0][3] > .002, float(np.max(m.stroke_width)) if np.size(m.stroke_width) else 0., bool(len(m.stroke_rgbas) and m.stroke_rgbas[0][3] > .002))
