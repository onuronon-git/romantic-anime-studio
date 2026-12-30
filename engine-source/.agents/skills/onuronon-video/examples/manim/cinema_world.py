"""Four laws on one walk: about 65 seconds in one take, made with the cinema engine.
Shows people, water, a steam train with smoke, glass that splits light, a boat on waves, a bicycle, fire and an SVG sign.
Every formula is measured on the drawing (self.prove), every symbol stands at the thing it means (self.tag).
python .agents/skills/onuronon-video/assets/onuronon_cinema/film.py THIS_FILE --draft"""
import math
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(next(q for p in Path(__file__).resolve().parents for q in (p / 'assets', p / '.agents/skills/onuronon-video/assets') if (q / 'onuronon_cinema').exists())))
from onuronon_cinema import *

BLUE_, GOLD_, PINK_, GREEN_, PALE = '#4CC3FF', '#FFC53D', '#FF6B8F', '#7CE38B', '#9DB4D0'
G_ = 9.81
SIGN = """<svg viewBox="0 0 400 210"><defs><linearGradient id="g" x1="0" x2="1" y2="1"><stop offset="0" stop-color="#1B4F8F"/><stop offset=".55" stop-color="#7A3E8E"/><stop offset="1" stop-color="#E2703A"/></linearGradient></defs>
<rect x="60" y="120" width="12" height="90" fill="#6B4A2E"/><rect x="328" y="120" width="12" height="90" fill="#6B4A2E"/>
<rect x="5" y="5" width="390" height="130" rx="16" fill="url(#g)" stroke="#F4E9D2" stroke-width="5"/>
<text x="200" y="62" font-family="serif" font-size="36" fill="#FFF8EA" text-anchor="middle">Look closely:</text>
<text x="200" y="106" font-family="serif" font-size="36" fill="#FFF8EA" text-anchor="middle">nature keeps its laws</text></svg>"""


class World(CinemaScene):
    look = {'base': 'studio', 'sky': ('#0B1B38', '#6E88AB', '#1D2736'), 'fill': ('#A9C4EA', '#3A3F4C'), 'sun_color': '#FFE2BF', 'floor': '#232A35', 'line': '#465468', 'sun_power': 1.9, 'ambient': .65}    # early evening

    def construct(self):
        self.floor(z=0, grid=2, mirror=.06)
        c, show = self.cam, Appear

        # the train is on its way from the first second, far to the left
        r, Yt, X0, L = Steam.r, 14., -61., 330.
        way = lambda q: np.array([X0 + L * q, Yt, 0])
        track = Track(way)
        train = Train(2).start(track.path)
        eng, speed, T, t1 = train.engine, 6., 54., self.now
        self.add(track.mob, train)                                    # it is on its way from the first second
        turn_animation_into_updater(Drive(train, way, run_time=T, rate_func=lambda q: q * speed * T / L))
        self.add(Smoke(lambda: eng.at(*eng.chimney), width=.5, speed=2.6, wind=(.3, .3), color='#A9B0BB', thick=.6, life=4., rate=30))

        # ------------------------------------------------ 1. water runs out of a tank: how far does it reach?
        H, y0 = 2.4, .8                                              # height of the water, height of the hole
        base, hole = .06, .74                                        # where both are measured from
        tank = Group(Box((1.2, 1.2, H), .02, 3, color='#CFE8F2', material='water').shift([0, 0, H / 2 + base]),
                     Box((1.4, 1.4, base), .02, 3, color='#5B6675', material='satin').shift([0, 0, base / 2]),
                     *[Rod(.03, H + .25, .008, 16, color='#8792A3', material='metal').shift([a * .64, b * .64, H / 2 + .12]) for a in (-1, 1) for b in (-1, 1)],
                     Rod(.055, .12, .01, 24, color='#8792A3', material='metal').rotate(PI / 2, axis=UP).shift([hole - .06, 0, y0 + base]))
        jet = Stream((hole, 0, y0 + base), head=H - y0, radius=.035, ground=base)
        splash = Spray(lambda: jet.lands + [0, 0, .02], (.5, 0, 1.5), spread=.5, rate=260, drop=.010)
        A = self.board(at=(0, -.70, base))
        far = float(jet.lands[0])
        hh = A.put(Vec((-.86, y0), (-.86, H), BLUE_, both=True))
        yy = A.put(Vec((-.86, 0), (-.86, y0), GREEN_, both=True))
        xx = A.put(Vec((hole, .06), (far, .06), GOLD_, both=True))
        lines = A.put(VGroup(helper((-1., H), (-.62, H)), helper((-1., y0), (hole, y0)), helper((hole, y0), (hole, 0))))
        f1 = self.stand(MathTex('x', '=', '2', r'\sqrt{', 'h', r'\,', 'y', '}', font_size=52), (2.1, 0, 2.6))
        f1[0].set_color(GOLD_), f1[4].set_color(BLUE_), f1[6].set_color(GREEN_)
        th, ty = self.tag('h', A.p(-1.08, (y0 + H) / 2), BLUE_, .2), self.tag('y', A.p(-1.08, y0 / 2), GREEN_, .2)
        tx = self.tag('x', A.p((hole + far) / 2, .26), GOLD_, .2)
        long = lambda m: float(np.linalg.norm(m.get_end() - m.get_start()))
        self.prove(f1, lambda: jet.lands[0] - jet.o[0], lambda: 2 * math.sqrt(long(hh) * long(yy)))
        she = Person('woman', style='bun', shirt='#C8483F').place((6.6, .3, 0), PI)

        c.start(Group(tank, f1), fill=.7, mm=35, angle=(-8, 5), shift=(-.1, 0))
        self.add(tank, she)
        turn_animation_into_updater(Walk(she, (4.2, .3, 0), run_time=2.8))
        self.wait(.8)
        self.add(jet)
        self.wait(jet.end)
        self.add(splash)
        self.play(show(hh, lines, th, run_time=1.))
        self.play(show(yy, ty, run_time=.8), PointAt(she, lambda: jet.lands, run_time=.9))
        self.play(show(xx, tx, run_time=.8))
        self.play(TextIn(f1, 'rise', run_time=1.2))

        # ------------------------------------------------ 2. a train comes by: its wheels turn exactly as fast as it drives
        W = self.board(at=(0, Yt - 1.42, 0))
        hub = lambda: eng.at(0, 0, r)
        zero = lambda: eng.bar.get_center() - hub()                    # the coupling rod sits on the crank and shows how far the wheel has turned
        ang = lambda: -math.atan2(zero()[2], zero()[0])
        rr = W.live(lambda: Vec((hub()[0], hub()[2]), (hub()[0] + r * math.cos(ang()), hub()[2] - r * math.sin(ang())), GREEN_))
        turnarrow = W.live(lambda: VGroup(Arc(r * 1.22, 2.5, -1.9, arc_center=[hub()[0], hub()[2], 0], color=PINK_, stroke_width=PEN['arrow']).add_tip(tip_length=.25, tip_width=.2)))
        vv = W.live(lambda: Vec((eng.at(6.3)[0], 2.6), (eng.at(6.3)[0] + speed * .4, 2.6), GOLD_))
        tr = self.tag('r', lambda: W.p(hub()[0] + .55 * r * math.cos(ang()) - .2 * math.sin(ang()), hub()[2] - .55 * r * math.sin(ang()) - .2 * math.cos(ang()), .05), GREEN_, .46)
        tw = self.tag(r'\omega', lambda: W.p(hub()[0] - .75, hub()[2] + 1.35, .02), PINK_, .5)
        tv = self.tag('v', lambda: W.p(eng.at(7.6)[0], 3.05), GOLD_, .5)
        f2 = self.stand(MathTex('v', '=', r'\omega', r'\,', 'r', font_size=112), (0, Yt - 1.5, 4.6))
        f2[0].set_color(GOLD_), f2[2].set_color(PINK_), f2[4].set_color(GREEN_)
        f2.add_updater(lambda m: m.set_x(eng.at(8.3)[0]))
        f2.update()
        turned = lambda: (eng.pos[0] - X0) / r
        self.prove(f2, lambda: [math.cos(ang()), math.sin(ang())], lambda: [math.cos(turned()), math.sin(turned())], tol=.02)
        self.prove(train, lambda: eng.pos[0], lambda: X0 + speed * min(self.now - t1, T), what='the train is where its speed brings it')

        self.wait(1.6)
        self.play(LookAt(she, lambda: eng.at(0, 0, 2.5), run_time=1.))
        c.go(Group(eng, f2), time=5.4, fill=.8, mm=35, angle=(-10, 4), follow=True, ease='glide', move='direct')
        c.arrive(-.8)
        self.play(show(vv, tv, run_time=.8))
        self.play(show(rr, tr, turnarrow, tw, run_time=1.2))
        self.play(TextIn(f2, 'rise', run_time=1.2))
        self.wait(2.6)

        # ------------------------------------------------ 3. white light in a prism: every colour bends by its own angle
        O, side = np.array([84., 0, 0]), 2.4
        D = self.board(at=O)
        tri = Polygon([-side / 2, 1., 0], [side / 2, 1., 0], [0, 1. + side * math.sqrt(3) / 2, 0])
        depth = .8
        prism = Extrude(tri.copy(), depth, color='#FFFFFF', material='prism').rotate(PI / 2, axis=RIGHT, about_point=ORIGIN).shift(O + [0, depth / 2 + .03, 0])
        stand_ = Group(Box((2.8, 1.1, .1), .03, 4, color='#4A5566', material='satin').shift(O + [0, depth / 2, .95]), Rod(.09, .92, .01, 32, color='#8792A3', material='metal').shift(O + [0, depth / 2, .46]), Rod(.5, .06, .02, 48, color='#4A5566', material='satin').shift(O + [0, depth / 2, .03]))
        glass = [(tri, 'SF10')]
        aim = np.array([math.cos(.36), math.sin(.36), 0])
        hit = np.array([-side / 4 - .06, 1. + side * math.sqrt(3) / 4 - .104, 0])
        start = hit - 3.4 * aim
        fan = spectrum(start, aim, glass, colors=27, length=12., width=3.)
        mid = Ray(start, aim, glass, nm=589, length=8.2)
        p, a, b, _, n = mid.bends[0]
        nrm = np.array([-math.sqrt(3) / 2, .5, 0])
        white = D.put(Line(start, p, color='#FFFFFF', stroke_width=4.5), lift=.02)
        for q in fan:                                                # the colours begin where the white ray meets the glass
            e, d = q.path[2], q.out                                  # and end where they fall on the paper
            q.path[3] = e + d * (e[1] - .05) / -d[1]
            q.set_points_as_corners(q.path[1:])
        paper = Box((2.6, 1.2, .03), .01, 3, color='#CFCBC2', material='matte').shift(O + [fan[13].path[3][0] + .1, 0, .02])
        colours = D.put(fan, lift=.01)
        plumb = D.put(helper(p + nrm * 1.25, p - nrm * 1.05), lift=.03)
        th0 = math.atan2(nrm[1], nrm[0])
        out, into = math.atan2(-aim[1], -aim[0]) % (2 * PI), math.atan2(*(mid.path[2] - p)[[1, 0]])
        wa = D.put(Arc(.8, th0, out - th0, arc_center=p, color=GREEN_, stroke_width=PEN['angle']), lift=.03)
        wb = D.put(Arc(.62, th0 - PI, into - th0 + PI, arc_center=p, color=PINK_, stroke_width=PEN['angle']), lift=.03)
        f3 = self.stand(MathTex(r'\sin', 'a', '=', 'n', r'\,', r'\sin', 'b', font_size=62), O + [.3, 0, 3.95])
        f3[1].set_color(GREEN_), f3[3].set_color(BLUE_), f3[6].set_color(PINK_)
        spot = lambda w, k: p + k * np.array([math.cos(w), math.sin(w), 0])
        ta = self.tag('a', D.p(*spot((th0 + out) / 2, 1.0)[:2], .04), GREEN_, .24)
        tb = self.tag('b', D.p(*spot((th0 - PI + into) / 2, .84)[:2], .04), PINK_, .22)
        tn = self.tag('n', D.p(.1, 1.3, .04), BLUE_, .26)
        flat = lambda m, i, j: (lambda P: (P[j] - P[i])[:2] / np.linalg.norm((P[j] - P[i])[:2]))(np.array([D.back(q) for q in m.get_all_points()]))
        sine = lambda u: abs(u[0] * nrm[1] - u[1] * nrm[0])
        yellow = min(range(27), key=lambda i: abs(405 + i * 275 / 26 - 589))
        self.prove(f3, lambda: sine(flat(white, 0, -1)), lambda: index('SF10', 405 + yellow * 275 / 26) * sine(flat(fan[yellow], 0, 3)))
        c.go(Group(prism, f3, stand_, paper), time=5., fill=.74, mm=35, angle=(8, 4), move='direct')
        self.wait(1.2)
        self.add(stand_, prism, paper)
        self.play(Leave(f2, tr, tw, tv, vv, rr, turnarrow, run_time=.8))
        c.arrive()
        self.play(Create(white, run_time=1.1, rate_func=linear))
        self.play(Create(colours, lag_ratio=0, run_time=1.6, rate_func=linear))
        self.play(show(plumb, wa, ta, wb, tb, tn, run_time=1.8))
        self.play(TextIn(f3, 'rise', run_time=1.2))
        self.wait(2.)

        # ------------------------------------------------ 4. a boat on waves: long waves run faster
        lam, C, wide = 9., np.array([122., 2., .42]), (36., 16.)
        sea = Water(size=wide, at=C, waves=[(.62, lam, 0)], chop=.6)
        boat = Boat('sail')
        t4 = self.now
        turn_animation_into_updater(Sail(boat, lambda q: np.array([C[0] - 8 + 18 * q, C[1] + 1.5, 0]), sea, run_time=26, rate_func=linear))
        rim = dict(color='#7D8794', material='matte')
        basin = Group(Box((wide[0], wide[1], .02), .005, 2, color='#0B3A49', material='matte').shift([C[0], C[1], .02]),
                      *[Box((wide[0] + 1, .5, .62), .08, 4, **rim).shift([C[0], C[1] + q * (wide[1] / 2 + .2), .3]) for q in (-1, 1)],
                      *[Box((.5, wide[1] + .4, .62), .08, 4, **rim).shift([C[0] + q * (wide[0] / 2 + .2), C[1], .3]) for q in (-1, 1)])
        self.add(basin, sea, boat)
        speed_w = math.sqrt(G_ * lam / (2 * PI))
        a_, k_, _, _, ph, om = sea.w[0]
        first = lambda: C[0] - 10 + ((om * sea.t - ph) / k_ - (C[0] - 10)) % lam     # a crest near the left side
        Yw = C[1] - wide[1] / 2 + 3.
        S = self.board(at=(0, Yw, 0))
        up = lambda x: float(sea.height(x, Yw))
        ll = S.live(lambda: Vec((first() + 0, up(first()) + .45), (first() + lam, up(first() + lam) + .45), BLUE_, both=True, width=5))
        cc = S.live(lambda: Vec((first() + lam, up(first() + lam) + 1.1), (first() + lam + speed_w * .6, up(first() + lam) + 1.1), GOLD_, width=5))
        marks = S.live(lambda: VGroup(*[helper((first() + i * lam, up(first() + i * lam)), (first() + i * lam, up(first() + i * lam) + .75)) for i in (0, 1)]))
        tl = self.tag(r'\lambda', lambda: S.p(first() + lam / 2, up(first()) + .95), BLUE_, .5)
        tc = self.tag('c', lambda: S.p(first() + lam + 1.1, up(first() + lam) + 1.6), GOLD_, .45)
        gg = S.live(lambda: Vec((first() - .0, up(first()) + 2.6), (first(), up(first()) + 1.2), GREEN_, width=5))
        tg = self.tag('g', lambda: S.p(first() + .4, up(first()) + 2.), GREEN_, .45)
        f4 = self.stand(MathTex('c', '=', r'\sqrt{\frac{', 'g', r'\,', r'\lambda', r'}{2\pi}}', font_size=140), (C[0] - 7, C[1] + 5, 7.6))
        f4[0].set_color(GOLD_), f4[5].set_color(BLUE_), f4[3].set_color(GREEN_)
        slope = lambda x: (up(x + .05) - up(x - .05)) / .1
        self.prove(ll, lambda: [slope(first()), slope(first() + lam)], lambda: [0, 0], tol=.02, what='both marks sit on a crest')
        self.prove(f4, lambda: (first() - first0[0]) % lam, lambda: (math.sqrt(G_ * long(ll) / (2 * PI)) * (sea.t - first0[1])) % lam, tol=.05)
        first0 = (first(), sea.t)
        c.go(Group(f4, Dot([C[0] - 12, Yw, .4]), Dot([C[0] + 11, Yw, .4]), Dot([C[0] + 4, C[1], 8.6])), time=5.4, fill=.9, mm=30, angle=(4, 8), move='direct')
        self.wait(4.4)
        self.play(show(ll, marks, tl, run_time=1.2))
        self.play(show(cc, tc, gg, tg, run_time=1.2))
        self.play(TextIn(f4, 'rise', run_time=1.3))
        self.wait(2.4)

        # ------------------------------------------------ 5. evening at the shore
        E = np.array([122., -12., 0])
        logs = Group(*[Rod(.07, 1., .02, 20, color='#5B3A22', material='matte').rotate(1.35, axis=UP).rotate(i * 1.26, axis=OUT).shift(E + [0, 0, .13]) for i in range(5)])
        sign = self.stand(svg(SIGN, height=2.3), E + [-3., 1.2, 1.15])
        him = Person('man', shirt='#2F6DB5').place(E + [1.4, .7, 0], -.5)
        rider = Bicycle('#E2703A').sit(Person('woman', style='long', shirt='#3E9C6B'))
        ride = lambda q: E + np.array([13.2 - 11.2 * q, -1.4 + .5 * q, 0])
        rider.place(ride(0), math.atan2(.5, -11.2))
        self.play(Leave(ll, marks, cc, gg, tl, tc, tg, f4, run_time=.7))
        c.go(Group(logs, sign, him, Dot(E + [4.4, 0, 1.6])), time=5., fill=.8, mm=35, angle=(-4, 6), ease='auto')
        self.wait(.6)
        self.add(logs, him, rider)
        self.play(Appear(sign, run_time=1.4))
        self.add(Fire(E + [0, 0, .1], width=.6, height=1.1), Smoke(E + [0, 0, 1.2], width=.45, color='#59606B', thick=.3, speed=2.2))
        turn_animation_into_updater(Drive(rider, ride, run_time=7.6, rate_func=linear))
        self.wait(4.6)
        self.play(Wave(him, 'right', run_time=2.4), LookAt(him, lambda: rider.at(0, 0, 1.6), run_time=.8))
        self.wait(.6)
