#!/usr/bin/env python3
"""
Onuronon Illustrated Graphic-Novel Body/Coat + Sleeve Rig Puppet Builder (v1.0)
===============================================================================
Pillar 2 studio pipeline: converts matching *Cosmos*-style illustrated torso
turnaround sheets (`Front 0° | 3/4 +45° | Profile +90°`) and articulated sleeve
sheets (`Upper Sleeve | Forearm Sleeve`) into crisp, infinitely scalable
multi-path `vtracer` SVG puppets with auto-calibrated joint pivots & seamless
joint-cap colors for `OnurononGlobalCharacter` (v10.0).

Supports ANY historical or modern character via:
  A) Two focused chroma-green sheets (recommended highest resolution!):
     --torso-sheet <3_view_torsos.png> --sleeve-sheet <2_part_sleeves.png>
  B) Individual cutouts:
     --torso-front <f.png> --torso-3q <tq.png> --torso-profile <p.png>
     --upper-sleeve <u.png> --forearm-sleeve <fa.png> [--chroma]

Outputs:
  - Individual clean `.svg` files per garment part
  - `<id>_body_rig_puppet.js` exporting `window.ONURONON_BODY_RIG_PUPPETS["<id>"]`
  - `<id>_body_rig_preview.png` annotated QA sheet showing every detected pivot!
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import cv2
from PIL import Image, ImageDraw
from scipy import ndimage

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from vectorize_character_parts import (
    chroma_key_green,
    crop_to_alpha,
    split_chroma_components,
    vectorize_rgba_to_svg,
)


def _row_span(alpha_mask: np.ndarray, y0_frac: float, y1_frac: float) -> Tuple[float, float, float]:
    """Return (x_left, x_right, x_center) across a vertical slice of a binary alpha mask."""
    h, w = alpha_mask.shape
    y0 = max(0, min(h - 1, int(round(h * y0_frac))))
    y1 = max(y0 + 1, min(h, int(round(h * y1_frac))))
    sub = alpha_mask[y0:y1, :]
    xs = np.where(sub)[1]
    if xs.size == 0:
        return 0.25 * w, 0.75 * w, 0.5 * w
    xl = float(np.percentile(xs, 2))
    xr = float(np.percentile(xs, 98))
    return xl, xr, 0.5 * (xl + xr)


def _sample_dominant_coat_hex(img_rgba: Image.Image) -> str:
    """Sample median mid-tone coat fabric color (excluding transparent pixels, white shirt & pure black ink)."""
    arr = np.array(img_rgba.convert("RGBA"))
    rgb = arr[:, :, :3].astype(np.float32)
    a = arr[:, :, 3] > 200
    lum = rgb.mean(axis=-1)
    fabric = a & (lum > 24.0) & (lum < 175.0)
    if int(fabric.sum()) < 50:
        fabric = a & (lum > 10.0) & (lum < 210.0)
    if int(fabric.sum()) < 10:
        return "#2c2824"
    med = np.median(rgb[fabric], axis=0)
    r, g, b = [int(np.clip(round(v), 0, 255)) for v in med]
    return f"#{r:02x}{g:02x}{b:02x}"


def _sample_dark_shadow_hex(img_rgba: Image.Image) -> str:
    arr = np.array(img_rgba.convert("RGBA"))
    rgb = arr[:, :, :3].astype(np.float32)
    a = arr[:, :, 3] > 200
    lum = rgb.mean(axis=-1)
    dark = a & (lum < 85.0)
    if int(dark.sum()) < 20:
        return "#141110"
    med = np.percentile(rgb[dark], 45, axis=0)
    r, g, b = [int(np.clip(round(v), 0, 255)) for v in med]
    return f"#{r:02x}{g:02x}{b:02x}"


def calibrate_torso_anchors(img_rgba: Image.Image, view_key: str) -> Dict[str, float]:
    """Extract neck opening, near/far shoulder sockets, and waist center from torso RGBA silhouette."""
    arr = np.array(img_rgba.convert("RGBA"))
    mask = arr[:, :, 3] > 140
    h, w = mask.shape

    # Top-band collar / neck center
    top_xl, top_xr, top_xc = _row_span(mask, 0.02, 0.14)
    # Shoulder bulge widest band (22%–38% down from collar top)
    sh_xl, sh_xr, sh_xc = _row_span(mask, 0.22, 0.38)
    sh_w = max(10.0, sh_xr - sh_xl)
    # Lower waist/hem center (80%–96%)
    _, _, hem_xc = _row_span(mask, 0.78, 0.96)

    # View-aware anatomical armhole socket placement so sleeves flush-mount cleanly!
    if view_key == "front":
        neck_x = top_xc
        near_sh_x = sh_xl + sh_w * 0.09
        far_sh_x = sh_xr - sh_w * 0.09
        near_sh_y_frac = 0.265
        far_sh_y_frac = 0.265
        neck_y_frac = 0.085
    elif view_key == "three_quarter":
        # Facing RIGHT (+45°): dark armhole center sits near left edge (`sh_xl + 0.16*sh_w`)
        neck_x = top_xc - (top_xr - top_xl) * 0.03
        near_sh_x = sh_xl + sh_w * 0.16
        far_sh_x = sh_xr - sh_w * 0.07
        near_sh_y_frac = 0.315
        far_sh_y_frac = 0.305
        neck_y_frac = 0.105
    else:  # profile (+90° facing RIGHT)
        neck_x = top_xc - (top_xr - top_xl) * 0.05
        near_sh_x = sh_xl + sh_w * 0.30
        far_sh_x = sh_xc + sh_w * 0.16
        near_sh_y_frac = 0.295
        far_sh_y_frac = 0.295
        neck_y_frac = 0.100

    collar_band_y = int(round(h * neck_y_frac))
    return {
        "neckAnchorXFrac": round(float(np.clip(neck_x / w, 0.20, 0.80)), 4),
        "neckAnchorYFrac": round(float(neck_y_frac), 4),
        "collarLipYFrac": round(float(min(0.24, (collar_band_y + 0.06 * h) / h)), 4),
        "nearShXFrac": round(float(np.clip(near_sh_x / w, 0.05, 0.92)), 4),
        "nearShYFrac": round(float(near_sh_y_frac), 4),
        "farShXFrac": round(float(np.clip(far_sh_x / w, 0.08, 0.95)), 4),
        "farShYFrac": round(float(far_sh_y_frac), 4),
        "waistXFrac": round(float(np.clip(hem_xc / w, 0.25, 0.75)), 4),
        "hemYFrac": 0.985,
        "aspectRatio": round(float(w / max(1, h)), 4),
        "coatMidHex": _sample_dominant_coat_hex(img_rgba),
        "coatDarkHex": _sample_dark_shadow_hex(img_rgba),
    }


def calibrate_sleeve_anchors(img_rgba: Image.Image, role: str) -> Dict[str, float]:
    """
    Extract exact shoulder/elbow/wrist pivot coordinates for a vertical sleeve cutout
    (pointing downward: rounded cap/elbow at top, elbow/cuff at bottom).
    """
    arr = np.array(img_rgba.convert("RGBA"))
    mask = arr[:, :, 3] > 140
    h, w = mask.shape

    top_xl, top_xr, top_xc = _row_span(mask, 0.04, 0.20)
    bot_xl, bot_xr, bot_xc = _row_span(mask, 0.80, 0.96)
    top_w = max(8.0, top_xr - top_xl)
    bot_w = max(8.0, bot_xr - bot_xl)

    # Inset pivots nicely inside the rounded sleeve cap so rotation sweeps smoothly with zero gap!
    if role == "upper_sleeve":
        top_y = min(h * 0.22, top_w * 0.44)
        bot_y = max(h * 0.78, h - bot_w * 0.42)
    else:  # forearm_sleeve
        top_y = min(h * 0.18, top_w * 0.40)
        bot_y = h * 0.90  # wrist center right where white shirt cuff exits!

    axis_dx = bot_xc - top_xc
    axis_dy = max(10.0, bot_y - top_y)
    axis_len = float(np.hypot(axis_dx, axis_dy))
    tilt_deg = float(np.degrees(np.arctan2(axis_dx, axis_dy)))

    return {
        "topPivotXFrac": round(float(top_xc / w), 4),
        "topPivotYFrac": round(float(top_y / h), 4),
        "botPivotXFrac": round(float(bot_xc / w), 4),
        "botPivotYFrac": round(float(bot_y / h), 4),
        "axisLenFrac": round(float(axis_len / h), 4),
        "tiltCorrectionDeg": round(float(tilt_deg), 2),
        "topWidthFrac": round(float(top_w / w), 4),
        "botWidthFrac": round(float(bot_w / w), 4),
        "coatMidHex": _sample_dominant_coat_hex(img_rgba),
        "coatDarkHex": _sample_dark_shadow_hex(img_rgba),
        "hasWhiteCuff": bool(role == "forearm_sleeve"),
    }


def _clean_split_sheet(sheet_path: Path, expected_count: int, min_area: int = 4500) -> List[Image.Image]:
    """Key chroma green and split into major disconnected garment parts, sorted left-to-right."""
    img = Image.open(sheet_path).convert("RGBA")
    comps = split_chroma_components(img, min_area=min_area)
    if len(comps) > expected_count:
        # Keep the `expected_count` largest parts by alpha pixel count, then restore left-to-right order!
        keyed_full = np.array(chroma_key_green(img))
        fg = ndimage.binary_closing(keyed_full[:, :, 3] > 128, iterations=2)
        labeled, n = ndimage.label(fg)
        blobs = []
        for idx in range(1, n + 1):
            m = labeled == idx
            area = int(m.sum())
            if area < min_area:
                continue
            ys, xs = np.where(m)
            x0, y0 = max(0, int(xs.min()) - 4), max(0, int(ys.min()) - 4)
            x1, y1 = min(keyed_full.shape[1], int(xs.max()) + 5), min(keyed_full.shape[0], int(ys.max()) + 5)
            sub = keyed_full[y0:y1, x0:x1].copy()
            sub[~m[y0:y1, x0:x1], 3] = 0
            blobs.append((area, x0, crop_to_alpha(Image.fromarray(sub, mode="RGBA"), pad=4)))
        blobs.sort(key=lambda b: b[0], reverse=True)
        blobs = sorted(blobs[:expected_count], key=lambda b: b[1])
        comps = [b[2] for b in blobs]
    return [crop_to_alpha(c, pad=4) for c in comps]


def _draw_cross(draw: ImageDraw.ImageDraw, x: float, y: float, r: int, color: Tuple[int, int, int, int], label: str) -> None:
    draw.line([(x - r, y), (x + r, y)], fill=color, width=3)
    draw.line([(x, y - r), (x, y + r)], fill=color, width=3)
    draw.ellipse([(x - 5, y - 5), (x + 5, y + 5)], outline=color, width=2)
    draw.text((x + 10, y - 10), label, fill=color)


def build_preview_sheet(
    torsos: Dict[str, Tuple[Image.Image, Dict]],
    sleeves: Dict[str, Tuple[Image.Image, Dict]],
    out_png: Path,
) -> None:
    tile_h = 460
    pad = 30
    items: List[Tuple[str, Image.Image, Dict, str]] = []
    for k in ["front", "three_quarter", "profile"]:
        if k in torsos:
            items.append((f"TORSO:{k.upper()}", torsos[k][0], torsos[k][1], "torso"))
    for k in ["upper_sleeve", "forearm_sleeve"]:
        if k in sleeves:
            items.append((k.upper(), sleeves[k][0], sleeves[k][1], "sleeve"))

    resized = []
    total_w = pad
    for title, im, meta, kind in items:
        sc = (tile_h - 90) / max(1, im.height)
        nw, nh = max(1, int(round(im.width * sc))), max(1, int(round(im.height * sc)))
        resized.append((title, im.resize((nw, nh), Image.Resampling.LANCZOS), meta, kind, sc))
        total_w += nw + pad

    canvas = Image.new("RGBA", (max(960, total_w), tile_h), (18, 22, 32, 255))
    draw = ImageDraw.Draw(canvas)
    # Alignment horizon guide lines
    draw.line([(0, 56), (canvas.width, 56)], fill=(56, 189, 248, 110), width=1)
    draw.line([(0, tile_h - 34), (canvas.width, tile_h - 34)], fill=(56, 189, 248, 110), width=1)

    x_cur = pad
    for title, im, meta, kind, sc in resized:
        y_top = (tile_h - 34) - im.height
        canvas.alpha_composite(im, (x_cur, y_top))
        draw.text((x_cur, 18), f"{title} ({im.width}x{im.height})", fill=(241, 245, 249, 255))
        if kind == "torso":
            _draw_cross(draw, x_cur + meta["neckAnchorXFrac"] * im.width, y_top + meta["neckAnchorYFrac"] * im.height, 12, (250, 204, 21, 255), "NECK")
            _draw_cross(draw, x_cur + meta["nearShXFrac"] * im.width, y_top + meta["nearShYFrac"] * im.height, 11, (56, 189, 248, 255), "N-SH")
            _draw_cross(draw, x_cur + meta["farShXFrac"] * im.width, y_top + meta["farShYFrac"] * im.height, 10, (248, 113, 113, 255), "F-SH")
        else:
            _draw_cross(draw, x_cur + meta["topPivotXFrac"] * im.width, y_top + meta["topPivotYFrac"] * im.height, 12, (56, 189, 248, 255), "TOP")
            _draw_cross(draw, x_cur + meta["botPivotXFrac"] * im.width, y_top + meta["botPivotYFrac"] * im.height, 12, (250, 204, 21, 255), "BOT")
            # Axis line
            draw.line([
                (x_cur + meta["topPivotXFrac"] * im.width, y_top + meta["topPivotYFrac"] * im.height),
                (x_cur + meta["botPivotXFrac"] * im.width, y_top + meta["botPivotYFrac"] * im.height),
            ], fill=(110, 247, 210, 180), width=2)
        x_cur += im.width + pad

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_png)


def _denoise_cel_rgba(img: Image.Image) -> Image.Image:
    """Edge-preserving bilateral smoothing to remove JPEG fabric speckle before vtracer spline tracing."""
    arr = np.array(img.convert("RGBA"))
    rgb = arr[:, :, :3]
    smooth = cv2.bilateralFilter(rgb, d=7, sigmaColor=28, sigmaSpace=28)
    out = arr.copy()
    out[:, :, :3] = smooth
    return Image.fromarray(out, mode="RGBA")


def _vectorize_part(img: Image.Image, out_svg: Path, upscale: float, layer_diff: int) -> Tuple[int, int, str]:
    clean_img = _denoise_cel_rgba(img)
    svg_text, vw, vh, inner_svg = vectorize_rgba_to_svg(
        clean_img,
        upscale=upscale,
        filter_speckle=14,
        color_precision=6,
        layer_difference=layer_diff,
        corner_threshold=58,
        length_threshold=4.4,
    )
    out_svg.write_text(svg_text, encoding="utf-8")
    return vw, vh, inner_svg


def main() -> None:
    ap = argparse.ArgumentParser(description="Build illustrated graphic-novel torso + articulated sleeve vector rig puppets.")
    ap.add_argument("--id", required=True, help="Character body rig ID (e.g. newton_body)")
    ap.add_argument("--out-dir", required=True, help="Output directory")
    ap.add_argument("--torso-sheet", default="", help="Single 3-view chroma-green torso sheet (Front | 3/4 | Profile)")
    ap.add_argument("--sleeve-sheet", default="", help="Single 2-part chroma-green sleeve sheet (Upper | Forearm)")
    ap.add_argument("--torso-front", default="", help="Separate front torso image")
    ap.add_argument("--torso-3q", default="", help="Separate 3/4 torso image")
    ap.add_argument("--torso-profile", default="", help="Separate profile torso image")
    ap.add_argument("--upper-sleeve", default="", help="Separate upper sleeve image")
    ap.add_argument("--forearm-sleeve", default="", help="Separate forearm sleeve image")
    ap.add_argument("--chroma", action="store_true", help="Remove #00FF00 chroma green background on separate images")
    ap.add_argument("--upscale", type=float, default=1.4, help="Lanczos upscale before vtracer trace (default 1.4)")
    ap.add_argument("--layer-diff", type=int, default=24, help="vtracer layer_difference (default 24 for silky cel wool coats)")
    ap.add_argument("--target-torso-h", type=float, default=2.22, help="Normalized torso height multiplier in H units (default 2.22H)")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_torsos: Dict[str, Image.Image] = {}
    if args.torso_sheet:
        parts = _clean_split_sheet(Path(args.torso_sheet), expected_count=3, min_area=5500)
        labels = ["front", "three_quarter", "profile"] if len(parts) >= 3 else (["front", "profile"] if len(parts) == 2 else ["front"])
        for k, im in zip(labels, parts):
            raw_torsos[k] = im
    else:
        for k, ps in [("front", args.torso_front), ("three_quarter", args.torso_3q), ("profile", args.torso_profile)]:
            if not ps:
                continue
            im = Image.open(ps).convert("RGBA")
            if args.chroma:
                im = chroma_key_green(im)
            raw_torsos[k] = crop_to_alpha(im, pad=4)

    raw_sleeves: Dict[str, Image.Image] = {}
    if args.sleeve_sheet:
        parts = _clean_split_sheet(Path(args.sleeve_sheet), expected_count=2, min_area=3500)
        if len(parts) < 2:
            raise RuntimeError(f"Expected 2 sleeves in {args.sleeve_sheet}, found {len(parts)}")
        raw_sleeves["upper_sleeve"] = parts[0]
        raw_sleeves["forearm_sleeve"] = parts[1]
    else:
        for k, ps in [("upper_sleeve", args.upper_sleeve), ("forearm_sleeve", args.forearm_sleeve)]:
            if not ps:
                continue
            im = Image.open(ps).convert("RGBA")
            if args.chroma:
                im = chroma_key_green(im)
            raw_sleeves[k] = crop_to_alpha(im, pad=4)

    if not raw_torsos and not raw_sleeves:
        raise ValueError("Provide --torso-sheet / --sleeve-sheet or individual garment images.")

    torso_bundle: Dict[str, Dict] = {}
    torso_preview: Dict[str, Tuple[Image.Image, Dict]] = {}
    for k, im in raw_torsos.items():
        meta = calibrate_torso_anchors(im, k)
        vw, vh, inner_svg = _vectorize_part(im, out_dir / f"{args.id}_torso_{k}.svg", args.upscale, args.layer_diff)
        entry = dict(meta, w=vw, h=vh, targetTorsoH=args.target_torso_h, innerSvg=inner_svg)
        torso_bundle[k] = entry
        torso_preview[k] = (im, entry)
        print(f"[body-rig] {args.id}/torso_{k}: {vw}x{vh} SVG ({len(inner_svg)//1024} KB), "
              f"neck=({meta['neckAnchorXFrac']},{meta['neckAnchorYFrac']}) coat={meta['coatMidHex']}")

    sleeve_bundle: Dict[str, Dict] = {}
    sleeve_preview: Dict[str, Tuple[Image.Image, Dict]] = {}
    for k, im in raw_sleeves.items():
        meta = calibrate_sleeve_anchors(im, k)
        vw, vh, inner_svg = _vectorize_part(im, out_dir / f"{args.id}_{k}.svg", args.upscale, args.layer_diff)
        entry = dict(meta, w=vw, h=vh, innerSvg=inner_svg)
        sleeve_bundle[k] = entry
        sleeve_preview[k] = (im, entry)
        print(f"[body-rig] {args.id}/{k}: {vw}x{vh} SVG ({len(inner_svg)//1024} KB), "
              f"axisLenFrac={meta['axisLenFrac']} tilt={meta['tiltCorrectionDeg']}° coat={meta['coatMidHex']}")

    puppet_obj = {
        "id": args.id,
        "torsos": torso_bundle,
        "sleeves": sleeve_bundle,
    }
    js_path = out_dir / f"{args.id}_body_rig_puppet.js"
    js_path.write_text(
        "// Auto-generated Illustrated Graphic-Novel Body/Coat + Sleeve Rig Puppet\n"
        "window.ONURONON_BODY_RIG_PUPPETS = window.ONURONON_BODY_RIG_PUPPETS || {};\n"
        f"window.ONURONON_BODY_RIG_PUPPETS[{json.dumps(args.id)}] = {json.dumps(puppet_obj, ensure_ascii=False)};\n",
        encoding="utf-8",
    )
    preview_path = out_dir / f"{args.id}_body_rig_preview.png"
    build_preview_sheet(torso_preview, sleeve_preview, preview_path)
    print(f"[body-rig] Wrote {js_path} ({js_path.stat().st_size//1024} KB) & {preview_path}")


if __name__ == "__main__":
    main()
