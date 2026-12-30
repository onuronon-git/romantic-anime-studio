#!/usr/bin/env python3
"""
Build layered transparent PNG character parts for Elena (Path B 2D Rig Proof).
Extracts real artwork layers from assets/elena_bust_master.jpg (864x1152),
paints occluded regions underneath (blank face under bangs/eyes/mouth, back hair
under face/neck/shoulders, blouse/cardigan under side hair & gesture arm),
and generates crisp 4x-supersampled anime facial rig parts + hand + parts_sheet.png.
"""

import json
import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

ROOT = Path("/home/hatch/workspace/romantic-anime/proof-pathb")
MASTER_PATH = ROOT / "assets" / "elena_bust_master.jpg"
PARTS_DIR = ROOT / "parts"
PARTS_DIR.mkdir(parents=True, exist_ok=True)


def flood_exterior_mask(rgb: np.ndarray, thresh: int = 242) -> np.ndarray:
    """Return boolean mask of foreground (True = character, False = white bg)."""
    h, w, _ = rgb.shape
    is_white = (rgb[:, :, 0] >= thresh) & (rgb[:, :, 1] >= thresh) & (rgb[:, :, 2] >= thresh)
    # Seed from all 4 borders
    seed = np.zeros((h, w), dtype=bool)
    seed[0, :] = is_white[0, :]
    seed[-1, :] = is_white[-1, :]
    seed[:, 0] = is_white[:, 0]
    seed[:, -1] = is_white[:, -1]
    bg = ndimage.binary_propagation(seed, mask=is_white)
    return ~bg


def smooth_alpha(mask: np.ndarray, feather: float = 0.8) -> np.ndarray:
    """Convert boolean mask to clean anti-aliased float32 alpha [0..1]."""
    a = mask.astype(np.float32)
    if feather > 0:
        a = ndimage.gaussian_filter(a, sigma=feather)
        a = np.clip((a - 0.15) / 0.70, 0.0, 1.0)
    return a


def poly_mask(h: int, w: int, pts, feather: float = 0.8) -> np.ndarray:
    """Create anti-aliased float32 mask [0..1] from polygon points (x, y)."""
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).polygon(pts, fill=255)
    arr = np.array(im, dtype=np.float32) / 255.0
    if feather > 0:
        arr = ndimage.gaussian_filter(arr, sigma=feather)
    return np.clip(arr, 0.0, 1.0)


def save_part_cropped(name: str, rgba: np.ndarray, manifest: dict, pad: int = 6):
    """Crop RGBA array (H, W, 4) uint8 to non-empty bbox + pad, save PNG, record offset."""
    h, w, _ = rgba.shape
    ys, xs = np.where(rgba[:, :, 3] > 2)
    if len(xs) == 0:
        raise ValueError(f"Part {name} is completely empty!")
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(w, int(xs.max()) + pad + 1)
    y1 = min(h, int(ys.max()) + pad + 1)
    crop = rgba[y0:y1, x0:x1]
    out_path = PARTS_DIR / f"{name}.png"
    Image.fromarray(crop, "RGBA").save(out_path)
    manifest[name] = {
        "file": f"parts/{name}.png",
        "ox": x0,
        "oy": y0,
        "w": x1 - x0,
        "h": y1 - y0,
    }
    return crop, (x0, y0, x1, y1)


def inpaint_horizontal_band(rgb: np.ndarray, hole_mask: np.ndarray, valid_mask: np.ndarray) -> np.ndarray:
    """Smoothly fill hole_mask using nearest valid pixels + gentle Gaussian blend."""
    out = rgb.astype(np.float32).copy()
    valid = valid_mask & (~hole_mask)
    if not np.any(valid):
        return rgb.copy()
    # Nearest-neighbor fill via distance transform
    _, indices = ndimage.distance_transform_edt(~valid, return_indices=True)
    filled = out[indices[0], indices[1]]
    # Smooth the filled region slightly so there are no Voronoi seams
    for c in range(3):
        sm = ndimage.gaussian_filter(filled[:, :, c], sigma=4.0)
        out[:, :, c] = np.where(hole_mask, sm, out[:, :, c])
    return np.clip(out, 0, 255).astype(np.uint8)


def build_ss_canvas(w: int, h: int, ss: int = 4):
    """Create supersampled RGBA PIL image and ImageDraw."""
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im), ss


def finish_ss(im: Image.Image, w: int, h: int) -> np.ndarray:
    return np.array(im.resize((w, h), Image.Resampling.LANCZOS), dtype=np.uint8)


def cubic_bezier(p0, p1, p2, p3, n=32):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def quad_bezier(p0, p1, p2, n=24):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        x = u**2 * p0[0] + 2 * u * t * p1[0] + t**2 * p2[0]
        y = u**2 * p0[1] + 2 * u * t * p1[1] + t**2 * p2[1]
        pts.append((x, y))
    return pts


def main():
    master = Image.open(MASTER_PATH).convert("RGB")
    rgb = np.array(master, dtype=np.uint8)
    H, W, _ = rgb.shape
    assert (W, H) == (864, 1152), f"Unexpected size {(W, H)}"

    fg_mask = flood_exterior_mask(rgb, thresh=240)
    fg_alpha = smooth_alpha(fg_mask, feather=0.7)

    # Sample exact palette colors from master artwork
    skin_base = tuple(int(v) for v in np.median(rgb[305:325, 405:425].reshape(-1, 3), axis=0))
    skin_cheek = tuple(int(v) for v in np.median(rgb[325:345, 355:385].reshape(-1, 3), axis=0))
    skin_forehead = tuple(int(v) for v in np.median(rgb[210:230, 465:485].reshape(-1, 3), axis=0))
    skin_shadow = (232, 196, 174)
    ink_dark = (58, 40, 34)        # Soft warm dark-brown anime ink (matches master)
    hair_mid = tuple(int(v) for v in np.median(rgb[130:160, 400:460].reshape(-1, 3), axis=0))
    hair_dark = (88, 57, 43)
    hair_deep = (64, 41, 32)
    cardigan_base = tuple(int(v) for v in np.median(rgb[530:570, 240:280].reshape(-1, 3), axis=0))
    blouse_base = tuple(int(v) for v in np.median(rgb[520:560, 400:460].reshape(-1, 3), axis=0))

    print(f"Sampled palette: skin={skin_base}, cheek={skin_cheek}, hair={hair_mid}, cardigan={cardigan_base}, blouse={blouse_base}")

    manifest = {"canvas_w": W, "canvas_h": H, "palette": {
        "skin_base": skin_base, "skin_cheek": skin_cheek, "ink_dark": ink_dark,
        "hair_mid": hair_mid, "cardigan_base": cardigan_base, "blouse_base": blouse_base
    }, "parts": {}}

    # Hair color classifier for separating hair locks from blouse/cardigan/skin
    r, g, b = rgb[:, :, 0].astype(np.float32), rgb[:, :, 1].astype(np.float32), rgb[:, :, 2].astype(np.float32)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    # Chestnut hair is darker (lum < 155) and warm brownish (r > b + 12)
    is_hair_color = (lum < 165) & (r > b + 8) & (r < 195) & fg_mask
    # Gold hairclip classifier (bright warm yellow-gold + pale specular highlight at tip in clip bbox)
    is_clip_box = np.zeros((H, W), dtype=bool)
    is_clip_box[208:264, 290:340] = True
    is_gold = is_clip_box & (r > 175) & (g > 135) & (b < 240) & ((r - b) > 12) & fg_mask
    is_gold = ndimage.binary_fill_holes(is_gold)
    # Keep largest connected component of gold clip
    glbl, gnlbl = ndimage.label(is_gold)
    if gnlbl > 1:
        gsizes = ndimage.sum(is_gold, glbl, range(1, gnlbl + 1))
        is_gold = glbl == (int(np.argmax(gsizes)) + 1)
    # Include the dark ink outline around the gold clip
    clip_mask = ndimage.binary_dilation(is_gold, iterations=3) & is_clip_box & fg_mask

    # =========================================================================
    # 1. HAIRCLIP (gold crescent on viewer's left)
    # =========================================================================
    clip_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    clip_rgba[:, :, :3] = rgb
    clip_rgba[:, :, 3] = (smooth_alpha(clip_mask, 0.6) * 255).astype(np.uint8)
    save_part_cropped("hairclip", clip_rgba, manifest["parts"])

    # =========================================================================
    # 2. FACE (CLEAN BLANK SKIN, painted underneath bangs/eyes/brows/nose/mouth)
    # =========================================================================
    # Build face silhouette cleanly matching master jawline & temples, extending up under bangs to y=155
    face_im, fd, ss = build_ss_canvas(W, H, ss=4)
    # Smooth anime face contour from forehead (under bangs) -> temples -> cheeks -> chin
    face_pts = []
    # Forehead arch (under bangs, y=155..250)
    face_pts += [(328 * ss, 275 * ss), (324 * ss, 220 * ss), (345 * ss, 168 * ss),
                 (432 * ss, 152 * ss), (519 * ss, 168 * ss), (540 * ss, 220 * ss), (536 * ss, 275 * ss)]
    # Right cheek to chin
    face_pts += [(x * ss, y * ss) for (x, y) in cubic_bezier((536, 275), (533, 345), (496, 398), (432, 427), 32)]
    # Chin to left cheek
    face_pts += [(x * ss, y * ss) for (x, y) in cubic_bezier((432, 427), (368, 398), (331, 345), (328, 275), 32)]
    fd.polygon(face_pts, fill=(*skin_base, 255))
    # Soft luminous peach-pink blush on cheeks (blur ONLY alpha so RGB never darkens!)
    blush_a_im = Image.new("L", (W * ss, H * ss), 0)
    bd = ImageDraw.Draw(blush_a_im)
    bd.ellipse((346 * ss, 326 * ss, 404 * ss, 358 * ss), fill=95)
    bd.ellipse((460 * ss, 326 * ss, 518 * ss, 358 * ss), fill=95)
    blush_a_im = blush_a_im.filter(ImageFilter.GaussianBlur(radius=16 * ss))
    face_alpha_ss = face_im.split()[3]
    blush_a_arr = np.minimum(np.array(blush_a_im), np.array(face_alpha_ss))
    blush_im = Image.new("RGBA", (W * ss, H * ss), (252, 186, 172, 255))
    blush_im.putalpha(Image.fromarray(blush_a_arr))
    face_im = Image.alpha_composite(face_im, blush_im)

    # Subtle warm forehead shadow under bangs (blur ONLY alpha)
    fh_a_im = Image.new("L", (W * ss, H * ss), 0)
    ImageDraw.Draw(fh_a_im).ellipse((340 * ss, 155 * ss, 524 * ss, 240 * ss), fill=55)
    fh_a_im = fh_a_im.filter(ImageFilter.GaussianBlur(radius=14 * ss))
    fh_a_arr = np.minimum(np.array(fh_a_im), np.array(face_alpha_ss))
    fh_im = Image.new("RGBA", (W * ss, H * ss), (238, 200, 178, 255))
    fh_im.putalpha(Image.fromarray(fh_a_arr))
    face_im = Image.alpha_composite(face_im, fh_im)
    # Crisp anime jawline/chin ink outline (from y=275 down around chin to y=275)
    fd2 = ImageDraw.Draw(face_im)
    jaw_pts = [(x * ss, y * ss) for (x, y) in cubic_bezier((535, 275), (532, 345), (496, 398), (432, 427), 36)] + \
              [(x * ss, y * ss) for (x, y) in cubic_bezier((432, 427), (368, 398), (332, 345), (329, 275), 36)]
    fd2.line(jaw_pts, fill=(*ink_dark, 255), width=int(2.6 * ss), joint="curve")
    face_rgba = finish_ss(face_im, W, H)
    save_part_cropped("face", face_rgba, manifest["parts"])

    # =========================================================================
    # 3. EARS L / R (extracted cleanly from master, extended slightly inward behind jaw)
    # =========================================================================
    for side, x0, x1 in [("ear_l", 304, 348), ("ear_r", 516, 562)]:
        ear_poly = (
            [(304, 276), (346, 276), (350, 354), (320, 354), (304, 315)]
            if side == "ear_l"
            else [(518, 276), (562, 276), (562, 315), (546, 354), (514, 354)]
        )
        emask = poly_mask(H, W, ear_poly, feather=0.8)
        # Keep only skin-colored ear pixels + their ink outline (exclude surrounding dark hair!)
        # Ears have high luminance (skin) or are within 3px of ear skin
        ear_skin = (emask > 0.3) & (lum > 150) & (r > b + 10)
        ear_skin = ndimage.binary_fill_holes(ear_skin)
        ear_full = ndimage.binary_dilation(ear_skin, iterations=3) & (emask > 0.2)
        ear_rgba = np.zeros((H, W, 4), dtype=np.uint8)
        ear_rgba[:, :, :3] = rgb
        ear_rgba[:, :, 3] = (smooth_alpha(ear_full, 0.7) * 255).astype(np.uint8)
        save_part_cropped(side, ear_rgba, manifest["parts"])

    # =========================================================================
    # 4. NECK (painted cleanly underneath jaw and collar so head turn/tilt has zero gap)
    # =========================================================================
    neck_im, nd_draw, ss = build_ss_canvas(W, H, ss=4)
    # Outer ink contour matches the exact polygon edge so zero pale skin leaks outside the ink!
    neck_pts = [
        (384 * ss, 385 * ss), (480 * ss, 385 * ss),
        (482 * ss, 455 * ss), (496 * ss, 495 * ss),
        (432 * ss, 520 * ss), (368 * ss, 495 * ss),
        (382 * ss, 455 * ss)
    ]
    nd_draw.polygon(neck_pts, fill=(*skin_base, 255))
    # Soft chin cast shadow on upper neck (smooth alpha-feathered shadow so no harsh band)
    sh_a_im = Image.new("L", (W * ss, H * ss), 0)
    sh_pts = [
        (382 * ss, 385 * ss), (482 * ss, 385 * ss),
        (482 * ss, 446 * ss), (456 * ss, 458 * ss),
        (432 * ss, 464 * ss), (408 * ss, 458 * ss), (382 * ss, 446 * ss)
    ]
    ImageDraw.Draw(sh_a_im).polygon(sh_pts, fill=225)
    sh_a_im = sh_a_im.filter(ImageFilter.GaussianBlur(radius=3.0 * ss))
    neck_alpha_ss = neck_im.split()[3]
    sh_a_arr = np.minimum(np.array(sh_a_im), np.array(neck_alpha_ss))
    sh_im = Image.new("RGBA", (W * ss, H * ss), (*skin_shadow, 255))
    sh_im.putalpha(Image.fromarray(sh_a_arr))
    neck_im = Image.alpha_composite(neck_im, sh_im)
    # Crisp side neck ink lines drawn RIGHT ON the exact outer polygon boundary
    nd_draw2 = ImageDraw.Draw(neck_im)
    nd_draw2.line([(384 * ss, 400 * ss), (382 * ss, 455 * ss), (368 * ss, 495 * ss)], fill=(*ink_dark, 255), width=int(2.6 * ss), joint="curve")
    nd_draw2.line([(480 * ss, 400 * ss), (482 * ss, 455 * ss), (496 * ss, 495 * ss)], fill=(*ink_dark, 255), width=int(2.6 * ss), joint="curve")
    neck_rgba = finish_ss(neck_im, W, H)
    save_part_cropped("neck", neck_rgba, manifest["parts"])

    # =========================================================================
    # 5. EYES: eye_white_l/r, eye_iris_l/r, eyelid_upper_l/r, eyelid_lower_l/r
    # =========================================================================
    eye_specs = [
        ("l", 374.0, 290.0, -1),  # viewer's left eye (outer corner is left)
        ("r", 490.0, 290.0, +1),  # viewer's right eye (outer corner is right)
    ]
    for side, cx, cy, sgn in eye_specs:
        # 5a. Eye white (sclera)
        ew_im, ewd, ss = build_ss_canvas(W, H, ss=4)
        # Almond anime sclera shape
        top_c = cubic_bezier(
            (cx + sgn * 28, cy + 1),
            (cx + sgn * 16, cy - 17),
            (cx - sgn * 16, cy - 17),
            (cx - sgn * 26, cy + 4),
            24,
        )
        bot_c = cubic_bezier(
            (cx - sgn * 26, cy + 4),
            (cx - sgn * 12, cy + 17),
            (cx + sgn * 14, cy + 17),
            (cx + sgn * 28, cy + 1),
            24,
        )
        sclera_pts = [(x * ss, y * ss) for (x, y) in top_c + bot_c]
        ewd.polygon(sclera_pts, fill=(252, 250, 248, 255))
        # Subtle upper sclera cast shadow from eyelashes
        sh_top = [(x * ss, y * ss) for (x, y) in top_c] + [(x * ss, (y + 7.5) * ss) for (x, y) in reversed(top_c)]
        ewd.polygon(sh_top, fill=(214, 204, 200, 140))
        ew_rgba = finish_ss(ew_im, W, H)
        save_part_cropped(f"eye_white_{side}", ew_rgba, manifest["parts"])

        # 5b. Eye iris + pupil + catchlights (rich hazel anime iris matching Elena)
        ir_im, ird, ss = build_ss_canvas(W, H, ss=4)
        icx = (cx - sgn * 2.0) * ss
        icy = (cy + 1.5) * ss
        rx, ry = 16.5 * ss, 17.5 * ss
        # Outer dark hazel-brown iris ring
        ird.ellipse((icx - rx, icy - ry, icx + rx, icy + ry), fill=(72, 46, 36, 255))
        # Mid warm chestnut-hazel body
        ird.ellipse((icx - rx * 0.86, icy - ry * 0.86, icx + rx * 0.86, icy + ry * 0.86), fill=(116, 76, 52, 255))
        # Lower warm golden-amber crescent glow
        ird.ellipse((icx - rx * 0.68, icy - ry * 0.05, icx + rx * 0.68, icy + ry * 0.80), fill=(166, 118, 82, 255))
        ird.ellipse((icx - rx * 0.45, icy + ry * 0.25, icx + rx * 0.45, icy + ry * 0.72), fill=(198, 152, 112, 255))
        # Upper iris shadow
        ird.pieslice((icx - rx * 0.92, icy - ry * 0.92, icx + rx * 0.92, icy + ry * 0.55), 180, 360, fill=(64, 40, 32, 170))
        # Deep pupil
        prx, pry = 7.2 * ss, 8.0 * ss
        ird.ellipse((icx - prx, icy - pry, icx + prx, icy + pry), fill=(44, 28, 24, 255))
        # Primary crisp white catchlight (top-left of iris, matching Elena master)
        ird.ellipse((icx - 10.5 * ss, icy - 10.5 * ss, icx - 2.5 * ss, icy - 2.5 * ss), fill=(255, 255, 255, 255))
        # Secondary tiny catchlight (bottom-right)
        ird.ellipse((icx + 4.5 * ss, icy + 5.5 * ss, icx + 8.5 * ss, icy + 9.5 * ss), fill=(255, 250, 245, 235))
        ir_rgba = finish_ss(ir_im, W, H)
        save_part_cropped(f"eye_iris_{side}", ir_rgba, manifest["parts"])

        # 5c. Upper eyelid + lash + skin lid-cover above (so blink closes with real skin!)
        # Build skin cover using exact face_rgba colors + smooth feather reaching 0 well inside polygon!
        yy = np.arange(H)[:, None].astype(np.float32)
        xx = np.arange(W)[None, :].astype(np.float32)

        lid_outer = cubic_bezier(
            (cx + sgn * 38, cy - 1),
            (cx + sgn * 18, cy - 20),
            (cx - sgn * 16, cy - 20),
            (cx - sgn * 32, cy + 3),
            24,
        )
        lid_top = [
            (cx - sgn * 33, cy - 34),
            (cx, cy - 38),
            (cx + sgn * 39, cy - 34),
        ]
        # Render skin cover mask at 4x SS, then match exact face_rgba RGB and smooth feather!
        ul_skin_m = Image.new("L", (W * ss, H * ss), 0)
        ImageDraw.Draw(ul_skin_m).polygon([(x * ss, y * ss) for (x, y) in lid_outer + lid_top], fill=255)
        ul_skin_a = np.array(ul_skin_m.resize((W, H), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
        # Smooth asymmetric horizontal & top fades that reach 0.0 WELL INSIDE polygon boundaries
        # Inner side: sgn*(xx - cx) is negative -> fade to 0 by -25px (polygon extends to -32px)
        # Outer side: sgn*(xx - cx) is positive -> fade to 0 by +34px (polygon extends to +38px)
        dx_signed = sgn * (xx - cx)
        inner_fade = np.clip((dx_signed + 25.0) / 10.0, 0.0, 1.0)
        outer_fade = np.clip((34.0 - dx_signed) / 10.0, 0.0, 1.0)
        top_fade = np.clip((yy - (cy - 31.0)) / 13.0, 0.0, 1.0)
        ul_skin_a = ul_skin_a * inner_fade * outer_fade * top_fade

        # Render crisp double-eyelid crease + upper eyelash band on transparent 4x SS canvas
        ul_ink_im, uld, ss = build_ss_canvas(W, H, ss=4)
        crease_c = cubic_bezier(
            (cx + sgn * 24, cy - 14),
            (cx + sgn * 10, cy - 25),
            (cx - sgn * 10, cy - 25),
            (cx - sgn * 22, cy - 14),
            20,
        )
        uld.line([(x * ss, y * ss) for (x, y) in crease_c], fill=(132, 92, 74, 210), width=int(1.6 * ss), joint="curve")
        lash_top = cubic_bezier(
            (cx + sgn * 35, cy + 2),
            (cx + sgn * 19, cy - 21),
            (cx - sgn * 15, cy - 21),
            (cx - sgn * 27, cy + 3),
            28,
        )
        lash_bot = cubic_bezier(
            (cx - sgn * 26, cy + 4),
            (cx - sgn * 14, cy - 15),
            (cx + sgn * 16, cy - 15),
            (cx + sgn * 29, cy + 2),
            28,
        )
        uld.polygon([(x * ss, y * ss) for (x, y) in lash_top + lash_bot], fill=(*ink_dark, 255))
        uld.polygon([
            ((cx + sgn * 28) * ss, (cy - 2) * ss),
            ((cx + sgn * 36) * ss, (cy - 6) * ss),
            ((cx + sgn * 32) * ss, (cy + 2) * ss),
        ], fill=(*ink_dark, 255))
        ul_ink_rgba = finish_ss(ul_ink_im, W, H)

        # Composite ink over face-matched skin cover (zero color mismatch, zero hard vertical edges!)
        ul_skin_rgba = np.zeros((H, W, 4), dtype=np.uint8)
        ul_skin_rgba[:, :, :3] = np.where(face_rgba[:, :, 3:4] > 200, face_rgba[:, :, :3], np.array(skin_base, dtype=np.uint8))
        ul_skin_rgba[:, :, 3] = (np.clip(ul_skin_a, 0.0, 1.0) * 255.0).astype(np.uint8)
        ul_comp = Image.alpha_composite(Image.fromarray(ul_skin_rgba, "RGBA"), Image.fromarray(ul_ink_rgba, "RGBA"))
        save_part_cropped(f"eyelid_upper_{side}", np.array(ul_comp, dtype=np.uint8), manifest["parts"])

        # 5d. Lower eyelid + subtle lash line + small seamlessly feathered face-matched cover below
        low_c = cubic_bezier(
            (cx - sgn * 28, cy + 6),
            (cx - sgn * 10, cy + 17),
            (cx + sgn * 12, cy + 17),
            (cx + sgn * 30, cy + 5),
            24,
        )
        low_bot = [
            (cx + sgn * 31, cy + 28),
            (cx, cy + 31),
            (cx - sgn * 29, cy + 28),
        ]
        ll_skin_m = Image.new("L", (W * ss, H * ss), 0)
        ImageDraw.Draw(ll_skin_m).polygon([(x * ss, y * ss) for (x, y) in low_c + low_bot], fill=255)
        ll_skin_a = np.array(ll_skin_m.resize((W, H), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
        # Smooth fades reaching 0.0 WELL INSIDE polygon boundaries on inner, outer, and bottom edges
        l_inner_fade = np.clip((dx_signed + 22.0) / 10.0, 0.0, 1.0)
        l_outer_fade = np.clip((25.0 - dx_signed) / 10.0, 0.0, 1.0)
        l_bot_fade = np.clip(((cy + 23.0) - yy) / 10.0, 0.0, 1.0)
        ll_skin_a = ll_skin_a * l_inner_fade * l_outer_fade * l_bot_fade

        ll_ink_im, lld, ss = build_ss_canvas(W, H, ss=4)
        low_lash = cubic_bezier(
            (cx - sgn * 24, cy + 6),
            (cx - sgn * 10, cy + 17),
            (cx + sgn * 12, cy + 17),
            (cx + sgn * 26, cy + 5),
            24,
        )
        lld.line([(x * ss, y * ss) for (x, y) in low_lash[4:-2]], fill=(96, 66, 54, 220), width=int(1.8 * ss), joint="curve")
        ll_ink_rgba = finish_ss(ll_ink_im, W, H)

        ll_skin_rgba = np.zeros((H, W, 4), dtype=np.uint8)
        ll_skin_rgba[:, :, :3] = np.where(face_rgba[:, :, 3:4] > 200, face_rgba[:, :, :3], np.array(skin_base, dtype=np.uint8))
        ll_skin_rgba[:, :, 3] = (np.clip(ll_skin_a, 0.0, 1.0) * 255.0).astype(np.uint8)
        ll_comp = Image.alpha_composite(Image.fromarray(ll_skin_rgba, "RGBA"), Image.fromarray(ll_ink_rgba, "RGBA"))
        save_part_cropped(f"eyelid_lower_{side}", np.array(ll_comp, dtype=np.uint8), manifest["parts"])

    # =========================================================================
    # 6. EYEBROWS L / R (chestnut brown anime brows, complete under bangs)
    # =========================================================================
    for side, cx, sgn in [("l", 378.0, -1), ("r", 486.0, +1)]:
        br_im, brd, ss = build_ss_canvas(W, H, ss=4)
        # Inner to outer brow arch
        b_top = cubic_bezier(
            (cx - sgn * 26, 245),
            (cx - sgn * 10, 238),
            (cx + sgn * 12, 240),
            (cx + sgn * 30, 251),
            24,
        )
        b_bot = cubic_bezier(
            (cx + sgn * 30, 253),
            (cx + sgn * 12, 245),
            (cx - sgn * 10, 244),
            (cx - sgn * 26, 250),
            24,
        )
        brd.polygon([(x * ss, y * ss) for (x, y) in b_top + b_bot], fill=(82, 54, 42, 255))
        br_rgba = finish_ss(br_im, W, H)
        save_part_cropped(f"brow_{side}", br_rgba, manifest["parts"])

    # =========================================================================
    # 7. NOSE (delicate anime nose shadow + tiny ink tick)
    # =========================================================================
    ns_im, nsd, ss = build_ss_canvas(W, H, ss=4)
    # Soft vertical shadow on viewer's left of nose bridge
    nsd.polygon([
        (431 * ss, 323 * ss), (425 * ss, 338 * ss), (429 * ss, 344 * ss), (432 * ss, 340 * ss)
    ], fill=(226, 188, 166, 210))
    # Tiny crisp nose tip tick
    nsd.line([(430 * ss, 339 * ss), (431.5 * ss, 343.5 * ss)], fill=(112, 76, 62, 230), width=int(1.7 * ss))
    ns_rgba = finish_ss(ns_im, W, H)
    save_part_cropped("nose", ns_rgba, manifest["parts"])

    # =========================================================================
    # 8. MOUTH VISEME SET (8 illustrated anime mouths matching Elena's style)
    #    Centered at (432, 375)
    # =========================================================================
    mx, my = 432.0, 375.0
    lip_shadow = (224, 182, 164, 170)
    mouth_dark = (128, 56, 62, 255)
    mouth_tongue = (226, 134, 138, 255)
    teeth_col = (252, 248, 245, 255)

    def make_mouth(name, draw_fn):
        m_im, md, ss = build_ss_canvas(W, H, ss=4)
        draw_fn(md, ss)
        m_rgba = finish_ss(m_im, W, H)
        save_part_cropped(name, m_rgba, manifest["parts"])

    # 8a. mouth_closed (MBP / Rhubarb A: pressed neutral closed lips)
    def draw_closed(md, ss):
        pts = quad_bezier((mx - 22, my), (mx, my + 2.0), (mx + 22, my), 24)
        md.line([(x * ss, y * ss) for (x, y) in pts], fill=(*ink_dark, 240), width=int(2.1 * ss), joint="curve")
        md.ellipse(((mx - 9) * ss, (my + 8) * ss, (mx + 9) * ss, (my + 12) * ss), fill=lip_shadow)
    make_mouth("mouth_closed", draw_closed)

    # 8b. mouth_rest_sad (Rhubarb X / sad/worried: soft slightly downturned vulnerable mouth)
    def draw_rest_sad(md, ss):
        pts = quad_bezier((mx - 19, my + 3.0), (mx, my - 1.5), (mx + 19, my + 3.0), 24)
        md.line([(x * ss, y * ss) for (x, y) in pts], fill=(*ink_dark, 235), width=int(2.0 * ss), joint="curve")
        md.ellipse(((mx - 8) * ss, (my + 8) * ss, (mx + 8) * ss, (my + 11.5) * ss), fill=lip_shadow)
    make_mouth("mouth_rest_sad", draw_rest_sad)

    # 8c. mouth_smile_hesitant (warm hesitant hope closed smile)
    def draw_smile_hesitant(md, ss):
        pts = quad_bezier((mx - 25, my - 1.5), (mx, my + 5.0), (mx + 25, my - 1.5), 24)
        md.line([(x * ss, y * ss) for (x, y) in pts], fill=(*ink_dark, 240), width=int(2.1 * ss), joint="curve")
        md.ellipse(((mx - 9) * ss, (my + 9.5) * ss, (mx + 9) * ss, (my + 13) * ss), fill=lip_shadow)
    make_mouth("mouth_smile_hesitant", draw_smile_hesitant)

    # 8d. mouth_AA (Rhubarb D: wide open anime mouth)
    def draw_AA(md, ss):
        top = quad_bezier((mx - 23, my - 3), (mx, my - 8), (mx + 23, my - 3), 24)
        bot = cubic_bezier((mx + 23, my - 3), (mx + 18, my + 22), (mx - 18, my + 22), (mx - 23, my - 3), 28)
        outer = [(x * ss, y * ss) for (x, y) in top + bot]
        md.polygon(outer, fill=mouth_dark)
        # Tongue
        t_poly = cubic_bezier((mx - 14, my + 12), (mx - 6, my + 5), (mx + 6, my + 5), (mx + 14, my + 12), 20) + \
                 cubic_bezier((mx + 14, my + 12), (mx + 9, my + 20), (mx - 9, my + 20), (mx - 14, my + 12), 20)
        md.polygon([(x * ss, y * ss) for (x, y) in t_poly], fill=mouth_tongue)
        # Subtle upper teeth edge
        teeth = [(x * ss, y * ss) for (x, y) in top[4:-4]] + [(x * ss, (y + 5.5) * ss) for (x, y) in reversed(top[4:-4])]
        md.polygon(teeth, fill=teeth_col)
        md.line(outer + [outer[0]], fill=(*ink_dark, 255), width=int(2.1 * ss), joint="curve")
        md.ellipse(((mx - 10) * ss, (my + 22) * ss, (mx + 10) * ss, (my + 25.5) * ss), fill=lip_shadow)
    make_mouth("mouth_AA", draw_AA)

    # 8e. mouth_EE (Rhubarb B/C: medium-wide open showing teeth)
    def draw_EE(md, ss):
        top = quad_bezier((mx - 26, my - 2), (mx, my - 6), (mx + 26, my - 2), 24)
        bot = cubic_bezier((mx + 26, my - 2), (mx + 18, my + 13), (mx - 18, my + 13), (mx - 26, my - 2), 28)
        outer = [(x * ss, y * ss) for (x, y) in top + bot]
        md.polygon(outer, fill=mouth_dark)
        teeth = [(x * ss, y * ss) for (x, y) in top[3:-3]] + [(x * ss, (y + 6.5) * ss) for (x, y) in reversed(top[3:-3])]
        md.polygon(teeth, fill=teeth_col)
        t_poly = quad_bezier((mx - 13, my + 8), (mx, my + 5), (mx + 13, my + 8), 16) + \
                 quad_bezier((mx + 13, my + 8), (mx, my + 13), (mx - 13, my + 8), 16)
        md.polygon([(x * ss, y * ss) for (x, y) in t_poly], fill=mouth_tongue)
        md.line(outer + [outer[0]], fill=(*ink_dark, 255), width=int(2.0 * ss), joint="curve")
        md.ellipse(((mx - 10) * ss, (my + 14.5) * ss, (mx + 10) * ss, (my + 18) * ss), fill=lip_shadow)
    make_mouth("mouth_EE", draw_EE)

    # 8f. mouth_OO (Rhubarb E/F: illustrated sculpted anime O-mouth with lip outline, darker inner, subtle upper teeth shadow)
    def draw_OO(md, ss):
        # Sculpted rounded anime "O" contour (slightly larger & organic, wider near upper-mid, softly tapered bottom)
        oo_top = cubic_bezier((mx - 14.5, my + 2.5), (mx - 12.0, my - 8.5), (mx + 12.0, my - 8.5), (mx + 14.5, my + 2.5), 24)
        oo_bot = cubic_bezier((mx + 14.5, my + 2.5), (mx + 13.0, my + 16.5), (mx - 13.0, my + 16.5), (mx - 14.5, my + 2.5), 24)
        outer = [(x * ss, y * ss) for (x, y) in oo_top + oo_bot]

        # Subtle warm rosy outer lip tint halo around the opening
        lip_halo = cubic_bezier((mx - 16.5, my + 2.5), (mx - 13.5, my - 10.2), (mx + 13.5, my - 10.2), (mx + 16.5, my + 2.5), 20) + \
                   cubic_bezier((mx + 16.5, my + 2.5), (mx + 14.5, my + 19.2), (mx - 14.5, my + 19.2), (mx - 16.5, my + 2.5), 20)
        md.polygon([(x * ss, y * ss) for (x, y) in lip_halo], fill=(234, 184, 174, 115))

        # Deep darker inner cavity
        md.polygon(outer, fill=(84, 34, 42, 255))
        # Deeper upper-back throat shadow inside the O cavity
        inner_sh = cubic_bezier((mx - 12.0, my + 2.0), (mx - 9.5, my - 6.8), (mx + 9.5, my - 6.8), (mx + 12.0, my + 2.0), 16) + \
                   cubic_bezier((mx + 12.0, my + 2.0), (mx + 8.0, my + 7.5), (mx - 8.0, my + 7.5), (mx - 12.0, my + 2.0), 16)
        md.polygon([(x * ss, y * ss) for (x, y) in inner_sh], fill=(58, 22, 30, 220))

        # Subtle muted warm tongue curve at lower inner mouth (no flat bubblegum circle)
        t_poly = quad_bezier((mx - 9.5, my + 10.5), (mx, my + 6.5), (mx + 9.5, my + 10.5), 16) + \
                 cubic_bezier((mx + 9.5, my + 10.5), (mx + 7.5, my + 15.8), (mx - 7.5, my + 15.8), (mx - 9.5, my + 10.5), 16)
        md.polygon([(x * ss, y * ss) for (x, y) in t_poly], fill=(184, 96, 104, 245))

        # Slight shaded upper teeth hint peeking just under upper lip arch
        teeth_edge = [(x * ss, y * ss) for (x, y) in oo_top[6:-6]] + \
                     [(x * ss, (y + 3.4) * ss) for (x, y) in reversed(oo_top[6:-6])]
        md.polygon(teeth_edge, fill=(238, 228, 224, 215))
        # Delicate cast shadow from upper lip onto top of teeth
        teeth_sh = [(x * ss, y * ss) for (x, y) in oo_top[6:-6]] + \
                   [(x * ss, (y + 1.4) * ss) for (x, y) in reversed(oo_top[6:-6])]
        md.polygon(teeth_sh, fill=(148, 112, 110, 155))

        # Illustrated anime lip outline: slightly bolder along upper lip arch, finer on lower lip
        md.line([(x * ss, y * ss) for (x, y) in oo_top], fill=(*ink_dark, 255), width=int(2.4 * ss), joint="curve")
        md.line([(x * ss, y * ss) for (x, y) in oo_bot], fill=(*ink_dark, 235), width=int(1.8 * ss), joint="curve")
        # Soft lower-lip shadow underneath
        md.ellipse(((mx - 8.5) * ss, (my + 19.0) * ss, (mx + 8.5) * ss, (my + 22.5) * ss), fill=lip_shadow)
    make_mouth("mouth_OO", draw_OO)

    # 8g. mouth_FV (Rhubarb G: upper teeth resting on lower lip)
    def draw_FV(md, ss):
        top = quad_bezier((mx - 23, my - 1), (mx, my - 4.5), (mx + 23, my - 1), 24)
        bot = quad_bezier((mx + 23, my - 1), (mx, my + 6.5), (mx - 23, my - 1), 24)
        outer = [(x * ss, y * ss) for (x, y) in top + bot]
        md.polygon(outer, fill=teeth_col)
        md.line([(x * ss, y * ss) for (x, y) in top], fill=(*ink_dark, 255), width=int(2.1 * ss), joint="curve")
        md.line([(x * ss, y * ss) for (x, y) in bot], fill=(*ink_dark, 235), width=int(1.8 * ss), joint="curve")
        md.ellipse(((mx - 9) * ss, (my + 9) * ss, (mx + 9) * ss, (my + 12.5) * ss), fill=lip_shadow)
    make_mouth("mouth_FV", draw_FV)

    # 8h. mouth_L (Rhubarb H: medium open with lifted tongue)
    def draw_L(md, ss):
        top = quad_bezier((mx - 21, my - 2), (mx, my - 6.5), (mx + 21, my - 2), 24)
        bot = cubic_bezier((mx + 21, my - 2), (mx + 15, my + 16), (mx - 15, my + 16), (mx - 21, my - 2), 24)
        outer = [(x * ss, y * ss) for (x, y) in top + bot]
        md.polygon(outer, fill=mouth_dark)
        teeth = [(x * ss, y * ss) for (x, y) in top[4:-4]] + [(x * ss, (y + 5.0) * ss) for (x, y) in reversed(top[4:-4])]
        md.polygon(teeth, fill=teeth_col)
        t_poly = quad_bezier((mx - 13, my + 6), (mx, my + 1), (mx + 13, my + 6), 16) + \
                 quad_bezier((mx + 13, my + 6), (mx, my + 15), (mx - 13, my + 6), 16)
        md.polygon([(x * ss, y * ss) for (x, y) in t_poly], fill=mouth_tongue)
        md.line(outer + [outer[0]], fill=(*ink_dark, 255), width=int(2.0 * ss), joint="curve")
        md.ellipse(((mx - 9) * ss, (my + 17) * ss, (mx + 9) * ss, (my + 20) * ss), fill=lip_shadow)
    make_mouth("mouth_L", draw_L)

    # =========================================================================
    # 9. HAIR LAYERS: hair_front (bangs), hair_side_l, hair_side_r, hair_back
    # =========================================================================
    # 9a. hair_front (bangs + top crown hair cleanly separated from face & hairclip)
    # Taper outer temple edges smoothly along natural diagonal hair flow (NO horizontal step at y=295!)
    bangs_region = poly_mask(H, W, [
        (294, 212), (282, 152), (330, 70), (432, 58), (534, 70), (582, 155), (576, 225),
        (556, 272), (538, 286), (528, 255), (492, 232), (468, 178), (452, 245), (416, 276),
        (385, 266), (345, 266), (324, 282), (304, 262)
    ], feather=0.5) > 0.3
    # Hair pixels in bangs region (exclude face skin & gold hairclip)
    is_skin_bright = (lum > 170) & (r > 185) & (g > 155)
    hair_front_mask = bangs_region & fg_mask & (~is_skin_bright) & (~clip_mask)
    # Clean tiny speckles and keep largest connected component
    hair_front_mask = ndimage.binary_closing(hair_front_mask, iterations=1)
    lbl, nlbl = ndimage.label(hair_front_mask)
    if nlbl > 1:
        sizes = ndimage.sum(hair_front_mask, lbl, range(1, nlbl + 1))
        hair_front_mask = lbl == (int(np.argmax(sizes)) + 1)

    # Paint chestnut hair cleanly underneath the removed hairclip spot in hair_front!
    # Dilate clip hole by 2px so no pale gold highlight rim bleeds into inpainted hair; fill all interior holes!
    clip_hole = ndimage.binary_dilation(clip_mask, iterations=2) & bangs_region
    hair_front_valid = hair_front_mask & (~clip_hole)
    hair_front_rgb = inpaint_horizontal_band(rgb, clip_hole, hair_front_valid)
    hair_front_full = ndimage.binary_fill_holes(hair_front_mask | clip_hole)
    hf_alpha = smooth_alpha(hair_front_full, 0.75)

    # Softly feather the lower outer temple overlap edges of hair_front so it blends seamlessly into hair_side_l/r
    # even at maximum -25 deg head turn (keep bangs over face x=325..538 and hairclip area x=292..340, y<262 solid!)
    yy_f = np.arange(H)[:, None].astype(np.float32)
    xx_f = np.arange(W)[None, :].astype(np.float32)
    left_temple_fade = np.where(
        xx_f < 326.0,
        np.clip((270.0 - yy_f) / 26.0, 0.0, 1.0) * 0.5 + np.clip((xx_f - 284.0) / 38.0, 0.0, 1.0) * 0.5,
        1.0,
    )
    # Keep full opacity in upper crown (y < 215) and right under hairclip
    left_temple_fade = np.where(yy_f < 215.0, 1.0, np.clip(left_temple_fade + np.clip((255.0 - yy_f) / 40.0, 0.0, 1.0), 0.0, 1.0))
    right_temple_fade = np.where(
        xx_f > 536.0,
        np.clip((270.0 - yy_f) / 34.0, 0.0, 1.0),
        1.0,
    )
    right_temple_fade = np.where(yy_f < 210.0, 1.0, right_temple_fade)
    hf_alpha = hf_alpha * np.minimum(left_temple_fade, right_temple_fade)

    hf_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    hf_rgba[:, :, :3] = hair_front_rgb
    hf_rgba[:, :, 3] = (np.clip(hf_alpha, 0.0, 1.0) * 255).astype(np.uint8)
    save_part_cropped("hair_front", hf_rgba, manifest["parts"])

    # 9b. hair_side_l & hair_side_r (front side locks draping over shoulders/chest)
    # Extend upper roots smoothly up to y=170 underneath hair_front so NO horizontal step appears at max head turn!
    side_l_roi = poly_mask(H, W, [
        (292, 168), (336, 195), (338, 265), (344, 345), (372, 435), (392, 540), (382, 625),
        (312, 628), (275, 535), (270, 395), (272, 260)
    ], feather=0.5) > 0.3
    side_l_mask = side_l_roi & is_hair_color & (~clip_mask)
    # Exclude ear skin
    side_l_mask &= ~((lum > 155) & (r > 175))
    side_l_mask = ndimage.binary_closing(side_l_mask, iterations=1)
    lbl, nlbl = ndimage.label(side_l_mask)
    if nlbl > 1:
        sizes = ndimage.sum(side_l_mask, lbl, range(1, nlbl + 1))
        side_l_mask = lbl == (int(np.argmax(sizes)) + 1)
    # Inpaint hairclip hole on hair_side_l too so no notch shows underneath clip!
    side_l_clip_hole = ndimage.binary_dilation(clip_mask, iterations=2) & side_l_roi
    side_l_rgb = inpaint_horizontal_band(rgb, side_l_clip_hole, side_l_mask & (~side_l_clip_hole))
    side_l_full = ndimage.binary_fill_holes(side_l_mask | side_l_clip_hole)
    hsl_alpha = smooth_alpha(side_l_full, 0.7) * np.clip((yy_f - 165.0) / 35.0, 0.0, 1.0)
    hsl_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    hsl_rgba[:, :, :3] = side_l_rgb
    hsl_rgba[:, :, 3] = (np.clip(hsl_alpha, 0.0, 1.0) * 255).astype(np.uint8)
    save_part_cropped("hair_side_l", hsl_rgba, manifest["parts"])

    # Viewer's right side lock: extend smoothly up to y=168 under hair_front!
    side_r_roi = poly_mask(H, W, [
        (528, 195), (572, 168), (590, 260), (592, 395), (585, 535), (545, 632),
        (485, 625), (482, 540), (502, 435), (522, 345), (526, 265)
    ], feather=0.5) > 0.3
    side_r_mask = side_r_roi & is_hair_color
    side_r_mask &= ~((lum > 155) & (r > 175))
    side_r_mask = ndimage.binary_closing(side_r_mask, iterations=1)
    lbl, nlbl = ndimage.label(side_r_mask)
    if nlbl > 1:
        sizes = ndimage.sum(side_r_mask, lbl, range(1, nlbl + 1))
        side_r_mask = lbl == (int(np.argmax(sizes)) + 1)
    hsr_alpha = smooth_alpha(side_r_mask, 0.7) * np.clip((yy_f - 165.0) / 35.0, 0.0, 1.0)
    hsr_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    hsr_rgba[:, :, :3] = rgb
    hsr_rgba[:, :, 3] = (np.clip(hsr_alpha, 0.0, 1.0) * 255).astype(np.uint8)
    save_part_cropped("hair_side_r", hsr_rgba, manifest["parts"])

    # 9c. hair_back (full chestnut back hair behind face, ears, neck, shoulders — painted solid underneath!)
    # Smoothly sculpted rounded crown tucked cleanly inside hair_front + wide behind ears + tapered behind shoulders
    # (NO detached wisps, NO flat dark crown slab, NO sharp triangles poking above shoulders!)
    hb_im, hbd, ss = build_ss_canvas(W, H, ss=4)
    # Smooth Bezier dome crown + flowing sides + soft rounded base behind shoulders
    hb_outline = (
        cubic_bezier((432, 78), (508, 82), (558, 130), (574, 215), 24) +
        cubic_bezier((574, 215), (588, 305), (596, 400), (582, 488), 24) +
        cubic_bezier((582, 488), (560, 535), (505, 552), (432, 556), 20) +
        cubic_bezier((432, 556), (359, 552), (304, 535), (282, 488), 20) +
        cubic_bezier((282, 488), (268, 400), (276, 305), (290, 215), 24) +
        cubic_bezier((290, 215), (306, 130), (356, 82), (432, 78), 24)
    )
    hbd.polygon([(x * ss, y * ss) for (x, y) in hb_outline], fill=(*hair_dark, 255))
    # Deep shadow behind neck/ears for 2.5D depth
    hbd.ellipse((325 * ss, 240 * ss, 539 * ss, 545 * ss), fill=(*hair_deep, 255))
    # Subtle chestnut strand highlights along outer sides
    hbd.line([(295 * ss, 260 * ss), (286 * ss, 410 * ss), (302 * ss, 495 * ss)], fill=(*hair_mid, 190), width=int(14 * ss))
    hbd.line([(569 * ss, 260 * ss), (578 * ss, 410 * ss), (562 * ss, 495 * ss)], fill=(*hair_mid, 190), width=int(14 * ss))
    # Crisp dark-brown anime outline along outer sides only
    hbd.line([(x * ss, y * ss) for (x, y) in hb_outline], fill=(*ink_dark, 255), width=int(2.4 * ss), joint="curve")
    hb_rgba = finish_ss(hb_im, W, H)
    save_part_cropped("hair_back", hb_rgba, manifest["parts"])

    # =========================================================================
    # 10. TORSO BLOUSE (ivory pin-tuck blouse, painted underneath side hair locks!)
    # =========================================================================
    # First, create a hair-free body RGB by inpainting side_l_mask & side_r_mask on the torso
    torso_hair_hole = (side_l_mask | side_r_mask) & (np.arange(H)[:, None] >= 445)
    # Dilate slightly so dark hair edges don't bleed into blouse/cardigan
    torso_hair_hole = ndimage.binary_dilation(torso_hair_hole, iterations=3)
    body_valid = fg_mask & (~torso_hair_hole) & (np.arange(H)[:, None] >= 445)
    body_clean_rgb = inpaint_horizontal_band(rgb, torso_hair_hole, body_valid)

    # Blouse sits inside x=325..545, y=466..965 (hugs exact mandarin collar top curve so ZERO neck skin/seam is included!)
    blouse_poly = [
        (366, 492), (376, 468), (386, 469), (396, 473), (406, 479), (418, 482), (432, 486),
        (446, 482), (458, 479), (468, 475), (478, 471), (488, 465), (498, 492),
        (528, 496), (545, 580), (540, 960),
        (325, 960), (320, 580), (336, 496)
    ]
    # Keep only actual ivory blouse/collar + 2px ink outline above y=515 so zero dark hair corners attach to collar!
    blouse_top_clean = ndimage.binary_dilation((~is_hair_color) & fg_mask & (np.arange(H)[:, None] >= 464), iterations=2)
    blouse_fg = np.where(np.arange(H)[:, None] < 515, blouse_top_clean & fg_mask, fg_mask)
    bmask = poly_mask(H, W, blouse_poly, feather=0.9) * smooth_alpha(blouse_fg, feather=0.7)
    blouse_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    blouse_rgba[:, :, :3] = body_clean_rgb
    blouse_rgba[:, :, 3] = (bmask * 255).astype(np.uint8)
    save_part_cropped("torso_blouse", blouse_rgba, manifest["parts"])

    # =========================================================================
    # 11. CARDIGAN (torso + viewer's left arm; viewer's right gesture arm separated
    #     and painted cleanly underneath at shoulder/torso seam!)
    # =========================================================================
    # Exclude dark-brown back-hair wedges poking above both cardigan shoulders (y < 570)!
    # Keep actual cardigan fabric + inpainted torso_hair_hole (where front side locks drape over cardigan, y>=512)
    # + 3px dilation for crisp cardigan shoulder ink outline, while completely removing outer back-hair shoulder stubs!
    cloth_core = fg_mask & ((~is_hair_color) | (torso_hair_hole & (np.arange(H)[:, None] >= 512))) & (np.arange(H)[:, None] >= 492)
    cloth_core = ndimage.binary_opening(cloth_core, iterations=1)
    cloth_with_ink = ndimage.binary_dilation(cloth_core, iterations=3) & fg_mask
    # Below y=570 keep full fg_mask (for buttons/dark shadows); above y=570 keep only cloth_with_ink (no hair tabs!)
    card_fg_mask = np.where(np.arange(H)[:, None] < 570, cloth_with_ink, fg_mask & (np.arange(H)[:, None] >= 480))
    card_fg_alpha = smooth_alpha(card_fg_mask, feather=0.75)

    # Inner blouse opening polygon (where blouse shows through open cardigan)
    blouse_open_poly = [
        (368, 450), (496, 450), (512, 560), (506, 720), (506, 955),
        (356, 955), (358, 720), (352, 560)
    ]
    open_mask = poly_mask(H, W, blouse_open_poly, feather=1.0)
    # Keep cardigan torso & left arm, subtract blouse opening, subtract gesture arm outside torso edge
    torso_right_edge = poly_mask(H, W, [
        (0, 480), (636, 480), (642, 565), (628, 720), (632, 950), (642, 1152), (0, 1152)
    ], feather=1.2)
    card_alpha = card_fg_alpha * (1.0 - open_mask) * torso_right_edge
    # Paint clean cardigan knit underneath where hair & arm overlapped right shoulder (x=590..640, y=500..650)
    card_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    card_rgba[:, :, :3] = body_clean_rgb
    card_rgba[:, :, 3] = (np.clip(card_alpha, 0.0, 1.0) * 255).astype(np.uint8)
    save_part_cropped("cardigan", card_rgba, manifest["parts"])

    # =========================================================================
    # 12. GESTURE ARM: arm_upper, arm_fore, hand (viewer's right arm = Elena's left)
    #     Rounded overlap joints at shoulder (620, 565) and elbow (662, 815) so
    #     raising the arm to clutch her cardigan shows ZERO gap!
    # =========================================================================
    # 12a. arm_upper (shoulder to elbow, with rounded shoulder cap & elbow overlap)
    au_poly = [
        (588, 535), (626, 512), (664, 538), (696, 665), (718, 825),
        (680, 845), (638, 838), (612, 812), (602, 680), (586, 585)
    ]
    au_mask = poly_mask(H, W, au_poly, feather=1.0) * card_fg_alpha
    au_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    au_rgba[:, :, :3] = body_clean_rgb
    au_rgba[:, :, 3] = (au_mask * 255).astype(np.uint8)
    save_part_cropped("arm_upper", au_rgba, manifest["parts"])

    # 12b. arm_fore (elbow to cuff/wrist, with rounded elbow overlap cap)
    af_poly = [
        (625, 795), (675, 782), (718, 800), (748, 995), (746, 1110),
        (715, 1148), (645, 1148), (632, 1080), (625, 940)
    ]
    af_mask = poly_mask(H, W, af_poly, feather=1.0) * fg_alpha
    af_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    af_rgba[:, :, :3] = body_clean_rgb
    af_rgba[:, :, 3] = (af_mask * 255).astype(np.uint8)
    save_part_cropped("arm_fore", af_rgba, manifest["parts"])

    # 12c. hand (delicate anime hand emerging cleanly OUT of the ribbed sleeve cuff at y=1118!
    #      Canvas extended to 1250 internally for hand, then cropped cleanly to tight PNG)
    hand_H = H + 120
    h_im, hd, ss = build_ss_canvas(W, hand_H, ss=4)
    hx, hy = 682.0, 1134.0
    # Smooth wrist + palm emerging past cuff (cuff edge is around y=1142, hand extends down to y=1225)
    palm_c = (
        cubic_bezier((hx - 20, hy - 14), (hx - 26, hy + 16), (hx - 25, hy + 42), (hx - 15, hy + 52), 16) +
        cubic_bezier((hx - 15, hy + 52), (hx, hy + 60), (hx + 16, hy + 55), (hx + 24, hy + 38), 16) +
        cubic_bezier((hx + 24, hy + 38), (hx + 28, hy + 18), (hx + 24, hy - 2), (hx + 19, hy - 14), 16)
    )
    hd.polygon([(x * ss, y * ss) for (x, y) in palm_c], fill=(*skin_base, 255))
    # Soft warm palm crease shading (100% opaque blended skin color!)
    hd.ellipse(((hx - 14) * ss, (hy + 14) * ss, (hx + 16) * ss, (hy + 46) * ss), fill=(244, 212, 190, 255))

    def draw_finger(base_l, tip, base_r, ctrl_l, ctrl_r):
        f_pts = quad_bezier(base_l, ctrl_l, tip, 16) + quad_bezier(tip, ctrl_r, base_r, 16)
        pts_ss = [(x * ss, y * ss) for (x, y) in f_pts]
        hd.polygon(pts_ss, fill=(*skin_base, 255))
        hd.line(pts_ss, fill=(*ink_dark, 255), width=int(2.1 * ss), joint="curve")

    # Thumb (viewer's left / inner side, gently curved toward cardigan lapel)
    draw_finger((hx - 19, hy + 6), (hx - 39, hy + 44), (hx - 15, hy + 34), (hx - 39, hy + 22), (hx - 26, hy + 48))
    # Pinky, Ring, Middle, Index (drawn back-to-front with gentle organic curve)
    draw_finger((hx + 15, hy + 36), (hx + 25, hy + 68), (hx + 25, hy + 30), (hx + 19, hy + 60), (hx + 31, hy + 54))
    draw_finger((hx + 6, hy + 44), (hx + 14, hy + 84), (hx + 17, hy + 40), (hx + 7, hy + 72), (hx + 20, hy + 70))
    draw_finger((hx - 6, hy + 46), (hx + 0, hy + 90), (hx + 7, hy + 45), (hx - 6, hy + 76), (hx + 8, hy + 76))
    draw_finger((hx - 17, hy + 42), (hx - 16, hy + 84), (hx - 5, hy + 45), (hx - 20, hy + 70), (hx - 7, hy + 72))
    # Outer palm ink contours
    hd.line([(x * ss, y * ss) for (x, y) in palm_c[:16]], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve")
    hd.line([(x * ss, y * ss) for (x, y) in palm_c[32:]], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve")
    hand_rgba = finish_ss(h_im, W, hand_H)
    save_part_cropped("hand", hand_rgba, manifest["parts"])

    # Save parts manifest
    with open(PARTS_DIR / "parts_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    # =========================================================================
    # 13. ASSEMBLE NEUTRAL CHARACTER & RENDER PARTS SHEET (parts_sheet.png)
    # =========================================================================
    z_order = [
        "hair_back",
        "neck",
        "torso_blouse",
        "cardigan",
        "arm_upper",
        "arm_fore",
        "hand",
        "ear_l",
        "ear_r",
        "face",
        "eye_white_l",
        "eye_white_r",
        "eye_iris_l",
        "eye_iris_r",
        "eyelid_lower_l",
        "eyelid_lower_r",
        "eyelid_upper_l",
        "eyelid_upper_r",
        "brow_l",
        "brow_r",
        "nose",
        "mouth_smile_hesitant",
        "hair_side_l",
        "hair_side_r",
        "hair_front",
        "hairclip",
    ]
    assembled = Image.new("RGBA", (W, H), (242, 245, 250, 255))
    # Clip irises to sclera during neutral assembly check
    sclera_l = Image.new("L", (W, H), 0)
    sclera_r = Image.new("L", (W, H), 0)
    for pname in z_order:
        meta = manifest["parts"][pname]
        pim = Image.open(ROOT / meta["file"]).convert("RGBA")
        ox, oy = meta["ox"], meta["oy"]
        if pname == "eye_white_l":
            sclera_l.paste(pim.split()[3], (ox, oy))
        elif pname == "eye_white_r":
            sclera_r.paste(pim.split()[3], (ox, oy))
        elif pname == "eye_iris_l":
            # Clip iris alpha by sclera_l
            full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            full.paste(pim, (ox, oy))
            r_, g_, b_, a_ = full.split()
            a_clipped = Image.fromarray(np.minimum(np.array(a_), np.array(sclera_l)))
            assembled = Image.alpha_composite(assembled, Image.merge("RGBA", (r_, g_, b_, a_clipped)))
            continue
        elif pname == "eye_iris_r":
            full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            full.paste(pim, (ox, oy))
            r_, g_, b_, a_ = full.split()
            a_clipped = Image.fromarray(np.minimum(np.array(a_), np.array(sclera_r)))
            assembled = Image.alpha_composite(assembled, Image.merge("RGBA", (r_, g_, b_, a_clipped)))
            continue
        assembled.alpha_composite(pim, (ox, oy))

    assembled.save(ROOT / "parts" / "_assembled_neutral.png")

    # Build clean Parts Sheet (2520 x 1400): left side = all 33 parts on 7x5 grid, right side = assembled neutral!
    sheet_w, sheet_h = 2520, 1400
    sheet = Image.new("RGB", (sheet_w, sheet_h), (28, 32, 42))
    sd = ImageDraw.Draw(sheet)
    part_names = list(manifest["parts"].keys())
    sd.text((28, 18), f"ELENA PATH B - LAYERED RIG PARTS SHEET ({len(part_names)} TRANSPARENT PNGs + ASSEMBLED NEUTRAL)", fill=(240, 244, 252))

    # Draw assembled neutral on the right column
    asm_box_x, asm_box_y = 1710, 70
    asm_h = 1260
    asm_w = int(asm_h * (W / H))
    asm_resized = assembled.convert("RGB").resize((asm_w, asm_h), Image.Resampling.LANCZOS)
    sheet.paste(asm_resized, (asm_box_x, asm_box_y))
    sd.rectangle([asm_box_x, asm_box_y, asm_box_x + asm_w, asm_box_y + asm_h], outline=(110, 130, 165), width=2)
    sd.text((asm_box_x + 12, asm_box_y + asm_h + 12), "ASSEMBLED NEUTRAL (ALL LAYERS)", fill=(220, 230, 245))

    # Draw grid of all parts on the left (7 cols x 5 rows = 35 slots)
    cols, rows = 7, 5
    cell_w, cell_h = 236, 248
    start_x, start_y = 28, 66

    # Make a subtle checkerboard tile for transparency display
    cb = Image.new("RGB", (cell_w - 10, cell_h - 34), (48, 52, 64))
    cbd = ImageDraw.Draw(cb)
    sq = 12
    for cy_ in range(0, cb.height, sq):
        for cx_ in range(0, cb.width, sq):
            if ((cx_ // sq) + (cy_ // sq)) % 2 == 0:
                cbd.rectangle([cx_, cy_, cx_ + sq - 1, cy_ + sq - 1], fill=(58, 63, 76))

    for idx, pname in enumerate(part_names):
        r_idx = idx // cols
        c_idx = idx % cols
        if r_idx >= rows:
            break
        gx = start_x + c_idx * cell_w
        gy = start_y + r_idx * cell_h
        tile = cb.copy()
        pim = Image.open(ROOT / manifest["parts"][pname]["file"]).convert("RGBA")
        # Fit into tile with margin
        max_tw, max_th = tile.width - 16, tile.height - 16
        scale = min(max_tw / pim.width, max_th / pim.height, 2.5)
        nw, nh = max(1, int(pim.width * scale)), max(1, int(pim.height * scale))
        p_res = pim.resize((nw, nh), Image.Resampling.LANCZOS)
        tile_rgba = tile.convert("RGBA")
        tile_rgba.alpha_composite(p_res, ((tile.width - nw) // 2, (tile.height - nh) // 2))
        sheet.paste(tile_rgba.convert("RGB"), (gx, gy))
        sd.rectangle([gx, gy, gx + tile.width, gy + tile.height], outline=(90, 100, 120), width=1)
        sd.text((gx + 4, gy + tile.height + 5), pname, fill=(215, 224, 240))

    sheet.save(ROOT / "parts_sheet.png")
    print(f"Built {len(part_names)} parts and saved parts_sheet.png")


if __name__ == "__main__":
    main()
