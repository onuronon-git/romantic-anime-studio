#!/usr/bin/env python3
"""
Render the 10.0s 1920x1080 @ 24fps Adrian Rig Proof video (ep1-scene1/adrian_rig_proof.mp4)
and full-res QA sheet (ep1-scene1/adrian_qa_sheet.jpg):
- Gaze shift + micro-drift + natural & sad_slow blinks
- 2.5D head turn (-26 deg -> +3 deg with overshoot settle)
- Rhubarb lipsync on Adrian's chosen Kokoro male voice ("One year... and I still wait for the six-fifteen.")
- Left gesture arm raising with rectangular leather wristwatch + 5-finger holding hand
- Rainy station background (rain behind Adrian only) + cinematic rim light & grade
"""

import json
import math
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from rig_engine import ElenaRig
from render_elena_v3_proof import (
    smootherstep,
    interp_keys,
    blink_pulse,
    prepare_background,
    crop_zoom_bg,
    build_bg_rain,
    apply_rim_and_grade,
)

RHUBARB_TO_VISEME = {"X": "closed", "A": "closed", "B": "EE", "C": "EE", "D": "AA", "E": "OO", "F": "OO", "G": "FV", "H": "L"}

ROOT = Path("/home/hatch/workspace/romantic-anime/ep1-scene1")
ADRIAN_MANIFEST = ROOT / "parts_adrian" / "parts_manifest.json"
RHUBARB_PATH = ROOT / "audio" / "adrian_proof_lipsync.json"
AUDIO_MIX_PATH = ROOT / "audio" / "adrian_proof_mix_10s.wav"
QA_DIR = ROOT / "qa_adrian"
QA_DIR.mkdir(parents=True, exist_ok=True)

OUT_W, OUT_H = 1920, 1080
FPS = 24
DURATION = 10.0
N_FRAMES = int(DURATION * FPS)  # 240 frames


def main():
    t0 = time.time()
    rig = ElenaRig(manifest_path=ADRIAN_MANIFEST)
    rhubarb = json.loads(RHUBARB_PATH.read_text())
    cues = rhubarb.get("mouthCues", [])

    # Build 240-frame acting timeline for Adrian
    timeline = []
    for f in range(N_FRAMES):
        t = f / FPS
        # Head turn: starts turned -26 deg looking off-platform, turns smoothly toward camera
        hx = interp_keys(t, [
            (0.0, -26.0), (0.8, -25.0), (2.2, 4.0), (2.7, 1.5),
            (6.5, 2.0), (8.2, -3.5), (10.0, -2.0),
        ])
        hy = interp_keys(t, [
            (0.0, -4.0), (2.0, -1.0), (4.0, -6.5), (7.0, -5.0), (10.0, -2.0),
        ])
        hz = interp_keys(t, [
            (0.0, -2.0), (2.5, 1.2), (6.0, -1.5), (10.0, 0.5),
        ])
        # Gaze shifts with subtle saccades
        gx = interp_keys(t, [
            (0.0, -0.55), (1.3, -0.50), (1.5, 0.15), (3.8, 0.10), (4.1, -0.10), (7.5, 0.05), (10.0, 0.0),
        ])
        gy = interp_keys(t, [
            (0.0, -0.10), (3.4, -0.05), (3.7, -0.35), (6.5, -0.30), (7.0, 0.0), (10.0, -0.05),
        ])

        # Blinks: natural mid-turn at 1.45s, slow emotional blink at 6.8s
        b1 = blink_pulse(t, 1.45, 0.07, 0.03, 0.11)
        b2 = blink_pulse(t, 6.80, 0.13, 0.06, 0.18)
        blink = max(b1, b2)
        b_style = "sad_slow" if b2 > b1 else "natural"

        # Gesture arm raises smoothly holding photo/checking watch from t=3.2..7.8s
        arm_g = interp_keys(t, [
            (0.0, 0.0), (2.8, 0.0), (3.1, -0.04), (4.4, 0.78), (7.2, 0.80), (9.2, 0.12), (10.0, 0.05),
        ])
        arm_g = max(0.0, min(1.0, arm_g))

        # Subtle sad/introspective brow & breathing
        brow_y = interp_keys(t, [(0.0, -0.25), (3.5, -0.40), (7.0, -0.30), (10.0, -0.15)])
        breath = 0.5 + 0.5 * math.sin(2.0 * math.pi * (t / 4.2))
        lean = interp_keys(t, [(0.0, -0.15), (3.0, 0.05), (6.5, 0.12), (10.0, 0.0)])

        # Lipsync viseme lookup
        vis = "rest_sad"
        for c in cues:
            if c["start"] <= t < c["end"]:
                vis = RHUBARB_TO_VISEME.get(c["value"], "rest_sad")
                break
        if vis == "closed" and t > 1.8 and t < 7.5:
            vis = "rest_sad"
        mouth_w = {vis: 1.0}

        # Camera slow push-in
        u_cam = smootherstep(t / DURATION)
        cam = {
            "cx": 432.0 + 4.0 * u_cam,
            "cy": 385.0 - 25.0 * u_cam,
            "zoom": 1.00 + 0.14 * u_cam,
        }
        params = {
            "head_angle_x": hx,
            "head_angle_y": hy,
            "head_angle_z": hz,
            "eye_gaze_x": gx,
            "eye_gaze_y": gy,
            "eye_blink_l": blink,
            "eye_blink_r": blink,
            "blink_style": b_style,
            "eye_wide": 0.0,
            "brow_l_y": brow_y,
            "brow_r_y": brow_y,
            "brow_shape": -0.35,
            "furrow_amount": 0.25 if 2.0 < t < 7.0 else 0.05,
            "blush_amount": 0.0,
            "tearful_amount": 0.0,
            "mouth_viseme": vis,
            "mouth_open": 1.0 if vis in ("AA", "EE", "OO", "FV", "L") else 0.0,
            "body_lean": lean,
            "breath": breath,
            "shoulder": 0.15 * breath + 0.10 * arm_g,
            "arm_gesture": arm_g,
            "hair_sway_l": 0.08 * math.sin(t * 2.4),
            "hair_sway_r": 0.08 * math.cos(t * 2.1),
            "hair_sway_back": 0.05 * math.sin(t * 1.9),
            "bangs_bounce": 0.03 * math.sin(t * 3.0),
        }
        timeline.append({"time_s": round(t, 4), "camera": cam, "params": params, "mouth_weights": mouth_w})

    bg_master = prepare_background()
    out_mp4 = ROOT / "adrian_rig_proof.mp4"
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

    yy, xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    nx = (xx / OUT_W - 0.5) * 2.0
    ny = (yy / OUT_H - 0.5) * 2.0
    vig = np.clip(1.0 - 0.24 * (nx * nx + ny * ny), 0.70, 1.0)[:, :, None]
    grade_r = (0.91 + 0.09 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    grade_g = (0.94 + 0.03 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    grade_b = (1.03 - 0.07 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    char_grade = np.concatenate([grade_r, grade_g, grade_b], axis=2)
    right_light_field = np.clip((nx - 0.02) / 0.24, 0.0, 1.0) * np.clip((1.35 - ny) / 1.45, 0.65, 1.0)

    base_scale = 1.42
    save_frames = {0, 35, 65, 96, 128, 163, 195, 239}
    saved = {}

    for idx, fd in enumerate(timeline):
        t = fd["time_s"]
        cam = fd["camera"]
        params = fd["params"]
        bg_zoom = 1.02 + 0.12 * (cam["zoom"] - 1.0) / 0.14
        bg = crop_zoom_bg(bg_master, bg_zoom, pan_x=10.0 * (t / DURATION), pan_y=-4.0 * (t / DURATION))
        rain = build_bg_rain(t)
        ra = rain[:, :, 3:4]
        bg = rain[:, :, :3] * ra + bg * (1.0 - ra)

        char_premul = rig.render_character(
            params=params,
            out_w=OUT_W,
            out_h=OUT_H,
            cam_cx=cam["cx"],
            cam_cy=cam["cy"],
            cam_scale=base_scale * cam["zoom"],
            mouth_weights=fd["mouth_weights"],
        )
        char_rgb, char_a = apply_rim_and_grade(char_premul, char_grade, right_light_field)
        comp = char_rgb + bg * (1.0 - char_a)
        comp = np.clip(comp * vig, 0.0, 1.0)
        comp = np.clip(comp * 0.96 + (comp * comp * (3.0 - 2.0 * comp)) * 0.04, 0.0, 1.0)
        rgb_u8 = (comp * 255.0 + 0.5).astype(np.uint8)
        proc.stdin.write(rgb_u8.tobytes())

        if idx in save_frames:
            im_f = Image.fromarray(rgb_u8, "RGB")
            p_out = QA_DIR / f"adrian_f{idx:03d}.png"
            im_f.save(p_out)
            saved[idx] = im_f
        if idx % 60 == 0 or idx == N_FRAMES - 1:
            print(f"  Adrian frame {idx + 1}/{N_FRAMES} (t={t:.2f}s, vis={params['mouth_viseme']}, hx={params['head_angle_x']:.1f}°, arm={params['arm_gesture']:.2f}) [{time.time() - t0:.1f}s]")

    proc.stdin.close()
    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore")
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed:\n{stderr_out}")

    # Build adrian_qa_sheet.jpg (2x4 contact sheet + 200% close-up row of face, watch & hand!)
    tw, th = 480, 270
    sheet = Image.new("RGB", (tw * 4, th * 2 + 420), (22, 26, 34))
    sd = ImageDraw.Draw(sheet)
    try:
        ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        fl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except Exception:
        ft = ImageFont.load_default()
        fl = ImageFont.load_default()

    sd.text((20, 12), "ADRIAN RIG PROOF QA SHEET — 42 PARTS, EXPRESSIONS, VISEMES, WATCH & 5-FINGER HAND", fill=(242, 238, 226), font=ft)
    ordered_keys = sorted(saved.keys())
    for i, k in enumerate(ordered_keys):
        r_i, c_i = divmod(i, 4)
        thumb = saved[k].resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (c_i * tw, 48 + r_i * th))
        sd.rectangle((c_i * tw + 6, 48 + r_i * th + 6, c_i * tw + 185, 48 + r_i * th + 30), fill=(18, 22, 30))
        sd.text((c_i * tw + 12, 48 + r_i * th + 10), f"t={k / FPS:.2f}s (f{k:03d})", fill=(245, 220, 170), font=fl)

    # Bottom row: 200% close-ups of Adrian max yaw, lipsync close-up, and gesture hand+watch!
    f_yaw = saved[0]
    f_talk = saved[96]
    f_hand = saved[128]
    c1 = f_yaw.crop((700, 110, 1180, 440)).resize((620, 350), Image.Resampling.LANCZOS)
    c2 = f_talk.crop((740, 120, 1220, 450)).resize((620, 350), Image.Resampling.LANCZOS)
    c3 = f_hand.crop((860, 620, 1340, 950)).resize((620, 350), Image.Resampling.LANCZOS)
    y_bot = 48 + th * 2 + 12
    for idx_c, (cim, lbl) in enumerate([(c1, "CLOSE-UP: MAX YAW (-26°)"), (c2, "CLOSE-UP: LIPSYNC & EYES"), (c3, "CLOSE-UP: HAND & WATCH")]):
        px = 15 + idx_c * 635
        sheet.paste(cim, (px, y_bot))
        sd.rectangle((px, y_bot, px + 340, y_bot + 28), fill=(18, 22, 30))
        sd.text((px + 10, y_bot + 6), lbl, fill=(248, 220, 168), font=fl)

    sheet.save(ROOT / "adrian_qa_sheet.jpg", quality=94)
    print(f"DONE! Rendered {out_mp4} + adrian_qa_sheet.jpg in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
