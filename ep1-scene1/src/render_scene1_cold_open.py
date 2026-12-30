#!/usr/bin/env python3
"""
Render Episode 1 Scene 1 Cold Open (~55.0s, 1920x1080 @ 24fps = 1320 frames):
  ep1-scene1/scene1_cold_open.mp4 + ep1-scene1/scene1_qa_sheet.jpg

Shots per final-phase1/EPISODE_001_SCRIPT.md (Act I, Shots 1.1-1.5 + End Card):
- Shot 1.1 [0.0-8.0s]:   Rainy Platform 2 establishing wide, slow push-in, approaching 6:15 train headlights
- Shot 1.2 [8.0-18.0s]:  Adrian medium shot + Polaroid photo tucked in palm, VO narration, distant horn
- Shot 1.3 [18.0-26.0s]: Adrian 85mm close-up + gliding amber train window bokeh + Polaroid close-up + Rhubarb lipsync
- Shot 1.4 [26.0-41.0s]: OTS past Adrian's shoulder -> Elena v3 memory flash (barrette + 5-finger hand + Rhubarb lipsync)
- Shot 1.5 [41.0-50.5s]: Train doors slide open (layered door animation) onto empty wet platform + original piano motif
- Shot 1.6 [50.5-55.0s]: Warm golden sunlight transition + "ONE YEAR EARLIER" end card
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
    smoothstep,
    smootherstep,
    interp_keys,
    blink_pulse,
    crop_zoom_bg,
    build_bg_rain,
    apply_rim_and_grade,
)

RHUBARB_TO_VISEME = {"X": "closed", "A": "closed", "B": "EE", "C": "EE", "D": "AA", "E": "OO", "F": "OO", "G": "FV", "H": "L"}

ROOT = Path("/home/hatch/workspace/romantic-anime/ep1-scene1")
ELENA_MANIFEST = ROOT / "parts_elena_v3" / "parts_manifest.json"
ADRIAN_MANIFEST = ROOT / "parts_adrian" / "parts_manifest.json"
AUDIO_DIR = ROOT / "audio" / "scene1"
MASTER_WAV = AUDIO_DIR / "scene1_master_55s.wav"
QA_DIR = ROOT / "scene1" / "qa_frames"
QA_DIR.mkdir(parents=True, exist_ok=True)

OUT_W, OUT_H = 1920, 1080
FPS = 24
DURATION = 55.0
N_FRAMES = int(DURATION * FPS)  # 1320 frames


def load_bg_1080(path: Path, blur_r: float = 0.0) -> np.ndarray:
    im = Image.open(path).convert("RGB").resize((OUT_W, OUT_H), Image.Resampling.LANCZOS)
    if blur_r > 0:
        im = im.filter(ImageFilter.GaussianBlur(radius=blur_r))
    return np.array(im, dtype=np.float32) / 255.0


def lookup_viseme(cues: list, t: float, default_vis: str = "rest_sad") -> str:
    for c in cues:
        if c["start"] <= t < c["end"]:
            v = RHUBARB_TO_VISEME.get(c["value"], default_vis)
            return default_vis if v == "closed" else v
    return default_vis


def alpha_over_rgb(bg: np.ndarray, fg_rgba: np.ndarray, x0: int, y0: int, opacity: float = 1.0):
    """In-place composite RGBA uint8 image onto float32 RGB canvas [0..1]."""
    fh, fw, _ = fg_rgba.shape
    x1, y1 = x0 + fw, y0 + fh
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(OUT_W, x1), min(OUT_H, y1)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    sx0, sy0 = cx0 - x0, cy0 - y0
    sx1, sy1 = sx0 + (cx1 - cx0), sy0 + (cy1 - cy0)
    patch = fg_rgba[sy0:sy1, sx0:sx1].astype(np.float32) / 255.0
    a = patch[:, :, 3:4] * opacity
    bg[cy0:cy1, cx0:cx1] = patch[:, :, :3] * a + bg[cy0:cy1, cx0:cx1] * (1.0 - a)


def add_train_headlights(bg: np.ndarray, u: float) -> np.ndarray:
    """Add approaching twin 6:15 commuter train headlights far down the right-hand curving tracks."""
    if u <= 0.0:
        return bg
    out = bg.copy()
    # Track vanishing point on bg_station_wide_empty.jpg is around (1180, 560) curving gently toward (1310, 620)
    hx = 1175.0 + 95.0 * (u ** 1.6)
    hy = 552.0 + 48.0 * (u ** 1.6)
    sep = 12.0 + 28.0 * (u ** 1.5)
    rad = 10.0 + 26.0 * (u ** 1.4)

    yy, xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    glow = np.zeros((OUT_H, OUT_W), dtype=np.float32)
    for dx in (-sep * 0.5, sep * 0.5):
        d2 = (xx - (hx + dx)) ** 2 + (yy - hy) ** 2
        # Bright core + soft misty halo
        glow += np.exp(-d2 / (2.0 * (rad * 0.35) ** 2)) * 1.15
        glow += np.exp(-d2 / (2.0 * (rad * 2.2) ** 2)) * 0.42
    # Faint warm reflection streak on wet rails below headlights
    ry = hy + 45.0 + 55.0 * u
    d_rail = ((xx - hx) / (sep * 1.4 + 25.0)) ** 2 + ((yy - ry) / (38.0 + 50.0 * u)) ** 2
    glow += np.exp(-d_rail) * 0.20

    intensity = smoothstep(min(1.0, u * 1.4)) * (0.45 + 0.55 * u)
    glow = np.clip(glow * intensity, 0.0, 1.5)[:, :, None]
    warm_col = np.array([1.0, 0.88, 0.62], dtype=np.float32)[None, None, :]
    out = np.clip(out + glow * warm_col * 0.68, 0.0, 1.0)
    return out


def add_gliding_train_bokeh(bg: np.ndarray, t_local: float, dur: float) -> np.ndarray:
    """Amber commuter train window bokeh gliding past behind Adrian in Shot 1.3 and slowing to a stop."""
    out = bg.copy()
    # Decelerate smoothly: x_offset slows from fast glide to stop at t_local ~ 6.8s
    u = min(1.0, t_local / max(1e-5, dur * 0.88))
    ease_stop = 1.0 - (1.0 - u) ** 2.6
    shift = 1850.0 * (1.0 - ease_stop)

    im = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # Row of warm glowing amber commuter train windows across mid-background (y=260..540)
    for k in range(-2, 10):
        wx = int(k * 340 - (shift % 340) + 120)
        d.rounded_rectangle((wx, 285, wx + 220, 485), radius=24, fill=(255, 198, 118, 95))
        d.rounded_rectangle((wx + 20, 305, wx + 200, 465), radius=18, fill=(255, 224, 158, 75))
    im = im.filter(ImageFilter.GaussianBlur(radius=22))
    arr = np.array(im, dtype=np.float32) / 255.0
    fade_in = smoothstep(min(1.0, t_local / 1.0))
    a = arr[:, :, 3:4] * fade_in * 0.82
    out = np.clip(out + arr[:, :, :3] * a, 0.0, 1.0)
    return out


def composite_sliding_train_doors(bg: np.ndarray, open_frac: float) -> np.ndarray:
    """
    Animated layered silver-steel commuter train doors over the open doorway of bg_station_train_doors.jpg!
    Doorway quad on 1920x1080 bg_station_train_doors.jpg:
      Left edge: x~1056 (y=360..845), Right edge: x~1302 (y=320..908)
    When open_frac=0.0, both door leaves meet cleanly at center seam (x~1179).
    When open_frac=1.0, both door leaves slide smoothly apart revealing the empty warm-lit vestibule!
    """
    if open_frac >= 0.995:
        return bg
    out = bg.copy()
    im = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Doorway corner geometry (perspective-matched to bg_station_train_doors.jpg!)
    tl = (1052.0, 370.0)
    tr = (1304.0, 318.0)
    br = (1304.0, 912.0)
    bl = (1052.0, 848.0)

    def lerp2(a, b, s):
        return (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s)

    # Doorway clip mask so doors slide smoothly into the train wall pockets!
    clip_m = Image.new("L", (OUT_W, OUT_H), 0)
    ImageDraw.Draw(clip_m).polygon([tl, tr, br, bl], fill=255)

    # Left door leaf occupies s in [0.0 - shift, 0.50 - shift]; Right leaf in [0.50 + shift, 1.0 + shift]
    shift = 0.51 * smoothstep(open_frac)

    def draw_door_leaf(s0, s1):
        p_tl = lerp2(tl, tr, s0)
        p_tr = lerp2(tl, tr, s1)
        p_br = lerp2(bl, br, s1)
        p_bl = lerp2(bl, br, s0)
        # Brushed silver-slate stainless steel door body
        d.polygon([p_tl, p_tr, p_br, p_bl], fill=(78, 88, 102, 250), outline=(36, 42, 52, 255))
        # Matching coastal teal waist stripe across door (matches train livery!)
        st_tl = lerp2(p_tl, p_bl, 0.56)
        st_tr = lerp2(p_tr, p_br, 0.56)
        st_br = lerp2(p_tr, p_br, 0.72)
        st_bl = lerp2(p_tl, p_bl, 0.72)
        d.polygon([st_tl, st_tr, st_br, st_bl], fill=(42, 86, 94, 248))
        # Recessed frosted/warm-glowing door window pane
        w_tl = lerp2(lerp2(p_tl, p_tr, 0.16), lerp2(p_bl, p_br, 0.16), 0.10)
        w_tr = lerp2(lerp2(p_tl, p_tr, 0.84), lerp2(p_bl, p_br, 0.84), 0.10)
        w_br = lerp2(lerp2(p_tl, p_tr, 0.84), lerp2(p_bl, p_br, 0.84), 0.48)
        w_bl = lerp2(lerp2(p_tl, p_tr, 0.16), lerp2(p_bl, p_br, 0.16), 0.48)
        d.polygon([w_tl, w_tr, w_br, w_bl], fill=(214, 184, 134, 165), outline=(44, 52, 62, 240))
        # Rubber center weather-seal strip
        d.line([p_tr, p_br], fill=(24, 28, 34, 255), width=5)

    draw_door_leaf(-shift, 0.50 - shift)
    draw_door_leaf(0.50 + shift, 1.0 + shift)

    # Clip strictly to doorway opening
    arr = np.array(im, dtype=np.float32) / 255.0
    cm = (np.array(clip_m, dtype=np.float32) / 255.0)[:, :, None]
    a = arr[:, :, 3:4] * cm
    out = arr[:, :, :3] * a + out * (1.0 - a)
    return out


def render_end_card(t_local: float, dur: float) -> np.ndarray:
    """Warm golden sunlight bloom + clean minimal serif end card: ONE YEAR EARLIER."""
    im = Image.new("RGB", (OUT_W, OUT_H), (246, 228, 194))
    arr = np.array(im, dtype=np.float32) / 255.0
    yy, xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    nx = (xx / OUT_W - 0.5) * 2.0
    ny = (yy / OUT_H - 0.5) * 2.0
    # Soft sunlit radial glow (warm cream center -> soft golden-amber edge)
    r2 = nx * nx + ny * ny
    glow = np.clip(1.0 - 0.28 * r2, 0.65, 1.0)[:, :, None]
    arr = np.clip(arr * glow, 0.0, 1.0)
    im_out = Image.fromarray((arr * 255.0).astype(np.uint8), "RGB")

    # Crisp minimal dark-espresso serif title fading in gently
    txt_a = smoothstep(min(1.0, max(0.0, (t_local - 0.45) / 1.1))) * smoothstep(min(1.0, max(0.0, (dur - t_local) / 0.7)))
    if txt_a > 0.01:
        txt_lay = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 0))
        td = ImageDraw.Draw(txt_lay)
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 56)
            sub_f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 22)
        except Exception:
            font = ImageFont.load_default()
            sub_f = ImageFont.load_default()
        title = "O N E   Y E A R   E A R L I E R"
        bbox = td.textbbox((0, 0), title, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = (OUT_W - tw) // 2
        ty = (OUT_H - th) // 2 - 12
        td.text((tx, ty), title, fill=(58, 42, 32, int(235 * txt_a)), font=font)
        # Delicate horizontal hairline rule clearly below YEAR baseline (~16px lower than v1)
        td.line([(OUT_W // 2 - 160, ty + th + 44), (OUT_W // 2 + 160, ty + th + 44)], fill=(120, 88, 60, int(150 * txt_a)), width=2)
        im_out = Image.alpha_composite(im_out.convert("RGBA"), txt_lay).convert("RGB")
    return np.array(im_out, dtype=np.float32) / 255.0


def main():
    t0 = time.time()
    rig_elena = ElenaRig(manifest_path=ELENA_MANIFEST)
    rig_adrian = ElenaRig(manifest_path=ADRIAN_MANIFEST)

    cues_ad = json.loads((AUDIO_DIR / "shot13_adrian_lipsync.json").read_text()).get("mouthCues", [])
    cues_el = json.loads((AUDIO_DIR / "shot14_elena_lipsync.json").read_text()).get("mouthCues", [])

    # Preload painted backgrounds & layered props
    bg_wide = load_bg_1080(ROOT / "assets" / "bg_station_wide_empty.jpg", blur_r=0.0)
    bg_bokeh = load_bg_1080(ROOT / "assets" / "bg_rainy_station_bokeh.jpg", blur_r=5.0)
    bg_doors = load_bg_1080(ROOT / "assets" / "bg_station_train_doors.jpg", blur_r=0.0)

    # Polaroid photo prop (resized for Shot 1.2 medium & Shot 1.3 close-up!)
    pol_raw = Image.open(ROOT / "parts_adrian" / "prop_polaroid_cutout.png").convert("RGBA")
    pol_med = np.array(pol_raw.resize((135, 165), Image.Resampling.LANCZOS).rotate(10, expand=True, resample=Image.Resampling.BICUBIC))
    pol_cu = np.array(pol_raw.resize((320, 390), Image.Resampling.LANCZOS).rotate(-8, expand=True, resample=Image.Resampling.BICUBIC))

    # Split-layer Adrian Polaroid grip (fingers BEHIND card, thumb IN FRONT of card corner!)
    ad_grip_back_raw = Image.open(ROOT / "hand_library" / "adrian_polaroid_grip_back.png").convert("RGBA")
    ad_grip_front_raw = Image.open(ROOT / "hand_library" / "adrian_polaroid_grip_front.png").convert("RGBA")
    ad_grip_back_cu = np.array(ad_grip_back_raw.resize((360, 360), Image.Resampling.LANCZOS))
    ad_grip_front_cu = np.array(ad_grip_front_raw.resize((360, 360), Image.Resampling.LANCZOS))
    # Scaled split-layer grip for Shot 1.2 medium (aligned seamlessly to Adrian's wristwatch & left wrist!)
    ad_grip_back_med = np.array(ad_grip_back_raw.resize((138, 138), Image.Resampling.LANCZOS).rotate(52, expand=True, resample=Image.Resampling.BICUBIC))
    ad_grip_front_med = np.array(ad_grip_front_raw.resize((138, 138), Image.Resampling.LANCZOS).rotate(52, expand=True, resample=Image.Resampling.BICUBIC))

    # Adrian OTS foreground back-of-head + shoulder (softly defocused for 85mm shallow DoF!)
    ots_raw = Image.open(ROOT / "parts_adrian" / "adrian_ots_back_head.png").convert("RGBA")
    ots_fg = np.array(ots_raw.resize((780, 975), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=6.5)))

    # Precompute vignette, cool-warm station grade, and rim light field
    yy, xx = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    nx = (xx / OUT_W - 0.5) * 2.0
    ny = (yy / OUT_H - 0.5) * 2.0
    vig = np.clip(1.0 - 0.25 * (nx * nx + ny * ny), 0.68, 1.0)[:, :, None]
    grade_r = (0.91 + 0.09 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    grade_g = (0.94 + 0.03 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    grade_b = (1.03 - 0.07 * np.clip(nx + 0.15, -1.0, 1.0))[:, :, None]
    char_grade_cool = np.concatenate([grade_r, grade_g, grade_b], axis=2)
    # Warm nostalgic memory grade for Elena in Shot 1.4!
    char_grade_mem = np.ones((OUT_H, OUT_W, 3), dtype=np.float32) * np.array([1.06, 1.01, 0.90], dtype=np.float32)[None, None, :]
    right_light_field = np.clip((nx - 0.02) / 0.24, 0.0, 1.0) * np.clip((1.35 - ny) / 1.45, 0.65, 1.0)

    out_mp4 = ROOT / "scene1_cold_open.mp4"
    ff_cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", str(MASTER_WAV),
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    # Keyframes to save for director check & scene1_qa_sheet.jpg (12 representative frames across all 6 beats!)
    qa_seconds = [1.5, 6.5, 10.5, 15.0, 20.5, 24.0, 28.5, 34.5, 38.5, 42.0, 46.5, 52.5]
    qa_indices = {int(round(s * FPS)): s for s in qa_seconds}
    saved_qa = {}

    for f in range(N_FRAMES):
        t = f / FPS

        # =====================================================================
        # SHOT 1.1 [0.0 - 8.0s]: RAINY STATION ESTABLISHING WIDE + HEADLIGHTS
        # =====================================================================
        if t < 8.0:
            u = t / 8.0
            comp = crop_zoom_bg(bg_wide, 1.00 + 0.11 * smootherstep(u), pan_x=-18.0 * u, pan_y=-8.0 * u)
            # Twin headlights of 6:15 commuter train pierce the indigo mist from t=2.0s..8.0s
            hl_u = max(0.0, (t - 1.8) / 6.2)
            comp = add_train_headlights(comp, hl_u)
            # Layered rain streaks
            rain = build_bg_rain(t)
            ra = rain[:, :, 3:4] * 1.15
            comp = np.clip(rain[:, :, :3] * ra + comp * (1.0 - ra), 0.0, 1.0)
            # Gentle fade-in from black (0.0..0.9s)
            if t < 0.9:
                comp *= smoothstep(t / 0.9)

        # =====================================================================
        # SHOT 1.2 [8.0 - 18.0s]: ADRIAN MEDIUM SHOT + POLAROID IN PALM (VO)
        # =====================================================================
        elif t < 18.0:
            tl = t - 8.0
            u = tl / 10.0
            bg = crop_zoom_bg(bg_bokeh, 1.02 + 0.10 * smootherstep(u), pan_x=16.0 * u, pan_y=-6.0 * u)
            rain = build_bg_rain(t)
            bg = rain[:, :, :3] * rain[:, :, 3:4] + bg * (1.0 - rain[:, :, 3:4])

            b1 = blink_pulse(tl, 2.6, 0.10, 0.04, 0.14)
            b2 = blink_pulse(tl, 7.1, 0.14, 0.06, 0.18)
            blink = max(b1, b2)
            breath = 0.5 + 0.5 * math.sin(2.0 * math.pi * (tl / 4.4))
            params = {
                "head_angle_x": interp_keys(tl, [(0.0, 14.0), (4.5, 11.0), (7.5, 5.0), (10.0, 3.0)]),
                "head_angle_y": interp_keys(tl, [(0.0, -3.0), (5.5, -6.5), (10.0, -5.0)]),
                "head_angle_z": interp_keys(tl, [(0.0, -1.2), (6.0, 1.0), (10.0, 0.5)]),
                "eye_gaze_x": interp_keys(tl, [(0.0, 0.30), (5.5, 0.15), (10.0, 0.05)]),
                "eye_gaze_y": interp_keys(tl, [(0.0, -0.10), (5.5, -0.35), (10.0, -0.30)]),
                "eye_blink_l": blink, "eye_blink_r": blink, "blink_style": "sad_slow" if b2 > b1 else "natural",
                "eye_wide": 0.0, "brow_l_y": -0.30, "brow_r_y": -0.30, "brow_shape": -0.35,
                "furrow_amount": 0.20, "blush_amount": 0.0, "tearful_amount": 0.0,
                "mouth_viseme": "rest_sad", "mouth_open": 0.0,
                "body_lean": -0.08 + 0.10 * smootherstep(u), "breath": breath,
                "shoulder": 0.12 * breath, "arm_gesture": 0.68 + 0.05 * math.sin(tl * 1.1),
                "hide_hand": True,
                "hair_sway_l": 0.06 * math.sin(tl * 2.0), "hair_sway_r": 0.06 * math.cos(tl * 1.8),
                "hair_sway_back": 0.04 * math.sin(tl * 1.6), "bangs_bounce": 0.02 * math.sin(tl * 2.6),
            }
            # Place Adrian left-of-center (camera cx shifted right so Adrian stands left of frame!)
            char_premul = rig_adrian.render_character(
                params=params, out_w=OUT_W, out_h=OUT_H,
                cam_cx=510.0 - 15.0 * u, cam_cy=445.0 - 18.0 * u, cam_scale=1.18 + 0.10 * smootherstep(u),
                mouth_weights={"rest_sad": 1.0},
            )
            char_rgb, char_a = apply_rim_and_grade(char_premul, char_grade_cool, right_light_field)
            comp = char_rgb + bg * (1.0 - char_a)
            # Split-layer Polaroid grip in Shot 1.2: back fingers BEHIND card -> Polaroid -> front thumb IN FRONT of corner!
            pm_x = int(676 - 10 * u)
            pm_y = int(682 + 6 * math.sin(tl * 1.1))
            alpha_over_rgb(comp, ad_grip_back_med, pm_x + 48, pm_y + 22, opacity=0.99)
            alpha_over_rgb(comp, pol_med, pm_x, pm_y, opacity=0.99)
            alpha_over_rgb(comp, ad_grip_front_med, pm_x + 48, pm_y + 22, opacity=0.99)

        # =====================================================================
        # SHOT 1.3 [18.0 - 26.0s]: ADRIAN 85mm CLOSE-UP + POLAROID + LIPSYNC
        # =====================================================================
        elif t < 26.0:
            tl = t - 18.0
            u = tl / 8.0
            bg = crop_zoom_bg(bg_bokeh, 1.14 + 0.08 * smootherstep(u), pan_x=24.0 * u, pan_y=-4.0 * u)
            # Gliding warm amber commuter train windows bokeh behind Adrian's shoulder!
            bg = add_gliding_train_bokeh(bg, tl, 8.0)
            rain = build_bg_rain(t)
            bg = rain[:, :, :3] * (rain[:, :, 3:4] * 0.75) + bg * (1.0 - rain[:, :, 3:4] * 0.75)

            vis = lookup_viseme(cues_ad, t, "rest_sad")
            b1 = blink_pulse(tl, 3.8, 0.12, 0.05, 0.16)
            breath = 0.5 + 0.5 * math.sin(2.0 * math.pi * (tl / 4.2))
            params = {
                "head_angle_x": interp_keys(tl, [(0.0, 6.0), (2.8, 3.0), (5.5, -2.0), (8.0, -3.5)]),
                "head_angle_y": interp_keys(tl, [(0.0, -9.5), (3.0, -8.0), (5.2, -2.0), (8.0, -1.5)]),
                "head_angle_z": interp_keys(tl, [(0.0, -1.8), (4.5, 0.5), (8.0, 0.8)]),
                "eye_gaze_x": interp_keys(tl, [(0.0, 0.18), (3.5, 0.15), (5.0, -0.05), (8.0, -0.08)]),
                "eye_gaze_y": interp_keys(tl, [(0.0, -0.45), (3.2, -0.40), (5.0, -0.05), (8.0, 0.0)]),
                "eye_blink_l": b1, "eye_blink_r": b1, "blink_style": "sad_slow",
                "eye_wide": 0.0, "brow_l_y": -0.35, "brow_r_y": -0.35, "brow_shape": -0.40,
                "furrow_amount": 0.30, "blush_amount": 0.0, "tearful_amount": 0.15,
                "mouth_viseme": vis, "mouth_open": 1.0 if vis in ("AA", "EE", "OO", "FV", "L") else 0.0,
                "body_lean": 0.05, "breath": breath, "shoulder": 0.12 * breath, "arm_gesture": 0.0,
                "hair_sway_l": 0.05 * math.sin(tl * 2.2), "hair_sway_r": 0.05 * math.cos(tl * 2.0),
                "hair_sway_back": 0.03 * math.sin(tl * 1.7), "bangs_bounce": 0.02 * math.sin(tl * 2.8),
            }
            char_premul = rig_adrian.render_character(
                params=params, out_w=OUT_W, out_h=OUT_H,
                cam_cx=465.0 - 12.0 * u, cam_cy=330.0 - 12.0 * u, cam_scale=1.54 + 0.08 * smootherstep(u),
                mouth_weights={vis: 1.0},
            )
            char_rgb, char_a = apply_rim_and_grade(char_premul, char_grade_cool, right_light_field)
            comp = char_rgb + bg * (1.0 - char_a)

            # Foreground lower-right Polaroid photo with physically split grip layering:
            # 1) Back fingers BEHIND card -> 2) Polaroid card -> 3) Thumb + shadow IN FRONT of card corner!
            p_y = int(665 - 12 * math.sin(tl * 0.9))
            alpha_over_rgb(comp, ad_grip_back_cu, 1382, p_y + 132, opacity=0.99)
            alpha_over_rgb(comp, pol_cu, 1280, p_y, opacity=0.99)
            alpha_over_rgb(comp, ad_grip_front_cu, 1382, p_y + 132, opacity=0.99)

        # =====================================================================
        # SHOT 1.4 [26.0 - 41.0s]: OTS MEMORY FLASH — ELENA v3 (BARRETTE + HAND)
        # =====================================================================
        elif t < 41.0:
            tl = t - 26.0
            u = tl / 15.0
            # Warm nostalgic golden-indigo rainy station backdrop
            bg = crop_zoom_bg(bg_bokeh, 1.06 + 0.14 * smootherstep(u), pan_x=-14.0 * u, pan_y=-6.0 * u)
            # Warm memory tint over background
            bg = np.clip(bg * np.array([1.14, 1.04, 0.86], dtype=np.float32)[None, None, :] + 0.03, 0.0, 1.0)
            rain = build_bg_rain(t)
            bg = rain[:, :, :3] * (rain[:, :, 3:4] * 0.65) + bg * (1.0 - rain[:, :, 3:4] * 0.65)

            vis = lookup_viseme(cues_el, t, "rest_sad")
            b1 = blink_pulse(tl, 3.6, 0.09, 0.03, 0.13)
            b2 = blink_pulse(tl, 9.8, 0.14, 0.06, 0.18)
            blink = max(b1, b2)
            breath = 0.5 + 0.5 * math.sin(2.0 * math.pi * (tl / 3.9))
            arm_g = interp_keys(tl, [(0.0, 0.15), (3.5, 0.65), (7.5, 0.88), (12.5, 0.92), (15.0, 0.85)])
            tear_amt = interp_keys(tl, [(0.0, 0.15), (6.0, 0.45), (10.0, 0.85), (15.0, 0.95)])

            params = {
                "head_angle_x": interp_keys(tl, [(0.0, -24.0), (1.8, -8.0), (5.0, -4.0), (9.5, -2.0), (15.0, -6.0)]),
                "head_angle_y": interp_keys(tl, [(0.0, -4.0), (4.5, -1.5), (9.5, -5.5), (15.0, -4.0)]),
                "head_angle_z": interp_keys(tl, [(0.0, -2.5), (5.5, 2.0), (11.0, -3.0), (15.0, -2.0)]),
                "eye_gaze_x": interp_keys(tl, [(0.0, -0.35), (2.2, -0.10), (7.0, -0.05), (15.0, -0.12)]),
                "eye_gaze_y": interp_keys(tl, [(0.0, -0.10), (6.0, 0.05), (10.5, -0.15), (15.0, -0.10)]),
                "eye_blink_l": blink, "eye_blink_r": blink, "blink_style": "sad_slow" if b2 > b1 else "natural",
                "eye_wide": 0.0, "brow_l_y": 0.25, "brow_r_y": 0.25, "brow_shape": -0.55,
                "furrow_amount": 0.35, "blush_amount": 0.15, "tearful_amount": tear_amt,
                "mouth_viseme": vis, "mouth_open": 1.0 if vis in ("AA", "EE", "OO", "FV", "L") else 0.0,
                "body_lean": -0.06, "breath": breath, "shoulder": 0.15 * breath + 0.12 * arm_g,
                "arm_gesture": arm_g,
                "hair_sway_l": 0.14 * math.sin(tl * 1.9), "hair_sway_r": 0.14 * math.cos(tl * 1.7),
                "hair_sway_back": 0.08 * math.sin(tl * 1.5), "bangs_bounce": 0.04 * math.sin(tl * 2.4),
            }
            # Position Elena on center-right of frame (OTS framing!)
            char_premul = rig_elena.render_character(
                params=params, out_w=OUT_W, out_h=OUT_H,
                cam_cx=340.0 + 18.0 * u, cam_cy=395.0 - 22.0 * u, cam_scale=1.34 + 0.14 * smootherstep(u),
                mouth_weights={vis: 1.0},
            )
            char_rgb, char_a = apply_rim_and_grade(char_premul, char_grade_mem, right_light_field)
            comp = char_rgb + bg * (1.0 - char_a)

            # Foreground left: Adrian's softly blurred OTS shoulder + back-of-head (gentle breathing sway!)
            ots_x = int(-165 - 12 * u)
            ots_y = int(175 + 6 * math.sin(tl * 1.4))
            alpha_over_rgb(comp, ots_fg, ots_x, ots_y, opacity=0.95)

            # Soft golden dreamlike memory flash-in (26.0..26.6s) and flash-out (40.4..41.0s)
            if tl < 0.65:
                w_fl = (1.0 - smoothstep(tl / 0.65)) * 0.55
                comp = np.clip(comp * (1.0 - w_fl) + np.array([1.0, 0.92, 0.78]) * w_fl, 0.0, 1.0)
            elif tl > 14.35:
                w_fl = smoothstep((tl - 14.35) / 0.65) * 0.60
                comp = np.clip(comp * (1.0 - w_fl) + np.array([0.92, 0.90, 0.88]) * w_fl, 0.0, 1.0)

        # =====================================================================
        # SHOT 1.5 [41.0 - 50.5s]: TRAIN DOORS SLIDE OPEN ON EMPTY PLATFORM
        # =====================================================================
        elif t < 50.5:
            tl = t - 41.0
            u = tl / 9.5
            comp = crop_zoom_bg(bg_doors, 1.00 + 0.06 * smootherstep(u), pan_x=10.0 * u, pan_y=-4.0 * u)
            # Layered sliding train doors: closed 0.0..0.4s, slide smoothly open 0.4..2.0s!
            door_open = max(0.0, min(1.0, (tl - 0.40) / 1.60))
            comp = composite_sliding_train_doors(comp, door_open)
            # Steady rain falling onto empty wet platform & puddles
            rain = build_bg_rain(t)
            ra = rain[:, :, 3:4] * 1.05
            comp = np.clip(rain[:, :, :3] * ra + comp * (1.0 - ra), 0.0, 1.0)
            # Warm golden sunlight bloom transition into End Card (49.3..50.5s)
            if tl > 8.3:
                g_u = smootherstep((tl - 8.3) / 1.2)
                gold = np.array([0.96, 0.89, 0.76], dtype=np.float32)[None, None, :]
                comp = comp * (1.0 - g_u) + gold * g_u

        # =====================================================================
        # SHOT 1.6 [50.5 - 55.0s]: WARM GOLDEN END CARD — "ONE YEAR EARLIER"
        # =====================================================================
        else:
            tl = t - 50.5
            comp = render_end_card(tl, 4.5)

        # Final subtle vignette & filmic S-curve (skip heavy dark vignette on golden end card)
        if t < 50.5:
            comp = np.clip(comp * vig, 0.0, 1.0)
        comp = np.clip(comp * 0.96 + (comp * comp * (3.0 - 2.0 * comp)) * 0.04, 0.0, 1.0)
        rgb_u8 = (comp * 255.0 + 0.5).astype(np.uint8)
        proc.stdin.write(rgb_u8.tobytes())

        if f in qa_indices:
            im_qa = Image.fromarray(rgb_u8, "RGB")
            im_qa.save(QA_DIR / f"scene1_t{qa_indices[f]:04.1f}s.png")
            saved_qa[qa_indices[f]] = im_qa

        if f % 120 == 0 or f == N_FRAMES - 1:
            print(f"  Scene 1 frame {f + 1}/{N_FRAMES} (t={t:.2f}s) [{time.time() - t0:.1f}s]")

    proc.stdin.close()
    stderr_out = proc.stderr.read().decode("utf-8", errors="ignore")
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed:\n{stderr_out}")

    # Build 12-panel Scene 1 Director QA Contact Sheet (ep1-scene1/scene1_qa_sheet.jpg)
    tw, th = 480, 270
    sheet = Image.new("RGB", (tw * 4, th * 3 + 52), (20, 24, 32))
    sd = ImageDraw.Draw(sheet)
    try:
        ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        fl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    except Exception:
        ft = ImageFont.load_default()
        fl = ImageFont.load_default()
    sd.text((20, 14), "EPISODE 1 SCENE 1 COLD OPEN (~55s) — DIRECTOR QA CONTACT SHEET (SHOTS 1.1 – 1.6)", fill=(244, 238, 224), font=ft)

    labels = {
        1.5: "1.1 Wide Station (1.5s)",
        6.5: "1.1 Approaching 6:15 (6.5s)",
        10.5: "1.2 Adrian Medium VO (10.5s)",
        15.0: "1.2 Adrian + Photo (15.0s)",
        20.5: "1.3 Adrian CU + Bokeh (20.5s)",
        24.0: "1.3 Adrian Lipsync (24.0s)",
        28.5: "1.4 OTS Elena Memory (28.5s)",
        34.5: "1.4 Elena Lipsync (34.5s)",
        38.5: "1.4 Elena Tearful (38.5s)",
        42.0: "1.5 Doors Opening (42.0s)",
        46.5: "1.5 Empty Platform (46.5s)",
        52.5: "1.6 End Card (52.5s)",
    }
    for i, ts in enumerate(qa_seconds):
        r_i, c_i = divmod(i, 4)
        thumb = saved_qa[ts].resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (c_i * tw, 52 + r_i * th))
        sd.rectangle((c_i * tw + 6, 52 + r_i * th + 6, c_i * tw + 260, 52 + r_i * th + 28), fill=(16, 20, 28))
        sd.text((c_i * tw + 12, 52 + r_i * th + 9), labels[ts], fill=(248, 222, 170), font=fl)

    sheet.save(ROOT / "scene1_qa_sheet.jpg", quality=94)
    print(f"DONE! Rendered {out_mp4} + scene1_qa_sheet.jpg in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
