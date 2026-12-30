import math
import sys
from pathlib import Path
from typing import Tuple

import numpy as np
from manim import *

# the engine lies in the skill, wherever this scene is copied to
ENGINE_DIR = next(q for p in Path(__file__).resolve().parents for q in (p / "assets", p / ".agents/skills/onuronon-video/assets") if (q / "onuronon_manim.py").exists())
sys.path.insert(0, str(ENGINE_DIR))
import onuronon_manim as OM


class MechanicalExploded3DShowcase(OM.Onuronon3DScene):
    def construct(self):
        P = OM.OnurononPalette

        # Start in dramatic 3/4 hero mechanical view (X runs left-to-right, Z runs up!)
        self.set_camera_orientation(phi=68 * DEGREES, theta=-56 * DEGREES, zoom=1.08)

        # Fixed-in-frame 2D HUD Title & Live Phase Status Badge (never tilt or distort!)
        title = self.add_hud_title(
            r"\mathbb{3D}\text{ }\mathbb{M}\text{echanical }\mathbb{A}\text{ssembly}\;:\;\text{Exploded View }\&\text{ Callouts}",
            font_size=40,
        )
        hud_spec = self.add_hud_card(
            [
                r"\text{Coaxial Rotor-Bearing Module (6 Parts)}",
                r"\text{Native Manim 3D + Billboarded Callouts}",
            ],
            corner=DL,
            font_size=21,
            border_color=P.CYAN,
        )

        # =====================================================================
        # BUILD 6 DISTINCT 3D MECHANICAL PARTS ALIGNED ON THE COAXIAL X-AXIS
        # =====================================================================

        # 1. Central Steel Drive Shaft (backbone along X-axis)
        shaft = Cylinder(
            radius=0.18,
            height=4.2,
            direction=RIGHT,
            resolution=(8, 18),
            fill_color="#9BB4CE",
            fill_opacity=0.95,
            stroke_width=0.4,
            stroke_color="#D9ECFF",
        ).move_to(np.array([0.0, 0.0, 0.0]))

        # 2. Rear Mounting Flange with 6 Machined Bolt Studs
        flange_disc = Cylinder(
            radius=1.18,
            height=0.26,
            direction=RIGHT,
            resolution=(8, 24),
            fill_color="#1D436E",
            fill_opacity=0.94,
            stroke_color=P.CYAN,
            stroke_width=0.6,
        )
        flange_bolts = VGroup()
        for k in range(6):
            ang = k * TAU / 6.0
            bolt = Cylinder(
                radius=0.09,
                height=0.38,
                direction=RIGHT,
                resolution=(6, 10),
                fill_color=P.GOLD,
                fill_opacity=1.0,
                stroke_width=0.0,
            ).move_to(np.array([0.04, 0.90 * math.cos(ang), 0.90 * math.sin(ang)]))
            flange_bolts.add(bolt)
        flange = VGroup(flange_disc, flange_bolts)

        # 3. Precision Ball Bearing Assembly (Outer Race + Inner Race + 8 Metallic Gold Balls)
        outer_race = Torus(
            major_radius=0.92,
            minor_radius=0.13,
            resolution=(10, 20),
            fill_color="#3E6B94",
            fill_opacity=0.92,
            stroke_color=P.SOFT_BLUE,
            stroke_width=0.35,
        ).rotate(PI / 2, axis=UP)
        inner_race = Torus(
            major_radius=0.44,
            minor_radius=0.10,
            resolution=(10, 18),
            fill_color="#295075",
            fill_opacity=0.95,
            stroke_color=P.CYAN,
            stroke_width=0.35,
        ).rotate(PI / 2, axis=UP)
        balls = VGroup()
        for k in range(8):
            ang = k * TAU / 8.0
            b = Sphere(
                radius=0.145,
                resolution=(10, 12),
                fill_color=P.GOLD,
                stroke_width=0.0,
            ).set_color(P.GOLD).move_to(np.array([0.0, 0.68 * math.cos(ang), 0.68 * math.sin(ang)]))
            balls.add(b)
        bearing = VGroup(outer_race, inner_race, balls)

        # 4. 8-Blade Titanium Turbine Rotor / Impeller
        rotor_hub = Cylinder(
            radius=0.42,
            height=0.48,
            direction=RIGHT,
            resolution=(8, 18),
            fill_color="#0D6E8A",
            fill_opacity=0.96,
            stroke_color=P.CYAN,
            stroke_width=0.5,
        )
        blades = VGroup()
        for k in range(8):
            ang = k * TAU / 8.0
            blade = Prism(
                dimensions=[0.36, 0.08, 0.82],
                fill_color=P.CYAN,
                fill_opacity=0.88,
                stroke_color="#B8F8FF",
                stroke_width=0.5,
            )
            # Pitch aerodynamic blade angle, then place radially around the hub in the YZ plane
            blade.rotate(26 * DEGREES, axis=OUT)
            blade.move_to(np.array([0.0, 0.0, 0.78]))
            blade.rotate(ang, axis=RIGHT, about_point=ORIGIN)
            blades.add(blade)
        rotor = VGroup(rotor_hub, blades)

        # 5. Machined Brass Thrust Collar
        collar_ring = Torus(
            major_radius=0.52,
            minor_radius=0.14,
            resolution=(10, 18),
            fill_color=P.GOLD,
            fill_opacity=0.96,
            stroke_color="#FFF0BE",
            stroke_width=0.35,
        ).rotate(PI / 2, axis=UP)
        collar_sleeve = Cylinder(
            radius=0.38,
            height=0.34,
            direction=RIGHT,
            resolution=(8, 16),
            fill_color=P.AMBER,
            fill_opacity=0.95,
            stroke_width=0.3,
        )
        collar = VGroup(collar_ring, collar_sleeve)

        # 6. Front Aerodynamic Shroud / Nose Cone
        nose_cone = Cone(
            base_radius=0.86,
            height=1.18,
            direction=RIGHT,
            resolution=(10, 22),
            fill_color="#1A6E7A",
            fill_opacity=0.90,
            stroke_color=P.MINT,
            stroke_width=0.45,
        )
        nose_ring = Torus(
            major_radius=0.86,
            minor_radius=0.06,
            resolution=(8, 20),
            fill_color=P.MINT,
            fill_opacity=0.95,
            stroke_width=0.0,
        ).rotate(PI / 2, axis=UP).move_to(np.array([-0.55, 0.0, 0.0]))
        nose = VGroup(nose_cone, nose_ring)

        # Exact Assembled vs. Exploded X coordinates along coaxial shaft
        x_asm = {
            "flange": -1.25,
            "bearing": -0.72,
            "rotor": 0.02,
            "collar": 0.62,
            "nose": 1.38,
        }
        x_exp = {
            "flange": -3.85,
            "bearing": -2.15,
            "rotor": -0.35,
            "collar": 1.45,
            "nose": 3.25,
        }

        flange.move_to(np.array([x_asm["flange"], 0.0, 0.0]))
        bearing.move_to(np.array([x_asm["bearing"], 0.0, 0.0]))
        rotor.move_to(np.array([x_asm["rotor"], 0.0, 0.0]))
        collar.move_to(np.array([x_asm["collar"], 0.0, 0.0]))
        nose.move_to(np.array([x_asm["nose"], 0.0, 0.0]))

        # Coaxial dashed assembly axis guide (revealed during explosion!)
        guide_axis = DashedLine(
            np.array([-4.45, 0.0, 0.0]),
            np.array([4.35, 0.0, 0.0]),
            dash_length=0.16,
            color=P.CYAN,
            stroke_width=2.0,
            stroke_opacity=0.65,
        )

        # =====================================================================
        # PHASE 1 (0.0s - 2.6s): ASSEMBLED HERO REVEAL + LIVE INTERNAL SPIN
        # =====================================================================
        self.play(
            Write(title, run_time=0.85),
            FadeIn(hud_spec, run_time=0.75),
            FadeIn(shaft, flange, bearing, rotor, collar, nose, run_time=1.0),
        )
        # Spin the assembled rotor + bearing while gently orbiting 3D camera!
        self.move_camera(
            phi=66 * DEGREES,
            theta=-76 * DEGREES,
            zoom=1.02,
            added_anims=[
                Rotate(rotor, angle=PI * 0.85, axis=RIGHT, about_point=rotor.get_center()),
                Rotate(balls, angle=PI * 0.45, axis=RIGHT, about_point=bearing.get_center()),
            ],
            run_time=1.6,
            rate_func=OM.ease_in_out_cubic,
        )

        # =====================================================================
        # PHASE 2 (2.6s - 5.4s): DYNAMIC COAXIAL EXPLODED DISASSEMBLY + 3D ORBIT
        # =====================================================================
        self.play(Create(guide_axis, run_time=0.55))
        self.move_camera(
            phi=72 * DEGREES,
            theta=-90 * DEGREES,
            zoom=0.84,
            added_anims=[
                flange.animate.move_to(np.array([x_exp["flange"], 0.0, 0.0])),
                bearing.animate.move_to(np.array([x_exp["bearing"], 0.0, 0.0])),
                rotor.animate.move_to(np.array([x_exp["rotor"], 0.0, 0.0])),
                collar.animate.move_to(np.array([x_exp["collar"], 0.0, 0.0])),
                nose.animate.move_to(np.array([x_exp["nose"], 0.0, 0.0])),
                Rotate(rotor, angle=PI * 0.75, axis=RIGHT, about_point=np.array([x_exp["rotor"], 0.0, 0.0])),
            ],
            run_time=2.2,
            rate_func=OM.ease_in_out_cubic,
        )

        # =====================================================================
        # PHASE 3 (5.4s - 10.6s): BILLBOARDED 3D CALLOUT ANNOTATIONS + 3D SWEEP
        # =====================================================================
        def make_3d_callout(
            text_tex: str,
            part_pt: np.ndarray,
            label_pt: np.ndarray,
            color: str,
        ) -> Tuple[VGroup, VGroup]:
            stem = Line(part_pt, label_pt, color=color, stroke_width=2.2, stroke_opacity=0.88)
            anchor_dot = Sphere(radius=0.06, resolution=(6, 8), fill_color=color, stroke_width=0).set_color(color).move_to(part_pt)
            tag = OM.halo_label(
                MathTex(text_tex, font_size=22, color=color),
                bg_color=P.BG_DEEP,
                fill_opacity=0.92,
                buff=0.11,
                corner_radius=0.10,
                stroke_color=color,
                stroke_width=1.2,
            ).move_to(label_pt)
            # Billboard tag so it ALWAYS faces the 3D camera flat & readable during orbit!
            self.add_fixed_orientation_mobjects(tag)
            return VGroup(stem, anchor_dot), tag

        callout_specs = [
            # Alternating TOP (+Z) and BOTTOM (-Z) well-spaced callouts — ZERO overlaps!
            (r"\text{1. Mounting Flange}", np.array([x_exp["flange"], 0.0, 1.18]), np.array([x_exp["flange"], 0.0, 2.25]), P.SOFT_BLUE),
            (r"\text{2. Ball Bearing (8}\times\text{)}", np.array([x_exp["bearing"], 0.0, -1.04]), np.array([x_exp["bearing"] - 0.15, 0.0, -2.05]), P.GOLD),
            (r"\text{3. 8-Blade Rotor}", np.array([x_exp["rotor"], 0.0, 1.24]), np.array([x_exp["rotor"], 0.0, 2.25]), P.CYAN),
            (r"\text{4. Drive Shaft}", np.array([0.55, 0.0, -0.20]), np.array([0.45, 0.0, -2.05]), P.WHITE),
            (r"\text{5. Thrust Collar}", np.array([x_exp["collar"], 0.0, -0.66]), np.array([2.55, 0.0, -2.05]), P.AMBER),
            (r"\text{6. Nose Cone Shroud}", np.array([x_exp["nose"], 0.0, 0.86]), np.array([x_exp["nose"], 0.0, 2.25]), P.MINT),
        ]

        stems_grp = VGroup()
        tags_grp = VGroup()
        for tex, p_part, p_lbl, col in callout_specs:
            st, tg = make_3d_callout(tex, p_part, p_lbl, col)
            stems_grp.add(st)
            tags_grp.add(tg)

        # Staggered animated reveal of all 6 3D callout stems + billboard tags!
        self.play(
            LaggedStart(
                *[AnimationGroup(Create(s), FadeIn(t, scale=0.85)) for s, t in zip(stems_grp, tags_grp)],
                lag_ratio=0.16,
                run_time=1.8,
            )
        )

        # Cinematic 3D inspection sweep while exploded & annotated (rotor & bearings keep gently spinning!)
        self.move_camera(
            phi=62 * DEGREES,
            theta=-108 * DEGREES,
            zoom=0.86,
            added_anims=[
                Rotate(rotor, angle=PI * 1.1, axis=RIGHT, about_point=np.array([x_exp["rotor"], 0.0, 0.0])),
                Rotate(balls, angle=PI * 0.6, axis=RIGHT, about_point=np.array([x_exp["bearing"], 0.0, 0.0])),
            ],
            run_time=2.2,
            rate_func=OM.ease_in_out_cubic,
        )
        self.move_camera(
            phi=72 * DEGREES,
            theta=-68 * DEGREES,
            zoom=0.86,
            added_anims=[
                Rotate(rotor, angle=PI * 0.9, axis=RIGHT, about_point=np.array([x_exp["rotor"], 0.0, 0.0])),
            ],
            run_time=1.8,
            rate_func=OM.ease_in_out_cubic,
        )

        # =====================================================================
        # PHASE 4 (10.6s - 13.0s): CLEAN RE-ASSEMBLY LOCK + HERO 3/4 CAMERA PUSH
        # =====================================================================
        self.play(FadeOut(stems_grp, tags_grp, guide_axis, run_time=0.55))
        self.move_camera(
            phi=66 * DEGREES,
            theta=-54 * DEGREES,
            zoom=1.08,
            added_anims=[
                flange.animate.move_to(np.array([x_asm["flange"], 0.0, 0.0])),
                bearing.animate.move_to(np.array([x_asm["bearing"], 0.0, 0.0])),
                rotor.animate.move_to(np.array([x_asm["rotor"], 0.0, 0.0])),
                collar.animate.move_to(np.array([x_asm["collar"], 0.0, 0.0])),
                nose.animate.move_to(np.array([x_asm["nose"], 0.0, 0.0])),
            ],
            run_time=1.85,
            rate_func=OM.ease_in_out_cubic,
        )
        self.wait(0.6)
