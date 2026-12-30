import math
import sys
from pathlib import Path

import numpy as np
from manim import *

# the engine lies in the skill, wherever this scene is copied to
ENGINE_DIR = next(q for p in Path(__file__).resolve().parents for q in (p / "assets", p / ".agents/skills/onuronon-video/assets") if (q / "onuronon_manim.py").exists())
sys.path.insert(0, str(ENGINE_DIR))
import onuronon_manim as OM

# Explicitly opt-in to TRUE NATIVE 9:16 (1080x1920) vertical rendering!
OM.configure_vertical_9_16(fps=30)


class NativeVerticalCalculus916(OM.OnurononMathScene):
    def construct(self):
        P = OM.OnurononPalette
        cmap = {"x": P.CYAN, "f": P.GOLD}

        # Native vertical SafeZones (Top 12%, Bottom 22%, and Right-Edge Social Icons strictly clear!)
        z_title = OM.SafeZones.TITLE_9_16
        z_top = OM.SafeZones.TOP_GRAPH_9_16
        z_bot = OM.SafeZones.BOTTOM_EQ_9_16

        title = MathTex(
            r"\mathbb{E}\text{xact }\mathbb{T}\text{angents }\&\text{ }\mathbb{A}\text{symptotes}",
            font_size=44,
            color=P.WHITE,
        )
        title.set_color_by_gradient(P.WHITE, P.CYAN, P.GOLD)
        OM.place_in_zone(title, z_title, padding=0.10)

        top_card = OM.glass_card(z_top, title_tex=r"\text{FULL-WIDTH VERTICAL PLOT}", border_color=P.CYAN)
        bot_card = OM.glass_card(z_bot, title_tex=r"\text{UI-SAFE DERIVATION}", border_color=P.GOLD)

        plot_zone = OM.ZoneBox("V_PLOT", z_top.cx, z_top.cy - 0.22, z_top.width - 0.30, z_top.height - 0.68)
        axes, ax_extras = self.make_clean_axes(
            plot_zone,
            x_range=(-3.0, 5.0, 1.0),
            y_range=(-4.0, 4.0, 1.0),
            x_label_tex="x",
            y_label_tex="f(x)",
            padding=0.34,
        )

        def f_fn(x: float) -> float:
            return 1.0 / (x - 1.0) + 0.35 * x

        def df_fn(x: float) -> float:
            return -1.0 / ((x - 1.0) ** 2) + 0.35

        plot_res = OM.safe_plot(axes, f_fn, x_range=(-3.0, 5.0), color=P.CYAN, glow=True, draw_asymptotes=True, asymptote_color=P.CORAL)
        asymp_lbl = OM.halo_label(MathTex(r"x = 1", font_size=24, color=P.CORAL), bg_color=P.CARD_FILL, stroke_color=P.CORAL, stroke_width=1.0)
        asymp_lbl.move_to(axes.c2p(1.0, 3.25) + RIGHT * 0.65)

        stepper = OM.EquationStepper(z_bot, color_map=cmap, font_size=34, line_buff=0.34, top_offset=0.80)
        eq1 = stepper.make_step("f", "(", "x", ")", "=", r"\frac{1}{x - 1}", "+", "0.35", "x")
        eq2 = stepper.make_step("f'", "(", "x", ")", "=", r"-\frac{1}{(x - 1)^2}", "+", "0.35")
        eq3 = stepper.make_step("f'", "(", "2.2", ")", "=", r"-0.344")

        self.play(
            Write(title, run_time=0.85),
            FadeIn(top_card, shift=UP * 0.2, run_time=0.75),
            FadeIn(bot_card, shift=UP * 0.2, run_time=0.75),
            rate_func=OM.ease_out_expo,
        )
        self.play(Create(axes, run_time=0.75), FadeIn(ax_extras, run_time=0.65))
        self.play(
            Create(plot_res["asymptotes"], run_time=0.55),
            FadeIn(asymp_lbl, run_time=0.45),
            OM.draw_glow_curve(plot_res["branches"], run_time=1.25),
            Write(eq1, run_time=0.95),
        )

        x_tr = ValueTracker(1.75)
        plot_bounds = (plot_zone.left + 0.08, plot_zone.right - 0.08, plot_zone.bottom + 0.08, plot_zone.top - 0.08)

        def make_tangent():
            xv = x_tr.get_value()
            yv = f_fn(xv)
            slope = df_fn(xv)
            p1 = axes.c2p(xv, yv)
            v = axes.c2p(xv + 1.0, yv + slope) - p1
            u = v / max(1e-6, float(np.linalg.norm(v)))
            seg = OM.glow_curve(Line(p1 - u * 1.15, p1 + u * 1.15, color=P.GOLD), color=P.GOLD, core_width=2.8, glow_layers=2, max_glow_width=9.0)
            dot = Dot(p1, radius=0.09, color=P.GOLD, z_index=40)
            return VGroup(seg, dot)

        def make_lbl():
            xv = x_tr.get_value()
            yv = f_fn(xv)
            m = df_fn(xv)
            pill = OM.halo_label(MathTex(rf"x={xv:.1f},\;m={m:.2f}", font_size=22, color=P.GOLD), bg_color=P.CARD_FILL, stroke_color=P.GOLD, stroke_width=1.0)
            OM.smart_curve_label(pill, axes.c2p(xv, yv), avoid_points=plot_res["screen_points"], avoid_mobjects=[asymp_lbl], avoid_x_lines=plot_res["asymptote_screen_xs"], bounds=plot_bounds, buff=0.22, prefer_dir=DR)
            return pill

        tan_mob = always_redraw(make_tangent)
        lbl_mob = always_redraw(make_lbl)
        self.play(FadeIn(tan_mob, lbl_mob, run_time=0.45))
        self.play(
            x_tr.animate.set_value(2.20),
            Write(eq2, run_time=1.05),
            run_time=1.35,
            rate_func=OM.ease_in_out_cubic,
        )
        eq3_glow = OM.glow_frame(eq3, color=P.GOLD, buff=0.13, n_rings=3)
        self.play(
            Write(eq3, run_time=0.80),
            Flash(axes.c2p(2.20, f_fn(2.20)), color=P.GOLD, line_length=0.22, flash_radius=0.16, run_time=0.55),
        )
        self.play(Create(eq3_glow, run_time=0.45))

        # Automated 9:16 Social-UI Dead-Zone + Cutoff + Overlap Oracle!
        self.audit_checkpoint(
            "NATIVE_9_16_FULL",
            labels=[title, asymp_lbl, lbl_mob, eq1, eq2, eq3],
            watched=[title, top_card, bot_card, asymp_lbl, lbl_mob, eq1, eq2, eq3, eq3_glow],
        )
        self.wait(0.85)
