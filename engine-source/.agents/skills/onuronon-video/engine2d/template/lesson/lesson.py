from onuronon_maths import *


class Paper(Scene):
    """What the hand writes on the sheet."""

    def construct(self):
        self.speed = MathTex('v', '=', 'g', 't', font_size=230, color=CHALK)
        self.play(Write(self.speed), run_time=4)
        self.wait(1)


class Board(Scene):
    """Speed grows evenly, so the distance is the area of a triangle under the line."""

    def construct(self):
        self.speed = MathTex('v', '=', 'g', 't', font_size=110, color=CHALK).move_to([-4.9, 2.35, 0])
        v, eq, g, t = self.speed
        self.play(Write(self.speed), run_time=4.6)
        self.wait(1.6)
        ax = Graph(x=(0, 3.5, 1), y=(0, 35, 10), size=(6.6, 5.4), at=(2.7, -.35), names=(r't\ (\mathrm{s})', r'v\ (\mathrm{m/s})'), color=CHALK, colors=(YELLOW_CHALK, BLUE_CHALK), font=48, name=50)
        cue(self, 'graph')
        self.play(v.animate.set_color(BLUE_CHALK), t.animate.set_color(YELLOW_CHALK), Create(ax), run_time=1.8)
        T = ValueTracker(.001); G = 9.81
        P = lambda x, y: ax.c2p(x, y)
        self.line = always_redraw(lambda: Line(P(0, 0), P(T.get_value(), G * T.get_value()), color=BLUE_CHALK, stroke_width=7.5))
        self.area = always_redraw(lambda: Polygon(P(0, 0), P(T.get_value(), 0), P(T.get_value(), G * T.get_value()), stroke_width=0, fill_color=GREEN_CHALK, fill_opacity=.45))
        self.point = always_redraw(lambda: Dot(P(T.get_value(), G * T.get_value()), radius=.12, color=YELLOW_CHALK))
        self.play(FadeIn(self.point, scale=.3), run_time=.4)
        self.add(self.area, self.line, self.point)
        cue(self, 'grow')
        self.play(T.animate.set_value(3), run_time=3, rate_func=smooth)
        a, b, c = P(0, 0), P(3, 0), P(3, 3 * G)
        base = VGroup(DoubleArrow(a, b, buff=0, color=YELLOW_CHALK, stroke_width=4, tip_length=.2).shift(UP * .28), MathTex('t', color=YELLOW_CHALK, font_size=50).move_to((a + b) / 2 + UP * .62))
        high = VGroup(DoubleArrow(b, c, buff=0, color=BLUE_CHALK, stroke_width=4, tip_length=.2).shift(RIGHT * .28), MathTex('g', 't', color=BLUE_CHALK, font_size=50).move_to((b + c) / 2 + RIGHT * .82))
        self.play(LaggedStart(Create(base), Create(high), lag_ratio=.5), run_time=1.8)
        self.wait(.4)
        # the area of the triangle: half of base times height, written with the same letters
        first = MathTex('d', '=', r'\tfrac{1}{2}', r'\cdot', 't', r'\cdot', 'g', 't', font_size=84, color=CHALK).move_to([-4.6, .3, 0])
        first[0].set_color(GREEN_CHALK); first[4].set_color(YELLOW_CHALK); first[6].set_color(BLUE_CHALK); first[7].set_color(BLUE_CHALK)
        cue(self, 'triangle')
        self.play(Write(first[:4]), Write(first[5]), TransformFromCopy(base[1][0], first[4]), TransformFromCopy(high[1][0], first[6]), TransformFromCopy(high[1][1], first[7]), run_time=2)
        self.wait(.8)
        self.law = MathTex('d', '=', r'\tfrac{1}{2}', 'g', 't^2', font_size=104, color=CHALK).move_to([-4.6, .3, 0])
        self.law[0].set_color(GREEN_CHALK); self.law[3].set_color(BLUE_CHALK); self.law[4].set_color(YELLOW_CHALK)
        cue(self, 'law')
        self.play(ReplacementTransform(first[0], self.law[0]), ReplacementTransform(first[1], self.law[1]), ReplacementTransform(first[2], self.law[2]), ReplacementTransform(first[6], self.law[3]),
                  ReplacementTransform(VGroup(first[4], first[7]), self.law[4], path_arc=-2.9), FadeOut(first[3], first[5]), run_time=1.6)
        self.wait(2)


class Air(Scene):
    """What she has in mind: three seconds put into the law."""

    def construct(self):
        a = MathTex('t', '=', r'3\,\mathrm{s}', font_size=150, color=YELLOW_CHALK).move_to([0, 1.6, 0])
        self.play(FadeIn(a, shift=UP * .4), run_time=.8)
        self.result = MathTex('d', r'\approx', r'44\,\mathrm{m}', font_size=190, color=GREEN_CHALK).move_to([0, -1, 0])
        self.play(Write(self.result), run_time=1.6)
        self.wait(2)
