"""Solid things: surfaces, bodies, 3D models, dust, floors, screens and a car. All are Manim objects: shift, rotate, scale, animate, FadeIn work."""
import math
import numpy as np
from manim import DOWN, LEFT, RIGHT, UP, Animation, Group, ImageMobject, ManimColor, Mobject, VMobject, linear, smooth
from .shapes import lines_of, triangles

X, Y, Z = np.eye(3)
rgba = lambda c, o=1.: np.array([*ManimColor(c).to_rgb(), o], float)

# roughness, metal, clear coat, own light
MATERIALS = {
    'matte': dict(rough=.85, metal=0., coat=0.),
    'satin': dict(rough=.42, metal=0., coat=0.),
    'gloss': dict(rough=.35, metal=0., coat=.8),
    'paint': dict(rough=.38, metal=.25, coat=1.),
    'metal': dict(rough=.28, metal=1., coat=0.),
    'glass': dict(rough=.08, metal=0., coat=1.),
    'rubber': dict(rough=.8, metal=0., coat=0.),
    'clear': dict(rough=.03, metal=0., coat=1., bend=1.52, tint=(.10, .03, .05)),                                   # glass that bends the light behind it
    'prism': dict(rough=.02, metal=0., coat=1., bend=1.72, tint=(.05, .02, .03), spread=.05),                       # heavy glass: also splits it into colours
    'diamond': dict(rough=.02, metal=0., coat=1., bend=2.42, tint=(.01, .01, .01), spread=.044),
    'water': dict(rough=.03, metal=0., coat=1., bend=1.333, tint=(.45, .12, .06)),
    'pool': dict(rough=.05, metal=0., coat=1., bend=1.333, tint=(.55, .13, .08), sheet=1),                          # the surface of clear water, one sees the ground
    'sea': dict(rough=.05, metal=0., coat=1., bend=1.333, tint=(.45, .10, .07), sheet=2),
    'glow': dict(rough=1., metal=0., coat=0., light=2.5),
}


def along(P):
    """0 to 1 along the longest side: a body without its own coordinates grows this way in Reveal."""
    uv = np.zeros((len(P), 2))
    if len(P):
        k = int(np.ptp(P, 0).argmax())
        uv[:, 0] = (P[:, k] - P[:, k].min()) / max(np.ptp(P[:, k]), 1e-9)
    return uv


class Mesh(Mobject):
    """Triangles with one colour or a colour for every point."""

    def __init__(s, points, faces, uv=None, color='#8FB4D9', opacity=1., material='satin', smooth=True, cast=True, lines=(0, 0), line_width=1.3, line_color='#FFFFFF', line_opacity=.5, **k):
        s._pts, s.faces, s.smooth, s.cast, s.reveal, s.mirror = np.asarray(points, float), np.asarray(faces, int).reshape(-1, 3), smooth, cast, 1., 0.
        s.uv = along(s._pts) if uv is None else np.asarray(uv, float)
        s.look = {'rough': .45, 'metal': 0., 'light': 0., 'coat': 0., 'lines': lines, 'line_width': line_width, 'line_color': rgba(line_color, line_opacity), 'world_lines': 0.}
        s.look.update(MATERIALS[material] if isinstance(material, str) else material)
        s.rgba = rgba(color, opacity)[None]
        super().__init__(**k)
        s._n = None

    def reset_points(s):
        s.points = s._pts.copy()

    generate_points = init_colors = lambda s: s

    def normals(s):
        P, F = s.points, s.faces
        key = hash(P.tobytes())
        if getattr(s, '_n', None) and s._n[0] == key:
            return s._n[1]
        n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        if s.smooth:
            v = np.stack([np.bincount(F.reshape(-1), np.repeat(n[:, k], 3), len(P)) for k in range(3)], 1)
            n = v
        n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        s._n = key, n
        return n

    def closed(s):
        """1 or -1 for a body without holes (the sign says where its normals point), 0 for an open surface."""
        if getattr(s, '_shut', None) and s._shut[0] == id(s.faces):
            return s._shut[1]
        F = s.faces
        E = np.sort(np.concatenate([F[:, :2], F[:, 1:], F[:, ::2]]), 1)
        v = 0
        if len(F) and (np.unique(E[:, 0] * (len(s.points) + 1) + E[:, 1], return_counts=True)[1] == 2).all():
            P = s.points - s.points.mean(0)
            v = int(np.sign((P[F[:, 0]] * np.cross(P[F[:, 1]], P[F[:, 2]])).sum()))
        s._shut = id(s.faces), v
        return v

    def set_color(s, color='#FFFFFF', family=True, **k):
        s.rgba = rgba(color, s.rgba[0, 3])[None]
        [q.set_color(color, family) for q in s.submobjects if family]
        return s

    def set_opacity(s, o, family=True):
        s.rgba = s.rgba.copy()
        s.rgba[:, 3] = o
        [q.set_opacity(o) for q in s.submobjects if family]
        return s

    def color_by(s, value, colors):
        """A colour run: value(points) or a list of numbers, from the lowest to the highest."""
        v = np.asarray(value(s.points) if callable(value) else value, float)
        lo, hi = getattr(s, 'span', None) or (v.min(), v.max())
        x = np.clip((v - lo) / max(hi - lo, 1e-9), 0, 1) * (len(colors) - 1)
        C = np.array([rgba(c, s.rgba[0, 3]) for c in colors])
        i = np.minimum(x.astype(int), len(C) - 2)
        s.rgba = C[i] + (C[i + 1] - C[i]) * (x - i)[:, None]
        return s

    def fade(s, darkness=.5, family=True):
        s.rgba = s.rgba * [1, 1, 1, 1 - darkness]
        [q.fade(darkness) for q in s.submobjects if family]
        return s

    def fade_to(s, color, alpha, family=True):
        s.rgba = s.rgba * (1 - alpha) + rgba(color) * alpha
        return s

    def interpolate_color(s, a, b, alpha):
        A, B = a.rgba, b.rgba
        s.rgba = A * (1 - alpha) + B * alpha
        s.reveal = a.reveal * (1 - alpha) + b.reveal * alpha

    def align_points_with_larger(s, other):
        raise ValueError('A mesh can only change into a mesh with the same points. Use FadeTransform.')

    def get_color(s):
        return ManimColor(np.clip(s.rgba[0, :3], 0, 1))


class Reveal(Animation):
    """A surface or body grows along its first direction. away=True takes it away again."""

    def __init__(s, mob, away=False, run_time=1.6, rate_func=smooth, **k):
        s.away = away
        super().__init__(mob, run_time=run_time, rate_func=rate_func, remover=away, **k)

    def _setup_scene(s, scene):
        """In a group of animations everything is in the scene from the first moment: stay hidden until it is your turn."""
        if not s.away:
            s.interpolate_mobject(0.)
        super()._setup_scene(scene)

    def interpolate_mobject(s, a):
        v = s.rate_func(a)
        for m in s.mobject.get_family():
            if isinstance(m, Mesh):
                m.reveal = 1 - v if s.away else v


def grid_faces(nu, nv):
    i, j = np.meshgrid(np.arange(nu), np.arange(nv), indexing='ij')
    a = (i * (nv + 1) + j).reshape(-1)
    b, c, d = a + 1, a + nv + 1, a + nv + 2
    return np.concatenate([np.stack([a, c, b], 1), np.stack([b, c, d], 1)])


class Sheet(Mesh):
    """A smooth surface. func(u, v) gets whole arrays and gives x, y, z. Fast enough to change in every picture: sheet.morph(new_func)."""

    def __init__(s, func, u=(-3, 3), v=(-3, 3), res=(90, 90), colors=None, by='z', grid=(12, 12), **k):
        nu, nv = res
        U, V = np.meshgrid(np.linspace(*u, nu + 1), np.linspace(*v, nv + 1), indexing='ij')
        s.U, s.V, s.colors, s.by = U.reshape(-1), V.reshape(-1), colors, by
        t = np.stack([(s.U - u[0]) / (u[1] - u[0]), (s.V - v[0]) / (v[1] - v[0])], 1)
        super().__init__(s.calc(func), grid_faces(nu, nv), t, lines=grid or (0, 0), **k)
        s.back = np.eye(4)
        s.paint_run()

    def calc(s, f):
        q = f(s.U, s.V)
        return np.stack([np.broadcast_to(np.asarray(x, float), s.U.shape) for x in q], 1)

    def paint_run(s, P=None):
        if s.colors:
            P = s.points if P is None else P
            s.color_by(P[:, 'xyz'.index(s.by)] if s.by in ('x', 'y', 'z') else s.by(s.U, s.V), s.colors)

    def morph(s, func):
        """New heights, at the same place."""
        P = s.calc(func)
        s.points = P + s.offset
        s.paint_run(P)
        return s

    offset = np.zeros(3)

    def shift(s, *v):
        s.offset = s.offset + sum(np.asarray(q, float) for q in v)
        return super().shift(*v)


def Heights(f, x=(-4, 4), y=(-4, 4), colors=('#10306B', '#2F8FD8', '#F2F6FF', '#FFC53D'), **k):
    """z = f(x, y) as a surface over the floor."""
    s = Sheet(lambda a, b: (a, b, f(a, b)), x, y, colors=list(colors), **k)
    return s


def lathe(profile, n=64, **k):
    """A body turned on a lathe: profile = [(radius, height), ...] about the Z axis."""
    P = np.asarray(profile, float)
    a = np.linspace(0, 2 * np.pi, n + 1)
    Q = np.stack([P[:, None, 0] * np.cos(a), P[:, None, 0] * np.sin(a), np.repeat(P[:, None, 1], n + 1, 1)], 2).reshape(-1, 3)
    u, v = np.meshgrid(np.linspace(0, 1, len(P)), np.linspace(0, 1, n + 1), indexing='ij')
    m = Mesh(Q, grid_faces(len(P) - 1, n), np.stack([u.reshape(-1), v.reshape(-1)], 1), **k)
    return weld(m)


def weld(m):
    """Points at the same place become one, so light runs softly over seams."""
    _, first, inv = np.unique(np.round(m.points, 6), axis=0, return_index=True, return_inverse=True)
    F = inv.reshape(-1)[m.faces]
    m.points, m.uv = m.points[first], m.uv[first]
    m.faces = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    m._pts, m._n = m.points.copy(), None
    return m


def bevel(r, a, b, n=5, sharp=False):
    t = np.linspace(0, np.pi / 2, n)
    return [(a - r + r * np.sin(q), b - r + r * np.cos(q)) for q in t]


def Ball(radius=1., n=48, **k):
    t = np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1)
    m = lathe(np.stack([radius * np.cos(t), radius * np.sin(t)], 1), n, **k)
    m.true_n = m.points / radius
    return m


def Rod(radius=.5, height=1., round=.04, n=48, **k):
    """A cylinder standing on Z, centre in the middle, soft edges."""
    r = min(round, radius * .9, height * .45)
    top = bevel(r, radius, height / 2)
    return lathe([(0, height / 2), *top, *[(a, -b) for a, b in reversed(top)], (0, -height / 2)][::-1], n, **k)


def Ring(radius=1., thick=.2, n=64, **k):
    t = np.linspace(0, 2 * np.pi, 25)
    return lathe(np.stack([radius + thick * np.cos(t), thick * np.sin(t)], 1), n, **k)


def Tube(curve, radius=.06, n=12, samples=120, **k):
    """A round tube along a curve: a function of 0..1 or a Manim curve."""
    if isinstance(curve, VMobject):
        P = np.vstack(lines_of(curve))
    else:
        P = np.array([curve(t) for t in np.linspace(0, 1, samples)], float)
    P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]]
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    a = np.cross(T[0], Z if abs(T[0][2]) < .9 else X)
    A = []
    for t in T:
        a = a - t * (a @ t)
        a = a / np.linalg.norm(a)
        A.append(a)
    A = np.array(A)
    B = np.cross(T, A)
    q = np.linspace(0, 2 * np.pi, n + 1)
    Q = (P[:, None] + radius * (A[:, None] * np.cos(q)[None, :, None] + B[:, None] * np.sin(q)[None, :, None])).reshape(-1, 3)
    u, v = np.meshgrid(np.linspace(0, 1, len(P)), np.linspace(0, 1, n + 1), indexing='ij')
    return Mesh(Q, grid_faces(len(P) - 1, n), np.stack([u.reshape(-1), v.reshape(-1)], 1), **k)


def Box(size=(1, 1, 1), *more, round=.06, n=5, **k):
    """A block with soft edges: Box((3, 2, 1)), Box(3, 2, 1) or Box(2) for a cube."""
    if np.isscalar(size):
        size = [size, *more] if len(more) == 2 else [size] * 3
    else:                                                                   # Box((3, 2, 1), .05): the second number is the round edge
        round, n = (*more, *(round, n)[len(more):])
    a, b, c = np.array(size, float) / 2
    r = min(round, a * .95, b * .95, c * .95)
    t = np.linspace(0, 1, n)
    # a cube sphere whose corners are pulled apart
    P, F = [], []
    e = np.r_[-1 - 0 * t[::-1], 1 + 0 * t]
    ang = np.r_[-np.pi / 4 + np.pi / 4 * t * 1., 0 + np.pi / 4 * t]
    for ax in range(3):
        for s in (-1, 1):
            U, V = np.meshgrid(np.tan(ang), np.tan(ang), indexing='ij')
            D = np.zeros((*U.shape, 3))
            D[..., ax], D[..., (ax + 1) % 3], D[..., (ax + 2) % 3] = s, U, V
            D /= np.linalg.norm(D, axis=-1, keepdims=True)
            S = np.zeros_like(D)
            S[..., ax] = s
            S[..., (ax + 1) % 3] = e[:, None]
            S[..., (ax + 2) % 3] = e[None, :]
            f = grid_faces(len(ang) - 1, len(ang) - 1)
            F.append((f if s > 0 else f[:, ::-1]) + sum(len(p) for p in P))
            P.append((S * (np.array([a, b, c]) - r) + D * r).reshape(-1, 3))
    return weld(Mesh(np.vstack(P), np.vstack(F), **k))


def Extrude(shape, depth=.3, **k):
    """A flat Manim shape or formula gets thickness: solid letters, gears, logos. Flat edges stay crisp."""
    G = Group()
    for m in shape.get_family():
        if not len(m.points):
            continue
        L = lines_of(m)
        t = triangles(L, None)
        if not t:
            continue
        P, I, (sizes, _), (n, _) = t
        q = n * depth / 2
        I = I.reshape(-1, 3)
        if np.cross(P[I[0, 1]] - P[I[0, 0]], P[I[0, 2]] - P[I[0, 0]]) @ n < 0:
            I = I[:, ::-1]
        V, F, at = [P + q, P - q], [I, I[:, ::-1] + len(P)], 0
        base = 2 * len(P)
        for z in sizes:
            R = P[at:at + z]
            j = np.arange(z)
            V += [R + q, R - q]
            a, b, c, d = base + j, base + (j + 1) % z, base + z + j, base + z + (j + 1) % z
            F += [np.stack([a, c, b], 1), np.stack([b, c, d], 1)]
            base += 2 * z
            at += z
        G.add(Mesh(np.vstack(V), np.vstack(F), **{'color': m.get_fill_color(), 'smooth': False, 'material': 'gloss', **k}))
    return G


def Model(path, height=None, color=None, material='satin', up='y', **k):
    """A 3D model from a file (glb, gltf, obj, stl, ply). Named parts: model.parts['wheel_front']. up='z' for CAD files."""
    import trimesh
    S = trimesh.load(path, force='scene')
    G = Group()
    G.parts = {}
    for node in S.graph.nodes_geometry:
        M, name = S.graph[node]
        g = S.geometry[name]
        if not hasattr(g, 'faces'):
            continue
        P = trimesh.transformations.transform_points(g.vertices, M)
        if up == 'y':
            P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
        c, mat = color, dict(MATERIALS[material] if isinstance(material, str) else material)
        o = 1.
        v = g.visual
        q = getattr(v, 'material', None)
        if c is None and q is not None:
            f = getattr(q, 'baseColorFactor', None)
            f = getattr(q, 'main_color', None) if f is None else f
            if f is not None:
                f = np.asarray(f, float) / (255 if np.max(f) > 1 else 1)
                c, o = ManimColor(f[:3]), float(f[3]) if len(f) > 3 else 1.
            if getattr(q, 'roughnessFactor', None) is not None:
                mat['rough'] = float(q.roughnessFactor)
            if getattr(q, 'metallicFactor', None) is not None:
                mat['metal'] = float(q.metallicFactor)
        m = Mesh(P, g.faces, color=c or '#AEB9C8', opacity=o, material=mat, **k)
        if len(g.faces) < 200000:
            # soft light on round parts, hard edges where the angle is large
            m = crease(m)
        G.add(m)
        G.parts[str(node)] = m
    G.move_to([0, 0, 0])
    if height:
        G.scale(height / max(np.ptp(np.vstack([m.points for m in G])[:, 2]), 1e-9))
    return G


def crease(m, deg=38):
    """Hard edges keep their edge: faces that meet at more than this angle do not share their light."""
    weld(m)
    P, F = m.points, m.faces
    n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    lim, new, out = math.cos(math.radians(deg)), {}, F.copy()
    V, U = [], []
    for f in range(len(F)):
        for c in range(3):
            L = new.setdefault(F[f, c], [])
            for i, (q, _) in enumerate(L):
                if q @ n[f] > lim:
                    out[f, c] = L[i][1]
                    break
            else:
                L.append((n[f], len(V)))
                out[f, c] = len(V)
                V.append(P[F[f, c]])
                U.append(m.uv[F[f, c]])
    m.points, m.uv, m.faces, m._n = np.array(V), np.array(U), out, None
    m._pts = m.points.copy()
    return m


def Floor(z=0., size=700., color='#0B1B33', grid=1., line='#3C7FC4', line_opacity=.55, mirror=.0, material='matte'):
    """The ground (XY plane) with a grid. mirror 0 to .6: things reflect in it."""
    h = size / 2
    n = 8
    m = Sheet(lambda u, v: (u, v, u * 0 + z), (-h, h), (-h, h), (n, n), color=color, material=material, grid=None)
    m.look.update(lines=(1 / grid, 1 / grid) if grid else (0, 0), line_color=rgba(line, line_opacity), world_lines=1.)
    m.mirror, m.cast = mirror, False
    m.look['rough'] = 1.
    m.is_floor = True
    return m


class Dust(Mobject):
    """Points of light in the air. Out of focus they become the round spots of a cinema lens."""

    def __init__(s, n=250, box=((-16, 16), (-6, 40), (-2, 9)), size=.03, colors=('#38D6FF', '#FFC53D', '#F2F6FF'), glow=(1.5, 6), keep_out=(), seed=1, opacity=1., **k):
        g = np.random.default_rng(seed)
        b = np.array(box, float)
        P = b[:, 0] + g.random((n, 3)) * (b[:, 1] - b[:, 0])
        for c, r in keep_out:
            P = P[np.linalg.norm(P - np.asarray(c), axis=1) > r]
        s._pts, n = P, len(P)
        s.size = size * (.6 + .8 * g.random(n))
        c = np.array([rgba(q) for q in colors])[g.integers(0, len(colors), n)]
        c[:, :3] = c[:, :3] ** 2.2 * g.uniform(*glow, n)[:, None]
        s.c, s.opacity, s.rgba = c, opacity, np.ones((1, 4))
        super().__init__(**k)

    def reset_points(s):
        s.points = s._pts.copy()

    generate_points = init_colors = lambda s: s

    def array(s):
        if s.opacity < .004 or not len(s.points):
            return None
        q = np.array([(-1, -1), (1, -1), (-1, 1), (-1, 1), (1, -1), (1, 1)], 'f4')
        a = np.empty((len(s.points), 6, 10), 'f4')
        a[:, :, 0:3], a[:, :, 3], a[:, :, 4:8], a[:, :, 8:10] = s.points[:, None], s.size[:, None], s.c[:, None], q
        a[:, :, 7] *= s.opacity
        return a.reshape(-1, 10)

    def set_opacity(s, o, family=True):
        s.opacity = o
        return s

    def fade(s, darkness=.5, family=True):
        s.opacity *= 1 - darkness
        return s

    def interpolate_color(s, a, b, alpha):
        s.opacity = a.opacity * (1 - alpha) + b.opacity * alpha


class Screen(Mobject):
    """A frame that shows what a second camera sees, or a film. Stands in space like any other board, or in the picture (scene.pin)."""

    def __init__(s, camera=None, width=4., aspect=16 / 9, gain=1., **k):
        s.source, s.texture, s.fill_opacity, s.cine_gain, s.w, s.asp = camera, None, 1., gain, width, aspect
        super().__init__(**k)

    def reset_points(s):
        w, h = s.w / 2, s.w / s.asp / 2
        s.points = np.array([(-w, h, 0), (w, h, 0), (-w, -h, 0), (w, -h, 0)], float)

    generate_points = init_colors = lambda s: s

    def set_opacity(s, o, family=True):
        s.fill_opacity = o
        return s

    def fade(s, darkness=.5, family=True):
        s.fill_opacity *= 1 - darkness
        return s

    def interpolate_color(s, a, b, alpha):
        s.fill_opacity = a.fill_opacity * (1 - alpha) + b.fill_opacity * alpha

    def __deepcopy__(s, memo):                             # the camera and the graphics memory are shared, not copied
        import copy
        q = s.__class__.__new__(s.__class__)
        memo[id(s)] = q
        for k, v in s.__dict__.items():
            setattr(q, k, v if k in ('source', 'texture') else copy.deepcopy(v, memo))
        return q


class Film(ImageMobject):
    """A video as a layer: film = Film('clip.mp4', height=4). It plays with the time of the scene."""

    def __init__(s, path, height=4., start=0., loop=False, speed=1., **k):
        import av
        s.path_, s.at, s.loop, s.speed, s.shown = str(path), start, loop, speed, -1.
        s.box = av.open(s.path_)
        s.stream = s.box.decode(video=0)
        s.cur = next(s.stream)
        super().__init__(s.cur.to_ndarray(format='rgb24'), **k)
        s.height = height
        s.add_updater(lambda m, dt: m.play_on(dt))

    def play_on(s, dt):
        import av
        s.at += dt * s.speed
        new = None
        while float(s.cur.time or 0) < s.at - 1e-4:
            try:
                s.cur = next(s.stream)
                new = s.cur
            except (StopIteration, av.error.EOFError):
                if not s.loop:
                    break
                s.box = av.open(s.path_)
                s.stream = s.box.decode(video=0)
                s.at = 0.
                s.cur = new = next(s.stream)
        if new is not None:
            o = s.pixel_array[:, :, 3].copy()
            s.pixel_array[:, :, :3] = new.to_ndarray(format='rgb24')
            s.pixel_array[:, :, 3] = o

    def __deepcopy__(s, memo):
        import copy
        q = s.__class__.__new__(s.__class__)
        memo[id(s)] = q
        for k, v in s.__dict__.items():
            setattr(q, k, v if k in ('box', 'stream', 'cur') else copy.deepcopy(v, memo))
        return q


# ---- a car, true proportions: 4.3 m long, wheels 0.64 m high
def loft(stations, n=40, power=2.6, **k):
    """A skin over cross-sections: (x, half width, bottom, top, how square)."""
    a = np.linspace(0, 2 * np.pi, n + 1)
    P = []
    for x, w, lo, hi, *q in stations:
        e = 2 / (q[0] if q else power)
        c, s = np.cos(a), np.sin(a)
        P.append(np.stack([np.full(n + 1, x), w * np.sign(c) * np.abs(c) ** e, (lo + hi) / 2 + (hi - lo) / 2 * np.sign(s) * np.abs(s) ** e], 1))
    P = [np.repeat(P[0].mean(0)[None], n + 1, 0), *P, np.repeat(P[-1].mean(0)[None], n + 1, 0)]
    Q = np.array(P)
    u, v = np.meshgrid(np.linspace(0, 1, len(Q)), np.linspace(0, 1, n + 1), indexing='ij')
    return weld(Mesh(Q.reshape(-1, 3), grid_faces(len(Q) - 1, n), np.stack([u.reshape(-1), v.reshape(-1)], 1), **k))


def smooth_rows(rows, m=5):
    from scipy.interpolate import PchipInterpolator
    R = np.array(rows, float)
    x = np.concatenate([np.linspace(a, b, m, endpoint=False) for a, b in zip(R[:-1, 0], R[1:, 0])] + [[R[-1, 0]]])
    return np.column_stack([x, *[PchipInterpolator(R[:, 0], R[:, i])(x) for i in range(1, R.shape[1])]])


def Wheel(radius=.32, width=.22, spokes=5, rim='#C9D2DE', tyre='#14161A'):
    """A wheel that stands on the ground and rolls along X; its axle lies along Y, its centre at (0, 0, 0)."""
    G = Group()
    r, w = radius, width / 2
    c = .22 * r
    G.add(lathe([(r * .66, -w * .9), (r - c * .5, -w), (r, -w + c * .55), (r, w - c * .55), (r - c * .5, w), (r * .66, w * .9)], 60, color=tyre, material='rubber'))
    G.add(lathe([(r * .60, -w * .92), (r * .68, -w * .92), (r * .68, w * .92), (r * .60, w * .92), (r * .60, -w * .92)], 60, color=rim, material='satin', smooth=False))
    G.add(Rod(r * .15, width * .84, .015, 32, color=rim, material='satin'))
    G.add(Rod(r * .61, width * .3, .005, 48, color='#1B1F26', material='matte'))
    for q in (-1, 1):
        for i in range(spokes):                                             # two arms that run apart towards the rim
            for t in (-1, 1):
                b = Box((r * .56, r * .10, width * .14), round=.018, n=3, color=rim, material='satin').shift([r * .36, 0, 0]).rotate(t * .16, axis=Z, about_point=np.array([r * .02, 0, 0]))
                b.shift([0, 0, q * w * .78])
                G.add(b.rotate(2 * np.pi * i / spokes, axis=Z, about_point=np.zeros(3)))
    G.rotate(np.pi / 2, axis=X, about_point=np.zeros(3))
    G.radius = radius
    G.spin = 0.
    return G


class Car(Group):
    """A small modern car that looks along +X and stands on z = 0. car.drive(path) rolls it without slipping. scale: units in a metre."""

    def __init__(s, color='#E5383B', scale=1., **k):
        super().__init__(**k)
        body = smooth_rows([(-2.13, .56, .42, .72), (-2.05, .74, .30, .90), (-1.6, .86, .22, .98), (-.9, .89, .20, .96), (0, .90, .20, .93), (.9, .89, .20, .90), (1.5, .85, .21, .82), (1.95, .74, .26, .70), (2.13, .55, .34, .58)], 12)
        s.shell = loft([(*r, 4.2) for r in body], 80, color=color, material='paint')
        c = s.shell.points[s.shell.faces].mean(1)                            # holes for the wheels
        hole = (np.minimum(np.hypot(c[:, 0] - 1.28, c[:, 2] - .345), np.hypot(c[:, 0] + 1.28, c[:, 2] - .345)) < .385) & (np.abs(c[:, 1]) > .5)
        s.shell.faces = s.shell.faces[~hole]
        cab = smooth_rows([(-1.75, .60, .80, .93), (-1.45, .68, .80, 1.18), (-.95, .69, .80, 1.38), (-.3, .69, .80, 1.44), (.25, .68, .80, 1.38), (.75, .67, .78, 1.10), (1.15, .62, .76, .84)])
        s.glass = loft([(*r, 3.4) for r in cab], 48, color='#0E1B2A', material='glass')
        roof = smooth_rows([(-1.52, .52, 1.10, 1.165), (-1.40, .60, 1.16, 1.225), (-.95, .655, 1.31, 1.405), (-.3, .665, 1.37, 1.462), (.18, .63, 1.33, 1.41), (.32, .50, 1.33, 1.375)])
        s.roof = loft([(*r, 3.) for r in roof], 40, color=color, material='paint')
        s.add(s.shell, s.glass, s.roof)
        for y in (-1, 1):                                                   # posts between the windows, mirrors, lamps
            s.add(Tube(lambda t, y=y: np.array([-.42 + .02 * t, y * (.70 - .06 * t), .92 + .47 * t]), .028, 8, 8, color=color, material='paint'))
            s.add(Box((.10, .16, .11), .04, color=color, material='paint').move_to([.72, y * .90, .97]))
            s.add(Box((.10, .34, .10), .04, color='#EAF6FF', material='glow').rotate(-y * .42, axis=Z).move_to([1.99, y * .54, .60]))
            s.add(Box((.07, .34, .09), .03, color='#FF2A2A', material='glow').rotate(y * .28, axis=Z).move_to([-2.07, y * .52, .78]))
        s.add(Box((.06, .9, .12), .03, color='#101318', material='gloss').move_to([2.10, 0, .40]))
        s.wheels, s.arches = [], []
        for x in (1.28, -1.28):
            for y in (-1, 1):
                a = Group(lathe([(.352, -.07), (.352, .012), (.366, .02), (.402, .008), (.41, -.07)], 60, color=color, material='paint'), lathe([(.352, .0), (.352, -.32), (0, -.32)], 48, color='#07090C', material='matte'))
                for q in a:                                                  # the lip ends above the ground
                    m = q.points[q.faces].mean(1)
                    q.faces = q.faces[m[:, 1] > -.12]
                a.rotate(np.pi / 2, axis=X, about_point=np.zeros(3))
                if y > 0:
                    a.rotate(np.pi, axis=Z, about_point=np.zeros(3))
                a.shift([x, y * .885, .345])
                w = Wheel().shift([x, y * .80, .32])
                w.home = np.array([x, y * .80, .32])
                s.arches.append(a)
                s.wheels.append(w)
                s.add(a, w)
        s.size, s.yaw, s.pos, s.way = 1., 0., np.zeros(3), 0.
        if scale != 1:
            s.scale(scale, about_point=np.zeros(3))
            s.size = scale
        s.base = [m.points.copy() for m in s.get_family() if len(m.points)]
        s.steer = 0.
        s.owner = {}
        for i, w in enumerate(s.wheels):
            for m in w.get_family():
                s.owner[id(m)] = i

    def place(s, pos, yaw=0., way=None, steer=0., lean=0., pitch=0.):
        """Puts the car on the ground: yaw in radians, way = distance driven (turns the wheels), steer in radians."""
        s.pos, s.yaw, s.steer = np.asarray(pos, float), yaw, steer
        s.way = s.way if way is None else way
        k = s.size
        rot = lambda a, i, j: (lambda M: (M.__setitem__((i, i), math.cos(a)), M.__setitem__((j, j), math.cos(a)), M.__setitem__((i, j), -math.sin(a)), M.__setitem__((j, i), math.sin(a)), M)[-1])(np.eye(3))
        R = rot(yaw, 0, 1)
        B = R @ rot(pitch, 2, 0) @ rot(lean, 1, 2)
        spin = rot(s.way / (.32 * k), 2, 0)
        i = 0
        for m in s.get_family():
            if not len(m.points):
                continue
            P = s.base[i]
            i += 1
            w = s.owner.get(id(m))
            if w is None:
                m.points = (P - [0, 0, .32 * k]) @ B.T + [0, 0, .32 * k] + s.pos
            else:
                h = s.wheels[w].home * k
                m.points = ((P - h) @ (rot(steer if w < 2 else 0., 0, 1) @ spin).T + h) @ R.T + s.pos
        return s

    def __deepcopy__(s, memo):
        q = super().__deepcopy__(memo)
        q.owner = {}
        for i, w in enumerate(q.wheels):
            for m in w.get_family():
                q.owner[id(m)] = i
        return q


class Way:
    """A path measured by its length: at(x) gives the place and the direction after x units; before the begin and after the end it goes straight on.
    path: a Manim curve or a function of 0..1."""

    def __init__(s, path, n=1200):
        from scipy.ndimage import gaussian_filter1d
        if isinstance(path, VMobject):
            P = np.vstack([p if i == 0 else p[1:] for i, p in enumerate(lines_of(path))])
        else:
            P = np.array([path(t) for t in np.linspace(0, 1, 800)], float)
        d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        keep = np.r_[True, np.diff(d) > 1e-9]
        s.L = d[-1]
        s.S = np.linspace(0, s.L, n)
        s.P = np.stack([np.interp(s.S, d[keep], P[keep][:, i]) for i in range(3)], 1)
        T = np.gradient(s.P, axis=0)
        s.yaw = gaussian_filter1d(np.unwrap(np.arctan2(T[:, 1], T[:, 0])), 8, mode='nearest')
        s.bend = gaussian_filter1d(np.gradient(s.yaw, s.S), 20, mode='nearest')
        s.ends = [T[i] / np.linalg.norm(T[i]) for i in (0, -1)]

    def at(s, x):
        p = np.array([np.interp(x, s.S, s.P[:, i]) for i in range(3)])
        p = p + s.ends[0] * min(x, 0.) + s.ends[1] * max(x - s.L, 0.)
        return p, float(np.interp(x, s.S, s.yaw))

    def bend_at(s, x):
        return float(np.interp(x, s.S, s.bend, 0., 0.))


class Drive(Animation):
    """The car follows a path on the ground. The wheels roll exactly as far as it drives, the front wheels steer, the body leans.
    path: a Manim curve lying in the XY plane, or a function of 0..1. Also for Bus, Truck, Bicycle and Train (on track.path)."""

    def __init__(s, car, path, run_time=5., rate_func=smooth, **k):
        s.w = path if isinstance(path, Way) else Way(path)
        s.way0 = car.way
        super().__init__(car, run_time=run_time, rate_func=rate_func, **k)

    def begin(s):
        s.way0 = s.mobject.way
        super().begin()

    def interpolate_mobject(s, a):
        e, w, m = .004, s.w, s.mobject
        x, x1, x2 = (s.rate_func(min(max(q, 0), 1)) * w.L for q in (a, a - e, a + e))
        k, T = m.size, s.run_time
        v = (x2 - x1) / (2 * e * T) / k
        acc = (x2 - 2 * x + x1) / (e * T) ** 2 / k if e < a < 1 - e else 0.
        if hasattr(m, 'follow'):
            return m.follow(w, x, s.way0 + x, v, acc)
        p, yaw = w.at(x)
        bend = w.bend_at(x) * k
        m.place(p, yaw, s.way0 + x, math.atan(2.56 * bend), float(np.clip(.006 * v * v * bend, -.05, .05)), float(np.clip(-acc * .006, -.03, .03)))
