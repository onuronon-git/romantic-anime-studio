"""Vehicles besides the car, in metres: Truck, Bus, Train with Track, Bicycle, Plane, Boat, Rocket. All look along +X and stand on z = 0.
They move by true rules: wheels roll without slipping, rods follow the crank, wagons and trailers follow their own axles, a bicycle and a plane lean by
tan(angle) = v^2 / (r g), a boat lies on the water below it."""
import math
import numpy as np
from manim import Animation, Group, VMobject, smooth
from .solids import MATERIALS, Ball, Box, Mesh, Ring, Rod, Sheet, Tube, Way, Wheel, X, Y, Z, bevel, grid_faces, lathe, loft, rgba, smooth_rows, weld

G = 9.81
O = np.zeros(3)


def turn(a, axis):
    c, s = math.cos(a), math.sin(a)
    i, j = {'z': (0, 1), 'y': (2, 0), 'x': (1, 2)}[axis]
    M = np.eye(3)
    M[i, i] = M[j, j] = c
    M[i, j], M[j, i] = -s, s
    return M


def rigid(R=None, at=O, about=O):
    """x -> R (x - about) + about + at"""
    R = np.eye(3) if R is None else R
    return R, np.asarray(at, float) + about - R @ about


def fuse(group):
    """Many small bodies of one material become one: faster to draw, looks the same."""
    piles, G_ = {}, Group()
    for m in group.get_family():
        if isinstance(m, Mesh) and len(m.points):
            piles.setdefault((repr(sorted((k, str(v)) for k, v in m.look.items())), m.smooth, m.cast, m.rgba[0, 3] < .99), []).append(m)
    for (_, soft, cast, _), L in piles.items():
        at = np.cumsum([0] + [len(m.points) for m in L])
        q = Mesh(np.vstack([m.points for m in L]), np.vstack([(m.faces[:, ::-1] if m.closed() < 0 else m.faces) + a for m, a in zip(L, at)]), smooth=soft, cast=cast)
        q.look, q.uv = dict(L[0].look), np.vstack([m.uv for m in L])
        q.rgba = np.vstack([m.rgba if len(m.rgba) == len(m.points) else np.repeat(m.rgba[:1], len(m.points), 0) for m in L])
        q._shut = id(q.faces), int(all(m.closed() for m in L))              # all normals point outwards now
        G_.add(q)
    return G_


def shell(rows, n=132, holes=(), **k):
    """The skin of a boxy body: rows of (x, half width, bottom, top, corner radius). holes: (x, z, radius) of the wheel arches, on both sides."""
    R = np.array(rows, float)
    xs = [np.linspace(a, b, max(2, int((b - a) / .35) + 1)) for a, b in zip(R[:-1, 0], R[1:, 0]) if b - a > 1e-6]
    xs += [np.linspace(x - r * 1.15, x + r * 1.15, 34) for x, _, r in holes]
    xs = np.unique(np.round(np.concatenate(xs), 4))
    xs = xs[(xs >= R[0, 0]) & (xs <= R[-1, 0])]
    P = []
    for x in xs:
        w, lo, hi, r = (np.interp(x, R[:, 0], R[:, i]) for i in range(1, 5))
        r = min(r, w * .98, (hi - lo) * .49)
        a, b = w - r, (hi - lo) / 2 - r
        q = []
        side, top, arc = 26, 8, 8
        for cx, cz, a0, line in ((a, b, 0, 0), (-a, b, .5, 0), (-a, -b, 1, 0), (a, -b, 1.5, 0)):
            t = np.linspace(a0, a0 + .5, arc) * math.pi
            q.append(np.stack([cx + r * np.cos(t), cz + r * np.sin(t)], 1))
        S = lambda p, z, m: p + (z - p) * np.linspace(0, 1, m + 2)[1:-1, None]
        ring = np.vstack([q[0], S(q[0][-1], q[1][0], top), q[1], S(q[1][-1], q[2][0], side), q[2], S(q[2][-1], q[3][0], top), q[3], S(q[3][-1], q[0][0], side), q[0][:1]])
        P.append(np.column_stack([np.full(len(ring), x), ring[:, 0], ring[:, 1] + (hi + lo) / 2]))
    m = len(P[0])
    P = [np.repeat(P[0].mean(0)[None], m, 0), *P, np.repeat(P[-1].mean(0)[None], m, 0)]
    F = grid_faces(len(P) - 1, m - 1)
    M = weld(Mesh(np.array(P).reshape(-1, 3), F, **k))
    c = M.points[M.faces].mean(1)
    wide = np.abs(M.points[:, 1]).max()
    out = np.zeros(len(c), bool)
    for x, z, r in holes:
        out |= (np.hypot(c[:, 0] - x, c[:, 2] - z) < r) & (np.abs(c[:, 1]) > wide * .6)
    M.faces = M.faces[~out]
    return M


def arch(x, y, z, r, low, color, material='paint'):
    """The lip and the dark inside of a wheel arch. low: height where the body ends."""
    lip = lathe([(r - .02, -.10), (r - .02, .010), (r + .01, .022), (r + .05, .012), (r + .062, -.10)], 60, color=color, material=material)
    hole = lathe([(r - .02, .0), (r - .02, -.45), (0, -.45)], 48, color='#07090C', material='matte')
    for q in (lip, hole):
        m = q.points[q.faces].mean(1)
        q.faces = q.faces[m[:, 1] > low - z]
    a = Group(lip, hole).rotate(math.pi / 2, axis=X, about_point=O)
    if y > 0:
        a.rotate(math.pi, axis=Z, about_point=O)
    return a.shift([x, y, z])


def heavy_wheel(radius=.5, width=.3, rim='#C4CBD6'):
    """The wheel of a truck or bus: deep steel dish with ten nuts."""
    r, w, c = radius, width / 2, .16 * radius
    g = Group(lathe([(r * .60, -w * .92), (r - c, -w), (r, -w + c * .6), (r, w - c * .6), (r - c, w), (r * .60, w * .92)], 56, color='#15171B', material='rubber'),
              lathe([(r * .61, -w * .9), (r * .61, w * .9), (r * .56, w * .92), (r * .52, w * .35), (r * .34, w * .25), (r * .30, w * .62), (r * .17, w * .66), (r * .15, w * .95), (0, w * .98)], 48, color=rim, material='satin'),
              lathe([(0, -w * .5), (r * .6, -w * .5)], 40, color='#22262D', material='matte'))
    for i in range(10):
        a = i * math.tau / 10
        g.add(Rod(r * .035, .05, .008, 8, color='#8D96A3', material='satin').shift([r * .26 * math.cos(a), r * .26 * math.sin(a), w * .62]))
    return fuse(g.rotate(math.pi / 2, axis=X, about_point=O))


class Vehicle(Group):
    """A rigid body with moving parts. moving(part, rule): rule(way, steer) gives (turn, shift) of that part in the vehicle."""
    wheelbase, pivot, sway = 2.56, .32, 1.

    def __init__(s, **k):
        super().__init__(**k)
        s.fixed, s.rules, s.size, s.way, s.pos, s.yaw = Group(), [], 1., 0., np.zeros(3), 0.

    def put(s, *parts):
        s.fixed.add(*parts)
        return s

    def moving(s, part, rule):
        s.rules.append((fuse(part), rule))
        return s.rules[-1][0]

    def wheel(s, w, at, radius, steers=False, ratio=1.):
        """w stands round the origin, its axle along Y."""
        at = np.asarray(at, float)
        s.moving(w.shift(at), lambda way, steer: rigid(turn(steer if steers else 0., 'z') @ turn(way * ratio / radius, 'y'), about=at))

    def ready(s, scale=1.):
        s.add(fuse(s.fixed), *[g for g, _ in s.rules])
        s.fixed = None
        L = [(m, -1) for m in s[0].get_family() if len(m.points)] + [(m, i) for i, (g, _) in enumerate(s.rules) for m in g.get_family() if len(m.points)]
        s.base = [(m.points.copy(), i) for m, i in L]
        s.rules = [r for _, r in s.rules]
        s.size = scale
        return s.place((0, 0, 0)) if scale != 1 else s

    def bodies(s):
        return [m for m in s.get_family() if len(m.points)]

    def place(s, pos, yaw=0., way=None, steer=0., lean=0., pitch=0.):
        """Puts it on the ground: yaw, steer, lean, pitch in radians, way = distance covered (turns the wheels)."""
        s.pos, s.yaw = np.asarray(pos, float), yaw
        s.way = s.way if way is None else way
        k = s.size
        B = turn(yaw, 'z') @ turn(pitch, 'y') @ turn(lean, 'x')
        up = np.array([0, 0, s.pivot])
        T = [q(s.way / k, steer) for q in s.rules]
        for m, (P, i) in zip(s.bodies(), s.base):
            if i >= 0:
                P = P @ T[i][0].T + T[i][1]
            m.points = ((P - up) @ B.T + up) * k + s.pos
        return s

    def at(s, x, y=0., z=0.):
        """A point of the vehicle in space, given in its own metres (for smoke, labels, the camera). It is right after place()."""
        return s.pos + turn(s.yaw, 'z') @ np.array([x, y, z]) * s.size

    def on_axles(s, way, x, rolled, front, rear, lean=0., pitch=0.):
        """Both axles stand on the path, as on a real road or rail."""
        k = s.size
        a, b = way.at(x + front * k)[0], way.at(x + rear * k)[0]
        d = a - b
        yaw = math.atan2(d[1], d[0])
        q = turn(yaw, 'z') @ np.array([-(front + rear) / 2 * k, 0, 0])
        climb = -math.atan2(d[2], math.hypot(d[0], d[1]))
        return s.place((a + b) / 2 + q, yaw, rolled, math.atan(s.wheelbase * way.bend_at(x) * k), lean, pitch + climb)


# ---- road
class Bus(Vehicle):
    """A city bus: 12 m long, 2.55 m wide, 3.1 m high."""
    wheelbase, pivot = 5.9, .5

    def __init__(s, color='#1F6FD6', scale=1., stripe='#F4F7FB', **k):
        super().__init__(**k)
        H = [(3.3, .5, .60), (-2.6, .5, .60)]
        s.put(shell([(-5.98, 1.14, .52, 2.80, .22), (-5.90, 1.24, .38, 3.00, .24), (-5.6, 1.275, .34, 3.08, .20), (5.55, 1.275, .34, 3.08, .20), (5.86, 1.24, .36, 3.03, .24), (5.98, 1.12, .42, 2.92, .26)], holes=H, color=color, material='paint'))
        glass = dict(color='#0D1722', material='glass')
        for y in (-1, 1):
            edges = [-5.35, -3.9, -2.45, -1.0, .45, 1.9, 3.35] if y > 0 else [-5.35, -3.9, -2.45, .45, 1.9, 3.35]
            wide = [1.32] * 7 if y > 0 else [1.32, 1.32, 1.32, 1.32, 1.32, .8]
            for a, w in zip(edges, wide):
                s.put(Box((w, .03, 1.15), .012, 3, **glass).move_to([a + w / 2, y * 1.272, 2.02]))
            s.put(Box((11.0, .025, .10), .01, 3, color=stripe, material='gloss').move_to([0, y * 1.274, 1.22]))
            s.put(Box((.06, .34, .16), .03, 3, color='#F6FBFF', material='glow').move_to([5.965, y * .86, .78]))
            s.put(Box((.06, .16, .42), .03, 3, color='#FF2A2A', material='glow').move_to([-5.965, y * .96, .98]))
            s.put(Box((.16, .10, .42), .04, 3, color='#14171C', material='gloss').move_to([6.12, y * 1.36, 2.25]), Tube(lambda t, y=y: np.array([5.80 + .32 * t, y * (1.16 + .20 * t), 2.72 - .28 * t * t]), .022, 8, 10, color='#14171C', material='gloss'))
        for x in (4.62, -.28):                                              # doors on the right side
            for d in (-.33, .33):
                s.put(Box((.62, .035, 2.05), .012, 3, **glass).move_to([x + d, -1.272, 1.52]))
        s.put(Box((.05, 2.12, 1.62), .02, 4, **glass).rotate(-.045, axis=Y).move_to([5.945, 0, 1.92]), Box((.05, 1.7, .9), .02, 4, **glass).move_to([-5.955, 0, 2.2]))
        s.put(Box((.05, 1.5, .24), .02, 3, color='#FFB52E', material='glow').move_to([5.90, 0, 2.86]))
        s.put(Box((2.4, 1.5, .22), .08, 4, color='#E6EBF2', material='satin').move_to([-1.5, 0, 3.17]))
        for x, z, r in H:
            for y in (-1, 1):
                s.put(arch(x, y * 1.262, z, r, .34, color))
                w = heavy_wheel(.5, .30)
                s.wheel(w if y < 0 else w.rotate(math.pi, axis=Z, about_point=O), (x, y * 1.06, .5), .5, x > 0)
        s.ready(scale)

    def follow(s, way, x, rolled, v, acc):
        s.on_axles(way, x, rolled, 3.3, -2.6, lean=float(np.clip(.004 * v * v * way.bend_at(x) * s.size, -.04, .04)), pitch=float(np.clip(-acc * .004, -.02, .02)))


class _Tractor(Vehicle):
    wheelbase, pivot = 3.7, .5

    def __init__(s, color, scale, **k):
        super().__init__(**k)
        s.put(Box((6.0, .86, .26), .04, 4, color='#1A1D22', material='satin').move_to([-.55, 0, .86]))
        s.put(shell([(.62, 1.20, .92, 3.42, .16), (.70, 1.24, .74, 3.62, .18), (1.9, 1.25, .60, 3.58, .20), (2.45, 1.235, .50, 3.05, .22), (2.62, 1.20, .48, 2.62, .24), (2.74, 1.14, .48, 1.70, .26), (2.80, 1.02, .52, 1.25, .28)], holes=[(1.55, .5, .62)], color=color, material='paint'))
        s.put(shell([(.55, 1.05, 3.40, 3.62, .10), (.72, 1.12, 3.45, 3.92, .14), (1.4, 1.06, 3.45, 3.80, .14), (2.0, .92, 3.42, 3.52, .06)], color=color, material='paint'))
        glass = dict(color='#0D1722', material='glass')
        s.put(shell([(2.36, 1.06, 1.92, 3.10, .10), (2.50, 1.06, 1.90, 2.98, .10), (2.665, 1.05, 1.88, 2.46, .10), (2.735, 1.02, 1.88, 2.02, .06)], **glass))
        for y in (-1, 1):
            s.put(Box((.92, .035, .74), .015, 3, **glass).move_to([1.86, y * 1.245, 2.42]))
            s.put(Box((.10, .36, .20), .04, 4, color='#F6FBFF', material='glow').move_to([2.755, y * .80, .92]))
            s.put(Box((.18, .22, .62), .06, 4, color=color, material='paint').move_to([2.42, y * 1.44, 2.45]))
            s.put(Rod(.09, 2.3, .02, 20, color='#D8DEE8', material='metal').move_to([.42, y * .98, 2.35]))
            s.put(Rod(.32, 1.25, .05, 32, color='#C9D1DC', material='metal').rotate(math.pi / 2, axis=Y).move_to([-.15, y * .92, .72]))
        for i in range(5):
            s.put(Box((.05, 1.35, .07), .02, 3, color='#1B1F26', material='gloss').move_to([2.80 - .004 * i, 0, .98 + .13 * i]))
        s.put(Rod(.45, .10, .03, 32, color='#23272E', material='satin').move_to([-2.15, 0, 1.04]))
        for y in (-1, 1):
            s.put(arch(1.55, y * 1.236, .5, .62, .55, color))
            for x in (1.55, -1.55, -2.75):
                for d in ((0.,) if x > 0 else (0., .34)):
                    w = heavy_wheel(.5, .30)
                    s.wheel(w if y < 0 else w.rotate(math.pi, axis=Z, about_point=O), (x, y * (1.06 - d), .5), .5, x > 0)
        s.ready(scale)


class _Trailer(Vehicle):
    """Its origin is the kingpin that sits on the tractor."""
    wheelbase, pivot = 7.6, 1.1

    def __init__(s, color, load, scale, **k):
        super().__init__(**k)
        s.put(Box((12.6, .9, .22), .04, 4, color='#1A1D22', material='satin').move_to([-5.2, 0, 1.18]))
        if load == 'box':
            s.put(Box((12.9, 2.52, 2.72), .06, 5, color=color, material='satin').move_to([-5.2, 0, 2.66]))
            for y in (-1, 1):
                for z in (1.36, 3.96):
                    s.put(Box((12.92, .05, .10), .015, 3, color='#C7CFDA', material='satin').move_to([-5.2, y * 1.262, z]))
                for i in range(14):
                    s.put(Box((.06, .03, 2.5), .01, 3, color='#C7CFDA', material='satin').move_to([-11.3 + i * .94, y * 1.265, 2.66]))
        else:                                                               # a tank
            t = np.linspace(-math.pi / 2, math.pi / 2, 14)
            s.put(lathe([(1.22 * math.cos(a), 5.85 * (a > 0) - 5.85 * (a < 0) + .5 * math.sin(a)) for a in t], 56, color=color, material='metal').rotate(math.pi / 2, axis=Y).move_to([-5.2, 0, 2.5]))
            for x in (-9.2, -6.5, -3.9, -1.2):
                s.put(Ring(1.225, .025, 56, color='#8F99A8', material='satin').rotate(math.pi / 2, axis=Y).move_to([x, 0, 2.5]))
        for y in (-1, 1):
            s.put(Box((.05, .3, .14), .02, 3, color='#FF2A2A', material='glow').move_to([-11.66, y * 1.0, 1.18]), Box((.12, .12, .95), .02, 3, color='#8D96A3', material='satin').move_to([-1.6, y * .8, .75]))
            for x in (-6.3, -7.6, -8.9):
                for d in (0., .34):
                    w = heavy_wheel(.5, .30)
                    s.wheel(w if y < 0 else w.rotate(math.pi, axis=Z, about_point=O), (x, y * (1.06 - d), .5), .5)
        s.ready(scale)


class Truck(Group):
    """A long truck, 16.5 m: Drive lets the trailer follow the tractor as a real one does (its rear axles cut the corner). load: 'box' or 'tank'."""

    def __init__(s, color='#D7263D', trailer='#EDF1F6', load='box', scale=1., **k):
        s.head, s.tail = _Tractor(color, scale), _Trailer(trailer, load, scale)
        super().__init__(s.head, s.tail, **k)
        s.size, s.way = scale, 0.
        s.place((0, 0, 0))

    def place(s, pos, yaw=0., way=None, steer=0., bend=0., **k):
        """bend: angle between tractor and trailer."""
        s.way = s.way if way is None else way
        s.head.place(pos, yaw, s.way, steer, **k)
        s.tail.place(s.head.at(-2.15), yaw - bend, s.way)
        return s

    def follow(s, way, x, rolled, v, acc):
        h, k = s.head, s.size
        s.way = rolled
        pitch = float(np.clip(-acc * .004, -.02, .02))
        h.on_axles(way, x, rolled, 1.55, -2.15, pitch=pitch)
        key = id(way), k
        if getattr(s, '_pull', (None,))[0] != key:                          # the trailer is pulled at the kingpin: d(yaw)/ds = sin(way - yaw) / length
            S = np.linspace(-20 * k, way.L, 900)
            A = np.unwrap([way.at(q - 2.15 * k)[1] for q in S])
            T, L = [A[0]], 7.6 * k
            for i in range(1, len(S)):
                T.append(T[-1] + (S[i] - S[i - 1]) * math.sin((A[i] + A[i - 1]) / 2 - T[-1]) / L)
            s._pull = key, S, np.array(T)
        s.tail.place(h.at(-2.15), float(np.interp(x, s._pull[1], s._pull[2])), rolled)


class Bicycle(Vehicle):
    """A bicycle, wheels 0.68 m. The chain drives the wheel 2.6 turns for one turn of the pedals. It leans into bends. bike.rider = a Person who pedals."""
    wheelbase, pivot = 1.0, 0.
    gear, crank = 2.6, .17
    hub, saddle, grips = np.array([-.09, 0, .28]), np.array([-.26, 0, .98]), np.array([.46, .24, 1.02])

    def __init__(s, color='#19A3A3', scale=1., **k):
        super().__init__(**k)
        r, b = .34, s.hub
        rod = lambda a, c, w, col=color, mat='paint': Tube(lambda t: np.asarray(a) + (np.asarray(c) - a) * t, w, 14, 6, color=col, material=mat)
        F, R = np.array([.52, 0, r]), np.array([-.52, 0, r])
        top, neck, low = np.array([-.215, 0, .82]), np.array([.355, 0, .86]), np.array([.385, 0, .74])
        s.put(rod(b, top, .017), rod(top - [0, 0, .03], neck, .016), rod(b, low, .02), rod(top, [-.245, 0, .95], .013, '#C9D1DC', 'metal'))
        for y in (-1, 1):
            s.put(rod(b + [0, y * .03, 0], R + [0, y * .055, 0], .010), rod(top + [0, y * .015, -.03], R + [0, y * .055, 0], .009))
        s.put(loft([(-.42, .075, .955, .985), (-.36, .085, .95, .99), (-.26, .06, .955, .985), (-.14, .022, .955, .98), (-.10, .014, .96, .975)], 24, color='#16181C', material='satin'))
        s.put(lathe([(.03, -.04), (.03, .04)], 20, color='#B9C2CE', material='metal').rotate(math.pi / 2, axis=X, about_point=O).shift(b))
        fork = Group(rod(neck + [-.005, 0, .02], low + [.012, 0, -.02], .02))
        for y in (-1, 1):
            fork.add(Tube(lambda t, y=y: np.array([.40 + .12 * t ** 1.6, y * .05, .70 + (r - .70) * t]), .011, 10, 14, color=color, material='paint'))
            fork.add(Tube(lambda t, y=y: np.array([.40 + .06 * math.sin(math.pi * min(t * 1.4, 1) / 2), y * .24 * min(1, t * 1.25), 1.0 + .02 * math.sin(math.pi * t)]), .012, 10, 24, color='#C9D1DC', material='metal'))
            fork.add(rod([.46, y * .16, 1.02], [.46, y * .28, 1.02], .017, '#16181C', 'rubber'))
        fork.add(rod(neck, [.40, 0, 1.0], .016, '#C9D1DC', 'metal'))
        about = np.array([.40, 0, 0])
        s.moving(fork, lambda way, steer: rigid(turn(steer, 'z'), about=about))
        for x in (.52, -.52):
            s.moving(s.spoked(r).shift([x, 0, r]), (lambda way, steer, h=np.array([.52, 0, r]): (lambda S, a: (S @ a[0], S @ a[1] + about - S @ about))(turn(steer, 'z'), rigid(turn(way / r, 'y'), about=h))) if x > 0 else (lambda way, steer, h=np.array([-.52, 0, r]): rigid(turn(way / r, 'y'), about=h)))
        pedal = lambda way: way / r / s.gear
        ring = Group(lathe([(.075, -.003), (.095, -.003), (.095, .003), (.075, .003), (.075, -.003)], 48, color='#C9D1DC', material='metal', smooth=False).rotate(math.pi / 2, axis=X, about_point=O).shift([0, -.045, 0]))
        for i in range(5):
            a = i * math.tau / 5
            ring.add(rod([0, -.045, 0], [.08 * math.cos(a), -.045, .08 * math.sin(a)], .006, '#C9D1DC', 'metal'))
        for y in (-1, 1):
            ring.add(rod([0, y * .06, 0], [0, y * .085, y * s.crank], .010, '#C9D1DC', 'metal'))
            s.moving(Box((.09, .08, .02), .006, 3, color='#16181C', material='rubber').shift(b + [0, y * .135, 0]), lambda way, steer, y=y: rigid(at=turn(pedal(way), 'y') @ np.array([0, 0, y * s.crank])))
        s.moving(ring.shift(b), lambda way, steer: rigid(turn(pedal(way), 'y'), about=b))
        c = [b + [.0, -.045, 0], R + [0, -.045, 0]]                       # the chain runs round both wheels of teeth
        r1, r2 = .095, .0365
        d = c[1] - c[0]
        e, L = d / np.linalg.norm(d), np.linalg.norm(d)
        f = np.array([-e[2], 0, e[0]])
        q = math.asin((r1 - r2) / L)
        arc = lambda o, rr, a0, a1: [o + rr * (e * math.cos(t) + f * math.sin(t)) for t in np.linspace(a0, a1, 24)]
        P = np.array(arc(c[0], r1, math.pi / 2 - q, 3 * math.pi / 2 + q) + arc(c[1], r2, -math.pi / 2 + q, math.pi / 2 - q))
        P = np.vstack([P, P[:1]])
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        s.put(Tube(lambda t: np.array([np.interp(t * l[-1], l, P[:, i]) for i in range(3)]), .0045, 6, 160, color='#6B7480', material='metal'))
        s.rider = None
        s.ready(scale)

    @staticmethod
    def spoked(r):
        g = Group(Ring(r - .016, .016, 72, color='#15171B', material='rubber'), Ring(r - .038, .009, 72, color='#C9D1DC', material='metal'), Rod(.022, .09, .005, 16, color='#C9D1DC', material='metal'))
        for i in range(28):
            a, t, y = i * math.tau / 28, .9 * (-1) ** (i // 2), .032 * (-1) ** i
            p, q = np.array([.02 * math.cos(a + t), .02 * math.sin(a + t), y]), np.array([(r - .04) * math.cos(a), (r - .04) * math.sin(a), 0])
            g.add(Tube(lambda u, p=p, q=q: p + (q - p) * u, .0016, 5, 3, color='#DDE3EC', material='satin'))
        return fuse(g.rotate(math.pi / 2, axis=X, about_point=O))

    def sit(s, person):
        """The person rides from now on: hands on the grips, feet on the pedals."""
        s.rider = person
        s.add(person)
        person.ride(s, 0.)
        return s

    def bodies(s):
        return [m for q in s.submobjects if q is not getattr(s, 'rider', None) for m in q.get_family() if len(m.points)]

    def place(s, pos, yaw=0., way=None, steer=0., lean=0., pitch=0.):
        super().place(pos, yaw, way, steer, lean, pitch)
        s.frame_ = turn(yaw, 'z') @ turn(pitch, 'y') @ turn(lean, 'x')
        if getattr(s, 'rider', None) is not None:
            s.rider.ride(s, steer)
        return s

    def follow(s, way, x, rolled, v, acc):
        p, yaw = way.at(x)
        b = way.bend_at(x) * s.size
        s.place(p, yaw, rolled, math.atan(s.wheelbase * b), -math.atan(v * v * b / G))


# ---- rail
class Track:
    """Rails of 1.435 m gauge along a curve on the ground. track.mob is what is seen, track.path is the way for Drive(train, track.path)."""

    def __new__(cls, path, scale=1., bed=True, before=0., after=0., **k):
        s = super().__new__(cls)
        w = Way(path)
        f = scale
        a, b = -before, w.L + after
        n = max(int((b - a) / (.9 * f)), 8)
        U = np.linspace(a, b, n)
        A = [w.at(u) for u in U]
        P, T = np.array([q[0] for q in A]), np.array([q[1] for q in A])
        N = np.stack([-np.sin(T), np.cos(T), 0 * T], 1)
        s.mob = Group()
        prof = lambda pts, col, mat: s._run(P, N, np.array(pts) * f, col, mat)
        rail = [(-.036, .26), (.036, .26), (.036, .225), (.010, .215), (.010, .13), (.065, .115), (-.065, .115), (-.010, .13), (-.010, .215), (-.036, .225)]
        for y in (-.7175 - .036, .7175 + .036):
            s.mob.add(prof([(q + y, z) for q, z in rail], '#A9B2BE', 'metal'))
        if bed:
            s.mob.add(prof([(-1.5, .09), (1.5, .09), (2.1, .0), (-2.1, .0)], '#4A4F58', 'matte'))
        d = .6 * f
        m = int((b - a) / d)
        box = Box((.25, 2.6, .14), .02, 2, color='#6A5240', material='matte')
        B, F, V = [], [], len(box.points)
        for i in range(m + 1):
            p, y = w.at(a + i * d)
            B.append(box.points * f @ turn(y, 'z').T + p + [0, 0, .06 * f])
            F.append(box.faces + i * V)
        s.mob.add(Mesh(np.vstack(B), np.vstack(F), color='#6A5240', material='matte'))
        q = np.vstack([w.at(u)[0] for u in np.linspace(0, w.L, 1200)]) + [0, 0, .26 * f]
        s.path = lambda t, q=q: np.array([np.interp(t, np.linspace(0, 1, len(q)), q[:, i]) for i in range(3)])
        return s

    @staticmethod
    def _run(P, N, prof, col, mat):
        c = np.vstack([prof, prof[:1]])
        c = np.repeat(c, 2, 0)[1:-1]                                        # sharp edges: every corner twice
        n = len(c) // 2
        Q = P[:, None] + N[:, None] * c[None, :, :1] + np.array([0, 0, 1.]) * c[None, :, 1:]
        F = []
        m = len(c)
        for j in range(n):
            i = np.arange(len(P) - 1)
            a, b = i * m + 2 * j, i * m + 2 * j + 1
            F += [np.stack([a, b, a + m], 1), np.stack([b, b + m, a + m], 1)]
        return Mesh(Q.reshape(-1, 3), np.vstack(F), color=col, material=mat)


def rail_wheel(r, spokes=0, color='#8E2430', weight=False):
    """Tread, flange on the inside (-Z before turning), steel tyre."""
    g = Group(lathe([(r * .80, -.05), (r + .028, -.05), (r + .028, -.022), (r, -.012), (r - .002, .07), (r * .80, .07), (r * .80, -.05)], 72, color='#C3CAD4', material='metal', smooth=False))
    if spokes:
        g.add(lathe([(r * .74, -.03), (r * .82, -.03), (r * .82, .05), (r * .74, .05), (r * .74, -.03)], 72, color=color, material='gloss', smooth=False), Rod(r * .17, .15, .02, 32, color=color, material='gloss').shift([0, 0, .01]))
        for i in range(spokes):
            a = i * math.tau / spokes
            g.add(Box((r * .64, .05, .045), .015, 3, color=color, material='gloss').shift([r * .46, 0, .01]).rotate(a, axis=Z, about_point=O))
        if weight:
            t = np.linspace(math.pi - .62, math.pi + .62, 20)
            q = np.concatenate([np.stack([r * .79 * np.cos(t), r * .79 * np.sin(t)], 1), np.stack([np.full(8, r * .79 * math.cos(.62) * -1) * 1., np.linspace(-1, 1, 8)[::1] * r * .79 * math.sin(.62)], 1)])
            c = q.mean(0)
            n = len(q)
            P = np.vstack([np.column_stack([q, np.full(n, .055)]), np.column_stack([q, np.full(n, -.02)]), [[*c, .055]]])
            i = np.arange(n)
            j = (i + 1) % n
            g.add(Mesh(P, np.vstack([np.column_stack([i, j, np.full(n, 2 * n)]), np.column_stack([i, i + n, j]), np.column_stack([j, i + n, j + n])]), color=color, material='gloss', smooth=False))
    else:
        g.add(lathe([(r * .82, .04), (r * .6, .015), (r * .3, .02), (r * .2, .07), (0, .075)], 48, color='#59616D', material='satin'), lathe([(0, -.03), (r * .82, -.03)], 48, color='#3A414B', material='satin'))
    return g


class _Car(Vehicle):
    """Something on rails: stands on two points of the track."""
    front, rear, length, pivot = 6., -6., 20., 0.

    def wheels_at(s, xs, r, y=.72, spokes=0, **k):
        for x in xs:
            for q in (-1, 1):
                w = rail_wheel(r, spokes, **k).rotate(math.pi / 2, axis=X, about_point=O)
                if q > 0:
                    w.rotate(math.pi, axis=Z, about_point=O)
                    w.rotate(math.pi, axis=Y, about_point=O)
                s.wheel(w, (x, q * y, r), r)
            s.put(Rod(.07, 1.4, .01, 16, color='#4A515C', material='satin').rotate(math.pi / 2, axis=X).move_to([x, 0, r]))

    def bogie(s, x, r=.46, gap=2.5, y=.72):
        s.wheels_at((x - gap / 2, x + gap / 2), r)
        for q in (-1, 1):
            s.put(Box((gap + .7, .10, .22), .04, 4, color='#2A2F37', material='satin').move_to([x, q * .98, r + .06]), Box((.5, .16, .42), .05, 4, color='#2A2F37', material='satin').move_to([x, q * .98, r + .12]))
            for d in (-gap / 2, gap / 2):
                s.put(Rod(.13, .12, .02, 20, color='#7C8693', material='satin').rotate(math.pi / 2, axis=X).move_to([x + d, q * 1.04, r]))


class Steam(_Car):
    """A steam engine with three driven axles. Coupling rods, connecting rod and piston move exactly as the crank turns. chimney: where the smoke comes out."""
    front, rear, length = 3.2, -2.6, 9.9
    chimney = np.array([4.05, 0, 4.12])
    r, crank, rod, xc = .9, .33, 2.65, 3.55                                    # driver radius, crank, connecting rod, middle of the crosshead's way (m)

    def __init__(s, color='#1F5C45', scale=1., **k):
        super().__init__(**k)
        r, black, brass = s.r, dict(color='#17191D', material='gloss'), dict(color='#E0B04A', material='metal')
        axis = lambda p, **q: lathe(p, 64, **q).rotate(math.pi / 2, axis=Y, about_point=O).shift([0, 0, 2.62])
        s.put(axis([(0, 4.86), (.30, 4.84), (.52, 4.76), (.82, 4.66), (.86, 4.62), (.86, 3.5), (.86, 3.5)], **black), axis([(.88, 3.5), (.90, -.4), (1.0, -2.0), (0, -2.0)], color=color, material='paint'))
        for x in (3.46, 2.2, .9, -.4):
            s.put(axis([(.888 + (.03 if x < 0 else 0), x - .035), (.925 + (.03 if x < 0 else 0), x - .03), (.925 + (.03 if x < 0 else 0), x + .03), (.888 + (.03 if x < 0 else 0), x + .035)], **brass))
        s.put(lathe([(.30, 3.40), (.24, 3.50), (.21, 3.62), (.22, 3.98), (.30, 4.04), (.31, 4.10), (.25, 4.12), (.18, 4.06), (.18, 3.6)], 40, **black).shift([4.05, 0, 0]))
        s.put(lathe([(.40, 3.40), (.33, 3.50), (.31, 3.72), (.26, 3.84), (.14, 3.92), (0, 3.94)], 40, **brass).shift([1.55, 0, 0]), lathe([(.24, 3.42), (.2, 3.5), (.19, 3.66), (.12, 3.74), (0, 3.76)], 32, color=color, material='paint').shift([.1, 0, 0]))
        s.put(shell([(-3.98, 1.36, 1.35, 3.62, .05), (-3.95, 1.38, 1.32, 3.64, .05), (-2.05, 1.38, 1.32, 3.64, .05), (-2.0, 1.36, 1.35, 3.62, .05)], color=color, material='paint'))
        s.put(shell([(-4.25, 1.48, 3.60, 3.80, .08), (-4.2, 1.5, 3.62, 3.86, .1), (-1.85, 1.5, 3.62, 3.86, .1), (-1.8, 1.48, 3.60, 3.80, .08)], color='#23272E', material='satin'))
        for y in (-1, 1):
            for x in (-3.42, -2.55):
                s.put(Box((.66, .04, .72), .02, 3, color='#0D1722', material='glass').move_to([x, y * 1.378, 2.98]))
            s.put(Box((.04, .42, .5), .02, 3, color='#0D1722', material='glass').move_to([-1.975, y * 1.1, 3.1]))
            s.put(Box((6.6, .36, .05), .015, 3, color='#23272E', material='satin').move_to([1.35, y * 1.16, 1.92]))
            for x in (1.9, 0., -1.9):                                          # splashers over the wheels
                t = np.linspace(0, math.pi, 28)
                a = np.concatenate([[(math.cos(q) * 1.0 + x, y * u, r + 1.0 * math.sin(q)) for q in t] for u in (.62, .96)])
                a[:, 2] = np.maximum(a[:, 2], 1.45)
                s.put(Mesh(a, grid_faces(1, 27), color=color, material='paint'))
            s.put(Rod(.29, 1.05, .04, 40, color=color, material='paint').rotate(math.pi / 2, axis=Y).move_to([4.75, y * 1.16, r]), Rod(.31, .07, .02, 40, color='#C9D1DC', material='metal').rotate(math.pi / 2, axis=Y).move_to([4.21, y * 1.16, r]), Rod(.31, .07, .02, 40, color='#C9D1DC', material='metal').rotate(math.pi / 2, axis=Y).move_to([5.29, y * 1.16, r]))
            s.put(Box((1.05, .30, .30), .05, 4, color=color, material='paint').move_to([4.75, y * 1.14, 1.42]))
            for z in (-.13, .13):
                s.put(Box((1.05, .07, .045), .01, 3, color='#C9D1DC', material='metal').move_to([3.62, y * 1.16, r + z]))
            s.put(Rod(.20, .10, .03, 32, color='#C9D1DC', material='metal').rotate(math.pi / 2, axis=Y).move_to([5.98, y * .86, 1.05]), Rod(.07, .5, .01, 20, **black).rotate(math.pi / 2, axis=Y).move_to([5.72, y * .86, 1.05]))
            s.put(Rod(.12, .16, .03, 24, color='#FFF3C8', material='glow').rotate(math.pi / 2, axis=Y).move_to([5.52, y * .62, 1.5]))
        s.put(Box((.12, 2.6, .42), .03, 4, color='#B5202F', material='paint').move_to([5.45, 0, 1.05]), Box((9.3, 1.05, .34), .04, 4, color='#1A1D22', material='satin').move_to([.75, 0, 1.12]))
        s.wheels_at((1.9, 0., -1.9), r, spokes=14, weight=True)
        s.wheels_at((4.35, 5.15), .42)
        steel = dict(color='#D5DBE4', material='metal')
        for y, q in ((-1, 0.), (1, math.pi / 2)):                            # the two sides work a quarter turn apart, so the engine can always start
            pin = lambda way, q=q: s.crank * np.array([math.cos(way / r + q), 0, -math.sin(way / r + q)])
            bar = Group(Box((3.8 + .24, .045, .11), .02, 4, **steel).shift([0, y * .94, r]))
            for x in (1.9, 0., -1.9):
                bar.add(Rod(.10, .06, .012, 24, **steel).rotate(math.pi / 2, axis=X).move_to([x, y * .945, r]))
            rod_ = s.moving(bar, lambda way, steer, pin=pin: rigid(at=pin(way)))
            s.bar = getattr(s, 'bar', rod_)                                 # its middle circles round the axle: shows the angle of the wheels
            L = s.rod
            conn = Group(Box((L, .05, .10), .02, 4, **steel).shift([L / 2, y * 1.03, r]), Rod(.12, .07, .012, 24, **steel).rotate(math.pi / 2, axis=X).move_to([0, y * 1.03, r]), Rod(.08, .07, .012, 24, **steel).rotate(math.pi / 2, axis=X).move_to([L, y * 1.03, r]))

            def join(way, steer, pin=pin, y=y):
                p = pin(way)
                return rigid(turn(-math.asin(-p[2] / s.rod), 'y'), at=p, about=np.array([0, y * 1.03, r]))
            s.moving(conn, join)
            slide = Group(Box((.30, .12, .20), .03, 4, **steel).shift([0, y * 1.12, r]), Rod(.035, 1.15, .008, 20, **steel).rotate(math.pi / 2, axis=Y).move_to([.60, y * 1.16, r]))
            s.moving(slide, lambda way, steer, pin=pin: rigid(at=np.array([pin(way)[0] + math.sqrt(s.rod ** 2 - pin(way)[2] ** 2), 0, 0])))
        s.ready(scale)


class Tender(_Car):
    front, rear, length = 1.7, -1.7, 6.4

    def __init__(s, color='#1F5C45', scale=1., **k):
        super().__init__(**k)
        s.put(shell([(-2.98, 1.34, 1.05, 2.70, .06), (-2.94, 1.36, 1.02, 2.72, .06), (2.94, 1.36, 1.02, 2.72, .06), (2.98, 1.34, 1.05, 2.70, .06)], color=color, material='paint'))
        g = np.random.default_rng(3)                                          # coal
        u, v = np.meshgrid(np.linspace(-1, 1, 40), np.linspace(-1, 1, 24), indexing='ij')
        h = 2.70 + .42 * (1 - u ** 4) * (1 - v ** 4) + g.normal(0, .035, u.shape) * (1 - u ** 8) * (1 - v ** 8)
        s.put(Mesh(np.stack([u * 2.5, v * 1.22, h], 2).reshape(-1, 3), grid_faces(39, 23), color='#101114', material='gloss', smooth=False))
        for y in (-1, 1):
            s.put(Box((5.4, .02, .05), .008, 3, color='#E0B04A', material='metal').move_to([0, y * 1.362, 2.42]), Box((5.4, .02, .05), .008, 3, color='#E0B04A', material='metal').move_to([0, y * 1.362, 1.35]))
        s.put(Box((6.1, 1.2, .3), .04, 4, color='#1A1D22', material='satin').move_to([0, 0, .98]))
        s.bogie(1.7, gap=1.7)
        s.bogie(-1.7, gap=1.7)
        s.ready(scale)


class Coach(_Car):
    """A passenger wagon, 18 m."""
    front, rear, length = 6.2, -6.2, 18.9

    def __init__(s, color='#8A2B34', scale=1., top='#E9DFC7', **k):
        super().__init__(**k)
        s.put(shell([(-9.0, 1.36, 1.0, 2.2, .06), (-8.96, 1.40, .98, 2.22, .06), (8.96, 1.40, .98, 2.22, .06), (9.0, 1.36, 1.0, 2.2, .06)], color=color, material='paint'))
        s.put(shell([(-9.0, 1.36, 2.2, 3.4, .04), (-8.96, 1.395, 2.2, 3.4, .04), (8.96, 1.395, 2.2, 3.4, .04), (9.0, 1.36, 2.2, 3.4, .04)], color=top, material='paint'))
        s.put(loft([(-9.12, 1.35, 3.25, 3.70, 2.4), (-9.08, 1.46, 3.22, 3.80, 2.6), (9.08, 1.46, 3.22, 3.80, 2.6), (9.12, 1.35, 3.25, 3.70, 2.4)], 64, color='#3A414B', material='satin'))
        for y in (-1, 1):
            for i in range(9):
                s.put(Box((1.22, .035, .82), .015, 3, color='#0D1722', material='glass').move_to([-6.4 + i * 1.6, y * 1.392, 2.74]))
            for x in (-8.3, 8.3):
                s.put(Box((.78, .03, 1.95), .012, 3, color=color, material='paint').move_to([x, y * 1.398, 2.12]), Box((.48, .045, .7), .012, 3, color='#0D1722', material='glass').move_to([x, y * 1.398, 2.72]))
            s.put(Box((17.7, .02, .05), .008, 3, color='#E0B04A', material='metal').move_to([0, y * 1.40, 2.2]))
        s.put(Box((17.4, 1.7, .3), .04, 4, color='#1A1D22', material='satin').move_to([0, 0, .92]))
        for x in (-1, 1):
            s.put(Box((.5, .9, 2.1), .08, 4, color='#1A1D22', material='rubber').move_to([x * 9.2, 0, 2.1]))
        s.bogie(6.2)
        s.bogie(-6.2)
        s.ready(scale)


class Fast(_Car):
    """Head (or tail) of a high speed train."""
    front, rear, length = 5.2, -7.2, 21.9

    def __init__(s, color='#F2F5F9', stripe='#0A6FD6', scale=1., head=True, **k):
        super().__init__(**k)
        if head:
            R = smooth_rows([(-10.9, 1.44, .55, 3.70, .55), (4.4, 1.44, .55, 3.70, .55), (6.4, 1.42, .52, 3.52, .62), (8.2, 1.30, .46, 2.86, .62), (9.6, 1.05, .42, 2.02, .5), (10.6, .70, .42, 1.42, .36), (11.0, .36, .55, 1.12, .2)], 24)
            glass = smooth_rows([(6.55, .70, 3.0, 3.50, .2), (7.2, .82, 2.8, 3.36, .22), (7.9, .82, 2.5, 3.08, .2), (8.6, .66, 2.2, 2.66, .16), (8.9, .45, 2.2, 2.50, .1)], 5)
            s.put(shell(glass, color='#0D1722', material='glass'))
            for y in (-1, 1):
                s.put(Box((.5, .06, .12), .03, 4, color='#F6FBFF', material='glow').rotate(-y * .42, axis=Z).rotate(.35, axis=Y).move_to([9.62, y * 1.00, 1.42]))
        else:
            R = [(-10.9, 1.44, .55, 3.70, .55), (10.9, 1.44, .55, 3.70, .55)]
        s.put(shell(R, color=color, material='paint'))
        for y in (-1, 1):
            n = 8 if head else 11
            for i in range(n):
                s.put(Box((1.25, .035, .74), .03, 3, color='#0D1722', material='glass').move_to([-9.0 + i * 1.72, y * 1.432, 2.42]))
            s.put(Box((14.6 if head else 21.6, .03, .16), .012, 3, color=stripe, material='gloss').move_to([-3.5 if head else 0, y * 1.436, 1.62]))
        for x in ((-1,) if head else (-1, 1)):
            s.put(Box((.5, 2.3, 2.7), .2, 4, color='#1A1D22', material='rubber').move_to([x * 10.95, 0, 2.1]))
        s.bogie(5.2, y=.72)
        s.bogie(-7.2 if head else -5.2, y=.72)
        if not head:
            s.rear = -5.2
        s.ready(scale)


class Train(Group):
    """kind: 'steam' (engine, tender, coaches) or 'fast' (two heads, wagons between). Drive(train, track.path): every wagon follows the curve by itself.
    train.start(way) puts it on the track; train.engine.chimney is the mouth of the chimney in the engine's own metres."""

    def __init__(s, wagons=2, kind='steam', color=None, scale=1., **k):
        if kind == 'steam':
            L = [Steam(color or '#1F5C45', scale), Tender(color or '#1F5C45', scale), *[Coach(scale=scale) for _ in range(wagons)]]
        else:
            q = dict(stripe=color or '#0A6FD6', scale=scale)
            L = [Fast(**q), *[Fast(head=False, **q) for _ in range(wagons)], Fast(**q)]
        super().__init__(*L, **k)
        s.engine, s.cars, s.kind, s.size, s.way = L[0], L, kind, scale, 0.
        s.place((0, 0, 0))

    def _middles(s):
        gap, out, x = .35, [], 0.
        for i, c in enumerate(s.cars):
            x = 0. if not i else x - (s.cars[i - 1].length + c.length) / 2 - gap
            out.append(x)
        return out

    def place(s, pos, yaw=0., way=None, **k):
        """The whole train straight: pos is the middle of the engine on the rails."""
        s.way = s.way if way is None else way
        d = np.array([math.cos(yaw), math.sin(yaw), 0]) * s.size
        for i, (c, x) in enumerate(zip(s.cars, s._middles())):
            back = s.kind == 'fast' and i == len(s.cars) - 1
            c.place(np.asarray(pos, float) + d * x, yaw + math.pi * back, -s.way if back else s.way)
        return s

    def follow(s, way, x, rolled, v, acc):
        s.way = rolled
        for i, (c, m) in enumerate(zip(s.cars, s._middles())):
            if s.kind == 'fast' and i == len(s.cars) - 1:                    # the last head looks back
                k = s.size
                a, b = way.at(x + (m - c.front) * k)[0], way.at(x + (m - c.rear) * k)[0]
                d = a - b
                yaw = math.atan2(d[1], d[0])
                c.place((a + b) / 2 - turn(yaw, 'z') @ np.array([(c.front + c.rear) / 2 * k, 0, 0]), yaw, -rolled, pitch=-math.atan2(d[2], math.hypot(*d[:2])))
            else:
                c.on_axles(way, x + m * s.size, rolled, c.front, c.rear)

    def start(s, path, at=0.):
        """Stands on the path, at = share of the way."""
        w = path if isinstance(path, Way) else Way(path)
        s.follow(w, at * w.L, s.way, 0., 0.)
        return s


# ---- air and space
def wing(root, tip, thick=.12, n=26, **k):
    """root, tip: (nose x, y, z, length). A true wing section (NACA 4 digits), closed at the tip."""
    t = (1 - np.cos(np.linspace(0, math.pi, n))) / 2
    y = 5 * thick * (.2969 * np.sqrt(t) - .1260 * t - .3516 * t ** 2 + .2843 * t ** 3 - .1036 * t ** 4)
    c = .1 * t * (1 - t)
    q = np.concatenate([np.stack([t, c + y], 1), np.stack([t, c - y], 1)[::-1][1:]])
    R = [(*root, 1.), *[(root[0] + (tip[0] - root[0]) * u, root[1] + (tip[1] - root[1]) * u, root[2] + (tip[2] - root[2]) * u, root[3] + (tip[3] - root[3]) * u, 1.) for u in np.linspace(.1, 1, 10)], (tip[0] - tip[3] * .02, tip[1] * 1.008 if tip[1] else tip[1], tip[2] + (.0 if tip[1] else .02), tip[3] * .96, .3)]
    side = abs(tip[1] - root[1]) > abs(tip[2] - root[2])
    P = [np.stack([x - q[:, 0] * l, np.full(len(q), y0) if side else y0 + q[:, 1] * l * f, z + q[:, 1] * l * f if side else np.full(len(q), z)], 1) for x, y0, z, l, f in R]
    P.append(np.repeat(P[-1].mean(0)[None], len(q), 0))
    Q = np.array(P)
    m = weld(Mesh(Q.reshape(-1, 3), grid_faces(len(Q) - 1, len(q) - 1), **k))
    return m


class Plane(Vehicle):
    """kind 'jet': an airliner, 38 m long, 36 m wings. kind 'propeller': a small plane, 8 m long. Fly(plane, path) banks in curves by tan(angle) = v^2 / (r g)."""
    pivot, wheelbase = 0., 12.

    def __init__(s, kind='jet', color='#1769D2', scale=1., **k):
        super().__init__(**k)
        s.kind = kind
        white = dict(color='#F1F4F8', material='paint')
        if kind == 'jet':
            R = smooth_rows([(-18.8, .18, 1.15, 1.55), (-16.5, .75, .1, 1.72), (-12, 1.62, -1.25, 1.88), (-8, 1.96, -1.96, 1.96), (12, 1.96, -1.96, 1.96), (15.2, 1.84, -1.90, 1.72), (17.3, 1.35, -1.60, 1.02), (18.5, .70, -1.16, .20), (18.95, .22, -.75, -.32)], 10)
            s.put(loft([(*r, 2.) for r in R], 64, **white))
            s.put(loft([(*r, 2.2) for r in smooth_rows([(16.0, .55, .95, 1.40), (16.5, .95, .72, 1.34), (17.1, .98, .45, 1.12), (17.5, .72, .25, .92), (17.8, .4, .25, .66)], 6)], 40, color='#0D1722', material='glass'))
            for y in (-1, 1):
                s.put(wing((4.2, y * 1.5, -1.0, 7.0), (-4.6, y * 17.9, .75, 1.6), **white), wing((-14.2, y * .7, .75, 3.7), (-17.6, y * 6.3, 1.25, 1.25), .10, **white))
                s.put(wing((-4.45, y * 17.85, .70, 1.65), (-5.9, y * 18.3, 2.5, .7), .08, color=color, material='paint'))
                e = Group(lathe([(.78, 1.9), (.98, 1.95), (1.08, 1.6), (1.10, .6), (.98, -.8), (.70, -1.7), (.66, -1.7)], 48, color=color, material='paint'), lathe([(.78, 1.9), (.80, 1.2), (.80, .9), (0, .9)], 40, color='#1B1F26', material='satin'), lathe([(.66, -1.7), (.36, -2.4), (0, -2.75)], 32, color='#8D96A3', material='metal')).rotate(math.pi / 2, axis=Y, about_point=O)
                s.put(e.shift([2.2, y * 5.9, -1.95]), Box((3.2, .22, .9), .08, 4, **white).move_to([.6, y * 5.9, -1.05]))
                fan = Group(lathe([(0, .55), (.14, .4), (.25, .1), (.25, 0)], 24, color='#C9D1DC', material='metal'))
                for i in range(18):
                    fan.add(Box((.55, .11, .02), .008, 3, color='#5B6470', material='metal').rotate(.7, axis=X).shift([.5, 0, .05]).rotate(i * math.tau / 18, axis=Z, about_point=O))
                h = np.array([3.45, y * 5.9, -1.95])
                s.moving(fan.rotate(math.pi / 2, axis=Y, about_point=O).shift(h), lambda way, steer, h=h: rigid(turn(way * 2.1, 'x'), about=h))
                for i in range(46):
                    x = -11.3 + i * .55
                    s.put(Box((.24, .05, .36), .02, 3, color='#0D1722', material='glass').move_to([x, y * 1.945, .42]))
                s.put(Box((26.5, .035, .22), .012, 3, color=color, material='paint').move_to([.4, y * 1.955, -.12]))
            s.put(wing((-12.9, 0, 1.2, 5.4), (-17.4, 0, 7.6, 2.2), .11, color=color, material='paint'))
        else:
            R = smooth_rows([(-4.6, .10, .20, .42), (-3.0, .30, -.10, .46), (-1.0, .54, -.48, .52), (.6, .58, -.56, .52), (1.8, .52, -.50, .36), (2.7, .40, -.42, .24), (2.95, .24, -.28, .12)], 9)
            s.put(loft([(*r, 2.6) for r in R], 56, color=color, material='paint'))
            s.put(loft([(*r, 2.6) for r in smooth_rows([(-1.35, .22, .40, .60), (-.9, .44, .35, .90), (-.1, .49, .35, 1.02), (.55, .47, .35, .92), (1.15, .36, .32, .46)], 8)], 48, color='#0D1722', material='glass'))
            s.put(Box((1.5, 1.0, .06), .025, 4, color=color, material='paint').move_to([-.05, 0, 1.03]))
            for y in (-1, 1):
                s.put(wing((1.05, y * .35, 1.02, 1.55), (.85, y * 5.1, 1.20, 1.15), **white), wing((-3.5, y * .1, .36, 1.05), (-3.75, y * 1.7, .38, .7), .10, **white))
                s.put(Tube(lambda t, y=y: np.array([.35 + .15 * t, y * (.5 + 1.9 * t), -.35 + 1.4 * t]), .035, 10, 6, **white))
                s.put(Tube(lambda t, y=y: np.array([-.1, y * (.45 + .75 * t), -.45 - .62 * t]), .035, 10, 6, **white), Wheel(.22, .13).shift([-.1, y * 1.24, -1.10]))
            s.put(Tube(lambda t: np.array([2.1 + .1 * t, 0, -.42 - .68 * t]), .03, 10, 6, **white), Wheel(.18, .11).shift([2.2, 0, -1.14]))
            s.put(wing((-3.2, 0, .34, 1.35), (-3.95, 0, 1.75, .7), .10, color=color, material='paint'))
            prop = Group(lathe([(0, .30), (.09, .22), (.15, .06), (.16, 0)], 32, color='#E5E9F0', material='metal'))
            for i in range(2):
                b = Box((.86, .13, .025), .01, 4, color='#22262D', material='gloss').rotate(.45, axis=X).shift([.52, 0, .06])
                prop.add(b.rotate(i * math.pi, axis=Z, about_point=O))
            h = np.array([2.95, 0, -.08])
            s.moving(prop.rotate(math.pi / 2, axis=Y, about_point=O).shift(h), lambda way, steer, h=h: rigid(turn(way * 1.7, 'x'), about=h))
        s.low = 1.32 if kind == 'propeller' else 1.96
        s.ready(scale)


class Rocket(Vehicle):
    """Stands upright on z = 0 and flies along +Z in its own frame; 14 m high. rocket.nozzle: where the flame comes out."""
    pivot, nozzle = 0., np.array([0, 0, .25])

    def __init__(s, color='#D7263D', scale=1., **k):
        super().__init__(**k)
        t = np.linspace(0, 1, 26)
        ogive = [(1.05 * math.sqrt(max(1 - q ** 1.75, 0)), 10.2 + 3.9 * q) for q in t]
        s.put(lathe([(.0, 1.05), (.9, 1.05), (1.0, 1.1), (1.05, 1.5), (1.05, 7.8)], 64, color='#F1F4F8', material='paint'), lathe([(1.052, 7.8), (1.052, 8.5)], 64, color='#1B1F26', material='gloss'), lathe([(1.05, 8.5), (1.05, 10.2)], 64, color='#F1F4F8', material='paint'), lathe(ogive, 64, color=color, material='paint'))
        s.put(lathe([(.34, 1.1), (.40, .95), (.62, .5), (.74, .22), (.70, .22), (.56, .5), (.34, .95)], 48, color='#8D96A3', material='metal'))
        for z in (2.6, 5.2):
            s.put(lathe([(1.053, z), (1.075, z + .03), (1.075, z + .13), (1.053, z + .16)], 64, color='#C7CFDA', material='satin'))
        s.put(Ring(.40, .07, 40, color='#C9D1DC', material='metal').rotate(math.pi / 2, axis=X).move_to([0, -1.05, 9.3]), Ball(.36, 32, color='#1F5F9E', material='glass').stretch(.25, 1).move_to([0, -1.05, 9.3]))
        for i in range(4):
            P = np.array([(1.0, 3.6), (2.15, 1.6), (2.25, .0), (1.0, 1.1)])
            w = np.array([.07, .035, .035, .07])
            Q = np.vstack([np.stack([P[:, 0], e * w, P[:, 1]], 1) for e in (-1, 1)])
            F = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6)] + [f for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)) for f in ((a, a + 4, b), (b, a + 4, b + 4))]
            s.put(Mesh(Q, F, color=color, material='paint', smooth=False).rotate(math.pi / 4 + i * math.pi / 2, axis=Z, about_point=O))
        s.ready(scale)

    def aim(s, pos, direction):
        """pos: the foot of the rocket, direction: where the nose points."""
        d = np.asarray(direction, float) / np.linalg.norm(direction)
        a = np.cross(Z, d)
        l = np.linalg.norm(a)
        s.R = np.eye(3)
        if l > 1e-9:
            q, a = math.atan2(l, d[2]), a / l
            K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
            s.R = np.eye(3) + math.sin(q) * K + (1 - math.cos(q)) * K @ K
        s.pos = np.asarray(pos, float)
        for m, (P, _) in zip(s.bodies(), s.base):
            m.points = P @ s.R.T * s.size + s.pos
        return s

    def at(s, x, y=0., z=0.):
        return s.pos + getattr(s, 'R', np.eye(3)) @ np.array([x, y, z]) * s.size


class Fly(Animation):
    """A plane or rocket along a path in space. The nose points along the way, a plane banks as in a real curve: tan(angle) = v^2 / (r g).
    speed: true speed in m/s for the bank; without it the speed of the picture counts."""

    def __init__(s, body, path, run_time=5., rate_func=smooth, speed=None, **k):
        s.w, s.speed = path if isinstance(path, Way) else Way(path), speed
        super().__init__(body, run_time=run_time, rate_func=rate_func, **k)

    def begin(s):
        s.way0 = getattr(s.mobject, 'way', 0.)
        super().begin()

    def interpolate_mobject(s, a):
        e, m, w = .004, s.mobject, s.w
        x, x1, x2 = (s.rate_func(min(max(q, 0), 1)) * w.L for q in (a, a - e, a + e))
        p, yaw = w.at(x)
        d = w.at(x + .01 * w.L)[0] - w.at(x - .01 * w.L)[0]
        if isinstance(m, Rocket):
            return m.aim(p, d)
        v = s.speed or (x2 - x1) / (2 * e * s.run_time) / m.size
        m.place(p, yaw, s.way0 + x, 0., -math.atan(v * v * w.bend_at(x) * m.size / G), -math.atan2(d[2], math.hypot(d[0], d[1])))


# ---- water
class Boat(Vehicle):
    """kind 'sail': 7 m with two sails. kind 'motor': 9 m with a cabin. kind 'cargo': 60 m with containers. Its waterline is z = 0."""
    pivot = 0.

    def __init__(s, kind='sail', color=None, scale=1., **k):
        super().__init__(**k)
        s.kind = kind
        L, B, D, F = {'sail': (7., 1.2, .55, .75), 'motor': (9., 1.45, .55, 1.05), 'cargo': (60., 4.6, 3.2, 3.4)}[kind]
        s.length, s.beam = L, B
        color = color or {'sail': '#F3F5F9', 'motor': '#F3F5F9', 'cargo': '#8E2430'}[kind]
        s.put(s.hull(L, B, D, F, color))
        if kind == 'sail':
            mast, H = .55, 8.2
            s.put(Tube(lambda t: np.array([mast, 0, .6 + (H - .6) * t]), .045, 12, 6, color='#D8DEE8', material='metal'), Tube(lambda t: np.array([mast - 3.1 * t, .35 * t, 1.45]), .035, 10, 6, color='#D8DEE8', material='metal'))
            s.put(Tube(lambda t: np.array([mast + (3.25 - mast) * t, 0, H - .1 + (.95 - H + .1) * t]), .012, 6, 4, color='#AEB7C4', material='metal'))
            u, v = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 34), indexing='ij')      # a sail: belly of the wind, more in the middle
            belly = lambda d: d * np.sin(np.pi * u ** .8) * np.sin(np.pi * np.clip(v * .9 + .05, 0, 1))
            w = (1 - v) ** .85
            main = np.stack([mast - .05 - 3.0 * u * w, .34 * u * w + belly(.36), 1.55 + (H - 1.8) * v], 2)
            jib = np.stack([3.15 - (3.15 - mast) * v - 2.35 * u * (1 - v) * 1.0, .30 * u * (1 - v) + belly(.30), 1.05 + (H - 1.7) * v + .25 * u * (1 - v)], 2)
            for q, c in ((main, '#FBFCFE'), (jib, '#E5383B')):
                s.put(Mesh(q.reshape(-1, 3), grid_faces(25, 33), color=c, material='matte'))
            s.put(loft([(-1.7, .55, .62, .80, 5), (-1.5, .68, .62, .98, 4), (.6, .62, .66, 1.05, 4), (1.6, .3, .70, .88, 4)], 40, color='#E8ECF2', material='paint'), Box((.7, .05, 1.1), .02, 3, color='#8B5E34', material='gloss').move_to([-3.45, 0, .1]))
        elif kind == 'motor':
            s.put(shell([(-2.3, 1.0, .95, 2.55, .12), (-2.2, 1.05, .95, 2.62, .14), (.6, 1.02, .95, 2.62, .14), (1.5, .92, .95, 1.75, .14), (2.2, .72, .95, 1.15, .06)], color='#F3F5F9', material='paint'))
            for y in (-1, 1):
                for x in (-1.55, -.35):
                    s.put(Box((1.0, .03, .62), .02, 3, color='#0D1722', material='glass').move_to([x, y * 1.045, 2.1]))
            s.put(Box((.04, 1.6, .85), .02, 3, color='#0D1722', material='glass').rotate(-.80, axis=Y).move_to([1.06, 0, 2.2]), Rod(.03, 1.2, .005, 12, color='#D8DEE8', material='metal').move_to([-1.6, 0, 3.2]))
        else:
            col = ['#1769D2', '#D98E04', '#2C8C57', '#B5303B', '#5E6B7C', '#E0E5EC']
            g = np.random.default_rng(4)
            for i in range(1, 7):
                for j in range(3):
                    for h in range(int(g.integers(2, 4))):
                        s.put(Box((5.9, 2.35, 2.5), .05, 3, color=col[int(g.integers(0, 6))], material='satin').move_to([20.5 - i * 6.1, (j - 1) * 2.42, 4.5 + 2.55 * h]))
            s.put(Box((4.2, 8.2, 11.), .15, 4, color='#F3F5F9', material='paint').move_to([-24.6, 0, 8.4]), Box((4.3, 9.2, .95), .1, 4, color='#0D1722', material='glass').move_to([-24.5, 0, 12.7]), Box((2.6, 2.4, 4.), .2, 4, color='#1F3C66', material='paint').move_to([-26., 0, 15.4]))
        s.wake = np.array([-L / 2, 0, 0])
        s.ready(scale)

    @staticmethod
    def hull(L, B, D, F, color):
        """A hull with a sharp bow, a flat stern and a deck."""
        n, m = 70, 30
        u = np.linspace(0, 1, n)
        x = L * (u - .5)
        half = B * np.minimum(1, (1 - u ** 3.2) ** .85) * (.82 + .18 * np.sin(np.pi * np.minimum(u * 1.4, 1) / 2))
        keel = -D * (1 - np.clip((u - .55) / .45, 0, 1) ** 2.6) * (.55 + .45 * np.clip(u / .35, 0, 1) ** .7)
        rail = F * (1 + .35 * np.clip((u - .35) / .65, 0, 1) ** 2)
        P = []
        for i in range(n):
            t = np.linspace(-1, 1, m)
            a = np.abs(t)
            z = keel[i] + (rail[i] - keel[i]) * a ** 1.9
            y = np.sign(t) * half[i] * np.minimum(1., (1 - (1 - a) ** 2.2)) * (.90 + .10 * a)
            xx = x[i] + .10 * L * (1 - a ** .8) * -np.clip((u[i] - .6) / .4, 0, 1) ** 2
            P.append(np.column_stack([np.broadcast_to(xx, m), y, z]))
        Q = np.array(P)
        deck = np.stack([Q[:, 0] * [1, .99, 1] + [0, 0, -.10 * F], Q[:, -1] * [1, .99, 1] + [0, 0, -.10 * F]], 1)
        G_ = Group(Mesh(Q.reshape(-1, 3), grid_faces(n - 1, m - 1), color=color, material='paint'), Mesh(deck.reshape(-1, 3), grid_faces(n - 1, 1), color='#B98A5A' if L < 20 else '#6B7480', material='satin'))
        s = Q[0]
        G_.add(Mesh(np.vstack([s, s.mean(0)[None]]), [(i, i + 1, m) for i in range(m - 1)] + [(m - 1, 0, m)], color=color, material='paint', smooth=False))
        for q in (0, -1):
            c = Q[:, q]
            G_.add(Tube(lambda t, c=c: np.array([np.interp(t, u, c[:, i]) for i in range(3)]), .02 * B / 1.2, 8, 60, color='#1F3C66' if L < 20 else '#3A414B', material='gloss'))
        return G_

    def float_on(s, water, x, y, yaw=0., t=None, way=None, lean=0.):
        """Lies on the water: height from the middle, pitch and roll from the water at bow, stern and both sides."""
        k = s.size
        d, n = np.array([math.cos(yaw), math.sin(yaw)]), np.array([-math.sin(yaw), math.cos(yaw)])
        o = np.array([x, y])
        q = np.array([o + d * s.length * .36 * k, o - d * s.length * .36 * k, o + n * s.beam * .8 * k, o - n * s.beam * .8 * k, o])
        h = water.height(q[:, 0], q[:, 1], t)
        return s.place((x, y, h.mean()), yaw, way, 0., math.atan((h[2] - h[3]) / (1.6 * s.beam * k)) * .7 + lean, -math.atan((h[0] - h[1]) / (.72 * s.length * k)))


class Sail(Animation):
    """A boat along a path on moving water: it rises, pitches and rolls with the waves that are really under it."""

    def __init__(s, boat, path, water, run_time=5., rate_func=smooth, heel=0., **k):
        s.w, s.water, s.heel = path if isinstance(path, Way) else Way(path), water, heel
        super().__init__(boat, run_time=run_time, rate_func=rate_func, **k)

    def begin(s):
        s.way0 = getattr(s.mobject, 'way', 0.)
        super().begin()

    def interpolate_mobject(s, a):
        x = s.rate_func(min(max(a, 0), 1)) * s.w.L
        p, yaw = s.w.at(x)
        s.mobject.float_on(s.water, p[0], p[1], yaw, None, s.way0 + x, s.heel)
