#!/usr/bin/env python3
"""
Permanent Illustrated Hand-Pose Library Builder v3 (Elena & Adrian).
Anatomical anime cel-shaded hand architecture (Correction Round 1):
- Natural proportions: middle finger length ~= palm length (~0.95x), slightly wider palm & fuller tapered digits (zero spidery proportions)
- Clearly separated 4 fingers + anatomical thumb (middle longest > ring ~= index > pinky), full inter-digital clefts & shadow valleys
- Tapered rounded fingertips WITH clearly visible contoured anime fingernails (cuticle edge + pale-rose plate + specular gleam)
- Knuckle shading & creases anchored directly at MCP/PIP/DIP joints (zero floating lines)
- Sculpted dorsal palm planes (central dorsal highlight, thenar mound shading, ulnar shadow plane, wrist cuff shadow)
- Poses: pinch_chest, relaxed, holding, reaching (Elena female + Adrian male variants)
- Plus aligned split-layer Polaroid grip assets for Adrian:
    adrian_polaroid_grip_back.png  (palm + 4 fingers behind card)
    adrian_polaroid_grip_front.png (thumb + contact shadow in front of card corner)
"""

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path("/home/hatch/workspace/romantic-anime/ep1-scene1")
LIB_DIR = ROOT / "hand_library"
LIB_DIR.mkdir(parents=True, exist_ok=True)


def cubic_bezier(p0, p1, p2, p3, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def quad_bezier(p0, p1, p2, n=18):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        x = u**2 * p0[0] + 2 * u * t * p1[0] + t**2 * p2[0]
        y = u**2 * p0[1] + 2 * u * t * p1[1] + t**2 * p2[1]
        pts.append((x, y))
    return pts


def eval_smooth_chain(joints: List[Tuple[float, float]], samples_per_seg: int = 12):
    """Smooth C1 Catmull-Rom-like spline through 4 phalanx joints (MCP -> PIP -> DIP -> TIP)."""
    p0, p1, p2, p3 = joints
    # Control points for smooth cubic segments
    c01 = (p0[0] + (p1[0] - p0[0]) * 0.45, p0[1] + (p1[1] - p0[1]) * 0.45)
    c10 = (p1[0] - (p2[0] - p0[0]) * 0.18, p1[1] - (p2[1] - p0[1]) * 0.18)
    c12 = (p1[0] + (p2[0] - p0[0]) * 0.18, p1[1] + (p2[1] - p0[1]) * 0.18)
    c21 = (p2[0] - (p3[0] - p1[0]) * 0.18, p2[1] - (p3[1] - p1[1]) * 0.18)
    c23 = (p2[0] + (p3[0] - p1[0]) * 0.18, p2[1] + (p3[1] - p1[1]) * 0.18)
    c32 = (p3[0] - (p3[0] - p2[0]) * 0.40, p3[1] - (p3[1] - p2[1]) * 0.40)

    pts = []
    pts.extend(cubic_bezier(p0, c01, c10, p1, samples_per_seg))
    pts.extend(cubic_bezier(p1, c12, c21, p2, samples_per_seg)[1:])
    pts.extend(cubic_bezier(p2, c23, c32, p3, samples_per_seg)[1:])
    return pts


def build_finger_contour(
    joints: List[Tuple[float, float]],
    widths: Tuple[float, float, float, float],
    tip_roundness: float = 0.50,
    is_thumb: bool = False,
):
    spine = eval_smooth_chain(joints, samples_per_seg=12)
    n = len(spine)
    left_pts, right_pts = [], []
    w0, w1, w2, w3 = widths
    for i, (sx, sy) in enumerate(spine):
        t = i / (n - 1)
        if i == 0:
            tx, ty = spine[1][0] - sx, spine[1][1] - sy
        elif i == n - 1:
            tx, ty = sx - spine[i - 1][0], sy - spine[i - 1][1]
        else:
            tx, ty = spine[i + 1][0] - spine[i - 1][0], spine[i + 1][1] - spine[i - 1][1]
        ln = math.hypot(tx, ty) + 1e-6
        nx_, ny_ = -ty / ln, tx / ln

        if t < 0.42:
            u = t / 0.42
            w = w0 * (1 - u) + w1 * u
        elif t < 0.74:
            u = (t - 0.42) / 0.32
            w = w1 * (1 - u) + w2 * u
        else:
            u = (t - 0.74) / 0.26
            w = w2 * (1 - u) + w3 * u

        # Subtle anatomical joint swell at PIP (0.42) and DIP (0.72)
        if not is_thumb:
            w += 0.65 * math.exp(-((t - 0.42) / 0.08) ** 2)
            w += 0.35 * math.exp(-((t - 0.72) / 0.07) ** 2)
        else:
            w += 0.85 * math.exp(-((t - 0.52) / 0.11) ** 2)

        hw = w * 0.5
        left_pts.append((sx + nx_ * hw, sy + ny_ * hw))
        right_pts.append((sx - nx_ * hw, sy - ny_ * hw))

    end_tx = spine[-1][0] - spine[-3][0]
    end_ty = spine[-1][1] - spine[-3][1]
    end_ang = math.atan2(end_ty, end_tx)
    tip_r = w3 * tip_roundness
    cap_pts = []
    for k in range(1, 14):
        ang = end_ang + math.pi * 0.5 - (math.pi * k / 14.0)
        cap_pts.append((spine[-1][0] + math.cos(ang) * tip_r, spine[-1][1] + math.sin(ang) * tip_r))

    return spine, left_pts, right_pts, cap_pts, end_ang, tip_r


PALETTES = {
    "elena": {
        "skin": (253, 224, 200),
        "highlight": (255, 243, 232),
        "blush": (246, 192, 174),
        "shade_soft": (232, 188, 164),
        "shade_deep": (208, 158, 134),
        "crease": (158, 108, 90),
        "nail_base": (254, 236, 226),
        "nail_hi": (255, 250, 246),
        "nail_edge": (172, 124, 108),
        "ink": (56, 38, 32),
    },
    "adrian": {
        "skin": (242, 217, 199),
        "highlight": (251, 235, 222),
        "blush": (234, 188, 170),
        "shade_soft": (214, 176, 154),
        "shade_deep": (188, 146, 124),
        "crease": (146, 104, 88),
        "nail_base": (246, 228, 216),
        "nail_hi": (254, 246, 240),
        "nail_edge": (154, 116, 100),
        "ink": (46, 34, 30),
    },
}


def _draw_nail_and_joint_creases(
    d2: ImageDraw.ImageDraw,
    pal: Dict,
    sp, lp, rp, ang, tip_r,
    ss: int,
    is_thumb: bool = False,
    nail_vis: float = 0.9,
):
    """Draw anchored PIP/DIP joint creases + clearly readable contoured anime fingernails."""
    n = len(sp)
    if not is_thumb:
        # Anchored PIP knuckle double-crease (curved to match finger cylinder)
        pip_i = int(n * 0.41)
        p_l, p_r = lp[pip_i], rp[pip_i]
        for off_idx, alpha_v, w_mul in ((0, 210, 1.45), (-2, 145, 1.05)):
            idx = max(1, min(n - 2, pip_i + off_idx))
            pl, pr = lp[idx], rp[idx]
            k0 = (pl[0] * 0.78 + pr[0] * 0.22, pl[1] * 0.78 + pr[1] * 0.22)
            k1 = (pl[0] * 0.22 + pr[0] * 0.78, pl[1] * 0.22 + pr[1] * 0.78)
            km = ((k0[0] + k1[0]) * 0.5 + math.cos(ang) * 1.8, (k0[1] + k1[1]) * 0.5 + math.sin(ang) * 1.8)
            d2.line(
                [(x * ss, y * ss) for (x, y) in quad_bezier(k0, km, k1, 8)],
                fill=(*pal["crease"], alpha_v),
                width=int(w_mul * ss),
                joint="curve",
            )

        # Anchored DIP crease
        dip_i = int(n * 0.71)
        dl, dr = lp[dip_i], rp[dip_i]
        d0 = (dl[0] * 0.74 + dr[0] * 0.26, dl[1] * 0.74 + dr[1] * 0.26)
        d1 = (dl[0] * 0.26 + dr[0] * 0.74, dl[1] * 0.26 + dr[1] * 0.74)
        dm = ((d0[0] + d1[0]) * 0.5 + math.cos(ang) * 1.3, (d0[1] + d1[1]) * 0.5 + math.sin(ang) * 1.3)
        d2.line(
            [(x * ss, y * ss) for (x, y) in quad_bezier(d0, dm, d1, 8)],
            fill=(*pal["crease"], 175),
            width=int(1.2 * ss),
            joint="curve",
        )
    else:
        # Thumb IP knuckle crease (curved, anchored across thumb width)
        ip_i = int(n * 0.55)
        pl, pr = lp[ip_i], rp[ip_i]
        k0 = (pl[0] * 0.76 + pr[0] * 0.24, pl[1] * 0.76 + pr[1] * 0.24)
        k1 = (pl[0] * 0.24 + pr[0] * 0.76, pl[1] * 0.24 + pr[1] * 0.76)
        km = ((k0[0] + k1[0]) * 0.5 + math.cos(ang) * 1.7, (k0[1] + k1[1]) * 0.5 + math.sin(ang) * 1.7)
        d2.line(
            [(x * ss, y * ss) for (x, y) in quad_bezier(k0, km, k1, 8)],
            fill=(*pal["crease"], 200),
            width=int(1.45 * ss),
            joint="curve",
        )

    # Clearly visible contoured fingernail (survives 1x rig scale + 250% crop!)
    if nail_vis > 0.3:
        nx_c = sp[-1][0] - math.cos(ang) * (tip_r * 0.22)
        ny_c = sp[-1][1] - math.sin(ang) * (tip_r * 0.22)
        nr_l = tip_r * (0.86 if not is_thumb else 0.84)
        nr_w = tip_r * (0.68 if not is_thumb else 0.68)
        nail_pts = []
        for k in range(24):
            th = 2 * math.pi * k / 24.0
            # Slightly flatter cuticle at back (cos(th) < 0), rounded tip at front
            lx = math.cos(th) * nr_l
            ly = math.sin(th) * nr_w * (0.92 if math.cos(th) < 0 else 1.0)
            rx_ = nx_c + lx * math.cos(ang) - ly * math.sin(ang)
            ry_ = ny_c + lx * math.sin(ang) + ly * math.cos(ang)
            nail_pts.append((rx_ * ss, ry_ * ss))
        # Pale-rose/ivory nail plate (100% opaque)
        d2.polygon(nail_pts, fill=(*pal["nail_base"], 255))
        # Crisp cuticle U-arc + side border so nail reads unmistakably at 1x & 250%
        d2.line(nail_pts[5:20], fill=(*pal["nail_edge"], 255), width=int(1.35 * ss), joint="curve")
        # Subtle distal free-edge rim
        d2.line(nail_pts[20:] + nail_pts[:6], fill=(*pal["nail_edge"], 160), width=int(0.95 * ss), joint="curve")
        # Specular highlight streak on nail plate
        hi_p0 = (
            nx_c - math.cos(ang) * nr_l * 0.36 - math.sin(ang) * nr_w * 0.28,
            ny_c - math.sin(ang) * nr_l * 0.36 + math.cos(ang) * nr_w * 0.28,
        )
        hi_p1 = (
            nx_c + math.cos(ang) * nr_l * 0.34 - math.sin(ang) * nr_w * 0.28,
            ny_c + math.sin(ang) * nr_l * 0.34 + math.cos(ang) * nr_w * 0.28,
        )
        d2.line(
            [(hi_p0[0] * ss, hi_p0[1] * ss), (hi_p1[0] * ss, hi_p1[1] * ss)],
            fill=(*pal["nail_hi"], 255),
            width=int(1.55 * ss),
        )


def render_illustrated_hand(
    character: str,
    pose: str,
    side: str = "left",
    canvas_w: int = 320,
    canvas_h: int = 360,
    ss: int = 4,
) -> Tuple[Image.Image, Dict]:
    pal = PALETTES[character]
    is_male = character == "adrian"
    wm = 1.10 if is_male else 1.00
    lm = 1.03 if is_male else 1.00
    ink_w = 2.55 if is_male else 2.25

    W, H = canvas_w, canvas_h
    im = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Palm center & wider natural wrist
    wx, wy = 162.0, 54.0
    wrist_l = (wx - 36 * wm, wy - 10)
    wrist_r = (wx + 37 * wm, wy - 10)

    # =========================================================================
    # NATURAL PROPORTIONS (palm length ~100px, middle finger ~94px, wider palm!)
    # Clearly separated 4 fingers + smooth anatomical thumb
    # =========================================================================
    if pose == "pinch_chest":
        # Gentle cloth-pinch pose: thumb curves gracefully inward toward index with clean gap,
        # 4 fingers clearly separated with natural slight cascade & curl, middle longest!
        thumb_joints = [
            (wx - 49 * wm, wy + 68),
            (wx - 71 * wm, wy + 96 * lm),
            (wx - 75 * wm, wy + 125 * lm),
            (wx - 63 * wm, wy + 146 * lm),
        ]
        thumb_w = (34.5 * wm, 29.0 * wm, 24.5 * wm, 19.0 * wm)
        fingers = [
            ("pinky",  [(wx + 43 * wm, wy + 104), (wx + 48 * wm, wy + 131 * lm), (wx + 47 * wm, wy + 153 * lm), (wx + 42 * wm, wy + 171 * lm)], (22.5 * wm, 20.0 * wm, 17.2 * wm, 13.8 * wm)),
            ("ring",   [(wx + 19 * wm, wy + 111), (wx + 21 * wm, wy + 145 * lm), (wx + 18 * wm, wy + 174 * lm), (wx + 12 * wm, wy + 196 * lm)], (25.0 * wm, 22.2 * wm, 19.0 * wm, 15.2 * wm)),
            ("middle", [(wx - 7 * wm,  wy + 114), (wx - 9 * wm,  wy + 151 * lm), (wx - 14 * wm, wy + 183 * lm), (wx - 20 * wm, wy + 207 * lm)], (26.5 * wm, 23.6 * wm, 20.2 * wm, 16.2 * wm)),
            ("index",  [(wx - 33 * wm, wy + 110), (wx - 39 * wm, wy + 142 * lm), (wx - 44 * wm, wy + 170 * lm), (wx - 49 * wm, wy + 192 * lm)], (25.8 * wm, 23.0 * wm, 19.6 * wm, 15.6 * wm)),
        ]
        view_desc = "dorsal_gentle_cloth_pinch_separated_fingers"
        nail_vis = 0.95

    elif pose == "relaxed":
        thumb_joints = [
            (wx - 48 * wm, wy + 70),
            (wx - 68 * wm, wy + 100 * lm),
            (wx - 69 * wm, wy + 129 * lm),
            (wx - 57 * wm, wy + 151 * lm),
        ]
        thumb_w = (34.5 * wm, 29.0 * wm, 24.5 * wm, 19.2 * wm)
        fingers = [
            ("pinky",  [(wx + 42 * wm, wy + 104), (wx + 48 * wm, wy + 132 * lm), (wx + 50 * wm, wy + 156 * lm), (wx + 49 * wm, wy + 175 * lm)], (22.5 * wm, 20.0 * wm, 17.2 * wm, 13.8 * wm)),
            ("ring",   [(wx + 19 * wm, wy + 111), (wx + 21 * wm, wy + 146 * lm), (wx + 21 * wm, wy + 176 * lm), (wx + 19 * wm, wy + 199 * lm)], (25.0 * wm, 22.2 * wm, 19.0 * wm, 15.2 * wm)),
            ("middle", [(wx - 6 * wm,  wy + 114), (wx - 7 * wm,  wy + 152 * lm), (wx - 8 * wm,  wy + 185 * lm), (wx - 10 * wm, wy + 210 * lm)], (26.5 * wm, 23.6 * wm, 20.2 * wm, 16.2 * wm)),
            ("index",  [(wx - 32 * wm, wy + 110), (wx - 36 * wm, wy + 143 * lm), (wx - 39 * wm, wy + 172 * lm), (wx - 41 * wm, wy + 195 * lm)], (25.8 * wm, 23.0 * wm, 19.6 * wm, 15.6 * wm)),
        ]
        view_desc = "dorsal_relaxed_natural_proportions"
        nail_vis = 0.95

    elif pose == "holding":
        thumb_joints = [
            (wx - 49 * wm, wy + 68),
            (wx - 60 * wm, wy + 102 * lm),
            (wx - 42 * wm, wy + 128 * lm),
            (wx - 18 * wm, wy + 142 * lm),
        ]
        thumb_w = (35.5 * wm, 30.5 * wm, 26.0 * wm, 20.5 * wm)
        fingers = [
            ("pinky",  [(wx + 42 * wm, wy + 103), (wx + 45 * wm, wy + 129 * lm), (wx + 38 * wm, wy + 151 * lm), (wx + 26 * wm, wy + 166 * lm)], (23.0 * wm, 20.4 * wm, 17.6 * wm, 14.2 * wm)),
            ("ring",   [(wx + 19 * wm, wy + 110), (wx + 21 * wm, wy + 142 * lm), (wx + 12 * wm, wy + 169 * lm), (wx - 2 * wm,  wy + 186 * lm)], (25.5 * wm, 22.6 * wm, 19.4 * wm, 15.4 * wm)),
            ("middle", [(wx - 6 * wm,  wy + 113), (wx - 7 * wm,  wy + 148 * lm), (wx - 16 * wm, wy + 176 * lm), (wx - 28 * wm, wy + 194 * lm)], (27.0 * wm, 24.0 * wm, 20.5 * wm, 16.4 * wm)),
            ("index",  [(wx - 31 * wm, wy + 109), (wx - 37 * wm, wy + 140 * lm), (wx - 45 * wm, wy + 166 * lm), (wx - 51 * wm, wy + 184 * lm)], (26.2 * wm, 23.2 * wm, 19.8 * wm, 15.8 * wm)),
        ]
        view_desc = "three_quarter_holding_natural_proportions"
        nail_vis = 0.85

    elif pose == "reaching":
        thumb_joints = [
            (wx - 49 * wm, wy + 68),
            (wx - 76 * wm, wy + 94 * lm),
            (wx - 90 * wm, wy + 122 * lm),
            (wx - 91 * wm, wy + 146 * lm),
        ]
        thumb_w = (34.0 * wm, 28.5 * wm, 24.0 * wm, 18.8 * wm)
        fingers = [
            ("pinky",  [(wx + 42 * wm, wy + 102), (wx + 55 * wm, wy + 130 * lm), (wx + 65 * wm, wy + 154 * lm), (wx + 71 * wm, wy + 174 * lm)], (22.2 * wm, 19.8 * wm, 17.0 * wm, 13.6 * wm)),
            ("ring",   [(wx + 19 * wm, wy + 109), (wx + 27 * wm, wy + 144 * lm), (wx + 33 * wm, wy + 175 * lm), (wx + 36 * wm, wy + 198 * lm)], (24.8 * wm, 22.0 * wm, 18.8 * wm, 15.0 * wm)),
            ("middle", [(wx - 6 * wm,  wy + 113), (wx - 5 * wm,  wy + 151 * lm), (wx - 5 * wm,  wy + 184 * lm), (wx - 6 * wm,  wy + 209 * lm)], (26.4 * wm, 23.4 * wm, 20.0 * wm, 16.0 * wm)),
            ("index",  [(wx - 32 * wm, wy + 109), (wx - 41 * wm, wy + 142 * lm), (wx - 49 * wm, wy + 171 * lm), (wx - 55 * wm, wy + 194 * lm)], (25.6 * wm, 22.8 * wm, 19.4 * wm, 15.4 * wm)),
        ]
        view_desc = "dorsal_reaching_expressive_natural_splay"
        nail_vis = 0.95
    else:
        raise ValueError(f"Unknown pose: {pose}")

    # Precompute smooth thumb & finger contours (tip_roundness=0.50 for exact tangent continuity!)
    th_sp, th_lp, th_rp, th_cap, th_ang, th_tip_r = build_finger_contour(thumb_joints, thumb_w, tip_roundness=0.50, is_thumb=True)
    finger_geoms = []
    for fname, joints, widths in fingers:
        sp, lp, rp, cap, ang, tip_r = build_finger_contour(joints, widths, tip_roundness=0.50, is_thumb=False)
        finger_geoms.append((fname, joints, widths, sp, lp, rp, cap, ang, tip_r))

    pinky_rp = finger_geoms[0][5]
    index_lp = finger_geoms[-1][4]

    # Smooth continuous outer palm-left curve directly into thumb outer contour (no sharp corner!)
    th_join = th_lp[5]
    palm_l_smooth = cubic_bezier(
        wrist_l,
        (wrist_l[0] - 4 * wm, wy + 22),
        (th_join[0] + 6 * wm, th_join[1] - 26),
        th_join,
        20,
    )

    # Smooth continuous outer palm-right curve directly into pinky outer contour
    pk_join = pinky_rp[3]
    palm_r_smooth = cubic_bezier(
        wrist_r,
        (wrist_r[0] + 9 * wm, wy + 26),
        (pk_join[0] + 5 * wm, pk_join[1] - 28),
        pk_join,
        20,
    )

    # Smooth concave thumb-index web curve
    web_idx_th = int(len(th_rp) * 0.44)
    web_start = th_rp[web_idx_th]
    web_end = index_lp[3]
    web_ctrl = ((web_start[0] + web_end[0]) * 0.5 + 3 * wm, (web_start[1] + web_end[1]) * 0.5 - 8)
    web_curve = quad_bezier(web_start, web_ctrl, web_end, 16)

    # =========================================================================
    # STEP 1: UNIFIED BASE SKIN SILHOUETTE (PALM + THUMB + 4 SEPARATED FINGERS)
    # =========================================================================
    palm_core = (
        palm_l_smooth
        + th_lp[5:]
        + th_cap
        + list(reversed(th_rp[web_idx_th:]))
        + web_curve
        + [fg[1][0] for fg in reversed(finger_geoms)]
        + [pk_join]
        + list(reversed(palm_r_smooth))
    )
    d.polygon([(x * ss, y * ss) for (x, y) in palm_core], fill=(*pal["skin"], 255))

    # Bridge MCP knuckle arch cleanly (stops ABOVE the finger webs so fingers stay cleanly separated!)
    d.polygon([
        ((wx - 43 * wm) * ss, (wy + 84) * ss),
        ((wx + 50 * wm) * ss, (wy + 84) * ss),
        ((wx + 51 * wm) * ss, (wy + 111) * ss),
        ((wx - 6 * wm) * ss,  (wy + 120) * ss),
        ((wx - 44 * wm) * ss, (wy + 114) * ss),
    ], fill=(*pal["skin"], 255))

    for fname, joints, widths, sp, lp, rp, cap, ang, tip_r in finger_geoms:
        fpoly = [(x * ss, y * ss) for (x, y) in (lp + cap + list(reversed(rp)))]
        d.polygon(fpoly, fill=(*pal["skin"], 255))

    if pose == "holding":
        tpoly = [(x * ss, y * ss) for (x, y) in (th_lp + th_cap + list(reversed(th_rp)))]
        d.polygon(tpoly, fill=(*pal["skin"], 255))

    # =========================================================================
    # STEP 2: PALM PLANES, ANCHORED KNUCKLE SHADING & INTER-DIGITAL VALLEYS
    # =========================================================================
    hand_alpha = im.split()[3]

    def add_soft_shade(mask_draw_fn, color, blur_r, alpha_clip=hand_alpha):
        m = Image.new("L", (W * ss, H * ss), 0)
        mask_draw_fn(ImageDraw.Draw(m))
        if blur_r > 0:
            m = m.filter(ImageFilter.GaussianBlur(radius=blur_r * ss))
        lay = Image.new("RGBA", (W * ss, H * ss), (*color, 255))
        lay.putalpha(Image.fromarray(np.minimum(np.array(m), np.array(alpha_clip))))
        return Image.alpha_composite(im, lay)

    # 2a. Wrist cuff cast shadow
    im = add_soft_shade(
        lambda md: md.polygon([
            ((wx - 50 * wm) * ss, (wy - 14) * ss),
            ((wx + 50 * wm) * ss, (wy - 14) * ss),
            ((wx + 52 * wm) * ss, (wy + 20) * ss),
            ((wx - 52 * wm) * ss, (wy + 20) * ss),
        ], fill=165),
        pal["shade_soft"],
        blur_r=8.0,
    )

    # 2b. Ulnar / hypothenar palm plane shadow (right edge of palm down into pinky/ring)
    im = add_soft_shade(
        lambda md: md.polygon([
            ((wx + 18 * wm) * ss, (wy + 8) * ss),
            ((wx + 62 * wm) * ss, (wy + 8) * ss),
            ((wx + 68 * wm) * ss, (wy + 185) * ss),
            ((wx + 24 * wm) * ss, (wy + 185) * ss),
        ], fill=145),
        pal["shade_soft"],
        blur_r=12.5,
    )

    # 2c. Thenar / thumb-base plane modeling (replaces the old stray floating gray line!)
    def draw_thenar_plane(md):
        md.polygon([
            ((wx - 44 * wm) * ss, (wy + 58) * ss),
            ((wx - 28 * wm) * ss, (wy + 68) * ss),
            ((wx - 34 * wm) * ss, (wy + 114) * ss),
            ((wx - 56 * wm) * ss, (wy + 106) * ss),
        ], fill=115)
    im = add_soft_shade(draw_thenar_plane, pal["shade_soft"], blur_r=7.0)

    # 2d. Central dorsal palm light plane + subtle extensor tendon highlight ridges
    def draw_palm_planes(md):
        md.polygon([
            ((wx - 24 * wm) * ss, (wy + 26) * ss),
            ((wx + 18 * wm) * ss, (wy + 28) * ss),
            ((wx + 14 * wm) * ss, (wy + 98) * ss),
            ((wx - 32 * wm) * ss, (wy + 96) * ss),
        ], fill=110)
        # Subtle knuckle-top highlights anchored at each MCP
        for _, joints, *_ in finger_geoms:
            kx, ky = joints[0]
            md.ellipse(((kx - 6.5 * wm) * ss, (ky - 8.0) * ss, (kx + 4.5 * wm) * ss, (ky + 1.0) * ss), fill=115)
    im = add_soft_shade(draw_palm_planes, pal["highlight"], blur_r=7.5)

    # 2e. Warm rosy blush across MCP knuckle arch & fingertips
    def draw_blush(md):
        md.ellipse(((wx - 48 * wm) * ss, (wy + 88) * ss, (wx + 50 * wm) * ss, (wy + 132) * ss), fill=95)
        for _, _, _, sp, _, _, _, ang, tip_r in finger_geoms:
            tcx, tcy = sp[-1][0] - math.cos(ang) * tip_r * 0.55, sp[-1][1] - math.sin(ang) * tip_r * 0.55
            r_ = tip_r * 1.5
            md.ellipse(((tcx - r_) * ss, (tcy - r_) * ss, (tcx + r_) * ss, (tcy + r_) * ss), fill=105)
        tcx, tcy = th_sp[-1][0] - math.cos(th_ang) * th_tip_r * 0.55, th_sp[-1][1] - math.sin(th_ang) * th_tip_r * 0.55
        r_ = th_tip_r * 1.4
        md.ellipse(((tcx - r_) * ss, (tcy - r_) * ss, (tcx + r_) * ss, (tcy + r_) * ss), fill=100)
    im = add_soft_shade(draw_blush, pal["blush"], blur_r=7.0)

    # 2f. Anchored cylindrical finger shading + PIP/DIP joint shading + inter-digital cleft shadows
    def draw_finger_and_joint_shades(md):
        for _, joints, _, sp, lp, rp, _, _, _ in finger_geoms:
            # Cylindrical right-side shading along finger
            mid = [((lp[i][0] * 0.38 + rp[i][0] * 0.62) * ss, (lp[i][1] * 0.38 + rp[i][1] * 0.62) * ss) for i in range(len(sp))]
            md.polygon(mid + [(x * ss, y * ss) for (x, y) in reversed(rp)], fill=145)
            # Soft anchored PIP joint shadow band
            pip_i = int(len(sp) * 0.41)
            px_, py_ = sp[pip_i]
            md.ellipse(((px_ - 9 * wm) * ss, (py_ - 4.5) * ss, (px_ + 9 * wm) * ss, (py_ + 5.5) * ss), fill=95)
        # Thumb inner shadow
        mid_t = [((th_lp[i][0] * 0.40 + th_rp[i][0] * 0.60) * ss, (th_lp[i][1] * 0.40 + th_rp[i][1] * 0.60) * ss) for i in range(len(th_sp))]
        md.polygon(mid_t + [(x * ss, y * ss) for (x, y) in reversed(th_rp)], fill=135)
    im = add_soft_shade(draw_finger_and_joint_shades, pal["shade_soft"], blur_r=2.5)

    # 2g. Anchored MCP knuckle valley shadows (between adjacent knuckles, grounding the 4 fingers!)
    def draw_mcp_valleys(md):
        for k in range(len(finger_geoms) - 1):
            j_a = finger_geoms[k][1][0]
            j_b = finger_geoms[k + 1][1][0]
            vx = (j_a[0] + j_b[0]) * 0.5
            vy = (j_a[1] + j_b[1]) * 0.5 + 3.0
            md.ellipse(((vx - 5.5 * wm) * ss, (vy - 7.5) * ss, (vx + 5.5 * wm) * ss, (vy + 9.0) * ss), fill=140)
        # Subtle shadow in thumb-index web
        md.ellipse(((web_ctrl[0] - 8 * wm) * ss, (web_ctrl[1] - 7) * ss, (web_ctrl[0] + 8 * wm) * ss, (web_ctrl[1] + 9) * ss), fill=125)
    im = add_soft_shade(draw_mcp_valleys, pal["shade_deep"], blur_r=4.0)

    # =========================================================================
    # STEP 3: ANCHORED CREASES, NAILS & CRISP FULL-SEPARATION FINGER LINEWORK
    # =========================================================================
    d2 = ImageDraw.Draw(im)

    for _, _, _, sp, lp, rp, cap, ang, tip_r in finger_geoms:
        _draw_nail_and_joint_creases(d2, pal, sp, lp, rp, ang, tip_r, ss, is_thumb=False, nail_vis=nail_vis)
    if pose != "holding":
        _draw_nail_and_joint_creases(d2, pal, th_sp, th_lp, th_rp, th_ang, th_tip_r, ss, is_thumb=True, nail_vis=nail_vis)

    # Crisp full-length finger outlines starting near MCP cleft (i=2..3) so fingers NEVER merge into palm!
    f_sh_opaque = tuple(int(pal["skin"][c] * 0.58 + pal["shade_soft"][c] * 0.42) for c in range(3))
    for fname, joints, widths, sp, lp, rp, cap, ang, tip_r in finger_geoms:
        s_i = 2 if fname != "pinky" else 3
        e_i = 2 if fname != "index" else 3
        outline = [(x * ss, y * ss) for (x, y) in (lp[e_i:] + cap + list(reversed(rp[s_i:])))]
        d2.line(outline, fill=(*pal["ink"], 255), width=int(ink_w * ss), joint="curve")

    # For 'holding' pose, draw thumb cleanly in front of curled fingers with soft contact shadow
    if pose == "holding":
        th_sh = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
        ImageDraw.Draw(th_sh).polygon(
            [(x * ss + 3 * ss, y * ss + 5 * ss) for (x, y) in (th_lp[4:] + th_cap + list(reversed(th_rp[4:])))],
            fill=(*pal["shade_deep"], 120),
        )
        th_sh = th_sh.filter(ImageFilter.GaussianBlur(radius=3.2 * ss))
        im = Image.alpha_composite(im, th_sh)
        d2 = ImageDraw.Draw(im)
        d2.polygon([(x * ss, y * ss) for (x, y) in (th_lp[4:] + th_cap + list(reversed(th_rp[4:])))], fill=(*pal["skin"], 255))
        mid_t = [((th_lp[i][0] * 0.45 + th_rp[i][0] * 0.55) * ss, (th_lp[i][1] * 0.45 + th_rp[i][1] * 0.55) * ss) for i in range(4, len(th_sp))]
        d2.polygon(mid_t + [(x * ss, y * ss) for (x, y) in reversed(th_rp[4:])], fill=(*f_sh_opaque, 255))
        _draw_nail_and_joint_creases(d2, pal, th_sp, th_lp, th_rp, th_ang, th_tip_r, ss, is_thumb=True, nail_vis=nail_vis)

    # Continuous left wrist -> smooth thenar curve -> thumb -> thumb tip -> concave web -> index!
    left_full = (
        palm_l_smooth
        + th_lp[5:]
        + th_cap
        + list(reversed(th_rp[web_idx_th:]))
        + (web_curve if pose != "holding" else [])
    )
    d2.line([(x * ss, y * ss) for (x, y) in left_full], fill=(*pal["ink"], 255), width=int(ink_w * ss), joint="curve")

    # Continuous right wrist -> ulnar palm directly into pinky outer edge!
    d2.line([(x * ss, y * ss) for (x, y) in (palm_r_smooth + pinky_rp[3:6])], fill=(*pal["ink"], 255), width=int(ink_w * ss), joint="curve")

    # Downsample cleanly
    out = im.resize((W, H), Image.Resampling.LANCZOS)

    if side == "right":
        out = out.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        wrist_anchor = (W - wx, wy)
    else:
        wrist_anchor = (wx, wy)

    arr = np.array(out)
    ys, xs = np.where(arr[:, :, 3] > 2)
    pad = 8
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(W, int(xs.max()) + pad + 1)
    y1 = min(H, int(ys.max()) + pad + 1)
    cropped = out.crop((x0, y0, x1, y1))

    meta = {
        "character": character,
        "pose": pose,
        "side": side,
        "view": view_desc,
        "finger_count": 5,
        "chirality_verified": True,
        "thumb_side_viewer": "left" if side == "left" else "right",
        "wrist_anchor_local": [round(wrist_anchor[0] - x0, 1), round(wrist_anchor[1] - y0, 1)],
        "w": x1 - x0,
        "h": y1 - y0,
    }
    return cropped, meta


def render_adrian_polaroid_grip_split(canvas_w: int = 360, canvas_h: int = 360, ss: int = 4):
    """
    Aligned split-layer Polaroid grip for Adrian (Scene 1 Shot 1.2 medium & Shot 1.3 CU):
    - BACK layer (behind card): wrist/side-palm + 4 fingers curving behind the Polaroid card edge.
    - FRONT layer (in front of card corner): Adrian's thumb + nail + soft contact shadow gripping the front corner!
    Both layers share the exact same 360x360 canvas so compositing:
        back_layer -> Polaroid card -> front_layer
    wraps Adrian's fingers physically behind the photo with ONLY his thumb in front of the corner.
    """
    pal = PALETTES["adrian"]
    ink_w = 2.6
    W, H = canvas_w, canvas_h

    # Grip orientation: hand enters from lower-right toward upper-left, gripping the bottom-right corner of the card!
    # ---- 1. BACK LAYER: Palm side + 4 fingers behind the Polaroid ----
    back_im = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    bd = ImageDraw.Draw(back_im)

    # Soft darkened skin tone for fingers tucked behind the card (ambient occlusion from card!)
    back_skin = tuple(int(pal["skin"][c] * 0.86 + pal["shade_deep"][c] * 0.14) for c in range(3))

    # Smooth Bezier wrist/lower palm entering from bottom-right
    outer_r = cubic_bezier((330, 358), (324, 286), (308, 222), (282, 174), 22)
    outer_l = cubic_bezier((238, 358), (218, 314), (204, 274), (196, 228), 18)
    top_bridge = cubic_bezier((282, 174), (254, 160), (218, 178), (196, 228), 14)
    wrist_poly = outer_r + top_bridge + list(reversed(outer_l))
    bd.polygon([(x * ss, y * ss) for (x, y) in wrist_poly], fill=(*back_skin, 255))

    # 4 fingers extending behind the Polaroid (tips curl gently behind the card)
    back_fingers = [
        ([(256, 178), (222, 134), (190, 100), (164, 78)],  (28.0, 25.0, 21.8, 17.2)),  # index (uppermost)
        ([(270, 206), (232, 166), (198, 136), (170, 116)], (29.0, 25.8, 22.4, 17.8)),  # middle
        ([(280, 236), (244, 204), (214, 180), (188, 164)], (27.2, 24.2, 21.2, 16.8)),  # ring
        ([(286, 266), (256, 242), (232, 224), (212, 212)], (24.0, 21.4, 18.8, 15.0)),  # pinky
    ]
    for joints, widths in back_fingers:
        sp, lp, rp, cap, ang, tip_r = build_finger_contour(joints, widths, tip_roundness=0.50)
        fpoly = [(x * ss, y * ss) for (x, y) in (lp + cap + list(reversed(rp)))]
        bd.polygon(fpoly, fill=(*back_skin, 255))
        bd.line([(x * ss, y * ss) for (x, y) in (lp[3:] + cap + list(reversed(rp[3:])))], fill=(*pal["ink"], 255), width=int(ink_w * ss), joint="curve")

    bd.line([(x * ss, y * ss) for (x, y) in outer_r], fill=(*pal["ink"], 255), width=int(ink_w * ss), joint="curve")
    bd.line([(x * ss, y * ss) for (x, y) in outer_l], fill=(*pal["ink"], 255), width=int(ink_w * ss), joint="curve")

    back_out = back_im.resize((W, H), Image.Resampling.LANCZOS)

    # ---- 2. FRONT LAYER: Thumb + Thenar Pad + Contact Shadow IN FRONT of Card Corner ----
    front_im = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))

    # NOTE: Because thumb goes UP-LEFT, tangent=(tx<0, ty<0), so normal (-ty, tx) points UP-RIGHT (rp is lower-left, lp is upper-right)
    thumb_joints = [
        (256, 282),
        (224, 236),
        (194, 198),
        (160, 172),
    ]
    thumb_w = (44.0, 36.0, 30.0, 23.0)
    th_sp, th_lp, th_rp, th_cap, th_ang, th_tip_r = build_finger_contour(thumb_joints, thumb_w, tip_roundness=0.50, is_thumb=True)

    # Check which side (lp vs rp) is upper-right (higher x) vs lower-left (lower x)
    if th_lp[4][0] < th_rp[4][0]:
        lo_pts, hi_pts = th_lp, th_rp
    else:
        lo_pts, hi_pts = th_rp, th_lp

    # Smooth thenar base connecting cleanly to lower-right wrist (zero twist / bowtie!)
    th_base_lo = cubic_bezier((242, 358), (226, 326), (218, 294), lo_pts[4], 16)
    th_base_hi = cubic_bezier((318, 358), (308, 314), (292, 274), hi_pts[4], 16)
    # Cap runs from lp[-1] -> rp[-1]; match direction cleanly
    cap_ordered = th_cap if lo_pts is th_lp else list(reversed(th_cap))
    thumb_full_poly = th_base_lo + lo_pts[4:] + cap_ordered + list(reversed(hi_pts[4:])) + list(reversed(th_base_hi))

    # 2a. Soft contact shadow cast by thumb onto the white Polaroid border underneath
    sh_im = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    ImageDraw.Draw(sh_im).polygon(
        [((x - 6) * ss, (y + 8) * ss) for (x, y) in thumb_full_poly],
        fill=(48, 36, 30, 95),
    )
    sh_im = sh_im.filter(ImageFilter.GaussianBlur(radius=6.0 * ss))
    front_im = Image.alpha_composite(front_im, sh_im)

    # 2b. Solid thumb + thenar pad skin silhouette
    fd = ImageDraw.Draw(front_im)
    fd.polygon([(x * ss, y * ss) for (x, y) in thumb_full_poly], fill=(*pal["skin"], 255))

    # Alpha-clipped shading on thumb (upper highlight, lower shadow plane)
    th_alpha = Image.new("L", (W * ss, H * ss), 0)
    ImageDraw.Draw(th_alpha).polygon([(x * ss, y * ss) for (x, y) in thumb_full_poly], fill=255)

    def add_th_shade(draw_fn, color, blur_r):
        nonlocal front_im
        m = Image.new("L", (W * ss, H * ss), 0)
        draw_fn(ImageDraw.Draw(m))
        m = m.filter(ImageFilter.GaussianBlur(radius=blur_r * ss))
        lay = Image.new("RGBA", (W * ss, H * ss), (*color, 255))
        lay.putalpha(Image.fromarray(np.minimum(np.array(m), np.array(th_alpha))))
        front_im = Image.alpha_composite(front_im, lay)

    # Lower-left shadow plane along underside of thumb
    add_th_shade(
        lambda md: md.polygon(
            [((lo_pts[i][0] * 0.62 + hi_pts[i][0] * 0.38) * ss, (lo_pts[i][1] * 0.62 + hi_pts[i][1] * 0.38) * ss) for i in range(len(th_sp))]
            + [(x * ss, y * ss) for (x, y) in reversed(lo_pts)],
            fill=150,
        ),
        pal["shade_soft"],
        blur_r=3.5,
    )
    # Warm dorsal highlight along upper-right ridge of thumb
    add_th_shade(
        lambda md: md.ellipse((186 * ss, 180 * ss, 260 * ss, 256 * ss), fill=105),
        pal["highlight"],
        blur_r=8.0,
    )

    fd2 = ImageDraw.Draw(front_im)
    _draw_nail_and_joint_creases(fd2, pal, th_sp, th_lp, th_rp, th_ang, th_tip_r, ss, is_thumb=True, nail_vis=1.0)
    fd2.line([(x * ss, y * ss) for (x, y) in thumb_full_poly], fill=(*pal["ink"], 255), width=int(ink_w * ss), joint="curve")

    front_out = front_im.resize((W, H), Image.Resampling.LANCZOS)
    return back_out, front_out


def main():
    poses = ["pinch_chest", "relaxed", "holding", "reaching"]
    manifest = {
        "standard": "Permanent Illustrated 5-Finger Hand Library v3 (natural 1:1 finger-to-palm proportions, clearly separated 4 fingers + anatomical thumb, contoured nails with specular gleam, anchored MCP/PIP/DIP knuckle shading & creases, sculpted palm planes, plus split-layer Adrian Polaroid grip)",
        "parts": {},
    }

    rendered = {}
    for char in ["elena", "adrian"]:
        for pose in poses:
            side = "left"
            key = f"{char}_{pose}_{side}"
            img, meta = render_illustrated_hand(char, pose, side=side)
            out_path = LIB_DIR / f"{key}.png"
            img.save(out_path)
            meta["file"] = f"hand_library/{key}.png"
            manifest["parts"][key] = meta
            rendered[(char, pose)] = img
            print(f"Built {out_path.name}: {img.size} (chirality={side}, thumb={meta['thumb_side_viewer']})")

        img_r, meta_r = render_illustrated_hand(char, "holding", side="right")
        key_r = f"{char}_holding_right"
        out_r = LIB_DIR / f"{key_r}.png"
        img_r.save(out_r)
        meta_r["file"] = f"hand_library/{key_r}.png"
        manifest["parts"][key_r] = meta_r

    # Build aligned split-layer Adrian Polaroid grip (back fingers + front thumb)
    grip_back, grip_front = render_adrian_polaroid_grip_split()
    grip_back.save(LIB_DIR / "adrian_polaroid_grip_back.png")
    grip_front.save(LIB_DIR / "adrian_polaroid_grip_front.png")
    manifest["parts"]["adrian_polaroid_grip_back"] = {
        "character": "adrian", "pose": "polaroid_grip_back", "side": "left",
        "file": "hand_library/adrian_polaroid_grip_back.png", "w": grip_back.width, "h": grip_back.height,
    }
    manifest["parts"]["adrian_polaroid_grip_front"] = {
        "character": "adrian", "pose": "polaroid_grip_front", "side": "left",
        "file": "hand_library/adrian_polaroid_grip_front.png", "w": grip_front.width, "h": grip_front.height,
    }
    print(f"Built adrian_polaroid_grip_back.png & adrian_polaroid_grip_front.png: {grip_back.size}")

    (LIB_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2))

    # Build LARGE-SCALE QA close-up sheet (neutral studio + in-scene dark moody background)
    cell_w, cell_h = 440, 480
    sheet = Image.new("RGB", (cell_w * 4, cell_h * 2 + 70), (235, 238, 242))
    sd = ImageDraw.Draw(sheet)

    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        font_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 16)
    except Exception:
        font_title = ImageFont.load_default()
        font_lbl = ImageFont.load_default()

    sd.rectangle((0, 0, sheet.width, 70), fill=(30, 36, 48))
    sd.text((24, 22), "HAND-POSE LIBRARY v3 QA SHEET (NATURAL PROPORTIONS, SEPARATED FINGERS, NAILS & KNUCKLES)", fill=(242, 240, 234), font=font_title)

    for r_idx, char in enumerate(["elena", "adrian"]):
        for c_idx, pose in enumerate(poses):
            x0 = c_idx * cell_w
            y0 = 70 + r_idx * cell_h
            sd.rectangle((x0, y0, x0 + cell_w // 2, y0 + cell_h), fill=(232, 235, 239))
            sd.rectangle((x0 + cell_w // 2, y0, x0 + cell_w, y0 + cell_h), fill=(38, 48, 66))
            sd.rectangle((x0, y0, x0 + cell_w, y0 + cell_h), outline=(120, 128, 140), width=2)

            im_h = rendered[(char, pose)]
            scale = min((cell_w - 60) / im_h.width, (cell_h - 90) / im_h.height)
            im_big = im_h.resize((int(im_h.width * scale), int(im_h.height * scale)), Image.Resampling.LANCZOS)
            px = x0 + (cell_w - im_big.width) // 2
            py = y0 + 52 + (cell_h - 70 - im_big.height) // 2
            sheet.paste(im_big, (px, py), im_big)

            sd.rectangle((x0 + 10, y0 + 10, x0 + cell_w - 10, y0 + 42), fill=(24, 28, 36))
            sd.text((x0 + 20, y0 + 17), f"{char.upper()} — {pose} (L-hand, 5f)", fill=(248, 226, 185), font=font_lbl)

    qa_path = LIB_DIR / "hand_library_qa_sheet.jpg"
    sheet.save(qa_path, quality=95)
    print(f"Saved {qa_path}")


if __name__ == "__main__":
    main()
