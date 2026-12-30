"""What a wheel knows: about 95 seconds in one take, made with the cinema engine.
Circle and its two waves, slope, car, road and its bend, cycloid, speed of the points of a rolling wheel.
Every symbol stands at the thing it means (self.tag), every formula is measured on the drawing (self.prove).
python .agents/skills/onuronon-video/assets/onuronon_cinema/film.py THIS_FILE --draft"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(next(q for p in Path(__file__).resolve().parents for q in (p / 'assets', p / '.agents/skills/onuronon-video/assets') if (q / 'onuronon_cinema').exists())))
from onuronon_cinema import *

BLUE_, GOLD_, PINK_, PALE, GREEN_ = '#38D6FF', '#FFC53D', '#FF5E8A', '#8FB4D9', '#7CE38B'
R = 1.                                   # radius of the circle, of the wheel and of everything that follows from it
K = R / .32                              # so big is the car
HUB = 2.3                                # height of the first circle
WK = .8                                  # radians of the wave in one unit of depth
X0, Y0, HALFWAY, RISE = 18., 36., 26., 7.5   # where the car starts, and its bend


def street(x):
    """The way of the car: a soft rise and a soft fall, straight at both ends."""
    q = lambda t: t ** 3 * (10 - 15 * t + 6 * t * t)
    u = np.clip((np.asarray(x, float) - X0) / HALFWAY, 0, 2)
    return Y0 + RISE * np.where(u < 1, q(np.clip(u, 0, 1)), q(np.clip(2 - u, 0, 1)))


def bend(x, h=.05):
    """Centre and radius of the circle that touches the way at x."""
    y1, y2 = (street(x + h) - street(x - h)) / (2 * h), (street(x + h) - 2 * street(x) + street(x - h)) / h ** 2
    k = y2 / (1 + y1 ** 2) ** 1.5
    n = np.array([-y1, 1]) / np.hypot(1, y1)
    return np.array([x, street(x)]) + n / k, abs(1 / k)


class Wheel90(CinemaScene):
    look = 'night'

    def construct(self):
        self.floor(z=0, grid=2, mirror=.12)
        c = self.cam
        show = Appear                          # lines are drawn, letters written
        spiral = lambda a, r: r * (1 + .1 * a / (2 * PI))   # an angle beyond a full turn goes on outside its first turn

        # ------------------------------------------------ 1. a circle turns: height and width of its point run into the depth
        t0 = 2.2
        th = lambda: .95 * (lambda q: q - 1.2 * (1 - np.exp(-q / 1.2)))(max(self.now - t0, 0.)) + .6
        O = np.array([0, 0, HUB])
        P = lambda a, r=R: O + r * np.array([np.cos(a), 0, np.sin(a)])
        ring = self.stand(Circle(R, color=BLUE_, stroke_width=5), O)
        cross = VGroup(Line(O - [1.3, 0, 0], O + [1.3, 0, 0]), Line(O - [0, 0, 1.3], O + [0, 0, 1.3])).set_stroke(PALE, 1.5)
        arm = self.live(lambda: Line(O, P(th()), color=WHITE, stroke_width=5))
        arc = self.live(lambda: Wire(np.array([P(a, spiral(a, .3)) for a in np.linspace(0, max(th(), .02), 90)]), GREEN_, 4))
        high = self.live(lambda: VGroup(Line(P(th()), [0, 0, P(th())[2]], color=GOLD_, stroke_width=2.5), Line(O, [0, 0, P(th())[2]], color=GOLD_, stroke_width=7)))
        wide = self.live(lambda: VGroup(Line(P(th()), [P(th())[0], 0, HUB], color=PINK_, stroke_width=2.5), Line(O, [P(th())[0], 0, HUB], color=PINK_, stroke_width=7)))
        ball = Ball(.06, color=WHITE, material='matte').add_updater(lambda m: m.move_to(P(th())))
        back = lambda: np.linspace(0, min((th() - .6) / WK + .02, 19.5), 240)
        wave = self.live(lambda: mirrored(Wire(np.stack([0 * (y := back()), y, HUB + R * np.sin(th() - WK * y)], 1), GOLD_, 6), False))
        side = self.live(lambda: mirrored(Wire(np.stack([R * np.cos(th() - WK * (y := back())), y, 0 * y + HUB], 1), PINK_, 6), False))
        f1 = self.stand(MathTex(r'h', r'=', r'R', r'\sin', r'\theta', font_size=46), (0, 0, HUB + 2.15))
        f1b = self.stand(MathTex(r'w', r'=', r'R', r'\cos', r'\theta', font_size=46), (0, 0, HUB + 1.6))
        f1[0].set_color(GOLD_), f1[4].set_color(GREEN_), f1b[0].set_color(PINK_), f1b[4].set_color(GREEN_)
        sg = lambda q: float(np.tanh(8 * q))                      # which side of a line a name stands on, changing softly
        tR = self.tag('R', lambda: P(th(), .5) + .15 * sg(np.sin(2 * th())) * np.array([-np.sin(th()), 0, np.cos(th())]), size=.24)
        tt_ = self.tag(r'\theta', lambda: P(min(th() / 2, .32), .74), GREEN_, .22)
        tth = self.tag('h', lambda: np.array([-.17 * sg(np.cos(th())), 0, HUB + R * np.sin(th()) * .8]), GOLD_, .24)
        tw = self.tag('w', lambda: np.array([R * np.cos(th()) * .85, 0, HUB - .17]), PINK_, .24)
        crest = lambda phase: (lambda y: y + 2 * PI / WK if y < 2.4 else y)(((th() - phase) % (2 * PI)) / WK)
        twh = self.tag('h', lambda: np.array([0, crest(PI / 2), HUB + R + .25]), GOLD_, .34)
        tww = self.tag('w', lambda: np.array([R + .3, crest(0), HUB]), PINK_, .34)
        self.prove(f1, lambda: wave.points[0][2] - HUB, lambda: R * np.sin(np.arctan2(*(arm.get_end() - O)[[2, 0]])))
        self.prove(f1b, lambda: side.points[0][0], lambda: R * np.cos(np.arctan2(*(arm.get_end() - O)[[2, 0]])))
        self.prove(ball, lambda: ball.get_center(), lambda: arm.get_end(), what='the point sits at the end of the radius')
        self.prove(wide, lambda: [high[0].get_end()[2], wide[0].get_end()[0]], lambda: [wave.points[0][2], side.points[0][0]], what='both guide lines end where the waves begin')

        c.start(VGroup(ring, f1, f1b), fill=.8, mm=40, angle=(6, 2))
        self.play(Create(ring), Create(cross), run_time=1.4)
        self.play(show(arm, ball, arc, tR, tt_), run_time=.8)
        self.add(high, wave)
        self.play(TextIn(f1, 'fly', run_time=1.2), show(tth, run_time=.8))
        self.wait(1.6)
        self.add(wide, side)
        self.play(TextIn(f1b, 'fly', run_time=1.2), show(tw, run_time=.8))
        self.wait(1.4)
        c.go(VGroup(ring, f1, f1b), time=5., fill=.5, mm=32, angle=(42, 16), shift=(-.36, 0))
        self.wait(2.6)
        self.play(show(twh, tww), run_time=1.)
        self.wait(4.4)
        c.go(VGroup(ring, f1), time=2.8, fill=.62, mm=32, angle=(4, 0), drift=.3)
        self.play(FadeOut(tR), FadeOut(tt_), FadeOut(tth), FadeOut(tw), FadeOut(f1b), run_time=.7)
        self.remove(tR, tt_, tth, tw, f1b)
        self.wait(1.2)

        # ------------------------------------------------ 2. through the circle, along the wave, to the next layer: the slope of h
        B = self.board(at=(8., 24, 3.), turn=-16)
        ax = Axes(x_range=[0, 6.9, PI / 2], y_range=[-1.4, 1.4, 1], x_length=7.6, y_length=3.4, axis_config=dict(color=PALE, stroke_width=PEN['axis'], tip_width=.17, tip_height=.24, tip_shape=StealthTip))
        u = ValueTracker(.02)
        s_ = lambda: u.get_value()
        at = lambda x, y: ax.c2p(x, y)
        plane = B.put(VGroup(ax.copy(), DashedLine(at(0, 1), at(6.9, 1), color=PALE, stroke_width=1.2), DashedLine(at(0, -1), at(6.9, -1), color=PALE, stroke_width=1.2)))
        ticks = B.put(VGroup(MathTex('R', font_size=30, color=PALE).move_to(at(-.27, 1)), MathTex('-R', font_size=30, color=PALE).move_to(at(-.36, -1)), MathTex(r'\theta', font_size=38, color=GREEN_).move_to(at(7.12, 0)),
                             *[MathTex(q, font_size=26, color=PALE).move_to(at(k * PI / 2, -.2) + .06 * RIGHT) for k, q in ((1, r'\tfrac{\pi}{2}'), (2, r'\pi'), (3, r'\tfrac{3\pi}{2}'), (4, r'2\pi'))]))
        sine = B.live(lambda: ax.plot(np.sin, x_range=[0, max(s_(), .03)], color=GOLD_, stroke_width=6))
        slope = B.live(lambda: ax.plot(np.cos, x_range=[0, max(s_(), .03)], color=PINK_, stroke_width=5), lift=-.02)
        touch = B.live(lambda: Line(at(s_() - .7, np.sin(s_()) - .7 * np.cos(s_())), at(s_() + .7, np.sin(s_()) + .7 * np.cos(s_())), color=WHITE, stroke_width=4), lift=.03)
        rise = B.live(lambda: Line(at(s_(), 0), at(s_(), np.cos(s_())), color=PINK_, stroke_width=2.5), lift=.01)
        bead = Ball(.07, color=GOLD_, material='matte').add_updater(lambda m: m.move_to(B.p(*at(s_(), np.sin(s_()))[:2], .06)))
        f2 = B.put(MathTex(r'\frac{dh}{d\theta}', r'=', r'R\cos', r'\theta', font_size=54).move_to([-1.2, 2.75, 0]))
        f2[0].set_color(PINK_), f2[3].set_color(GREEN_)
        word = B.put(VGroup(Text('slope of', font_size=30), MathTex('h', font_size=44, color=GOLD_)).arrange(RIGHT, buff=.15).move_to([2.1, 2.72, 0]))
        th2 = self.tag('h', lambda: B.p(*at(min(s_(), PI * .62), np.sin(min(s_(), PI * .62)))[:2]) + np.array([.12, 0, .3]), GOLD_, .4)
        tdh = self.tag(r'\frac{dh}{d\theta}', lambda: B.p(*at(1.32 * PI, -1)[:2]) + np.array([0, 0, -.62]), PINK_, .34)
        drawn = lambda m, k: ax.p2c(B.back(m.get_all_points()[k]))[:2]
        self.prove(f2, lambda: (drawn(touch, -1)[1] - drawn(touch, 0)[1]) / (drawn(touch, -1)[0] - drawn(touch, 0)[0]), lambda: drawn(slope, -1)[1])
        self.prove(slope, lambda: (np.sin(s_() + 1e-4) - np.sin(s_() - 1e-4)) / 2e-4, lambda: drawn(slope, -1)[1], what='the red curve is the slope of the yellow one')

        c.go(VGroup(plane, f2), time=7.4, fill=.76, mm=30, angle=(-6, 3), via=[(.42, -.4, HUB + .28), (1.2, 4, HUB + .7), (3.6, 10, 3.2)], ahead=.9)
        self.play(FadeOut(cross), FadeOut(VGroup(arc)), run_time=.8)
        self.wait(3.7)
        self.play(Create(plane, run_time=1.5), LaggedStart(Wait(.6), TextIn(ticks, run_time=1.2), lag_ratio=1.))
        self.add(sine, slope, touch, rise, bead)
        self.play(LaggedStart(u.animate(run_time=8., rate_func=swing).set_value(2 * PI), AnimationGroup(TextIn(f2, run_time=1.2), TextIn(word, run_time=1.2), show(th2, run_time=1.2), LaggedStart(Wait(3.4), show(tdh, run_time=.8), lag_ratio=1.)), lag_ratio=.12))
        c.push(.1, time=1.6)
        self.wait(1.)

        # ------------------------------------------------ 3. the circle becomes the wheel of a car
        car = Car('#D94F70', scale=K)
        car.place([X0, street(X0), 0])
        hub = car.wheels[0].home * K
        face = Y0 + hub[1] - .115 * K                               # the outer side of the near wheels
        again = self.stand(Circle(R, color=BLUE_, stroke_width=6), (X0 + hub[0], face - .03, R))
        wheel = car.wheels[0]
        rest = Group(*sorted((m for m in car.submobjects if m is not wheel), key=lambda m: -m.width * m.depth))   # the body first, the small parts later
        c.go(again, time=4.4, fill=.5, mm=40, angle=(-14, 5), via=[(9, 20, 4.6)])
        self.wait(2.1)
        self.play(Create(again), run_time=1.4)
        self.play(Reveal(wheel), run_time=1.6)
        c.go(car, time=3.4, fill=.74, mm=32, angle=(-10, 13))
        big = [m for m in rest if m.width * m.depth > .05 * rest[0].width * rest[0].depth]
        self.play(LaggedStart(AnimationGroup(*[Reveal(m) for m in big]), AnimationGroup(*[Reveal(m) for m in rest if m not in big]), lag_ratio=.75), FadeOut(again, run_time=1.2), run_time=2.8)
        self.remove(wheel, *rest)
        self.add(car)
        self.wait(.3)

        # ------------------------------------------------ 4. it drives away, seen from above its way is a curve in the plane
        way = np.linspace(X0, X0 + 100, 3000)
        way = np.stack([way, street(way), 0 * way], 1)
        far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
        tt = np.linspace(0, 25, 2500)
        v = np.interp(tt, [0, 2.6, 8.6, 11.6, 18.2, 20, 21, 25], [0, 6.6, 6., 3, 3, 7, 7, 0])
        d = np.cumsum(v)
        d *= far[-1] / d[-1]                                        # the distance at every moment: at second 25 the car is at the end of its way
        t1 = self.now
        path = lambda q: (lambda x: np.array([x, float(street(x)), 0]))(X0 + (way[-1, 0] - X0) * q)
        turn_animation_into_updater(Drive(car, path, run_time=25, rate_func=lambda q: float(np.interp(q * 25, tt, d) / d[-1])))
        self.sound("car_start", db=-6)
        F = self.board(at=(X0, Y0, 0), plane='lay')
        grid = F.put(VGroup(Arrow([0, 0, 0], [2 * HALFWAY + 5, 0, 0], buff=0, stroke_width=5, color=PALE, max_tip_length_to_length_ratio=.02), Arrow([0, -1, 0], [0, 15, 0], buff=0, stroke_width=5, color=PALE, max_tip_length_to_length_ratio=.05)))
        thick = ValueTracker(18)
        trace = self.live(lambda: mirrored(Wire(np.array([(x, float(street(x)), .04) for x in np.linspace(X0, max(car.pos[0], X0 + .01), 160)]), GOLD_, max(thick.get_value(), 1)).set_stroke(opacity=min(1., thick.get_value() / 3)), False))
        tx = lambda: float(np.clip(car.pos[0], X0 + HALFWAY - 9, X0 + HALFWAY + 9))

        def osculate():
            o, r = bend(tx())
            q = np.array([tx(), float(street(tx())), .05])
            o = np.array([*o, .05])
            return mirrored(VGroup(Circle(min(r, 80), color=BLUE_, stroke_width=10).move_to(o), Line(o, q, color=GREEN_, stroke_width=12), Dot(o, .3, color=WHITE)), False)
        kiss = self.live(osculate)
        f3 = self.lay(MathTex(r'\begin{array}{c}\text{bend of}\\\text{the road}\end{array}', r'=', r'\frac{1}{r}', font_size=180), (X0 + 3.2, Y0 - 9.5, .03))
        f3[0].set_color(GOLD_), f3[2].set_color(GREEN_)
        tr = self.tag('r', lambda: kiss[1].point_from_proportion(.62) + np.array([.9, 0, .1]), GREEN_, 1.5)

        def heading():
            x, h = tx(), .02
            a = [np.arctan2(float(street(x + q + h) - street(x + q - h)), 2 * h) for q in (-h, h)]
            return abs(a[1] - a[0]) / float(np.hypot(2 * h, street(x + h) - street(x - h)))
        self.prove(f3, heading, lambda: 2 / kiss[0].width)
        self.prove(car, lambda: car.way / R, lambda: float(np.interp(car.pos[0], way[:, 0], far)) / R, what='the wheels turn exactly as far as the car drives')
        self.prove(car, lambda: car.way, lambda: float(np.interp(self.now - t1, tt, d)), what='the car is where its speed brings it at this second')
        self.add(trace)
        c.go(VGroup(grid, f3), time=5.4, fill=.87, mm=28, face='top', drift=.4)
        self.grade(time=3, haze=.004)
        self.play(LaggedStart(Wait(2.8), Create(grid, run_time=1.8), lag_ratio=.8))
        self.play(show(kiss, tr), TextIn(f3, run_time=1.2))
        self.wait(max(.2, t1 + 9.2 - self.now))

        # ------------------------------------------------ 5. down to the wheel: a point of the rim draws the cycloid
        s0 = float(np.interp(13.3, tt, d))
        x0 = float(np.interp(s0, far, way[:, 0])) + hub[0]          # here the point touches the ground
        Y = face - .06
        roll = lambda: float(np.clip((car.pos[0] + hub[0] - x0) / R, 0, 4 * PI))
        there = lambda: 0 < car.pos[0] + hub[0] - x0 < 4 * PI * R        # only then the point sits on the rolling wheel
        cyc = lambda a: np.stack([x0 + R * (a - np.sin(a)), 0 * a + Y, R * (1 - np.cos(a))], -1)
        arch = self.live(lambda: mirrored(Wire(cyc(np.linspace(0, max(roll(), .02), 220)) + [0, 0, .02], GOLD_, 6), False))
        pen = Ball(.07, color=GOLD_, material='matte').add_updater(lambda m: m.move_to(cyc(np.array(roll()))))
        ray_ = self.live(lambda: Line([x0 + R * roll(), Y, R], cyc(np.array(roll())), color=WHITE, stroke_width=4))
        self.prove(pen, lambda: (car.wheels[0].get_center() - ray_.get_start())[[0, 2]] * there(), lambda: [0, 0], what='the radius begins at the axle of the real wheel')
        c.go(car.wheels[0], time=4.2, fill=.36, mm=38, angle=(-20, 3), follow=True, up=(0, 0, 1), face='front')
        self.play(FadeOut(kiss), FadeOut(tr), thick.animate.set_value(3), run_time=1.)
        self.remove(kiss, tr)
        self.wait(max(.1, t1 + 11.6 - self.now))
        for m in (arch, pen, ray_):
            self.only_while(m, (lambda: roll() > 0) if m is arch else (lambda: there() and roll() < 4 * PI - 1.6) if m is ray_ else there)
        self.add(arch, pen, ray_)
        self.wait(3.)
        mid = np.array([x0 + 2 * PI * R, Y, 2.4])
        c.go(mid, time=3.6, dist=18, mm=34, face='front', angle=(6, 3))
        self.wait(max(.2, t1 + 18.6 - self.now))

        # the car is gone: the same circle rolls once more, slowly, with all names
        g = ValueTracker(.9)
        g_ = lambda: g.get_value()
        M = lambda: np.array([x0 + R * g_(), Y - .02, R])
        Q = lambda: cyc(np.array(g_())) - [0, .02, 0]
        rim = self.live(lambda: Circle(R, color=BLUE_, stroke_width=5).rotate(PI / 2, axis=RIGHT).move_to(M()))
        rad = self.live(lambda: Line(M(), Q(), color=WHITE, stroke_width=5))
        ang = self.live(lambda: Wire(np.array([M() + spiral(a, .32 * R) * np.array([-np.sin(a), 0, -np.cos(a)]) for a in np.linspace(0, max(g_(), .02), 90)]), GREEN_, 5))
        gx = self.live(lambda: Line([x0, Y - .03, .03], [Q()[0], Y - .03, .03], color=PINK_, stroke_width=8))
        gz = self.live(lambda: Line([Q()[0], Y - .03, 0], Q(), color=ORANGE, stroke_width=6))
        dot = Ball(.08, color=GOLD_, material='matte').add_updater(lambda m: m.move_to(Q()))
        f4 = self.stand(MathTex(r'x', r'=', r'R', r'(', r'\theta', r'-', r'\sin', r'\theta', r')', font_size=66), (x0 + 1.4 * PI * R, Y, 4.6))
        f4b = self.stand(MathTex(r'z', r'=', r'R', r'(', r'1', r'-', r'\cos', r'\theta', r')', font_size=66), (x0 + 1.4 * PI * R, Y, 3.7))
        f4[0].set_color(PINK_), f4b[0].set_color(ORANGE)
        for q in (f4[4], f4[7], f4b[7]):
            q.set_color(GREEN_)
        n4 = [self.tag('R', lambda: (M() + Q()) / 2 + .2 * np.array([-np.cos(g_()), 0, np.sin(g_())]), size=.42),
              self.tag(r'\theta', lambda: M() + .62 * np.array([-np.sin(min(g_() / 2, 1.2)), 0, -np.cos(min(g_() / 2, 1.2))]), GREEN_, .42),
              self.tag('x', lambda: np.array([(x0 + Q()[0]) / 2, Y - 2.3, .28]), PINK_, .5),
              self.tag('z', lambda: np.array([Q()[0] - .24 * sg(np.sin(g_())), Y - .1, max(Q()[2] / 2, .3)]), ORANGE, .46)]
        self.prove(f4, lambda: gx.get_end()[0] - gx.get_start()[0], lambda: R * (g_() - np.sin(g_())))
        self.prove(f4b, lambda: gz.get_end()[2], lambda: R * (1 - np.cos(g_())))
        self.prove(rim, lambda: rim.get_center()[0] - x0, lambda: R * g_(), what='the circle rolls without slipping: its way is its turned arc')
        self.prove(rim, lambda: rad.get_length(), lambda: R, what='the drawing point stays on the rim')
        c.go(Group(Wire(cyc(np.linspace(0, 4 * PI, 60))), f4, f4b), time=3., fill=.8, mm=34, face='front', angle=(7, 5))
        self.play(show(rim, rad, dot, ang, gx, gz), thick.animate.set_value(0), run_time=1.)
        self.play(TextIn(f4), TextIn(f4b), show(*n4), run_time=1.2)
        self.play(g.animate.set_value(2 * PI + 2.3), run_time=8., rate_func=swing)
        self.wait(.4)

        # ------------------------------------------------ 6. how fast is every point of the rolling wheel?
        D, A = np.array([x0 + 2 * PI * R, Y0 + 24, 0.]), 3.
        V = self.board(at=D)
        k = .3                                                      # length of an arrow for one unit of speed
        vel = lambda p: k * np.array([p[1], -p[0], 0])              # turning about the point on the ground, which stands still
        on = lambda a, r=A: np.array([r * np.cos(a), A + r * np.sin(a), 0])
        big = V.put(VGroup(Circle(A, color=BLUE_, stroke_width=7).move_to([0, A, 0]), Dot([0, A, 0], .08, color=WHITE), Line([-7, .03, 0], [7.5, .03, 0], color=PALE, stroke_width=4)))
        arrow = lambda p, col, w: Vec(p, p + vel(p), col, w)
        field = V.put(VGroup(*[arrow(on(a, r), PALE, 3) for r, a in [(A, a) for a in np.arange(8) * PI / 4] + [(0, 0)] if np.linalg.norm(on(a, r)) > .4], *[Dot(on(a), .07, color=PALE) for a in np.arange(8) * PI / 4]), lift=.01)
        mirrored(field, False)
        w_ = ValueTracker(-PI / 2 + 1.2)
        p_ = lambda: on(w_.get_value())
        reach = V.live(lambda: Line(ORIGIN, p_(), color=GREEN_, stroke_width=6), lift=.04)
        speed = V.live(lambda: arrow(p_(), GOLD_, 5), lift=.05)

        def corner():
            e, n = p_() / np.linalg.norm(p_()), vel(p_()) / np.linalg.norm(vel(p_()))
            return VMobject(color=WHITE, stroke_width=3).set_points_as_corners([p_() - .3 * e, p_() - .3 * e + .3 * n, p_() + .3 * n])
        square = V.live(corner, lift=.04)
        spin = V.put(Arc(1.25, PI * .9, -PI * .8, arc_center=[0, A, 0], color=ORANGE, stroke_width=6).add_tip(tip_length=.25), lift=.03)
        f5 = V.put(MathTex(r'v', r'=', r'\omega', r'd', font_size=110).move_to([-4.6, 6.3, 0]))
        f5[0].set_color(GOLD_), f5[2].set_color(ORANGE), f5[3].set_color(GREEN_)
        still = V.put(Text('the lowest point stands still', font_size=26).move_to([-4.9, .4, 0]))
        mirrored(still, False)
        fast = V.put(Text('the top is twice as fast as the centre', font_size=30).move_to([1.4, 2 * A + .75, 0]))
        n5 = [self.tag('d', lambda: V.p(*(p_() * .4 + .34 * np.array([-p_()[1], p_()[0], 0]) / np.linalg.norm(p_()))[:2], .1), GREEN_, .7),
              self.tag('v', lambda: V.p(*(p_() + vel(p_()) * 1. + .4 * vel(p_()) / np.linalg.norm(vel(p_())))[:2], .1), GOLD_, .7),
              self.tag(r'\omega', V.p(-1.75, A + .8, .1), ORANGE, .7)]

        def rolled(e=1e-5):
            """Where the marked point goes when the wheel really rolls a little: turn about its centre and move on."""
            m = p_() - np.array([0, A, 0])
            t = np.array([m[0] * np.cos(e) + m[1] * np.sin(e), -m[0] * np.sin(e) + m[1] * np.cos(e), 0]) + [A * e, A, 0]
            return (t - p_()) / e
        self.prove(f5, lambda: V.back(speed.get_end()) - V.back(speed.get_start()), lambda: k * rolled(), tol=.02)
        self.prove(f5, lambda: np.linalg.norm(speed.get_end() - speed.get_start()) / k, lambda: 1. * reach.get_length(), tol=.02, what='length of the arrow = omega times d')
        c.go(VGroup(big, f5, fast), time=5., fill=.86, mm=32, angle=(-22, 6), via=[(x0 + 1.4 * PI * R, Y - 1, 7.4)])
        self.play(*[FadeOut(q) for q in n4], run_time=.6)
        self.remove(*n4)
        self.wait(1.)
        self.play(Create(big), run_time=1.5)
        self.play(LaggedStart(*[(GrowArrow if isinstance(q, Arrow) else FadeIn)(q) for q in field], lag_ratio=.08), TextIn(still), run_time=1.8)
        self.play(show(reach, speed, square, spin), TextIn(f5), show(*n5), run_time=1.3)
        c.orbit(30, 2, time=8.)
        self.play(w_.animate.set_value(PI / 2), run_time=5., rate_func=swing)
        self.play(TextIn(fast), run_time=1.2)
        self.wait(1.8)

        # ------------------------------------------------ 7. back: everything was one room
        c.go((34, 26, 0), time=8., at=(-7.5, -11, 8.5), mm=22, via=[(40, 0, 34)])
        self.play(*[FadeOut(m) for m in [*n5, twh, tww]], run_time=.8)
        self.remove(*n5, twh, tww)
        self.play(thick.animate.set_value(9), run_time=1.)
        self.wait(3.)
        end_ = self.pin(Text('What a wheel knows', font_size=54, weight=BOLD).move_to([0, 2.7, 0]))
        self.play(TextIn(end_), run_time=1.6)
        self.wait(2.6)
