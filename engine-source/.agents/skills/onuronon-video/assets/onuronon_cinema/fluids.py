"""Smoke, fire, water. Not a film loop: every puff, flame and wave follows a formula of physics, so any moment can be drawn directly and repeats exactly.
Smoke: a warm plume slows down as height^(-1/3) and widens evenly (Morton, Taylor, Turner 1956), the wind takes it along.
Fire: hot gas speeds up as 6.8 sqrt(height) m/s (McCaffrey 1979) and flickers 1.5 / sqrt(width) times a second.
Water: waves of length L run with omega^2 = g k tanh(k depth); a drop makes the true ring waves of a disturbed surface."""
import math
import numpy as np
from manim import ManimColor, Mobject, config
from .solids import MATERIALS, Mesh, Sheet, Tube, X, Y, Z, grid_faces, rgba

G = 9.81
fract = lambda x: x - np.floor(x)
soft = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0., 1.))


class Puffs(Mobject):
    """Soft clouds that turn to the camera. fill() sets places, sizes and colours for the time s.t. The source is a point or a function that gives one."""
    glows, cine_quiet = False, True                                         # it grows from its source by itself
    rate, life = 30., 4.

    def __init__(s, source=(0, 0, 0), seed=1, opacity=1., strength=1., before=0., ground=None, **k):
        s.source = source if callable(source) else (lambda q=np.asarray(source, float): q)
        s.t, s.opacity, s.strength, s.ground, s.seed = float(before), opacity, strength, -1e9 if ground is None else ground, seed
        g = np.random.default_rng(seed)
        s.dice = g.random((4096, 8))
        s.trail, s.on = [(-before - 1., np.asarray(s.source(), float)), (0., np.asarray(s.source(), float))], [[0., 1e9]]
        s.rgba = np.ones((1, 4))
        s.c, s.size, s.info, s.before = np.zeros((0, 4)), np.zeros(0), np.zeros((0, 3)), None
        super().__init__(**k)
        s.refresh()
        s.add_updater(lambda m, dt: m.tick(dt))

    def reset_points(s):
        s.points = np.zeros((0, 3))

    generate_points = init_colors = lambda s: s

    def power(s):
        return float(s.strength.get_value() if hasattr(s.strength, 'get_value') else s.strength)

    def tick(s, dt):
        if dt > 0:
            s.t += dt
            p = np.asarray(s.source(), float)
            s.trail.append((s.t, p))
            while len(s.trail) > 3 and s.trail[1][0] < s.t - s.life * 1.3 - 1:
                s.trail.pop(0)
        s.refresh()

    def stop(s):
        """Nothing new comes out; what is in the air goes its way."""
        s.on[-1][1] = min(s.on[-1][1], s.t)
        return s

    def go_on(s):
        s.on.append([s.t, 1e9])
        return s

    def born(s):
        """All that is in the air now: number, age, place of birth, dice."""
        a, b = max(math.ceil((s.t - s.life) * s.rate), 0), math.floor(s.t * s.rate)
        i = np.arange(a, b + 1)
        T = i / s.rate
        ok = np.zeros(len(i), bool)
        for t0, t1 in s.on:
            ok |= (T >= t0) & (T < t1)
        i, T = i[ok], T[ok]
        q = np.array([x[0] for x in s.trail])
        P = np.array([x[1] for x in s.trail])
        O = np.stack([np.interp(T, q, P[:, k]) for k in range(3)], 1) if len(T) else np.zeros((0, 3))
        V = (np.stack([np.interp(T + .02, q, P[:, k]) for k in range(3)], 1) - np.stack([np.interp(T - .04, q, P[:, k]) for k in range(3)], 1)) / .06 if len(T) else np.zeros((0, 3))
        return i, s.t - T, T, O, V, s.dice[i % len(s.dice)]

    def refresh(s):
        P, size, c, info = s.fill()
        s.points, s.size, s.c, s.info = P, size, c, info
        return s

    def array(s, moving=True):
        n = len(s.points)
        if s.opacity < .004 or not n:
            s.before = None
            return None
        old = s.points if not moving or s.before is None else s.points - s.speed / 24.
        q = np.array([(-1, -1), (1, -1), (-1, 1), (-1, 1), (1, -1), (1, 1)], 'f4')
        a = np.empty((n, 6, 17), 'f4')
        a[:, :, 0:3], a[:, :, 3:6], a[:, :, 6], a[:, :, 7:11], a[:, :, 11:15], a[:, :, 15:17] = old[:, None], s.points[:, None], s.size[:, None], s.c[:, None], np.column_stack([s.info, np.full(n, s.ground)])[:, None], q
        a[:, :, 10] *= s.opacity
        s.before = True
        return a

    def set_opacity(s, o, family=True):
        s.opacity = o
        return s

    def fade(s, darkness=.5, family=True):
        s.opacity *= 1 - darkness
        return s

    def interpolate_color(s, a, b, alpha):
        s.opacity = a.opacity * (1 - alpha) + b.opacity * alpha


class Smoke(Puffs):
    """Smoke or steam that rises from a source. width: of the mouth (m), speed: at the mouth (m/s), wind: (x, y) m/s, thick: 0 to 1.
    smoke = Smoke(lambda: train.engine.at(*train.engine.chimney), width=.4, color='#D9DEE6'); smoke.stop() ends it."""

    def __init__(s, source=(0, 0, 0), width=.3, speed=1.6, wind=(.4, 0.), color='#8F97A3', thick=.75, life=5., rate=34, rise=1., sun=(-.45, -.55, .8), **k):
        s.mouth, s.v0, s.wind, s.life, s.rate, s.rise, s.thick = width, speed, np.array([*wind, 0.][:3], float), life, rate, rise, thick
        s.tone = np.array(ManimColor(color).to_rgb()) ** 2.2
        s.sun = np.array(sun) / np.linalg.norm(sun)
        super().__init__(source, **k)

    def fill(s):
        i, a, T, O, V, d = s.born()
        r0, w = s.mouth / 2, s.v0
        z0 = r0 / .13                                                       # the plume behaves as if it came from a point below the mouth
        z = z0 * ((1 + 4 / 3 * w * a / z0) ** .75 - 1) * s.rise
        b = r0 + .15 * z
        f = min(1.5 / math.sqrt(s.mouth), 3.)                               # it leaves the mouth in beats
        beat = lambda q, n: np.sin(2 * np.pi * (f * q * n + .13 * n * n)) / n
        m1, m2 = beat(T, 1) + beat(T, .37) * .6 + beat(T, 2.3) * .5, beat(T + .4, .61) + beat(T + 1.3, 1.45) * .7
        grow = soft(z / (6 * r0))
        axis = np.stack([m1, m2, 0 * a], 1) * (b * .34 * grow)[:, None]
        ph, q = 2 * np.pi * d[:, 0], np.sqrt(d[:, 1]) * .78                 # its place in the plume, rolling outwards and in again as in a ring vortex
        roll = 1.1 * a * w / (b + r0) + 2 * np.pi * d[:, 2]
        ring = q + .20 * np.sin(roll)
        off = np.stack([np.cos(ph) * ring, np.sin(ph) * ring, .38 * np.cos(roll) + .5 * (d[:, 3] - .5)], 1) * b[:, None]
        tc = 1.2 * s.mouth / .3
        way = s.wind[None] * (a - .8 * tc * (1 - np.exp(-a / (.8 * tc))))[:, None] + V * (.35 * (1 - np.exp(-a / .35)))[:, None]
        P = O + axis + off + way + Z * z[:, None]
        s.speed = s.wind[None] * (1 - np.exp(-a / (.8 * tc)))[:, None] + Z * (w * (1 + 4 / 3 * w * a / z0) ** -.25 * s.rise)[:, None]
        size = b * (.62 + .30 * d[:, 4]) + .02 * r0
        u = a / s.life
        p = s.power()
        al = s.thick * p * soft(a / (.35 * s.mouth / w + .05)) * (1 - soft((u - .35) / .65)) * np.clip((r0 / b) ** .55 * 1.05, 0, 1)
        lit = np.clip(.62 + .55 * (off + axis * .3) @ s.sun / b, .16, 1.15)
        c = np.column_stack([np.repeat(s.tone[None], len(a), 0) * (.88 + .24 * d[:, 5])[:, None], al])
        return P, size, c, np.column_stack([d[:, 6], lit, 0 * a])


HOT = [(0., (1.9, 1.35, .62)), (.25, (2.0, 1.12, .30)), (.5, (1.75, .62, .09)), (.75, (1.05, .22, .025)), (1., (.35, .05, .008))]


def hot(u, table=HOT):
    x = [q[0] for q in table]
    return np.stack([np.interp(u, x, [q[1][k] for q in table]) for k in range(3)], 1)


class Fire(Puffs):
    """A flame. width: of the burning place, height: middle height of the flame (m), wind: (x, y) m/s. It lights solid things around it.
    A camp fire: Fire(width=.6, height=1.1); a candle: Fire(width=.016, height=.035)."""
    glows = True

    def __init__(s, source=(0, 0, 0), width=.6, height=1.1, wind=(0., 0.), rate=None, light=1., **k):
        s.mouth, s.tall, s.wind, s.light = width, height, np.array([*wind, 0.][:3], float), light
        s.life = 2 * math.sqrt(height * 1.5) / 6.8 + .10 * math.sqrt(height)
        s.rate = rate or 150 / s.life
        super().__init__(source, **k)

    def fill(s):
        i, a, T, O, V, d = s.born()
        H, r = s.tall * max(s.power(), 0.) ** .4 + 1e-6, s.mouth / 2
        f = 1.5 / math.sqrt(s.mouth)
        life = s.life * (.55 + .5 * d[:, 5])                                # some tongues are short, some long
        z = (6.8 * a / 2) ** 2 + .35 * math.sqrt(H) * a
        v = 6.8 * np.sqrt(np.maximum(z, 0)) + .35 * math.sqrt(H)
        u = np.clip(a / life, 0, 1)
        h = z / H
        neck = (1 - .72 * soft(h / 1.15)) * (1 + .20 * np.sin(2 * np.pi * f * T) * soft(h * 2.5))
        ph, q = 2 * np.pi * d[:, 0], np.sqrt(d[:, 1])
        bend = np.stack([np.sin(2 * np.pi * (f * .5 * T + .1)) + .6 * np.sin(2 * np.pi * (f * 1.31 * T)), np.sin(2 * np.pi * (f * .43 * T + .35)) + .6 * np.sin(2 * np.pi * (f * 1.13 * T + .2)), 0 * a], 1) * (.16 * r * h ** 1.2 + .035 * H * h ** 1.5)[:, None]
        P = O + bend + np.stack([np.cos(ph) * q, np.sin(ph) * q, 0 * a], 1) * (r * .86 * neck)[:, None] + Z * z[:, None] + s.wind * (a * soft(h * 2))[:, None]
        s.speed = Z * v[:, None] + s.wind
        size = (r * (.40 + .24 * d[:, 4]) * (1 - .30 * u) + .035 * H) * (.55 + .45 * soft(u * 5))
        c = hot(np.clip(.10 + .55 * q * .6 + u * .72 + .16 * (d[:, 6] - .5), 0, 1))
        blue = (1 - soft(h * 9)) * .55                                      # at the foot the gas burns clean and blue
        c = c * (1 - blue)[:, None] + np.array([.10, .22, .75]) * blue[:, None]
        al = .34 * s.power() ** .5 * soft(u * 7) * (1 - soft((u - .45) / .55))
        flick = 1 + .13 * math.sin(2 * math.pi * f * s.t) + .07 * math.sin(2 * math.pi * f * 2.3 * s.t + 1)
        s.cine_lamp = (*(np.asarray(s.source(), float) + [0, 0, .45 * H]), *(np.array([1., .47, .15]) * s.light * s.opacity * flick * 2.6 * s.power() * soft(s.t / max(s.life, .3))), max(.75 * H, .02))
        return P, size, np.column_stack([c, al]), np.column_stack([d[:, 6], v / max(H, 1e-6) * .16, 1 + 0 * a])


class Jet(Puffs):
    """The flame of an engine. direction: a vector or a function (away from the nozzle); length and width in metres."""
    glows = True

    def __init__(s, source=(0, 0, 0), direction=(0, 0, -1), width=1.2, length=7., speed=42., light=1., **k):
        s.dir = direction if callable(direction) else (lambda q=np.asarray(direction, float): q)
        s.mouth, s.long, s.v, s.light = width, length, speed, light
        s.life = length / speed * 1.1
        s.rate = 170 / s.life
        super().__init__(source, **k)

    def fill(s):
        i, a, T, O, V, d = s.born()
        e = np.asarray(s.dir(), float)
        e = e / np.linalg.norm(e)
        x = np.cross(e, X if abs(e[0]) < .8 else Y)
        x /= np.linalg.norm(x)
        y = np.cross(e, x)
        p = s.power()
        u = np.clip(a / s.life, 0, 1)
        l = s.long * p * u
        r = s.mouth / 2 * (1 + .55 * u) * (1 - .35 * u ** 3)
        ph, q = 2 * np.pi * d[:, 0], np.sqrt(d[:, 1]) * .8
        now = np.asarray(s.source(), float)
        P = now + e * l[:, None] + (x * (np.cos(ph) * q)[:, None] + y * (np.sin(ph) * q)[:, None]) * r[:, None]
        s.speed = np.repeat((e * s.v)[None], len(a), 0)
        c = hot(np.clip(.02 + .3 * q + .85 * u, 0, 1), [(0., (2.1, 1.75, 1.25)), (.3, (2.1, 1.35, .55)), (.6, (1.8, .72, .13)), (1., (.6, .12, .02))])
        s.cine_lamp = (*(now + e * s.long * .3 * p), *(np.array([1., .6, .28]) * s.light * s.opacity * 3.2 * p * (1 + .1 * math.sin(s.t * 71))), s.long * .3)
        return P, r * (.50 + .25 * d[:, 4]), np.column_stack([c, .36 * p * soft(u * 14) * (1 - soft((u - .4) / .6))]), np.column_stack([d[:, 6], .5 + 0 * a, 1 + 0 * a])


# ---- water
class Water(Mesh):
    """Moving water: Water(size=(60, 60), wind=6). Waves run with the wind and with their true speeds. calm=True: a smooth pond (only drops and ripples).
    height(x, y) tells where the surface is (Sail and Boat.float_on use it), drop(x, y) lets something fall in. bottom: depth for clear water, None = deep sea."""

    def __init__(s, size=(60, 60), at=(0, 0, 0), wind=5., angle=20., depth=None, bottom=None, calm=False, res=None, color='#0E4A5E', seed=3, chop=.75, waves=None, **k):
        s.wide, s.t, s.o, s.deep, s.rings = np.array(size, float), 0., np.asarray(at, float), depth or bottom or 200., []
        g = np.random.default_rng(seed)
        if waves is not None:                                               # (height from trough to crest, length, direction in degrees)
            L = [(h / 2, l, a, g.random() * 2 * math.pi) for h, l, a in waves]
        elif calm:
            L = [(.0025, l, g.uniform(0, 360), g.random() * 2 * math.pi) for l in (.55, .8, 1.1, 1.7)]
        else:
            U = max(wind, .5)
            Hs = .21 * U * U / G                                            # height of a fully grown sea and its longest waves
            top = G / (2 * math.pi) * (U / (.13 * G)) ** 2 * .72
            top = min(top, float(max(size)) * .55)
            l = np.geomspace(top, max(top / 40, .45), 22)
            e = (l / top) ** 1.0 * np.exp(-.2 * (l / top) ** 2) * g.uniform(.6, 1.3, len(l))
            a = Hs / 4 * math.sqrt(2) * e / np.sqrt((e * e).sum()) * min(1., (max(size) * .55 / (G / (2 * math.pi) * (U / (.13 * G)) ** 2 * .72)) ** .5)
            L = [(x, y, angle + q, g.random() * 2 * math.pi) for x, y, q in zip(a, l, g.normal(0, 26, len(l)) * np.linspace(.35, 1.5, len(l)))]
        s.w = [(a, 2 * math.pi / l, math.cos(math.radians(q)), math.sin(math.radians(q)), p) for a, l, q, p in L]
        s.w = [(a, k_, c, n, p, math.sqrt(G * k_ * math.tanh(k_ * s.deep))) for a, k_, c, n, p in s.w]
        steep = sum(a * k_ for a, k_, *_ in s.w)
        s.chop = chop * min(1., 1 / max(steep, 1e-9)) if not calm else 0.
        nx, ny = res or [int(np.clip(q / (.05 if calm else .22), 60, 280)) for q in size]
        far = bottom is None and max(size) >= 40                            # an open sea runs on to the horizon
        line = lambda n, l: (lambda q: l * (q + far * 7 * np.sign(q) * np.maximum(np.abs(q) - .42, 0) ** 2 / .0064))(np.linspace(-.5, .5, n + 1))
        x, y = np.meshgrid(line(nx, size[0]), line(ny, size[1]), indexing='ij')
        s.x, s.y = x.reshape(-1) + s.o[0], y.reshape(-1) + s.o[1]
        super().__init__(np.stack([s.x, s.y, 0 * s.x + s.o[2]], 1), grid_faces(nx, ny), np.zeros((x.size, 2)), color=color, cast=False, **{'material': 'sea' if bottom is None else 'pool', **k})
        s.bottom, s.shape_ = bottom, x.shape
        i, j = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1), indexing='ij')
        s.edge = soft(np.minimum(np.minimum(i, 1 - i), np.minimum(j, 1 - j)).reshape(-1) * (25 if not far else 12))
        s.flow()
        s.add_updater(lambda m, dt: m.tick(dt))

    def tick(s, dt):
        if dt > 0:
            s.t += dt
            if not config.dry_run:                                          # the silent run asks height() only
                s.flow()

    def _add(s, x, y, t):
        """How far a water particle that rests at (x, y) is moved now."""
        X_, Y_, Z_ = np.zeros_like(x), np.zeros_like(x), np.zeros_like(x)
        for a, k, c, n, p, w in s.w:
            q = k * (c * x + n * y) - w * t + p
            co, si = np.cos(q), np.sin(q)
            Z_ += a * co
            X_ -= s.chop * a * c * si
            Y_ -= s.chop * a * n * si
        for x0, y0, t0, r0, h0 in s.rings:
            if t > t0:
                r = np.hypot(x - x0, y - y0)
                R, H = s._ring(t - t0, r0, h0)
                Z_ += np.interp(r, R, H, right=0.)
        return X_, Y_, Z_

    @staticmethod
    def _ring(t, r0, h0):
        """The exact small waves of a surface that was pressed down as a bell of radius r0: sum of circular waves, each with its own speed (gravity and surface tension)."""
        from scipy.special import j0
        k = np.linspace(.02, 5.2 / r0, 150)
        A = .5 * r0 * r0 * k * np.exp(-(k * r0) ** 2 / 4) * (k[1] - k[0])
        w = np.sqrt(G * k + 7.3e-5 * k ** 3)
        R = np.linspace(0, max(4 * r0, 1.5 * math.sqrt(G / k[8]) * 0 + 6 * r0 + 3.2 * t), 420)
        damp = np.exp(-(2 * 1e-6 * k * k + .16 * np.sqrt(k)) * t * .35)
        return R, -h0 * (j0(np.outer(R, k)) @ (A * np.cos(w * t) * damp)) * (1 - soft((R / R[-1] - .8) / .2))

    def drop(s, x, y, size=.12, depth=None, after=0.):
        """Something falls into the water here: rings run outwards."""
        s.rings.append((x, y, s.t + after, size, depth if depth is not None else size * 1.1))
        return s

    def height(s, x, y, t=None):
        x, y, t = np.asarray(x, float), np.asarray(y, float), s.t if t is None else t
        a, b = x.copy(), y.copy()
        for _ in range(4):                                                  # which particle stands above (x, y) now?
            u, v, z = s._add(a, b, t)
            a, b = x - u, y - v
        return s._add(a, b, t)[2] + s.o[2]

    def flow(s):
        u, v, z = s._add(s.x, s.y, s.t)
        z = z * s.edge
        s.points = np.stack([s.x + u * s.edge, s.y + v * s.edge, s.o[2] + z], 1)
        if s.look.get('sheet') == 2:                                        # white caps where the crest folds over
            a, b = s.points[:, 0].reshape(s.shape_), s.points[:, 1].reshape(s.shape_)
            x, y = s.x.reshape(s.shape_), s.y.reshape(s.shape_)
            fold = np.gradient(a, axis=0) / np.gradient(x, axis=0) * np.gradient(b, axis=1) / np.gradient(y, axis=1)
            s.uv = np.column_stack([np.zeros(len(z)), np.clip((.60 - fold.reshape(-1)) * 1.9, 0, 1) * s.edge])
        return s


class Stream(Mesh):
    """Water that runs out of a hole or a tap: a free fall parabola that gets thinner as it gets faster (the same amount passes everywhere).
    velocity: at the mouth, or head: height of the water above the hole, v = sqrt(2 g h). It falls until `ground`."""

    def __init__(s, source, velocity=None, head=None, direction=(1, 0, 0), radius=.04, ground=0., n=90, material='water', **k):
        d = np.asarray(direction, float)
        s.v = np.asarray(velocity, float) if velocity is not None else d / np.linalg.norm(d) * math.sqrt(2 * G * head)
        s.o, s.r, s.ground, s.t, s.t0, s.n = np.asarray(source, float), radius, ground, 0., 0., n
        vz = s.v[2]
        s.end = (vz + math.sqrt(max(vz * vz + 2 * G * (s.o[2] - ground), 0))) / G      # seconds until the ground
        m = 20
        super().__init__(np.zeros(((n + 2) * (m + 1), 3)), grid_faces(n + 1, m), np.stack([np.repeat(np.linspace(0, 1, n + 2), m + 1), np.tile(np.linspace(0, 1, m + 1), n + 2)], 1), color='#CFE8F2', material=material, **k)
        s.m = m
        s.look['milk'] = .20                                                # small bubbles
        s.off = None
        s.flow()
        s.add_updater(lambda q, dt: q.tick(dt))

    def at(s, t):
        """The place of the water t seconds after it left the mouth."""
        return s.o + s.v * t - Z * G * t * t / 2

    lands = property(lambda s: s.at(s.end))

    def stop(s):
        s.off = s.t
        return s

    def tick(s, dt):
        if dt > 0:
            s.t += dt
            s.flow()

    def flow(s):
        a, b = (0. if s.off is None else min(s.t - s.off, s.end)), min(max(s.t, 1e-3), s.end)
        T = np.linspace(min(a, b - 1e-4), b, s.n)
        C = np.array([s.at(t) for t in T])
        V = s.v - Z * G * T[:, None]
        v = np.linalg.norm(V, axis=1)
        e = V / v[:, None]
        side = np.cross(e, Z)
        side = side / np.maximum(np.linalg.norm(side, axis=1), 1e-9)[:, None] if np.linalg.norm(side, axis=1).min() > 1e-6 else np.repeat(X[None], s.n, 0)
        up = np.cross(side, e)
        r = s.r * np.sqrt(np.linalg.norm(s.v) / v)
        r = r * (1 + .05 * np.sin(38 * T / max(s.end, .1) - 26 * s.t) * soft(T / s.end * 2))
        r = r * (1 - .9 * soft(1 - (b - T) / max(.02, .06 * s.end)) * (b < s.end))
        q = np.linspace(0, 2 * np.pi, s.m + 1)
        Q = C[:, None] + r[:, None, None] * (side[:, None] * np.cos(q)[None, :, None] + up[:, None] * np.sin(q)[None, :, None])
        s.points = np.concatenate([np.repeat(C[:1], s.m + 1, 0)[None], Q, np.repeat(C[-1:], s.m + 1, 0)[None]]).reshape(-1, 3)


class Spray(Puffs):
    """Drops that fly freely: a fountain or a splash. Every drop follows its own parabola. velocity: at the mouth, spread: 0 = all alike."""
    glows = False

    def __init__(s, source=(0, 0, 0), velocity=(0, 0, 5.), spread=.10, drop=.013, rate=700, ground=0., burst=None, color='#CDE6F2', **k):
        s.v, s.spread, s.drop_, s.rate, s.burst = np.asarray(velocity, float), spread, drop, rate, burst
        s.tone = np.array(ManimColor(color).to_rgb()) ** 2.2
        q = np.asarray(source() if callable(source) else source, float)
        vz = np.linalg.norm(s.v) * 1.2
        s.life = (vz + math.sqrt(vz * vz + 2 * G * max(q[2] - ground, 0))) / G
        super().__init__(source, **{'ground': ground, **k})
        if burst:
            s.on = [[0., burst]]

    def fill(s):
        i, a, T, O, V, d = s.born()
        l = np.linalg.norm(s.v)
        v = s.v[None] * (1 + .10 * (d[:, 0:1] - .5)) + (np.stack([d[:, 1] + d[:, 2] - 1, d[:, 3] + d[:, 4] - 1, .5 * (d[:, 5] + d[:, 6] - 1)], 1)) * s.spread * l * 1.4
        P = O + v * a[:, None] - Z * (G * a * a / 2)[:, None]
        s.speed = v - Z * (G * a)[:, None]
        z0 = s.ground if s.ground > -1e8 else -1e9
        k = P[:, 2] > z0
        s.speed = s.speed[k]
        n = int(k.sum())
        return P[k], (s.drop_ * (.5 + d[:, 7]))[k], np.column_stack([np.repeat(s.tone[None], n, 0), np.full(n, .85 * s.power()) * soft(a[k] * 30)]), np.column_stack([d[k, 6], np.ones(n), np.full(n, 2.)])
