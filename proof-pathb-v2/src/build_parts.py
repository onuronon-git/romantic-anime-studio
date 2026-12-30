#!/usr/bin/env python3
"""
Build layered transparent PNG character parts for Elena (Path B v2 — Director Flaw-Fix Build).
Fixes all part-level defects from v1:
- Defect 1: Illustrated-proportioned hand (fingers ~palm length, tapered, knuckle shading,
            subtle nails, natural wrist), tapered forearm & aligned ribbed cuff, cardigan
            cloth-pinch shadow/fold overlay under fingertips.
- Defect 2: Seamless face-matched eyelid skin covers with wide soft radial feathering (zero seams).
- Defect 4: Redrawn consistent illustrated anime visemes (closed, rest_sad, smile_hesitant,
            AA, EE, OO, FV, L) + expression mouths (surprised, angry, embarrassed, tearful)
            with shaded teeth (no white block), shaded tongue/cavity, larger sculpted OO.
- Defect 5: Clean hair_front/hair_side_l/hair_side_r temple roots + smooth left shoulder inpaint.
- Defect 7: Expression layers (blush_embarrassed, tears_l/r, brow_furrow) + complete brows.
- Defect 9: Sculpted chin shadow on shorter/natural neck, collar drop shadow, 100% opaque
            blouse with clean fold shading, consistent cardigan buttons, hidden shoulder seams.
- Defect 10: Tucked ears with warm inner concha/antihelix shading.
- Defect 11: Softened, rounded anime chin/jaw curve preserving Elena's exact identity.
"""

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path("/home/hatch/workspace/romantic-anime/proof-pathb-v2")
MASTER_PATH = ROOT / "assets" / "elena_bust_master.jpg"
PARTS_DIR = ROOT / "parts"
PARTS_DIR.mkdir(parents=True, exist_ok=True)


def flood_exterior_mask(rgb: np.ndarray, thresh: int = 240) -> np.ndarray:
    h, w, _ = rgb.shape
    is_white = (rgb[:, :, 0] >= thresh) & (rgb[:, :, 1] >= thresh) & (rgb[:, :, 2] >= thresh)
    seed = np.zeros((h, w), dtype=bool)
    seed[0, :] = is_white[0, :]
    seed[-1, :] = is_white[-1, :]
    seed[:, 0] = is_white[:, 0]
    seed[:, -1] = is_white[:, -1]
    bg = ndimage.binary_propagation(seed, mask=is_white)
    return ~bg


def smooth_alpha(mask: np.ndarray, feather: float = 0.75) -> np.ndarray:
    a = mask.astype(np.float32)
    if feather > 0:
        a = ndimage.gaussian_filter(a, sigma=feather)
        a = np.clip((a - 0.15) / 0.70, 0.0, 1.0)
    return a


def poly_mask(h: int, w: int, pts, feather: float = 0.8) -> np.ndarray:
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).polygon(pts, fill=255)
    arr = np.array(im, dtype=np.float32) / 255.0
    if feather > 0:
        arr = ndimage.gaussian_filter(arr, sigma=feather)
    return np.clip(arr, 0.0, 1.0)


def save_part_cropped(name: str, rgba: np.ndarray, manifest: dict, pad: int = 6):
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


def inpaint_horizontal_band(rgb: np.ndarray, hole_mask: np.ndarray, valid_mask: np.ndarray, sigma: float = 3.5) -> np.ndarray:
    out = rgb.astype(np.float32).copy()
    valid = valid_mask & (~hole_mask)
    if not np.any(valid):
        return rgb.copy()
    _, indices = ndimage.distance_transform_edt(~valid, return_indices=True)
    filled = out[indices[0], indices[1]]
    for c in range(3):
        sm = ndimage.gaussian_filter(filled[:, :, c], sigma=sigma)
        out[:, :, c] = np.where(hole_mask, sm, out[:, :, c])
    return np.clip(out, 0, 255).astype(np.uint8)


def build_ss_canvas(w: int, h: int, ss: int = 4):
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
    skin_shadow = (224, 184, 162)
    skin_shadow_deep = (206, 162, 140)
    ink_dark = (58, 40, 34)
    hair_mid = tuple(int(v) for v in np.median(rgb[130:160, 400:460].reshape(-1, 3), axis=0))
    hair_dark = (88, 57, 43)
    hair_deep = (64, 41, 32)
    cardigan_base = tuple(int(v) for v in np.median(rgb[530:570, 240:280].reshape(-1, 3), axis=0))
    cardigan_shadow = (196, 174, 148)
    blouse_base = tuple(int(v) for v in np.median(rgb[520:560, 400:460].reshape(-1, 3), axis=0))

    print(f"Sampled palette: skin={skin_base}, cheek={skin_cheek}, hair={hair_mid}, cardigan={cardigan_base}, blouse={blouse_base}")

    manifest = {
        "canvas_w": W,
        "canvas_h": H,
        "palette": {
            "skin_base": skin_base,
            "skin_cheek": skin_cheek,
            "ink_dark": ink_dark,
            "hair_mid": hair_mid,
            "cardigan_base": cardigan_base,
            "blouse_base": blouse_base,
        },
        "parts": {},
    }

    r, g, b = rgb[:, :, 0].astype(np.float32), rgb[:, :, 1].astype(np.float32), rgb[:, :, 2].astype(np.float32)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    is_hair_color = (lum < 165) & (r > b + 8) & (r < 195) & fg_mask

    # Gold hairclip classifier
    is_clip_box = np.zeros((H, W), dtype=bool)
    is_clip_box[208:264, 290:340] = True
    is_gold = is_clip_box & (r > 175) & (g > 135) & (b < 240) & ((r - b) > 12) & fg_mask
    is_gold = ndimage.binary_fill_holes(is_gold)
    glbl, gnlbl = ndimage.label(is_gold)
    if gnlbl > 1:
        gsizes = ndimage.sum(is_gold, glbl, range(1, gnlbl + 1))
        is_gold = glbl == (int(np.argmax(gsizes)) + 1)
    clip_mask = ndimage.binary_dilation(is_gold, iterations=3) & is_clip_box & fg_mask

    # =========================================================================
    # 1. HAIRCLIP
    # =========================================================================
    clip_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    clip_rgba[:, :, :3] = rgb
    clip_rgba[:, :, 3] = (smooth_alpha(clip_mask, 0.6) * 255).astype(np.uint8)
    save_part_cropped("hairclip", clip_rgba, manifest["parts"])

    # =========================================================================
    # 2. FACE (Defect 11 fix: softened graceful anime chin/jaw curve matching master!)
    # =========================================================================
    face_im, fd, ss = build_ss_canvas(W, H, ss=4)
    # Softened jawline: fuller lower cheeks + gentle rounded chin arc instead of pointy V-triangle
    jaw_r = (
        cubic_bezier((536, 275), (534, 344), (506, 394), (452, 419), 24)
        + quad_bezier((452, 419), (432, 427), (412, 419), 16)
    )
    jaw_l = cubic_bezier((412, 419), (358, 394), (330, 344), (328, 275), 24)
    forehead_pts = [
        (328, 275), (324, 218), (345, 166),
        (432, 150), (519, 166), (540, 218), (536, 275),
    ]
    face_pts = [(x * ss, y * ss) for (x, y) in forehead_pts + jaw_r + jaw_l]
    fd.polygon(face_pts, fill=(*skin_base, 255))

    # Soft peach-pink natural cheek blush
    face_alpha_ss = face_im.split()[3]
    blush_a_im = Image.new("L", (W * ss, H * ss), 0)
    bd = ImageDraw.Draw(blush_a_im)
    bd.ellipse((346 * ss, 326 * ss, 404 * ss, 358 * ss), fill=90)
    bd.ellipse((460 * ss, 326 * ss, 518 * ss, 358 * ss), fill=90)
    blush_a_im = blush_a_im.filter(ImageFilter.GaussianBlur(radius=16 * ss))
    blush_a_arr = np.minimum(np.array(blush_a_im), np.array(face_alpha_ss))
    blush_im = Image.new("RGBA", (W * ss, H * ss), (252, 186, 172, 255))
    blush_im.putalpha(Image.fromarray(blush_a_arr))
    face_im = Image.alpha_composite(face_im, blush_im)

    # Subtle warm forehead shadow under bangs
    fh_a_im = Image.new("L", (W * ss, H * ss), 0)
    ImageDraw.Draw(fh_a_im).ellipse((340 * ss, 155 * ss, 524 * ss, 240 * ss), fill=55)
    fh_a_im = fh_a_im.filter(ImageFilter.GaussianBlur(radius=14 * ss))
    fh_a_arr = np.minimum(np.array(fh_a_im), np.array(face_alpha_ss))
    fh_im = Image.new("RGBA", (W * ss, H * ss), (238, 200, 178, 255))
    fh_im.putalpha(Image.fromarray(fh_a_arr))
    face_im = Image.alpha_composite(face_im, fh_im)

    # Crisp anime jawline/chin ink outline
    fd2 = ImageDraw.Draw(face_im)
    jaw_line = [(x * ss, y * ss) for (x, y) in jaw_r + jaw_l]
    fd2.line(jaw_line, fill=(*ink_dark, 255), width=int(2.5 * ss), joint="curve")
    face_rgba = finish_ss(face_im, W, H)
    save_part_cropped("face", face_rgba, manifest["parts"])

    # =========================================================================
    # 3. EARS L / R (Defect 10 fix: tucked ~6px inward under hair, warm inner concha shading)
    # =========================================================================
    for side, sgn, ex_base in [("ear_l", -1, 326.0), ("ear_r", +1, 538.0)]:
        e_im, ed, ss = build_ss_canvas(W, H, ss=4)
        # Sculpted anime ear tucked slightly closer to head, soft lobe & helix
        outer = cubic_bezier(
            (ex_base - sgn * 8, 286),
            (ex_base + sgn * 14, 282),
            (ex_base + sgn * 17, 322),
            (ex_base + sgn * 2, 344),
            24,
        )
        inner = cubic_bezier(
            (ex_base + sgn * 2, 344),
            (ex_base - sgn * 6, 348),
            (ex_base - sgn * 12, 326),
            (ex_base - sgn * 8, 286),
            16,
        )
        ear_poly = [(x * ss, y * ss) for (x, y) in outer + inner]
        ed.polygon(ear_poly, fill=(*skin_base, 255))

        # Warm inner ear concha shadow (adds 3D depth, removes flat look)
        concha = cubic_bezier(
            (ex_base - sgn * 3, 297),
            (ex_base + sgn * 9, 296),
            (ex_base + sgn * 10, 323),
            (ex_base + sgn * 0, 334),
            16,
        ) + [( (ex_base - sgn * 5) * ss, 322 * ss )]
        concha_ss = [(x * ss, y * ss) if idx < len(concha) - 1 else concha[-1] for idx, (x, y) in enumerate([(p[0], p[1]) if idx < len(concha) - 1 else (0, 0) for idx, p in enumerate(concha)])]
        # Build clean concha polygon
        c_pts = [(x * ss, y * ss) for (x, y) in cubic_bezier(
            (ex_base - sgn * 3, 297),
            (ex_base + sgn * 9, 296),
            (ex_base + sgn * 10, 323),
            (ex_base - sgn * 1, 334),
            16,
        )] + [((ex_base - sgn * 6) * ss, 322 * ss), ((ex_base - sgn * 6) * ss, 305 * ss)]
        ed.polygon(c_pts, fill=(230, 188, 166, 255))
        # Deeper inner ear recess shadow
        c_deep = [
            ((ex_base - sgn * 4) * ss, 308 * ss),
            ((ex_base + sgn * 4) * ss, 308 * ss),
            ((ex_base + sgn * 4) * ss, 324 * ss),
            ((ex_base - sgn * 3) * ss, 327 * ss),
        ]
        ed.polygon(c_deep, fill=(214, 168, 146, 210))
        # Delicate antihelix line
        ah = quad_bezier((ex_base - sgn * 1, 300), (ex_base + sgn * 7, 307), (ex_base + sgn * 3, 325), 14)
        ed.line([(x * ss, y * ss) for (x, y) in ah], fill=(138, 96, 78, 220), width=int(1.7 * ss), joint="curve")
        # Crisp outer ear outline
        ed.line([(x * ss, y * ss) for (x, y) in outer], fill=(*ink_dark, 255), width=int(2.3 * ss), joint="curve")
        ear_rgba = finish_ss(e_im, W, H)
        if side == "ear_r":
            ear_r_interior_mask = ndimage.binary_erosion(ear_rgba[:, :, 3] > 128, iterations=1)
        save_part_cropped(side, ear_rgba, manifest["parts"])

    # =========================================================================
    # 4. NECK (Defect 9 + Round 2 #4: natural proportions + clearly visible soft chin shadow)
    # =========================================================================
    neck_im, nd_draw, ss = build_ss_canvas(W, H, ss=4)
    # Slightly trimmer, natural neck with higher collar seating (collar will sit ~y=456..478)
    neck_pts = [
        (388 * ss, 388 * ss), (476 * ss, 388 * ss),
        (478 * ss, 446 * ss), (494 * ss, 488 * ss),
        (432 * ss, 510 * ss), (370 * ss, 488 * ss),
        (386 * ss, 446 * ss),
    ]
    nd_draw.polygon(neck_pts, fill=(*skin_base, 255))

    # Rich, anatomically sculpted soft chin cast shadow on upper neck (extends cleanly below chin y=427)
    neck_alpha_ss = neck_im.split()[3]
    sh_a_im = Image.new("L", (W * ss, H * ss), 0)
    sh_pts = [(382 * ss, 386 * ss), (482 * ss, 386 * ss), (482 * ss, 444 * ss)] + [
        (x * ss, y * ss) for (x, y) in cubic_bezier((482, 444), (460, 468), (404, 468), (382, 444), 24)
    ]
    ImageDraw.Draw(sh_a_im).polygon(sh_pts, fill=245)
    sh_a_im = sh_a_im.filter(ImageFilter.GaussianBlur(radius=3.8 * ss))
    sh_a_arr = np.minimum(np.array(sh_a_im), np.array(neck_alpha_ss))
    sh_im = Image.new("RGBA", (W * ss, H * ss), (208, 162, 140, 255))
    sh_im.putalpha(Image.fromarray(sh_a_arr))
    neck_im = Image.alpha_composite(neck_im, sh_im)

    # Deeper core shadow directly under jaw/chin curve
    sh2_a_im = Image.new("L", (W * ss, H * ss), 0)
    sh2_pts = [(386 * ss, 388 * ss), (478 * ss, 388 * ss), (474 * ss, 434 * ss)] + [
        (x * ss, y * ss) for (x, y) in quad_bezier((474, 434), (432, 454), (390, 434), 20)
    ]
    ImageDraw.Draw(sh2_a_im).polygon(sh2_pts, fill=215)
    sh2_a_im = sh2_a_im.filter(ImageFilter.GaussianBlur(radius=3.2 * ss))
    sh2_a_arr = np.minimum(np.array(sh2_a_im), np.array(neck_alpha_ss))
    sh2_im = Image.new("RGBA", (W * ss, H * ss), (186, 138, 118, 255))
    sh2_im.putalpha(Image.fromarray(sh2_a_arr))
    neck_im = Image.alpha_composite(neck_im, sh2_im)

    # Crisp side neck ink contours
    nd_draw2 = ImageDraw.Draw(neck_im)
    nd_draw2.line([(388 * ss, 400 * ss), (386 * ss, 446 * ss), (370 * ss, 488 * ss)], fill=(*ink_dark, 255), width=int(2.5 * ss), joint="curve")
    nd_draw2.line([(476 * ss, 400 * ss), (478 * ss, 446 * ss), (494 * ss, 488 * ss)], fill=(*ink_dark, 255), width=int(2.5 * ss), joint="curve")
    neck_rgba = finish_ss(neck_im, W, H)
    save_part_cropped("neck", neck_rgba, manifest["parts"])

    # =========================================================================
    # 5. EYES: eye_white_l/r, eye_iris_l/r, eyelid_upper_l/r, eyelid_lower_l/r
    #    (Defect 2 fix: seamless wide-feathered face-matched lid covers, ZERO vertical seams!)
    # =========================================================================
    eye_specs = [
        ("l", 374.0, 290.0, -1),
        ("r", 490.0, 290.0, +1),
    ]
    yy = np.arange(H)[:, None].astype(np.float32)
    xx = np.arange(W)[None, :].astype(np.float32)

    for side, cx, cy, sgn in eye_specs:
        # 5a. Eye white (sclera)
        ew_im, ewd, ss = build_ss_canvas(W, H, ss=4)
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
        sh_top = [(x * ss, y * ss) for (x, y) in top_c] + [(x * ss, (y + 7.5) * ss) for (x, y) in reversed(top_c)]
        ewd.polygon(sh_top, fill=(212, 202, 198, 145))
        ew_rgba = finish_ss(ew_im, W, H)
        save_part_cropped(f"eye_white_{side}", ew_rgba, manifest["parts"])

        # 5b. Eye iris + pupil + catchlights
        ir_im, ird, ss = build_ss_canvas(W, H, ss=4)
        icx = (cx - sgn * 2.0) * ss
        icy = (cy + 1.5) * ss
        rx, ry = 16.5 * ss, 17.5 * ss
        ird.ellipse((icx - rx, icy - ry, icx + rx, icy + ry), fill=(72, 46, 36, 255))
        ird.ellipse((icx - rx * 0.86, icy - ry * 0.86, icx + rx * 0.86, icy + ry * 0.86), fill=(116, 76, 52, 255))
        ird.ellipse((icx - rx * 0.68, icy - ry * 0.05, icx + rx * 0.68, icy + ry * 0.80), fill=(166, 118, 82, 255))
        ird.ellipse((icx - rx * 0.45, icy + ry * 0.25, icx + rx * 0.45, icy + ry * 0.72), fill=(198, 152, 112, 255))
        ird.pieslice((icx - rx * 0.92, icy - ry * 0.92, icx + rx * 0.92, icy + ry * 0.55), 180, 360, fill=(64, 40, 32, 175))
        prx, pry = 7.2 * ss, 8.0 * ss
        ird.ellipse((icx - prx, icy - pry, icx + prx, icy + pry), fill=(44, 28, 24, 255))
        # Crisp catchlights (stable highlight spec)
        ird.ellipse((icx - 10.2 * ss, icy - 10.2 * ss, icx - 2.6 * ss, icy - 2.6 * ss), fill=(255, 255, 255, 255))
        ird.ellipse((icx + 4.5 * ss, icy + 5.5 * ss, icx + 8.5 * ss, icy + 9.5 * ss), fill=(255, 250, 245, 235))
        ir_rgba = finish_ss(ir_im, W, H)
        save_part_cropped(f"eye_iris_{side}", ir_rgba, manifest["parts"])

        # 5c. Upper eyelid + lash + seamless face-matched skin lid-cover
        # Generous skin cover above lash line so downward-arc natural & sad blinks never expose sclera!
        lid_outer = cubic_bezier(
            (cx + sgn * 38, cy - 1),
            (cx + sgn * 18, cy - 20),
            (cx - sgn * 16, cy - 20),
            (cx - sgn * 32, cy + 3),
            24,
        )
        lid_top = [
            (cx - sgn * 33, cy - 40),
            (cx, cy - 44),
            (cx + sgn * 39, cy - 40),
        ]
        ul_skin_m = Image.new("L", (W * ss, H * ss), 0)
        ImageDraw.Draw(ul_skin_m).polygon([(x * ss, y * ss) for (x, y) in lid_outer + lid_top], fill=255)
        ul_skin_a = np.array(ul_skin_m.resize((W, H), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
        # Smooth Gaussian-feathered boundary falloff (zero vertical line seams!)
        dx_signed = sgn * (xx - cx)
        inner_fade = np.clip((dx_signed + 27.0) / 14.0, 0.0, 1.0)
        outer_fade = np.clip((35.0 - dx_signed) / 14.0, 0.0, 1.0)
        top_fade = np.clip((yy - (cy - 37.0)) / 15.0, 0.0, 1.0)
        ul_skin_a = ul_skin_a * (inner_fade ** 1.5) * (outer_fade ** 1.5) * (top_fade ** 1.4)

        ul_ink_im, uld, ss = build_ss_canvas(W, H, ss=4)
        crease_c = cubic_bezier(
            (cx + sgn * 24, cy - 14),
            (cx + sgn * 10, cy - 25),
            (cx - sgn * 10, cy - 25),
            (cx - sgn * 22, cy - 14),
            20,
        )
        uld.line([(x * ss, y * ss) for (x, y) in crease_c], fill=(132, 92, 74, 200), width=int(1.6 * ss), joint="curve")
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

        ul_skin_rgba = np.zeros((H, W, 4), dtype=np.uint8)
        ul_skin_rgba[:, :, :3] = np.where(face_rgba[:, :, 3:4] > 200, face_rgba[:, :, :3], np.array(skin_base, dtype=np.uint8))
        ul_skin_rgba[:, :, 3] = (np.clip(ul_skin_a, 0.0, 1.0) * 255.0).astype(np.uint8)
        ul_comp = Image.alpha_composite(Image.fromarray(ul_skin_rgba, "RGBA"), Image.fromarray(ul_ink_rgba, "RGBA"))
        save_part_cropped(f"eyelid_upper_{side}", np.array(ul_comp, dtype=np.uint8), manifest["parts"])

        # 5d. Lower eyelid: ultra-clean minimal lash + soft feather (Defect 2 fix: eliminates under-eye streak!)
        low_c = cubic_bezier(
            (cx - sgn * 26, cy + 6),
            (cx - sgn * 10, cy + 17),
            (cx + sgn * 12, cy + 17),
            (cx + sgn * 28, cy + 5),
            24,
        )
        low_bot = [
            (cx + sgn * 28, cy + 22),
            (cx, cy + 24),
            (cx - sgn * 26, cy + 22),
        ]
        ll_skin_m = Image.new("L", (W * ss, H * ss), 0)
        ImageDraw.Draw(ll_skin_m).polygon([(x * ss, y * ss) for (x, y) in low_c + low_bot], fill=255)
        ll_skin_a = np.array(ll_skin_m.resize((W, H), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
        # Soft elliptical radial feather so there is ZERO vertical edge anywhere under the eye!
        rx_f = (xx - cx) / 24.0
        ry_f = np.maximum(0.0, (yy - (cy + 13.0)) / 9.0)
        radial_fade = np.clip(1.0 - (rx_f * rx_f * 0.75 + ry_f * ry_f), 0.0, 1.0)
        ll_skin_a = ndimage.gaussian_filter(ll_skin_a * radial_fade, sigma=1.2)

        ll_ink_im, lld, ss = build_ss_canvas(W, H, ss=4)
        low_lash = cubic_bezier(
            (cx - sgn * 23, cy + 6.5),
            (cx - sgn * 10, cy + 17),
            (cx + sgn * 12, cy + 17),
            (cx + sgn * 25, cy + 5.5),
            24,
        )
        lld.line([(x * ss, y * ss) for (x, y) in low_lash[4:-2]], fill=(102, 70, 58, 210), width=int(1.7 * ss), joint="curve")
        ll_ink_rgba = finish_ss(ll_ink_im, W, H)

        ll_skin_rgba = np.zeros((H, W, 4), dtype=np.uint8)
        ll_skin_rgba[:, :, :3] = np.where(face_rgba[:, :, 3:4] > 200, face_rgba[:, :, :3], np.array(skin_base, dtype=np.uint8))
        ll_skin_rgba[:, :, 3] = (np.clip(ll_skin_a, 0.0, 1.0) * 255.0).astype(np.uint8)
        ll_comp = Image.alpha_composite(Image.fromarray(ll_skin_rgba, "RGBA"), Image.fromarray(ll_ink_rgba, "RGBA"))
        save_part_cropped(f"eyelid_lower_{side}", np.array(ll_comp, dtype=np.uint8), manifest["parts"])

        # 5e. TEARFUL OVERLAY per eye (Defect 7: glossy wet lower-eye highlight + glistening tear bead)
        tr_im, trd, ss = build_ss_canvas(W, H, ss=4)
        # Glossy translucent watery meniscus along lower lid
        meniscus = cubic_bezier(
            (cx - sgn * 20, cy + 9),
            (cx - sgn * 8, cy + 16),
            (cx + sgn * 10, cy + 16),
            (cx + sgn * 21, cy + 9),
            20,
        )
        trd.line([(x * ss, y * ss) for (x, y) in meniscus], fill=(225, 240, 255, 195), width=int(4.2 * ss), joint="curve")
        trd.line([(x * ss, (y - 0.8) * ss) for (x, y) in meniscus[4:-4]], fill=(255, 255, 255, 240), width=int(1.8 * ss), joint="curve")
        # Glistening tear bead gathering at outer-lower corner
        tx = cx + sgn * 15.0
        ty = cy + 17.0
        tear_drop = [
            (tx * ss, (ty - 4.0) * ss),
            ((tx + sgn * 5.0) * ss, (ty + 2.0) * ss),
            ((tx + sgn * 4.0) * ss, (ty + 8.5) * ss),
            (tx * ss, (ty + 10.5) * ss),
            ((tx - sgn * 4.0) * ss, (ty + 7.5) * ss),
            ((tx - sgn * 4.5) * ss, (ty + 1.5) * ss),
        ]
        trd.polygon(tear_drop, fill=(215, 234, 252, 185))
        trd.line(tear_drop + [tear_drop[0]], fill=(148, 172, 198, 165), width=int(1.2 * ss), joint="curve")
        # Specular sparkle on tear bead
        trd.ellipse(((tx - 2.2) * ss, (ty + 0.5) * ss, (tx + 1.6) * ss, (ty + 4.3) * ss), fill=(255, 255, 255, 250))
        # Extra glossy highlight shimmer inside lower iris area
        trd.ellipse(((cx - sgn * 6 - 4.5) * ss, (cy + 5.5) * ss, (cx - sgn * 6 + 4.5) * ss, (cy + 11.5) * ss), fill=(255, 255, 255, 190))
        tr_rgba = finish_ss(tr_im, W, H)
        save_part_cropped(f"tears_{side}", tr_rgba, manifest["parts"])

    # =========================================================================
    # 5f. EMBARRASSED BLUSH OVERLAY (Defect 7: warm anime blush + diagonal hatch strokes)
    # =========================================================================
    eb_im, ebd, ss = build_ss_canvas(W, H, ss=4)
    eb_a_im = Image.new("L", (W * ss, H * ss), 0)
    ebad = ImageDraw.Draw(eb_a_im)
    ebad.ellipse((338 * ss, 314 * ss, 412 * ss, 354 * ss), fill=185)
    ebad.ellipse((452 * ss, 314 * ss, 526 * ss, 354 * ss), fill=185)
    ebad.ellipse((396 * ss, 322 * ss, 468 * ss, 344 * ss), fill=95)  # subtle bridge blush
    eb_a_im = eb_a_im.filter(ImageFilter.GaussianBlur(radius=14 * ss))
    eb_a_arr = np.minimum(np.array(eb_a_im), np.array(face_alpha_ss))
    eb_base = Image.new("RGBA", (W * ss, H * ss), (246, 134, 134, 255))
    eb_base.putalpha(Image.fromarray(eb_a_arr))
    eb_im = Image.alpha_composite(eb_im, eb_base)
    ebd2 = ImageDraw.Draw(eb_im)
    # Delicate diagonal anime blush strokes on cheeks
    for bx_start in (354, 366, 378, 390, 468, 480, 492, 504):
        ebd2.line(
            [(bx_start * ss, 338 * ss), ((bx_start + 7) * ss, 326 * ss)],
            fill=(226, 108, 112, 165),
            width=int(1.7 * ss),
        )
    eb_rgba = finish_ss(eb_im, W, H)
    save_part_cropped("blush_embarrassed", eb_rgba, manifest["parts"])

    # =========================================================================
    # 5g. BROW FURROW / KNIT CREASE OVERLAY (Defect 7: for angry & intense sad)
    # =========================================================================
    bf_im, bfd, ss = build_ss_canvas(W, H, ss=4)
    bfd.line([(422 * ss, 252 * ss), (425 * ss, 266 * ss)], fill=(142, 98, 82, 185), width=int(1.8 * ss))
    bfd.line([(442 * ss, 252 * ss), (439 * ss, 266 * ss)], fill=(142, 98, 82, 185), width=int(1.8 * ss))
    bf_rgba = finish_ss(bf_im, W, H)
    save_part_cropped("brow_furrow", bf_rgba, manifest["parts"])

    # =========================================================================
    # 6. EYEBROWS L / R
    # =========================================================================
    for side, cx, sgn in [("l", 378.0, -1), ("r", 486.0, +1)]:
        br_im, brd, ss = build_ss_canvas(W, H, ss=4)
        b_top = cubic_bezier(
            (cx - sgn * 26, 245),
            (cx - sgn * 10, 238),
            (cx + sgn * 12, 240),
            (cx + sgn * 30, 251),
            24,
        )
        b_bot = cubic_bezier(
            (cx + sgn * 30, 253.5),
            (cx + sgn * 12, 245.5),
            (cx - sgn * 10, 244.5),
            (cx - sgn * 26, 250.5),
            24,
        )
        brd.polygon([(x * ss, y * ss) for (x, y) in b_top + b_bot], fill=(82, 54, 42, 255))
        br_rgba = finish_ss(br_im, W, H)
        save_part_cropped(f"brow_{side}", br_rgba, manifest["parts"])

    # =========================================================================
    # 7. NOSE (delicate anime nose shadow + tiny ink tick)
    # =========================================================================
    ns_im, nsd, ss = build_ss_canvas(W, H, ss=4)
    nsd.polygon([
        (431 * ss, 323 * ss), (425 * ss, 338 * ss), (429 * ss, 344 * ss), (432 * ss, 340 * ss)
    ], fill=(224, 184, 162, 210))
    nsd.line([(430 * ss, 339 * ss), (431.5 * ss, 343.5 * ss)], fill=(112, 76, 62, 230), width=int(1.7 * ss))
    ns_rgba = finish_ss(ns_im, W, H)
    save_part_cropped("nose", ns_rgba, manifest["parts"])

    # =========================================================================
    # 8. MOUTH VISEME + EXPRESSION SET (12 illustrated consistent anime mouths!)
    #    Defect 4 & 7 fix: shaded teeth (NO white block), larger sculpted OO,
    #    shaded cavity & tongue, consistent anime line weight & lip shading.
    # =========================================================================
    mx, my = 432.0, 374.0
    lip_shadow = (224, 182, 164, 165)
    lip_tint = (238, 186, 176, 105)
    cavity_deep = (74, 30, 38, 255)
    cavity_mid = (116, 48, 56, 255)
    tongue_base = (206, 114, 120, 255)
    tongue_hi = (228, 146, 150, 220)
    teeth_ivory = (246, 238, 234, 255)
    teeth_shade = (198, 176, 172, 210)

    def make_mouth(name, draw_fn):
        m_im, md, ss = build_ss_canvas(W, H, ss=4)
        draw_fn(md, ss)
        m_rgba = finish_ss(m_im, W, H)
        save_part_cropped(name, m_rgba, manifest["parts"])

    def draw_shaded_teeth(md, ss, top_curve, height_px=5.0, trim=4):
        seg = top_curve[trim:-trim]
        # Base warm ivory teeth
        t_poly = [(x * ss, y * ss) for (x, y) in seg] + [(x * ss, (y + height_px) * ss) for (x, y) in reversed(seg)]
        md.polygon(t_poly, fill=teeth_ivory)
        # Upper-lip cast shadow across top 45% of teeth so they NEVER look like a flat white block
        s_poly = [(x * ss, y * ss) for (x, y) in seg] + [(x * ss, (y + height_px * 0.45) * ss) for (x, y) in reversed(seg)]
        md.polygon(s_poly, fill=teeth_shade)

    # 8a. mouth_closed (Rhubarb A: M/B/P)
    def draw_closed(md, ss):
        pts = cubic_bezier((mx - 22, my + 0.5), (mx - 8, my + 2.2), (mx + 8, my + 2.2), (mx + 22, my + 0.5), 24)
        md.line([(x * ss, y * ss) for (x, y) in pts], fill=(*ink_dark, 242), width=int(2.1 * ss), joint="curve")
        md.ellipse(((mx - 9) * ss, (my + 7.5) * ss, (mx + 9) * ss, (my + 11.2) * ss), fill=lip_shadow)
    make_mouth("mouth_closed", draw_closed)

    # 8b. mouth_rest_sad (Rhubarb X sad/worried)
    def draw_rest_sad(md, ss):
        pts = cubic_bezier((mx - 19, my + 3.2), (mx - 7, my - 1.2), (mx + 7, my - 1.2), (mx + 19, my + 3.2), 24)
        md.line([(x * ss, y * ss) for (x, y) in pts], fill=(*ink_dark, 238), width=int(2.0 * ss), joint="curve")
        md.ellipse(((mx - 8) * ss, (my + 7.5) * ss, (mx + 8) * ss, (my + 11.0) * ss), fill=lip_shadow)
    make_mouth("mouth_rest_sad", draw_rest_sad)

    # 8c. mouth_smile_hesitant (warm hesitant/happy smile)
    def draw_smile_hesitant(md, ss):
        pts = cubic_bezier((mx - 25, my - 1.8), (mx - 10, my + 4.8), (mx + 10, my + 4.8), (mx + 25, my - 1.8), 24)
        md.line([(x * ss, y * ss) for (x, y) in pts], fill=(*ink_dark, 245), width=int(2.1 * ss), joint="curve")
        # Subtle corner dimple accents
        md.ellipse(((mx - 10) * ss, (my + 8.5) * ss, (mx + 10) * ss, (my + 12.2) * ss), fill=lip_shadow)
    make_mouth("mouth_smile_hesitant", draw_smile_hesitant)

    # 8d. mouth_AA (Rhubarb D: wide open shaded anime mouth, shaded teeth+tongue+cavity)
    def draw_AA(md, ss):
        top = cubic_bezier((mx - 23, my - 2.5), (mx - 10, my - 7.5), (mx + 10, my - 7.5), (mx + 23, my - 2.5), 24)
        bot = cubic_bezier((mx + 23, my - 2.5), (mx + 18, my + 22), (mx - 18, my + 22), (mx - 23, my - 2.5), 28)
        outer = [(x * ss, y * ss) for (x, y) in top + bot]
        md.polygon(outer, fill=cavity_mid)
        # Upper throat depth shadow
        up_sh = [(x * ss, y * ss) for (x, y) in top] + [(x * ss, (y + 11.0) * ss) for (x, y) in reversed(top)]
        md.polygon(up_sh, fill=cavity_deep)
        # Shaded tongue
        t_poly = cubic_bezier((mx - 14.5, my + 12.5), (mx - 6, my + 6.0), (mx + 6, my + 6.0), (mx + 14.5, my + 12.5), 20) + \
                 cubic_bezier((mx + 14.5, my + 12.5), (mx + 10, my + 20.5), (mx - 10, my + 20.5), (mx - 14.5, my + 12.5), 20)
        md.polygon([(x * ss, y * ss) for (x, y) in t_poly], fill=tongue_base)
        md.ellipse(((mx - 7.5) * ss, (my + 9.5) * ss, (mx + 7.5) * ss, (my + 15.5) * ss), fill=tongue_hi)
        # Shaded upper teeth (NO flat white block)
        draw_shaded_teeth(md, ss, top, height_px=4.8, trim=4)
        # Varied ink weight: slightly bolder upper lip, delicate lower lip
        md.line([(x * ss, y * ss) for (x, y) in top], fill=(*ink_dark, 255), width=int(2.3 * ss), joint="curve")
        md.line([(x * ss, y * ss) for (x, y) in bot], fill=(*ink_dark, 235), width=int(1.8 * ss), joint="curve")
        md.ellipse(((mx - 10) * ss, (my + 22) * ss, (mx + 10) * ss, (my + 25.5) * ss), fill=lip_shadow)
    make_mouth("mouth_AA", draw_AA)

    # 8e. mouth_EE (Rhubarb B/C: expressive medium-wide mouth, shaded teeth + warm cavity)
    def draw_EE(md, ss):
        top = cubic_bezier((mx - 25, my - 2.0), (mx - 10, my - 6.0), (mx + 10, my - 6.0), (mx + 25, my - 2.0), 24)
        bot = cubic_bezier((mx + 25, my - 2.0), (mx + 17, my + 13.5), (mx - 17, my + 13.5), (mx - 25, my - 2.0), 28)
        outer = [(x * ss, y * ss) for (x, y) in top + bot]
        md.polygon(outer, fill=cavity_deep)
        # Shaded tongue visible below teeth
        t_poly = quad_bezier((mx - 13, my + 7.5), (mx, my + 4.5), (mx + 13, my + 7.5), 16) + \
                 quad_bezier((mx + 13, my + 7.5), (mx, my + 13.0), (mx - 13, my + 7.5), 16)
        md.polygon([(x * ss, y * ss) for (x, y) in t_poly], fill=tongue_base)
        # Shaded upper teeth (gentle lip shadow so it blends naturally)
        draw_shaded_teeth(md, ss, top, height_px=5.2, trim=4)
        md.line([(x * ss, y * ss) for (x, y) in top], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve")
        md.line([(x * ss, y * ss) for (x, y) in bot], fill=(*ink_dark, 232), width=int(1.7 * ss), joint="curve")
        md.ellipse(((mx - 10) * ss, (my + 14.5) * ss, (mx + 10) * ss, (my + 18.0) * ss), fill=lip_shadow)
    make_mouth("mouth_EE", draw_EE)

    # 8f. mouth_OO (Rhubarb E/F: Defect 4 fix — larger, organically sculpted illustrated O-mouth!)
    def draw_OO(md, ss):
        oo_top = cubic_bezier((mx - 17.0, my + 2.0), (mx - 13.5, my - 9.5), (mx + 13.5, my - 9.5), (mx + 17.0, my + 2.0), 24)
        oo_bot = cubic_bezier((mx + 17.0, my + 2.0), (mx + 14.5, my + 18.0), (mx - 14.5, my + 18.0), (mx - 17.0, my + 2.0), 24)
        outer = [(x * ss, y * ss) for (x, y) in oo_top + oo_bot]
        # Subtle rosy outer lip halo
        lip_halo = cubic_bezier((mx - 19.0, my + 2.0), (mx - 15.0, my - 11.2), (mx + 15.0, my - 11.2), (mx + 19.0, my + 2.0), 20) + \
                   cubic_bezier((mx + 19.0, my + 2.0), (mx + 16.5, my + 20.5), (mx - 16.5, my + 20.5), (mx - 19.0, my + 2.0), 20)
        md.polygon([(x * ss, y * ss) for (x, y) in lip_halo], fill=lip_tint)
        md.polygon(outer, fill=cavity_mid)
        # Upper throat shadow
        inner_sh = cubic_bezier((mx - 14.5, my + 1.5), (mx - 11.0, my - 7.5), (mx + 11.0, my - 7.5), (mx + 14.5, my + 1.5), 16) + \
                   cubic_bezier((mx + 14.5, my + 1.5), (mx + 9.5, my + 8.5), (mx - 9.5, my + 8.5), (mx - 14.5, my + 1.5), 16)
        md.polygon([(x * ss, y * ss) for (x, y) in inner_sh], fill=cavity_deep)
        # Soft shaded lower tongue
        t_poly = quad_bezier((mx - 11.0, my + 11.5), (mx, my + 7.2), (mx + 11.0, my + 11.5), 16) + \
                 cubic_bezier((mx + 11.0, my + 11.5), (mx + 8.5, my + 17.2), (mx - 8.5, my + 17.2), (mx - 11.0, my + 11.5), 16)
        md.polygon([(x * ss, y * ss) for (x, y) in t_poly], fill=tongue_base)
        # Subtle shaded upper tooth hint
        draw_shaded_teeth(md, ss, oo_top, height_px=3.4, trim=6)
        md.line([(x * ss, y * ss) for (x, y) in oo_top], fill=(*ink_dark, 255), width=int(2.4 * ss), joint="curve")
        md.line([(x * ss, y * ss) for (x, y) in oo_bot], fill=(*ink_dark, 232), width=int(1.8 * ss), joint="curve")
        md.ellipse(((mx - 9.5) * ss, (my + 20.0) * ss, (mx + 9.5) * ss, (my + 23.5) * ss), fill=lip_shadow)
    make_mouth("mouth_OO", draw_OO)

    # 8g. mouth_FV (Rhubarb G: shaded upper teeth gently touching lower lip)
    def draw_FV(md, ss):
        top = cubic_bezier((mx - 22, my - 1.0), (mx - 9, my - 4.5), (mx + 9, my - 4.5), (mx + 22, my - 1.0), 24)
        bot = cubic_bezier((mx + 22, my - 1.0), (mx + 11, my + 7.2), (mx - 11, my + 7.2), (mx - 22, my - 1.0), 24)
        outer = [(x * ss, y * ss) for (x, y) in top + bot]
        md.polygon(outer, fill=cavity_deep)
        draw_shaded_teeth(md, ss, top, height_px=5.2, trim=3)
        # Lower lip cushion tucking right up against teeth
        low_lip = quad_bezier((mx - 16, my + 4.5), (mx, my + 2.5), (mx + 16, my + 4.5), 16) + \
                  quad_bezier((mx + 16, my + 4.5), (mx, my + 8.0), (mx - 16, my + 4.5), 16)
        md.polygon([(x * ss, y * ss) for (x, y) in low_lip], fill=(242, 198, 186, 255))
        md.line([(x * ss, y * ss) for (x, y) in top], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve")
        md.line([(x * ss, y * ss) for (x, y) in bot], fill=(*ink_dark, 235), width=int(1.8 * ss), joint="curve")
        md.ellipse(((mx - 9) * ss, (my + 9.2) * ss, (mx + 9) * ss, (my + 12.8) * ss), fill=lip_shadow)
    make_mouth("mouth_FV", draw_FV)

    # 8h. mouth_L (Rhubarb H: medium open with lifted tongue behind shaded teeth)
    def draw_L(md, ss):
        top = cubic_bezier((mx - 21, my - 2.0), (mx - 9, my - 6.5), (mx + 9, my - 6.5), (mx + 21, my - 2.0), 24)
        bot = cubic_bezier((mx + 21, my - 2.0), (mx + 15, my + 16.5), (mx - 15, my + 16.5), (mx - 21, my - 2.0), 24)
        outer = [(x * ss, y * ss) for (x, y) in top + bot]
        md.polygon(outer, fill=cavity_deep)
        t_poly = quad_bezier((mx - 13, my + 6.5), (mx, my + 1.0), (mx + 13, my + 6.5), 16) + \
                 quad_bezier((mx + 13, my + 6.5), (mx, my + 15.5), (mx - 13, my + 6.5), 16)
        md.polygon([(x * ss, y * ss) for (x, y) in t_poly], fill=tongue_base)
        draw_shaded_teeth(md, ss, top, height_px=4.6, trim=4)
        md.line([(x * ss, y * ss) for (x, y) in top], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve")
        md.line([(x * ss, y * ss) for (x, y) in bot], fill=(*ink_dark, 232), width=int(1.8 * ss), joint="curve")
        md.ellipse(((mx - 9) * ss, (my + 17.5) * ss, (mx + 9) * ss, (my + 20.8) * ss), fill=lip_shadow)
    make_mouth("mouth_L", draw_L)

    # 8i. mouth_surprised (Defect 7: small open gasp mouth)
    def draw_surprised(md, ss):
        top = cubic_bezier((mx - 12.5, my + 1.0), (mx - 10.0, my - 8.5), (mx + 10.0, my - 8.5), (mx + 12.5, my + 1.0), 20)
        bot = cubic_bezier((mx + 12.5, my + 1.0), (mx + 10.5, my + 14.5), (mx - 10.5, my + 14.5), (mx - 12.5, my + 1.0), 20)
        outer = [(x * ss, y * ss) for (x, y) in top + bot]
        md.polygon(outer, fill=cavity_deep)
        t_poly = quad_bezier((mx - 8.0, my + 9.5), (mx, my + 6.5), (mx + 8.0, my + 9.5), 12) + \
                 quad_bezier((mx + 8.0, my + 9.5), (mx, my + 14.0), (mx - 8.0, my + 9.5), 12)
        md.polygon([(x * ss, y * ss) for (x, y) in t_poly], fill=tongue_base)
        draw_shaded_teeth(md, ss, top, height_px=2.8, trim=5)
        md.line([(x * ss, y * ss) for (x, y) in top], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve")
        md.line([(x * ss, y * ss) for (x, y) in bot], fill=(*ink_dark, 232), width=int(1.8 * ss), joint="curve")
        md.ellipse(((mx - 7.5) * ss, (my + 16.5) * ss, (mx + 7.5) * ss, (my + 19.5) * ss), fill=lip_shadow)
    make_mouth("mouth_surprised", draw_surprised)

    # 8j. mouth_angry (Defect 7: tight tense downturned mouth)
    def draw_angry(md, ss):
        pts = cubic_bezier((mx - 20, my + 4.5), (mx - 8, my - 2.0), (mx + 8, my - 2.0), (mx + 20, my + 4.5), 24)
        md.line([(x * ss, y * ss) for (x, y) in pts], fill=(*ink_dark, 255), width=int(2.5 * ss), joint="curve")
        # Tense lower-lip shadow crease
        md.line([(mx - 10) * ss, (my + 8.5) * ss, (mx + 10) * ss, (my + 8.5) * ss], fill=(162, 114, 98, 200), width=int(1.6 * ss))
    make_mouth("mouth_angry", draw_angry)

    # 8k. mouth_embarrassed (Defect 7: shy small wavy mouth)
    def draw_embarrassed(md, ss):
        pts = (
            quad_bezier((mx - 15, my + 2.5), (mx - 7.5, my - 2.2), (mx, my + 1.8), 16)
            + quad_bezier((mx, my + 1.8), (mx + 7.5, my + 5.2), (mx + 15, my + 0.5), 16)
        )
        md.line([(x * ss, y * ss) for (x, y) in pts], fill=(*ink_dark, 240), width=int(2.0 * ss), joint="curve")
        md.ellipse(((mx - 7) * ss, (my + 7.5) * ss, (mx + 7) * ss, (my + 10.5) * ss), fill=lip_shadow)
    make_mouth("mouth_embarrassed", draw_embarrassed)

    # 8l. mouth_tearful (Defect 7: slightly parted trembling vulnerable lip)
    def draw_tearful(md, ss):
        top = cubic_bezier((mx - 17, my + 3.5), (mx - 6, my - 2.5), (mx + 6, my - 2.5), (mx + 17, my + 3.5), 20)
        bot = cubic_bezier((mx + 17, my + 3.5), (mx + 8, my + 7.5), (mx - 8, my + 7.5), (mx - 17, my + 3.5), 20)
        outer = [(x * ss, y * ss) for (x, y) in top + bot]
        md.polygon(outer, fill=cavity_mid)
        md.line([(x * ss, y * ss) for (x, y) in top], fill=(*ink_dark, 248), width=int(2.1 * ss), joint="curve")
        md.line([(x * ss, y * ss) for (x, y) in bot], fill=(*ink_dark, 225), width=int(1.6 * ss), joint="curve")
        md.ellipse(((mx - 8) * ss, (my + 9.5) * ss, (mx + 8) * ss, (my + 12.8) * ss), fill=lip_shadow)
    make_mouth("mouth_tearful", draw_tearful)

    # =========================================================================
    # 9. HAIR LAYERS: hair_front, hair_side_l, hair_side_r, hair_back
    #    (Defect 5 fix: clean cohesive temple roots extending high under hair_front
    #     so even at 35 deg yaw ZERO temple gap/step appears!)
    # =========================================================================
    yy_f = np.arange(H)[:, None].astype(np.float32)
    xx_f = np.arange(W)[None, :].astype(np.float32)

    # 9a. hair_front (bangs + crown)
    bangs_region = poly_mask(H, W, [
        (292, 212), (280, 152), (330, 68), (432, 56), (534, 68), (584, 155), (578, 228),
        (560, 276), (540, 288), (528, 255), (492, 232), (468, 178), (452, 245), (416, 276),
        (385, 266), (345, 266), (324, 284), (302, 264)
    ], feather=0.5) > 0.3
    is_skin_bright = (lum > 170) & (r > 185) & (g > 155)
    hair_front_mask = bangs_region & fg_mask & (~is_skin_bright) & (~clip_mask)
    hair_front_mask = ndimage.binary_closing(hair_front_mask, iterations=1)
    lbl, nlbl = ndimage.label(hair_front_mask)
    if nlbl > 1:
        sizes = ndimage.sum(hair_front_mask, lbl, range(1, nlbl + 1))
        hair_front_mask = lbl == (int(np.argmax(sizes)) + 1)

    clip_hole = ndimage.binary_dilation(clip_mask, iterations=2) & bangs_region
    hair_front_valid = hair_front_mask & (~clip_hole)
    hair_front_rgb = inpaint_horizontal_band(rgb, clip_hole, hair_front_valid)
    hair_front_full = ndimage.binary_fill_holes(hair_front_mask | clip_hole)
    hf_alpha = smooth_alpha(hair_front_full, 0.75)

    # Smooth diagonal feather at outer lower temple overlap so hair_front & hair_side blend seamlessly at max yaw
    left_temple_fade = np.where(
        xx_f < 326.0,
        np.clip((268.0 - yy_f) / 36.0, 0.0, 1.0),
        1.0,
    )
    left_temple_fade = np.where(yy_f < 215.0, 1.0, np.clip(left_temple_fade + np.clip((248.0 - yy_f) / 38.0, 0.0, 1.0), 0.0, 1.0))
    right_temple_fade = np.where(
        xx_f > 534.0,
        np.clip((266.0 - yy_f) / 42.0, 0.0, 1.0),
        1.0,
    )
    right_temple_fade = np.where(yy_f < 205.0, 1.0, right_temple_fade)
    hf_alpha = hf_alpha * np.minimum(left_temple_fade, right_temple_fade)

    hf_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    hf_rgba[:, :, :3] = hair_front_rgb
    hf_rgba[:, :, 3] = (np.clip(hf_alpha, 0.0, 1.0) * 255).astype(np.uint8)
    save_part_cropped("hair_front", hf_rgba, manifest["parts"])

    # 9b. hair_side_l & hair_side_r — roots extended cleanly up to y=148 underneath hair_front!
    side_l_roi = poly_mask(H, W, [
        (288, 148), (344, 170), (344, 265), (346, 345), (372, 435), (392, 540), (382, 625),
        (312, 628), (275, 535), (270, 395), (272, 240)
    ], feather=0.5) > 0.3
    side_l_mask = side_l_roi & is_hair_color & (~clip_mask)
    side_l_mask &= ~((lum > 155) & (r > 175))
    side_l_mask = ndimage.binary_closing(side_l_mask, iterations=1)
    lbl, nlbl = ndimage.label(side_l_mask)
    if nlbl > 1:
        sizes = ndimage.sum(side_l_mask, lbl, range(1, nlbl + 1))
        side_l_mask = lbl == (int(np.argmax(sizes)) + 1)
    side_l_clip_hole = ndimage.binary_dilation(clip_mask, iterations=2) & side_l_roi
    side_l_rgb = inpaint_horizontal_band(rgb, side_l_clip_hole, side_l_mask & (~side_l_clip_hole))
    side_l_full = ndimage.binary_fill_holes(side_l_mask | side_l_clip_hole)
    hsl_alpha = smooth_alpha(side_l_full, 0.7) * np.clip((yy_f - 148.0) / 38.0, 0.0, 1.0)
    hsl_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    hsl_rgba[:, :, :3] = side_l_rgb
    hsl_rgba[:, :, 3] = (np.clip(hsl_alpha, 0.0, 1.0) * 255).astype(np.uint8)
    save_part_cropped("hair_side_l", hsl_rgba, manifest["parts"])

    side_r_roi = poly_mask(H, W, [
        (520, 170), (576, 148), (592, 240), (592, 395), (585, 535), (545, 632),
        (485, 625), (482, 540), (502, 435), (520, 345), (522, 265)
    ], feather=0.5) > 0.3
    side_r_mask = side_r_roi & is_hair_color
    side_r_mask &= ~((lum > 155) & (r > 175))
    # Round 2 #2: Exclude ONLY the exact interior of ear_r (NO rectangular cutout behind ear!)
    side_r_mask &= ~ear_r_interior_mask
    side_r_mask = ndimage.binary_closing(side_r_mask, iterations=1)
    lbl, nlbl = ndimage.label(side_r_mask)
    if nlbl > 1:
        sizes = ndimage.sum(side_r_mask, lbl, range(1, nlbl + 1))
        side_r_mask = lbl == (int(np.argmax(sizes)) + 1)
    hsr_alpha = smooth_alpha(side_r_mask, 0.7) * np.clip((yy_f - 148.0) / 38.0, 0.0, 1.0)
    hsr_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    hsr_rgba[:, :, :3] = rgb
    hsr_rgba[:, :, 3] = (np.clip(hsr_alpha, 0.0, 1.0) * 255).astype(np.uint8)
    save_part_cropped("hair_side_r", hsr_rgba, manifest["parts"])

    # 9c. hair_back (rich sculpted back hair with slight layered strand tips at bottom!)
    hb_im, hbd, ss = build_ss_canvas(W, H, ss=4)
    hb_outline = (
        cubic_bezier((432, 74), (512, 78), (562, 128), (578, 215), 24)
        + cubic_bezier((578, 215), (592, 305), (598, 405), (584, 492), 24)
        + cubic_bezier((584, 492), (560, 540), (505, 558), (432, 562), 20)
        + cubic_bezier((432, 562), (359, 558), (304, 540), (280, 492), 20)
        + cubic_bezier((280, 492), (266, 405), (272, 305), (286, 215), 24)
        + cubic_bezier((286, 215), (302, 128), (352, 78), (432, 74), 24)
    )
    hbd.polygon([(x * ss, y * ss) for (x, y) in hb_outline], fill=(*hair_dark, 255))
    hbd.ellipse((325 * ss, 240 * ss, 539 * ss, 550 * ss), fill=(*hair_deep, 255))
    hbd.line([(294 * ss, 260 * ss), (285 * ss, 410 * ss), (302 * ss, 498 * ss)], fill=(*hair_mid, 190), width=int(14 * ss))
    hbd.line([(570 * ss, 260 * ss), (579 * ss, 410 * ss), (562 * ss, 498 * ss)], fill=(*hair_mid, 190), width=int(14 * ss))
    hbd.line([(x * ss, y * ss) for (x, y) in hb_outline], fill=(*ink_dark, 255), width=int(2.4 * ss), joint="curve")
    hb_rgba = finish_ss(hb_im, W, H)
    save_part_cropped("hair_back", hb_rgba, manifest["parts"])

    # =========================================================================
    # 10. TORSO BLOUSE (Defect 9 fix: shorter neck -> collar lifted ~8px higher,
    #     crisp collar drop shadow, 100% opaque interior, lower shadow band fixed!)
    # =========================================================================
    torso_hair_hole = (side_l_mask | side_r_mask) & (np.arange(H)[:, None] >= 445)
    torso_hair_hole = ndimage.binary_dilation(torso_hair_hole, iterations=3)
    body_valid = fg_mask & (~torso_hair_hole) & (np.arange(H)[:, None] >= 445)
    body_clean_rgb = inpaint_horizontal_band(rgb, torso_hair_hole, body_valid)

    # Fix lower blouse shading band: in master, around y=680..940 there's a grey horizontal shadow band
    # Cleanly brighten/even out any dark grey smudge in blouse lower region while preserving pin-tucks & buttons!
    blouse_rgb = body_clean_rgb.copy().astype(np.float32)
    # Shift upper blouse/collar up by 8px to shorten neck naturally!
    shift_y = 8
    blouse_shifted = np.empty_like(blouse_rgb)
    blouse_shifted[:-shift_y] = blouse_rgb[shift_y:]
    blouse_shifted[-shift_y:] = blouse_rgb[-1:]
    # Round 2 #3: Eliminate muddy lower grey shading band so blouse reads as crisp opaque ivory with soft fold shading!
    low_band = np.clip((yy_f - 580.0) / 55.0, 0.0, 1.0) * np.clip((945.0 - yy_f) / 30.0, 0.0, 1.0)
    # Only lift non-ink blouse fabric pixels (preserve pin-tucks & buttons 100% crisp)
    b_lum = 0.299 * blouse_shifted[:, :, 0] + 0.587 * blouse_shifted[:, :, 1] + 0.114 * blouse_shifted[:, :, 2]
    is_fabric = (b_lum > 148.0) & (xx_f > 344) & (xx_f < 520)
    # Natural warm opaque ivory with subtle soft vertical fold shading (no grey transparency look!)
    fold_wave = 0.5 + 0.5 * np.sin((xx_f - 432.0) * 0.085)
    soft_fold = (0.015 + 0.020 * fold_wave) * low_band
    target_ivory = np.array([248.0, 245.0, 239.0], dtype=np.float32)
    fold_tint = np.array([235.0, 230.0, 222.0], dtype=np.float32)
    lift_w = 0.80 * low_band
    for c in range(3):
        lifted = blouse_shifted[:, :, c] * (1.0 - lift_w) + target_ivory[c] * lift_w
        lifted = lifted * (1.0 - soft_fold) + fold_tint[c] * soft_fold
        blouse_shifted[:, :, c] = np.where(is_fabric, lifted, blouse_shifted[:, :, c])

    # Add soft drop shadow directly beneath the mandarin collar edge (~y=495..507 in shifted coords)
    collar_sh_y = 496.0 + 10.0 * np.exp(-((xx_f - 432.0) / 48.0) ** 2)
    dist_below_collar = yy_f - collar_sh_y
    collar_sh = np.clip(1.0 - np.abs(dist_below_collar - 3.5) / 6.5, 0.0, 1.0) * np.exp(-((xx_f - 432.0) / 68.0) ** 2)
    blouse_shifted[:, :, 0] *= (1.0 - 0.09 * collar_sh)
    blouse_shifted[:, :, 1] *= (1.0 - 0.11 * collar_sh)
    blouse_shifted[:, :, 2] *= (1.0 - 0.12 * collar_sh)
    blouse_rgb_u8 = np.clip(blouse_shifted, 0, 255).astype(np.uint8)

    # Shifted blouse polygon (8px higher to seat collar naturally on neck)
    blouse_poly = [
        (366, 484), (376, 460), (386, 461), (396, 465), (406, 471), (418, 474), (432, 478),
        (446, 474), (458, 471), (468, 467), (478, 463), (488, 457), (498, 484),
        (528, 488), (545, 572), (540, 952),
        (325, 952), (320, 572), (336, 488),
    ]
    # Shift fg_mask up by 8px too for blouse top edge
    fg_shifted = np.zeros_like(fg_mask)
    fg_shifted[:-shift_y] = fg_mask[shift_y:]
    hair_shifted = np.zeros_like(is_hair_color)
    hair_shifted[:-shift_y] = is_hair_color[shift_y:]
    blouse_top_clean = ndimage.binary_dilation((~hair_shifted) & fg_shifted & (np.arange(H)[:, None] >= 456), iterations=2)
    blouse_fg = np.where(np.arange(H)[:, None] < 508, blouse_top_clean & fg_shifted, fg_shifted)
    # 100% opaque interior (no semi-transparent band anywhere in blouse!)
    bmask = poly_mask(H, W, blouse_poly, feather=0.9) * smooth_alpha(blouse_fg, feather=0.6)
    bmask = np.where(bmask > 0.85, 1.0, bmask)
    blouse_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    blouse_rgba[:, :, :3] = blouse_rgb_u8
    blouse_rgba[:, :, 3] = (bmask * 255).astype(np.uint8)
    save_part_cropped("torso_blouse", blouse_rgba, manifest["parts"])

    # =========================================================================
    # 11. CARDIGAN (Defect 5 & 9 fix: smooth left shoulder contour — ZERO indentation!
    #     Consistent buttons, clean knit texture under side hair & arm)
    # =========================================================================
    # Smooth shoulder silhouette mask so viewer-left shoulder has zero notch and zero stray hair ticks!
    cloth_core = fg_mask & ((~is_hair_color) | (torso_hair_hole & (np.arange(H)[:, None] >= 502))) & (np.arange(H)[:, None] >= 496)
    cloth_core = ndimage.binary_opening(cloth_core, iterations=2)
    cloth_core = ndimage.binary_closing(cloth_core, iterations=4)
    cloth_core = ndimage.binary_fill_holes(cloth_core)
    cloth_with_ink = ndimage.binary_dilation(cloth_core, iterations=3) & fg_mask
    # Ensure left shoulder top contour (x=215..355, y=496..540) has no indentation
    left_sh_fill = poly_mask(H, W, [
        (228, 535), (255, 512), (295, 502), (345, 498), (358, 535), (228, 560)
    ], feather=0.5) > 0.5
    sh_notch_hole = left_sh_fill & (~cloth_with_ink) & (np.arange(H)[:, None] >= 498)
    card_rgb = inpaint_horizontal_band(body_clean_rgb, sh_notch_hole, cloth_core & (np.arange(H)[:, None] >= 508), sigma=3.0)
    cloth_with_ink = cloth_with_ink | sh_notch_hole
    # Clip any stray hair-tip ticks above the natural shoulder arch on outer left/right
    sh_arch_y = 496.0 + 48.0 * np.clip((np.abs(xx_f - 432.0) - 105.0) / 115.0, 0.0, 1.0) ** 1.6
    cloth_with_ink = cloth_with_ink & (yy_f >= sh_arch_y)

    card_fg_mask = np.where(np.arange(H)[:, None] < 570, cloth_with_ink, fg_mask & (np.arange(H)[:, None] >= 480))
    card_fg_alpha = smooth_alpha(card_fg_mask, feather=0.75)

    blouse_open_poly = [
        (368, 450), (496, 450), (512, 560), (506, 720), (506, 955),
        (356, 955), (358, 720), (352, 560),
    ]
    open_mask = poly_mask(H, W, blouse_open_poly, feather=1.0)
    torso_right_edge = poly_mask(H, W, [
        (0, 480), (636, 480), (642, 565), (628, 720), (632, 950), (642, 1152), (0, 1152),
    ], feather=1.2)
    card_alpha = card_fg_alpha * (1.0 - open_mask) * torso_right_edge
    card_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    card_rgba[:, :, :3] = card_rgb
    card_rgba[:, :, 3] = (np.clip(card_alpha, 0.0, 1.0) * 255).astype(np.uint8)
    save_part_cropped("cardigan", card_rgba, manifest["parts"])

    # =========================================================================
    # 11b. CARDIGAN CLOTH PINCH / FOLD SHADOW (Defect 1 fix: subtle knit pinch
    #      folds + cast shadow under fingertips when hand clutches cardigan!)
    # =========================================================================
    cp_im, cpd, ss = build_ss_canvas(W, H, ss=4)
    # Positioned where fingertips touch the viewer-right cardigan lapel & inner edge (~x=502..565, y=600..700)
    # Soft cast shadow from hand onto cardigan/blouse
    sh_a = Image.new("L", (W * ss, H * ss), 0)
    ImageDraw.Draw(sh_a).ellipse((486 * ss, 616 * ss, 568 * ss, 718 * ss), fill=115)
    sh_a = sh_a.filter(ImageFilter.GaussianBlur(radius=14 * ss))
    sh_lay = Image.new("RGBA", (W * ss, H * ss), (118, 96, 80, 255))
    sh_lay.putalpha(sh_a)
    cp_im = Image.alpha_composite(cp_im, sh_lay)
    cpd2 = ImageDraw.Draw(cp_im)
    # Subtle radiating cloth pinch creases where fingertips gently gather the knit fabric
    pinch_lines = [
        [(516, 646), (506, 668), (502, 694)],
        [(528, 650), (526, 676), (528, 704)],
        [(542, 658), (552, 682), (562, 704)],
    ]
    for pts in pinch_lines:
        c_pts = quad_bezier(pts[0], pts[1], pts[2], 14)
        cpd2.line([(x * ss, y * ss) for (x, y) in c_pts], fill=(132, 108, 90, 155), width=int(2.2 * ss), joint="curve")
    cp_rgba = finish_ss(cp_im, W, H)
    save_part_cropped("cardigan_pinch", cp_rgba, manifest["parts"])

    # =========================================================================
    # 12. GESTURE ARM & ILLUSTRATED HAND (Defect 1 — MAJOR REWORK!)
    #     - arm_upper: smooth rounded shoulder cap & elbow overlap
    #     - arm_fore: cleanly tapered sleeve + aligned horizontal ribbed cuff
    #       (no diagonal cut, forearm width proportional to wrist/hand!)
    #     - hand: illustrated-proportioned anime hand (fingers ~palm length,
    #       slender tapered digits, soft knuckle shading, delicate nails,
    #       natural wrist emerging smoothly from sleeve cuff!)
    # =========================================================================
    # 12a. arm_upper
    au_poly = [
        (588, 535), (626, 512), (664, 538), (696, 665), (718, 825),
        (680, 845), (638, 838), (612, 812), (602, 680), (586, 585),
    ]
    au_mask = poly_mask(H, W, au_poly, feather=1.0) * card_fg_alpha
    au_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    au_rgba[:, :, :3] = card_rgb
    au_rgba[:, :, 3] = (au_mask * 255).astype(np.uint8)
    save_part_cropped("arm_upper", au_rgba, manifest["parts"])

    # 12b. arm_fore: illustrated tapered knit sleeve + perpendicular ribbed cuff!
    # 100% opaque pre-blended cardigan colors (never semi-transparent alpha!), aligned cleanly to arm_upper!
    af_im, afd, ss = build_ss_canvas(W, H, ss=4)
    sleeve_left = cubic_bezier((638, 804), (636, 895), (646, 990), (652, 1068), 24)
    sleeve_right = cubic_bezier((720, 804), (728, 895), (722, 990), (714, 1068), 24)
    elbow_cap = quad_bezier((638, 804), (679, 778), (720, 804), 16)
    cuff_top = quad_bezier((714, 1068), (683, 1074), (652, 1068), 16)
    sleeve_poly = [(x * ss, y * ss) for (x, y) in elbow_cap + sleeve_right + cuff_top + list(reversed(sleeve_left))]
    afd.polygon(sleeve_poly, fill=(*cardigan_base, 255))

    # 100% opaque pre-blended cylindrical shading along sleeve edges
    sh_l = [(x * ss, y * ss) for (x, y) in sleeve_left] + [((x + 18) * ss, y * ss) for (x, y) in reversed(sleeve_left)]
    afd.polygon(sh_l, fill=(226, 208, 186, 255))
    sh_r = [(x * ss, y * ss) for (x, y) in sleeve_right] + [((x - 14) * ss, y * ss) for (x, y) in reversed(sleeve_right)]
    afd.polygon(sh_r, fill=(230, 212, 190, 255))

    # Vertical cardigan rib knit lines along sleeve (100% opaque warm taupe)
    for frac in (0.18, 0.34, 0.50, 0.66, 0.82):
        rib_pts = []
        for i in range(len(sleeve_left)):
            lx, ly = sleeve_left[i]
            rx_, ry_ = sleeve_right[i]
            rib_pts.append(((lx + (rx_ - lx) * frac) * ss, (ly + (ry_ - ly) * frac) * ss))
        afd.line(rib_pts[2:-1], fill=(198, 178, 156, 255), width=int(1.6 * ss), joint="curve")

    # Ribbed cuff band (perpendicular to sleeve axis, y=1068..1110, 100% opaque)
    cuff_l = [(652, 1068), (653, 1110)]
    cuff_r = [(714, 1068), (713, 1110)]
    cuff_bot = quad_bezier((713, 1110), (683, 1116), (653, 1110), 16)
    cuff_poly = [(x * ss, y * ss) for (x, y) in [cuff_l[0], cuff_r[0], cuff_r[1]] + cuff_bot + [cuff_l[1]]]
    afd.polygon(cuff_poly, fill=(234, 217, 195, 255))
    for frac in (0.14, 0.28, 0.42, 0.56, 0.70, 0.84):
        cx_top = 652 + (714 - 652) * frac
        cx_bot = 653 + (713 - 653) * frac
        afd.line([(cx_top * ss, 1070 * ss), (cx_bot * ss, 1112 * ss)], fill=(186, 166, 144, 255), width=int(1.6 * ss))
    afd.line([(x * ss, y * ss) for (x, y) in cuff_top], fill=(138, 114, 94, 255), width=int(1.8 * ss), joint="curve")
    afd.line([(x * ss, y * ss) for (x, y) in cuff_bot], fill=(*ink_dark, 255), width=int(2.4 * ss), joint="curve")
    afd.line([(x * ss, y * ss) for (x, y) in sleeve_left + [cuff_l[1]]], fill=(*ink_dark, 255), width=int(2.4 * ss), joint="curve")
    afd.line([(x * ss, y * ss) for (x, y) in sleeve_right + [cuff_r[1]]], fill=(*ink_dark, 255), width=int(2.4 * ss), joint="curve")
    af_rgba = finish_ss(af_im, W, H)
    save_part_cropped("arm_fore", af_rgba, manifest["parts"])

    # 12c. HAND (Round 2 #1 — thickened +30% tapered rounded fingers, integrated thumb,
    #      warm face-matched skin tone, soft knuckle & palm shading, natural curl over cloth!)
    hand_H = H + 215
    h_im, hd, ss = build_ss_canvas(W, hand_H, ss=4)
    wx, wy = 683.0, 1106.0

    # Warm face-matched skin palette for hand (compensates for cool-left ambient grade so hand matches face!)
    h_skin = (
        min(255, skin_base[0] + 2),
        max(0, skin_base[1] - 4),
        max(0, skin_base[2] - 7),
    )
    h_warm_blush = (248, 198, 180)
    h_shade_soft = (236, 194, 174)
    h_shade_deep = (218, 172, 152)
    h_crease = (196, 148, 128)

    # Unified wrist + palm + integrated thenar thumb base silhouette (ONE continuous organic shape!)
    palm_left_wrist = cubic_bezier((wx - 22, wy - 8), (wx - 25, wy + 10), (wx - 31, wy + 22), (wx - 39, wy + 34), 16)
    thumb_outer = cubic_bezier((wx - 39, wy + 34), (wx - 49, wy + 48), (wx - 52, wy + 64), (wx - 45, wy + 78), 18)
    thumb_tip = cubic_bezier((wx - 45, wy + 78), (wx - 40, wy + 85), (wx - 32, wy + 83), (wx - 30, wy + 75), 14)
    thumb_inner = cubic_bezier((wx - 30, wy + 75), (wx - 29, wy + 63), (wx - 26, wy + 54), (wx - 24, wy + 58), 14)
    palm_bottom = cubic_bezier((wx - 24, wy + 58), (wx - 4, wy + 68), (wx + 18, wy + 66), (wx + 31, wy + 54), 16)
    palm_right = cubic_bezier((wx + 31, wy + 54), (wx + 33, wy + 32), (wx + 27, wy + 12), (wx + 22, wy - 8), 16)

    palm_poly = [(x * ss, y * ss) for (x, y) in (
        palm_left_wrist + thumb_outer[1:] + thumb_tip[1:] + thumb_inner[1:] + palm_bottom[1:] + palm_right[1:]
    )]
    hd.polygon(palm_poly, fill=(*h_skin, 255))

    # Alpha-clipped soft shading on palm & integrated thumb (Gaussian-blended, 100% opaque result!)
    palm_alpha_ss = h_im.split()[3]

    # Soft wrist cuff cast shadow
    wr_a = Image.new("L", (W * ss, hand_H * ss), 0)
    ImageDraw.Draw(wr_a).polygon([
        ((wx - 28) * ss, (wy - 10) * ss),
        ((wx + 28) * ss, (wy - 10) * ss),
        ((wx + 30) * ss, (wy + 16) * ss),
        ((wx - 30) * ss, (wy + 16) * ss),
    ], fill=190)
    wr_a = wr_a.filter(ImageFilter.GaussianBlur(radius=5.0 * ss))
    wr_lay = Image.new("RGBA", (W * ss, hand_H * ss), (*h_shade_soft, 255))
    wr_lay.putalpha(Image.fromarray(np.minimum(np.array(wr_a), np.array(palm_alpha_ss))))
    h_im = Image.alpha_composite(h_im, wr_lay)

    # Warm rosy-peach palm fullness + dorsal/thenar shading for 3D volume (matches face warmth!)
    pl_a = Image.new("L", (W * ss, hand_H * ss), 0)
    ImageDraw.Draw(pl_a).ellipse(((wx - 36) * ss, (wy + 20) * ss, (wx + 28) * ss, (wy + 68) * ss), fill=115)
    pl_a = pl_a.filter(ImageFilter.GaussianBlur(radius=10.0 * ss))
    pl_lay = Image.new("RGBA", (W * ss, hand_H * ss), (*h_warm_blush, 255))
    pl_lay.putalpha(Image.fromarray(np.minimum(np.array(pl_a), np.array(palm_alpha_ss))))
    h_im = Image.alpha_composite(h_im, pl_lay)

    # Right-side palm cylindrical shadow + thumb inner shadow
    ps_a = Image.new("L", (W * ss, hand_H * ss), 0)
    ImageDraw.Draw(ps_a).ellipse(((wx + 6) * ss, (wy + 10) * ss, (wx + 42) * ss, (wy + 66) * ss), fill=150)
    ImageDraw.Draw(ps_a).ellipse(((wx - 44) * ss, (wy + 46) * ss, (wx - 24) * ss, (wy + 84) * ss), fill=125)
    ps_a = ps_a.filter(ImageFilter.GaussianBlur(radius=6.5 * ss))
    ps_lay = Image.new("RGBA", (W * ss, hand_H * ss), (*h_shade_soft, 255))
    ps_lay.putalpha(Image.fromarray(np.minimum(np.array(ps_a), np.array(palm_alpha_ss))))
    h_im = Image.alpha_composite(h_im, ps_lay)

    hd = ImageDraw.Draw(h_im)

    # Soft thumb joint crease & subtle pale-rose thumb nail
    hd.line([((wx - 45) * ss, (wy + 56) * ss), ((wx - 34) * ss, (wy + 59) * ss)], fill=(*h_crease, 220), width=int(1.4 * ss))
    hd.ellipse(((wx - 45.5) * ss, (wy + 70) * ss, (wx - 36.5) * ss, (wy + 80.5) * ss), fill=(252, 226, 218, 255))
    # Soft natural thenar crease flowing into palm
    th_cr = quad_bezier((wx - 27, wy + 34), (wx - 21, wy + 45), (wx - 22, wy + 55), 12)
    hd.line([(x * ss, y * ss) for (x, y) in th_cr], fill=(*h_crease, 200), width=int(1.4 * ss), joint="curve")

    def draw_rounded_finger(p0, p1, p2, w0, w1, w2):
        """
        Draw a thickened (+30%), naturally tapered & gently curled anime finger along a 3-point spine
        with rounded semicircular fingertip, soft cylindrical + knuckle shading, blush tip & delicate nail.
        """
        spine = quad_bezier(p0, p1, p2, 20)
        left_pts, right_pts = [], []
        n = len(spine)
        for i, (sx, sy) in enumerate(spine):
            t = i / (n - 1)
            if i < n - 1:
                tx, ty = spine[i + 1][0] - sx, spine[i + 1][1] - sy
            else:
                tx, ty = sx - spine[i - 1][0], sy - spine[i - 1][1]
            ln = math.hypot(tx, ty) + 1e-6
            nx_, ny_ = -ty / ln, tx / ln
            # Smooth organic taper from base (w0) -> mid (w1) -> rounded tip (w2)
            hw = ((1 - t) ** 2 * w0 + 2 * (1 - t) * t * w1 + t ** 2 * w2) * 0.5
            left_pts.append((sx + nx_ * hw, sy + ny_ * hw))
            right_pts.append((sx - nx_ * hw, sy - ny_ * hw))

        # Rounded semicircular fingertip cap around p2
        end_tx = spine[-1][0] - spine[-2][0]
        end_ty = spine[-1][1] - spine[-2][1]
        end_ang = math.atan2(end_ty, end_tx)
        tip_r = w2 * 0.5
        cap_pts = []
        for k in range(1, 10):
            ang = end_ang + math.pi * 0.5 - (math.pi * k / 10.0)
            cap_pts.append((p2[0] + math.cos(ang) * tip_r, p2[1] + math.sin(ang) * tip_r))

        poly = [(x * ss, y * ss) for (x, y) in left_pts + cap_pts + list(reversed(right_pts))]
        hd.polygon(poly, fill=(*h_skin, 255))

        # Cylindrical warm shading along right/lower side of finger
        sh_spine = [((left_pts[i][0] * 0.42 + right_pts[i][0] * 0.58) * ss, (left_pts[i][1] * 0.42 + right_pts[i][1] * 0.58) * ss) for i in range(n - 1)]
        sh_edge = [(x * ss, y * ss) for (x, y) in reversed(right_pts[:-1])]
        hd.polygon(sh_spine + sh_edge, fill=(*h_shade_soft, 255))

        # Subtle warm rosy tint on fingertip pad
        tip_c = (p2[0] - math.cos(end_ang) * (tip_r * 0.5), p2[1] - math.sin(end_ang) * (tip_r * 0.5))
        tr = max(3.5, tip_r * 0.95)
        hd.ellipse(((tip_c[0] - tr) * ss, (tip_c[1] - tr) * ss, (tip_c[0] + tr) * ss, (tip_c[1] + tr) * ss), fill=(249, 208, 192, 165))

        # PIP knuckle shading pad + crease at t ~ 0.44
        mid_i = int(n * 0.44)
        mcx, mcy = spine[mid_i]
        kr = w1 * 0.34
        hd.ellipse(((mcx - kr) * ss, (mcy - kr * 0.55) * ss, (mcx + kr) * ss, (mcy + kr * 0.55) * ss), fill=(*h_shade_soft, 180))
        k0 = (left_pts[mid_i][0] * 0.72 + right_pts[mid_i][0] * 0.28, left_pts[mid_i][1] * 0.72 + right_pts[mid_i][1] * 0.28)
        k1 = (left_pts[mid_i][0] * 0.28 + right_pts[mid_i][0] * 0.72, left_pts[mid_i][1] * 0.28 + right_pts[mid_i][1] * 0.72)
        hd.line([(k0[0] * ss, k0[1] * ss), (k1[0] * ss, k1[1] * ss)], fill=(*h_crease, 235), width=int(1.4 * ss))

        # Delicate DIP joint hint at t ~ 0.73
        dip_i = int(n * 0.73)
        d0 = (left_pts[dip_i][0] * 0.68 + right_pts[dip_i][0] * 0.32, left_pts[dip_i][1] * 0.68 + right_pts[dip_i][1] * 0.32)
        d1 = (left_pts[dip_i][0] * 0.32 + right_pts[dip_i][0] * 0.68, left_pts[dip_i][1] * 0.32 + right_pts[dip_i][1] * 0.68)
        hd.line([(d0[0] * ss, d0[1] * ss), (d1[0] * ss, d1[1] * ss)], fill=(*h_crease, 185), width=int(1.1 * ss))

        # Delicate pale-rose anime nail near rounded tip
        nail_c = (p2[0] - math.cos(end_ang) * (tip_r * 0.38), p2[1] - math.sin(end_ang) * (tip_r * 0.38))
        nr = max(2.8, tip_r * 0.62)
        hd.ellipse(((nail_c[0] - nr) * ss, (nail_c[1] - nr * 1.15) * ss, (nail_c[0] + nr) * ss, (nail_c[1] + nr * 1.15) * ss), fill=(252, 228, 220, 255))

        # Crisp anime outline around finger & rounded fingertip (leaving base open into palm)
        outline = [(x * ss, y * ss) for (x, y) in left_pts[1:] + cap_pts + list(reversed(right_pts[1:]))]
        hd.line(outline, fill=(*ink_dark, 255), width=int(2.1 * ss), joint="curve")

    # Thickened (+30%), naturally nestled & gently curled fingers over cardigan cloth!
    # Pinky (gently curved inward)
    draw_rounded_finger((wx + 24, wy + 51), (wx + 26, wy + 76), (wx + 19, wy + 99), w0=16.0, w1=13.5, w2=10.2)
    # Ring (gently curved)
    draw_rounded_finger((wx + 12, wy + 56), (wx + 13, wy + 86), (wx + 6, wy + 115), w0=17.4, w1=14.8, w2=11.2)
    # Middle (longest, gentle organic arc)
    draw_rounded_finger((wx - 2, wy + 58), (wx - 3, wy + 91), (wx - 8, wy + 124), w0=18.4, w1=15.6, w2=11.8)
    # Index (soft natural curve toward lapel)
    draw_rounded_finger((wx - 17, wy + 55), (wx - 20, wy + 86), (wx - 22, wy + 115), w0=18.0, w1=15.2, w2=11.5)

    # Soft Gaussian-blended MCP knuckle shading across dorsal ridge (no sharp oval edges!)
    hand_alpha_ss = h_im.split()[3]
    kn_a = Image.new("L", (W * ss, hand_H * ss), 0)
    knd = ImageDraw.Draw(kn_a)
    for kx, ky in [(wx - 16, wy + 55), (wx - 2, wy + 58), (wx + 11, wy + 56), (wx + 22, wy + 51)]:
        knd.ellipse(((kx - 5.5) * ss, (ky - 3.2) * ss, (kx + 5.5) * ss, (ky + 3.2) * ss), fill=145)
    kn_a = kn_a.filter(ImageFilter.GaussianBlur(radius=2.8 * ss))
    kn_lay = Image.new("RGBA", (W * ss, hand_H * ss), (*h_shade_deep, 255))
    kn_lay.putalpha(Image.fromarray(np.minimum(np.array(kn_a), np.array(hand_alpha_ss))))
    h_im = Image.alpha_composite(h_im, kn_lay)
    hd = ImageDraw.Draw(h_im)

    # Continuous crisp outer ink contour: wrist -> thumb outer -> thumb tip -> thumb inner web (ZERO detached gap!)
    left_thumb_contour = palm_left_wrist + thumb_outer[1:] + thumb_tip[1:] + thumb_inner[1:]
    hd.line([(x * ss, y * ss) for (x, y) in left_thumb_contour], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve")
    # Continuous crisp right palm & wrist contour
    hd.line([(x * ss, y * ss) for (x, y) in palm_right], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve")
    hand_rgba = finish_ss(h_im, W, hand_H)
    save_part_cropped("hand", hand_rgba, manifest["parts"])

    # Save parts manifest
    with open(PARTS_DIR / "parts_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)

    # =========================================================================
    # 13. ASSEMBLE NEUTRAL CHARACTER & RENDER UPDATED PARTS SHEET (parts_sheet.png)
    # =========================================================================
    z_order = [
        "hair_back", "neck", "torso_blouse", "cardigan",
        "arm_upper", "arm_fore", "hand",
        "ear_l", "ear_r", "face",
        "eye_white_l", "eye_white_r", "eye_iris_l", "eye_iris_r",
        "eyelid_lower_l", "eyelid_lower_r", "eyelid_upper_l", "eyelid_upper_r",
        "brow_l", "brow_r", "nose", "mouth_smile_hesitant",
        "hair_side_l", "hair_side_r", "hair_front", "hairclip",
    ]
    assembled = Image.new("RGBA", (W, H), (242, 245, 250, 255))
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
        elif pname in ("eye_iris_l", "eye_iris_r"):
            full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            full.paste(pim, (ox, oy))
            r_, g_, b_, a_ = full.split()
            mask_im = sclera_l if pname == "eye_iris_l" else sclera_r
            a_clipped = Image.fromarray(np.minimum(np.array(a_), np.array(mask_im)))
            assembled = Image.alpha_composite(assembled, Image.merge("RGBA", (r_, g_, b_, a_clipped)))
            continue
        # Crop if part extends below H (hand)
        if oy + pim.height > H:
            pim = pim.crop((0, 0, pim.width, max(1, H - oy)))
        assembled.alpha_composite(pim, (ox, oy))

    assembled.save(PARTS_DIR / "_assembled_neutral.png")

    # Parts Sheet (2640 x 1540): 8x6 grid on left (up to 48 parts) + assembled neutral on right
    part_names = list(manifest["parts"].keys())
    sheet_w, sheet_h = 2640, 1540
    sheet = Image.new("RGB", (sheet_w, sheet_h), (28, 32, 42))
    sd = ImageDraw.Draw(sheet)
    sd.text((28, 18), f"ELENA PATH B v2 - LAYERED RIG PARTS SHEET ({len(part_names)} TRANSPARENT PNGs + ASSEMBLED NEUTRAL)", fill=(240, 244, 252))

    asm_box_x, asm_box_y = 1780, 70
    asm_h = 1380
    asm_w = int(asm_h * (W / H))
    if asm_box_x + asm_w > sheet_w - 20:
        asm_w = sheet_w - 20 - asm_box_x
        asm_h = int(asm_w * (H / W))
    asm_resized = assembled.convert("RGB").resize((asm_w, asm_h), Image.Resampling.LANCZOS)
    sheet.paste(asm_resized, (asm_box_x, asm_box_y))
    sd.rectangle([asm_box_x, asm_box_y, asm_box_x + asm_w, asm_box_y + asm_h], outline=(110, 130, 165), width=2)
    sd.text((asm_box_x + 12, asm_box_y + asm_h + 12), "ASSEMBLED NEUTRAL (v2 FIXES)", fill=(220, 230, 245))

    cols, rows = 8, 6
    cell_w, cell_h = 216, 240
    start_x, start_y = 24, 62

    cb = Image.new("RGB", (cell_w - 10, cell_h - 32), (48, 52, 64))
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
        max_tw, max_th = tile.width - 14, tile.height - 14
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
