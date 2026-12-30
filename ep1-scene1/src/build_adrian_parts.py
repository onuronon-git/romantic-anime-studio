#!/usr/bin/env python3
"""
Build layered transparent PNG character parts (42 rig parts + OTS back-of-head + Polaroid prop)
for Adrian (ADRIAN_001) using the exact same Path B v3 illustrated pipeline as Elena v3!
- Master bust: ep1-scene1/assets/adrian_bust_master.jpg (864x1152, matched to turnaround sheet)
- Deep-navy chore jacket (#1F2B44), off-white crewneck shirt (#F2EFEA), rectangular leather watch on left wrist
- Deep warm-brown almond eyes (#3E2820 outer, #7A5236 inner, subtle lower amber crescent)
- 12 illustrated male viseme/expression mouths + tear/blush/furrow expression layers
- Left gesture arm with rolled navy cuff + rectangular leather wristwatch + hand from hand_library/adrian_holding_left.png
- Dedicated back-of-head + shoulder OTS part (adrian_ots_back_head.png) for Scene 1 Shot 1.4
- Transparent Polaroid photo prop cutout (prop_polaroid_cutout.png) for Scene 1 Shots 1.2-1.3
"""

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path("/home/hatch/workspace/romantic-anime/ep1-scene1")
MASTER_PATH = ROOT / "assets" / "adrian_bust_master.jpg"
PARTS_DIR = ROOT / "parts_adrian"
PARTS_DIR.mkdir(parents=True, exist_ok=True)


def flood_exterior_mask(rgb: np.ndarray, thresh: int = 238) -> np.ndarray:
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
        # Allow empty/dummy part (e.g. hairclip slot for shared rig schema)
        crop = np.zeros((8, 8, 4), dtype=np.uint8)
        Image.fromarray(crop, "RGBA").save(PARTS_DIR / f"{name}.png")
        manifest[name] = {"file": f"parts_adrian/{name}.png", "ox": 430, "oy": 200, "w": 8, "h": 8}
        return crop, (430, 200, 438, 208)
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(w, int(xs.max()) + pad + 1)
    y1 = min(h, int(ys.max()) + pad + 1)
    crop = rgba[y0:y1, x0:x1]
    Image.fromarray(crop, "RGBA").save(PARTS_DIR / f"{name}.png")
    manifest[name] = {
        "file": f"parts_adrian/{name}.png",
        "ox": x0,
        "oy": y0,
        "w": x1 - x0,
        "h": y1 - y0,
    }
    return crop, (x0, y0, x1, y1)


def build_ss_canvas(w: int, h: int, ss: int = 4):
    im = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im), ss


def finish_ss(im: Image.Image, w: int, h: int) -> np.ndarray:
    return np.array(im.resize((w, h), Image.Resampling.LANCZOS), dtype=np.uint8)


def cubic_bezier(p0, p1, p2, p3, n=28):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        x = u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0]
        y = u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]
        pts.append((x, y))
    return pts


def quad_bezier(p0, p1, p2, n=20):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        x = u**2 * p0[0] + 2 * u * t * p1[0] + t**2 * p2[0]
        y = u**2 * p0[1] + 2 * u * t * p1[1] + t**2 * p2[1]
        pts.append((x, y))
    return pts


def inpaint_nearest(rgb: np.ndarray, hole_mask: np.ndarray, valid_mask: np.ndarray, sigma: float = 3.0) -> np.ndarray:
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


def main():
    master = Image.open(MASTER_PATH).convert("RGB")
    W, H = master.size
    assert (W, H) == (864, 1152), f"Expected 864x1152, got {(W, H)}"
    rgb = np.array(master, dtype=np.uint8)
    fg_mask = flood_exterior_mask(rgb, thresh=238)

    # Sample exact palette from Adrian master bust
    skin_base = tuple(int(v) for v in np.median(rgb[276:308, 365:415].reshape(-1, 3), axis=0))
    skin_shadow = (max(0, skin_base[0] - 28), max(0, skin_base[1] - 32), max(0, skin_base[2] - 28))
    ink_dark = (46, 34, 30)
    hair_base = (56, 44, 39)
    hair_shadow = (34, 24, 21)
    hair_hi = (88, 70, 61)
    jacket_base = tuple(int(v) for v in np.median(rgb[560:720, 280:360].reshape(-1, 3), axis=0))
    jacket_dark = (max(0, jacket_base[0] - 14), max(0, jacket_base[1] - 16), max(0, jacket_base[2] - 18))
    shirt_base = tuple(int(v) for v in np.median(rgb[540:680, 405:455].reshape(-1, 3), axis=0))

    print(f"Adrian palette: skin={skin_base}, hair={hair_base}, jacket={jacket_base}, shirt={shirt_base}")

    manifest = {
        "character_id": "ADRIAN_001",
        "canvas_w": W,
        "canvas_h": H,
        "pivots": {
            "waist": [432.0, 960.0],
            "neck_base": [432.0, 438.0],
            "head": [432.0, 364.0],
            "face_center": [432.0, 255.0],
            "eye_l": [381.0, 252.0],
            "eye_r": [483.0, 252.0],
            "shoulder_r": [635.0, 480.0],
            "elbow_r": [674.0, 725.0],
            "wrist_r": [656.0, 976.0],
        },
        "palette": {
            "skin_base": skin_base,
            "ink_dark": ink_dark,
            "hair_base": hair_base,
            "jacket_base": jacket_base,
            "shirt_base": shirt_base,
        },
        "parts": {},
    }

    r, g, b = rgb[:, :, 0].astype(np.float32), rgb[:, :, 1].astype(np.float32), rgb[:, :, 2].astype(np.float32)
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # 1. HAIRCLIP (empty slot for shared RigEngine schema compatibility)
    save_part_cropped("hairclip", np.zeros((H, W, 4), dtype=np.uint8), manifest["parts"])

    # 2. FACE (Defined male jawline with soft anime transition matching master bust!)
    face_im, fd, ss = build_ss_canvas(W, H, ss=4)
    jaw_r = (
        cubic_bezier((517, 226), (516, 286), (496, 336), (450, 357), 22)
        + quad_bezier((450, 357), (432, 365), (414, 357), 14)
    )
    jaw_l = cubic_bezier((414, 357), (368, 336), (348, 286), (347, 226), 22)
    forehead = [
        (347, 226), (344, 178), (366, 138), (432, 126), (498, 138), (520, 178), (517, 226)
    ]
    fd.polygon([(x * ss, y * ss) for (x, y) in forehead + jaw_r + jaw_l], fill=(*skin_base, 255))
    face_a = face_im.split()[3]

    # Subtle masculine cheekbone/jawline warmth & forehead shadow under bangs
    fh_a = Image.new("L", (W * ss, H * ss), 0)
    ImageDraw.Draw(fh_a).ellipse((350 * ss, 126 * ss, 514 * ss, 206 * ss), fill=65)
    fh_a = fh_a.filter(ImageFilter.GaussianBlur(radius=12 * ss))
    fh_lay = Image.new("RGBA", (W * ss, H * ss), (*skin_shadow, 255))
    fh_lay.putalpha(Image.fromarray(np.minimum(np.array(fh_a), np.array(face_a))))
    face_im = Image.alpha_composite(face_im, fh_lay)

    # Very subtle cheek warmth
    ch_a = Image.new("L", (W * ss, H * ss), 0)
    chd = ImageDraw.Draw(ch_a)
    chd.ellipse((358 * ss, 282 * ss, 404 * ss, 308 * ss), fill=42)
    chd.ellipse((460 * ss, 282 * ss, 506 * ss, 308 * ss), fill=42)
    ch_a = ch_a.filter(ImageFilter.GaussianBlur(radius=12 * ss))
    ch_lay = Image.new("RGBA", (W * ss, H * ss), (238, 176, 158, 255))
    ch_lay.putalpha(Image.fromarray(np.minimum(np.array(ch_a), np.array(face_a))))
    face_im = Image.alpha_composite(face_im, ch_lay)

    fd2 = ImageDraw.Draw(face_im)
    fd2.line([(x * ss, y * ss) for (x, y) in jaw_r + jaw_l], fill=(*ink_dark, 255), width=int(2.4 * ss), joint="curve")
    save_part_cropped("face", finish_ss(face_im, W, H), manifest["parts"])

    # 3. EARS (Clean male ears tucked naturally at y=236..298)
    for side, sgn, ex_base in [("ear_l", -1, 349), ("ear_r", 1, 515)]:
        e_im, ed, ss = build_ss_canvas(W, H, ss=4)
        outer = cubic_bezier((ex_base, 238), (ex_base + sgn * 16, 236), (ex_base + sgn * 18, 276), (ex_base + sgn * 5, 294), 20)
        inner = [(ex_base, 292), (ex_base - sgn * 4, 266), (ex_base, 238)]
        ed.polygon([(x * ss, y * ss) for (x, y) in outer + inner], fill=(*skin_base, 255))
        c_pts = [
            ((ex_base + sgn * 2) * ss, 250 * ss),
            ((ex_base + sgn * 11) * ss, 255 * ss),
            ((ex_base + sgn * 9) * ss, 280 * ss),
            ((ex_base + sgn * 1) * ss, 283 * ss),
        ]
        ed.polygon(c_pts, fill=(*skin_shadow, 220))
        ah = quad_bezier((ex_base + sgn * 2, 252), (ex_base + sgn * 10, 260), (ex_base + sgn * 6, 280), 12)
        ed.line([(x * ss, y * ss) for (x, y) in ah], fill=(138, 102, 86, 210), width=int(1.6 * ss), joint="curve")
        ed.line([(x * ss, y * ss) for (x, y) in outer], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve")
        save_part_cropped(side, finish_ss(e_im, W, H), manifest["parts"])

    # 4. NECK (Stronger male neck with sculpted chin cast shadow + subtle sternocleidomastoid hints)
    n_im, nd, ss = build_ss_canvas(W, H, ss=4)
    n_pts = [
        (382, 336), (482, 336),
        (485, 388), (506, 424), (506, 456),
        (358, 456), (358, 424), (379, 388),
    ]
    nd.polygon([(x * ss, y * ss) for (x, y) in n_pts], fill=(*skin_base, 255))
    na = n_im.split()[3]
    sh_a = Image.new("L", (W * ss, H * ss), 0)
    ImageDraw.Draw(sh_a).polygon([
        (376 * ss, 336 * ss), (488 * ss, 336 * ss),
        (484 * ss, 376 * ss), (432 * ss, 396 * ss), (380 * ss, 376 * ss),
    ], fill=225)
    sh_a = sh_a.filter(ImageFilter.GaussianBlur(radius=4.5 * ss))
    sh_lay = Image.new("RGBA", (W * ss, H * ss), (*skin_shadow, 255))
    sh_lay.putalpha(Image.fromarray(np.minimum(np.array(sh_a), np.array(na))))
    n_im = Image.alpha_composite(n_im, sh_lay)
    nd2 = ImageDraw.Draw(n_im)
    nd2.line([(383 * ss, 344 * ss), (380 * ss, 392 * ss), (366 * ss, 428 * ss)], fill=(*ink_dark, 255), width=int(2.3 * ss), joint="curve")
    nd2.line([(481 * ss, 344 * ss), (484 * ss, 392 * ss), (498 * ss, 428 * ss)], fill=(*ink_dark, 255), width=int(2.3 * ss), joint="curve")
    # Subtle male clavicle/neck tendon hints
    nd2.line([(402 * ss, 392 * ss), (416 * ss, 424 * ss)], fill=(176, 134, 114, 135), width=int(1.4 * ss))
    nd2.line([(462 * ss, 392 * ss), (448 * ss, 424 * ss)], fill=(176, 134, 114, 135), width=int(1.4 * ss))
    save_part_cropped("neck", finish_ss(n_im, W, H), manifest["parts"])

    # 5. EYES (Clean almond male anime eyes, deep warm brown #3E2820 outer / #7A5236 inner + amber crescent!)
    eye_specs = [("l", 381.0, 252.0, -1), ("r", 483.0, 252.0, 1)]
    for side, ecx, ecy, sgn in eye_specs:
        # 5a. Sclera (slightly narrower, sleeker almond shape than Elena)
        ew_im, ewd, ss = build_ss_canvas(W, H, ss=4)
        top_e = cubic_bezier((ecx - 24, ecy + 2), (ecx - 12, ecy - 11), (ecx + 12, ecy - 11), (ecx + 24, ecy + 2), 20)
        bot_e = cubic_bezier((ecx + 24, ecy + 2), (ecx + 11, ecy + 11), (ecx - 11, ecy + 11), (ecx - 24, ecy + 2), 20)
        ewd.polygon([(x * ss, y * ss) for (x, y) in top_e + bot_e], fill=(252, 251, 249, 255))
        ew_a = ew_im.split()[3]
        us_m = Image.new("L", (W * ss, H * ss), 0)
        ImageDraw.Draw(us_m).rectangle(((ecx - 28) * ss, (ecy - 14) * ss, (ecx + 28) * ss, (ecy - 3) * ss), fill=145)
        us_m = us_m.filter(ImageFilter.GaussianBlur(radius=2.5 * ss))
        us_lay = Image.new("RGBA", (W * ss, H * ss), (196, 198, 212, 255))
        us_lay.putalpha(Image.fromarray(np.minimum(np.array(us_m), np.array(ew_a))))
        ew_im = Image.alpha_composite(ew_im, us_lay)
        save_part_cropped(f"eye_white_{side}", finish_ss(ew_im, W, H), manifest["parts"])

        # 5b. Iris (deep warm brown #3E2820 outer -> #7A5236 mid -> subtle lower amber crescent #B88652)
        ir_im, ird, ss = build_ss_canvas(W, H, ss=4)
        ir_rx, ir_ry = 11.8, 12.6
        ird.ellipse(((ecx - ir_rx) * ss, (ecy - ir_ry) * ss, (ecx + ir_rx) * ss, (ecy + ir_ry) * ss), fill=(46, 30, 24, 255))
        ird.ellipse(((ecx - ir_rx + 1.8) * ss, (ecy - ir_ry + 1.8) * ss, (ecx + ir_rx - 1.8) * ss, (ecy + ir_ry - 1.8) * ss), fill=(84, 54, 38, 255))
        # Subtle lower amber crescent
        ird.ellipse(((ecx - 7.8) * ss, (ecy + 1.2) * ss, (ecx + 7.8) * ss, (ecy + 10.6) * ss), fill=(158, 112, 68, 220))
        # Crisp dark pupil
        ird.ellipse(((ecx - 5.2) * ss, (ecy - 5.4) * ss, (ecx + 5.2) * ss, (ecy + 5.0) * ss), fill=(26, 18, 16, 255))
        # Clean understated anime eye specular highlight (smaller & more grounded than moe eyes)
        ird.ellipse(((ecx - 6.8) * ss, (ecy - 7.2) * ss, (ecx - 2.0) * ss, (ecy - 2.6) * ss), fill=(255, 253, 248, 245))
        ird.ellipse(((ecx + 3.2) * ss, (ecy + 3.2) * ss, (ecx + 5.6) * ss, (ecy + 5.6) * ss), fill=(252, 244, 232, 185))
        save_part_cropped(f"eye_iris_{side}", finish_ss(ir_im, W, H), manifest["parts"])

        # 5c. Upper eyelid (face-matched skin cover + crisp male lash line + natural double-eyelid crease)
        ul_im, uld, ss = build_ss_canvas(W, H, ss=4)
        cover_pts = [(ecx - 31, ecy - 22), (ecx + 31, ecy - 22), (ecx + 31, ecy + 3)] + list(reversed(top_e)) + [(ecx - 31, ecy + 3)]
        uld.polygon([(x * ss, y * ss) for (x, y) in cover_pts], fill=(*skin_base, 255))
        # Soft top feather so lid merges seamlessly into forehead skin
        ul_arr = np.array(ul_im)
        yy_u = np.arange(H * ss)[:, None].astype(np.float32) / ss
        xx_u = np.arange(W * ss)[None, :].astype(np.float32) / ss
        f_top = np.clip((yy_u - (ecy - 21.0)) / 9.0, 0.0, 1.0)
        f_side = np.clip(1.0 - np.maximum(0.0, np.abs(xx_u - ecx) - 23.0) / 8.0, 0.0, 1.0)
        ul_arr[:, :, 3] = (ul_arr[:, :, 3].astype(np.float32) * f_top * f_side).astype(np.uint8)
        ul_im = Image.fromarray(ul_arr, "RGBA")
        uld2 = ImageDraw.Draw(ul_im)
        # Clean crisp upper lash line (structured male arch)
        uld2.line([(x * ss, y * ss) for (x, y) in top_e], fill=(*ink_dark, 255), width=int(3.2 * ss), joint="curve")
        # Natural double-eyelid crease line
        cr_pts = cubic_bezier((ecx - 18, ecy - 11), (ecx - 7, ecy - 16), (ecx + 7, ecy - 16), (ecx + 18, ecy - 11), 16)
        uld2.line([(x * ss, y * ss) for (x, y) in cr_pts], fill=(122, 86, 68, 175), width=int(1.2 * ss), joint="curve")
        save_part_cropped(f"eyelid_upper_{side}", finish_ss(ul_im, W, H), manifest["parts"])

        # 5d. Lower eyelid
        ll_im, lld, ss = build_ss_canvas(W, H, ss=4)
        lcov = bot_e + [(ecx - 28, ecy + 20), (ecx + 28, ecy + 20)]
        lld.polygon([(x * ss, y * ss) for (x, y) in lcov], fill=(*skin_base, 255))
        ll_arr = np.array(ll_im)
        f_bot = np.clip(((ecy + 19.0) - yy_u) / 8.0, 0.0, 1.0)
        ll_arr[:, :, 3] = (ll_arr[:, :, 3].astype(np.float32) * f_bot * f_side).astype(np.uint8)
        ll_im = Image.fromarray(ll_arr, "RGBA")
        ImageDraw.Draw(ll_im).line([(x * ss, y * ss) for (x, y) in bot_e[3:-3]], fill=(92, 64, 52, 185), width=int(1.4 * ss), joint="curve")
        save_part_cropped(f"eyelid_lower_{side}", finish_ss(ll_im, W, H), manifest["parts"])

        # 5e. Subtle restrained tear sheen (for emotional beats)
        tr_im, trd, ss = build_ss_canvas(W, H, ss=4)
        trd.ellipse(((ecx - 12) * ss, (ecy + 5) * ss, (ecx + 12) * ss, (ecy + 12) * ss), fill=(242, 248, 255, 195))
        save_part_cropped(f"tears_{side}", finish_ss(tr_im, W, H), manifest["parts"])

    # 6. EXPRESSION OVERLAYS (blush_embarrassed, brow_furrow) + MALE BROWS + NOSE
    eb_im, ebd, ss = build_ss_canvas(W, H, ss=4)
    ebd.ellipse((352 * ss, 274 * ss, 408 * ss, 304 * ss), fill=(238, 152, 138, 130))
    ebd.ellipse((456 * ss, 274 * ss, 512 * ss, 304 * ss), fill=(238, 152, 138, 130))
    eb_im = eb_im.filter(ImageFilter.GaussianBlur(radius=9 * ss))
    save_part_cropped("blush_embarrassed", finish_ss(eb_im, W, H), manifest["parts"])

    bf_im, bfd, ss = build_ss_canvas(W, H, ss=4)
    bfd.line([(423 * ss, 218 * ss), (425 * ss, 232 * ss)], fill=(118, 82, 68, 185), width=int(1.6 * ss))
    bfd.line([(441 * ss, 218 * ss), (439 * ss, 232 * ss)], fill=(118, 82, 68, 185), width=int(1.6 * ss))
    save_part_cropped("brow_furrow", finish_ss(bf_im, W, H), manifest["parts"])

    # Structured dark espresso male brows
    for side, sgn, bx0 in [("l", -1, 381), ("r", 1, 483)]:
        br_im, brd, ss = build_ss_canvas(W, H, ss=4)
        p_in = (bx0 - sgn * 25, 224)
        p_mid = (bx0 + sgn * 2, 218)
        p_out = (bx0 + sgn * 27, 223)
        top_b = quad_bezier((p_in[0], p_in[1] - 3.6), (p_mid[0], p_mid[1] - 4.0), (p_out[0], p_out[1] - 1.5), 16)
        bot_b = quad_bezier((p_out[0], p_out[1] + 1.5), (p_mid[0], p_mid[1] + 2.8), (p_in[0], p_in[1] + 2.6), 16)
        brd.polygon([(x * ss, y * ss) for (x, y) in top_b + bot_b], fill=(54, 40, 34, 250))
        save_part_cropped(f"brow_{side}", finish_ss(br_im, W, H), manifest["parts"])

    # Slender defined male nose bridge + soft cast shadow
    ns_im, nsd, ss = build_ss_canvas(W, H, ss=4)
    nsd.polygon([(432 * ss, 272 * ss), (436 * ss, 294 * ss), (431 * ss, 302 * ss), (428 * ss, 295 * ss)], fill=(*skin_shadow, 155))
    nsd.line([(432 * ss, 272 * ss), (430 * ss, 296 * ss), (434 * ss, 301 * ss)], fill=(*ink_dark, 225), width=int(1.7 * ss), joint="curve")
    save_part_cropped("nose", finish_ss(ns_im, W, H), manifest["parts"])

    # 7. ALL 12 ILLUSTRATED MALE VISEME / EXPRESSION MOUTHS (at mx=432, my=324)
    mx, my = 432.0, 324.0
    cavity_dark = (94, 46, 48, 255)
    cavity_mid = (132, 66, 68, 255)
    tongue_c = (196, 118, 116, 255)
    teeth_c = (244, 240, 236, 255)
    lip_sh = (196, 152, 134, 150)

    def make_mouth(name, draw_fn):
        m_im, md, ss = build_ss_canvas(W, H, ss=4)
        draw_fn(md, ss)
        save_part_cropped(name, finish_ss(m_im, W, H), manifest["parts"])

    make_mouth("mouth_closed", lambda md, ss: (
        md.line([(x * ss, y * ss) for (x, y) in quad_bezier((mx - 19, my), (mx, my + 1.5), (mx + 19, my), 16)], fill=(*ink_dark, 245), width=int(2.0 * ss), joint="curve"),
        md.ellipse(((mx - 7) * ss, (my + 5.5) * ss, (mx + 7) * ss, (my + 8.5) * ss), fill=lip_sh),
    ))
    make_mouth("mouth_rest_sad", lambda md, ss: (
        md.line([(x * ss, y * ss) for (x, y) in quad_bezier((mx - 17, my + 2.5), (mx, my - 1.5), (mx + 17, my + 2.5), 16)], fill=(*ink_dark, 245), width=int(2.0 * ss), joint="curve"),
        md.ellipse(((mx - 6) * ss, (my + 6.0) * ss, (mx + 6) * ss, (my + 8.8) * ss), fill=lip_sh),
    ))
    make_mouth("mouth_smile_hesitant", lambda md, ss: (
        md.line([(x * ss, y * ss) for (x, y) in quad_bezier((mx - 20, my - 1.0), (mx, my + 4.0), (mx + 20, my - 1.0), 16)], fill=(*ink_dark, 245), width=int(2.0 * ss), joint="curve"),
        md.ellipse(((mx - 7) * ss, (my + 6.5) * ss, (mx + 7) * ss, (my + 9.2) * ss), fill=lip_sh),
    ))

    def draw_open_mouth(md, ss, rx, ry_top, ry_bot, show_teeth=True):
        top = cubic_bezier((mx - rx, my), (mx - rx * 0.45, my - ry_top), (mx + rx * 0.45, my - ry_top), (mx + rx, my), 18)
        bot = cubic_bezier((mx + rx, my), (mx + rx * 0.45, my + ry_bot), (mx - rx * 0.45, my + ry_bot), (mx - rx, my), 18)
        md.polygon([(x * ss, y * ss) for (x, y) in top + bot], fill=cavity_dark)
        if ry_bot > 7:
            md.ellipse(((mx - rx * 0.65) * ss, (my + ry_bot * 0.18) * ss, (mx + rx * 0.65) * ss, (my + ry_bot * 0.88) * ss), fill=tongue_c)
        if show_teeth:
            t_pts = top[2:-2] + [(mx + rx * 0.72, my + 1.5), (mx - rx * 0.72, my + 1.5)]
            md.polygon([(x * ss, y * ss) for (x, y) in t_pts], fill=teeth_c)
        md.line([(x * ss, y * ss) for (x, y) in top], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve")
        md.line([(x * ss, y * ss) for (x, y) in bot], fill=(*ink_dark, 225), width=int(1.6 * ss), joint="curve")
        md.ellipse(((mx - 8) * ss, (my + ry_bot + 3.0) * ss, (mx + 8) * ss, (my + ry_bot + 6.0) * ss), fill=lip_sh)

    make_mouth("mouth_AA", lambda md, ss: draw_open_mouth(md, ss, 18.0, 4.5, 16.0, True))
    make_mouth("mouth_EE", lambda md, ss: draw_open_mouth(md, ss, 22.0, 3.0, 9.0, True))
    make_mouth("mouth_OO", lambda md, ss: draw_open_mouth(md, ss, 11.5, 5.5, 13.5, False))
    make_mouth("mouth_FV", lambda md, ss: draw_open_mouth(md, ss, 18.0, 2.0, 6.0, True))
    make_mouth("mouth_L", lambda md, ss: draw_open_mouth(md, ss, 16.5, 3.5, 11.0, True))
    make_mouth("mouth_surprised", lambda md, ss: draw_open_mouth(md, ss, 12.0, 5.0, 13.0, False))
    make_mouth("mouth_angry", lambda md, ss: (
        md.line([(x * ss, y * ss) for (x, y) in quad_bezier((mx - 19, my + 3.0), (mx, my - 2.5), (mx + 19, my + 3.0), 16)], fill=(*ink_dark, 255), width=int(2.2 * ss), joint="curve"),
    ))
    make_mouth("mouth_embarrassed", lambda md, ss: (
        md.line([(x * ss, y * ss) for (x, y) in quad_bezier((mx - 14, my + 1.5), (mx, my - 0.5), (mx + 14, my + 1.5), 16)], fill=(*ink_dark, 240), width=int(1.9 * ss), joint="curve"),
    ))
    make_mouth("mouth_tearful", lambda md, ss: draw_open_mouth(md, ss, 15.0, 2.0, 5.5, False))

    # 8. HAIR LAYERS (Segmented cleanly from adrian_bust_master.jpg!)
    is_hair = (lum < 125) & fg_mask & (np.arange(H)[:, None] < 275)
    # 8a. hair_front (crown + messy off-center wave bangs over left brow)
    hf_roi = poly_mask(H, W, [
        (305, 225), (305, 140), (355, 74), (432, 68), (510, 74), (560, 140), (560, 225),
        (525, 245), (500, 210), (470, 195), (435, 165), (410, 205), (365, 215), (335, 240)
    ], feather=0.6) > 0.3
    hf_mask = hf_roi & is_hair
    hf_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    hf_rgba[:, :, :3] = rgb
    hf_rgba[:, :, 3] = (smooth_alpha(hf_mask, 0.7) * 255).astype(np.uint8)
    save_part_cropped("hair_front", hf_rgba, manifest["parts"])

    # 8b. hair_side_l & hair_side_r (short tapered male sideburns/temples)
    sl_roi = poly_mask(H, W, [(310, 150), (358, 160), (356, 250), (334, 260), (306, 230)], feather=0.6) > 0.3
    sl_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    sl_rgba[:, :, :3] = rgb
    sl_rgba[:, :, 3] = (smooth_alpha(sl_roi & is_hair, 0.7) * 255).astype(np.uint8)
    save_part_cropped("hair_side_l", sl_rgba, manifest["parts"])

    sr_roi = poly_mask(H, W, [(506, 160), (558, 150), (562, 230), (534, 260), (508, 250)], feather=0.6) > 0.3
    sr_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    sr_rgba[:, :, :3] = rgb
    sr_rgba[:, :, 3] = (smooth_alpha(sr_roi & is_hair, 0.7) * 255).astype(np.uint8)
    save_part_cropped("hair_side_r", sr_rgba, manifest["parts"])

    # 8c. hair_back (tousled nape & crown backing)
    hb_im, hbd, ss = build_ss_canvas(W, H, ss=4)
    hbd.ellipse((322 * ss, 86 * ss, 542 * ss, 276 * ss), fill=(*hair_shadow, 255))
    # Subtle nape hair tufts tucked cleanly behind upper ears (no dark triangles under earlobes)
    hbd.polygon([(338 * ss, 232 * ss), (362 * ss, 232 * ss), (364 * ss, 276 * ss), (344 * ss, 272 * ss)], fill=(*hair_shadow, 255))
    hbd.polygon([(502 * ss, 232 * ss), (526 * ss, 232 * ss), (520 * ss, 272 * ss), (500 * ss, 276 * ss)], fill=(*hair_shadow, 255))
    save_part_cropped("hair_back", finish_ss(hb_im, W, H), manifest["parts"])

    # 9. TORSO SHIRT (`torso_blouse` slot) & NAVY CHORE JACKET (`cardigan` slot)
    # Shirt: central off-white crewneck tee from master
    shirt_roi = poly_mask(H, W, [(350, 412), (514, 412), (516, 1005), (348, 1005)], feather=1.0)
    shirt_alpha = shirt_roi * smooth_alpha(fg_mask, 0.5)
    shirt_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    shirt_rgba[:, :, :3] = rgb
    shirt_rgba[:, :, 3] = (np.clip(shirt_alpha, 0.0, 1.0) * 255).astype(np.uint8)
    save_part_cropped("torso_blouse", shirt_rgba, manifest["parts"])

    # Jacket + trousers body (excluding ONLY viewer-right/Adrian's left arm, keeping torso & trousers 100% solid!)
    arm_cutout = poly_mask(H, W, [
        (626, 475), (725, 475), (725, 1152), (618, 1152), (616, 860), (620, 680)
    ], feather=1.0)
    body_roi = poly_mask(H, W, [(135, 355), (725, 355), (725, 1152), (135, 1152)], feather=0.8)
    neck_hole = poly_mask(H, W, [(386, 350), (478, 350), (484, 424), (432, 444), (380, 424)], feather=1.0)
    card_alpha = body_roi * (1.0 - arm_cutout) * (1.0 - neck_hole) * smooth_alpha(fg_mask, 0.5)
    card_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    card_rgba[:, :, :3] = rgb
    card_rgba[:, :, 3] = (np.clip(card_alpha, 0.0, 1.0) * 255).astype(np.uint8)
    save_part_cropped("cardigan", card_rgba, manifest["parts"])

    # Subtle shadow overlay (`cardigan_pinch` slot) when Adrian raises hand holding photo
    cp_im, cpd, ss = build_ss_canvas(W, H, ss=4)
    sh_a = Image.new("L", (W * ss, H * ss), 0)
    ImageDraw.Draw(sh_a).ellipse((470 * ss, 560 * ss, 595 * ss, 695 * ss), fill=95)
    sh_a = sh_a.filter(ImageFilter.GaussianBlur(radius=16 * ss))
    sh_lay = Image.new("RGBA", (W * ss, H * ss), (18, 24, 38, 255))
    sh_lay.putalpha(sh_a)
    cp_im = Image.alpha_composite(cp_im, sh_lay)
    save_part_cropped("cardigan_pinch", finish_ss(cp_im, W, H), manifest["parts"])

    # 10. GESTURE ARM (Adrian's LEFT arm: navy sleeve + folded cuff + RECTANGULAR LEATHER WATCH + hand_library!)
    # 10a. arm_upper (segmented directly from master bust navy upper sleeve)
    au_poly = [(595, 455), (656, 438), (696, 478), (714, 725), (664, 748), (610, 738), (602, 575)]
    au_mask = poly_mask(H, W, au_poly, feather=1.0) * smooth_alpha(fg_mask, 0.5)
    au_rgba = np.zeros((H, W, 4), dtype=np.uint8)
    au_rgba[:, :, :3] = rgb
    au_rgba[:, :, 3] = (au_mask * 255).astype(np.uint8)
    save_part_cropped("arm_upper", au_rgba, manifest["parts"])

    # 10b. arm_fore (navy sleeve + neat folded cuff + forearm skin + signature RECTANGULAR LEATHER WATCH!)
    af_im, afd, ss = build_ss_canvas(W, H, ss=4)
    sl_l = cubic_bezier((618, 704), (616, 795), (616, 868), (618, 916), 20)
    sl_r = cubic_bezier((698, 704), (704, 795), (704, 868), (700, 916), 20)
    elb = quad_bezier((618, 704), (658, 682), (698, 704), 14)
    cuff_t = quad_bezier((700, 916), (659, 922), (618, 916), 14)
    afd.polygon([(x * ss, y * ss) for (x, y) in elb + sl_r + cuff_t + list(reversed(sl_l))], fill=(*jacket_base, 255))
    # Subtle navy sleeve shading
    afd.polygon([(x * ss, y * ss) for (x, y) in sl_l] + [((x + 20) * ss, y * ss) for (x, y) in reversed(sl_l)], fill=(*jacket_dark, 255))
    # Folded chore jacket cuff (y=904..948)
    cuff_poly = [(610, 904), (710, 904), (706, 948), (614, 948)]
    afd.polygon([(x * ss, y * ss) for (x, y) in cuff_poly], fill=(36, 46, 70, 255))
    afd.line([(610 * ss, 904 * ss), (710 * ss, 904 * ss), (706 * ss, 948 * ss), (614 * ss, 948 * ss), (610 * ss, 904 * ss)], fill=(*ink_dark, 255), width=int(2.4 * ss))
    afd.line([(x * ss, y * ss) for (x, y) in sl_l], fill=(*ink_dark, 255), width=int(2.4 * ss), joint="curve")
    afd.line([(x * ss, y * ss) for (x, y) in sl_r], fill=(*ink_dark, 255), width=int(2.4 * ss), joint="curve")
    # Bare wrist emerging from cuff (y=948..994)
    afd.polygon([(628 * ss, 948 * ss), (688 * ss, 948 * ss), (686 * ss, 994 * ss), (630 * ss, 994 * ss)], fill=(*skin_base, 255))
    afd.line([(628 * ss, 948 * ss), (630 * ss, 994 * ss)], fill=(*ink_dark, 255), width=int(2.2 * ss))
    afd.line([(688 * ss, 948 * ss), (686 * ss, 994 * ss)], fill=(*ink_dark, 255), width=int(2.2 * ss))
    # SIGNATURE RECTANGULAR DARK LEATHER WRISTWATCH (y=958..982)
    afd.rounded_rectangle((624 * ss, 960 * ss, 690 * ss, 978 * ss), radius=3 * ss, fill=(58, 42, 34, 255), outline=(*ink_dark, 255), width=int(2.0 * ss))
    # Rectangular silver/brushed-steel watch case & crisp ivory dial
    afd.rounded_rectangle((658 * ss, 954 * ss, 688 * ss, 984 * ss), radius=4 * ss, fill=(178, 182, 188, 255), outline=(*ink_dark, 255), width=int(2.0 * ss))
    afd.rounded_rectangle((663 * ss, 959 * ss, 683 * ss, 979 * ss), radius=2 * ss, fill=(238, 236, 228, 255), outline=(90, 92, 96, 255), width=int(1.2 * ss))
    # Watch hands (6:15!)
    afd.line([(673 * ss, 969 * ss), (673 * ss, 976 * ss)], fill=(45, 45, 50, 255), width=int(1.4 * ss))
    afd.line([(673 * ss, 969 * ss), (680 * ss, 969 * ss)], fill=(45, 45, 50, 255), width=int(1.2 * ss))
    save_part_cropped("arm_fore", finish_ss(af_im, W, H), manifest["parts"])

    # 10c. HAND (From permanent hand_library/adrian_holding_left.png aligned cleanly to wrist (658, 984)!)
    hand_H = H + 120
    wx, wy = 658.0, 984.0
    lib_manifest = json.loads((ROOT / "hand_library" / "manifest.json").read_text())
    lib_meta = lib_manifest["parts"]["adrian_holding_left"]
    lib_img = Image.open(ROOT / lib_meta["file"]).convert("RGBA")
    h_scale = 0.72
    lib_scaled = lib_img.resize((int(round(lib_img.width * h_scale)), int(round(lib_img.height * h_scale))), Image.Resampling.LANCZOS)
    ax, ay = lib_meta["wrist_anchor_local"]
    px = int(round(wx - ax * h_scale))
    py = int(round(wy - ay * h_scale))
    hand_canvas = Image.new("RGBA", (W, hand_H), (0, 0, 0, 0))
    hand_canvas.paste(lib_scaled, (px, py), lib_scaled)
    save_part_cropped("hand", np.array(hand_canvas, dtype=np.uint8), manifest["parts"])

    # Save parts_manifest.json
    (PARTS_DIR / "parts_manifest.json").write_text(json.dumps(manifest, indent=2))

    # =========================================================================
    # 11. DEDICATED BACK-OF-HEAD OTS PART (adrian_ots_back_head.png, 720x900)
    #     For Scene 1 Shot 1.4 over-the-shoulder framing past Adrian!
    # =========================================================================
    ow, oh = 720, 900
    ots_im, od, ss = build_ss_canvas(ow, oh, ss=2)
    # Broad deep-navy damp chore jacket left shoulder & upper back
    sh_pts = cubic_bezier((20, 890), (45, 620), (140, 500), (295, 455), 24) + \
             cubic_bezier((295, 455), (430, 445), (560, 510), (655, 680), 24) + \
             [(690, 890), (20, 890)]
    od.polygon([(x * ss, y * ss) for (x, y) in sh_pts], fill=(32, 42, 64, 255))
    # Darker damp rain sheen on top of shoulder + collar
    od.polygon([(140 * ss, 495 * ss), (295 * ss, 452 * ss), (445 * ss, 452 * ss), (520 * ss, 510 * ss), (310 * ss, 520 * ss)], fill=(24, 32, 50, 255))
    # Collar fold
    od.polygon([(220 * ss, 425 * ss), (445 * ss, 425 * ss), (465 * ss, 475 * ss), (205 * ss, 475 * ss)], fill=(38, 50, 74, 255))
    od.line([(x * ss, y * ss) for (x, y) in sh_pts[:-2]], fill=(20, 24, 34, 255), width=int(3.5 * ss), joint="curve")
    # Neck nape
    od.polygon([(275 * ss, 365 * ss), (405 * ss, 365 * ss), (420 * ss, 455 * ss), (260 * ss, 455 * ss)], fill=(*skin_shadow, 255))
    # Tousled dark espresso back-of-head hair silhouette
    head_pts = (
        cubic_bezier((210, 280), (190, 150), (260, 75), (345, 72), 20)
        + cubic_bezier((345, 72), (445, 70), (508, 150), (492, 278), 20)
        + cubic_bezier((492, 278), (475, 348), (435, 392), (395, 405), 16)
        + [(372, 392), (345, 408), (315, 390), (285, 402), (242, 368), (210, 280)]
    )
    od.polygon([(x * ss, y * ss) for (x, y) in head_pts], fill=(42, 33, 30, 255))
    # Soft cool-warm station rim highlight along right edge of Adrian's head & shoulder
    rim_pts = cubic_bezier((375, 76), (462, 92), (502, 175), (488, 286), 18)
    od.line([(x * ss, y * ss) for (x, y) in rim_pts], fill=(124, 98, 82, 195), width=int(7.0 * ss), joint="curve")
    od.line([(x * ss, y * ss) for (x, y) in head_pts], fill=(24, 18, 16, 255), width=int(3.2 * ss), joint="curve")
    ots_out = Image.fromarray(finish_ss(ots_im, ow, oh), "RGBA")
    ots_out.save(PARTS_DIR / "adrian_ots_back_head.png")

    # =========================================================================
    # 12. TRANSPARENT POLAROID PHOTO PROP CUTOUT (prop_polaroid_cutout.png)
    # =========================================================================
    pol_src = ROOT / "assets" / "prop_polaroid_photo.jpg"
    if pol_src.exists():
        pim = Image.open(pol_src).convert("RGB")
        parr = np.array(pim)
        # Background is pure black (#000000) -> extract Polaroid card cleanly!
        is_card = (parr[:, :, 0] > 18) | (parr[:, :, 1] > 18) | (parr[:, :, 2] > 18)
        is_card = ndimage.binary_fill_holes(is_card)
        ys, xs = np.where(is_card)
        p_rgba = np.zeros((parr.shape[0], parr.shape[1], 4), dtype=np.uint8)
        p_rgba[:, :, :3] = parr
        p_rgba[:, :, 3] = (smooth_alpha(is_card, 0.8) * 255).astype(np.uint8)
        crop_p = p_rgba[max(0, ys.min() - 4):min(parr.shape[0], ys.max() + 5),
                        max(0, xs.min() - 4):min(parr.shape[1], xs.max() + 5)]
        Image.fromarray(crop_p, "RGBA").save(PARTS_DIR / "prop_polaroid_cutout.png")
        print(f"Saved prop_polaroid_cutout.png: {crop_p.shape[1]}x{crop_p.shape[0]}")

    # Assemble neutral preview for instant visual check!
    z_order = [
        "hair_back", "neck", "torso_blouse", "cardigan",
        "arm_upper", "arm_fore", "hand",
        "ear_l", "ear_r", "face",
        "eye_white_l", "eye_white_r", "eye_iris_l", "eye_iris_r",
        "eyelid_lower_l", "eyelid_lower_r", "eyelid_upper_l", "eyelid_upper_r",
        "brow_l", "brow_r", "nose", "mouth_closed",
        "hair_side_l", "hair_side_r", "hair_front",
    ]
    assembled = Image.new("RGBA", (W, H), (242, 245, 250, 255))
    for nm in z_order:
        meta = manifest["parts"][nm]
        part_im = Image.open(ROOT / meta["file"]).convert("RGBA")
        ox, oy = meta["ox"], meta["oy"]
        if oy + part_im.height > H:
            part_im = part_im.crop((0, 0, part_im.width, H - oy))
        assembled.alpha_composite(part_im, (ox, oy))
    assembled.save(PARTS_DIR / "_assembled_neutral.png")
    print(f"Built {len(manifest['parts'])} Adrian rig parts + OTS + Polaroid cutout!")


if __name__ == "__main__":
    main()
