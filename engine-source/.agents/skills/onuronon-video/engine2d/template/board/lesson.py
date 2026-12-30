from onuronon_maths import *


class Lesson(Scene):
    """A stone falls: how far after t seconds? The formula first, then its curve, drawn by one point that runs along it."""

    def construct(self):
        self.law = MathTex('d', '=', r'\tfrac{1}{2}', 'g', 't^2', font_size=96, color=CHALK).move_to([-4.6, 2.75, 0])
        self.time2 = self.law[4]
        self.play(Write(self.law), run_time=2.4)
        self.play(self.time2.animate.set_color(YELLOW_CHALK), self.law[0].animate.set_color(BLUE_CHALK), run_time=.6)
        self.wait(2)
        g = Graph(x=(0, 3.6, 1), y=(0, 50, 10), size=(6.9, 5.6), at=(2.35, -.35), names=(r't\ (\mathrm{s})', r'd\ (\mathrm{m})'), color=CHALK, colors=(YELLOW_CHALK, BLUE_CHALK), font=42, name=46)
        self.graph = g
        self.play(Create(g), run_time=1.8)
        t = ValueTracker(.001); f = lambda x: 9.81 / 2 * x * x; now = lambda: g.c2p(t.get_value(), f(t.get_value()))
        self.curve = always_redraw(lambda: g.plot(f, x_range=(0, t.get_value()), color=BLUE_CHALK, stroke_width=7.5))
        self.across = always_redraw(lambda: helper(g.c2p(0, f(t.get_value())), now(), color=BLUE_CHALK, width=2.6))
        self.down = always_redraw(lambda: helper(g.c2p(t.get_value(), 0), now(), color=YELLOW_CHALK, width=2.6))
        self.point = always_redraw(lambda: Dot(now(), radius=.13, color=YELLOW_CHALK))
        self.play(FadeIn(self.point, scale=.3), run_time=.4); self.add(self.across, self.down, self.curve, self.point)
        cue(self, 'grow'); self.play(t.animate.set_value(3), run_time=3.4, rate_func=smooth)
        self.wait(2.4)
