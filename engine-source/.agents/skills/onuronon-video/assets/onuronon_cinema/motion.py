"""Layer tools as in After Effects: speed curves, glow, soft edges, blend modes, masks, parents, repeaters, text that arrives in pieces."""
import math
import numpy as np
from manim import (AnimationGroup, Animation, FadeIn, FadeOut, Group, LaggedStart, Mobject, Succession, TransformFromCopy, UpdateFromAlphaFunc,
                   VGroup, VMobject, linear, smooth)
from .camera import X, Y, Z, face_of, soft, unit
from .shapes import GLYPHS


# ---- speed curves
def curve(x1, y1, x2, y2):
    """A speed curve with two handles, as in the graph editor (or cubic-bezier in CSS): curve(.16, 1, .3, 1)."""
    s = np.linspace(0, 1, 400)
    x = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3
    y = 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3
    return lambda t: float(np.interp(t, x, y))


arrive = curve(.16, 1, .3, 1)              # fast, then a long soft landing
leave = curve(.7, 0, .84, 0)
swing = curve(.65, 0, .35, 1)


def overshoot(amount=.12):
    """Goes a little too far and comes back. amount .12 = 12 percent."""
    k = 2.2
    return lambda t: 0. if t <= 0 else 1. if t >= 1 else 1 - (1 - t) ** 3 * math.cos(k * math.pi * t) * 1. + amount * math.sin(math.pi * min(t / .75, 1)) * t * (1 - t) * 2.2


def spring(bounces=2, damping=5.):
    """A spring that comes to rest."""
    w = 2 * math.pi * bounces
    end = 1 - math.exp(-damping) * math.cos(w)
    return lambda t: 0. if t <= 0 else 1. if t >= 1 else (1 - math.exp(-damping * t) * math.cos(w * t)) / end


def turn_animation_into_updater(animation, cycle=False, delay=0, **k):
    """As in Manim, but exactly on the clock: Manim's own one is a picture late and stumbles between two animations."""
    m = animation.mobject
    animation.suspend_mobject_updating = False
    animation.begin()
    animation.total_time = -delay

    def go(m, dt):
        animation.total_time += dt
        if animation.total_time < 0:
            return
        a = animation.total_time / max(animation.get_run_time(), 1e-9)
        if not cycle and a >= 1:
            animation.finish()
            m.remove_updater(go)
            return
        animation.interpolate(a % 1 if cycle else a)
        animation.update_mobjects(dt)
    m.add_updater(go)
    return m


# ---- how a layer looks
def _all(m, name, v):
    for q in m.get_family():
        setattr(q, name, v)
    return m


def glow(mob, strength=2.5):
    """The colour becomes a source of light. 1 = normal, 2 to 4 = neon."""
    return _all(mob, 'cine_glow', strength)


def blurred(mob, amount=.1):
    """Soft edges in units of the scene, at any distance (layer blur). Animate with Blur(mob, .3, 0)."""
    return _all(mob, 'cine_soft', amount)


def blend(mob, mode='add'):
    """over, add, screen or multiply."""
    return _all(mob, 'cine_blend', mode)


def mask(mob, shape, feather=.0, invert=False):
    """The thing shows only inside the flat shape (invert: outside). The shape can move, and it is not drawn itself."""
    _all(shape, 'cine_hidden', True)
    for m in mob.get_family():
        m.cine_mask = (shape, feather, invert)
    return mob


def unmask(mob):
    return _all(mob, 'cine_mask', None)


def mirrored(mob, on=True):
    """on=False: the glossy floor does not show this flat thing (a curve whose mirror picture would confuse)."""
    return _all(mob, 'cine_mirror', on)


def shadow(mob, on=True):
    """A flat thing throws a shadow, too."""
    return _all(mob, 'cine_cast', on)


class _Attr(Animation):
    def __init__(s, mob, name, a, b, run_time=1., rate_func=smooth, **k):
        s.name_, s.a, s.b = name, a, b
        super().__init__(mob, run_time=run_time, rate_func=rate_func, **k)

    def interpolate_mobject(s, t):
        e = s.rate_func(t)
        _all(s.mobject, s.name_, s.a + (s.b - s.a) * e)


def Glow(mob, a=1., b=2.5, **k): return _Attr(mob, 'cine_glow', a, b, **k)
def Blur(mob, a=.3, b=0., **k): return _Attr(mob, 'cine_soft', a, b, **k)


class Pulse(Animation):
    """The light of a thing swells once and calms down again."""

    def __init__(s, mob, strength=3., run_time=1., **k):
        s.k = strength
        s.was = getattr(mob.get_family()[-1], 'cine_glow', 1.)
        super().__init__(mob, run_time=run_time, rate_func=linear, **k)

    def interpolate_mobject(s, t):
        _all(s.mobject, 'cine_glow', s.was + (s.k - s.was) * math.sin(math.pi * t) ** 2 if t < 1 else s.was)


# ---- lines
class Wire(VMobject):
    """A smooth line through many points of space, quick enough to be made anew in every picture: Wire(np.array([[x, y, z], ...]))."""

    def __init__(s, P, color='#38D6FF', stroke_width=5, **k):
        super().__init__(stroke_color=color, stroke_width=stroke_width, fill_opacity=0, **k)
        s.through(P)

    def through(s, P):
        P = np.asarray(P, float)
        if len(P) < 2:
            P = np.vstack([P, P + 1e-6])[:2]
        T = np.gradient(P, axis=0) / 3
        Q = np.empty((len(P) - 1, 4, 3))
        Q[:, 0], Q[:, 1], Q[:, 2], Q[:, 3] = P[:-1], P[:-1] + T[:-1], P[1:] - T[1:], P[1:]
        s.points = Q.reshape(-1, 3)
        return s


class Trim(Animation):
    """Trim paths: the visible part of a line moves from (a, b) to (c, d). Trim(line, (0, 0), (0, 1)) draws it."""

    def __init__(s, mob, begin=(0, 0), end=(0, 1), run_time=1.4, rate_func=smooth, **k):
        s.p, s.q = begin, end
        super().__init__(mob, run_time=run_time, rate_func=rate_func, **k)

    def interpolate_submobject(s, m, start, alpha):
        e = s.rate_func(alpha)
        a, b = (s.p[i] + (s.q[i] - s.p[i]) * e for i in (0, 1))
        if isinstance(m, VMobject) and len(start.points):
            m.pointwise_become_partial(start, max(a, 0), max(min(b, 1), max(a, 0) + 1e-5))


def Spark(line, color='#FFFFFF', width=6, length=.16, strength=4., run_time=1.4, **k):
    """A light runs along a line."""
    s = VMobject().set_points(np.vstack([m.points for m in line.get_family() if len(m.points)])).set_stroke(color, width).set_fill(opacity=0)
    glow(s, strength)
    return Trim(s, (-length, 0), (1, 1 + length), run_time=run_time, rate_func=linear, remover=True, introducer=True, **k)


def repeat(mob, n=6, shift=(0, 0, 0), turn=0., axis=Z, about=None, scale=1., fade=0.):
    """A repeater: n copies, each one moved, turned, scaled and faded a little more."""
    G = Group() if not isinstance(mob, VMobject) else VGroup()
    c = np.zeros(3) if about is None else np.asarray(about, float)
    for i in range(n):
        q = mob.copy()
        if scale != 1:
            q.scale(scale ** i, about_point=c)
        if turn:
            q.rotate(math.radians(turn * i), axis=axis, about_point=c)
        q.shift(np.asarray(shift, float) * i)
        if fade:
            q.fade(min(fade * i, 1))
        G.add(q)
    return G


# ---- text that arrives letter by letter
class _Letter(Animation):
    def __init__(s, m, style, n, u, size, **k):
        s.style, s.n, s.u, s.size, s.r = style, n, u, size, np.cross(u, n)
        super().__init__(m, introducer=True, **k)

    def begin(s):
        s.P = [q.points.copy() for q in s.mobject.get_family()]
        s.F = [(q.fill_rgbas.copy(), q.stroke_rgbas.copy()) for q in s.mobject.get_family()]
        P = np.vstack([p for p in s.P if len(p)] or [np.zeros((1, 3))])
        s.c = (P.min(0) + P.max(0)) / 2
        super().begin()

    def interpolate_mobject(s, t):
        e, z = s.rate_func(t), s.size
        k = 1 - e
        off, sc, ax, ang, bl = np.zeros(3), 1., None, 0., 0.
        if s.style == 'rise':
            off = -s.u * z * .9 * k
        elif s.style == 'fall':
            off = s.u * z * 1.4 * k
        elif s.style == 'blur':
            bl, sc = .5 * z * k, 1 + .15 * k
        elif s.style == 'pop':
            sc = max(e, .001)
        elif s.style == 'flip':
            ax, ang = s.r, -math.pi / 2 * k
        elif s.style == 'fly':                    # out of the depth, past the camera, onto the board
            off, ax, ang = s.n * z * 9 * k, s.r, .9 * k
        elif s.style == 'depth':                  # from behind the board
            off = -s.n * z * 12 * k
        o = min(1., max(0., t * 2.2))
        for m, p, (f, g) in zip(s.mobject.get_family(), s.P, s.F):
            if not len(p):
                continue
            q = (p - s.c) * sc
            if ax is not None and ang:
                q = q * math.cos(ang) + np.cross(ax, q) * math.sin(ang) + np.outer(q @ ax, ax) * (1 - math.cos(ang))
            m.points = q + s.c + off
            m.fill_rgbas, m.stroke_rgbas = f * [1, 1, 1, o], g * [1, 1, 1, o]
            m.cine_soft = bl
        if t >= 1:
            for m, p, (f, g) in zip(s.mobject.get_family(), s.P, s.F):
                m.points, m.fill_rgbas, m.stroke_rgbas = p.copy(), f.copy(), g.copy()


def letters(mob):
    L = []

    def go(m):
        if len(m.points):
            L.append(m)
        [go(q) for q in m.submobjects]
    go(mob)
    return L


class _Text(LaggedStart):
    """Afterwards the scene holds the whole formula again, not its letters."""

    def __init__(s, whole, *a, **k):
        s.whole = whole
        super().__init__(*a, **k)

    def clean_up_from_scene(s, scene):
        super().clean_up_from_scene(scene)
        scene.remove(*letters(s.whole))
        scene.add(s.whole)


def TextIn(mob, style='rise', run_time=1.2, lag=.06, order='left', rate_func=None, **k):
    """Letters or parts arrive one after the other. style: rise, fall, blur, pop, flip, fly, depth. order: left, middle, random."""
    L = letters(mob)
    n, u = face_of(mob)
    r = np.cross(u, n)
    x = np.array([m.get_center() @ r for m in L])
    if order == 'left':
        i = np.argsort(x, kind='stable')
    elif order == 'middle':
        i = np.argsort(np.abs(x - x.mean()), kind='stable')
    else:
        i = np.random.default_rng(4).permutation(len(L))
    P = mob.get_all_points()
    size = max(.25, min(1.2, float(np.ptp(P @ u))))
    f = rate_func or (overshoot(.25) if style == 'pop' else arrive)
    return _Text(mob, *[_Letter(L[j], style, n, u, size, rate_func=f) for j in i], lag_ratio=lag, run_time=run_time, **k)


def TextOut(mob, run_time=.7, **k):
    n, u = face_of(mob)
    return LaggedStart(*[FadeOut(m, shift=u * .25) for m in letters(mob)], lag_ratio=.03, run_time=run_time, **k)


# ---- parents
class Null(Mobject):
    """An invisible handle. link(child, null) makes the child follow each shift, turn and scale of the null, also inside animations."""

    def __init__(s, at=(0, 0, 0), **k):
        s.at0 = np.asarray(at, float)
        super().__init__(**k)
        s.cine_hidden = True

    def reset_points(s):
        s.points = np.vstack([s.at0, s.at0 + np.eye(3)])

    generate_points = init_colors = lambda s: s

    def interpolate_color(s, *a): pass

    def matrix(s):
        return (s.points[1:4] - s.points[0]).T, s.points[0].copy()


def link(child, null):
    """The child keeps its own animation; only the movement of the null is added."""
    last = [null.matrix()]

    def follow(m):
        A0, o0 = last[0]
        A1, o1 = null.matrix()
        if np.abs(A1 - A0).max() < 1e-12 and np.abs(o1 - o0).max() < 1e-12:
            return
        M = A1 @ np.linalg.inv(A0)
        for q in m.get_family():
            if len(q.points):
                q.points = (q.points - o0) @ M.T + o1
        last[0] = A1, o1
    child.add_updater(follow)
    return child


# ---- movement that never repeats itself
def wiggle(mob, amount=.08, speed=.5, seed=0):
    """Light, endless movement (in units, movements per second)."""
    s = {'t': 0., 'o': np.zeros(3)}
    ph = np.random.default_rng(seed).random((3, 3)) * 7

    def go(m, dt):
        s['t'] += dt
        w = 2 * math.pi * speed * np.array([1., 1.73, 2.61])
        o = amount * (np.sin(s['t'] * w + ph) * [.6, .3, .15]).sum(1)
        m.shift(o - s['o'])
        s['o'] = o
    mob.add_updater(go)
    return mob


def turning(mob, speed=30., axis=Z, about=None):
    """Turns for ever: degrees per second."""
    c = [about]

    def go(m, dt):
        p = c[0]() if callable(c[0]) else c[0]
        m.rotate(math.radians(speed) * dt, axis=axis, about_point=m.get_center() if p is None else np.asarray(p, float))
    mob.add_updater(go)
    return mob


def grow_from(new, old, run_time=1.6, path_arc=0., **k):
    """The new thing grows out of an old one, so a one-take film keeps its thread."""
    return TransformFromCopy(old, new, run_time=run_time, path_arc=path_arc, **k)
