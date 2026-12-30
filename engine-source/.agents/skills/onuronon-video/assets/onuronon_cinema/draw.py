"""Draws one picture: the scene is filmed many times from slightly different points of the lens and at slightly different
moments while the shutter is open. The average is what a real camera sees: depth blur, motion blur, soft shadows, smooth edges."""
import functools
import math
import numpy as np
import moderngl
from manim import ImageMobject, VMobject
from . import shaders as S
from .camera import X, Y, Z, unit
from .shapes import GLYPHS, build, fill_array, line_array, lin, style_key, triangles, lines_of, plane
from .fluids import Puffs
from .solids import Dust, Mesh, Screen

GOLD = 2.399963229728653
FMT = {
    'fill': ('3f 3f 4f 2f', ('p0', 'p1', 'col', 'rs'), 12),
    'line': ('3f 3f 3f 3f 1f 4f 2f', ('p0', 't0', 'p1', 't1', 'w', 'col', 'rs'), 19),
    'dot': ('3f 1f 4f 2f', ('p', 'size', 'col', 'corner'), 10),
    'puff': ('3f 3f 1f 4f 4f 2f', ('p0', 'p1', 'size', 'col', 'info', 'corner'), 17),
    'pic': ('3f 3f 2f 2f', ('p0', 'p1', 'uv', 'rs'), 10),
    'mesh': ('3f 3f 3f 3f 2f 4f', ('p0', 'n0', 'p1', 'n1', 'uv', 'col'), 18),
    'shadow': ('3f', ('p1',), 3),
}


@functools.lru_cache(None)
def moments(N):
    """Which lens point looks at which moment: shuffled so that place in the lens and time have nothing to do with each other."""
    k = np.arange(N) + .5
    r, ph = np.sqrt(k / N), k * GOLD
    F = np.stack([r * np.cos(ph), r * np.sin(ph), r ** 2 - .5, r * r * np.cos(2 * ph), r * r * np.sin(2 * ph)])
    t = k / N - .5
    g, best = np.random.default_rng(5), None
    for _ in range(3000):
        q = g.permutation(t)
        e = np.abs(F @ q).max() + .6 * np.abs(F @ (q * q - 1 / 12)).max()
        if best is None or e < best[0]:
            best = e, q
    return best[1] + .5


def clouds(g, n=256):
    """A small picture of soft noise without seams: clouds in red, and how they rise to both sides in green and blue."""
    r = np.random.default_rng(11)
    k = np.fft.fftfreq(n) * n
    f = np.hypot(*np.meshgrid(k, k))
    f[0, 0] = 1e9
    a = np.fft.ifft2(np.fft.fft2(r.normal(size=(n, n))) * f ** -1.75 * (f > 1.5)).real
    a = np.argsort(np.argsort(a.reshape(-1))).reshape(n, n) / n ** 2         # every brightness equally often
    b = [np.roll(a, -2, i) - np.roll(a, 2, i) for i in (1, 0)]
    t = g.texture((n, n), 4, (np.clip(np.dstack([a, *(.5 + q * 2.2 for q in b), a]), 0, 1) * 255).astype(np.uint8).tobytes())
    t.build_mipmaps()
    t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
    return t


def grown(p):
    """The triangles of a body that throw a shadow: while it is being revealed only the part that is there."""
    I = p.idx if p.idx is not None else np.arange(len(p.arr))
    if p.state[3][3] < 1:
        T = I.reshape(-1, 3)
        I = T[p.arr[T, 12].min(1) < p.state[3][3]].reshape(-1)
    return p.arr[I, 6:9]


class Piece:
    __slots__ = ('fmt', 'arr', 'clear', 'state', 'deep', 'rank', 'first', 'n', 'group', 'cast', 'mirror', 'idx', 'shut', 'base')

    def __init__(s, fmt, arr, clear=False, state=('over', 0, 0, None), group=None, rank=0., cast=False, mirror=None, idx=None, shut=0):
        s.fmt, s.arr, s.clear, s.state, s.group, s.rank, s.cast, s.mirror, s.idx, s.shut = fmt, arr, clear, state, group, rank, cast, mirror, idx, shut
        s.deep, s.first, s.n = 0., 0, len(arr)


class Target:
    """The pictures that are needed to draw one view of a certain size."""

    def __init__(s, g, W, H):
        s.W, s.H = W, H
        t = lambda n, d, w=W, h=H: g.texture((w, h), n, dtype=d)
        s.one, s.back, s.hind = (g.framebuffer([t(4, 'f2'), t(4, 'f2')], g.depth_texture((W, H))) for _ in range(3))
        for f in (s.back, s.hind):
            f.depth_attachment.compare_func = ''
            f.depth_attachment.repeat_x = f.depth_attachment.repeat_y = False
            f.depth_attachment.filter = f.color_attachments[0].filter = (moderngl.NEAREST, moderngl.NEAREST)
            f.color_attachments[0].repeat_x = f.color_attachments[0].repeat_y = False
        s.back.color_attachments[0].filter = (moderngl.LINEAR, moderngl.LINEAR)
        s.sum = g.framebuffer([t(4, 'f4'), t(4, 'f4'), t(2, 'f4')])
        s.hdr = g.framebuffer([t(4, 'f2')])
        w, h = max(W // 2, 2), max(H // 2, 2)
        s.glow = g.framebuffer([t(4, 'f2', w, h)])
        s.out = g.framebuffer([t(3, 'f1')])
        for f in (s.hdr, s.glow, s.sum, s.out):
            for c in f.color_attachments:
                c.repeat_x = c.repeat_y = False


class Painter:
    def __init__(s):
        try:
            s.g = g = moderngl.create_context(standalone=True, backend='egl')
        except Exception:
            s.g = g = moderngl.create_context(standalone=True)
        P = lambda v, f: g.program(vertex_shader=v, fragment_shader=f)
        s.prog = {'fill': P(S.FILL_V, S.FILL_F), 'line': P(S.LINE_V, S.FILL_F), 'dot': P(S.DOT_V, S.DOT_F), 'pic': P(S.PIC_V, S.PIC_F), 'mesh': P(S.MESH_V, S.MESH_F), 'whole': P(S.MESHQ_V, S.MESHQ_F), 'shadow': P(S.SHADOW_V, S.SHADOW_F), 'puff': P(S.PUFF_V, S.PUFF_F), 'clear': P(S.MESH_V, S.CLEAR_F), 'hind': P(S.MESH_V, S.HIND_F)}
        s.post = {k: P(S.FULL_V, v) for k, v in dict(sky=S.SKY_F, copy=S.COPY_F, spread=S.SPREAD_F, bloom=S.BLOOM_F, grade=S.GRADE_F, feather=S.FEATHER_F).items()}
        s.pmask = P(S.MASK_V, S.MASK_F)
        q = g.buffer(np.array([-1, -1, 3, -1, -1, 3], 'f4').tobytes())
        s.full = {k: g.vertex_array(p, [(q, '2f', 'q')]) for k, p in s.post.items()}
        s.buf, s.vao, s.geo, s.arrays, s.tex, s.targets, s.masks = {}, {}, {}, {}, {}, {}, {}
        s.runs, s.fits = {}, {}
        s.lamps, s.ground, s.noise = [], None, clouds(g)
        s.sh, s.hud = [], ({}, {}, {})
        s.blank = g.texture((1, 1), 4, b'\xff\xff\xff\xff')
        s.nosh = g.depth_texture((1, 1))
        s.nosh.compare_func = '<='

    def set(s, p, **k):
        for n, v in k.items():
            if n in p:
                if isinstance(v, np.ndarray) and v.shape == (4, 4):
                    p[n].write(v.T.astype('f4').tobytes())
                else:
                    p[n] = tuple(float(x) for x in v) if isinstance(v, (tuple, list, np.ndarray)) else v

    # ---- from Manim objects to pieces
    def walk(s, mobs):
        out = []

        def go(m, glyph, z):
            if getattr(m, 'cine_hidden', False):
                return
            z = m.z_index or z
            if isinstance(m, GLYPHS):
                glyph = id(m)
            if len(m.points):
                out.append((z, m, glyph))
            for q in m.submobjects:
                go(q, glyph, z)
        for m in mobs:
            go(m, None, 0)
        if any(o[0] for o in out):
            out.sort(key=lambda o: o[0])
        return out

    def pieces(s, mobs, moving):
        """All triangles of this moment. moving: the picture before belongs to the same shot, so things may blur."""
        L, ranks, live = [], {}, set()
        lamps = [q.cine_lamp for m in mobs for q in m.get_family() if getattr(q, 'cine_lamp', None)]
        s.lamps = lamps or (s.lamps if s.pinning else [])
        for z, m, glyph in s.walk(mobs):
            k = id(m)
            if k in live:
                continue
            live.add(k)
            blend, mask = getattr(m, 'cine_blend', 'over'), getattr(m, 'cine_mask', None)
            mid = s.mask(mask) if mask else 0
            if isinstance(m, Mesh):
                if getattr(m, 'is_floor', False):
                    s.ground = float(m.points[0, 2]), lin(m.rgba[0])[:3], lin(m.look['line_color']), float(m.look['lines'][0])
                L += s.mesh(m, k, blend, mid, moving)
            elif isinstance(m, Puffs):
                a = m.array(moving)
                if a is not None:
                    L.append(Piece('puff', a.reshape(-1, 17), True, (blend, mid, 0, None), ('puff', k)))
            elif isinstance(m, Dust):
                a = m.array()
                if a is not None:
                    L.append(Piece('dot', a, True, (blend, mid, 0, None), ('dust', k)))
            elif isinstance(m, Screen):
                if m.texture is not None and m.fill_opacity > .003:
                    L.append(s.quad(m, k, m.texture, (blend, mid, ('live', m.texture), (m.fill_opacity, m.cine_gain, 0., (0., 0., 0.))), moving, ranks, m.fill_opacity < .985 or bool(mid)))
            elif isinstance(m, ImageMobject):
                t = s.picture(m, k)
                o = float(m.pixel_array[:, :, 3].max()) / 255 if m.pixel_array.dtype == np.uint8 else 1.
                if o > .003:
                    L.append(s.quad(m, k, t, (blend, mid, ('pic', t), (1., getattr(m, 'cine_gain', 1.), 1., (0., 0., 0.))), moving, ranks, True))
            elif isinstance(m, VMobject):
                L += s.vector(m, k, glyph, blend, mid, moving, ranks)
        for store in (s.geo, s.arrays, s.tex):
            for k in [k for k in store if (k[0] if isinstance(k, tuple) else k) not in live]:
                q = store.pop(k)
                if store is s.tex:
                    q[1].release()
        return L

    def pieces2(s, mobs):
        """Things fixed to the picture: later ones lie on top."""
        L = []
        keep = s.geo, s.arrays, s.tex
        s.geo, s.arrays, s.tex = s.hud
        s.pinning = True
        for i, q in enumerate(s.pieces(mobs, True)):
            q.rank = i
            L.append(q)
        s.geo, s.arrays, s.tex = keep
        s.pinning = False
        return L

    def place(s, pl, glyph, ranks):
        if pl is None:
            return None, .5
        n, d = pl
        if n[np.argmax(np.abs(n))] < 0:
            n, d = -n, -d
        key = (round(n[0], 2) + 0., round(n[1], 2) + 0., round(n[2], 2) + 0., round(d, 2) + 0.)
        q = ranks.setdefault(key, [0, None])
        if glyph is None or q[1] != glyph:
            q[0] += 1
        q[1] = glyph
        return key, q[0]

    def vector(s, m, k, glyph, blend, mid, moving, ranks):
        key = style_key(m)
        was = s.geo.get(k)
        if was and was[0] == key:
            g, prev = was[1], was[1]
        else:
            g, prev = build(m, was[1] if was else None), was[1] if was else None
        s.geo[k] = (key, g, m)
        prev = prev if moving else None
        group, r = s.place(g.plane, glyph, ranks)
        out = []
        look = (len(m.fill_rgbas) and m.fill_rgbas.tobytes(), len(m.stroke_rgbas) and m.stroke_rgbas.tobytes(), getattr(m, 'cine_glow', 1.), getattr(m, 'cine_soft', 0.), getattr(m, 'cine_width', 1.), r, id(g), prev is g or prev is None)
        c = s.arrays.get(k)
        if not c or c[0] != look or not look[-1]:
            f = fill_array(m, g, prev, r) if g.tri else None
            l = line_array(m, g, prev, r + .5) if g.line else None
            c = s.arrays[k] = (look, f, l)
        lit = getattr(m, 'shade_in_3d', False) and g.tri is not None
        for fmt, a in (('fill', c[1]), ('line', c[2])):
            if a is None or not len(a):
                continue
            alpha = float(a[:, 9 if fmt == 'fill' else 16].max())
            if alpha < .003:
                continue
            clear = alpha < .985 or blend != 'over' or bool(mid)
            run = getattr(m, f"cine_run_{'fill' if fmt == 'fill' else 'stroke'}", None)
            if run is not None:
                out.append(s.run_piece(m, k, fmt, a, run, group, r, blend, mid))
            elif fmt == 'fill' and lit:
                b = np.zeros((len(a), 18), 'f4')
                b[:, 0:3], b[:, 6:9], b[:, 14:18] = a[:, 0:3], a[:, 3:6], a[:, 6:10]
                b[:, 3:6] = b[:, 9:12] = g.plane[0]
                L = (.45, 0., 0., 0.), (0., 0., 0., 0.), (0., 0., 0., 0.), 9., 0.
                out.append(Piece('mesh', b, clear, (blend, mid, 0, L), None, 0, cast=True))
            else:
                out.append(Piece(fmt, a, clear, (blend, mid, 0, None if getattr(m, 'cine_mirror', True) else 'dry'), group, r, cast=fmt == 'fill' and getattr(m, 'cine_cast', False)))
        return out

    def run_piece(s, m, k, fmt, a, run, group, r, blend, mid):
        """A shape with a colour run of its file: the run is a small picture that lies exactly on the shape."""
        A = run.fit(m.points)
        A = s.fits[(k, fmt)] = A if A is not None else s.fits.get((k, fmt))
        uv = lambda P: np.hstack([P, np.ones((len(P), 1), 'f4')]) @ A if A is not None else np.full((len(P), 2), .5)
        c = (m.fill_rgbas if fmt == 'fill' else m.stroke_rgbas)[0]
        shift = tuple(np.round(np.asarray(c[:3], float) - run.mid[:3], 4) + 0.)             # a new colour tints the run
        glow = getattr(m, 'cine_glow', 1.)
        if fmt == 'line':
            q = uv(a[:, 6:9])
            n = run.img.shape
            v = run.img[np.clip((q[:, 1] * n[0]).astype(int), 0, n[0] - 1), np.clip((q[:, 0] * n[1]).astype(int), 0, n[1] - 1)] / 255.
            v[:, :3] = np.clip(v[:, :3] + shift, 0, 1)
            a = a.copy()
            o = a[:, 16].copy()
            a[:, 13:17] = lin(v)
            a[:, 13:16] *= glow
            a[:, 16] *= o
            return Piece('line', a, True, (blend, mid, 0, None), group, r)
        t = s.runs.get(run.key)
        if t is None:
            h, w, _ = run.img.shape
            t = s.runs[run.key] = s.g.texture((w, h), 4, run.img.tobytes())
            t.build_mipmaps()
            t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = False
        b = np.empty((len(a), 10), 'f4')
        b[:, :6], b[:, 6:8], b[:, 8:10] = a[:, :6], uv(a[:, 3:6]), a[:, 10:12]
        o = float(a[:, 9].max())
        clear = o < .985 or blend != 'over' or bool(mid) or run.img[:, :, 3].min() < 252
        return Piece('pic', b, clear, (blend, mid, ('pic', t), (o, glow, 1., shift)), group, r)

    def mesh(s, m, k, blend, mid, moving):
        if m.reveal <= 0:
            return []
        key = (hash(m.points.tobytes()), hash(m.rgba.tobytes()), id(m.faces))
        was = s.arrays.get(k)
        n = m.normals()
        if was and was[0] == key and was[3]:
            a = was[1]
        else:
            if m.smooth:                                                    # points are shared by their triangles
                P, N, u, c = m.points, n, m.uv, lin(m.rgba)
                I = m.faces.reshape(-1).astype('i4')
            else:
                F = m.faces.reshape(-1)
                P, N, u, c = m.points[F], np.repeat(n, 3, 0), m.uv[F], lin(m.rgba)
                c = c[F] if len(c) == len(m.points) else c
                I = np.arange(len(F), dtype='i4')
            old = was[2] if was and moving and len(was[2]) == len(P) else None
            a = np.empty((len(P), 18), 'f4')
            a[:, 0:3], a[:, 3:6] = (old[:, 0:3], old[:, 3:6]) if old is not None else (P, N)
            a[:, 6:9], a[:, 9:12] = P, N
            a[:, 12:14] = u
            a[:, 14:18] = c if len(c) == len(P) else c[0]
            still = old is None or was[0] == key
            was = s.arrays[k] = (key, a, a[:, 6:12].copy(), still, I)
        if not len(a):
            return []
        I = was[4]
        op = float(a[:, 17].max())
        if op < .003:
            return []
        M = m.look
        if M.get('bend'):                                                   # glass and water: drawn after all others, with what lies behind them
            q = ('clear', k, float(M['bend']), float(M.get('spread', 0.)), float(M.get('sheet', 0)), (*M.get('tint', (0., 0., 0.)), float(M.get('milk', 0.))), m.closed() or 1, float(m.reveal * 1.0001 + 1e-4) if m.reveal < 1 else 9.)
            return [Piece('mesh', a, True, (blend, 0, q, None), ('mesh', k), 0, idx=I)]
        lines = (*M['lines'], M['line_width'] if M['lines'][0] else 0., float(M['world_lines']))
        st = ((M['rough'], M['metal'], M['light'], M['coat']), lines, tuple(lin(M['line_color'])), float(m.reveal * 1.0001 + 1e-4) if m.reveal < 1 else 9., float(m.mirror))
        return [Piece('mesh', a, op < .985 or blend != 'over' or bool(mid) or m.mirror > 0, (blend, mid, 0, st), ('mesh', k), 0, cast=m.cast, mirror=float(m.points[:, 2].mean()) if m.mirror > 0 else None, idx=I, shut=m.closed() if op > .985 and m.reveal >= 1 else 0)]

    def picture(s, m, k):
        key = (id(m.pixel_array), m.pixel_array[::41, ::37].tobytes())
        q = s.tex.get(k)
        if q and q[0] == key:
            return q[1]
        a = np.ascontiguousarray(m.pixel_array.astype(np.uint8))
        if q and q[1].size == (a.shape[1], a.shape[0]):
            t = q[1]
            t.write(a.tobytes())
        else:
            if q:
                q[1].release()
            t = s.g.texture((a.shape[1], a.shape[0]), 4, a.tobytes())
        t.build_mipmaps()
        t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        t.repeat_x = t.repeat_y = False
        s.tex[k] = (key, t)
        return t

    def quad(s, m, k, t, state, moving, ranks, clear):
        P = np.asarray(m.points[:4], float) if len(m.points) >= 4 else np.vstack([m.points[:3], m.points[1] + m.points[2] - m.points[0]])
        was = s.geo.get(k)
        Q = was[1] if was and moving else P
        s.geo[k] = (None, P, m)
        n = np.cross(P[1] - P[0], P[2] - P[0])
        n /= max(np.linalg.norm(n), 1e-9)
        group, r = s.place((n, float(n @ P[0])), None, ranks)
        I = [0, 1, 2, 2, 1, 3]
        uv = np.array([(0, 0), (1, 0), (0, 1), (1, 1)], float)
        if isinstance(m, Screen):
            uv[:, 1] = 1 - uv[:, 1]
        a = np.empty((6, 10), 'f4')
        a[:, 0:3], a[:, 3:6], a[:, 6:8], a[:, 8], a[:, 9] = Q[I], P[I], uv[I], r, getattr(m, 'cine_soft', 0.)
        return Piece('pic', a, clear, state, group, r)

    def mask(s, q):
        """A shape that lets another thing show only inside it (or only outside): a small picture in the plane of the shape."""
        m, feather, invert = q
        F = [x for x in m.get_family() if len(x.points)]
        if not F:
            return 0
        key = (tuple(x.points.tobytes() for x in F), feather)
        old = s.masks.get(id(m))
        if not old or old[0] != key:
            T = [triangles(lines_of(x), None) for x in F]
            T = [t for t in T if t]
            if not T:
                return 0
            n, a, b = plane(T[0][0])
            P = np.vstack([t[0][t[1]] for t in T])
            u, v = P @ a, P @ b
            pad = max(np.ptp(u), np.ptp(v)) * .04 + feather * 1.2 + .02
            u0, v0, w, h = u.min() - pad, v.min() - pad, np.ptp(u) + 2 * pad, np.ptp(v) + 2 * pad
            M = np.eye(4)
            M[0, :3], M[0, 3], M[1, :3], M[1, 3] = a / w, -u0 / w, b / h, -v0 / h
            M[2] = 0, 0, 0, 0
            C = np.eye(4)
            C[0, 0] = C[1, 1] = 2
            C[0, 3] = C[1, 3] = -1
            if old:
                f, f2 = old[2]
            else:
                f, f2 = (s.g.framebuffer([s.g.texture((768, 768), 1, dtype='f1')]) for _ in range(2))
            s.g.disable(moderngl.DEPTH_TEST | moderngl.BLEND)
            f.use()
            f.clear()
            s.set(s.pmask, M=C @ M)
            vb = s.g.buffer(P.astype('f4').tobytes())
            va = s.g.vertex_array(s.pmask, [(vb, '3f', 'p1')])
            va.render()
            va.release()
            vb.release()
            f2.use()
            f.color_attachments[0].use(0)
            f.color_attachments[0].repeat_x = f.color_attachments[0].repeat_y = False
            s.set(s.post['feather'], a=0, r=max(feather / max(w, h), .0016))
            s.full['feather'].render()
            s.masks[id(m)] = old = (key, M, (f, f2), m)
        return (id(m), bool(invert))

    # ---- shadows: many small suns and many places of the sky, one for each lens point
    def shadow_maps(s, cast, n, world, res):
        g = s.g
        while len(s.sh) < 2 * n or s.sh and s.sh[0][0].size[0] != res:
            if s.sh and s.sh[0][0].size[0] != res:
                [x.release() for q in s.sh for x in q]
                s.sh = []
            t = g.depth_texture((res, res))
            t.compare_func = '<='
            t.repeat_x = t.repeat_y = False
            s.sh.append((t, g.framebuffer(depth_attachment=t)))
        P = np.vstack([a.reshape(-1, 3) for a in cast])
        lo, hi = P.min(0), P.max(0)
        mid, R = (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2 + .5
        s.upload('shadow', P.astype('f4'))
        out = []
        g.enable(moderngl.DEPTH_TEST)
        g.disable(moderngl.BLEND)
        sun = unit(np.array(world['sun'], float))
        a = unit(np.cross(sun, Z if abs(sun[2]) < .95 else X))
        b = np.cross(sun, a)
        for i in range(n):
            r, ph = math.sqrt((i + .5) / n) * world['sun_size'], i * GOLD
            d1 = unit(sun + a * r * math.cos(ph) + b * r * math.sin(ph))
            z = 1 - (i + .5) / n * .93
            ph = i * GOLD * 1.7 + 1
            d2 = np.array([math.sqrt(1 - z * z) * math.cos(ph), math.sqrt(1 - z * z) * math.sin(ph), z])
            q = []
            for j, d in enumerate((d1, d2)):
                r1 = unit(np.cross(Z if abs(d[2]) < .95 else X, d))
                M = np.eye(4)
                M[0, :3], M[1, :3], M[2, :3] = r1 / R, np.cross(d, r1) / R, -d / R
                M[:3, 3] = -M[:3, :3] @ mid
                s.sh[2 * i + j][1].use()
                s.sh[2 * i + j][1].clear(depth=1.)
                s.set(s.prog['shadow'], M=M)
                s.vao['shadow'].render(vertices=len(P))
                q += [M, d, s.sh[2 * i + j][0]]
            out.append(q)
        return out

    def upload(s, fmt, a, index=None):
        b = a.tobytes()
        if index is not None:
            i = index.astype('i4').tobytes()
            if 'index' not in s.buf or s.buf['index'].size < len(i):
                s.buf['index'] = s.g.buffer(reserve=int(len(i) * 1.4) + 1024, dynamic=True)
                if fmt in s.buf:                                            # both are tied together
                    s.vao[fmt].release()
                    s.buf.pop(fmt).release()
            s.buf['index'].write(i)
        if fmt not in s.buf or s.buf[fmt].size < len(b):
            if fmt in s.buf:
                s.vao[fmt].release()
                s.buf[fmt].release()
            s.buf[fmt] = s.g.buffer(reserve=int(len(b) * 1.4) + 1024, dynamic=True)
            f, names, _ = FMT[fmt]
            p = s.prog[fmt]
            f = ' '.join(q if n in p else {'1f': '4x', '2f': '8x', '3f': '12x', '4f': '16x'}[q] for q, n in zip(f.split(), names))
            s.vao[fmt] = s.g.vertex_array(p, [(s.buf[fmt], f, *[n for n in names if n in p])], *([s.buf['index']] if index is not None else []))
            if fmt == 'mesh':
                for q in ('whole', 'clear', 'hind'):
                    p = s.prog[q]
                    f = ' '.join(a if n in p else {'2f': '8x', '3f': '12x', '4f': '16x'}[a] for a, n in zip(FMT[fmt][0].split(), names))
                    s.vao[q] = s.g.vertex_array(p, [(s.buf[fmt], f, *[n for n in names if n in p])], s.buf['index'])
        s.buf[fmt].write(b)

    def enough(s, L, at, t, dt, W, N, shutter):
        """How many lens points this picture needs: many for strong blur or quick movement, few for a sharp, calm one."""
        c, b = at(t), at(t - dt * shutter)
        px = 0.
        for p in L:
            if p.mirror is not None:
                continue
            i, j = {'mesh': (0, 6), 'line': (0, 6), 'fill': (0, 3), 'pic': (0, 3), 'dot': (0, 0), 'puff': (0, 3)}[p.fmt]
            A = p.arr[::max(1, len(p.arr) // 24)]
            now, old = A[:, j:j + 3], A[:, i:i + 3]
            q = now - c['p']
            z = q @ c['F']
            x, y = q @ c['R'] / (np.maximum(z, .1) * c['w']), q @ c['U'] / (np.maximum(z, .1) * c['h'])
            k = (z > .15) & (np.abs(x) < 1.15) & (np.abs(y) < 1.15)
            if not k.any():
                continue
            z, x = z[k], x[k]
            blur = c['a'] * np.abs(z - c['z']) / z / c['z'] * W / (2 * c['w']) * 2
            q = (now + (old - now) * shutter - b['p'])[k]
            zb = np.maximum(q @ b['F'], .1)
            move = np.hypot(q @ b['R'] / (zb * b['w']) - x, (q @ b['U'] / (zb * b['h']) - y[k]) * b['h'] / b['w']) * W / 2
            px = max(px, float(np.percentile(np.hypot(blur, move), 90)) * (.7 if p.fmt in ('dot', 'puff') else 1.))
        return int(np.clip(round((.3 + px * 1920 / W / 60) * N), .35 * N, N))

    @staticmethod
    def seen(p, cam, mirror=None):
        """Can any of this body be in the picture? A generous test with its box, now and one moment before (what is not seen still throws its shadow)."""
        P = np.concatenate([p.arr[:, 6:9], p.arr[:, :3]])
        lo, hi = P.min(0) - .5, P.max(0) + .5
        Q = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)
        if mirror is not None:
            Q[:, 2] = 2 * mirror - Q[:, 2]
        Q -= cam['p']
        z, x, y = Q @ cam['F'], Q @ cam['R'], Q @ cam['U']
        w, h = 1.25 * cam['w'], 1.25 * cam['h']
        return bool((z > 0).any() and (x < w * z).any() and (x > -w * z).any() and (y < h * z).any() and (y > -h * z).any())

    # ---- one view
    def view(s, L, H, at, t, dt, W, Hh, N, world, focus_blur=True, moving=True, shutter=.5):
        """L: pieces in space, H: pieces fixed to the picture, at(t): the camera. Leaves the picture in target.hdr."""
        g = s.g
        T = s.targets.get((W, Hh))
        if T is None:
            T = s.targets[(W, Hh)] = Target(g, W, Hh)
        cam = at(t)
        # what is nearer comes later, things in one plane keep the order in which they were added
        deep = {}
        for p in L:
            if p.fmt == 'puff':                                             # the far ones first
                q = p.arr.reshape(-1, 6, 17)
                p.arr = q[np.argsort(-(q[:, 0, 3:6] @ cam['F']), kind='stable')].reshape(-1, 17)
            c = p.arr[:, 6:9].mean(0) if p.fmt == 'mesh' or p.fmt == 'line' else p.arr[:, 3:6].mean(0) if p.fmt in ('fill', 'pic', 'puff') else p.arr[:, :3].mean(0)
            deep.setdefault(p.group or id(p), []).append(float((c - cam['p']) @ cam['F']))
        for p in L:
            p.deep = -float(np.mean(deep[p.group or id(p)]))
        solid = sorted((p for p in L if not p.clear), key=lambda p: (p.fmt, str(p.state)))
        glass = sorted((p for p in L if p.clear and p.mirror is None), key=lambda p: (p.deep, p.rank))
        bodies = [p for p in glass if p.fmt == 'mesh' and p.state[2]]
        if bodies:                                                          # a drawing before the glass or above the water is not seen through it
            for b in bodies:
                P = b.arr[:, 6:9]
                lo, hi, mid = P.min(0), P.max(0), P.mean(0)
                flat = [p for p in glass + solid if p.fmt != 'mesh']
                if b.state[2][4]:
                    before = {id(p) for p in flat if cam['p'][2] > mid[2] and p.arr[:, {'dot': 2, 'line': 8}.get(p.fmt, 5)].mean() > mid[2]}
                else:
                    near = lambda Q: ((Q.min(0) > hi - .01) & (cam['p'] > hi) | (Q.max(0) < lo + .01) & (cam['p'] < lo)).any()
                    before = {id(p) for p in flat if near(p.arr[:, 6:9] if p.fmt == 'line' else p.arr[:, :3] if p.fmt == 'dot' else p.arr[:, 3:6])}
                glass += [q for q in solid if id(q) in before]
                solid = [q for q in solid if id(q) not in before]
                i = next(k for k, q in enumerate(glass) if q is b)
                later = [q for q in glass[:i] if id(q) in before] + glass[i + 1:]      # opaque ones first, they write their depth as always
                glass = [q for q in glass[:i] if id(q) not in before] + [b] + sorted(later, key=lambda p: (p.clear, p.deep if p.clear else 0., p.rank))
        floor = [p for p in L if p.mirror is not None]
        hud = sorted(H, key=lambda p: p.rank)
        seq = [floor, solid, glass, hud]
        by = {}
        for p in (q for part in seq for q in part):
            a = by.setdefault(p.fmt, [0, []])
            a[1].append(p.arr)
            p.base = a[0]
            a[0] += len(p.arr)
            if p.fmt != 'mesh':
                p.first, p.n = p.base, len(p.arr)
        # of solid bodies only the triangles that look to the camera are drawn; the mirror in the floor needs others
        index, flip = [], {}
        z0 = floor[0].mirror if floor else None
        for turn_ in ((False, True) if floor else (False,)):
            e = cam['p'] * [1, 1, -1] + [0, 0, 2 * z0] if turn_ else cam['p']
            at_ = 0 if not index else sum(map(len, index))
            for p in (q for part in seq for q in part if q.fmt == 'mesh'):
                I = p.idx if p.idx is not None else np.arange(len(p.arr), dtype='i4')
                if not s.seen(p, cam, z0 if turn_ else None):
                    I = I[:0]
                elif p.shut:
                    T3 = I.reshape(-1, 3)
                    q = p.arr[T3[:, 0]]
                    look = ((e - q[:, 6:9]) * p.shut * (q[:, 9:12] + p.arr[T3[:, 1], 9:12] + p.arr[T3[:, 2], 9:12])).sum(1)
                    I = T3[look > -.9 * np.linalg.norm(e - q[:, 6:9], axis=1)].reshape(-1)
                if turn_:
                    flip[id(p)] = at_, len(I)
                else:
                    p.first, p.n = at_, len(I)
                index.append(I + p.base)
                at_ += len(I)
        for f, (n, a) in by.items():
            s.upload(f, np.concatenate(a), np.concatenate(index) if f == 'mesh' else None)
        calls = []
        for part in seq + ([solid] if floor else []):
            c = []
            back = len(calls) == 4
            for p in part:
                if back and p.fmt == 'mesh':
                    p.first, p.n = flip[id(p)]
                if not p.n:
                    continue
                if c and c[-1][4] == (not p.clear) and c[-1][0] == p.fmt and c[-1][1] == p.state and c[-1][2] + c[-1][3] == p.first:
                    c[-1][3] += p.n
                else:
                    c.append([p.fmt, p.state, p.first, p.n, not p.clear])
            calls.append(c)
        lit = any(p.fmt == 'mesh' for p in L)
        clear = any(p.fmt == 'mesh' and p.state[2] for p in L)
        progs = [*by, *(('whole',) if lit else ()), *(('clear', 'hind') if clear else ())]
        lamps = sorted(s.lamps, key=lambda q: -sum(q[3:6]))[:4]
        lamp = np.zeros((4, 4), 'f4'), np.zeros((4, 3), 'f4')
        for j, q in enumerate(lamps):
            lamp[0][j], lamp[1][j] = (*q[:3], q[6]), q[3:6]
        for f_ in progs:
            if 'lampP' in s.prog[f_]:
                s.prog[f_]['lampP'].write(lamp[0].tobytes())
                s.prog[f_]['lampC'].write(lamp[1].tobytes())
                s.prog[f_]['lamps'] = float(len(lamps))
        s.noise.use(7)
        s.T = T
        cast = [grown(p) if p.fmt == 'mesh' else p.arr[:, 3:6] for p in L if p.cast]
        cast = [a for a in cast if len(a)]
        look, reach = cam['p'] + cam['F'] * cam['z'], max(22., 1.6 * cam['z'])                      # only what is near the thing in focus throws a shadow
        cast = [a for a in cast if np.linalg.norm(np.clip(look, a.min(0), a.max(0)) - look) < reach]
        nsh = (8 if N in (8, 16) and Hh <= 700 else max(4, min(N, 16))) if lit and cast else 0        # drafts: always the same 8, or the shadow flickers
        maps = s.shadow_maps(cast, nsh, world, 1024 if Hh > 700 else 640) if nsh else []
        T.sum.use()
        T.sum.clear()
        k = np.arange(N) + .5
        rr, ph = np.sqrt(k / N), k * GOLD
        sky = lin(np.array(world['sky']))
        haze = (*(sky[1][:3]), world['haze'])
        # exposure is open just before this moment, things move from their old to their new place
        when = moments(N)
        for i in range(N):
            m = when[i] if moving and shutter > 0 else 1.
            mixt = 1 - shutter * (1 - m) if moving else 1.
            c = at(t - (1 - mixt) * dt) if moving else cam
            F, R, U, w, h, fd = c['F'], c['R'], c['U'], c['w'], c['h'], c['z']
            a = c['a'] if focus_blur else 0.
            lx, ly = a * rr[i] * math.cos(ph[i]), a * rr[i] * math.sin(ph[i])
            eye = c['p'] + R * lx + U * ly
            V = np.eye(4)
            V[0, :3], V[1, :3], V[2, :3] = R, U, -F
            V[:3, 3] = -V[:3, :3] @ eye
            jx, jy = ((i * .7548777 + .5) % 1 - .5) * 2 / W, ((i * .5698403 + .5) % 1 - .5) * 2 / Hh
            n, f = .12, 400.
            Pm = np.array([[1 / w, 0, -lx / fd / w + jx, 0], [0, 1 / h, -ly / fd / h + jy, 0], [0, 0, -(f + n) / (f - n), -2 * f * n / (f - n)], [0, 0, -1, 0]])
            M = Pm @ V
            q = math.sqrt(-2 * math.log(((i * .618034 + .37) % 1) * .98 + .01)) * .5
            jr, ju = R * q * math.cos(ph[i] * 1.31 + 2), U * q * math.sin(ph[i] * 1.31 + 2)
            T.one.use()
            T.one.clear(depth=1.)
            g.disable(moderngl.DEPTH_TEST | moderngl.BLEND)
            s.set(s.post['sky'], F=F, R=R * w, U=U * h, top=sky[0][:3], mid=sky[1][:3], low=sky[2][:3], sky_coc=a / fd * W / (2 * w) / 100)
            s.full['sky'].render()
            g.enable(moderngl.DEPTH_TEST | moderngl.BLEND)
            com = dict(M=M, eye=eye, mixt=mixt, jr=jr, ju=ju, flat_view=0., haze=haze, clipz=-1e9, vr=R, vu=U, lens=(a / fd * W / (2 * w) / 100, fd, world['haze_from'], W / (2 * w) / 100))
            for f_ in progs:
                s.set(s.prog[f_], **com)
            if 'puff' in by or clear:
                sun = maps[(i * 5 + 3) % nsh][1] if nsh else unit(np.array(world['sun'], float))
                ground = s.ground or (-1e9, sky[2][:3], (0, 0, 0, 0), 0.)
                for f_ in ('puff', 'clear'):
                    s.set(s.prog[f_], sun=sun, sun_col=lin(world['sun_color'])[:3] * world['sun_power'], sky_top=lin(world['fill'][0])[:3], sky_low=lin(world['fill'][1])[:3], ambient=world['ambient'], noise=7, back=4, deep=5, hind=6, clip=(n, f), jit=(i * .618034 + .31) % 1, top=sky[0][:3], mid=sky[1][:3], low=sky[2][:3], floorz=ground[0], floorc=ground[1], floorl=ground[2], floorg=ground[3])
                s.clock = t
            if lit:
                for p in (s.prog['mesh'], s.prog['whole']):
                    s.set(p, sky_top=lin(world['fill'][0])[:3], sky_low=lin(world['fill'][1])[:3], sun_col=lin(world['sun_color'])[:3] * world['sun_power'], ambient=world['ambient'], shadows=float(nsh > 0))
                    if nsh:
                        A = maps[(i * 5 + 3) % nsh]
                        s.set(p, sunM=A[0], sun=A[1], skyM=A[3], sky_dir=A[4])
                        s.shadow_tex = A[2], A[5]
                    else:
                        s.set(p, sun=unit(np.array(world['sun'], float)), sky_dir=Z)
                        s.shadow_tex = s.nosh, s.nosh
            if floor:
                z0 = floor[0].mirror
                r = .012 * rr[i]
                nn = unit(np.array([r * math.cos(ph[i] * 1.7), r * math.sin(ph[i] * 1.7), 1.]))
                o = np.array([*(c['p'] + F * fd)[:2], z0])
                Q = np.eye(4)
                Q[:3, :3] -= 2 * np.outer(nn, nn)
                Q[:3, 3] = 2 * nn * (nn @ o)
                for f_ in progs:
                    s.set(s.prog[f_], M=M @ Q, eye=(Q @ np.array([*eye, 1]))[:3], clipz=z0 + .003)
                s.run([q for q in calls[4] if q[1][3] != 'dry'], False)
                s.run([q for q in calls[2] if q[0] != 'dot' and q[1][3] != 'dry' and not (q[0] == 'mesh' and q[1][2])], True)
                for f_ in progs:
                    s.set(s.prog[f_], **com)
                s.run(calls[0], False)
            s.run(calls[1], False)
            s.run(calls[2], True)
            if hud:
                g.disable(moderngl.DEPTH_TEST)
                O = np.diag([2 / 14.222222, 2 / 14.222222 * W / Hh, 0., 1.])
                O[0, 3], O[1, 3] = jx, jy
                for f_ in progs:
                    s.set(s.prog[f_], M=O, flat_view=1., eye=(0, 0, 1), jr=X * q * math.cos(ph[i] * 1.31 + 2), ju=Y * q * math.sin(ph[i] * 1.31 + 2), vr=X, vu=Y)
                s.run(calls[3], True)
            T.sum.use()
            g.disable(moderngl.DEPTH_TEST)
            g.enable(moderngl.BLEND)
            g.blend_func = moderngl.ONE, moderngl.ONE
            T.one.color_attachments[0].use(0)
            T.one.color_attachments[1].use(1)
            s.set(s.post['copy'], a=0, b=1, k=1. / N)
            s.full['copy'].render()
        g.disable(moderngl.BLEND)
        for i, q in enumerate(T.sum.color_attachments):
            if i:
                q.build_mipmaps()
                q.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            q.use(i)
        T.hdr.use()
        s.set(s.post['spread'], a=0, b=1, z=2, gap=1.9 / math.sqrt(N))
        s.full['spread'].render()
        return T

    shadow_tex, pinning = None, False

    def run(s, calls, blend_only):
        g = s.g
        for fmt, (blend, mid, pic, st), first, n, opaque in calls:
            if fmt == 'mesh' and pic:
                s.bend(pic, first, n)
                continue
            whole = fmt == 'mesh' and not blend_only and not mid and st[3] > 1 and not st[4]
            p = s.prog['whole' if whole else fmt]
            g.blend_func = {'over': (moderngl.ONE, moderngl.ONE_MINUS_SRC_ALPHA), 'add': (moderngl.ONE, moderngl.ONE), 'screen': (moderngl.ONE, moderngl.ONE_MINUS_SRC_COLOR), 'multiply': (moderngl.DST_COLOR, moderngl.ONE_MINUS_SRC_ALPHA)}[blend]
            s.depth(not blend_only or opaque)
            (g.disable if whole else g.enable)(moderngl.BLEND)
            s.set(p, add=float(blend == 'add'), has_mask=0., mask=0)
            if mid:
                q = s.masks[mid[0]]
                q[2][1].color_attachments[0].use(0)
                s.set(p, has_mask=2. if mid[1] else 1., maskM=q[1])
            if pic:
                pic[1].use(1)
                s.set(p, pic=1, op=st[0], gain=st[1], srgb=st[2], shift=st[3])
            if fmt == 'mesh':
                s.shadow_tex[0].use(2)
                s.shadow_tex[1].use(3)
                s.set(p, sh_sun=2, sh_sky=3, mat=st[0], lines=st[1], line_col=st[2], reveal=st[3], refl=st[4])
            s.vao['whole' if whole else fmt].render(vertices=n, first=first)
        s.depth(True)
        g.enable(moderngl.BLEND)

    def bend(s, q, first, n):
        """One body of glass or water: a copy of the picture so far, its back side, then its front that bends the light between both."""
        g, T = s.g, s.T
        _, _, index, spread, kind, tint, side, reveal = q
        g.copy_framebuffer(T.back, T.one)
        s.depth(True)
        g.disable(moderngl.BLEND)
        if not kind:
            T.hind.use()
            T.hind.clear(depth=1.)
            s.set(s.prog['hind'], side=float(side), reveal=reveal)
            s.vao['hind'].render(vertices=n, first=first)
        T.one.use()
        for i, t in ((4, T.back.color_attachments[0]), (5, T.back.depth_attachment), (6, T.hind.color_attachments[0]), (7, s.noise)):
            t.use(i)
        s.set(s.prog['clear'], opt=(index, spread, kind, s.clock % 1000.), tint=tint[:3], milk=tint[3], side=float(side), reveal=reveal)
        s.vao['clear'].render(vertices=n, first=first)
        g.enable(moderngl.BLEND)

    def depth(s, on):
        s.g.fbo.depth_mask = on

    def finish(s, T, look, t):
        """Glow, colours, grain. Gives the picture as an array, top line first."""
        g = s.g
        a = T.hdr.color_attachments[0]
        T.glow.use()
        a.use(0)
        s.set(s.post['bloom'], a=0, cut=look['glow_from'])
        s.full['bloom'].render()
        b = T.glow.color_attachments[0]
        b.build_mipmaps()
        b.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        T.out.use()
        a.use(0)
        b.use(1)
        s.set(s.post['grade'], a=0, b=1, g=(look['exposure'], look['contrast'], look['saturation'], look['glow']), g2=(look['vignette'], look['grain'], look['fringe'], 1 - look['black']), tint=look['tint'], bias=(math.log2(T.H / 1080) + 1., 0.), seed=float(int(t * 60) % 997))
        s.full['grade'].render()
        return np.frombuffer(T.out.read(components=3, alignment=1), np.uint8).reshape(T.H, T.W, 3)[::-1]


