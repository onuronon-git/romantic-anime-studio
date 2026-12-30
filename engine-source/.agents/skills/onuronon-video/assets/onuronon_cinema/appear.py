"""Nothing appears or leaves suddenly. Lines are drawn from their beginning, letters are written (outline, then colour), bodies grow.
It works on the finished picture only: the things themselves, their updaters and all proofs never notice it."""
import numpy as np
from manim import Animation, AnimationGroup, Arrow, Create, DrawBorderThenFill, FadeIn, FadeOut, LaggedStart, Uncreate, Unwrite, VMobject, Write, linear, smooth
from .solids import Dust, Mesh

SOON, GONE = .7, .4          # seconds in which something drawn itself in by self.add, or fades away by self.remove


def leaves(mob):
    return [m for m in mob.get_family() if len(m.points) and not getattr(m, 'cine_hidden', False)]


def quiet(mob):
    """Things that belong to the room, not to the story."""
    return isinstance(mob, Dust) or getattr(mob, 'is_floor', False) or getattr(mob, 'cine_quiet', False) or getattr(mob, 'cine_hidden', False)


def ink(m):
    """How much of a thing is to be seen: its size times how solid it is."""
    if isinstance(m, Mesh):
        o = float(m.rgba[:, 3].max()) * float(m.reveal)
    elif isinstance(m, VMobject):
        o = max(float(m.fill_rgbas[0][3]) if len(m.fill_rgbas) else 0., float(m.stroke_rgbas[0][3]) if len(m.stroke_rgbas) and np.max(m.stroke_width, initial=0) > 0 else 0.)
    elif isinstance(getattr(m, 'pixel_array', None), np.ndarray):
        o = float(m.pixel_array[..., 3].max()) / 255
    else:
        o = float(getattr(m, 'fill_opacity', 0) or 0)
    return o * getattr(m, 'cine_part', 1.)


def box(L):
    return np.array([np.min([m.points.min(0) for m in L], 0), np.max([m.points.max(0) for m in L], 0)])


def alike(a, b):
    """Two things fill the same place: one takes over from the other, so nothing appears."""
    return float(np.abs(a - b).max()) <= .04 * float(np.linalg.norm(a[1] - a[0])) + 1e-3


# ---- the picture of a thing that is only partly there
KEEP = ('points', 'fill_rgbas', 'stroke_rgbas', 'stroke_width', 'reveal', 'rgba', 'fill_opacity', 'pixel_array', 'cine_part')


def part(mob, p, away=False, skip=(), direct=False):
    """Shows only the part p (0 to 1) of a thing. Gives back what is needed to undo it."""
    L = [m for m in leaves(mob) if id(m) not in skip]
    undo = [(m, {k: m.__dict__[k] for k in KEEP if k in m.__dict__}) for m in L]
    arrows, done = [q for q in mob.get_family() if isinstance(q, Arrow)], set()
    units = []
    for a in arrows:
        F = [m for m in leaves(a) if id(m) not in skip and id(m) not in done]
        if F:
            units.append((F, a.points[0].copy()))
            done.update(map(id, F))
    units = sorted([([m], None) for m in L if id(m) not in done] + units, key=lambda u: next(i for i, m in enumerate(L) if m is u[0][0])) if arrows else [([m], None) for m in L]
    n = len(units)
    lag = 0. if away or n < 2 else min(4. / n, .25)
    for i, (F, root) in enumerate(units):
        e = p if away else smooth(min(max(p * (1 + lag * (n - 1)) - lag * i, 0.), 1.))
        for m in F:
            if e < 1:
                m.cine_part = e if not away else 1.
                fade(m, e) if away else shrink(m, e, root) if root is not None else draw(m, e)
    return undo


def shrink(m, e, root):
    m.points = root + (m.points - root) * max(e, 1e-4)
    if e <= 0:
        fade(m, 0.)


def fade(m, e):
    if isinstance(m, Mesh):
        m.rgba = m.rgba * [1, 1, 1, e]
        if e <= 0:
            m.reveal = 0.
    elif isinstance(m, VMobject):
        m.fill_rgbas, m.stroke_rgbas = m.fill_rgbas * [1, 1, 1, e], m.stroke_rgbas * [1, 1, 1, e]
    elif isinstance(getattr(m, 'pixel_array', None), np.ndarray):
        a = m.pixel_array.copy()
        a[..., 3] = (a[..., 3] * e).astype(a.dtype)
        m.pixel_array = a
    elif hasattr(m, 'fill_opacity'):
        m.fill_opacity = m.fill_opacity * e


def draw(m, e):
    if e <= 0 or not isinstance(m, (Mesh, VMobject)):
        return fade(m, e)
    size = np.ptp(m.points, 0)
    if isinstance(m, Mesh) and size.min() > .8 * size.max():     # a ball or a cube grows from its middle
        c = (m.points.min(0) + m.points.max(0)) / 2
        m.points = c + (m.points - c) * e
    elif isinstance(m, Mesh):
        m.reveal = m.reveal * e
    elif len(m.fill_rgbas) and m.fill_rgbas[0][3] > .01:          # like Write: the outline first, then the colour
        a, b = min(2 * e, 1.), max(2 * e - 1, 0.)
        f, g = m.fill_rgbas, m.stroke_rgbas if len(m.stroke_rgbas) else m.fill_rgbas
        wide = float(np.max(m.stroke_width, initial=0)) if g[0][3] > .01 else 0.
        m.fill_rgbas = f * [1, 1, 1, b]
        line = f[:1].copy() if wide == 0 else g.copy()
        line[:, 3] = line[:, 3] * (1 - b) if wide == 0 else line[:, 3]
        m.stroke_rgbas, m.stroke_width = line, np.array([wide or 1.6])
        if a < 1:
            cut(m, a)
    else:
        cut(m, e)


def cut(m, e):
    q = VMobject()
    q.pointwise_become_partial(m, 0, max(e, 1e-4))
    m.points = q.points


# ---- as an animation
class Appear(Animation):
    """The normal way for anything to come into the film, also for live drawings and tags: self.play(Appear(a, b, c)).
    away=True: it leaves softly."""

    def __new__(cls, *mobs, lag_ratio=.25, away=False, **k):
        if len(mobs) > 1:
            t = {q: k.pop(q) for q in ('run_time',) if q in k}
            return LaggedStart(*[cls(m, away=away, **k) for m in mobs], lag_ratio=0 if away else lag_ratio, **t)
        return super().__new__(cls)

    def __init__(s, mob, away=False, run_time=None, rate_func=linear, lag_ratio=0, **k):
        s.away, s.p, s.scene = away, 0., None
        k.pop('suspend_mobject_updating', None)
        super().__init__(mob, run_time=run_time or (.6 if away else 1.), rate_func=rate_func, introducer=not away, remover=away, suspend_mobject_updating=False, **k)

    def _setup_scene(s, scene):
        s.scene = scene
        scene._births[id(s.mobject)] = s.mobject, lambda: 1 - s.p if s.away else s.p, s.away, ()
        super()._setup_scene(scene)

    def interpolate_mobject(s, a):
        s.p = float(s.rate_func(min(max(a, 0.), 1.)))

    def clean_up_from_scene(s, scene):
        scene._births.pop(id(s.mobject), None)
        super().clean_up_from_scene(scene)


def Leave(*mobs, **k): return Appear(*mobs, away=True, **k)


def fit(a):
    """FadeIn, Create and Write have no effect on a drawing that is made anew in every picture. Here they get one."""
    if isinstance(a, AnimationGroup):
        L = [fit(q) for q in a.animations]
        if any(x is not y for x, y in zip(L, a.animations)):
            a.animations = L
            for i, q in enumerate(L):
                a.anims_with_timings['anim'][i] = q
        return a
    if isinstance(a, (FadeIn, FadeOut, Create, DrawBorderThenFill, Write)) and any(getattr(m, 'cine_live', False) for m in a.mobject.get_family()):
        return Appear(a.mobject, away=isinstance(a, (FadeOut, Uncreate, Unwrite)), run_time=a.run_time)
    if type(a) is Create and a.lag_ratio == 1 and len(leaves(a.mobject)) > 3:          # Manim draws the parts one after the other: each one in an instant
        return Appear(a.mobject, run_time=a.run_time)
    return a


class Presence:
    """The part of CinemaScene that looks after coming and going."""

    def _presence(s):
        s._births, s._ghosts, s._seen, s._playing, s.pops, s._ink, s._maybe = {}, [], set(), False, [], [], []

    def compile_animations(s, *a, **k):
        return [fit(q) for q in super().compile_animations(*a, **k)]

    def _timed(s, mob, skip):
        t0 = s.now
        s._births[id(mob)] = mob, lambda: (s.now - t0) / SOON, False, skip

    def _new(s, mob):
        """The parts of a thing that nobody has seen yet."""
        return [] if quiet(mob) or getattr(mob, 'cine_at_once', False) else [m for m in leaves(mob) if id(m) not in s._seen and ink(m) > .02]

    def add(s, *mobs, at_once=False):
        """As in Manim, but what is new draws itself in beside the next animation. at_once=True: it is simply there."""
        if not s._playing and s.now > 0 and not at_once:
            for m in mobs:
                L = s._new(m)
                if not L:
                    s._ghosts = [g for g in s._ghosts if g[0] is not m and m not in g[0].get_family() and g[0] not in m.get_family()]
                    continue
                b = box(L)
                same = next((g for g in s._ghosts if alike(box(g[2]), b)), None)
                if same:
                    s._ghosts.remove(same)
                else:
                    s._timed(m, {id(q) for q in leaves(m)} - {id(q) for q in L})
        return super().add(*mobs)

    def remove(s, *mobs, at_once=False):
        """As in Manim, but what is still to be seen fades away."""
        if not s._playing and s.now > 0 and not at_once:
            here = {id(q) for m in s.mobjects for q in m.get_family()}
            for m in mobs:
                L = [q for q in leaves(m) if id(q) in s._seen and id(q) in here] if not quiet(m) else []
                if L:
                    b = box(L)
                    twin = next((k for k, v in s._births.items() if leaves(v[0]) and v[1]() == 0 and alike(box(leaves(v[0])), b)), None)
                    if twin:
                        s._births.pop(twin)
                    else:
                        s._ghosts.append((m, s.now, L))
        return super().remove(*mobs)

    def only_while(s, mob, there, time=.4):
        """The thing is in the picture only as long as there() is true, and comes and goes softly."""
        q = {'p': float(bool(there())), 't': s.now}

        def p():
            d = (s.now - q['t']) / time
            q['p'], q['t'] = min(max(q['p'] + (d if there() else -d), 0.), 1.), s.now
            return q['p']
        s._rules = getattr(s, '_rules', []) + [(mob, p)]
        return mob

    def _begun(s, before):
        """A thing that first comes into the film by an animation that only moves it."""
        old = set(map(id, before))
        fresh = [m for m in s.mobjects if id(m) not in old and id(m) not in s._births]
        fresh = [(m, L) for m in fresh for L in [s._new(m)] if L]
        if fresh and s.now > 0:
            B = [box([m]) for q in before if not quiet(q) for m in leaves(q)] + [box(leaves(q)) for q in before if not quiet(q) and leaves(q)]
            for m, L in fresh:
                b = box(L)
                if np.linalg.norm(b[1] - b[0]) > .02 and max(map(ink, L)) > .3 and not any(alike(q, b) for q in B) and not any(id(q) in s._births for q in m.get_family()) and not any(id(m) in map(id, v[0].get_family()) for v in s._births.values()):
                    s._timed(m, {id(q) for q in leaves(m)} - {id(q) for q in L})

    def _dress(s):
        """Now the picture is taken: everything that is on its way is shown as far as it has come."""
        undo, F = [], set(map(id, (q for m in s.mobjects for q in m.get_family())))
        s._ghosts = [g for g in s._ghosts if s.now - g[1] < GONE and not any(id(q) in F for q in g[2])]
        for k, (m, p, away, skip) in list(s._births.items()):
            v = p()
            if v >= 1 and not away:
                if p.__name__ == '<lambda>' and p.__qualname__.startswith('Presence'):
                    s._births.pop(k)
                continue
            undo += part(m, v, away, skip)
        for m, p in getattr(s, '_rules', []):
            if id(m) in F:
                v = p()
                if v < 1:
                    undo += part(m, v)
        old = s.mobjects
        if s._ghosts:
            for m, t0, L in s._ghosts:
                undo += part(m, 1 - (s.now - t0) / GONE, True)
            s.mobjects = [*old, *[g[0] for g in s._ghosts]]
        s._seen = {id(m) for q in s.mobjects for m in q.get_family() if len(m.points) and ink(m) > .02}
        if s.planning and s.watched:
            s._look()

        def back():
            for m, d in reversed(undo):
                m.__dict__.pop('cine_part', None)
                m.__dict__.update(d)
            s.mobjects = old
        return back

    # ---- does anything still come or go suddenly? (silent run)
    def _look(s):
        now, tops = {}, []
        for q in s.mobjects:
            if quiet(q):
                continue
            L = [m for m in leaves(q)]
            for m in L:
                o = ink(m)
                b = box([m]) if o > .01 else None
                now[id(m)] = (o * float(np.linalg.norm(b[1] - b[0])) if o > .01 else 0., b)
            if L:
                tops.append((q, [id(m) for m in L]))
        H = s._ink
        total = lambda d, I: sum(d[i][0] for i in I if i in d)
        bounds = lambda d, I: (lambda B: np.array([np.min([b[0] for b in B], 0), np.max([b[1] for b in B], 0)]) if B else None)([d[i][1] for i in I if i in d and d[i][1] is not None])
        name = lambda q: str(getattr(q, 'tex_string', None) or getattr(q, 'text', None) or type(q).__name__)[:40]
        for c in s._maybe:                                       # some pictures later: was that already nearly all of it?
            c['wait'] -= 1
            c['most'] = max(c['most'], total(now, c['ids']))           # an arc that swings through zero grows on: no jump
            if c['wait'] == 0 and c['jump'] >= .6 * c['most']:
                s.pops.append({k: c[k] for k in ('t', 's', 'P', 'way')})
        s._maybe = [c for c in s._maybe if c['wait'] > 0]
        if H:
            was, tops0 = H[-1]
            come, go = [], []
            for q, I in tops:
                n, p = total(now, I), total(was, I)
                if n > .12 and n - p > .6 * n:                           # smaller than a letter: an arc that opens from zero
                    come.append((q, I, n - p, bounds(now, I)))
            for q, I in tops0:
                n, p = total(now, I), total(was, I)
                if p > .12 and p - n > .6 * p and p > .6 * max(total(h[0], I) for h in H):
                    go.append((q, I, p - n, bounds(was, I)))
            whole = lambda L: (lambda B: np.array([np.min([b[0] for b in B], 0), np.max([b[1] for b in B], 0)]))([c[3] for c in L if c[3] is not None]) if any(c[3] is not None for c in L) else None
            A, Z_ = whole(come), whole(go)
            if A is not None and Z_ is not None and alike(A, Z_):      # several pieces hand over to one formula, or one to several
                come, go = [], []
            for L, M, way in ((come, go, 'appears'), (go, come, 'vanishes')):
                for q, I, j, b in L:
                    if not any(c[3] is not None and alike(b, c[3]) for c in M):
                        c = {'t': s.now, 's': name(q), 'P': b, 'way': way, 'ids': I, 'jump': j, 'wait': 5, 'most': 0.}
                        if way == 'appears':
                            s._maybe.append(c)
                        else:
                            s.pops.append({k: c[k] for k in ('t', 's', 'P', 'way')})
        H.append((now, tops))
        del H[:-6]
