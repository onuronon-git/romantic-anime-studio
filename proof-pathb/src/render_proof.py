#!/usr/bin/env python3
"""
Render the 12.0s 1920x1080 @ 24fps Path B Proof Test video for Elena.
- Loads rig_engine.ElenaRig (per-part triangulated mesh deformation via libmesh.so)
- Loads Rhubarb Lip Sync JSON (audio/elena_lipsync_rhubarb.json)
- Evaluates full 288-frame parametric animation timeline + 2nd-order hair spring physics
- Composites over shallow-DoF rainy evening station bokeh + subtle anime rain atmosphere
- Exports:
    * animation_timeline.json (full per-frame parameter & viseme log)
    * qa/frame_00.0s.png .. qa/frame_12.0s.png (every 0.5s, 25 QA frames)
    * elena_pathb_proof_12s.mp4 (1920x1080, 24fps, H.264 + AAC with Kokoro audio)
"""

import json
import math
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from rig_engine import ElenaRig

ROOT = Path("/home/hatch/workspace/romantic-anime/proof-pathb")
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
    """Piecewise smoothstep interpolation over [(time, value), ...]."""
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
    """Asymmetric natural anime blink curve (faster close, brief hold, gentler open)."""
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


# Rhubarb phoneme code -> (viseme_part_name, mouth_open_amount)
RHUBARB_MAP = {
    "A": ("closed", 0.05),   # M / B / P bilabial closure
    "B": ("EE",     0.42),   # K / S / T / EE-like slightly open
    "C": ("EE",     0.65),   # EH / AE medium open
    "D": ("AA",     1.00),   # AA wide open
    "E": ("OO",     0.68),   # AO / ER rounded
    "F": ("OO",     0.52),   # UW / OW / W tight rounded
    "G": ("FV",     0.22),   # F / V upper teeth on lower lip
    "H": ("L",      0.58),   # L lifted tongue
    "X": ("rest",   0.00),   # silence / idle
}


def get_rhubarb_viseme(t: float, cues: list, mouth_form: float):
    """Return (primary_viseme_name, mouth_weights_dict, mouth_open) for time t."""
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

    # Smooth 1-frame (~0.025s) crossfade at cue boundaries so visemes never pop harshly
    # while staying strictly within +/-1 frame (+/-0.041s) of Rhubarb phoneme boundaries!
    weights = {vname: 1.0}
    xfade = 0.022
    for idx, c in enumerate(cues):
        if c["start"] <= t < c["end"]:
            if idx > 0 and (t - c["start"]) < xfade:
                prev_v, prev_o = resolve(cues[idx - 1]["value"])
                if prev_v != vname:
                    alpha = (t - c["start"]) / xfade
                    weights = {vname: alpha, prev_v: 1.0 - alpha}
                    mopen = mopen * alpha + prev_o * (1.0 - alpha)
            break

    return vname, weights, float(mopen)


def prepare_background() -> np.ndarray:
    """Load rainy station bokeh bg, resize to 1920x1080 with generous zoom margin, soften bokeh."""
    bg = Image.open(BG_PATH).convert("RGB")
    # Upscale to 2304x1296 (1.2x margin for smooth slow camera parallax push-in)
    bw, bh = int(OUT_W * 1.22), int(OUT_H * 1.22)
    bg = bg.resize((bw, bh), Image.Resampling.LANCZOS)
    # Creamy shallow depth-of-field blur so Elena pops cleanly in foreground
    bg = bg.filter(ImageFilter.GaussianBlur(radius=9.5))
    arr = np.array(bg, dtype=np.float32) / 255.0
    # Slight moody evening contrast lift + cool-warm balance
    arr = np.clip(arr * 0.88 + 0.02, 0.0, 1.0)
    return arr


def crop_zoom_bg(bg_arr: np.ndarray, bg_zoom: float, pan_x: float = 0.0, pan_y: float = 0.0) -> np.ndarray:
    """Fast bilinear crop/zoom of background array to (OUT_H, OUT_W, 3)."""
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


def build_rain_overlay(frame_idx: int, t: float) -> np.ndarray:
    """Subtle out-of-focus foreground/midground rain streaks (very soft, cinematic)."""
    im = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Deterministic streaks moving smoothly downward-left
    for i in range(42):
        seed_x = ((i * 293 + 71) % OUT_W)
        speed = 720.0 + (i % 5) * 190.0
        y = ((i * 173 + t * speed) % (OUT_H + 180)) - 90
        x = (seed_x - t * 95.0 - (y * 0.10)) % (OUT_W + 100) - 50
        length = 38 + (i % 4) * 18
        alpha = 18 + (i % 3) * 10
        d.line([(x, y), (x - length * 0.11, y + length)], fill=(195, 215, 245, alpha), width=2)
    im = im.filter(ImageFilter.GaussianBlur(radius=1.2))
    return np.array(im, dtype=np.float32) / 255.0


def evaluate_timeline(cues: list) -> list:
    """Pre-compute all 288 frames of parameters including 2nd-order damped spring hair physics."""
    frames = []
    dt = 1.0 / FPS

    # 2nd-order damped spring state for hair_sway
    sway_pos = 0.0
    sway_vel = 0.0
    prev_hx = -25.0
    prev_lean = -0.18

    for f in range(N_FRAMES):
        t = f / FPS

        # 1. Head turn: starts off-camera left (-25 deg), eyes flick FIRST at 1.05s,
        #    head follows turning ~26 deg toward viewer (1.30s -> 2.45s), subtle settle later
        head_angle_x = interp_keys(t, [
            (0.00, -25.0),
            (1.28, -25.0),
            (2.45,   1.0),
            (4.50,  -1.5),
            (6.50,   1.5),
            (8.20,   3.0),
            (12.0,   2.0),
        ])
        head_angle_y = interp_keys(t, [
            (0.00,  8.5),
            (1.25,  8.0),
            (2.45,  1.5),
            (4.40,  3.5),
            (6.40, -1.5),
            (8.80,  2.5),
            (12.0,  1.5),
        ])
        head_tilt = interp_keys(t, [
            (0.00, -3.5),
            (1.30, -3.5),
            (2.50,  0.8),
            (4.50, -1.0),
            (6.60,  1.5),
            (9.20,  5.5),
            (12.0,  4.8),
        ])

        # 2. Eye gaze: FLICKS TOWARD CAMERA FIRST (1.02s -> 1.32s) BEFORE head turns!
        eye_gaze_x = interp_keys(t, [
            (0.00, -0.78),
            (1.02, -0.76),
            (1.32,  0.42),   # Eyes lead sharply toward viewer while head is still at -25 deg!
            (2.45,  0.00),   # Stabilizes dead-on camera as head finishes turning
            (4.35, -0.10),   # Brief vulnerable glance during emotional pause
            (4.95,  0.00),
            (12.0,  0.00),
        ])
        eye_gaze_y = interp_keys(t, [
            (0.00,  0.34),
            (1.02,  0.32),
            (1.35,  0.02),
            (4.35,  0.18),
            (5.00, -0.02),
            (9.20,  0.08),
            (12.0,  0.05),
        ])

        # 3. Blinks:
        #    - Mid-turn blink at 1.85s (natural turn-blink!)
        #    - Brief emotional pause blink at 4.35s
        #    - Slow tender blink at 9.00s during silent hold
        b1 = blink_pulse(t, center=1.85, half_close=0.08, hold=0.04, half_open=0.12)
        b2 = blink_pulse(t, center=4.35, half_close=0.08, hold=0.03, half_open=0.11)
        b3 = blink_pulse(t, center=9.05, half_close=0.16, hold=0.10, half_open=0.22)
        blink = max(b1, b2, b3)

        # 4. Emotional expression arc: Sad/Worried (0..3.5s) -> Vulnerable (3.5..4.8s) -> Hesitant Hope (4.8..12s)
        brow_angle = interp_keys(t, [
            (0.00, -0.84),   # Clearly sad / worried inner-up anime brows
            (2.40, -0.78),
            (4.10, -0.62),
            (5.00, -0.32),
            (6.40, -0.08),   # Softens into hesitant hope
            (8.50,  0.05),
            (12.0,  0.05),
        ])
        brow_raise = interp_keys(t, [
            (0.00,  0.12),
            (1.30,  0.22),
            (2.60,  0.18),
            (4.80,  0.30),
            (6.50,  0.20),
            (9.00,  0.08),
            (12.0,  0.08),
        ])
        mouth_form = interp_keys(t, [
            (0.00, -0.72),   # Sad downturned
            (2.50, -0.60),
            (4.20, -0.30),
            (5.20,  0.15),
            (6.60,  0.62),   # Hesitant warm smile
            (9.00,  0.72),
            (12.0,  0.70),
        ])

        # 5. Body lean, shoulder elevation, and hand-to-chest cardigan gesture
        body_lean = interp_keys(t, [
            (0.00, -0.20),
            (2.40, -0.04),
            (4.60,  0.06),
            (7.50,  0.04),
            (12.0,  0.02),
        ])
        arm_gesture = interp_keys(t, [
            (0.00,  0.00),
            (2.85,  0.00),
            (4.55,  0.94),   # Hand rises gracefully to clutch cardigan over chest
            (7.40,  0.90),
            (9.60,  0.78),   # Softly relaxes slightly during silent hold
            (12.0,  0.76),
        ])
        shoulder = interp_keys(t, [
            (0.00,  0.00),
            (2.80,  0.00),
            (4.45,  0.68),   # Shoulder elevates naturally with arm lift
            (7.40,  0.58),
            (9.60,  0.42),
            (12.0,  0.40),
        ])

        # 6. Breathing (continuous ribcage mesh expansion + slight intake before clause 1 & 2)
        breath_base = 0.5 + 0.5 * math.sin(2.0 * math.pi * 0.24 * t - 0.8)
        breath_boost = 0.25 * math.exp(-((t - 2.35) / 0.45) ** 2) + 0.22 * math.exp(-((t - 4.55) / 0.40) ** 2)
        breath = min(1.0, 0.72 * breath_base + breath_boost)

        # 7. 2nd-order damped spring physics for hair_sway (driven by head_angle_x velocity + breeze)
        hx_vel = (head_angle_x - prev_hx) / dt
        lean_vel = (body_lean - prev_lean) / dt
        prev_hx = head_angle_x
        prev_lean = body_lean

        # Target lag opposes velocity + subtle evening breeze
        breeze = 0.08 * math.sin(2.0 * math.pi * 0.35 * t) + 0.04 * math.sin(2.0 * math.pi * 0.78 * t + 1.1)
        drive = -0.022 * hx_vel - 0.35 * lean_vel + breeze
        stiffness = 22.0
        damping = 4.6
        acc = stiffness * (drive - sway_pos) - damping * sway_vel
        sway_vel += acc * dt
        sway_pos += sway_vel * dt
        hair_sway = max(-1.0, min(1.0, sway_pos))

        # 8. Rhubarb Lip Sync viseme lookup
        viseme_name, mouth_weights, mouth_open = get_rhubarb_viseme(t, cues, mouth_form)

        # 9. Continuous slow camera push-in (scale 1.0 -> 1.25, no cuts!)
        cam_u = t / DURATION
        # Gentle ease-in-out slightly so start/end feel filmic while remaining continuous
        cam_zoom = 1.0 + 0.25 * (0.25 * smoothstep(cam_u) + 0.75 * cam_u)
        cam_cx = 432.0 + interp_keys(t, [(0.0, -14.0), (2.5, 0.0), (12.0, 4.0)])
        cam_cy = 398.0 - 44.0 * cam_u  # Gently rises from medium-bust toward tight face close-up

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
                "brow_raise": round(brow_raise, 3),
                "brow_angle": round(brow_angle, 3),
                "mouth_viseme": viseme_name,
                "mouth_open": round(mouth_open, 3),
                "mouth_form": round(mouth_form, 3),
                "body_lean": round(body_lean, 3),
                "shoulder": round(shoulder, 3),
                "arm_gesture": round(arm_gesture, 3),
                "hair_sway": round(hair_sway, 4),
                "breath": round(breath, 3),
            },
            "mouth_weights": {k: round(v, 3) for k, v in mouth_weights.items()},
        })
    return frames


def main():
    t0 = time.time()
    rig = ElenaRig()
    rig.export_rig_json(ROOT / "rig.json")

    rhubarb = json.loads(RHUBARB_PATH.read_text())
    cues = rhubarb.get("mouthCues", [])
    timeline = evaluate_timeline(cues)

    # Save full animation timeline JSON
    (ROOT / "animation_timeline.json").write_text(json.dumps({
        "fps": FPS,
        "duration_s": DURATION,
        "frame_count": N_FRAMES,
        "resolution": [OUT_W, OUT_H],
        "rhubarb_source": "audio/elena_lipsync_rhubarb.json",
        "frames": timeline,
    }, indent=2))
    print(f"Prepared {len(timeline)} frames of animation timeline")

    bg_master = prepare_background()

    # Pipe raw RGB24 frames directly to ffmpeg (zero 1.5GB temp PNG bloat!)
    out_mp4 = ROOT / "elena_pathb_proof_12s.mp4"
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

    # Subtle vignette mask (precomputed once)
    yy, xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    nx = (xx / OUT_W - 0.5) * 2.0
    ny = (yy / OUT_H - 0.5) * 2.0
    vig = np.clip(1.0 - 0.22 * (nx * nx + ny * ny), 0.72, 1.0)[:, :, None]

    # Subtle cool-evening / warm-right ambient grade on character so she integrates into the rainy station!
    grade_r = (0.94 + 0.05 * np.clip(nx, -1, 1))[:, :, None]
    grade_g = np.full((OUT_H, OUT_W, 1), 0.95, dtype=np.float32)
    grade_b = (1.01 - 0.04 * np.clip(nx, -1, 1))[:, :, None]
    char_grade = np.concatenate([grade_r, grade_g, grade_b], axis=2)

    base_scale = 1.48  # 1080 / ~730px canonical bust -> large clear medium close-up!

    for idx, fd in enumerate(timeline):
        t = fd["time_s"]
        cam = fd["camera"]
        params = fd["params"]
        mweights = fd["mouth_weights"]

        # 1. Background with slower optical parallax push-in
        bg_zoom = 1.02 + 0.14 * (cam["zoom"] - 1.0) / 0.25
        bg = crop_zoom_bg(bg_master, bg_zoom, pan_x=-12.0 * (t / DURATION), pan_y=-6.0 * (t / DURATION))

        # 2. Render triangulated mesh character (premultiplied float32 RGBA)
        char_premul = rig.render_character(
            params=params,
            out_w=OUT_W,
            out_h=OUT_H,
            cam_cx=cam["cx"],
            cam_cy=cam["cy"],
            cam_scale=base_scale * cam["zoom"],
            mouth_weights=mweights,
        )

        # Apply subtle evening color integration to character premultiplied RGB
        char_rgb = char_premul[:, :, :3] * char_grade
        char_a = char_premul[:, :, 3:4]

        # Composite character over bokeh background (Porter-Duff SRC_OVER)
        comp = char_rgb + bg * (1.0 - char_a)

        # Subtle atmospheric rain streaks in front/around
        rain = build_rain_overlay(idx, t)
        ra = rain[:, :, 3:4]
        comp = rain[:, :, :3] * ra + comp * (1.0 - ra)

        # Subtle cinematic vignette
        comp = np.clip(comp * vig, 0.0, 1.0)
        rgb_u8 = (comp * 255.0 + 0.5).astype(np.uint8)

        proc.stdin.write(rgb_u8.tobytes())

        # Save QA frames every 0.5s (frames 0, 12, 24, ..., 276, plus final frame 287!)
        if idx % 12 == 0 or idx == N_FRAMES - 1:
            label_t = 12.0 if idx == N_FRAMES - 1 else (idx / FPS)
            qa_path = QA_DIR / f"frame_{label_t:04.1f}s.png"
            Image.fromarray(rgb_u8, "RGB").save(qa_path)

        if idx % 48 == 0 or idx == N_FRAMES - 1:
            print(f"  Rendered frame {idx + 1}/{N_FRAMES} (t={t:.2f}s, viseme={params['mouth_viseme']}, hx={params['head_angle_x']:.1f}°, arm={params['arm_gesture']:.2f}) [{time.time() - t0:.1f}s]")

    proc.stdin.close()
    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"ffmpeg failed ({ret}):\n{stderr_out}")

    print(f"DONE! Rendered {out_mp4} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
