#!/usr/bin/env python3
"""
Render the ~10.5s 1920x1080 @ 24fps Expressions Test clip for Elena (elena_expressions_test.mp4).
Sequence (each clearly held, NO burned-in labels):
  0.0s - 1.5s : neutral (with natural blink at 0.75s)
  1.5s - 3.0s : sad (inner-up brows, sad mouth, sad_slow blink at 2.25s)
  3.0s - 4.5s : surprised (high arched brows, wide eyes, small open gasp mouth)
  4.5s - 6.0s : angry (furrowed down-in brows + crease, narrowed eyes, tight tense mouth)
  6.0s - 7.5s : embarrassed / blush (blush + hatch layer, gaze down-side, wavy small mouth)
  7.5s - 9.0s : tearful (glossy wet lower-eye sheen + tear bead, trembling lip, sad_slow blink)
  9.0s - 10.5s: smile + happy blink (warm smile, cheek lift, joyful happy-arc blink at 9.75s)

Exports:
  - elena_expressions_test.mp4 (1920x1080, 24fps, H.264)
  - qa/expr_00.0s.png .. qa/expr_10.5s.png (every 0.5s)
  - expressions_contact_sheet.jpg
"""

import json
import math
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

from rig_engine import ElenaRig
from render_proof import (
    OUT_W, OUT_H, FPS,
    smoothstep, smootherstep, blink_pulse,
    prepare_background, crop_zoom_bg, build_bg_rain, apply_rim_and_grade, build_contact_sheet,
)

ROOT = Path("/home/hatch/workspace/romantic-anime/proof-pathb-v2")
QA_DIR = ROOT / "qa"
QA_DIR.mkdir(parents=True, exist_ok=True)

DURATION = 10.5
N_FRAMES = int(DURATION * FPS)  # 252 frames

# Expression presets (each held clearly for 1.5s with 0.25s smooth transitions)
EXPRESSIONS = [
    {
        "name": "neutral",
        "start": 0.0, "end": 1.5,
        "head_angle_x": 0.0, "head_angle_y": 0.0, "head_tilt": 0.0,
        "eye_gaze_x": 0.0, "eye_gaze_y": 0.0,
        "eye_wide": 0.0, "brow_raise": 0.0, "brow_angle": 0.0, "brow_shape": 0.0,
        "blush_amount": 0.0, "tearful_amount": 0.0, "furrow_amount": 0.0,
        "mouth_viseme": "closed", "mouth_open": 0.0, "mouth_form": 0.05,
        "blink_center": 0.75, "blink_style": "natural", "blink_dur": (0.075, 0.035, 0.11),
    },
    {
        "name": "sad",
        "start": 1.5, "end": 3.0,
        "head_angle_x": -6.0, "head_angle_y": 6.5, "head_tilt": -3.5,
        "eye_gaze_x": -0.10, "eye_gaze_y": 0.28,
        "eye_wide": -0.15, "brow_raise": 0.22, "brow_angle": -0.92, "brow_shape": 0.15,
        "blush_amount": 0.0, "tearful_amount": 0.0, "furrow_amount": 0.25,
        "mouth_viseme": "rest_sad", "mouth_open": 0.0, "mouth_form": -0.82,
        "blink_center": 2.25, "blink_style": "sad_slow", "blink_dur": (0.16, 0.10, 0.22),
    },
    {
        "name": "surprised",
        "start": 3.0, "end": 4.5,
        "head_angle_x": 3.0, "head_angle_y": -5.5, "head_tilt": 2.0,
        "eye_gaze_x": 0.0, "eye_gaze_y": -0.05,
        "eye_wide": 0.95, "brow_raise": 0.95, "brow_angle": -0.10, "brow_shape": 0.95,
        "blush_amount": 0.0, "tearful_amount": 0.0, "furrow_amount": 0.0,
        "mouth_viseme": "surprised", "mouth_open": 0.35, "mouth_form": 0.0,
        "blink_center": None, "blink_style": "natural", "blink_dur": (0.07, 0.03, 0.10),
    },
    {
        "name": "angry",
        "start": 4.5, "end": 6.0,
        "head_angle_x": 8.0, "head_angle_y": 4.5, "head_tilt": -2.5,
        "eye_gaze_x": -0.08, "eye_gaze_y": -0.08,
        "eye_wide": -0.85, "brow_raise": -0.65, "brow_angle": 0.95, "brow_shape": -0.88,
        "blush_amount": 0.0, "tearful_amount": 0.0, "furrow_amount": 0.95,
        "mouth_viseme": "angry", "mouth_open": 0.0, "mouth_form": -0.65,
        "blink_center": None, "blink_style": "natural", "blink_dur": (0.07, 0.03, 0.10),
    },
    {
        "name": "embarrassed",
        "start": 6.0, "end": 7.5,
        "head_angle_x": -10.0, "head_angle_y": 7.5, "head_tilt": 5.0,
        "eye_gaze_x": -0.42, "eye_gaze_y": 0.45,
        "eye_wide": -0.10, "brow_raise": 0.28, "brow_angle": -0.65, "brow_shape": 0.35,
        "blush_amount": 0.95, "tearful_amount": 0.0, "furrow_amount": 0.0,
        "mouth_viseme": "embarrassed", "mouth_open": 0.0, "mouth_form": -0.10,
        "blink_center": 6.75, "blink_style": "natural", "blink_dur": (0.08, 0.04, 0.12),
    },
    {
        "name": "tearful",
        "start": 7.5, "end": 9.0,
        "head_angle_x": -4.0, "head_angle_y": 4.0, "head_tilt": -4.0,
        "eye_gaze_x": 0.0, "eye_gaze_y": 0.15,
        "eye_wide": 0.10, "brow_raise": 0.38, "brow_angle": -0.98, "brow_shape": 0.30,
        "blush_amount": 0.22, "tearful_amount": 1.0, "furrow_amount": 0.35,
        "mouth_viseme": "tearful", "mouth_open": 0.15, "mouth_form": -0.75,
        "blink_center": 8.35, "blink_style": "sad_slow", "blink_dur": (0.14, 0.08, 0.20),
    },
    {
        "name": "smile",
        "start": 9.0, "end": 10.5,
        "head_angle_x": 2.0, "head_angle_y": -1.5, "head_tilt": 4.5,
        "eye_gaze_x": 0.0, "eye_gaze_y": 0.0,
        "eye_wide": 0.05, "brow_raise": 0.18, "brow_angle": 0.08, "brow_shape": 0.22,
        "blush_amount": 0.20, "tearful_amount": 0.0, "furrow_amount": 0.0,
        "mouth_viseme": "smile_hesitant", "mouth_open": 0.0, "mouth_form": 0.92,
        "blink_center": 10.00, "blink_style": "happy", "blink_dur": (0.12, 0.24, 0.16),
    },
]

NUMERIC_KEYS = [
    "head_angle_x", "head_angle_y", "head_tilt",
    "eye_gaze_x", "eye_gaze_y", "eye_wide",
    "brow_raise", "brow_angle", "brow_shape",
    "blush_amount", "tearful_amount", "furrow_amount",
    "mouth_open", "mouth_form",
]


def evaluate_expressions_timeline():
    frames = []
    dt = 1.0 / FPS
    sw_l_p, sw_l_v = 0.0, 0.0
    sw_r_p, sw_r_v = 0.0, 0.0
    sw_b_p, sw_b_v = 0.0, 0.0
    prev_hx = 0.0

    xfade = 0.24  # Smooth transition between held expressions

    for f in range(N_FRAMES):
        t = f / FPS
        # Determine active preset & blend with previous during transition window
        idx = min(len(EXPRESSIONS) - 1, int(t // 1.5))
        cur = EXPRESSIONS[idx]
        prev = EXPRESSIONS[idx - 1] if idx > 0 else cur
        local_t = t - cur["start"]

        if idx > 0 and local_t < xfade:
            a = smootherstep(local_t / xfade)
            vals = {k: prev[k] * (1.0 - a) + cur[k] * a for k in NUMERIC_KEYS}
            if prev["mouth_viseme"] == cur["mouth_viseme"]:
                mweights = {cur["mouth_viseme"]: 1.0}
            else:
                mweights = {prev["mouth_viseme"]: round(1.0 - a, 3), cur["mouth_viseme"]: round(a, 3)}
        else:
            vals = {k: float(cur[k]) for k in NUMERIC_KEYS}
            mweights = {cur["mouth_viseme"]: 1.0}

        # Blink evaluation
        blink = 0.0
        blink_style = cur["blink_style"]
        if cur["blink_center"] is not None:
            hc, hd, ho = cur["blink_dur"]
            blink = blink_pulse(t, center=cur["blink_center"], half_close=hc, hold=hd, half_open=ho)

        # Tearful micro lip tremble
        lip_tremble = 0.0
        if vals["tearful_amount"] > 0.35:
            lip_tremble = vals["tearful_amount"] * math.sin(2.0 * math.pi * 6.5 * t)

        # Natural subtle breathing & hair physics
        breath = 0.48 + 0.26 * math.sin(2.0 * math.pi * 0.23 * t) + 0.12 * math.sin(2.0 * math.pi * 0.14 * t + 1.0)
        hx_vel = (vals["head_angle_x"] - prev_hx) / dt
        prev_hx = vals["head_angle_x"]

        drive_l = -0.020 * hx_vel + 0.06 * math.sin(2.0 * math.pi * 0.35 * t)
        drive_r = -0.022 * hx_vel + 0.06 * math.sin(2.0 * math.pi * 0.39 * t + 1.2)
        drive_b = -0.016 * hx_vel + 0.05 * math.sin(2.0 * math.pi * 0.30 * t + 2.1)
        sw_l_v += (20.0 * (drive_l - sw_l_p) - 3.9 * sw_l_v) * dt
        sw_l_p += sw_l_v * dt
        sw_r_v += (24.0 * (drive_r - sw_r_p) - 4.3 * sw_r_v) * dt
        sw_r_p += sw_r_v * dt
        sw_b_v += (16.0 * (drive_b - sw_b_p) - 3.6 * sw_b_v) * dt
        sw_b_p += sw_b_v * dt

        params = {
            **{k: round(vals[k], 3) for k in NUMERIC_KEYS},
            "eye_blink_l": round(blink, 3),
            "eye_blink_r": round(blink, 3),
            "blink_style": blink_style,
            "lip_tremble": round(lip_tremble, 3),
            "mouth_viseme": cur["mouth_viseme"],
            "body_lean": round(0.03 * math.sin(2.0 * math.pi * 0.15 * t), 3),
            "shoulder": 0.0,
            "arm_gesture": 0.0,
            "hair_sway": round(0.5 * (sw_l_p + sw_r_p), 4),
            "hair_sway_l": round(max(-1.0, min(1.0, sw_l_p)), 4),
            "hair_sway_r": round(max(-1.0, min(1.0, sw_r_p)), 4),
            "hair_sway_back": round(max(-1.0, min(1.0, sw_b_p)), 4),
            "hair_bangs_bounce": round(0.08 * math.sin(2.0 * math.pi * 0.45 * t), 4),
            "breath": round(max(0.0, min(1.0, breath)), 3),
        }
        frames.append({
            "frame": f,
            "time_s": round(t, 4),
            "expression": cur["name"],
            "params": params,
            "mouth_weights": mweights,
        })
    return frames


def main():
    t0 = time.time()
    rig = ElenaRig()
    timeline = evaluate_expressions_timeline()
    bg_master = prepare_background()

    out_mp4 = ROOT / "elena_expressions_test.mp4"
    ff_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    yy, xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    nx = (xx / OUT_W - 0.5) * 2.0
    ny = (yy / OUT_H - 0.5) * 2.0
    vig = np.clip(1.0 - 0.24 * (nx * nx + ny * ny), 0.70, 1.0)[:, :, None]
    grade_r = (0.91 + 0.09 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    grade_g = (0.94 + 0.03 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    grade_b = (1.03 - 0.07 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    char_grade = np.concatenate([grade_r, grade_g, grade_b], axis=2)
    right_light_field = np.clip((nx - 0.02) / 0.24, 0.0, 1.0) * np.clip((1.35 - ny) / 1.45, 0.65, 1.0)

    # Tight portrait framing so every facial expression detail reads clearly!
    cam_cx, cam_cy, cam_scale = 432.0, 345.0, 1.72

    for idx, fd in enumerate(timeline):
        t = fd["time_s"]
        params = fd["params"]
        mweights = fd["mouth_weights"]

        bg = crop_zoom_bg(bg_master, 1.08, pan_x=-4.0 * (t / DURATION), pan_y=-2.0)
        rain = build_bg_rain(t)
        ra = rain[:, :, 3:4]
        bg = rain[:, :, :3] * ra + bg * (1.0 - ra)

        char_premul = rig.render_character(
            params=params,
            out_w=OUT_W,
            out_h=OUT_H,
            cam_cx=cam_cx,
            cam_cy=cam_cy,
            cam_scale=cam_scale,
            mouth_weights=mweights,
        )
        char_rgb, char_a = apply_rim_and_grade(char_premul, char_grade, right_light_field)
        comp = char_rgb + bg * (1.0 - char_a)
        comp = np.clip(comp * vig, 0.0, 1.0)
        rgb_u8 = (comp * 255.0 + 0.5).astype(np.uint8)

        proc.stdin.write(rgb_u8.tobytes())

        # Save QA frames every 0.5s (0.0s .. 10.5s)
        if idx % 12 == 0 or idx == N_FRAMES - 1:
            label_t = DURATION if idx == N_FRAMES - 1 else (idx / FPS)
            qa_path = QA_DIR / f"expr_{label_t:04.1f}s.png"
            Image.fromarray(rgb_u8, "RGB").save(qa_path)

        if idx % 36 == 0 or idx == N_FRAMES - 1:
            print(f"  Expr frame {idx + 1}/{N_FRAMES} (t={t:.2f}s, expr={fd['expression']}, blink={params['eye_blink_l']:.2f}/{params['blink_style']}) [{time.time() - t0:.1f}s]")

    proc.stdin.close()
    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed ({ret}):\n{stderr_out}")

    # Build expressions contact sheet (8 key frames: neutral, sad, surprised, angry, embarrassed, tearful, smile, happy-blink)
    pick_ts = [0.5, 2.0, 3.5, 5.0, 6.5, 8.0, 9.5, 10.0]
    pick_paths = [QA_DIR / f"expr_{pt:04.1f}s.png" for pt in pick_ts if (QA_DIR / f"expr_{pt:04.1f}s.png").exists()]
    build_contact_sheet(pick_paths, ROOT / "expressions_contact_sheet.jpg", cols=4)

    print(f"DONE! Rendered {out_mp4} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
