"""Drawn as a careful person would draw it on a board: axes end in arrow heads, words have the typeface of the formulas,
a force is a slim arrow (also a short one), and every kind of line has its own width."""
from pathlib import Path
import numpy as np
from manim import Animation, Arrow, Axes, BarChart, DashedLine, Line, MathTex, NumberPlane, Polygon, StealthTip, Text, VGroup, linear

BOOK = 'Latin Modern Roman'                # the typeface of the formulas, in fonts/ (free, see LICENCE.txt)
PEN = dict(body=6.5,                       # ropes, rods, beams, walls: the things themselves
           curve=5.5,                      # the graph that is explained
           arrow=4.,                       # forces, speeds: always slimmer than the body they act on
           angle=3., axis=2.4, measure=2.2,
           helper=1.6)                     # dashed lines, paths, hatching
PALE = '#8FB4D9'


def book_font():
    """Words look like the formulas on every computer, without installing anything."""
    global BOOK
    if getattr(Text, 'cinema_font', None):
        return
    try:
        import manimpango
        ok = [manimpango.register_font(str(p)) for p in sorted((Path(__file__).parent / 'fonts').glob('*.otf'))]
        if not all(ok) or BOOK not in manimpango.list_fonts():
            BOOK = next((q for q in ('Times New Roman', 'Tinos', 'Liberation Serif') if q in manimpango.list_fonts()), '')
    except Exception:
        BOOK = 'Times New Roman'
    Text.set_default(font=BOOK)
    Text.cinema_font = BOOK


class Vec(VGroup):
    """An arrow from a to b that ends exactly at b. The head has the same size on every arrow; only a very short arrow gets a smaller one,
    so a force that shrinks to nothing stays an arrow all the way. both=True: a measure with two heads."""

    def __init__(s, a, b, color='#FFFFFF', width=None, tip=.27, both=False, **k):
        super().__init__(**k)
        a, b = np.array([*a, 0.][:3], float), np.array([*b, 0.][:3], float)
        d = float(np.linalg.norm(b - a))
        e = (b - a) / d if d > 1e-6 else np.array([1., 0, 0])
        n = np.array([-e[1], e[0], 0])
        h = min(tip, d * (.42 if both else .55))
        w = (width or PEN['measure' if both else 'arrow']) * max(.35, min(1., h / tip * 1.15))
        ends = [(b, e)] + ([(a, -e)] if both else [])
        cut = .7 * h * e
        s.add(Line(a + (cut if both else 0), b - cut if d > 1e-6 else a + 1e-4 * e, color=color, stroke_width=w if d > 1e-3 else 0))
        for p, u in ends:
            s.add(Polygon(p, p - h * u + .36 * h * n, p - .74 * h * u, p - h * u - .36 * h * n, color=color, fill_color=color, fill_opacity=1, stroke_width=0))
        s.two = both

    shaft = property(lambda s: s.submobjects[0])
    get_end = lambda s: s.submobjects[1].points[0].copy()
    get_start = lambda s: s.submobjects[2].points[0].copy() if s.two else s.shaft.points[0].copy()
    get_length = lambda s: float(np.linalg.norm(s.get_end() - s.get_start()))


class Graph(Axes):
    """Axes as in a book: arrow heads, short ticks, numbers and names in the typeface of the formulas. c2p, p2c and plot as in Manim.
    x, y: (from, to, step); leave a little room behind the last tick for the arrow. size: width and height. at: middle of the plotted field.
    names: TeX at the ends of the axes. xs, ys: None = numbers at the ticks, [] = none, a list, or {value: TeX}."""

    def __init__(s, x=(0, 5.6, 1), y=(0, 3.6, 1), size=(6., 3.6), at=(0, 0), names=('x', 'y'), colors=('#EAF2FF', '#EAF2FF'), xs=None, ys=None, color=PALE, font=28, name=38):
        super().__init__(x_range=list(x), y_range=list(y), x_length=size[0], y_length=size[1],
                         axis_config=dict(color=color, stroke_width=PEN['axis'], tick_size=.06, include_tip=True, tip_width=.17, tip_height=.24, tip_shape=StealthTip))
        s.shift(np.array([*at, 0.][:3], float) - (s.c2p(x[0], y[0]) + s.c2p(x[1], y[1])) / 2)
        x0, y0 = min(max(0, x[0]), x[1]), min(max(0, y[0]), y[1])
        s.words = VGroup()
        for ax, r, L in ((0, x, xs), (1, y, ys)):
            if L is None:
                L = [q for q in np.arange(np.ceil(r[0] / r[2] - 1e-6), np.floor((r[1] - .3 * r[2]) / r[2]) + 1) * r[2] if abs(q) > 1e-6]
            for q in L:
                t = MathTex(L[q] if isinstance(L, dict) else f'{q:g}', font_size=font, color=color)
                p = s.c2p(q, y0) if ax == 0 else s.c2p(x0, q)
                s.words.add(t.move_to(p + (np.array([0, -.13 - t.height / 2, 0]) if ax == 0 else np.array([-.15 - t.width / 2, 0, 0]))))
        for ax, tex, c in zip((0, 1), names, colors):
            if tex:
                t = MathTex(*([tex] if isinstance(tex, str) else tex), font_size=name, color=c)
                p = s.c2p(x[1], y0) if ax == 0 else s.c2p(x0, y[1])
                s.words.add(t.move_to(p + (np.array([.16 + t.width / 2, 0, 0]) if ax == 0 else np.array([0, .14 + t.height / 2, 0]))))
        s.add(s.words)


def helper(a, b, color=PALE, width=None, dash=.09):
    """A dashed helper line."""
    return DashedLine(np.array([*a, 0.][:3], float), np.array([*b, 0.][:3], float), color=color, stroke_width=width or PEN['helper'], dash_length=dash)


def support(at, width=1.6, turn=0., color=PALE):
    """A fixed place (ceiling, wall, ground) as in physics books: a line with short slanted strokes behind it. turn in degrees, 180 = ground."""
    o, n = np.array([*at, 0.][:3], float), max(3, round(width / .2))
    m = VGroup(Line([-width / 2, 0, 0], [width / 2, 0, 0], color=color, stroke_width=PEN['axis'] * 1.4),
               *[Line([x, 0, 0], [x + .13, .16, 0], color=color, stroke_width=PEN['helper']) for x in np.linspace(-width / 2 + .02, width / 2 - .15, n)])
    return m.rotate(np.radians(turn), about_point=np.zeros(3)).shift(o)


def stacked(mob, depth=.04):
    """A flat figure of many parts (train, human, gears from onuronon_manim): what is drawn later lies a hair in front, so nothing is half hidden
    in 3D space. B.live(lambda: stacked(train.copy()))"""
    F = [q for q in mob.get_family() if len(q.points)]
    F.sort(key=lambda q: q.z_index)
    for i, q in enumerate(F):
        q.points = q.points + [0, 0, depth * i / max(len(F), 1)]
    return mob


def around(mob, color='#FFC53D', buff=.18, width=None):
    """A frame round a thing, in the plane the thing stands in (Manim's SurroundingRectangle always lies flat)."""
    F = [q for q in mob.get_family() if len(q.points)]
    n, u = next((q.cine_face for q in F if hasattr(q, 'cine_face')), (np.array([0, 0, 1.]), np.array([0, 1., 0])))
    P, r = np.vstack([q.points for q in F]), np.cross(u, n)
    (x0, x1), (y0, y1), z = [((P @ v).min() - buff, (P @ v).max() + buff) for v in (r, u)] + [(P @ n).max() + .02]
    m = Polygon(*[r * x + u * y + n * z for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))], color=color, stroke_width=width or PEN['measure'] * 1.4)
    m.cine_face = n, u
    return m


class Circumscribe(Animation):
    """Draws a frame round a thing and takes it away softly, for upright and lying things."""

    def __init__(s, mob, color='#FFC53D', buff=.18, run_time=1.6, **k):
        m = around(mob, color, buff)
        s.whole = m.copy()
        super().__init__(m, run_time=run_time, rate_func=linear, introducer=True, remover=True, **{q: v for q, v in k.items() if q not in ('fade_out', 'shape', 'time_width')})

    def interpolate_mobject(s, t):
        e = float(np.clip(t / .5, 1e-3, 1))
        s.mobject.pointwise_become_partial(s.whole, 0, e * e * (3 - 2 * e))
        s.mobject.set_stroke(opacity=float(np.clip((1 - t) / .28, 0, 1)))


# ---- what the check drawn_with_care needs to know, collected four times a second on the whole drawing
def look_at_pens(s):
    ink = s.ink_
    top = [m for m in s.mobjects]
    arrows, lines = [], []

    def wide(m):
        w = np.max(m.stroke_width, initial=0) if np.size(m.stroke_width) else 0.
        return float(w)

    def go(m):
        if isinstance(m, MathTex):
            ink['math'] = True
            return
        if isinstance(m, Text):
            f = m.font or ''
            if f != BOOK and len(m.text.strip()) > 1:
                ink['fonts'].setdefault(f or 'the default font', (m.text[:30], round(s.now, 2)))
            return
        if isinstance(m, Axes):
            if not isinstance(m, (NumberPlane, BarChart)) and not getattr(m, 'bare', False) and not all(q.has_tip() for q in (m.x_axis, m.y_axis)):
                ink['axes'].setdefault(id(m), round(s.now, 2))
            return
        if isinstance(m, Vec):
            arrows.append((id(m), m.get_start(), m.get_end(), wide(m.shaft)))
            return
        if isinstance(m, Arrow):
            if len(m.points):
                arrows.append((id(m), m.get_start(), m.get_end(), wide(m)))
            return
        if isinstance(m, DashedLine):
            return
        if type(m) is Line and len(m.points) and m.get_stroke_opacity() > .3:
            lines.append((id(m), m.points[0], m.points[-1], wide(m)))
        for q in m.submobjects:
            go(q)
    for m in top:
        go(m)
    near = lambda p, q: float(np.linalg.norm(p - q)) < .03
    for i, a, b, w in arrows:
        if np.linalg.norm(b - a) < .3:
            continue                                                    # short arrows are drawn slimmer anyway
        for j, c, d, v in lines:
            if (near(a, c) or near(a, d)) and w > .85 * v:
                ink['thick'].setdefault((i, j), (round(w, 1), round(v, 1), round(s.now, 2)))
            if near(a, c):                                             # a rope keeps its length, a force does not
                e = ink['bare'].setdefault(j, [9e9, 0., round(s.now, 2)])
                n = float(np.linalg.norm(d - c))
                e[0], e[1] = min(e[0], n), max(e[1], n)


def pen_faults(ink):
    L = [f'the arrow at second {t} is {w} wide, but the body it acts on only {v}' for w, v, t in ink['thick'].values()]
    L += [f'at second {t} a line without an arrow head starts where an arrow starts and changes its length: a force?' for a, b, t in ink['bare'].values() if b > 1.2 * a + .05]
    L += [f'the axes at second {t} have no arrow heads' for t in ink['axes'].values()]
    if ink['math']:
        L += [f'"{q}" at second {t} is written in {f}, the formulas are not' for f, (q, t) in ink['fonts'].items()]
    return L


new_ink = lambda: dict(math=False, fonts={}, axes={}, thick={}, bare={})
book_font()
