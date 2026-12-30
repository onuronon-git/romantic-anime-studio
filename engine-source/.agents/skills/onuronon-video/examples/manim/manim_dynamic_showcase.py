import math
import sys
from pathlib import Path

import numpy as np
from manim import *

# Load Onuronon Manim Dynamic Cinema Engine v1.0
# the engine lies in the skill, wherever this scene is copied to
ENGINE_DIR = next(q for p in Path(__file__).resolve().parents for q in (p / "assets", p / ".agents/skills/onuronon-video/assets") if (q / "onuronon_manim.py").exists())
sys.path.insert(0, str(ENGINE_DIR))
import onuronon_manim as OM


class DynamicMathShowcase(OM.OnurononMathScene):
    def construct(self):
        P = OM.OnurononPalette
        # Semantic variable color palette shared across all equations & plots
        cmap = {
            "x": P.CYAN,
            "f": P.GOLD,
            r"\theta": P.GOLD,
            r"\omega": P.CYAN,
            r"\gamma": P.CORAL,
        }

        # =====================================================================
        # BOARD 1 (x = 0.0): ASYMPTOTE-SAFE CALCULUS + AUTO-FRAMED ZOOM + LATEX
        # =====================================================================
        z_title1 = OM.SafeZones.TITLE_16_9
        z_left1 = OM.SafeZones.LEFT_GRAPH_16_9
        z_right1 = OM.SafeZones.RIGHT_PANEL_16_9

        title1 = MathTex(
            r"\mathbb{D}\text{ynamic }\mathbb{C}\text{alculus}\;:\;\text{Asymptotes }\&\text{ Exact Tangents}",
            font_size=44,
            color=P.WHITE,
        )
        title1.set_color_by_gradient(P.WHITE, P.CYAN, P.GOLD)
        OM.place_in_zone(title1, z_title1, padding=0.10)

        left_card1 = OM.glass_card(z_left1, title_tex=r"\text{ASYMPTOTE-SAFE GLOW PLOT}", border_color=P.CYAN)
        right_card1 = OM.glass_card(z_right1, title_tex=r"\text{ALIGNED DERIVATION}", border_color=P.GOLD)

        # Clean LaTeX axes strictly fitted inside left card (below card header!)
        plot_zone1 = OM.ZoneBox("PLOT_1", z_left1.cx, z_left1.cy - 0.22, z_left1.width - 0.30, z_left1.height - 0.72)
        axes1, ax1_extras = self.make_clean_axes(
            plot_zone1,
            x_range=(-3.0, 5.0, 1.0),
            y_range=(-4.0, 4.0, 1.0),
            x_label_tex="x",
            y_label_tex="f(x)",
            padding=0.35,
        )

        # Function with vertical pole at x = 1.0
        def f_func(x: float) -> float:
            return 1.0 / (x - 1.0) + 0.35 * x

        def df_func(x: float) -> float:
            return -1.0 / ((x - 1.0) ** 2) + 0.35

        plot_res = OM.safe_plot(
            axes1,
            f_func,
            x_range=(-3.0, 5.0),
            color=P.CYAN,
            glow=True,
            draw_asymptotes=True,
            asymptote_color=P.CORAL,
        )
        asymp_lbl = OM.halo_label(
            MathTex(r"x = 1", font_size=24, color=P.CORAL),
            bg_color=P.CARD_FILL,
            stroke_color=P.CORAL,
            stroke_width=1.0,
        )
        asymp_lbl.move_to(axes1.c2p(1.0, 3.35) + RIGHT * 0.62)

        # Intro animation (dynamic staggered arrival — zero flat cut!)
        self.play(
            Write(title1, run_time=0.95),
            FadeIn(left_card1, shift=UP * 0.25, run_time=0.8),
            FadeIn(right_card1, shift=UP * 0.25, run_time=0.8),
            rate_func=OM.ease_out_expo,
        )
        self.play(
            Create(axes1, run_time=0.85),
            FadeIn(ax1_extras, run_time=0.75),
        )
        self.play(
            Create(plot_res["asymptotes"], run_time=0.65),
            FadeIn(asymp_lbl, scale=0.85, run_time=0.55),
            OM.draw_glow_curve(plot_res["branches"], run_time=1.35, rate_func=OM.ease_in_out_cubic),
        )

        # Aligned multi-step LaTeX EquationStepper strictly inside right card
        stepper = OM.EquationStepper(z_right1, color_map=cmap, font_size=34, line_buff=0.42, top_offset=0.92)
        eq1 = stepper.make_step("f", "(", "x", ")", "=", r"\frac{1}{x - 1}", "+", "0.35", "x")
        eq2 = stepper.make_step("f'", "(", "x", ")", "=", r"-\frac{1}{(x - 1)^2}", "+", "0.35")
        eq3 = stepper.make_step("f'", "(", "2.2", ")", "=", r"-0.344")

        self.play(Write(eq1, run_time=0.95))

        # Live moving point + exact secant-to-tangent slope + curve-aware smart_curve_label!
        x_tr = ValueTracker(1.75)
        dx_tr = ValueTracker(1.15)
        plot_bounds = (plot_zone1.left + 0.08, plot_zone1.right - 0.08, plot_zone1.bottom + 0.08, plot_zone1.top - 0.08)

        def make_tangent_group():
            xv = x_tr.get_value()
            dx = dx_tr.get_value()
            yv = f_func(xv)
            p1 = axes1.c2p(xv, yv)
            if dx > 0.04:
                x2 = min(4.85, xv + dx)
                y2 = f_func(x2)
                p2 = axes1.c2p(x2, y2)
                slope = (y2 - yv) / max(1e-5, x2 - xv)
                col = P.AMBER
            else:
                slope = df_func(xv)
                col = P.GOLD

            # Build clipped line segment of fixed clean screen length around p1
            v_dir = axes1.c2p(xv + 1.0, yv + slope) - p1
            vn = float(np.linalg.norm(v_dir))
            u_dir = v_dir / max(1e-6, vn)
            seg = Line(p1 - u_dir * 1.15, p1 + u_dir * 1.15, color=col, stroke_width=3.2)
            glow_seg = OM.glow_curve(seg, color=col, core_width=2.8, glow_layers=2, max_glow_width=9.5)

            dot1 = Dot(p1, radius=0.085, color=P.GOLD, z_index=40)
            dot_ring = Circle(radius=0.15, color=P.GOLD, stroke_width=1.8, stroke_opacity=0.65).move_to(p1)
            grp = VGroup(glow_seg, dot_ring, dot1)
            if dx > 0.04:
                dot2 = Dot(axes1.c2p(min(4.85, xv + dx), f_func(min(4.85, xv + dx))), radius=0.065, color=P.AMBER, z_index=39)
                grp.add(dot2)
            return grp

        def make_smart_pt_label():
            xv = x_tr.get_value()
            yv = f_func(xv)
            dx = dx_tr.get_value()
            m_val = (f_func(min(4.85, xv + dx)) - yv) / max(1e-5, min(4.85, xv + dx) - xv) if dx > 0.04 else df_func(xv)
            txt = MathTex(rf"x={xv:.1f},\; m={m_val:.2f}", font_size=22, color=P.GOLD)
            pill = OM.halo_label(txt, bg_color=P.CARD_FILL, stroke_color=P.GOLD, stroke_width=1.1, buff=0.08)
            OM.smart_curve_label(
                pill,
                axes1.c2p(xv, yv),
                avoid_points=plot_res["screen_points"],
                avoid_mobjects=[asymp_lbl],
                avoid_x_lines=plot_res["asymptote_screen_xs"],
                bounds=plot_bounds,
                buff=0.22,
                prefer_dir=UR,
            )
            return pill

        tangent_mob = always_redraw(make_tangent_group)
        pt_label_mob = always_redraw(make_smart_pt_label)
        self.play(FadeIn(tangent_mob, run_time=0.55), FadeIn(pt_label_mob, run_time=0.55))

        # Glide along the curve while deriving f'(x) simultaneously!
        self.play(
            x_tr.animate.set_value(2.20),
            Write(eq2, run_time=1.15),
            run_time=1.25,
            rate_func=OM.ease_in_out_cubic,
        )

        # Auto-framed MovingCameraScene zoom into local tangency zone (guaranteed zero cutoff!)
        zoom_box = Rectangle(width=4.0, height=2.6).move_to(axes1.c2p(2.45, f_func(2.20) + 0.10))
        self.camera.frame.save_state()
        self.focus_on(zoom_box, padding=0.14, run_time=1.10)

        # Secant -> exact tangent limit dx: 1.15 -> 0.005 with Flash emphasis!
        self.play(dx_tr.animate.set_value(0.005), run_time=1.25, rate_func=OM.ease_in_out_cubic)
        self.play(Flash(axes1.c2p(2.20, f_func(2.20)), color=P.GOLD, line_length=0.22, flash_radius=0.18), run_time=0.45)

        # Pull back smoothly to full Board 1 & reveal exact numerical slope with glowing focus frame
        eq3_glow = OM.glow_frame(eq3, color=P.GOLD, buff=0.14, n_rings=3)
        self.play(
            Restore(self.camera.frame, run_time=1.05, rate_func=OM.ease_in_out_cubic),
            Write(eq3, run_time=0.85),
        )
        self.play(Create(eq3_glow, run_time=0.55))

        # Run Automated Geometry Oracle on Board 1!
        self.audit_checkpoint(
            "BOARD_1_CALCULUS",
            labels=[title1, asymp_lbl, pt_label_mob, eq1, eq2, eq3],
            watched=[title1, left_card1, right_card1, asymp_lbl, pt_label_mob, eq1, eq2, eq3, eq3_glow],
        )
        self.wait(0.65)

        # =====================================================================
        # SEAMLESS ONE-TAKE SPATIAL PAN -> BOARD 2 (x = +15.8): SCIPY PHASE SPACE
        # =====================================================================
        DX = 15.8
        b2_center = np.array([DX, 0.0, 0.0])
        z_title2 = OM.SafeZones.TITLE_16_9.shifted(dx=DX)
        z_left2 = OM.SafeZones.LEFT_GRAPH_16_9.shifted(dx=DX)
        z_right2 = OM.SafeZones.RIGHT_PANEL_16_9.shifted(dx=DX)

        title2 = MathTex(
            r"\mathbb{N}\text{onlinear }\mathbb{P}\text{hase }\mathbb{P}\text{ortrait}\;:\;\text{Damped Pendulum (SciPy RK45)}",
            font_size=42,
            color=P.WHITE,
        )
        title2.set_color_by_gradient(P.WHITE, P.GOLD, P.CYAN)
        OM.place_in_zone(title2, z_title2, padding=0.10)

        left_card2 = OM.glass_card(z_left2, title_tex=r"\text{VECTOR FIELD }\&\text{ RK45 SPIRAL}", border_color=P.CYAN)
        right_card2 = OM.glass_card(z_right2, title_tex=r"\text{DYNAMICAL SYSTEM}", border_color=P.GOLD)

        plot_zone2 = OM.ZoneBox("PLOT_2", z_left2.cx, z_left2.cy - 0.22, z_left2.width - 0.30, z_left2.height - 0.72)
        axes2, ax2_extras = self.make_clean_axes(
            plot_zone2,
            x_range=(-3.2, 3.2, 1.0),
            y_range=(-3.0, 3.0, 1.0),
            x_label_tex=r"\theta",
            y_label_tex=r"\omega",
            padding=0.35,
        )

        gamma = 0.26
        omega0_sq = 2.25

        def pend_field(th: float, om: float):
            return (om, -gamma * om - omega0_sq * math.sin(th))

        vfield = OM.create_phase_vector_field(axes2, pend_field, nx=11, ny=7, max_len=0.40)
        ode_curve, ode_pts = OM.plot_ode_trajectory(
            axes2,
            lambda t, y: [y[1], -gamma * y[1] - omega0_sq * math.sin(y[0])],
            y0=[2.65, 0.35],
            t_span=(0.0, 16.0),
            n_points=360,
            color=P.GOLD,
            glow=True,
            core_width=3.2,
        )

        # Pre-stage Board 2 cards & axes cleanly off-screen right, then glide one-take camera across!
        self.add(left_card2, right_card2, axes2, ax2_extras)
        self.pan_to_board(b2_center, frame_width=14.222222, run_time=1.35, extra_anims=[Write(title2, run_time=1.0)])

        # Build aligned ODE system + live Hamiltonian energy readout strictly inside right card
        stepper2 = OM.EquationStepper(z_right2, color_map=cmap, font_size=33, line_buff=0.38, top_offset=0.92)
        ode_eq1 = stepper2.make_step(r"\dot{\theta}", "=", r"\omega")
        ode_eq2 = stepper2.make_step(r"\dot{\omega}", "=", r"-0.26", r"\omega", "-", "2.25", r"\sin(", r"\theta", ")")

        # Live energy badge below ODE equations
        prog = ValueTracker(0.0)
        # Precompute exact SciPy mechanical energy E = 0.5*omega^2 + omega0_sq*(1 - cos(theta)) along trajectory
        from scipy.integrate import solve_ivp
        t_eval = np.linspace(0.0, 16.0, 360)
        sol = solve_ivp(
            lambda t, y: [y[1], -gamma * y[1] - omega0_sq * math.sin(y[0])],
            (0.0, 16.0),
            [2.65, 0.35],
            t_eval=t_eval,
            method="RK45",
            rtol=1e-7,
            atol=1e-9,
        )
        th_arr, om_arr = sol.y[0], sol.y[1]
        en_arr = 0.5 * (om_arr ** 2) + omega0_sq * (1.0 - np.cos(th_arr))

        # Fast zero-LaTeX-recompile live energy readout badge (DecimalNumber + static MathTex!)
        def get_energy() -> float:
            idx = int(np.clip(round(prog.get_value() * (len(en_arr) - 1)), 0, len(en_arr) - 1))
            return float(en_arr[idx])

        energy_mob = OM.live_readout_badge(
            prefix_tex=r"E(t) =",
            value_getter=get_energy,
            suffix_tex=r"\text{J}",
            num_decimal_places=2,
            font_size=34,
            color=P.MINT,
            bg_color=P.BG_DEEP,
            stroke_color=P.MINT,
        )
        energy_mob.move_to(np.array([z_right2.cx, ode_eq2.get_bottom()[1] - 0.85, 0.0]))

        core_spiral = ode_curve[-1]

        def make_state_dot():
            p = core_spiral.point_from_proportion(float(np.clip(prog.get_value(), 0.0, 1.0)))
            d = Dot(p, radius=0.09, color=P.GOLD, z_index=45)
            halo = Circle(radius=0.18, color=P.GOLD, stroke_width=2.0, stroke_opacity=0.65, z_index=44).move_to(p)
            return VGroup(halo, d)

        state_dot = always_redraw(make_state_dot)

        self.play(
            LaggedStart(*[FadeIn(a, scale=0.7) for a in vfield], lag_ratio=0.012, run_time=1.0),
            Write(ode_eq1, run_time=0.8),
            Write(ode_eq2, run_time=1.0),
        )
        self.add(energy_mob, state_dot)

        # Trace glowing RK45 phase spiral (all glow layers + bright gold core simultaneously!) while E(t) decays live!
        self.play(
            OM.draw_glow_curve(ode_curve, run_time=3.2, rate_func=linear),
            prog.animate(run_time=3.2, rate_func=linear).set_value(1.0),
        )

        # Equilibrium attractor lock badge + Flash emphasis!
        eq_pt = axes2.c2p(0.0, 0.0)
        attractor_lbl = OM.halo_label(
            MathTex(r"\text{Stable Attractor }(0,0)", font_size=22, color=P.MINT),
            bg_color=P.CARD_FILL,
            stroke_color=P.MINT,
            stroke_width=1.1,
        )
        OM.smart_curve_label(
            attractor_lbl,
            eq_pt,
            avoid_points=ode_pts[::4],
            bounds=(plot_zone2.left + 0.08, plot_zone2.right - 0.08, plot_zone2.bottom + 0.08, plot_zone2.top - 0.08),
            buff=0.28,
            prefer_dir=DL,
        )
        self.play(
            Flash(eq_pt, color=P.MINT, line_length=0.26, flash_radius=0.16, run_time=0.55),
            FadeIn(attractor_lbl, scale=0.88, run_time=0.55),
        )

        # Run Automated Geometry Oracle on Board 2!
        self.audit_checkpoint(
            "BOARD_2_PHASE_PORTRAIT",
            labels=[title2, ode_eq1, ode_eq2, energy_mob, attractor_lbl],
            watched=[title2, left_card2, right_card2, ode_eq1, ode_eq2, energy_mob, attractor_lbl],
        )

        # Final summary assertion printed to console
        all_ok = all(r["pass"] for r in self.audit_log)
        print(f"[MANIM ENGINE SUMMARY] checkpoints={len(self.audit_log)} all_passed={all_ok}")
        self.wait(1.0)
