"""Flat drawings in deep space: plots, SVG drawings and equations stand upright in the XZ plane, left and right, each one deeper along Y.
The camera looks along Y all the time and only slides: sideways, up, down and forward. So at rest every drawing is seen exactly as it was drawn."""
import hashlib
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from manim import MathTex, SVGMobject, VGroup, VMobject
from .appear import Leave
from .camera import HALF
from .shapes import lines_of
from .scene import Board, CinemaScene


class Layer(Board):
    """One sheet. Its own coordinates: (0, 0) is the middle, x to the right, y up, the frame is `size` wide and high."""

    def __init__(s, scene, at, size):
        super().__init__(scene, at, 'stand', 0., 1., 0.)
        s.size, s.things = size, []

    corners = property(lambda s: np.array([s.p(x * s.size[0] / 2, y * s.size[1] / 2) for x in (-1, 1) for y in (-1, 1)]))

    def _keep(s, m):
        s.things.append(m)
        return m

    def _behind(s, m, back):
        """Farther away, but larger in the same measure: from the place where the camera rests it looks as if nothing had been moved."""
        if back:
            eye = s.scene.eye(s)
            k = (s.o[1] + back - eye[1]) / (s.o[1] - eye[1])
            for q in m.get_family():
                if len(q.points):
                    q.points = eye + (q.points - eye) * k
                if isinstance(q, VMobject) and np.size(q.stroke_width):
                    q.set_stroke(width=float(np.max(q.stroke_width)) * k, family=False)
        return m

    def put(s, mob, lift=0., back=0.):
        """A finished flat drawing. back: this part lies so much deeper (or nearer, below 0). At rest it looks the same, in flight the parts
        slide over each other. Only for pictures; everything that is measured stays in one plane."""
        return s._keep(s._behind(super().put(mob, lift), back))

    def live(s, make, lift=0., back=0., hold=None):
        """Drawn again in every picture."""
        m = Board.live(_Sheet(s, back), make, lift, hold)
        return s._keep(m)

    def tag(s, tex, where, color='#FFFFFF', size=.34):
        """A name beside a line, flat on the sheet. where: (x, y) or a function that gives it."""
        m = MathTex(tex, color=color)
        m.scale(size / max(MathTex('x').height, 1e-6) * .62)
        go = where if callable(where) else lambda: where
        return s.live(lambda: m.copy().move_to([*np.asarray(go(), float)[:2], 0]))


class _Sheet:
    """The sheet as Board.live needs it."""

    def __init__(s, L, back):
        s.L, s.back = L, back

    def put(s, m, lift):
        return s.L._behind(Board.put(s.L, m, lift), s.back)


class LayerScene(CinemaScene):
    """L = self.layer() gives the next sheet (left, right, left ..., each one deeper), self.visit(L, animations ...) slides there."""
    size = (10., 5.6)          # frame of a sheet; all alike, so letters and lines have one size in the whole film
    side = 5.4                 # how far left and right of the Z axis
    step = 15.                 # from sheet to sheet along Y
    height = 4.4               # middle of the first sheet above the ground
    rise = (0., .9, -.5, .6)   # a little up and down from sheet to sheet
    tilt = 2.                  # degrees the camera leans to where it goes; 0 = none
    fill, mm = .84, 34

    def setup(s):
        s.layers, s.here = [], None
        super().setup()
        s.cam.forward = s.tilt

    def layer(s, side=None, up=None, step=None, size=None, at=None):
        """side: 'left', 'right', 'middle' or a number (x). up: above or below the usual height. step: how much deeper than the last one."""
        i = len(s.layers)
        x = {None: (-1, 1)[i % 2] * s.side, 'left': -s.side, 'right': s.side, 'middle': 0.}.get(side, side) if not isinstance(side, (int, float)) else side
        y = 0. if not i else s.layers[-1].o[1] + (step or s.step)
        L = Layer(s, at or (x, y, s.height + (s.rise[i % len(s.rise)] if up is None else up)), size or s.size)
        s.layers.append(L)
        return L

    def eye(s, L, fill=None, mm=None):
        """The place from which the camera sees this sheet."""
        w = HALF / (mm or s.mm) * (fill or s.fill)
        return L.o - np.array([0, max(L.size[0] / 2 / w, L.size[1] / 2 / w * s.cam.aspect), 0])

    def _beside(s, L, A, B):
        """How the way must bend so that the camera passes beside the sheets that are left behind, and which ones are still in the way."""
        old = [q for q in s.layers if q is not L and q.things and A[1] - .5 < q.o[1] < B[1] + .5]
        for c in (1.15, 1.4, 1.8, 2.4, 3.):
            u = np.linspace(0, 1, 400)[:, None]
            f = np.hstack([1 - (1 - u) ** c, u ** c, 1 - (1 - u) ** c])
            P = A + (B - A) * f
            hit = [q for q in old if min((max(abs(p[0] - q.o[0]) - q.size[0] / 2, abs(p[2] - q.o[2]) - q.size[1] / 2) for p in P if abs(p[1] - q.o[1]) < 1.), default=9.) < .5]
            if not hit:
                return c, []
        return 1.4, hit

    def visit(s, L, *show, time=3.4, early=.68, hold=0., fill=None, mm=None, **k):
        """Slide to a sheet. show: animations that begin while the camera is still on its way (early = part of the flight). What stands in the way leaves by itself."""
        mm, fill = mm or s.mm, fill or s.fill
        B = s.eye(L, fill, mm)
        if s.here is None:
            s.cam.start(L.corners, mm=mm, fill=fill, **k)
        else:
            split, hit = s._beside(L, s.here, B)
            s.cam.go(L.corners, time=time, mm=mm, fill=fill, **{'split': split, **k})
            t = time * (1 - early)
            gone = [m for q in hit for m in q.things if m in s.mobjects]
            if gone:
                s.play(Leave(*gone, run_time=min(.7, t)))
                t -= min(.7, t)
            if t > .05:
                s.wait(t)
        s.here = B
        if show:
            s.play(*show)
        s.cam.arrive()
        for q in s.layers:                                              # sheets behind the camera are never seen again
            if q.o[1] < B[1] - .2:
                s.remove(*[m for m in q.things if m in s.mobjects], at_once=True)
        if hold:
            s.wait(hold)
        return s

    def face_camera(s, mob, camera=None):
        return mob                                                      # everything already stands straight before this camera


class Drawing(SVGMobject):
    """A vector drawing that still knows its own coordinates."""

    def at(s, x, y):
        """The place of the point (x, y) of the SVG file, also after moving, scaling, turning or putting it on a sheet: to set a hand on a dial."""
        P = np.vstack([q.points for q in s.family_members_with_points()])
        Q = np.hstack([s.own, np.ones((len(s.own), 1))])
        A = np.linalg.lstsq(Q, P, rcond=None)[0]
        return np.array([x, y, 1.]) @ A


def svg(source, height=4., **k):
    """A vector drawing: a file or the text of an SVG. Its own colours stay, also strokes and holes. Colour runs (gradients) are drawn as
    they are and follow the shape, typed letters become outlines, <use> and <style> are understood.
    drawing.at(x, y) is a point given in the coordinates of the SVG file."""
    text = source if '<svg' in str(source)[:400] else Path(source).read_text('utf8')
    from .svgread import lay_runs, read
    root, codes, missing = read(text)
    if missing:
        print(f'svg: this drawing also has {", ".join(missing)}, which are left out.', file=sys.stderr)
    ET.SubElement(root, 'path', {'d': 'M0 0 L100 0 L100 100', 'fill': 'none', 'stroke': '#010203', 'stroke-width': '1'})       # a ruler, taken out below
    text = ET.tostring(root, encoding='unicode')
    p = Path(tempfile.gettempdir()) / 'onuronon_cinema' / f'svg_{hashlib.md5(text.encode()).hexdigest()[:12]}.svg'
    p.parent.mkdir(exist_ok=True, parents=True)
    if not p.exists():                                                  # several programs may draw parts of one film at the same time
        q = p.with_suffix(f'.{os.getpid()}')
        q.write_text(text, 'utf8')
        os.replace(q, p)
    m = Drawing(str(p), height=None, width=None, use_svg_cache=False, **k)
    ruler = m.submobjects[-1]
    m.remove(ruler)
    o, a, b = ruler.points[0], (ruler.points[3] - ruler.points[0]) / 100, (ruler.points[-1] - ruler.points[3]) / 100
    F = m.family_members_with_points()
    P = np.vstack([q.points for q in F]) - o
    m.own = np.stack([P @ a / (a @ a), P @ b / (b @ b)], 1)
    if codes:
        lay_runs(codes, F, np.split(m.own, np.cumsum([len(q.points) for q in F])[:-1]))
    B = np.vstack([l for q in F for l in lines_of(q)])                  # the drawn curves; their handles would stick out
    lo, hi = B.min(0), B.max(0)
    f = height / (hi[1] - lo[1])
    for i, q in enumerate(F):                                           # lines keep their thickness in the drawing
        if q.get_stroke_width() > 0:
            q.set_stroke(width=q.get_stroke_width() * f * 100, family=False)
        q.points = (q.points - (lo + hi) / 2) * f + [0, 0, .024 * i / len(F)]    # what is drawn later lies a hair in front, as in the file
    return m
