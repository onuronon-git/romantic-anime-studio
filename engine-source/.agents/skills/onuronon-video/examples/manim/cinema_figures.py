"""The flat figures of the engine onuronon_manim (train, human, gears, spring) standing in deep space of the cinema engine. Nothing of them is new or changed:
they are made as always and shown with L.live(lambda: stacked(figure.copy())).
python .agents/skills/onuronon-video/assets/onuronon_cinema/film.py THIS_FILE --draft"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(next(q for p in Path(__file__).resolve().parents for q in (p / 'assets', p / '.agents/skills/onuronon-video/assets') if (q / 'onuronon_cinema').exists())))
from onuronon_cinema import *
import onuronon_manim as OM

GOLD_, PALE, INK, PINK_ = '#FFC53D', '#8FB4D9', '#EAF2FF', '#FF5E8A'


class Figures(LayerScene):
    def construct(self):
        self.floor(z=0, grid=2, mirror=0, line='#1B3A63')
        now = lambda: self.now

        # ---- 1. a train that rolls without slipping, a human who walks beside it
        A = self.layer()
        y0 = -1.1                                                                  # the rail
        train = OM.make_train_rig(scale_factor=1.05)
        g, rod, r = train['group'], train['drive_rod'], train['wheel_radius']
        g.shift([-4.6 - g.get_left()[0], y0 - train['wheels'][0].get_bottom()[1], 0])
        x = ValueTracker(0)
        OM.attach_no_slip_rolling(g, train['wheels'], x, wheel_radii=[r] * len(train['wheels']))
        way = lambda: .55 * max(now() - 2.5, 0)

        def rolling():
            x.set_value(way())
            g.update(), rod.update()
            return stacked(VGroup(g.copy(), rod.copy()))

        def walker():
            h = OM.VectorHumanRig(height=1.5, facing=1, body_color=INK, accent_color='#7CE38B', joint_color=GOLD_)
            h.move_ground_to(np.array([-3.6 + .42 * now(), -2.35, 0]))
            h.set_walk_phase(.42 * now() / .95 * TAU, stride_deg=24., arm_deg=20.)
            return stacked(h)
        road = A.put(VGroup(Line([-4.8, y0, 0], [4.8, y0, 0], color=PALE, stroke_width=4), Line([-4.8, -2.35, 0], [4.8, -2.35, 0], color=PALE, stroke_width=PEN['axis'])))
        moving, human = A.live(rolling), A.live(walker, lift=.06)
        word = A.put(Text('rolling without slipping', font_size=34, color=INK).move_to([0, 1.7, 0]))
        first = g.get_left()[0]
        self.prove(moving, lambda: g.get_left()[0] - first, way, what='the train has gone as far as its wheels have turned')
        self.visit(A)
        self.play(Appear(road, moving, human, run_time=1.8), TextIn(word))
        self.wait(4.2)

        # ---- 2. gears and a spring
        B = self.layer()
        g1 = OM.make_gear(n_teeth=18, module=.15).move_to([-3.2, .9, 0])
        g2 = OM.place_meshing_gear(g1, 12)
        turn = ValueTracker(0)
        OM.link_meshing_gears([g1, g2], turn)

        def gears():
            turn.set_value(.8 * now())
            g1.update()
            return stacked(VGroup(g1.copy(), g2.copy()))
        spring = OM.SpringMassRig(anchor_point=np.array([-4.2, -1.7, 0]), eq_length=2.9, x0=1.1, mu=.12)
        pair = B.live(gears)
        swing = B.live(lambda: stacked(spring.set_time(now()).copy()))
        words = B.put(VGroup(Text('18 teeth drive 12', font_size=32, color=INK).move_to([2.5, .9, 0]), Text('spring and mass', font_size=32, color=INK).move_to([2.9, -1.7, 0])))
        self.visit(B, Appear(pair, swing, run_time=1.6))
        self.play(TextIn(words[0]), TextIn(words[1]), run_time=1.2)
        self.wait(4.)
