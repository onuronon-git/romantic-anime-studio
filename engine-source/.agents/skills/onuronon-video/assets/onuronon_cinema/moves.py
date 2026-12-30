"""How the camera moves: speed curves (the graph editor of After Effects), a speed that looks after itself, and ready ways to fly."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

unit01 = lambda q: np.clip(np.asarray(q, float), 0, 1)


def soft(e):
    """An S curve whose speed and force begin and end at zero."""
    e = unit01(e)
    return e * e * e * (e * (6 * e - 15) + 10)


def speed_graph(keys):
    """The curve from a drawing of the speed: [(part of the time, speed), ...]. Speeds are relative, the camera always arrives in time.
    [(0, 0), (.3, .2), (.6, 1), (1, 0)] starts slowly, is fastest after 60 percent of the time and stops softly."""
    k = sorted((float(a), float(b)) for a, b in keys)
    if k[0][0] > 0: k = [(0., k[0][1])] + k
    if k[-1][0] < 1: k = k + [(1., k[-1][1])]
    x = np.linspace(0, 1, 801)
    v = PchipInterpolator(*np.array(k).T)(x)
    y = np.r_[0, np.cumsum((v[1:] + v[:-1]) / 2)]
    if abs(y[-1]) < 1e-9: raise ValueError('speed_graph: the way driven is zero')
    return lambda q: np.interp(unit01(q), x, y / y[-1])


def influence(leaving=.33, arriving=.33):
    """Easy ease with two handles, as the influence of keyframes in After Effects: influence(.8, .3) leaves very slowly, arrives with less rest."""
    s = np.linspace(0, 1, 801)
    x = 3 * (1 - s) ** 2 * s * np.clip(leaving, 0, 1) + 3 * (1 - s) * s * s * (1 - np.clip(arriving, 0, 1)) + s ** 3
    return lambda q: np.interp(unit01(q), x, 3 * (1 - s) * s * s + s ** 3)


EASES = {
    'linear': unit01,                                                                            # the same speed all the time
    'soft': soft,
    'ease_in': speed_graph([(0, 0), (.6, .5), (.9, 1), (1, .85)]),                               # begins slowly, still quick at the end: for a flight that goes on in the next one
    'ease_out': speed_graph([(0, .85), (.1, 1), (.4, .5), (1, 0)]),                              # already quick, comes to rest
    'travel': speed_graph([(0, 0), (.2, .16), (.48, 1), (.7, .34), (.86, .1), (1, 0)]),           # lingers, runs over the empty way, long calm landing
    'glide': lambda e: .35 * unit01(e) + .65 * soft(e),                                          # nearly even in the middle
    'rush': lambda e: soft(unit01(e) ** .72),                                                    # leaves fast, arrives slowly
    'launch': lambda e: soft(unit01(e) ** 1.45),                                                 # leaves slowly, arrives fast
    'whip': speed_graph([(0, 0), (.36, .05), (.5, 1), (.64, .05), (1, 0)]),                      # a whip pan
    'float': speed_graph([(0, 0), (.15, .8), (.5, 1), (.85, .8), (1, 0)]),                       # weightless, quiet
    'hover': speed_graph([(0, 0), (.25, 1), (.5, .12), (.75, 1), (1, 0)]),                       # slows down half way to look at something
    'settle': lambda e: soft(unit01(e) / .82) + .035 * np.sin(np.pi * unit01((unit01(e) - .6) / .4)) ** 2,     # a little too far and back
    'windup': lambda e: soft((unit01(e) - .16) / .84) - .03 * np.sin(np.pi * unit01(unit01(e) / .4)) ** 2,     # a little back first, then off
}

# whole ways to fly: cam.go(thing, move='crane'). Every word can be changed: cam.go(thing, move='crane', arc=(0, .5))
MOVES = {
    'direct': dict(ease='soft'),
    'scenic': dict(ease='auto'),                                      # slow where there is something to see, fast where there is nothing
    'crane': dict(ease='travel', arc=(0, .3)),                        # up, over and down again
    'curve': dict(ease='auto', arc=(.25, .05), bank=5),               # round in a wide bend, leaning into it
    'pilot': dict(ease='auto', ahead=.9, bank=8),                     # looks where it flies
    'dolly': dict(ease='influence', drift=0.),                        # on rails, exact
    'float': dict(ease='float', arc=(.08, .1)),
    'whip': dict(ease='whip'),
    'settle': dict(ease='settle'),
    'windup': dict(ease='windup'),
}
EASES['influence'] = influence(.6, .75)


def ease_of(e):
    """A name, two influences (leaving, arriving), a speed graph [(part, speed), ...] or any function from 0..1 to 0..1 (also Manim's rate_func)."""
    if e is None or isinstance(e, str) and e == 'auto':
        return EASES['soft']
    if isinstance(e, str):
        if e not in EASES:
            raise ValueError(f"unknown ease '{e}'. There are: auto, {', '.join(EASES)}")
        return EASES[e]
    if callable(e):
        def f(q):
            q = unit01(q)
            return np.reshape([float(e(float(x))) for x in np.ravel(q)], np.shape(q))
        return f
    if len(e) == 2 and np.ndim(e[0]) == 0:
        return influence(*e)
    return speed_graph(e)


class Pass:
    """A thing to see on the way: cam.go(car, via=[Pass(formula, speed=.3)]). The camera slows down there and looks at it, without stopping.
    speed: part of the normal speed. look: how much the eye turns to it (0 to 1). fill, side and up say how it is passed."""

    def __init__(s, thing, speed=.3, look=.85, fill=.7, side=0., up=0.):
        s.thing, s.speed, s.look, s.fill, s.side, s.up = thing, speed, look, fill, side, up


def by_sight(G, s, things, room=2.2):
    """The speed along a way that suits what is near: slow beside things, up to `room` times faster where nothing is.
    G: points of the way, s: their distance from the beginning, things: points of everything that is to be seen."""
    d = np.full(len(G), np.inf)
    for i in range(0, len(things), 400):
        d = np.minimum(d, np.sqrt(((G[:, None] - things[None, i:i + 400]) ** 2).sum(-1)).min(1))
    lo = max(min(d[0], d[-1]), .4)                                     # as near as at the two ends means: there is something to see
    v = np.clip(d / lo, 1., room)
    return gaussian_filter1d(v, len(v) * .04, mode='nearest')


AUTO = speed_graph([(0, 0), (.16, .28), (.46, 1), (.68, .62), (.87, .18), (1, 0)])     # gains speed after leaving, brakes early, lands calmly


def timed(s, v, shape=AUTO):
    """The curve shape (part of the way for the part of the time), quicker where v is large and slower where v is small along the way s."""
    t = np.r_[0, np.cumsum(np.diff(s) * 2 / (v[1:] + v[:-1]))]
    return lambda e: np.interp(shape(e), t / t[-1], s / s[-1])
