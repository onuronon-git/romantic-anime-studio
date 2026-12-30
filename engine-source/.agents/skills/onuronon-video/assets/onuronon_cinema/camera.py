"""The camera of the cinema engine: a real lens on a smooth path.

X goes right, Y goes into the depth, Z goes up. One unit is 5 cm for the lens, so f-numbers behave as on a small film set.
Every order (go, focus, orbit ...) is written down in a first silent run of the scene. The whole path is then smoothed at once,
so two moves flow into each other without a jerk, and the second run draws the pictures."""
import math
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from manim import Mobject
from .moves import EASES, MOVES, Pass, by_sight, ease_of, soft, timed

UNIT = 20.0           # units in a metre
HALF = 18.0           # half the width of the film in mm (full frame, 36 mm)
RATE = 120            # points of the path in a second
X, Y, Z = np.eye(3)
V = lambda *a: np.array(a, float)


def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-9)


def turn(v, axis, deg):
    """Vectors v (n,3) turned about one axis by angles in degrees (n or a number)."""
    a = np.radians(np.broadcast_to(np.asarray(deg, float), v.shape[:-1]))[..., None]
    k = unit(np.asarray(axis, float))
    return v * np.cos(a) + np.cross(k, v) * np.sin(a) + k * (v @ k)[..., None] * (1 - np.cos(a))


def turn_each(v, axis, deg):
    """Every vector turned about its own axis."""
    a = np.radians(deg)[:, None]
    return v * np.cos(a) + np.cross(axis, v) * np.sin(a) + axis * (v * axis).sum(1, keepdims=True) * (1 - np.cos(a))


def corners(mob):
    """The points that a camera must not cut off."""
    if callable(mob) and not isinstance(mob, Mobject):
        mob = mob()
    if isinstance(mob, (list, tuple)) and len(mob) and isinstance(mob[0], Mobject):
        return np.vstack([corners(m) for m in mob])
    if not isinstance(mob, Mobject):
        return np.atleast_2d(np.asarray(mob, float))
    P = [m.points for m in mob.get_family() if len(m.points)]
    if not P:
        return mob.get_center()[None]
    P = np.vstack(P)
    if len(P) > 600:
        # extreme points in 26 directions are enough
        d = np.array([(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if a or b or c], float)
        P = P[np.unique((P @ d.T).argmax(0))]
    return P


def face_of(mob):
    """Where a thing looks and which way is up on it, as stand() and lay() stored it."""
    if isinstance(mob, (list, tuple)) and len(mob):
        return face_of(mob[0])
    for m in (mob.get_family() if isinstance(mob, Mobject) else ()):
        if getattr(m, 'cine_face', None) is not None:
            return m.cine_face
    return -Y, Z


class Station:
    """One place where the camera rests: relative to a thing, so it stays right when the thing moves."""

    def __init__(s, cam, target, fill=.62, angle=(0, 0), mm=None, f=None, dist=None, at=None, look=None, focus=None, follow=False,
                 shift=(0, 0), drift=1., roll=0., up=None, face=None, facing=None, ahead=0.):
        s.ahead = ahead
        s.mm, s.f, s.shift, s.drift, s.roll = mm, f, shift, drift, roll
        s.target, s.follow, s.focus, s.orbit, s.push = target, follow, focus, [], []
        P = corners(target)
        s.box, s.c0 = P, (P.min(0) + P.max(0)) / 2
        n, u = face_of(target)
        if face is not None:
            n, u = {'front': (-Y, Z), 'back': (Y, Z), 'left': (-X, Z), 'right': (X, Z), 'top': (Z, Y)}[face]
        if facing is not None:
            n = unit(V(*facing))
        s.n, s.u = unit(n), unit(u if up is None else V(*up))
        s.live = cam.probe(target if look is None else look, follow)
        s.sharp = None if focus is None else cam.probe(focus, True)
        s.pos_live = None
        if at is not None:                                   # a fixed or moving place, given by hand
            s.pos_live = cam.probe(at, True)
            s.d = 1.
            return
        side = np.cross(s.u, s.n)
        d = turn(turn(s.n[None], side, -angle[1]), s.u, angle[0])[0]
        s.dir = d
        s.d = dist or s.fit(P - s.c0, d, fill, mm, cam.aspect)

    def fit(s, Q, d, fill, mm, aspect):
        """Nearest distance at which every point stays inside the wanted part of the picture."""
        r = unit(np.cross(-d, s.up_at(d)))
        u = np.cross(r, -d)
        w = HALF / mm * fill
        h = w / aspect
        z = Q @ d
        return float(max(np.max(np.abs(Q @ r) / w + z), np.max(np.abs(Q @ u) / h + z), .3))

    def up_at(s, d):
        return s.u if abs(d @ s.u) < .995 else unit(s.n + 1e-6)

    def ramps(s, L, t):
        v = np.zeros_like(t)
        for t0, T, a, ease in L:
            v += a * ease_of(ease)((t - t0) / max(T, 1e-3))
        return v

    def pose(s, t, t0, mm, cam):
        c = cam.read(s.live, t)
        if s.pos_live is not None:
            p = cam.read(s.pos_live, t)
            return p, c
        yaw = s.ramps([o[:2] + (o[2], o[4]) for o in s.orbit], t)
        pit = s.ramps([o[:2] + (o[3], o[4]) for o in s.orbit], t)
        q = np.maximum(t - t0, 0)
        yaw = yaw + (cam.forward is None) * s.drift * 2.2 * np.sin(q * .33) * (1 - np.exp(-q / 2))           # the camera never stands dead still
        d = np.repeat(s.dir[None], len(t), 0)
        axis = s.u if abs(s.n @ s.u) < .9 else Z
        d = turn(d, axis, yaw)
        side = unit(np.cross(np.broadcast_to(axis, d.shape), d))
        a = np.radians(pit)[:, None]
        d = d * np.cos(a) + np.cross(d, side) * np.sin(a)
        dist = s.d * (1 - .035 * s.drift * (1 - np.exp(-q / 5))) * np.exp(-s.ramps(s.push, t)) * s.zoom(t, mm)
        # the thing may stand beside the middle of the picture
        if s.shift != (0, 0):
            r = unit(np.cross(-d, np.broadcast_to(s.u, d.shape)))
            v = np.cross(r, -d)
            w = (dist * HALF / mm)[:, None]
            c = c - r * w * s.shift[0] - v * w * s.shift[1] / cam.aspect
        return c + d * dist[:, None], c

    lock = None

    def zoom(s, t, mm):
        """Dolly zoom: the distance follows the lens so the thing keeps its size."""
        if s.lock is None:
            return 1.
        t0, m0 = s.lock
        return np.where(t >= t0, mm / m0, 1.)


class Camera:
    """scene.cam. Orders begin at the present second of the film and run beside the animations."""

    def __init__(s, scene, name='main', aspect=16 / 9):
        s.scene, s.name, s.aspect = scene, name, aspect
        s.stations, s.go_t, s.lens, s.focuses, s.shakes = [], [], [], [], []
        s.probes, s.solved, s.end, s.cuts = [], None, 0., []

    now = property(lambda s: float(s.scene.renderer.time))
    planning = property(lambda s: s.scene.planning)

    # ---- things the camera looks at, measured in every picture of the silent run
    def probe(s, what, live):
        s.probes.append({'what': what, 'live': live, 'from': s.now, 't': [], 'p': [], 'fixed': None})
        q = s.probes[-1]
        q['fixed'] = s.measure(q)
        return len(s.probes) - 1

    def measure(s, q):
        w = q['what']
        if callable(w) and not isinstance(w, Mobject):
            return np.asarray(w(), float)
        if isinstance(w, Mobject) or isinstance(w, (list, tuple)) and len(w) and isinstance(w[0], Mobject):
            L = [m.points for q_ in (w if isinstance(w, (list, tuple)) else [w]) for m in q_.get_family() if len(m.points)]
            if not L:
                return corners(w).mean(0)
            return (np.min([p.min(0) for p in L], 0) + np.max([p.max(0) for p in L], 0)) / 2
        w = np.asarray(w, float)
        return (w.min(0) + w.max(0)) / 2 if w.ndim == 2 else w.reshape(3)

    def wake(s, w):
        """A formula that is not written yet already rides with its thing: the camera must know where it will be."""
        F = [m for v in (w if isinstance(w, (list, tuple)) else [w]) if isinstance(v, Mobject) for m in v.get_family() if m.updaters]
        if F:
            seen = {id(m) for v in s.scene.mobjects for m in v.get_family()}
            for m in F:
                if id(m) not in seen:
                    m.update(0, recursive=False)

    def sample(s):
        for q in s.probes:
            if q['live']:
                s.wake(q['what'])
                q['t'].append(s.now)
                q['p'].append(s.measure(q))

    def read(s, i, t):
        q = s.probes[i]
        if not q['live'] or not q['t']:
            return np.repeat(q['fixed'][None], len(t), 0)
        P = np.array(q['p'])
        return np.stack([np.interp(t, q['t'], P[:, k]) for k in range(3)], 1)

    # ---- orders
    def start(s, target, mm=35, f=16., **k):
        """The first picture. k: fill, angle=(sideways, up), dist, shift=(x, y), follow, focus, roll, face='top' ..., or at=(x,y,z)."""
        if s.planning:
            s.lens.append((0., 0., 'mm', float(mm), None))
            s.lens.append((0., 0., 'f', float(f), None))
            s._add(0., 0., target, mm=mm, f=f, **k)
        return s

    forward = None     # LayerScene: the camera always looks along Y; the number is the largest tilt in degrees while it moves

    def _add(s, t, T, target, ease=None, via=(), cut=False, arc=(0, 0), bank=0., split=0., **k):
        if s.forward is not None:
            bad = [q for q in ('angle', 'face', 'facing', 'roll', 'ahead', 'up') if k.get(q)] + ['bank'] * bool(bank)
            if bad:
                raise ValueError(f"{', '.join(bad)}: this camera always looks straight ahead (LayerScene). It moves sideways, up, down and forward")
            k['facing'], k['up'] = (0, -1, 0), (0, 0, 1)
        s.wake(target)
        S = Station(s, target, **k)
        S.arc, S.bank, S.passes, S.split, pts = arc, bank, [], split, []
        if not callable(ease) and ease != 'auto':
            ease_of(ease)                                               # a wrong name is told at once
        for v in via:
            if isinstance(v, Pass):                                     # a thing to see on the way: a place in front of it
                Q = Station(s, v.thing, fill=v.fill, mm=k['mm'])
                side = np.cross(Q.u, Q.n)
                pts.append(Q.c0 + Q.dir * Q.d + (side * v.side + Q.u * v.up) * Q.d)
                S.passes.append((len(pts), v, Q.c0))
            else:
                pts.append(np.asarray(v, float))
        s.stations.append(S)
        s.go_t.append((t, T, ease, pts, cut))
        return S

    def go(s, target, time=3., mm=None, f=None, ease=None, via=(), move=None, **k):
        """Fly to a thing. via: points to pass on the way (through a ring, over a wall), or Pass(thing) to look at one in passing.
        ahead (0 to 1): on the way the camera looks where it flies. arc=(sideways, up): a bend, as part of the way. bank: leans into bends (degrees).
        move: a ready way to fly (MOVES). ease: the speed (EASES, two influences, a speed graph or a function). Without both, a long flight
        is slow beside things and fast where there is nothing to see ('auto'), a short one is 'soft'. Runs beside the next animations."""
        if move:
            if move not in MOVES:
                raise ValueError(f"unknown move '{move}'. There are: {', '.join(MOVES)}")
            k = {**MOVES[move], **k}
            ease = ease or k['ease']
            k.pop('ease')
        if s.planning:
            t, m, a = s.now, s.last('mm'), s.last('f')
            mm, f = float(mm or m), float(f or a)
            if mm != m:
                s.lens.append((t, time, 'mm', mm, None))
            if f != a:
                s.lens.append((t, time, 'f', f, None))
            s._add(t, time, target, ease=ease, via=via, mm=mm, f=f, **k)
        s.busy = s.now + time
        return s

    def cut(s, target, **k):
        """A hard cut to another view. Not for one-take films."""
        if s.planning:
            s.cuts.append(s.now)
        return s.go(target, time=0., **k)

    def last(s, what):
        return next((v for t, T, w, v, _ in reversed(s.lens) if w == what), {'mm': 35., 'f': 16.}[what])

    def zoom(s, mm, time=2., dolly=False, ease=None):
        """Change the lens. dolly=True keeps the thing at its size while the space behind it stretches."""
        if s.planning:
            if dolly:
                s.stations[-1].lock = (s.now, s.last('mm'))
            s.lens.append((s.now, time, 'mm', float(mm), ease))
        s.busy = max(s.busy, s.now + time)
        return s

    def aperture(s, f, time=1., ease=None):
        if s.planning:
            s.lens.append((s.now, time, 'f', float(f), ease))
        return s

    def focus(s, target, time=.9, ease=None):
        """Pull the focus to another thing, the camera stays."""
        if s.planning:
            s.focuses.append((s.now, time, s.probe(target, True), len(s.stations), ease))
        return s

    def orbit(s, yaw=0., pitch=0., time=4., ease='soft'):
        """Turn round the thing the camera looks at."""
        if s.forward is not None:
            raise ValueError('orbit turns the camera: not in a LayerScene. Use go, visit or push')
        if s.planning:
            s.stations[-1].orbit.append((s.now, time, float(yaw), float(pitch), ease))
        s.busy = max(s.busy, s.now + time)
        return s

    def push(s, amount=.3, time=3., ease='soft'):
        """Move closer (0.3 = about a quarter nearer) or, below zero, away."""
        if s.planning:
            s.stations[-1].push.append((s.now, time, float(amount), ease))
        s.busy = max(s.busy, s.now + time)
        return s

    def shake(s, amount=1., time=.6):
        """A hit: 1 is a door that slams, 3 an explosion."""
        if s.planning:
            s.shakes.append((s.now, time, amount))
        return s

    hand = 0.          # movement of a camera on a shoulder, 0 to 1
    busy = 0.

    def arrive(s, extra=0.):
        """Wait until the camera has arrived."""
        d = s.busy - s.now + extra
        if d > .02:
            s.scene.wait(d)
        return s

    # ---- the whole path
    def curve(s, what, t):
        v = np.full(len(t), np.log(next(q[3] for q in s.lens if q[2] == what)))
        for t0, T, w, a, ease in s.lens:
            if w == what:
                e = ease_of(ease)((t - t0) / T) if T > 0 else (t >= t0) * 1.
                v = v * (1 - e) + math.log(a) * e
        return np.exp(v)

    def solve(s, end):
        if not s.stations:
            s.start(np.zeros(3), dist=16, mm=35, f=8)
        s.end = end
        n = int(end * RATE) + RATE
        t = np.arange(n) / RATE
        mm, f = s.curve('mm', t), s.curve('f', t)
        P = L = U = D = None
        for S, (t0, T, ease, via, cut) in zip(s.stations, s.go_t):
            p, c = S.pose(t, t0 + T, mm, s)
            sharp = c if S.sharp is None else s.read(S.sharp, t)
            up = np.repeat(S.u[None], n, 0)
            if S.roll:
                up = turn(up, unit(c[-1] - p[-1]), S.roll)
            if P is None:
                P, L, U, D = p, c, up, sharp
                continue
            q = (t - t0) / T if T > 0 else (t >= t0) * 1.
            E, bent, spots = s.way(S, t0, T, ease, via, P, p, t) if T > 0 else (ease_of('soft'), None, [])
            e = E(q)[:, None]
            el = E(np.clip(q / .88, 0, 1))[:, None]                      # the eye arrives a little before the body
            ef = soft((q - .2) / .7)[:, None]
            N = P * (1 - e) + p * e
            if bent is not None:
                N = N + bent(e[:, 0]) * ((e > 0) & (e < 1))
            look = L * (1 - el) + c * el
            if S.ahead and T > 0:
                w = (S.ahead * soft(q / .3) * soft((1 - q) / .45))[:, None]
                step = np.gradient(N, axis=0)
                far = np.linalg.norm(look - N, axis=1, keepdims=True)
                look = look * (1 - w) + (N + step / np.maximum(np.linalg.norm(step, axis=1, keepdims=True), 1e-9) * far) * w
            for k, v, m in spots:                                       # turns to the things it passes
                w = (v.look * np.exp(-((e[:, 0] - k) / .16) ** 2) * soft(e[:, 0] / .1) * soft((1 - e[:, 0]) / .1))[:, None]
                look = look * (1 - w) + m * w
            U = U * (1 - el) + up * el
            if S.bank and T > 0:
                U = s.lean(N, look, U, S.bank, (q > 0) & (q < 1))
            P, L = N, look
            D = D * (1 - ef) + sharp * ef
        for t0, T, i, k, ease in s.focuses:                                       # until the next flight takes the focus with it
            nxt = s.go_t[k][0] if k < len(s.go_t) else 1e9
            q = s.read(i, t)
            e = ease_of(ease)((t - t0) / max(T, 1e-3))
            if nxt < 1e9:
                e = e * (1 - soft((t - nxt) / max(s.go_t[k][1] * .6, .05)))
            D = D * (1 - e[:, None]) + q * e[:, None]
        g = lambda v, sig=.16: s.smooth(v, sig * RATE, t)
        P, L, U = g(P), g(L), unit(g(U, .3))
        if s.forward is not None:                                           # straight ahead; it leans a little to where it goes and is exactly straight at rest
            far = np.maximum((D - P)[:, 1:2], .5)
            v = np.gradient(P, axis=0) * RATE / far
            v = np.where(np.abs(v) < .004, 0, v)
            a = np.radians(s.forward) * g(np.tanh(v[:, [0, 2]] / .45), .3)
            F = np.stack([np.sin(a[:, 0]) * np.cos(a[:, 1]), np.cos(a[:, 0]) * np.cos(a[:, 1]), np.sin(a[:, 1])], 1)
            L, U = P + F * far, np.repeat(Z[None], n, 0)
        if s.hand:
            w = lambda a, *q: sum(np.sin(t * 2 * math.pi * f0 + a * 7 + i) / (i + 1) for i, f0 in enumerate(q))[:, None]
            r = s.hand * np.linalg.norm(L - P, axis=1, keepdims=True) * .006
            L = L + r * (w(1, .31, .73, 1.27) * X + w(2, .27, .61, 1.13) * Z + w(3, .23, .67, 1.21) * Y * .5)
        for t0, T, a in s.shakes:
            q = np.clip(t - t0, 0, None)[:, None]
            k = np.exp(-q * 4 / T) * (t >= t0)[:, None] * a * .02 * np.linalg.norm(L - P, axis=1, keepdims=True)
            L = L + k * (np.sin(q * 61) * X + np.sin(q * 73 + 1) * Z)
        F = unit(L - P)
        z = np.maximum(((D - P) * F).sum(1), .15)
        z = 1 / s.smooth(1 / z[:, None], .1 * RATE, t)[:, 0]                # a focus ring turns evenly in 1/distance
        s.solved = {'t': t, 'P': P, 'L': L, 'U': U, 'mm': np.exp(g(np.log(mm)[:, None])[:, 0]), 'f': f, 'z': z}
        return s

    def way(s, S, t0, T, ease, via, P, p, t):
        """The line of a flight, and how much of it is behind the camera at each part of the time. The speed is a true speed along the bend."""
        i0, i1 = np.searchsorted(t, [t0, t0 + T]).clip(0, len(t) - 1)
        A, B = P[i0], p[i1]
        u, D = np.linspace(0, 1, 700), B - A
        far = float(np.linalg.norm(D))
        k, bend = None, []
        if len(via):
            pts = np.array([A, *via, B])
            k = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1) ** .75)]
            k /= k[-1]
            off = pts - A - D * k[:, None]                              # so far the way without the points lies beside them
            off[0] = off[-1] = 0
            hold = [CubicSpline(k, off)]
            bend.append(lambda x: hold[0](x))
        if any(S.arc):
            side = unit(np.cross(D, Z)) if np.linalg.norm(np.cross(D, Z)) > 1e-6 else X
            bow = (side * S.arc[0] + Z * S.arc[1]) * far
            bend.append(lambda x: bow * (16 * (x * (1 - x)) ** 2)[:, None])
        if S.split:                                                     # sideways first, into the depth later: so it passes beside the last thing
            c_ = S.split
            bend.append(lambda x: np.stack([D[0] * (1 - (1 - x) ** c_ - x), D[1] * (x ** c_ - x), D[2] * (1 - (1 - x) ** c_ - x)], 1))
        bent = (lambda x: sum(f(np.clip(x, 0, 1)) for f in bend)) if bend else None
        base = A + D * u[:, None]
        G = base + (bent(u) if bent else 0)
        l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=1))]
        spots = [(k[i], v, m) for i, v, m in S.passes]
        near = [q.d for q in (s.stations[s.stations.index(S) - 1], S)]
        if ease is None:
            ease = 'auto' if l[-1] > 1.2 * max(near) and T > 1.6 else 'soft'
        if l[-1] < 1e-3:
            return ease_of(ease), bent, spots
        if ease == 'auto' or spots:
            v = np.ones(len(u))
            if ease == 'auto':
                seen = [q for f in getattr(s.scene, '_frames', []) if t0 - .3 <= f['t'] <= t0 + T + .3 for q in f['drawn']]
                v = by_sight(G, l, np.vstack([s.stations[s.stations.index(S) - 1].box, S.box, *seen[::max(1, len(seen) // 400)]]))
            for x, q, m in spots:
                v = v * (1 - (1 - q.speed) * np.exp(-((u - x) / .15) ** 2))
            E = timed(l, v, ease_of('float')) if ease == 'auto' and spots else timed(l, v) if ease == 'auto' else timed(l, v, ease_of(ease))
        else:
            E = ease_of(ease)

        def part(q):
            w = E(q)
            c = np.clip(w, 0, 1)
            return np.interp(c * l[-1], l, u) + (w - c)
        if len(via):                                                    # both ends may still move during the flight: pass the points all the same
            e = part((t[i0:i1 + 1] - t0) / T)
            real = P[i0:i1 + 1] * (1 - e[:, None]) + p[i0:i1 + 1] * e[:, None]
            off[1:-1] = (np.array(pts) - np.stack([np.interp(k, np.maximum.accumulate(e), real[:, j]) for j in range(3)], 1))[1:-1]
            if any(S.arc):
                off[1:-1] -= bow * (16 * (k * (1 - k)) ** 2)[1:-1, None]
            if S.split:
                off[1:-1] -= bend[-1](k)[1:-1]
            hold[0] = CubicSpline(k, off)
        return part, bent, spots

    def lean(s, N, look, U, bank, on):
        """Leans into the bend like a plane."""
        F = unit(look - N)
        a = gaussian_filter1d(np.gradient(np.gradient(N, axis=0), axis=0), .3 * RATE, axis=0, mode='nearest')
        side = (a * unit(np.cross(F, U))).sum(1) * on
        w = gaussian_filter1d(side / max(np.abs(side).max(), 1e-9), .25 * RATE)
        return turn_each(U, F, bank * w)

    def smooth(s, v, sig, t):
        cuts = [0, *[int(round(c * RATE)) for c in s.cuts], len(t)]
        return np.vstack([gaussian_filter1d(v[a:b], sig, axis=0, mode='nearest') for a, b in zip(cuts, cuts[1:]) if b > a])

    def at(s, t):
        """The camera at one moment: place, axes, lens, focus."""
        S = s.solved
        x = min(max(t * RATE, 0), len(S['t']) - 1.001)
        i, a = int(x), x - int(x)
        if any(i < c * RATE <= i + 1 for c in s.cuts):
            a = 1. if t >= min(s.cuts, key=lambda c: abs(c - t)) else 0.
        q = lambda k: S[k][i] * (1 - a) + S[k][i + 1] * a
        p, F = q('P'), unit(q('L') - q('P'))
        r = np.cross(F, q('U'))
        r = unit(r) if np.linalg.norm(r) > 1e-6 else X
        mm = float(q('mm'))
        return {'p': p, 'F': F, 'R': r, 'U': np.cross(r, F), 'mm': mm, 'w': HALF / mm, 'h': HALF / mm / s.aspect, 'z': float(q('z')), 'a': mm / 1000 * UNIT / (2 * float(q('f'))), 'f': float(q('f'))}

    def project(s, pts, t):
        """Points on the picture: x and y from -1 to 1, and the distance."""
        c = s.at(t)
        q = np.atleast_2d(pts) - c['p']
        z = q @ c['F']
        return np.stack([q @ c['R'] / (np.maximum(z, 1e-6) * c['w']), q @ c['U'] / (np.maximum(z, 1e-6) * c['h']), z], 1)
