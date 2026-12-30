import sys
from pathlib import Path

ASSETS_DIR = next(q for p in Path(__file__).resolve().parents for q in (p / "assets", p / ".agents/skills/onuronon-video/assets") if (q / "onuronon_manim.py").exists())
if str(ASSETS_DIR) not in sys.path:
    sys.path.insert(0, str(ASSETS_DIR))

from manim import *
import numpy as np
import onuronon_manim as OM


class ManimV13AISpringPhasorShowcase(OM.OnurononMathScene):
    """One-Take 3-Board Showcase of Onuronon Manim Engine v1.3 (AI + Spring-Mass + Complex Phasor)."""

    def construct(self):
        # ======================================================================
        # BOARD 1 (x = 0): AI NEURAL NETWORK + TRANSFORMER SELF-ATTENTION + SOFTMAX
        # ======================================================================
        b1 = ORIGIN
        t1 = MathTex(r"\mathbb{T}\text{ransformers \& }\mathbb{N}\text{eural }\mathbb{N}\text{etworks}", font_size=40)
        t1.set_color_by_gradient(OM.OnurononPalette.WHITE, OM.OnurononPalette.CYAN, OM.OnurononPalette.GOLD)
        OM.place_in_zone(t1, OM.SafeZones.TITLE_16_9.shifted(b1), padding=0.10)

        net = OM.make_neural_network(
            layer_sizes=(3, 5, 4, 2),
            zone=OM.SafeZones.LEFT_GRAPH_16_9,
            layer_labels=("Input", "Hidden 1", "Hidden 2", "Out"),
            seed=11,
        )
        attn = OM.make_attention_diagram(
            tokens=("The", "apple", "fell", "down"),
            target_index=2,
            weights=(0.12, 0.56, 0.22, 0.10),
            zone=OM.ZoneBox("ATTN_TOP", 3.45, 1.35, 5.95, 2.35),
        )
        temp_tr = ValueTracker(1.80)
        softmax_panel = OM.make_softmax_bars(
            labels=("gravity", "orbit", "apple", "light"),
            logits=(2.4, 1.5, 0.9, 0.2),
            temp_tracker=temp_tr,
            zone=OM.ZoneBox("SOFTMAX_BOT", 3.45, -1.65, 5.95, 3.10),
        )

        self.play(Write(t1), FadeIn(net["group"], shift=UP * 0.18), FadeIn(attn["group"]), FadeIn(softmax_panel), run_time=1.0)
        OM.animate_forward_pass(self, net, stage_run_time=0.55)
        OM.animate_context_flow(self, attn, run_time=1.0)
        self.play(temp_tr.animate.set_value(0.28), run_time=1.35, rate_func=smooth)
        self.audit_checkpoint("board1_ai", watched=[t1, net["group"], attn["group"], softmax_panel])
        self.wait(0.45)

        # ======================================================================
        # BOARD 2 (x = 16): ANALYTICAL SPRING-MASS OSCILLATOR + LIVE x(t) TRACE
        # ======================================================================
        b2 = RIGHT * 16.0
        t2 = MathTex(r"\mathbb{D}\text{amped }\mathbb{H}\text{armonic }\mathbb{O}\text{scillator}", font_size=40)
        t2.set_color_by_gradient(OM.OnurononPalette.WHITE, OM.OnurononPalette.CYAN, OM.OnurononPalette.GOLD)
        OM.place_in_zone(t2, OM.SafeZones.TITLE_16_9.shifted(b2), padding=0.10)

        spring_t = ValueTracker(0.0)
        rig = OM.SpringMassRig(
            anchor_point=b2 + LEFT * 6.0 + UP * 0.2,
            eq_length=2.3,
            x0=1.25,
            k=8.5,
            mu=0.45,
            n_coils=9,
            mass_size=0.78,
        )
        rig.add_updater(lambda m: m.set_time(spring_t.get_value()))

        eq_ode = MathTex(r"m\ddot{x} + \mu\dot{x} + kx = 0", font_size=30, color=OM.OnurononPalette.GOLD)
        OM.place_in_zone(eq_ode, OM.ZoneBox("ODE_EQ", 12.6, -1.9, 5.4, 1.1), padding=0.10)

        s_axes = Axes(
            x_range=[0, 6.0, 1.0],
            y_range=[-1.5, 1.5, 0.75],
            x_length=5.6,
            y_length=3.4,
            tips=True,
            axis_config={"color": OM.OnurononPalette.SLATE, "stroke_width": 1.6, "include_numbers": False},
        )
        s_t_lbl = MathTex("t", font_size=24).next_to(s_axes.x_axis.get_end(), RIGHT, buff=0.10)
        s_x_lbl = MathTex("x(t)", font_size=24, color=OM.OnurononPalette.CYAN).next_to(s_axes.y_axis.get_end(), UP, buff=0.10)
        s_axes_g = VGroup(s_axes, s_t_lbl, s_x_lbl)
        OM.place_in_zone(s_axes_g, OM.SafeZones.RIGHT_PANEL_16_9.shifted(b2), padding=0.14)

        trace_dot = always_redraw(lambda: Dot(
            s_axes.c2p(spring_t.get_value(), rig.eval_state(spring_t.get_value())[0]),
            radius=0.065,
            color=OM.OnurononPalette.GOLD,
            z_index=30,
        ))
        x_trace = OM.safe_traced_path(
            lambda: s_axes.c2p(spring_t.get_value(), rig.eval_state(spring_t.get_value())[0]),
            color=OM.OnurononPalette.CYAN,
            stroke_width=3.0,
        )

        self.add(t2, rig, eq_ode, s_axes_g)
        self.pan_to_board(b2, run_time=0.95)
        self.add(x_trace, trace_dot)
        self.play(spring_t.animate.set_value(5.6), run_time=3.0, rate_func=linear)
        self.audit_checkpoint("board2_spring", watched=[t2, rig, eq_ode, s_axes_g])
        self.wait(0.35)

        # ======================================================================
        # BOARD 3 (x = 32): 3B1B COMPLEX EXPONENTIAL PHASOR e^{(sigma + i*omega)t}
        # ======================================================================
        b3 = RIGHT * 32.0
        t3 = MathTex(r"\mathbb{C}\text{omplex }\mathbb{E}\text{xponential }\mathbb{P}\text{hasor: } e^{(\sigma + i\omega)t}", font_size=38)
        t3.set_color_by_gradient(OM.OnurononPalette.WHITE, OM.OnurononPalette.CYAN, OM.OnurononPalette.GOLD)
        OM.place_in_zone(t3, OM.SafeZones.TITLE_16_9.shifted(b3), padding=0.10)

        p_t = ValueTracker(0.0)
        phasor = OM.make_rotating_phasor_panel(
            t_tracker=p_t,
            omega=2.3,
            sigma=-0.16,
            t_max=6.2,
            zone=OM.SafeZones.CENTER_HERO_16_9.shifted(b3),
        )

        self.add(t3, phasor["static"])
        self.pan_to_board(b3, run_time=0.95)
        self.add(phasor["dynamic"])
        self.play(p_t.animate.set_value(5.8), run_time=3.1, rate_func=linear)
        self.audit_checkpoint("board3_phasor", watched=[t3, phasor["static"]])
        self.wait(0.45)


class ManimV13BlochSphereShowcase(OM.Onuronon3DScene):
    """3D Quantum Bloch Sphere Showcase (Ported natively to Manim CE 0.22.1)."""

    def construct(self):
        self.set_camera_orientation(phi=68 * DEGREES, theta=-42 * DEGREES)
        title = self.add_hud_title(r"\mathbb{Q}\text{uantum }\mathbb{B}\text{loch }\mathbb{S}\text{phere}", font_size=40)
        card = self.add_hud_card(
            [
                r"|\psi\rangle = \cos\frac{\theta}{2}|0\rangle + e^{i\phi}\sin\frac{\theta}{2}|1\rangle",
                r"\text{Unitary Rotation: } |0\rangle \rightarrow |+\rangle \rightarrow \text{Precession}",
            ],
            corner=DL,
            font_size=24,
        )

        th = ValueTracker(0.08)
        ph = ValueTracker(0.0)
        bloch = OM.make_bloch_sphere_3d(self, th, ph, radius=2.05)

        self.play(Create(bloch["static"]), FadeIn(bloch["labels"]), run_time=1.3)
        self.add(bloch["trail"], bloch["state_vec"], bloch["tip_dot"])
        self.begin_ambient_camera_rotation(rate=0.18)

        # Hadamard-like rotation from |0> to equator |+>, then Larmor precession around Z!
        self.play(th.animate.set_value(PI / 2), run_time=1.4, rate_func=smooth)
        self.play(ph.animate.set_value(TAU * 0.85), th.animate.set_value(PI * 0.62), run_time=2.6, rate_func=smooth)
        self.wait(0.7)
        self.stop_ambient_camera_rotation()
