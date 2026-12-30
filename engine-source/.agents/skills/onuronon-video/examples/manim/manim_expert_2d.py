import math
import sys
from pathlib import Path

import numpy as np
from manim import *

# the engine lies in the skill, wherever this scene is copied to
ENGINE_DIR = next(q for p in Path(__file__).resolve().parents for q in (p / "assets", p / ".agents/skills/onuronon-video/assets") if (q / "onuronon_manim.py").exists())
sys.path.insert(0, str(ENGINE_DIR))
import onuronon_manim as OM


class ExpertPhysics2DShowcase(OM.OnurononMathScene):
    def construct(self):
        P = OM.OnurononPalette

        # =====================================================================
        # BOARD 1 (x = 0.0): FOURIER EPICYCLES (FFT) + MATRIX EIGENVECTORS
        # =====================================================================
        z_t1 = OM.SafeZones.TITLE_16_9
        z_l1 = OM.SafeZones.LEFT_GRAPH_16_9
        z_r1 = OM.SafeZones.RIGHT_PANEL_16_9

        title1 = MathTex(
            r"\mathbb{F}\text{ourier }\mathbb{E}\text{picycles }\&\text{ }\mathbb{L}\text{inear }\mathbb{E}\text{igenvectors}",
            font_size=44,
            color=P.WHITE,
        )
        title1.set_color_by_gradient(P.WHITE, P.CYAN, P.GOLD)
        OM.place_in_zone(title1, z_t1, padding=0.10)

        card_l1 = OM.glass_card(z_l1, title_tex=r"\text{FFT FOURIER EPICYCLES}", border_color=P.CYAN)
        card_r1 = OM.glass_card(z_r1, title_tex=r"\text{INVARIANT EIGENVECTORS}", border_color=P.GOLD)

        # 5-fold scientific rosette contour sampled cleanly for exact FFT epicycles
        ts = np.linspace(0.0, TAU, 256, endpoint=False)
        radii = 1.38 + 0.42 * np.cos(5.0 * ts) + 0.14 * np.cos(10.0 * ts)
        contour = np.column_stack([radii * np.cos(ts), radii * np.sin(ts), np.zeros_like(ts)])

        epi_center = np.array([z_l1.cx, z_l1.cy - 0.12, 0.0])
        t_epi = ValueTracker(0.0)
        epi = OM.make_fourier_epicycles(
            contour,
            center=epi_center,
            t_tracker=t_epi,
            n_harmonics=12,
            scale_factor=0.95,
        )

        epi_eq = MathTex(r"z(t) = \sum_{k} c_k e^{2\pi i k t}", font_size=26, color=P.GOLD)
        epi_eq.move_to(np.array([z_l1.cx, z_l1.bottom + 0.46, 0.0]))

        # Linear algebra shear/stretch matrix strictly contained inside Right Card!
        M = np.array([[1.38, 0.38], [0.38, 1.38]])
        eig_panel = OM.make_eigen_matrix_panel(z_r1, M)
        mat_eq = MathTex(
            r"A = \begin{bmatrix} 1.38 & 0.38 \\ 0.38 & 1.38 \end{bmatrix},\;\; \lambda_1=1.76,\;\lambda_2=1.00",
            font_size=24,
            color=P.WHITE,
        )
        mat_eq.move_to(np.array([z_r1.cx, z_r1.bottom + 0.46, 0.0]))
        OM.clamp_to_bounds(mat_eq, (z_r1.left, z_r1.right, z_r1.bottom, z_r1.top), margin=0.18)

        self.play(
            Write(title1, run_time=0.85),
            FadeIn(card_l1, shift=UP * 0.22, run_time=0.75),
            FadeIn(card_r1, shift=UP * 0.22, run_time=0.75),
            rate_func=OM.ease_out_expo,
        )
        self.play(
            Create(eig_panel["transformable"], run_time=0.85),
            Write(epi_eq, run_time=0.75),
            Write(mat_eq, run_time=0.85),
        )
        self.add(epi["trace"], epi["epicycles"])

        # Drive live Fourier Epicycles (full closed contour) + Matrix Eigenvector transform simultaneously!
        self.play(
            t_epi.animate(run_time=3.8, rate_func=linear).set_value(1.0),
            ApplyMatrix(M, eig_panel["transformable"], about_point=eig_panel["origin"], run_time=2.4, rate_func=OM.ease_in_out_cubic),
        )
        self.play(Indicate(eig_panel["eigenvectors"], color=P.GOLD, scale_factor=1.08, run_time=0.6))

        self.audit_checkpoint(
            "BOARD_1_FOURIER_EIGEN",
            labels=[title1, epi_eq, mat_eq],
            watched=[title1, card_l1, card_r1, epi_eq, mat_eq],
        )
        self.wait(0.45)

        # =====================================================================
        # ONE-TAKE SPATIAL PAN -> BOARD 2 (x = +15.8): RAY OPTICS & DOUBLE-SLIT
        # =====================================================================
        DX = 15.8
        b2_center = np.array([DX, 0.0, 0.0])
        z_t2 = OM.SafeZones.TITLE_16_9.shifted(dx=DX)
        z_l2 = OM.SafeZones.LEFT_GRAPH_16_9.shifted(dx=DX)
        z_r2 = OM.SafeZones.RIGHT_PANEL_16_9.shifted(dx=DX)

        title2 = MathTex(
            r"\mathbb{R}\text{ay }\mathbb{O}\text{ptics }\&\text{ }\mathbb{W}\text{ave }\mathbb{I}\text{nterference}",
            font_size=44,
            color=P.WHITE,
        )
        title2.set_color_by_gradient(P.WHITE, P.GOLD, P.CYAN)
        OM.place_in_zone(title2, z_t2, padding=0.10)

        card_l2 = OM.glass_card(z_l2, title_tex=r"\text{BICONVEX LENS FOCUSING}", border_color=P.GOLD)
        card_r2 = OM.glass_card(z_r2, title_tex=r"\text{DOUBLE-SLIT DIFFRACTION}", border_color=P.CYAN)

        optics = OM.make_optics_lens_bench(z_l2, focal_length=1.95, n_rays=5, lens_height=2.95)
        opt_eq = MathTex(r"\frac{1}{f} = \frac{1}{d_o} + \frac{1}{d_i}", font_size=26, color=P.GOLD)
        opt_eq.move_to(np.array([z_l2.cx, z_l2.bottom + 0.46, 0.0]))

        wave_ph = ValueTracker(0.0)
        dslit = OM.make_double_slit_demo(z_r2, wave_ph, slit_sep=0.82)
        wave_eq = MathTex(r"I(\theta) = I_0 \cos^2(\beta)\,\mathrm{sinc}^2(\alpha)", font_size=24, color=P.CYAN)
        wave_eq.move_to(np.array([z_r2.cx, z_r2.bottom + 0.46, 0.0]))

        self.add(card_l2, card_r2, optics["axis"], optics["lens"], optics["focal_dot"], optics["focal_lbl"], dslit["barrier"], dslit["screen"])
        self.pan_to_board(b2_center, frame_width=14.222222, run_time=1.30, extra_anims=[Write(title2, run_time=0.95)])

        self.add(dslit["waves"])
        self.play(
            OM.draw_glow_curve(optics["incident_rays"], run_time=0.95, rate_func=linear),
            Write(opt_eq, run_time=0.75),
            Write(wave_eq, run_time=0.85),
            wave_ph.animate(run_time=0.95, rate_func=linear).set_value(0.8),
        )
        self.play(
            OM.draw_glow_curve(optics["refracted_rays"], run_time=1.15, rate_func=linear),
            OM.draw_glow_curve(dslit["intensity_curve"], run_time=1.25, rate_func=OM.ease_out_expo),
            wave_ph.animate(run_time=1.25, rate_func=linear).set_value(2.0),
        )
        self.play(
            Flash(optics["focal_point"], color=P.GOLD, line_length=0.26, flash_radius=0.14, run_time=0.55),
            wave_ph.animate(run_time=1.10, rate_func=linear).set_value(3.0),
        )

        self.audit_checkpoint(
            "BOARD_2_OPTICS_WAVES",
            labels=[title2, optics["focal_lbl"], opt_eq, wave_eq],
            watched=[title2, card_l2, card_r2, optics["focal_lbl"], opt_eq, wave_eq],
        )
        self.wait(0.65)
