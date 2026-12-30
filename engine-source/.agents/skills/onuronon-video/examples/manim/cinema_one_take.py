"""Example of the cinema engine: one flight without a cut. Curve, slope, slope curve behind it, surface, car.
python .agents/skills/onuronon-video/assets/onuronon_cinema/film.py THIS_FILE --draft"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(next(q for p in Path(__file__).resolve().parents for q in (p / 'assets', p / '.agents/skills/onuronon-video/assets') if (q / 'onuronon_cinema').exists())))
from onuronon_cinema import *

C1, C2, PALE, GREEN = '#38D6FF', '#FFC53D', '#8FB4D9', '#7CE38B'
f = lambda x: .22 * x ** 3 - 1.1 * x
d = lambda x: .66 * x ** 2 - 1.1
F = lambda a, b: 1.6 * np.exp(-(a ** 2 + b ** 2) / 4) * np.cos(1.4 * a) + .3 * np.sin(b)


class OneTake(CinemaScene):
    look = 'night'

    def construct(self):
        self.floor(z=-2.6, grid=2, mirror=.12)
        x = ValueTracker(-2.6)
        x_ = lambda: x.get_value()

        # 1. the curve stands in the front layer (ZX plane), the tangent is drawn again in every picture
        A = self.board(at=(0, 0, 0))
        ax = Axes(x_range=[-3, 3, 1], y_range=[-2, 2, 1], x_length=7, y_length=4, axis_config=dict(color=PALE, stroke_width=2))
        g = A.put(ax.plot(f, color=C1, stroke_width=6))
        tangent = A.live(lambda: Line(ax.c2p(x_() - .8, f(x_()) - .8 * d(x_())), ax.c2p(x_() + .8, f(x_()) + .8 * d(x_())), color=C2, stroke_width=6), lift=.02)
        dot = A.live(lambda: Dot(ax.c2p(x_(), f(x_())), .08, color=WHITE), lift=.04)
        title = A.put(MathTex(r'f(x)', r'=0.22\,x^3-1.1\,x', font_size=58).move_to([0, 2.75, 0]))
        title[0].set_color(C1)
        axes = A.put(ax.copy())
        # every symbol of a formula has its name in the picture, every formula is compared with what is drawn
        nx = self.tag('x', A.p(*ax.c2p(3.25, 0)[:2]), PALE, .4)
        nf = self.tag('f', A.p(*ax.c2p(-1.3, f(-1.3) + .35)[:2]), C1, .4)
        self.prove(title, lambda: ax.p2c(A.back(dot.get_center()))[1], lambda: f(x_()))

        # 2. its slope, on a second layer deeper in the room
        B = self.board(at=(9.5, 11, .4), turn=-14)
        ax2 = Axes(x_range=[-3, 3, 1], y_range=[-2, 5, 1], x_length=7, y_length=4.4, axis_config=dict(color=PALE, stroke_width=2))
        slope = B.live(lambda: ax2.plot(d, x_range=[-2.6, max(x_(), -2.59)], color=C2, stroke_width=6))
        axes2 = B.put(ax2.copy())
        title2 = B.put(MathTex(r"f'(x)", r'=0.66\,x^2-1.1', font_size=58).move_to([0, 2.95, 0]))
        title2[0].set_color(C2)
        n2 = [self.tag('x', B.p(*ax2.c2p(3.25, 0)[:2]), PALE, .4), self.tag("f'", B.p(*ax2.c2p(-1.75, 2.2)[:2]), C2, .4)]
        ends = lambda m: [ax.p2c(A.back(q)) for q in (m.get_start(), m.get_end())]
        self.prove(title2, lambda: (lambda p, q: (q[1] - p[1]) / (q[0] - p[0]))(*ends(tangent)), lambda: ax2.p2c(B.back(slope.get_end()))[1])

        # 3. the same idea with two directions: a surface over the floor
        S = np.array([-2, 25, -1.1])
        hill = Heights(F, (-4, 4), (-4, 4)).shift(S)
        name = self.stand(MathTex(r'z=', r'f(x,y)', font_size=90), (-2, 29.5, 3.))
        name[0][0].set_color(GREEN)
        foot = np.array([-4, -4, -1.2])
        arrows = VGroup(*[Line(S + foot, S + foot + q, color=c, stroke_width=5) for q, c in (([2.2, 0, 0], PALE), ([0, 2.2, 0], PALE), ([0, 0, 2.2], GREEN))])
        n3 = [self.tag(q, S + foot + np.array(p), c, .55) for q, p, c in (('x', (2.6, 0, 0), PALE), ('y', (0, 2.7, .1), PALE), ('z', (0, 0, 2.6), GREEN), ('f', (0.1, 3.8, 2.1), WHITE))]
        self.prove(name, lambda: (hill.points - S)[:, 2], lambda: F(*(hill.points - S)[:, :2].T))

        self.cam.start(VGroup(axes, title), fill=.74, mm=30, angle=(-16, 5))
        self.play(Create(axes), TextIn(title, 'fly'), run_time=1.6)
        self.play(Create(g), FadeIn(nx), FadeIn(nf), run_time=1.2)
        self.add(tangent, dot, slope)
        self.cam.go(dot, time=2.4, fill=.05, dist=6, mm=42, f=5.6, follow=True, angle=(12, 4))
        self.play(x.animate.set_value(.9), run_time=3, rate_func=swing)
        self.add(axes2)
        self.cam.go(VGroup(axes2, title2), time=3, fill=.72, mm=30, angle=(10, 4), via=[(3.2, .6, -.9)])
        self.play(LaggedStart(x.animate(run_time=3).set_value(2.6), AnimationGroup(TextIn(title2, 'rise'), *[FadeIn(m) for m in n2]), lag_ratio=.45))
        self.cam.arrive(.6)
        self.add(hill)
        self.cam.go(Group(hill, name), time=3.4, fill=.8, mm=28, angle=(-20, 24))
        self.play(Reveal(hill, run_time=2.6), LaggedStart(Wait(1.2), AnimationGroup(TextIn(name, 'depth'), Create(arrows), *[FadeIn(m) for m in n3]), lag_ratio=.6))
        self.cam.orbit(-34, 6, time=4)
        self.wait(4.4)
