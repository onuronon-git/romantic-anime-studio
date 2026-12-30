#!/usr/bin/env python3
"""
1920x1080 24fps Cinematic Pilot Scene Renderer for Paran's Romantic Anime Studio.
Reads data-driven JSON scene config (episodes/*/scenes/*.json), composites:
  - 5-layer parallax rainy train station
  - Cleanly keyed original character cutouts from approved turnaround & expression sheets
  - Subtle acting: breathing, organic blinking, viseme lip-sync, rain rim-lighting
  - 3-depth animated rain streaks, puddle splashes, train headlight sweep
  - Local Piper TTS dialogue + original ambient rain audio mix via FFmpeg
"""
import argparse
import json
import math
import random
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene_manager import REPO_ROOT, load_scene, scene_total_duration


def ease_in_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def key_light_grey_bg(img_rgb: Image.Image, has_guide_lines: bool = True, clean_interior_loops: bool = False) -> Image.Image:
    """
    Flood-fill keys the flat studio light-grey background (#EAECEF) from top/left/right
    borders while strictly protecting warm ivory/white clothing (where R > B).
    When clean_interior_loops=True (e.g. Elena's long-hair/neck loop), also keys
    enclosed cool-grey studio background pockets inside the lower hair-neck region
    without touching her warm ivory blouse or eyes.
    """
    arr = np.array(img_rgb.convert("RGB"), dtype=np.int16)
    h, w, _ = arr.shape
    # Sample top & side borders for true studio grey median
    border = np.concatenate([arr[0, :], arr[:, 0], arr[:, -1]], axis=0)
    bg_med = np.median(border, axis=0)

    dist = np.sqrt(np.sum((arr - bg_med) ** 2, axis=-1))
    sat = np.max(arr, axis=-1) - np.min(arr, axis=-1)
    # Studio bg (#EAECEF) is neutral/cool (B >= R - 2); warm ivory blouse/skin has R > B + 2
    is_cool_grey = (arr[..., 2] >= arr[..., 0] - 2)

    if has_guide_lines:
        is_bg_cand = (dist < 54) & (sat < 26) & is_cool_grey
    else:
        is_bg_cand = (dist < 22) & (sat < 14) & is_cool_grey

    # BFS flood-fill ONLY from top, left, and right borders (never bottom edge where torso/blouse sits)
    visited = np.zeros((h, w), dtype=bool)
    from collections import deque
    q = deque()
    for x in range(w):
        if is_bg_cand[0, x]:
            visited[0, x] = True
            q.append((0, x))
    for y in range(h):
        if is_bg_cand[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_bg_cand[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_cand[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    if clean_interior_loops:
        # Clean trapped cool-grey studio background wedges enclosed between long hair & neck/shoulders
        # Strictly restricted to the side hair-gap zones (never center blouse x in [0.35w, 0.65w] or eyes y < 0.56h)
        y_lo, y_hi = int(h * 0.56), int(h * 0.96)
        inner_cand = (dist < 24) & (sat < 14) & (arr[..., 2] >= arr[..., 0] - 1) & (arr[..., 0] > 215)
        for y in range(y_lo, y_hi):
            for x in range(w):
                # Skip central neck/blouse column so ivory blouse is 100% protected
                if int(w * 0.34) <= x <= int(w * 0.66):
                    continue
                if inner_cand[y, x] and not visited[y, x]:
                    # Flood-fill this trapped cool-grey pocket within outer hair-gap bands
                    visited[y, x] = True
                    pq = deque([(y, x)])
                    while pq:
                        cy, cx = pq.popleft()
                        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                            if y_lo <= ny < y_hi and 0 <= nx < w and not (int(w * 0.34) <= nx <= int(w * 0.66)):
                                if not visited[ny, nx] and inner_cand[ny, nx]:
                                    visited[ny, nx] = True
                                    pq.append((ny, nx))

    alpha = np.where(visited, 0, 255).astype(np.uint8)
    # Soft 1px feather on alpha edge for clean anti-aliased compositing
    alpha_img = Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(radius=0.8))
    rgba = img_rgb.convert("RGBA")
    rgba.putalpha(alpha_img)
    return rgba


def grade_character_for_rainy_station(rgba: Image.Image, rim_side: str = "right", warm_memory: bool = False) -> Image.Image:
    """Integrates daylight studio sheet character into rainy evening station lighting with amber/cool rim."""
    arr = np.array(rgba, dtype=np.float32)
    rgb = arr[..., :3]
    alpha = arr[..., 3:4] / 255.0

    if warm_memory:
        # Soft nostalgic warm-cool balance for memory beat
        tint = np.array([0.92, 0.88, 0.90], dtype=np.float32)
        rim_col = np.array([250.0, 210.0, 155.0], dtype=np.float32)
    else:
        # Rainy indigo ambient integration
        tint = np.array([0.74, 0.80, 0.92], dtype=np.float32)
        rim_col = np.array([245.0, 188.0, 112.0], dtype=np.float32)

    graded = rgb * tint

    # Subtle edge rim light on the train-facing side
    h, w = alpha.shape[:2]
    a2d = alpha[..., 0]
    shift = 6
    if rim_side == "right":
        shifted = np.pad(a2d[:, shift:], ((0, 0), (0, shift)), mode="constant")
    else:
        shifted = np.pad(a2d[:, :-shift], ((0, 0), (shift, 0)), mode="constant")
    edge = np.clip(a2d - shifted, 0.0, 1.0)[..., None]
    graded = graded * (1.0 - 0.55 * edge) + rim_col * (0.55 * edge)

    out = np.concatenate([np.clip(graded, 0, 255), arr[..., 3:4]], axis=-1).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def crop_turnaround_pose(sheet_path: Path, view_index: int, total_views: int = 6) -> Image.Image:
    """Extracts 1 of 6 turnaround views (0=front, 1=3/4L, 2=3/4R, 3=profL, 4=profR, 5=back)."""
    img = Image.open(sheet_path).convert("RGB")
    w, h = img.size
    # Slight margins to keep each figure cleanly isolated
    margin_x = int(w * 0.015)
    usable_w = w - 2 * margin_x
    cw = usable_w / total_views
    x0 = int(margin_x + view_index * cw)
    x1 = int(margin_x + (view_index + 1) * cw)
    y0 = int(h * 0.05)
    y1 = int(h * 0.96)
    crop = img.crop((x0, y0, x1, y1))
    return key_light_grey_bg(crop)


def crop_expression_portrait(sheet_path: Path, row: int, col: int, clean_interior_loops: bool = True) -> Image.Image:
    """Extracts a portrait from the 2x5 upper expression grid (row 0..1, col 0..4)."""
    img = Image.open(sheet_path).convert("RGB")
    w, h = img.size
    cw = w / 5.0
    x0 = int(col * cw + w * 0.008)
    x1 = int((col + 1) * cw - w * 0.008)
    if row == 0:
        y0, y1 = int(h * 0.095), int(h * 0.405)
    else:
        y0, y1 = int(h * 0.455), int(h * 0.765)
    crop = img.crop((x0, y0, x1, y1))
    return key_light_grey_bg(crop, has_guide_lines=False, clean_interior_loops=clean_interior_loops)


def apply_camera_transform(img: Image.Image, zoom: float, pan_x: float, pan_y: float, depth: float = 1.0) -> Image.Image:
    """Applies parallax-weighted zoom & pan to a 1920x1080 layer."""
    w, h = 1920, 1080
    eff_zoom = 1.0 + (zoom - 1.0) * (0.45 + 0.55 * depth)
    eff_px = pan_x * depth
    eff_py = pan_y * depth

    nw = max(w, int(round(w * eff_zoom)))
    nh = max(h, int(round(h * eff_zoom)))
    scaled = img.resize((nw, nh), Image.Resampling.BILINEAR)

    cx = (nw - w) / 2.0 + eff_px
    cy = (nh - h) / 2.0 + eff_py
    x0 = int(round(max(0, min(nw - w, cx))))
    y0 = int(round(max(0, min(nh - h, cy))))
    return scaled.crop((x0, y0, x0 + w, y0 + h))


def draw_rain_frame(w: int, h: int, frame_idx: int, intensity: float = 1.0) -> Image.Image:
    """Deterministic animated 3-depth slanted rain streaks + wet platform splashes."""
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer, "RGBA")
    rng = random.Random(1000)

    # 3 depth bands with different fall speeds
    bands = [
        (int(170 * intensity), 22, 1, 52, 26.0),
        (int(140 * intensity), 44, 2, 92, 48.0),
        (int(65 * intensity), 78, 3, 132, 78.0),
    ]
    for count, length, width, alpha, speed in bands:
        for _ in range(count):
            bx = rng.uniform(0, w + 240)
            by = rng.uniform(0, h + 160)
            y = (by + frame_idx * speed) % (h + 160) - 80
            x = (bx - frame_idx * speed * 0.16) % (w + 240) - 120
            draw.line([(x, y), (x - length * 0.16, y + length)], fill=(195, 222, 250, alpha), width=width)

    # Animated puddle splash rings
    srng = random.Random(frame_idx // 3 + 500)
    phase = (frame_idx % 3) / 3.0
    for _ in range(int(24 * intensity)):
        px = srng.randint(140, w - 120)
        py = srng.randint(int(h * 0.74), h - 22)
        rx = int(5 + 16 * phase)
        ry = max(2, rx // 4)
        a = int(105 * (1.0 - phase))
        draw.ellipse([px - rx, py - ry, px + rx, py + ry], outline=(195, 222, 248, a), width=1)
    return layer


def get_active_viseme(viseme_tracks: list[dict], t_global: float, character_id: str) -> str:
    for tr in viseme_tracks:
        if tr["character_id"] != character_id:
            continue
        t_local = t_global - tr["start_time"]
        if 0.0 <= t_local <= tr["duration"]:
            val = "REST"
            for cue in tr["cues"]:
                if cue["start"] <= t_local:
                    val = cue.get("anime_viseme", "REST")
                else:
                    break
            return val
    return "REST"


def get_active_subtitle(viseme_tracks: list[dict], t_global: float) -> tuple[str, str]:
    for tr in viseme_tracks:
        t_local = t_global - tr["start_time"]
        if -0.05 <= t_local <= tr["duration"] + 0.35:
            return tr["speaker_name"], tr["text"]
    return "", ""


def draw_subtle_mouth_overlay(draw: ImageDraw.ImageDraw, mx: int, my: int, scale: float, viseme: str):
    """Draws a clean anime-shaded mouth shape for active dialogue visemes on close-ups."""
    if viseme in ("REST", "MBP"):
        return  # Keep base closed illustrated mouth
    s = scale
    if viseme == "AA":
        draw.ellipse([mx - 12 * s, my - 8 * s, mx + 12 * s, my + 10 * s], fill=(125, 58, 56, 225), outline=(45, 32, 28, 235), width=max(1, int(2 * s)))
        draw.chord([mx - 9 * s, my + 1 * s, mx + 9 * s, my + 9 * s], 0, 180, fill=(185, 102, 98, 220))
    elif viseme == "EE":
        draw.rounded_rectangle([mx - 14 * s, my - 5 * s, mx + 14 * s, my + 6 * s], radius=int(4 * s), fill=(240, 235, 232, 230), outline=(45, 32, 28, 230), width=max(1, int(2 * s)))
    elif viseme == "OO":
        draw.ellipse([mx - 7 * s, my - 7 * s, mx + 7 * s, my + 8 * s], fill=(115, 52, 52, 225), outline=(45, 32, 28, 235), width=max(1, int(2 * s)))
    elif viseme in ("FV", "L"):
        draw.rounded_rectangle([mx - 10 * s, my - 4 * s, mx + 10 * s, my + 5 * s], radius=int(3 * s), fill=(150, 72, 68, 215), outline=(45, 32, 28, 225), width=max(1, int(2 * s)))


def draw_subtle_blink_overlay(draw: ImageDraw.ImageDraw, lx: int, rx: int, ey: int, scale: float, blink_amount: float):
    """Draws soft skin-toned eyelid sweep during natural blinks."""
    if blink_amount <= 0.05:
        return
    h = int(14 * scale * blink_amount)
    w = int(20 * scale)
    for ex in (lx, rx):
        draw.ellipse([ex - w, ey - int(10 * scale), ex + w, ey - int(10 * scale) + h * 2], fill=(205, 182, 172, int(235 * blink_amount)))
        if blink_amount > 0.65:
            draw.arc([ex - w + 2, ey - 2, ex + w - 2, ey + int(8 * scale)], 15, 165, fill=(42, 32, 28, 235), width=max(2, int(2.5 * scale)))


def draw_cinema_subtitle(img: Image.Image, speaker: str, text: str, font_sub, font_spk):
    if not text:
        return img
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay, "RGBA")
    w, h = img.size
    # Bottom cinema gradient bar
    bar_h = 116
    draw.rectangle([0, h - bar_h, w, h], fill=(10, 14, 22, 165))
    # Wrap text neatly if long
    words = text.split()
    lines, cur = [], ""
    for wd in words:
        cand = (cur + " " + wd).strip()
        if len(cand) > 68 and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = cand
    if cur:
        lines.append(cur)

    y_start = h - 94 if len(lines) == 2 else h - 76
    for i, ln in enumerate(lines):
        bbox = draw.textbbox((0, 0), ln, font=font_sub)
        tw = bbox[2] - bbox[0]
        tx = (w - tw) // 2
        ty = y_start + i * 38
        draw.text((tx + 2, ty + 2), ln, fill=(0, 0, 0, 220), font=font_sub)
        draw.text((tx, ty), ln, fill=(244, 246, 250, 245), font=font_sub)

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def mix_audio(scene: dict, audio_dir: Path, out_wav: Path):
    total_dur = scene_total_duration(scene)
    bed_cfg = scene.get("audio_bed", {})
    bed_path = REPO_ROOT / bed_cfg["file"]

    inputs = ["-i", str(bed_path)]
    filters = [f"[0:a]atrim=0:{total_dur:.3f},volume={bed_cfg.get('gain_db', -13.0)}dB[bed]"]
    mix_labels = ["[bed]"]

    idx = 1
    for shot in scene["shots"]:
        sid = shot["shot_id"]
        for line in shot.get("dialogue", []):
            wav_p = audio_dir / f"{sid}_{line['line_id']}_{line['character_id'].lower()}.wav"
            if not wav_p.exists():
                continue
            delay_ms = int(round((float(shot["start"]) + float(line["offset"])) * 1000))
            inputs.extend(["-i", str(wav_p)])
            lbl = f"[d{idx}]"
            filters.append(f"[{idx}:a]adelay={delay_ms}|{delay_ms},volume=1.15{lbl}")
            mix_labels.append(lbl)
            idx += 1

    n_mix = len(mix_labels)
    filter_str = ";".join(filters) + f";{''.join(mix_labels)}amix=inputs={n_mix}:duration=first:dropout_transition=0:normalize=0,alimiter=limit=0.95[out]"
    cmd = ["ffmpeg", "-y", "-v", "error"] + inputs + ["-filter_complex", filter_str, "-map", "[out]", "-ar", "44100", "-ac", "2", str(out_wav)]
    subprocess.run(cmd, check=True)


def render_pilot(scene_path: Path):
    scene = load_scene(scene_path)
    fps = int(scene.get("fps", 24))
    w, h = scene.get("resolution", [1920, 1080])
    total_dur = scene_total_duration(scene)
    total_frames = int(round(total_dur * fps))

    ep_dir = scene_path.parent.parent
    audio_dir = ep_dir / "audio"
    out_dir = ep_dir / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = out_dir / "pilot_station_hook_1080p.mp4"
    mixed_wav = audio_dir / "pilot_mixed_audio.wav"

    print(f"Mixing audio for {scene['scene_id']} ({total_dur:.1f}s)...")
    mix_audio(scene, audio_dir, mixed_wav)

    # Load viseme tracks
    viseme_tracks = []
    for shot in scene["shots"]:
        sid = shot["shot_id"]
        for line in shot.get("dialogue", []):
            vp = audio_dir / f"{sid}_{line['line_id']}_{line['character_id'].lower()}.visemes.json"
            if vp.exists():
                with open(vp, "r", encoding="utf-8") as f:
                    vd = json.load(f)
                viseme_tracks.append({
                    "character_id": line["character_id"],
                    "speaker_name": "Adrian" if line["character_id"] == "ADRIAN_001" else "Elena",
                    "start_time": float(shot["start"]) + float(line["offset"]),
                    "duration": float(vd["duration"]),
                    "cues": vd["cues"],
                    "text": line["text"],
                    "voiceover": bool(line.get("voiceover", False)),
                })

    # Load environment layers
    layers_dir = REPO_ROOT / "universe" / "locations" / "train_station_layers"
    mid_plate = Image.open(layers_dir / "02_midground_platform_train.png").convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)
    mid_bokeh = mid_plate.filter(ImageFilter.GaussianBlur(radius=9.0))
    fg_plate = Image.open(layers_dir / "03_foreground_pillar_railing.png").convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)
    light_plate = Image.open(layers_dir / "04_lighting_glow_reflections.png").convert("RGBA").resize((w, h), Image.Resampling.LANCZOS)

    # Load and prepare character plates
    adrian_turn = REPO_ROOT / "universe" / "characters" / "adrian" / "adrian_turnaround_sheet.png"
    elena_turn = REPO_ROOT / "universe" / "characters" / "elena" / "elena_turnaround_sheet.png"
    adrian_expr = REPO_ROOT / "universe" / "characters" / "adrian" / "adrian_expression_viseme_sheet.png"
    elena_expr = REPO_ROOT / "universe" / "characters" / "elena" / "elena_expression_viseme_sheet.png"

    # Adrian S02 medium pose (3/4 right from turnaround, view 2)
    adrian_med = grade_character_for_rainy_station(crop_turnaround_pose(adrian_turn, 2), rim_side="right")
    adrian_med = adrian_med.resize((int(adrian_med.width * 1.45), int(adrian_med.height * 1.45)), Image.Resampling.LANCZOS)

    # Adrian S03 close-up (clean upper-bust crop from his approved Front turnaround for sharp portrait quality)
    adrian_cu_src = crop_turnaround_pose(adrian_turn, 0)
    acw, ach = adrian_cu_src.size
    adrian_cu = grade_character_for_rainy_station(adrian_cu_src.crop((0, 0, acw, int(ach * 0.42))), rim_side="right")
    adrian_cu = adrian_cu.resize((860, int(860 * adrian_cu.height / adrian_cu.width)), Image.Resampling.LANCZOS)

    # Adrian S04 OTS dark foreground shoulder silhouette (back view 5, scaled up & blurred)
    adrian_ots = crop_turnaround_pose(adrian_turn, 5)
    ots_arr = np.array(adrian_ots, dtype=np.float32)
    ots_arr[..., :3] *= 0.32
    adrian_ots = Image.fromarray(ots_arr.astype(np.uint8), "RGBA")
    adrian_ots = adrian_ots.resize((int(adrian_ots.width * 2.55), int(adrian_ots.height * 2.55)), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=4.5))

    # Elena S04 memory portrait (Sad/Downcast from her approved expression sheet!)
    elena_mem = grade_character_for_rainy_station(crop_expression_portrait(elena_expr, 0, 4), rim_side="left", warm_memory=True)
    elena_mem = elena_mem.resize((920, int(920 * elena_mem.height / elena_mem.width)), Image.Resampling.LANCZOS)

    try:
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 31)
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", 48)
        font_sub_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    except Exception:
        font_sub = font_title = font_sub_title = ImageFont.load_default()

    # Pipe raw RGB frames directly into FFmpeg (fast, zero disk bloat)
    ffmpeg_cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
        "-i", str(mixed_wav),
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    print(f"Rendering {total_frames} frames at {w}x{h} @ {fps}fps...")
    shots = scene["shots"]

    for fidx in range(total_frames):
        t = fidx / float(fps)
        # Find active shot
        shot = shots[-1]
        for s in shots:
            if s["start"] <= t < s["start"] + s["duration"]:
                shot = s
                break

        st_local = t - float(shot["start"])
        st_dur = float(shot["duration"])
        u = ease_in_out(st_local / max(0.001, st_dur))

        cam = shot["camera"]
        zoom = cam["zoom_start"] + (cam["zoom_end"] - cam["zoom_start"]) * u
        px = cam["pan_start"][0] + (cam["pan_end"][0] - cam["pan_start"][0]) * u
        py = cam["pan_start"][1] + (cam["pan_end"][1] - cam["pan_start"][1]) * u

        sid = shot["shot_id"]
        use_bokeh = sid in ("S03_ADRIAN_CLOSEUP_YEAR", "S04_ELENA_PROMISE_MEMORY")
        base_mid = mid_bokeh if use_bokeh else mid_plate

        frame = apply_camera_transform(base_mid, zoom, px, py, depth=0.65)
        light_xf = apply_camera_transform(light_plate, zoom, px, py, depth=1.00)
        frame = Image.alpha_composite(frame, light_xf)

        # Subtle breathing & organic blink timing
        breath_y = int(round(math.sin(t * 2.0 * math.pi * 0.24) * 3.5))
        blink_cycle = t % 4.1
        blink_amt = 0.0
        if 2.60 <= blink_cycle <= 2.78:
            blink_amt = math.sin((blink_cycle - 2.60) / 0.18 * math.pi)

        # Character layer per shot
        if sid == "S02_ADRIAN_ALONE_HOOK":
            cx = int(470 - px * 0.95)
            cy = int(205 + breath_y - py * 0.95)
            frame.alpha_composite(adrian_med, dest=(cx, cy))
        elif sid == "S03_ADRIAN_CLOSEUP_YEAR":
            cx = int(490 - px * 1.05)
            cy = int(165 + breath_y - py * 1.05)
            char_copy = adrian_cu.copy()
            cdraw = ImageDraw.Draw(char_copy, "RGBA")
            vis = get_active_viseme(viseme_tracks, t, "ADRIAN_001")
            # Exact mouth & eye anchors on Adrian's front bust crop
            cw, ch = char_copy.size
            draw_subtle_mouth_overlay(cdraw, int(cw * 0.500), int(ch * 0.440), 1.35, vis)
            draw_subtle_blink_overlay(cdraw, int(cw * 0.442), int(cw * 0.558), int(ch * 0.340), 1.35, blink_amt)
            frame.alpha_composite(char_copy, dest=(cx, cy))
        elif sid == "S04_ELENA_PROMISE_MEMORY":
            # Dreamlike warm memory wash
            wash = Image.new("RGBA", (w, h), (235, 190, 140, 26))
            frame = Image.alpha_composite(frame, wash)
            # Elena right-center facing left, anchored flush to bottom edge (screen direction preserved)
            sway_x = int(round(math.sin(t * 1.1) * 3.0))
            ex = int(680 + sway_x - px * 1.0)
            ey = int(h - elena_mem.height + 18 + breath_y)
            e_copy = elena_mem.copy()
            edraw = ImageDraw.Draw(e_copy, "RGBA")
            vis_e = get_active_viseme(viseme_tracks, t, "ELENA_001")
            ew, eh = e_copy.size
            draw_subtle_mouth_overlay(edraw, int(ew * 0.50), int(eh * 0.605), 1.25, vis_e)
            draw_subtle_blink_overlay(edraw, int(ew * 0.43), int(ew * 0.57), int(eh * 0.465), 1.30, blink_amt)
            frame.alpha_composite(e_copy, dest=(ex, ey))
            # Foreground OTS Adrian left shoulder
            frame.alpha_composite(adrian_ots, dest=(int(-120 - px * 1.35), int(310 + breath_y)))

        # Foreground pillar + animated rain atmosphere
        fg_xf = apply_camera_transform(fg_plate, zoom, px, py, depth=1.32)
        frame = Image.alpha_composite(frame, fg_xf)
        rain_l = draw_rain_frame(w, h, fidx, intensity=shot.get("atmosphere", {}).get("rain_intensity", 1.0))
        frame = Image.alpha_composite(frame, rain_l)

        rgb_frame = frame.convert("RGB")

        # Gentle shot transitions (0.45s fade-in at start, 0.35s soft dip/dissolve on memory cut, fade-out at end)
        fade_mult = 1.0
        if t < 0.8:
            fade_mult = t / 0.8
        elif sid == "S04_ELENA_PROMISE_MEMORY" and st_local < 0.45:
            fade_mult = 0.55 + 0.45 * (st_local / 0.45)
        elif sid == "S05_EMPTY_PLATFORM_END":
            # Soft fade to dark for title card in last 3.2 seconds
            if st_local > 2.2:
                k = min(1.0, (st_local - 2.2) / 1.8)
                fade_mult = 1.0 - 0.82 * k

        if fade_mult < 0.999:
            rgb_frame = ImageEnhance.Brightness(rgb_frame).enhance(max(0.0, fade_mult))

        # Minimal title card on S05 end
        if sid == "S05_EMPTY_PLATFORM_END" and st_local > 2.6:
            card_alpha = min(1.0, (st_local - 2.6) / 1.0)
            if t > total_dur - 0.6:
                card_alpha *= max(0.0, (total_dur - t) / 0.6)
            ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov, "RGBA")
            t1 = "THE LAST TRAIN"
            t2 = "Episode 1 Pilot Proof  •  Original IP Studio Preview"
            b1 = od.textbbox((0, 0), t1, font=font_title)
            b2 = od.textbbox((0, 0), t2, font=font_sub_title)
            a_int = int(245 * card_alpha)
            od.text(((w - (b1[2] - b1[0])) // 2, h // 2 - 48), t1, fill=(242, 245, 250, a_int), font=font_title)
            od.text(((w - (b2[2] - b2[0])) // 2, h // 2 + 24), t2, fill=(185, 200, 222, int(215 * card_alpha)), font=font_sub_title)
            rgb_frame = Image.alpha_composite(rgb_frame.convert("RGBA"), ov).convert("RGB")
        else:
            spk, sub_txt = get_active_subtitle(viseme_tracks, t)
            if sub_txt:
                rgb_frame = draw_cinema_subtitle(rgb_frame, spk, sub_txt, font_sub, font_sub)

        proc.stdin.write(rgb_frame.tobytes())
        if (fidx + 1) % 120 == 0 or fidx == total_frames - 1:
            print(f"  Rendered {fidx + 1}/{total_frames} frames ({100*(fidx+1)/total_frames:.0f}%)")

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg failed with exit code {ret}")
    print(f"SUCCESS: Rendered {out_mp4}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True, help="Path to scene JSON")
    args = ap.parse_args()
    render_pilot(Path(args.scene))
