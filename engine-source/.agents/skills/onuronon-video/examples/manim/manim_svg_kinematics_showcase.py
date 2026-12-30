import math
import sys
from pathlib import Path

import numpy as np
from manim import *

# Load Onuronon Manim Dynamic Cinema Engine v1.1
# the engine lies in the skill, wherever this scene is copied to
ENGINE_DIR = next(q for p in Path(__file__).resolve().parents for q in (p / "assets", p / ".agents/skills/onuronon-video/assets") if (q / "onuronon_manim.py").exists())
sys.path.insert(0, str(ENGINE_DIR))
import onuronon_manim as OM


class SVGKinematicsShowcase(OM.OnurononMathScene):
    def construct(self):
        P = OM.OnurononPalette
        assets_dir = Path(__file__).resolve().parent / "assets"

        # =====================================================================
        # BOARD 1 (x = 0.0): EXTERNAL MULTI-PART SVG CAR + CYCLOID + MESH GEARS
        # =====================================================================
        z_title1 = OM.SafeZones.TITLE_16_9
        z_car = OM.ZoneBox("CAR_TRACK", -2.05, -0.35, 8.95, 5.70)
        z_gears = OM.ZoneBox("GEAR_BOX", 4.60, -0.35, 3.85, 5.70)

        title1 = MathTex(
            r"\mathbb{C}\text{omplex }\mathbb{S}\text{VG }\mathbb{R}\text{igs}\;:\;\text{No-Slip Rolling }\&\text{ Meshing Gears}",
            font_size=42,
            color=P.WHITE,
        )
        title1.set_color_by_gradient(P.WHITE, P.CYAN, P.GOLD)
        OM.place_in_zone(title1, z_title1, padding=0.10)

        car_card = OM.glass_card(z_car, title_tex=r"\text{EXTERNAL MULTI-PART SVG CAR }\&\text{ CYCLOID}", border_color=P.CYAN)
        gear_card = OM.glass_card(z_gears, title_tex=r"\text{GEAR RATIO}", border_color=P.GOLD)

        # Load real external SVG file into named aligned parts!
        car_rig = OM.load_svg_rig(assets_dir / "sports_car.svg", height=1.78)
        rear_w = car_rig["rear_tyre"]
        front_w = car_rig["front_tyre"]
        wheel_r = float(front_w.height) * 0.5

        # Calibrated road inside left card
        road_y = z_car.bottom + 1.45
        road = Line(
            np.array([z_car.left + 0.35, road_y, 0.0]),
            np.array([z_car.right - 0.35, road_y, 0.0]),
            color=P.SOFT_BLUE,
            stroke_width=3.0,
        )
        road_ticks = VGroup(*[
            Line(
                np.array([x, road_y, 0.0]),
                np.array([x, road_y - 0.14, 0.0]),
                color=P.MUTED,
                stroke_width=1.6,
            )
            for x in np.linspace(z_car.left + 0.55, z_car.right - 0.55, 13)
        ])

        # Position car strictly on the left side of the road with tyres kissing road_y!
        car_rig.group.shift(np.array([
            (z_car.left + 0.55) - car_rig.group.get_left()[0],
            road_y - front_w.get_bottom()[1],
            0.0,
        ]))

        # Capture exact geometric axle centers BEFORE attaching the rim valve dot (prevents AABB center drift!)
        rear_axle_0 = rear_w.get_center().copy()
        front_axle_0 = front_w.get_center().copy()

        # Attach glowing valve dot at bottom of front SVG tyre to trace EXACT cycloid!
        valve_dot = Dot(front_axle_0 + DOWN * wheel_r, radius=0.075, color=P.GOLD, z_index=45)
        front_w.add(valve_dot)

        # Live rolling tracker + exact ZERO-WOBBLE no-slip physics (smooth flat road, zero tyre vibration!)
        car_x = ValueTracker(0.0)
        OM.attach_no_slip_rolling(
            car_rig.group,
            [rear_w, front_w],
            car_x,
            wheel_radii=[wheel_r, wheel_r],
            axle_centers=[rear_axle_0, front_axle_0],
            bob_amp=0.0,
        )

        cycloid_trace = TracedPath(valve_dot.get_center, stroke_color=P.GOLD, stroke_width=3.6, z_index=42)
        cycloid_glow = TracedPath(valve_dot.get_center, stroke_color=P.GOLD, stroke_width=10.0, stroke_opacity=0.22, z_index=41)

        # Crisp no-slip equation + fast DecimalNumber wheel-angle readout strictly inside bottom of car card
        eq_noslip = MathTex(r"v = \omega R \;\Longrightarrow\; \Delta\theta = -\frac{\Delta x}{R}", font_size=28, color=P.WHITE)
        eq_noslip.set_color_by_tex_to_color_map({r"\omega": P.CYAN, "R": P.GOLD, r"\theta": P.GOLD})
        eq_noslip.move_to(np.array([z_car.left + 2.55, z_car.bottom + 0.62, 0.0]))

        theta_badge = OM.live_readout_badge(
            prefix_tex=r"\theta =",
            value_getter=lambda: car_x.get_value() / wheel_r,
            suffix_tex=r"\text{rad}",
            num_decimal_places=2,
            font_size=28,
            color=P.GOLD,
            bg_color=P.BG_DEEP,
            stroke_color=P.GOLD,
            buff=0.14,
        )
        theta_badge.move_to(np.array([z_car.right - 1.85, z_car.bottom + 0.62, 0.0]))

        # Build interlocking precision gear train strictly inside right card (vertical mesh!)
        g1 = OM.make_gear(n_teeth=12, module=0.145, fill_color="#143154", stroke_color=P.CYAN, hub_color=P.GOLD)
        g1.move_to(np.array([z_gears.cx, z_gears.cy + 0.92, 0.0]))
        g2 = OM.place_meshing_gear(g1, n_teeth_driven=8, direction_deg=-90.0, fill_color="#30240E", stroke_color=P.GOLD, hub_color=P.CYAN)
        gear_ang = ValueTracker(0.0)
        OM.link_meshing_gears([g1, g2], gear_ang)

        g1_lbl = MathTex(r"N_1 = 12", font_size=22, color=P.CYAN).next_to(g1, RIGHT, buff=0.14)
        g2_lbl = MathTex(r"N_2 = 8", font_size=22, color=P.GOLD).next_to(g2, RIGHT, buff=0.14)
        OM.clamp_to_bounds(g1_lbl, (z_gears.left, z_gears.right, z_gears.bottom, z_gears.top), margin=0.14)
        OM.clamp_to_bounds(g2_lbl, (z_gears.left, z_gears.right, z_gears.bottom, z_gears.top), margin=0.14)

        gear_eq = MathTex(r"\frac{\omega_2}{\omega_1} = -\frac{12}{8} = -1.5", font_size=28, color=P.WHITE)
        gear_eq.move_to(np.array([z_gears.cx, z_gears.bottom + 0.62, 0.0]))

        # Animate Board 1 arrival + rolling car cycloid + interlocking gears simultaneously!
        self.play(
            Write(title1, run_time=0.85),
            FadeIn(car_card, shift=UP * 0.22, run_time=0.75),
            FadeIn(gear_card, shift=UP * 0.22, run_time=0.75),
            rate_func=OM.ease_out_expo,
        )
        self.play(
            Create(road, run_time=0.6),
            FadeIn(road_ticks, run_time=0.5),
            FadeIn(car_rig.group, shift=RIGHT * 0.25, run_time=0.8),
            FadeIn(g1, scale=0.85, run_time=0.7),
            FadeIn(g2, scale=0.85, run_time=0.7),
            Write(eq_noslip, run_time=0.75),
            Write(gear_eq, run_time=0.75),
            FadeIn(g1_lbl, g2_lbl, run_time=0.6),
        )
        self.add(cycloid_glow, cycloid_trace, theta_badge)

        # Roll external SVG car cleanly across the calibrated track (zero slip!) while gears mesh!
        max_roll = (z_car.right - 0.50) - car_rig.group.get_right()[0]
        self.play(
            car_x.animate.set_value(max_roll),
            gear_ang.animate.set_value(-TAU * 1.15),
            run_time=4.0,
            rate_func=OM.ease_in_out_cubic,
        )

        # Label the traced mathematical cycloid cleanly above the first arch
        cyc_lbl = OM.halo_label(
            MathTex(r"\text{Exact Cycloid Path}", font_size=22, color=P.GOLD),
            bg_color=P.CARD_FILL,
            stroke_color=P.GOLD,
            stroke_width=1.1,
        )
        cyc_lbl.move_to(np.array([z_car.cx - 1.0, road_y + 2.05 * wheel_r + 0.55, 0.0]))
        self.play(
            FadeIn(cyc_lbl, scale=0.9, run_time=0.45),
            Flash(valve_dot.get_center(), color=P.GOLD, line_length=0.20, flash_radius=0.14, run_time=0.45),
        )

        # Automated Geometry Oracle check on Board 1!
        self.audit_checkpoint(
            "BOARD_1_SVG_CAR_GEARS",
            labels=[title1, eq_noslip, theta_badge, cyc_lbl, g1_lbl, g2_lbl, gear_eq],
            watched=[title1, car_card, gear_card, car_rig.group, g1, g2, eq_noslip, theta_badge, cyc_lbl, gear_eq],
        )
        self.wait(0.55)

        # =====================================================================
        # SEAMLESS ONE-TAKE PAN -> BOARD 2 (x = +15.8): TRAIN + HUMAN + LIGHT CLOCK
        # =====================================================================
        DX = 15.8
        b2_center = np.array([DX, 0.0, 0.0])
        z_title2 = OM.SafeZones.TITLE_16_9.shifted(dx=DX)
        z_stage2 = OM.SafeZones.CENTER_HERO_16_9.shifted(dx=DX)

        title2 = MathTex(
            r"\mathbb{V}\text{ector }\mathbb{T}\text{rain }\&\text{ }\mathbb{H}\text{uman }\mathbb{R}\text{ig}\;:\;\text{Relativity Light Clock}",
            font_size=42,
            color=P.WHITE,
        )
        title2.set_color_by_gradient(P.WHITE, P.GOLD, P.CYAN)
        OM.place_in_zone(title2, z_title2, padding=0.10)

        stage_card2 = OM.glass_card(z_stage2, title_tex=r"\text{SYNCHRONIZED TRAIN WHEELS, DRIVE ROD }\&\text{ ARTICULATED OBSERVER}", border_color=P.CYAN)

        # Railway track + sleeper ties + observer platform
        rail_y = z_stage2.bottom + 1.85
        plat_y = z_stage2.bottom + 0.55
        rail = Line(
            np.array([z_stage2.left + 0.35, rail_y, 0.0]),
            np.array([z_stage2.right - 0.35, rail_y, 0.0]),
            color=P.SOFT_BLUE,
            stroke_width=3.2,
        )
        sleepers = VGroup(*[
            Line(
                np.array([x, rail_y, 0.0]),
                np.array([x - 0.10, rail_y - 0.16, 0.0]),
                color=P.MUTED,
                stroke_width=2.0,
            )
            for x in np.linspace(z_stage2.left + 0.50, z_stage2.right - 0.50, 26)
        ])
        platform_floor = Line(
            np.array([z_stage2.left + 0.35, plat_y, 0.0]),
            np.array([z_stage2.right - 0.35, plat_y, 0.0]),
            color=P.MINT,
            stroke_width=2.4,
            stroke_opacity=0.65,
        )

        # Multi-car train with synchronized spoked wheels + reciprocating gold crank-pin drive rod!
        train = OM.make_train_rig(scale_factor=0.86)
        train_grp = train["group"]
        train_grp.shift(np.array([
            (z_stage2.left + 0.55) - train_grp.get_left()[0],
            rail_y - train["wheels"][0].get_bottom()[1],
            0.0,
        ]))

        train_x = ValueTracker(0.0)
        OM.attach_no_slip_rolling(train_grp, train["wheels"], train_x, wheel_radii=[train["wheel_radius"]] * len(train["wheels"]))

        # Bouncing vertical photon pulse inside glass carriage tracing diagonal light-clock path!
        win = train["glass_window"]
        photon_phase = ValueTracker(0.0)

        def make_photon():
            # Triangle wave 0 -> 1 -> 0 -> 1 -> 0 inside carriage glass window
            p = photon_phase.get_value() % 1.0
            frac = 2.0 * p if p < 0.5 else 2.0 * (1.0 - p)
            y_lo = win.get_bottom()[1] + 0.08
            y_hi = win.get_top()[1] - 0.08
            pos = np.array([win.get_center()[0], y_lo + frac * (y_hi - y_lo), 0.0])
            core = Dot(pos, radius=0.075, color=P.CYAN, z_index=48)
            halo = Circle(radius=0.15, color=P.CYAN, stroke_width=2.0, stroke_opacity=0.65, z_index=47).move_to(pos)
            return VGroup(halo, core)

        photon_mob = always_redraw(make_photon)
        light_trace = TracedPath(lambda: photon_mob[1].get_center(), stroke_color=P.CYAN, stroke_width=3.2, stroke_opacity=0.88, z_index=46)

        # Articulated VectorHumanRig walking on foreground platform & raising arm to observe train!
        walk_t = ValueTracker(0.0)
        arm_raise = ValueTracker(0.0)
        human_start_x = z_stage2.left + 2.35
        human_walk_dist = 2.15

        def make_human():
            w = walk_t.get_value()
            h = OM.VectorHumanRig(height=1.22, facing=1, body_color=P.WHITE, accent_color=P.MINT, joint_color=P.GOLD)
            h.move_ground_to(np.array([human_start_x + w * human_walk_dist, plat_y, 0.0]))
            h.set_walk_phase(w * 2.5 * TAU, stride_deg=24.0, arm_deg=20.0, raise_right_arm=arm_raise.get_value())
            return h

        human_mob = always_redraw(make_human)

        # Crisp LaTeX Time-Dilation Formula card in upper-right clear zone of Stage 2
        rel_eq = OM.halo_label(
            MathTex(r"\Delta t = \frac{\Delta t_0}{\sqrt{1 - v^2/c^2}}", font_size=32, color=P.GOLD),
            bg_color=P.BG_DEEP,
            stroke_color=P.GOLD,
            stroke_width=1.4,
            buff=0.18,
            corner_radius=0.14,
        )
        rel_eq.move_to(np.array([z_stage2.right - 2.45, z_stage2.top - 1.05, 0.0]))

        obs_lbl = OM.halo_label(
            MathTex(r"\text{Stationary Observer}", font_size=22, color=P.MINT),
            bg_color=P.CARD_FILL,
            stroke_color=P.MINT,
            stroke_width=1.0,
        )
        obs_lbl.move_to(np.array([human_start_x + human_walk_dist + 2.25, plat_y + 0.62, 0.0]))

        # Pre-stage Board 2 cleanly off-screen right, then glide one-take camera across!
        self.add(stage_card2, rail, sleepers, platform_floor, train_grp, train["drive_rod"], human_mob)
        self.pan_to_board(b2_center, frame_width=14.222222, run_time=1.35, extra_anims=[Write(title2, run_time=1.0)])

        self.add(light_trace, photon_mob)
        self.play(FadeIn(rel_eq, shift=DOWN * 0.15, run_time=0.55))

        # Train glides right with spinning wheels + reciprocating drive rod + zigzag photon pulse
        # while the articulated human walks smoothly across the platform and raises arm to observe!
        train_travel = (z_stage2.right - 0.55) - train_grp.get_right()[0]
        self.play(
            train_x.animate(run_time=4.4, rate_func=linear).set_value(train_travel),
            photon_phase.animate(run_time=4.4, rate_func=linear).set_value(3.0),
            walk_t.animate(run_time=3.2, rate_func=OM.ease_in_out_cubic).set_value(1.0),
            arm_raise.animate(run_time=1.2, rate_func=OM.ease_out_expo).set_value(1.0),
        )
        self.play(FadeIn(obs_lbl, scale=0.9, run_time=0.45))

        # Automated Geometry Oracle check on Board 2!
        self.audit_checkpoint(
            "BOARD_2_TRAIN_HUMAN",
            labels=[title2, rel_eq, obs_lbl],
            watched=[title2, stage_card2, train_grp, human_mob, rel_eq, obs_lbl],
        )

        all_ok = all(r["pass"] for r in self.audit_log)
        print(f"[MANIM v1.1 ENGINE SUMMARY] checkpoints={len(self.audit_log)} all_passed={all_ok}")
        self.wait(0.8)
