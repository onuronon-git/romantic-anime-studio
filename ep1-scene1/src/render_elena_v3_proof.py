#!/usr/bin/env python3
"""
Render the 12.0s 1920x1080 @ 24fps Path B v2 Proof Test video for Elena.
Fixes all animation, compositing, lighting, and timing defects from v1:
- Defect 2: Rain streaks composited ONLY on background (100% masked out over character).
- Defect 3: Blink variants ('natural' downward arc mid-turn/pause, 'sad_slow' heavy lids in hold).
- Defect 6: Extended 2.5D head turn (-32 deg -> +0.8 deg with overshoot settle).
- Defect 8: 3 independent 2nd-order spring oscillators for hair_side_l, hair_side_r, hair_back
            + vertical bangs bounce + strand-tip separation.
- Defect 12: Quick eye saccades (~100ms flick + settle) + micro gaze drift in hold.
- Defect 13: Ease-in-out head turn with overshoot settle, arm gesture anticipation + follow-through,
             irregular natural breathing, smooth ease-in-out camera push-in.
- Defect 14: Warm golden station rim light on hair/right shoulder, cool-warm ambient grade,
             slightly crisper bokeh BG (radius 6.2), unified cinematic grade & vignette.
"""

import json
import math
import subprocess
import time
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

from rig_engine import ElenaRig

ROOT = Path("/home/hatch/workspace/romantic-anime/ep1-scene1")
BG_PATH = ROOT / "assets" / "bg_rainy_station_bokeh.jpg"
RHUBARB_PATH = ROOT / "audio" / "elena_lipsync_rhubarb.json"
AUDIO_MIX_PATH = ROOT / "audio" / "elena_mix_12s.wav"
QA_DIR = ROOT / "qa"
QA_DIR.mkdir(parents=True, exist_ok=True)

OUT_W, OUT_H = 1920, 1080
FPS = 24
DURATION = 12.0
N_FRAMES = int(DURATION * FPS)  # 288 frames


def smoothstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def smootherstep(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def interp_keys(t: float, keys: list) -> float:
    if t <= keys[0][0]:
        return float(keys[0][1])
    if t >= keys[-1][0]:
        return float(keys[-1][1])
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]
        t1, v1 = keys[i + 1]
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            return float(v0 + (v1 - v0) * smootherstep(u))
    return float(keys[-1][1])


def blink_pulse(t: float, center: float, half_close: float = 0.08, hold: float = 0.03, half_open: float = 0.12) -> float:
    t_start = center - half_close - hold * 0.5
    t_c1 = center - hold * 0.5
    t_c2 = center + hold * 0.5
    t_end = center + hold * 0.5 + half_open
    if t <= t_start or t >= t_end:
        return 0.0
    if t < t_c1:
        return smoothstep((t - t_start) / max(1e-6, t_c1 - t_start))
    if t <= t_c2:
        return 1.0
    return 1.0 - smoothstep((t - t_c2) / max(1e-6, t_end - t_c2))


RHUBARB_MAP = {
    "A": ("closed", 0.04),
    "B": ("EE",     0.40),
    "C": ("EE",     0.64),
    "D": ("AA",     1.00),
    "E": ("OO",     0.70),
    "F": ("OO",     0.54),
    "G": ("FV",     0.22),
    "H": ("L",      0.58),
    "X": ("rest",   0.00),
}


def get_rhubarb_viseme(t: float, cues: list, mouth_form: float):
    code = "X"
    for c in cues:
        if c["start"] <= t < c["end"]:
            code = c["value"]
            break

    def resolve(rc: str):
        vname, mopen = RHUBARB_MAP.get(rc, ("rest", 0.0))
        if vname == "rest":
            vname = "smile_hesitant" if mouth_form > 0.15 else "rest_sad"
        return vname, mopen

    vname, mopen = resolve(code)
    weights = {vname: 1.0}
    xfade = 0.028  # Smooth ~0.7 frame crossfade, strictly within +-1 frame of Rhubarb cue!
    for idx, c in enumerate(cues):
        if c["start"] <= t < c["end"]:
            if idx > 0 and (t - c["start"]) < xfade:
                prev_v, prev_o = resolve(cues[idx - 1]["value"])
                if prev_v != vname:
                    alpha = smoothstep((t - c["start"]) / xfade)
                    weights = {vname: alpha, prev_v: 1.0 - alpha}
                    mopen = mopen * alpha + prev_o * (1.0 - alpha)
            break

    return vname, weights, float(mopen)


def prepare_background() -> np.ndarray:
    """Load rainy station bokeh bg with slightly crisper cinematic DoF (radius 6.2)."""
    bg = Image.open(BG_PATH).convert("RGB")
    bw, bh = int(OUT_W * 1.22), int(OUT_H * 1.22)
    bg = bg.resize((bw, bh), Image.Resampling.LANCZOS)
    # Defect 14: slightly less blurred than v1 (6.2 vs 9.5) so station depth & bokeh read clearly
    bg = bg.filter(ImageFilter.GaussianBlur(radius=6.2))
    arr = np.array(bg, dtype=np.float32) / 255.0
    arr = np.clip(arr * 0.88 + 0.02, 0.0, 1.0)
    return arr


def crop_zoom_bg(bg_arr: np.ndarray, bg_zoom: float, pan_x: float = 0.0, pan_y: float = 0.0) -> np.ndarray:
    bh, bw, _ = bg_arr.shape
    crop_w = int(round(bw / bg_zoom))
    crop_h = int(round(bh / bg_zoom))
    cx = bw * 0.5 + pan_x
    cy = bh * 0.5 + pan_y
    x0 = int(max(0, min(bw - crop_w, round(cx - crop_w * 0.5))))
    y0 = int(max(0, min(bh - crop_h, round(cy - crop_h * 0.5))))
    sub = bg_arr[y0 : y0 + crop_h, x0 : x0 + crop_w]
    im = Image.fromarray((sub * 255.0).astype(np.uint8), "RGB").resize((OUT_W, OUT_H), Image.Resampling.BILINEAR)
    return np.array(im, dtype=np.float32) / 255.0


def build_bg_rain(t: float) -> np.ndarray:
    """Atmospheric rain streaks strictly for the BACKGROUND layer (NEVER over character!)."""
    im = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(48):
        seed_x = ((i * 293 + 71) % OUT_W)
        speed = 740.0 + (i % 5) * 185.0
        y = ((i * 173 + t * speed) % (OUT_H + 180)) - 90
        x = (seed_x - t * 95.0 - (y * 0.10)) % (OUT_W + 100) - 50
        length = 40 + (i % 4) * 18
        alpha = 20 + (i % 3) * 11
        d.line([(x, y), (x - length * 0.11, y + length)], fill=(195, 215, 245, alpha), width=2)
    im = im.filter(ImageFilter.GaussianBlur(radius=1.1))
    return np.array(im, dtype=np.float32) / 255.0


def apply_rim_and_grade(char_premul: np.ndarray, char_grade: np.ndarray, right_light_field: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Defect 14 + Round 2 #6: Apply cool-evening/warm-right ambient grade + clearly readable
    warm golden-amber station rim light along Elena's viewer-right hair & shoulder silhouette!
    """
    char_a = char_premul[:, :, 3]
    char_rgb = char_premul[:, :, :3] * char_grade

    # Layer 1: Crisp bright golden rim along the immediate right-facing silhouette edge (hair + shoulder)
    shifted_r1 = np.empty_like(char_a)
    shifted_r1[:, :-10] = char_a[:, 10:]
    shifted_r1[:, -10:] = 0.0
    edge_crisp = np.clip(char_a - shifted_r1, 0.0, 1.0)
    edge_crisp = ndimage.gaussian_filter(edge_crisp, sigma=1.6) * char_a

    # Layer 2: Soft warm station-light wrap blooming gently inward onto right hair & shoulder
    shifted_r2 = np.empty_like(char_a)
    shifted_r2[:, :-20] = char_a[:, 20:]
    shifted_r2[:, -20:] = 0.0
    edge_wrap = np.clip(char_a - shifted_r2, 0.0, 1.0)
    edge_wrap = ndimage.gaussian_filter(edge_wrap, sigma=5.5) * char_a

    rim_crisp = edge_crisp * right_light_field
    rim_wrap = edge_wrap * right_light_field

    rim_color_bright = np.array([1.00, 0.80, 0.44], dtype=np.float32)
    rim_color_wrap = np.array([1.00, 0.72, 0.36], dtype=np.float32)
    char_rgb = np.clip(
        char_rgb
        + rim_crisp[:, :, None] * rim_color_bright[None, None, :] * 0.88
        + rim_wrap[:, :, None] * rim_color_wrap[None, None, :] * 0.30,
        0.0, 1.0,
    )
    return char_rgb, char_a[:, :, None]


def evaluate_timeline(cues: list) -> list:
    frames = []
    dt = 1.0 / FPS

    # 3 independent 2nd-order damped spring oscillators for hair physics (Defect 8)
    sw_l_p, sw_l_v = 0.0, 0.0
    sw_r_p, sw_r_v = 0.0, 0.0
    sw_b_p, sw_b_v = 0.0, 0.0
    bg_p, bg_v = 0.0, 0.0
    prev_hx = -32.0
    prev_hy = 8.0
    prev_lean = -0.18

    for f in range(N_FRAMES):
        t = f / FPS

        # 1. Head turn: starts at -32 deg (Defect 6), eyes flick FIRST at 1.00s,
        #    ease-in-out turn with subtle +2.8 deg overshoot & settle (Defect 13)
        head_angle_x = interp_keys(t, [
            (0.00, -32.0),
            (1.26, -32.0),
            (2.38,   3.0),   # Subtle overshoot past center
            (2.92,   0.4),   # Soft natural settle
            (4.55,  -2.2),
            (6.50,   1.8),
            (8.40,   3.2),
            (10.5,   1.6),
            (12.0,   1.8),
        ])
        head_angle_y = interp_keys(t, [
            (0.00,  8.0),
            (1.25,  7.5),
            (2.40,  1.0),
            (4.55,  3.8),
            (6.50, -1.2),
            (8.90,  2.2),
            (12.0,  1.4),
        ])
        head_tilt = interp_keys(t, [
            (0.00, -3.5),
            (1.28, -3.5),
            (2.42,  1.4),   # Slight overshoot
            (2.95,  0.5),
            (4.60, -1.2),
            (6.60,  1.8),
            (9.20,  5.2),
            (12.0,  4.6),
        ])

        # 2. Eye gaze with quick saccades (~100ms flick + settle) & micro gaze drift in hold (Defect 12!)
        base_gaze_x = interp_keys(t, [
            (0.00, -0.78),
            (1.00, -0.76),
            (1.12,  0.48),   # Sharp 120ms saccade toward viewer BEFORE head turns!
            (1.28,  0.40),   # Quick saccade settle
            (2.45,  0.00),   # Dead-on viewer as head arrives
            (4.32,  0.00),
            (4.44, -0.16),   # Quick vulnerable glance during pause
            (5.02, -0.14),
            (5.14,  0.02),   # Quick saccade back to camera
            (5.30,  0.00),
            (12.0,  0.00),
        ])
        base_gaze_y = interp_keys(t, [
            (0.00,  0.32),
            (1.00,  0.30),
            (1.13,  0.00),   # Saccade snaps up to eye level
            (4.32,  0.02),
            (4.45,  0.22),   # Vulnerable downward glance during pause
            (5.02,  0.20),
            (5.15, -0.02),
            (9.20,  0.06),
            (12.0,  0.04),
        ])
        # Subtle organic micro gaze drift during silent hold (7.2s..12.0s) so eyes stay alive
        hold_w = smoothstep((t - 7.2) / 0.8)
        micro_x = hold_w * (0.045 * math.sin(2.0 * math.pi * 0.37 * t) + 0.025 * math.sin(2.0 * math.pi * 0.83 * t + 0.9))
        micro_y = hold_w * (0.032 * math.sin(2.0 * math.pi * 0.29 * t + 1.4))
        eye_gaze_x = max(-1.0, min(1.0, base_gaze_x + micro_x))
        eye_gaze_y = max(-1.0, min(1.0, base_gaze_y + micro_y))

        # 3. Blink variants (Defect 3!):
        #    - Mid-turn blink (1.85s): 'natural' (downward arc)
        #    - Pause blink (4.55s): 'natural' (downward arc)
        #    - Silent hold tender blink (9.15s): 'sad_slow' (heavy slow lids, NOT happy arc!)
        b1 = blink_pulse(t, center=1.85, half_close=0.075, hold=0.035, half_open=0.115)
        b2 = blink_pulse(t, center=4.55, half_close=0.080, hold=0.035, half_open=0.120)
        b3 = blink_pulse(t, center=9.15, half_close=0.17,  hold=0.12,  half_open=0.25)
        blink = max(b1, b2, b3)
        blink_style = "sad_slow" if b3 >= max(b1, b2) and b3 > 0.01 else "natural"

        # 4. Emotional expression arc: Sad/Worried -> Vulnerable -> Hesitant Hope
        brow_angle = interp_keys(t, [
            (0.00, -0.82),
            (2.40, -0.76),
            (4.30, -0.60),
            (5.30, -0.32),
            (6.80, -0.08),
            (8.60,  0.04),
            (12.0,  0.04),
        ])
        brow_raise = interp_keys(t, [
            (0.00,  0.12),
            (1.25,  0.22),
            (2.60,  0.16),
            (4.80,  0.28),
            (6.80,  0.18),
            (9.00,  0.08),
            (12.0,  0.08),
        ])
        brow_shape = interp_keys(t, [
            (0.00,  0.10),
            (4.50,  0.18),
            (8.50,  0.05),
            (12.0,  0.05),
        ])
        mouth_form = interp_keys(t, [
            (0.00, -0.72),
            (2.50, -0.58),
            (4.30, -0.28),
            (5.40,  0.16),
            (6.90,  0.62),
            (9.00,  0.72),
            (12.0,  0.70),
        ])

        # 5. Body lean, shoulder elevation, and hand-to-cardigan gesture
        #    Defect 13: anticipation dip (2.75..3.10s) + overshoot follow-through settle (4.65 -> 5.15s)
        body_lean = interp_keys(t, [
            (0.00, -0.20),
            (2.40, -0.03),
            (4.70,  0.06),
            (7.50,  0.04),
            (12.0,  0.02),
        ])
        arm_gesture = interp_keys(t, [
            (0.00,  0.00),
            (2.75,  0.00),
            (3.08,  0.04),   # Subtle anticipation start
            (4.62,  0.98),   # Hand rises & gently overshoots onto cardigan lapel
            (5.15,  0.91),   # Soft follow-through settle
            (7.60,  0.89),
            (9.80,  0.78),   # Slight tender relaxation in silent hold
            (12.0,  0.76),
        ])
        shoulder = interp_keys(t, [
            (0.00,  0.00),
            (2.72,  0.00),
            (3.02, -0.08),   # Anticipation shoulder dip before lifting!
            (4.55,  0.72),   # Shoulder rises with arm
            (5.15,  0.62),   # Follow-through settle
            (7.60,  0.56),
            (9.80,  0.42),
            (12.0,  0.40),
        ])

        # 6. Irregular natural breathing (Defect 13: multi-harmonic + pre-speech intakes, NOT metronome!)
        breath_base = (
            0.44
            + 0.28 * math.sin(2.0 * math.pi * 0.21 * t - 0.7)
            + 0.14 * math.sin(2.0 * math.pi * 0.13 * t + 1.2)
            + 0.06 * math.sin(2.0 * math.pi * 0.34 * t + 2.3)
        )
        breath_intake = (
            0.26 * math.exp(-((t - 2.38) / 0.42) ** 2)
            + 0.24 * math.exp(-((t - 4.86) / 0.38) ** 2)
        )
        breath = max(0.0, min(1.0, breath_base + breath_intake))

        # 7. Independent 2nd-order damped spring physics for hair (Defect 8!)
        hx_vel = (head_angle_x - prev_hx) / dt
        hy_vel = (head_angle_y - prev_hy) / dt
        lean_vel = (body_lean - prev_lean) / dt
        prev_hx, prev_hy, prev_lean = head_angle_x, head_angle_y, body_lean

        breeze_l = 0.08 * math.sin(2.0 * math.pi * 0.33 * t) + 0.04 * math.sin(2.0 * math.pi * 0.76 * t + 0.4)
        breeze_r = 0.08 * math.sin(2.0 * math.pi * 0.37 * t + 1.1) + 0.04 * math.sin(2.0 * math.pi * 0.81 * t + 2.0)
        breeze_b = 0.06 * math.sin(2.0 * math.pi * 0.29 * t + 2.2)

        drive_l = -0.020 * hx_vel - 0.32 * lean_vel + breeze_l
        drive_r = -0.022 * hx_vel - 0.34 * lean_vel + breeze_r
        drive_b = -0.017 * hx_vel - 0.26 * lean_vel + breeze_b

        # Left side lock (stiffness=20, damping=3.8 -> lively overshoot settle)
        sw_l_v += (20.0 * (drive_l - sw_l_p) - 3.8 * sw_l_v) * dt
        sw_l_p += sw_l_v * dt
        # Right side lock (stiffness=24, damping=4.3 -> slightly different phase!)
        sw_r_v += (24.0 * (drive_r - sw_r_p) - 4.3 * sw_r_v) * dt
        sw_r_p += sw_r_v * dt
        # Back hair (heavier mass: stiffness=16, damping=3.6 -> longer lag)
        sw_b_v += (16.0 * (drive_b - sw_b_p) - 3.6 * sw_b_v) * dt
        sw_b_p += sw_b_v * dt
        # Bangs vertical bounce (driven by head pitch velocity + breath)
        bg_drive = -0.018 * hy_vel + 0.12 * math.sin(2.0 * math.pi * 0.42 * t)
        bg_v += (32.0 * (bg_drive - bg_p) - 5.2 * bg_v) * dt
        bg_p += bg_v * dt

        hair_sway_l = max(-1.0, min(1.0, sw_l_p))
        hair_sway_r = max(-1.0, min(1.0, sw_r_p))
        hair_sway_back = max(-1.0, min(1.0, sw_b_p))
        hair_sway = 0.5 * (hair_sway_l + hair_sway_r)
        bangs_bounce = max(-1.0, min(1.0, bg_p))

        # 8. Rhubarb Lip Sync viseme lookup
        viseme_name, mouth_weights, mouth_open = get_rhubarb_viseme(t, cues, mouth_form)

        # 9. Smooth ease-in-out camera push-in (Defect 13: slow start & slow end!)
        cam_u = smootherstep(t / DURATION)
        cam_zoom = 1.0 + 0.24 * cam_u
        cam_cx = 432.0 + interp_keys(t, [(0.0, -14.0), (2.6, 0.0), (12.0, 4.0)])
        cam_cy = 406.0 - 46.0 * cam_u

        frames.append({
            "frame": f,
            "time_s": round(t, 4),
            "camera": {
                "zoom": round(cam_zoom, 4),
                "cx": round(cam_cx, 2),
                "cy": round(cam_cy, 2),
            },
            "params": {
                "head_angle_x": round(head_angle_x, 3),
                "head_angle_y": round(head_angle_y, 3),
                "head_tilt": round(head_tilt, 3),
                "eye_gaze_x": round(eye_gaze_x, 3),
                "eye_gaze_y": round(eye_gaze_y, 3),
                "eye_blink_l": round(blink, 3),
                "eye_blink_r": round(blink, 3),
                "blink_style": blink_style,
                "eye_wide": 0.0,
                "brow_raise": round(brow_raise, 3),
                "brow_angle": round(brow_angle, 3),
                "brow_shape": round(brow_shape, 3),
                "blush_amount": 0.0,
                "tearful_amount": 0.0,
                "furrow_amount": 0.0,
                "lip_tremble": 0.0,
                "mouth_viseme": viseme_name,
                "mouth_open": round(mouth_open, 3),
                "mouth_form": round(mouth_form, 3),
                "body_lean": round(body_lean, 3),
                "shoulder": round(shoulder, 3),
                "arm_gesture": round(arm_gesture, 3),
                "hair_sway": round(hair_sway, 4),
                "hair_sway_l": round(hair_sway_l, 4),
                "hair_sway_r": round(hair_sway_r, 4),
                "hair_sway_back": round(hair_sway_back, 4),
                "hair_bangs_bounce": round(bangs_bounce, 4),
                "breath": round(breath, 3),
            },
            "mouth_weights": {k: round(v, 3) for k, v in mouth_weights.items()},
        })
    return frames


def build_contact_sheet(qa_paths: list, out_path: Path, cols: int = 4):
    """Build clean contact sheet from selected QA frames."""
    tw, th = 480, 270
    rows = math.ceil(len(qa_paths) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * th), (16, 18, 24))
    for i, p in enumerate(qa_paths):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sheet.save(out_path, quality=92)
    print(f"Saved contact sheet: {out_path} ({cols}x{rows})")


def main():
    t0 = time.time()
    rig = ElenaRig()
    rig.export_rig_json(ROOT / "rig.json")

    rhubarb = json.loads(RHUBARB_PATH.read_text())
    cues = rhubarb.get("mouthCues", [])
    timeline = evaluate_timeline(cues)

    (ROOT / "animation_timeline.json").write_text(json.dumps({
        "fps": FPS,
        "duration_s": DURATION,
        "frame_count": N_FRAMES,
        "resolution": [OUT_W, OUT_H],
        "rhubarb_source": "audio/elena_lipsync_rhubarb.json",
        "frames": timeline,
    }, indent=2))
    print(f"Prepared {len(timeline)} frames of v2 animation timeline")

    bg_master = prepare_background()

    out_mp4 = ROOT / "elena_proof_v3_12s.mp4"
    ff_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", str(AUDIO_MIX_PATH),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    # Precompute vignette, ambient grade & warm right-side station rim light field (Defect 14!)
    yy, xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    nx = (xx / OUT_W - 0.5) * 2.0
    ny = (yy / OUT_H - 0.5) * 2.0
    vig = np.clip(1.0 - 0.24 * (nx * nx + ny * ny), 0.70, 1.0)[:, :, None]

    # Cool evening blue-slate on viewer-left -> warm station light bounce on viewer-right
    grade_r = (0.91 + 0.09 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    grade_g = (0.94 + 0.03 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    grade_b = (1.03 - 0.07 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    char_grade = np.concatenate([grade_r, grade_g, grade_b], axis=2)

    # Warm golden rim light field strongest on viewer-right hair & right shoulder (Round 2 #6)
    right_light_field = np.clip((nx - 0.02) / 0.24, 0.0, 1.0) * np.clip((1.35 - ny) / 1.45, 0.65, 1.0)

    base_scale = 1.48
    saved_qa = []

    for idx, fd in enumerate(timeline):
        t = fd["time_s"]
        cam = fd["camera"]
        params = fd["params"]
        mweights = fd["mouth_weights"]

        # 1. Background + BG-ONLY rain streaks (Defect 2: ZERO rain over character!)
        bg_zoom = 1.02 + 0.14 * (cam["zoom"] - 1.0) / 0.24
        bg = crop_zoom_bg(bg_master, bg_zoom, pan_x=-12.0 * (t / DURATION), pan_y=-6.0 * (t / DURATION))
        rain = build_bg_rain(t)
        ra = rain[:, :, 3:4]
        bg = rain[:, :, :3] * ra + bg * (1.0 - ra)

        # 2. Render character
        char_premul = rig.render_character(
            params=params,
            out_w=OUT_W,
            out_h=OUT_H,
            cam_cx=cam["cx"],
            cam_cy=cam["cy"],
            cam_scale=base_scale * cam["zoom"],
            mouth_weights=mweights,
        )

        # 3. Warm rim light + cool-warm ambient color integration (Defect 14)
        char_rgb, char_a = apply_rim_and_grade(char_premul, char_grade, right_light_field)

        # 4. Composite character OVER rainy background (so rain is 100% behind Elena!)
        comp = char_rgb + bg * (1.0 - char_a)

        # 5. Unified subtle cinematic color grade + soft vignette
        comp = np.clip(comp * vig, 0.0, 1.0)
        # Gentle filmic S-curve contrast touch
        comp = np.clip(comp * 0.96 + (comp * comp * (3.0 - 2.0 * comp)) * 0.04, 0.0, 1.0)
        rgb_u8 = (comp * 255.0 + 0.5).astype(np.uint8)

        proc.stdin.write(rgb_u8.tobytes())

        if idx % 12 == 0 or idx == N_FRAMES - 1:
            label_t = 12.0 if idx == N_FRAMES - 1 else (idx / FPS)
            qa_path = QA_DIR / f"frame_{label_t:04.1f}s.png"
            Image.fromarray(rgb_u8, "RGB").save(qa_path)
            saved_qa.append(qa_path)

        if idx % 48 == 0 or idx == N_FRAMES - 1:
            print(f"  Frame {idx + 1}/{N_FRAMES} (t={t:.2f}s, vis={params['mouth_viseme']}, hx={params['head_angle_x']:.1f}°, blink={params['eye_blink_l']:.2f}/{params['blink_style']}, arm={params['arm_gesture']:.2f}) [{time.time() - t0:.1f}s]")

    proc.stdin.close()
    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed ({ret}):\n{stderr_out}")

    # Build 16-frame contact sheet (every 0.5s or 12 key frames spanning 0..12s)
    # Pick 16 representative frames (every 0.5s from key beats: 0.0, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 7.0, 9.0, 10.5, 12.0)
    pick_ts = [0.0, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 7.0, 9.0, 10.5, 12.0]
    pick_paths = [QA_DIR / f"frame_{pt:04.1f}s.png" for pt in pick_ts if (QA_DIR / f"frame_{pt:04.1f}s.png").exists()]
    build_contact_sheet(pick_paths, ROOT / "qa_contact_sheet.jpg", cols=4)

    # Build mandatory 200%+ full-res CLOSE-UP QA SHEET (ep1-scene1/closeup_qa_sheet.jpg)
    # Panel 1: Barrette at neutral (200% crop from frame_06.0s)
    # Panel 2: Barrette at max head yaw ~32deg (200% crop from frame_00.0s)
    # Panel 3: Fingers at cloth-pinch moment (200% crop from frame_06.0s)
    # Panel 4: Hand library poses overview (neutral + in-scene)
    f_neutral = Image.open(QA_DIR / "frame_06.0s.png").convert("RGB")
    f_yaw = Image.open(QA_DIR / "frame_00.0s.png").convert("RGB")
    lib_qa = Image.open(ROOT / "hand_library" / "hand_library_qa_sheet.jpg").convert("RGB")

    # Exact crop boxes on 1920x1080 frame (each ~320x240 -> scaled 2.5x to 800x600 for 250% inspection!)
    crop_barrette_neutral = f_neutral.crop((610, 120, 930, 360)).resize((800, 600), Image.Resampling.LANCZOS)
    crop_barrette_yaw = f_yaw.crop((580, 130, 900, 370)).resize((800, 600), Image.Resampling.LANCZOS)
    crop_fingers_pinch = f_neutral.crop((750, 705, 1110, 975)).resize((800, 600), Image.Resampling.LANCZOS)
    lib_panel = lib_qa.resize((800, 600), Image.Resampling.LANCZOS)

    qa_sheet = Image.new("RGB", (1640, 1310), (24, 28, 36))
    qd = ImageDraw.Draw(qa_sheet)
    try:
        from PIL import ImageFont
        ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        fl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
    except Exception:
        from PIL import ImageFont
        ft = ImageFont.load_default()
        fl = ImageFont.load_default()

    qd.text((24, 18), "ELENA PROOF v3 — MANDATORY 250% FULL-RES CLOSE-UP QA SHEET (BARRETTE + FINGERS + HAND LIBRARY)", fill=(244, 238, 224), font=ft)
    panels = [
        (20, 65, crop_barrette_neutral, "1. BARRETTE — NEUTRAL (250% crop, t=6.0s)"),
        (820, 65, crop_barrette_yaw, "2. BARRETTE — MAX HEAD YAW ~32° (250% crop, t=0.0s)"),
        (20, 690, crop_fingers_pinch, "3. FINGERS AT CLOTH-PINCH MOMENT (250% crop, t=6.0s)"),
        (820, 690, lib_panel, "4. PERMANENT HAND-POSE LIBRARY (ELENA & ADRIAN)"),
    ]
    for px, py, pim, label in panels:
        qa_sheet.paste(pim, (px, py))
        qd.rectangle((px, py, px + 800, py + 34), fill=(18, 22, 30))
        qd.text((px + 12, py + 7), label, fill=(248, 220, 168), font=fl)
        qd.rectangle((px, py, px + 800, py + 600), outline=(110, 120, 135), width=2)

    qa_sheet.save(ROOT / "closeup_qa_sheet.jpg", quality=95)
    print(f"Saved 250% full-res QA sheet: {ROOT / 'closeup_qa_sheet.jpg'}")
    print(f"DONE! Rendered {out_mp4} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
