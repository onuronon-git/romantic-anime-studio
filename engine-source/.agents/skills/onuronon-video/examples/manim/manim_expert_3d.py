import math
import sys
from pathlib import Path

import numpy as np
from manim import *

# the engine lies in the skill, wherever this scene is copied to
ENGINE_DIR = next(q for p in Path(__file__).resolve().parents for q in (p / "assets", p / ".agents/skills/onuronon-video/assets") if (q / "onuronon_manim.py").exists())
sys.path.insert(0, str(ENGINE_DIR))
import onuronon_manim as OM


class ExpertSpacetime3DShowcase(OM.Onuronon3DScene):
    def construct(self):
        P = OM.OnurononPalette

        # Set cinematic 3D isometric angle looking down into the spacetime gravity well
        self.set_camera_orientation(phi=64 * DEGREES, theta=-48 * DEGREES, zoom=0.92)

        # Fixed-in-frame 2D LaTeX HUD Title & Schwarzschild Potential Card (NEVER tilt or overlap!)
        title = self.add_hud_title(r"\mathbb{S}\text{pacetime }\mathbb{C}\text{urvature}\;:\;\text{3D Gravity Well}", font_size=42)
        hud_card = self.add_hud_card(
            [
                r"\Phi(r) = -\frac{GM}{r}",
                r"z(r) = -\frac{2.1}{\sqrt{r^2 + 0.40}}",
            ],
            corner=DL,
            font_size=26,
            border_color=P.GOLD,
        )
        badge_3d = self.add_hud_card(
            [r"\text{Manim 3D Cinema (Zero Blender)}"],
            corner=DR,
            font_size=22,
            border_color=P.CYAN,
        )

        axes3d = ThreeDAxes(
            x_range=[-3.5, 3.5, 1.0],
            y_range=[-3.5, 3.5, 1.0],
            z_range=[-3.5, 1.2, 1.0],
            x_length=7.0,
            y_length=7.0,
            z_length=4.4,
            axis_config={"color": P.MUTED, "stroke_width": 1.6, "stroke_opacity": 0.45},
        ).shift(UP * 0.45)

        well_surface = self.make_gravity_well_surface(axes3d, strength=2.1, softening=0.40, r_max=3.2, resolution=(26, 36))

        # Central glowing Sun sphere nestled cleanly inside the gravity well
        sun = Sphere(radius=0.42, resolution=(20, 20), fill_color=P.GOLD, stroke_width=0.0)
        sun.set_color(P.GOLD)
        sun.move_to(axes3d.c2p(0.0, 0.0, -1.65))

        # Circular orbital geodesic sitting right on the curved spacetime funnel at r = 2.15
        r_orb = 2.15
        z_orb = -2.1 / math.sqrt(r_orb * r_orb + 0.40)
        orbit_pts = [axes3d.c2p(r_orb * math.cos(a), r_orb * math.sin(a), z_orb + 0.04) for a in np.linspace(0, TAU, 96)]
        orbit_ring = VMobject().set_points_smoothly(orbit_pts).set_stroke(P.GOLD, width=3.2, opacity=0.88)

        # Orbiting glowing cyan planet moving along the 3D geodesic!
        ang_tr = ValueTracker(0.0)
        planet = always_redraw(
            lambda: Sphere(radius=0.16, resolution=(14, 14), fill_color=P.CYAN, stroke_width=0.0)
            .set_color(P.CYAN)
            .move_to(axes3d.c2p(
                r_orb * math.cos(ang_tr.get_value()),
                r_orb * math.sin(ang_tr.get_value()),
                z_orb + 0.04,
            ))
        )

        self.play(
            Write(title, run_time=0.85),
            FadeIn(hud_card, badge_3d, run_time=0.75),
            Create(axes3d, run_time=0.85),
        )
        self.play(
            Create(well_surface, run_time=1.8, rate_func=OM.ease_in_out_cubic),
            FadeIn(sun, scale=0.6, run_time=0.9),
        )
        self.play(Create(orbit_ring, run_time=0.85), FadeIn(planet, run_time=0.45))

        # Smooth cinematic 3D camera orbit while the planet completes 1.25 orbits around the gravity well!
        self.begin_ambient_camera_rotation(rate=0.28)
        self.play(ang_tr.animate(run_time=4.2, rate_func=linear).set_value(TAU * 1.25))
        self.stop_ambient_camera_rotation()
        self.wait(0.5)
