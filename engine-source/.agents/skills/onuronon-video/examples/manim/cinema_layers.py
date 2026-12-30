"""Flat drawings in deep space (LayerScene): why a clock swings evenly. Five sheets, left and right, each one deeper along Y; the camera only slides.
Real physics: every pendulum is the solved equation of motion in real time (L in metres, g = 9.81 m/s2).
python .agents/skills/onuronon-video/assets/onuronon_cinema/film.py THIS_FILE --draft"""
import sys
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0, str(next(q for p in Path(__file__).resolve().parents for q in (p / 'assets', p / '.agents/skills/onuronon-video/assets') if (q / 'onuronon_cinema').exists())))
from onuronon_cinema import *

BLUE_, GOLD_, PINK_, PALE, GREEN_, INK, ORANGE_, PINK2 = '#38D6FF', '#FFC53D', '#FF5E8A', '#8FB4D9', '#7CE38B', '#EAF2FF', '#FF9F45', '#C79BFF'
G = 9.81


def swing_of(L, start, seconds=70):
    """The angle of a real pendulum at every moment, and its period."""
    s = solve_ivp(lambda t, y: [y[1], -G / L * np.sin(y[0])], (0, seconds), [start, 0], rtol=1e-9, atol=1e-10, dense_output=True).sol
    t = np.linspace(0, seconds, int(seconds * 400))
    a = s(t)[0]
    i = np.nonzero((a[:-1] > 0) & (a[1:] <= 0))[0]
    zero = t[i] + (t[1] - t[0]) * a[i] / (a[i] - a[i + 1])
    return (lambda x: float(np.interp(x, t, a))), float(np.diff(zero).mean())


def clock():
    """Case, dial and glass of a wall clock, 200 x 480."""
    ticks = ''.join(f'<line x1="{100 + 58 * np.sin(a):.2f}" y1="{104 - 58 * np.cos(a):.2f}" x2="{100 + (46 if k % 3 == 0 else 52) * np.sin(a):.2f}" y2="{104 - (46 if k % 3 == 0 else 52) * np.cos(a):.2f}" stroke="#2B3A55" stroke-width="{4.5 if k % 3 == 0 else 2.4}"/>'
                    for k in range(12) for a in [k * np.pi / 6])
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 480">
<path d="M24 34 Q100 -22 176 34 L176 46 L24 46 Z" fill="#8A4B2E"/><rect x="20" y="44" width="160" height="10" rx="3" fill="#C4763F"/>
<rect x="28" y="54" width="144" height="386" fill="#A65C36"/><rect x="28" y="54" width="12" height="386" fill="#C4763F"/>
<rect x="46" y="188" width="108" height="236" rx="8" fill="#12203C"/><rect x="46" y="188" width="108" height="236" rx="8" fill="none" stroke="#E0A25E" stroke-width="3"/>
<circle cx="100" cy="104" r="70" fill="#E0A25E"/><circle cx="100" cy="104" r="63" fill="#F4EFE2"/>{ticks}
<rect x="20" y="438" width="160" height="12" rx="3" fill="#C4763F"/><path d="M34 450 L166 450 L148 474 L52 474 Z" fill="#8A4B2E"/></svg>'''


class Pendulum(LayerScene):
    look = 'night'

    def construct(self):
        self.floor(z=0, grid=2, mirror=0, line='#1B3A63')
        now = lambda: self.now
        hang = lambda a, r=1.: r * np.array([np.sin(a), -np.cos(a), 0])           # a point of a pendulum, seen from where it hangs
        arc = lambda o, a, r: Wire(np.array([o + hang(b, r) for b in np.linspace(0, a if abs(a) > .004 else .004, 24)]), GREEN_, PEN['angle'])

        # ------------------------------------------------ 1. the clock (left)
        A = self.layer()
        small, _ = swing_of(1., .17)
        case = svg(clock(), height=5.2).move_to([-2.5, 0, 0])
        o1, face = case.at(100, 196), case.at(100, 104)                              # where the pendulum hangs, middle of the dial: points of the SVG file
        case = A.put(case)
        bob = A.live(lift=.03, make=lambda: VGroup(Line(o1, o1 + hang(small(now()), 1.75), color=PALE, stroke_width=5), Circle(.24, color='#B97A2B', stroke_width=3, fill_color=GOLD_, fill_opacity=1).move_to(o1 + hang(small(now()), 1.95))))
        hour, minute = np.radians([(10 + 10 / 60) * 30, 10 * 6])                      # ten past ten: both hands fit each other
        hands = A.put(VGroup(Line(face, face - hang(-hour, .34), color='#2B3A55', stroke_width=7), Line(face, face - hang(-minute, .52), color='#2B3A55', stroke_width=4.5), Dot(face, .05, color='#2B3A55')), lift=.03)
        head = A.put(Text('Why does a clock', font_size=52, color=INK).move_to([2.1, .8, 0]), back=3)
        head2 = A.put(Text('swing so evenly?', font_size=52, color=GOLD_).move_to([2.1, -.05, 0]), back=3)
        dial = [q for q in case.family_members_with_points() if q.get_fill_color().to_hex().upper() == '#F4EFE2'][0]
        self.prove(hands, lambda: A.back(hands[2].get_center())[:2], lambda: A.back(dial.get_center())[:2], tol=.002, what='the hands turn about the middle of the dial')
        self.visit(A)
        self.play(Appear(case, run_time=2.2))
        self.play(Appear(hands, bob, run_time=1.))
        self.play(TextIn(head), TextIn(head2), run_time=1.5)
        self.wait(1.6)

        # ------------------------------------------------ 2. the force (right)
        B = self.layer()
        big, period = swing_of(1., .6)
        slow = lambda: big(.4 * now())                                              # slow motion, so that the arrows can be followed
        o2, R, W = np.array([-2.2, 2.3, 0]), 3.1, 1.5                               # where it hangs, length of the rod, length of the arrow m g
        p2 = lambda: o2 + hang(slow(), R)
        along = lambda: np.array([-np.cos(slow()), -np.sin(slow()), 0])             # along the circle, towards the middle for a > 0
        roof = B.put(VGroup(support(o2), helper(o2, o2 + [0, -2.8, 0])))
        rod = B.live(lambda: Line(o2, p2(), color=INK, stroke_width=PEN['body']))
        angle = B.live(lambda: arc(o2, slow(), .95))
        path = B.put(Arc(R, -PI / 2 - .75, 1.5, arc_center=o2, color=PALE, stroke_width=PEN['helper']))
        pull = B.live(lambda: Vec(p2(), p2() + [0, -W, 0], PINK_))
        force = B.live(lambda: Vec(p2(), p2() + W * np.sin(slow()) * along(), GOLD_))
        split = B.live(lambda: helper(p2() + W * np.sin(slow()) * along(), p2() + [0, -W, 0]))
        ball = B.live(lambda: Dot(p2(), .2, color=BLUE_), lift=.03)
        f2 = B.put(MathTex('F', '=', 'm', 'g', r'\sin', r'\theta', font_size=76).move_to([2.5, .9, 0]))
        f2[0].set_color(GOLD_), f2[2:4].set_color(PINK_), f2[5].set_color(GREEN_)
        w2 = B.put(Text('pulls back to the middle', font_size=28, color=PALE).move_to([2.5, .05, 0]))
        name_F = MathTex('F', color=GOLD_, font_size=46)                            # goes with the force, which is zero in the middle
        side_ = lambda: np.tanh(6 * slow())
        n2 = [B.tag(r'\theta', lambda: o2 + hang(max(slow(), 0) + .24, 1.05), GREEN_, .3), B.tag('m g', lambda: p2() + [0, -W - .25, 0], PINK_, .3),
              B.live(lambda: name_F.copy().move_to(p2() + W * np.sin(slow()) * along() + np.array([-.2 * side_(), .3, 0])).set_opacity(float(np.clip((abs(slow()) - .1) / .15, 0, 1))))]
        self.prove(f2, lambda: force.get_length(), lambda: W * abs((rod.get_end() - rod.get_start())[0]) / R)
        self.prove(split, lambda: float(np.dot(B.back(force.get_end()) - p2(), p2() + [0, -W, 0] - B.back(force.get_end()))), lambda: 0., what='the two parts of the weight stand at a right angle')
        self.visit(B, Appear(roof, rod, ball, path, run_time=1.4))
        self.play(Appear(angle, n2[0], run_time=.8))
        self.play(Appear(pull, n2[1], split, force, n2[2], run_time=1.6))
        self.play(TextIn(f2), TextIn(w2), run_time=1.3)
        self.wait(2.2)

        # ------------------------------------------------ 3. the law of motion (left)
        C = self.layer()
        o3, L3 = np.array([2.2, 2.1, 0]), 2.9
        real = lambda: big(now())
        p3 = lambda: o3 + hang(real(), L3)
        top3 = C.put(VGroup(support(o3), helper(o3, o3 + [0, -2.6, 0])))
        rod3 = C.live(lambda: Line(o3, p3(), color=INK, stroke_width=PEN['body']))
        arc3 = C.live(lambda: arc(o3, real(), .9))
        ball3 = C.live(lambda: Dot(p3(), .24, color=BLUE_), lift=.03)
        g3 = C.put(Vec([4.75, .6, 0], [4.75, -.6, 0], PINK_))
        f3 = C.put(MathTex('m', 'L', r'\,\ddot{\theta}', '=', '-', 'm', 'g', r'\,\sin', r'\theta', font_size=64).move_to([-2.5, 1.35, 0]))
        f3b = C.put(MathTex(r'\ddot{\theta}', '=', '-', r'{g', r'\over', r'L}', r'\,\sin', r'\theta', font_size=84).move_to([-2.5, -.35, 0]))
        w3 = C.put(Text('the mass does not matter', font_size=30, color=INK).move_to([-2.5, -1.75, 0]))
        for q, c_ in ((f3[1], ORANGE_), (f3[2], GREEN_), (f3[6], PINK_), (f3[8], GREEN_), (f3b[0], GREEN_), (f3b[3], PINK_), (f3b[5], ORANGE_), (f3b[7], GREEN_), (f3[0], BLUE_), (f3[5], BLUE_)):
            q.set_color(c_)
        n3 = [C.tag(r'\theta', lambda: o3 + hang(max(real(), 0) + .24, 1.), GREEN_, .3), C.tag('L', lambda: o3 + hang(min(real(), 0), L3 * .6) + [-.28, 0, 0], ORANGE_, .32),
              C.tag('m', lambda: p3() + [0, -.5, 0], BLUE_, .32), C.tag('g', (5. - .5, .1), PINK_, .32)]
        drawn = lambda: (lambda d: np.arctan2(d[0], d[2] * -1))(rod3.get_end() - rod3.get_start())
        gain = lambda h=.02: (big(now() + h) - 2 * big(now()) + big(max(now() - h, 0))) / h ** 2     # how the speed of the drawn angle changes
        self.prove(f3b, gain, lambda: -G / 1. * np.sin(drawn()), tol=.02)
        self.prove(f3, gain, lambda: -G / 1. * np.sin(drawn()), tol=.02)
        self.visit(C, Appear(top3, rod3, ball3, run_time=1.2))
        self.play(TextIn(f3, run_time=1.4), Appear(arc3, g3, *n3, run_time=1.4))
        self.wait(1.3)
        self.play(TextIn(f3b, run_time=1.4))
        self.play(TextIn(w3, run_time=1.))
        self.wait(1.8)

        # ------------------------------------------------ 4. the angle becomes a curve (right)
        D = self.layer()
        ax = Graph(x=(0, 6.9, 1), y=(-.8, .95, .3), size=(5.9, 3.7), at=(1.4, -.15), names=(r't\,(\mathrm{s})', r'\theta\,(\mathrm{rad})'), colors=(INK, GREEN_))
        o4 = np.array([-4., 1.7, 0])
        t4 = ValueTracker(0)
        s4 = t4.get_value
        axes = D.put(ax.copy())
        line4 = D.live(lambda: ax.plot(big, x_range=[0, max(s4(), .02), .04], color=GREEN_, stroke_width=PEN['curve']))
        dot4 = D.live(lambda: Dot(ax.c2p(s4(), big(s4())), .1, color=INK), lift=.03)
        rod4 = D.live(lambda: Line(o4, o4 + hang(big(s4()), 2.4), color=INK, stroke_width=PEN['body']))
        ball4 = D.live(lambda: Dot(o4 + hang(big(s4()), 2.4), .22, color=BLUE_), lift=.03)
        roof4 = D.put(VGroup(support(o4, 1.3), helper(o4, o4 + [0, -2.2, 0])))
        arc4 = D.live(lambda: arc(o4, big(s4()), .9))
        n4 = D.tag(r'\theta', lambda: o4 + hang(max(big(s4()), 0) + .24, 1.), GREEN_, .3)
        top = lambda q: ax.c2p(q * period, .6)
        both = D.put(VGroup(*[helper(top(q) + [0, .1, 0], top(q) + [0, .62, 0], PINK2) for q in (1, 2)]))
        span = D.put(Vec(top(1) + [0, .45, 0], top(2) + [0, .45, 0], PINK2, both=True))
        nT = D.put(MathTex('T', font_size=48, color=PINK2).move_to((top(1) + top(2)) / 2 + [0, .78, 0]))
        self.prove(line4, lambda: ax.p2c(D.back(line4.get_end()))[1], lambda: (lambda d: np.arctan2(d[0], -d[2]))(rod4.get_end() - rod4.get_start()), what='the curve shows the angle of the drawn pendulum')
        self.prove(span, lambda: [big(period), big(2 * period)], lambda: [.6, .6], what='T goes from one highest point to the next')
        self.visit(D, Appear(axes, roof4, rod4, ball4, run_time=1.6))
        self.play(Appear(line4, dot4, arc4, n4, run_time=1.))
        self.play(t4.animate.set_value(6.4), run_time=6.4, rate_func=linear)
        self.play(Appear(both, span, nT, run_time=1.5))
        self.wait(.9)

        # ------------------------------------------------ 5. only the length counts (left)
        E = self.layer()
        ax5 = Graph(x=(0, 2.5, .5), y=(0, 3.7, 1), size=(4.6, 3.3), at=(-2.25, -.8), names=(r'L\,(\mathrm{m})', r'T\,(\mathrm{s})'), colors=(ORANGE_, PINK2))
        law = lambda L: 2 * PI * np.sqrt(L / G)
        a5 = E.put(ax5.copy())
        root = E.put(ax5.plot(law, x_range=[0, 2.4, .01], color=PINK2, stroke_width=PEN['curve']))
        f5 = E.put(MathTex('T', '=', r'2\pi', r'\sqrt{', 'L', r'\over', 'g}', font_size=56).move_to([-1.5, 1.95, 0]))
        small = E.put(VGroup(Text('for small', font_size=26, color=PALE), Text('swings:', font_size=26, color=PALE)).arrange(DOWN, buff=.1, aligned_edge=LEFT).move_to([-4.05, 1.95, 0]))
        f5[0].set_color(PINK2), f5[4].set_color(ORANGE_), f5[6].set_color(PINK_)
        m1, o5 = 1.75, np.array([0, 2.35, 0])                                        # one metre on the sheet
        parts, found = [], []
        for L, x, c_ in ((.5, 1.7, BLUE_), (2., 3.2, INK)):
            f_, T_ = swing_of(L, .16)
            o = o5 + [x, 0, 0]
            found.append(T_)
            parts.append([E.live(lambda o=o, f_=f_, L=L, c_=c_: VGroup(Line(o, o + hang(f_(now()), L * m1), color=INK, stroke_width=PEN['body']), Dot(o + hang(f_(now()), L * m1), .19, color=c_).shift([0, 0, .03]))),
                          E.put(VGroup(helper(ax5.c2p(L, 0), ax5.c2p(L, law(L)), c_), helper(ax5.c2p(0, law(L)), ax5.c2p(L, law(L)), c_), Dot(ax5.c2p(L, law(L)), .1, color=c_).shift([0, 0, .03])))])
        roof5 = E.put(support(o5 + [2.45, 0, 0], 2.9))
        g5 = E.put(Vec([4.55, 1.2, 0], [4.55, 0, 0], PINK_))
        ng = E.tag('g', (4.85, .6), PINK_, .32)
        w5 = E.put(VGroup(Text('4 times the length:', font_size=28, color=INK), Text('2 times the time', font_size=28, color=PINK2)).arrange(DOWN, buff=.14, aligned_edge=LEFT).move_to([3.3, -2.05, 0]))
        self.prove(f5, lambda: [ax5.p2c(E.back(parts[i][1][2].get_center()))[1] for i in (0, 1)], lambda: found, tol=.01)
        self.visit(E, Appear(roof5, parts[0][0], parts[1][0], run_time=1.5), time=3.6)
        self.play(Appear(a5, g5, ng, run_time=1.6))
        self.play(TextIn(small), TextIn(f5), Appear(root, run_time=1.6))
        self.play(Appear(parts[0][1], parts[1][1], run_time=1.4))
        self.play(TextIn(w5), run_time=1.3)
        self.wait(3.)
