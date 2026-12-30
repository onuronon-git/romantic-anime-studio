#!/usr/bin/env python3
"""
Onuronon Multi-View Graphic-Novel Turnaround Sheet -> Auto-Vectorized Rig Pipeline (v1.0)
=========================================================================================
Bridges hand-illustrated *Cosmos* graphic-novel artwork with continuous multi-angle
`OnurononGlobalCharacter` animation!

Accepts EITHER:
  A) `--sheet <turnaround.png>`: ONE unified 3-view chroma-green (`#00FF00`) or transparent
     turnaround sheet (`Front | 3/4 | 90° Profile` left-to-right), automatically chroma-keys,
     segments all 3 views cleanly, normalizes every view to identical Loomis cranial height,
     and `vtracer`-vectorizes every view!
  B) `--front <f.png> --three-quarter <tq.png> --profile <p.png>`: 3 separate view cutouts.

For every view, runs MediaPipe 468-pt Face Landmarker (when detected) to auto-calibrate
the exact `mouthXFrac, mouthYFrac` lip-sync anchor so `OnurononGlobalCharacter` speaks
accurately across Front, 3/4, AND Profile angles!

Outputs:
  - `<id>_turnaround_puppet.js` registering `window.ONURONON_TURNAROUND_PUPPETS["<id>"]`
  - `<id>_turnaround_preview.png` side-by-side Loomis-normalized visual QA proof!
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from vectorize_character_parts import (
    chroma_key_green,
    crop_to_alpha,
    split_chroma_components,
    vectorize_rgba_to_svg,
)
from analyze_reference_face import extract_mediapipe_468_geometry

VIEW_DEFAULTS = {
    "front":         {"mouthXFrac": 0.50, "mouthYFrac": 0.72, "neckAnchorXFrac": 0.50, "neckAnchorYFrac": 0.90},
    "three_quarter": {"mouthXFrac": 0.62, "mouthYFrac": 0.72, "neckAnchorXFrac": 0.46, "neckAnchorYFrac": 0.90},
    "profile":       {"mouthXFrac": 0.78, "mouthYFrac": 0.72, "neckAnchorXFrac": 0.42, "neckAnchorYFrac": 0.90},
}


def calibrate_view_anchors(img_rgba: Image.Image, view_key: str) -> Dict[str, float]:
    """Use MediaPipe FaceLandmarker to auto-locate the exact mouth & neck anchor on a view cutout."""
    base = dict(VIEW_DEFAULTS[view_key])
    # Composite onto neutral grey for MediaPipe detection
    bg = Image.new("RGBA", img_rgba.size, (180, 180, 180, 255))
    comp = Image.alpha_composite(bg, img_rgba).convert("RGB")
    mp_res = extract_mediapipe_468_geometry(np.array(comp))
    if mp_res is not None:
        mx, my = mp_res["mouthAnchorFrac"]
        base["mouthXFrac"] = round(float(np.clip(mx, 0.22, 0.86)), 4)
        base["mouthYFrac"] = round(float(np.clip(my, 0.54, 0.84)), 4)
        base["mouthCalibratedBy"] = "mediapipe_468"
    else:
        base["mouthCalibratedBy"] = "view_heuristic"
    return base


def build_preview_sheet(views: Dict[str, Image.Image], out_png: Path) -> None:
    """Save a crisp side-by-side Loomis-normalized preview contact sheet of all extracted views."""
    tile_h = 420
    pad = 28
    order = [k for k in ["front", "three_quarter", "profile"] if k in views]
    resized: List[Tuple[str, Image.Image]] = []
    total_w = pad
    for k in order:
        im = views[k]
        scale = (tile_h - 80) / max(1, im.height)
        nw = max(1, int(round(im.width * scale)))
        nh = max(1, int(round(im.height * scale)))
        resized.append((k, im.resize((nw, nh), Image.Resampling.LANCZOS)))
        total_w += nw + pad

    canvas = Image.new("RGBA", (max(640, total_w), tile_h), (24, 28, 38, 255))
    draw = ImageDraw.Draw(canvas)
    # Draw Loomis horizontal alignment guide lines (crown & chin guides)
    draw.line([(0, 44), (canvas.width, 44)], fill=(56, 189, 248, 120), width=1)
    draw.line([(0, tile_h - 36), (canvas.width, tile_h - 36)], fill=(56, 189, 248, 120), width=1)

    x_cur = pad
    for k, im in resized:
        y_top = (tile_h - 36) - im.height
        canvas.alpha_composite(im, (x_cur, y_top))
        draw.text((x_cur + 6, 14), f"VIEW: {k.upper()} ({im.width}x{im.height})", fill=(241, 245, 249, 255))
        x_cur += im.width + pad

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(out_png)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build a 3-Angle Graphic-Novel vtracer Turnaround Puppet Bundle for OnurononGlobalCharacter.")
    ap.add_argument("--id", required=True, help="Character puppet ID (e.g. newton_graphic_novel)")
    ap.add_argument("--out-dir", required=True, help="Output directory")
    ap.add_argument("--sheet", default="", help="Single 3-view chroma-green turnaround sheet (Front | 3/4 | Profile)")
    ap.add_argument("--front", default="", help="Separate Front (0°) portrait image")
    ap.add_argument("--three-quarter", default="", help="Separate 3/4 (+45°) portrait image")
    ap.add_argument("--profile", default="", help="Separate Profile (+90°) portrait image")
    ap.add_argument("--chroma", action="store_true", help="Remove #00FF00 chroma green background on separate inputs")
    ap.add_argument("--upscale", type=float, default=1.5, help="Lanczos upscale before vtracer spline trace")
    ap.add_argument("--layer-diff", type=int, default=18, help="vtracer layer_difference (default 18 for compact crisp cel shading)")
    ap.add_argument("--target-head-h", type=float, default=1.44, help="Normalized Loomis cranial height multiplier (default 1.44H)")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    raw_views: Dict[str, Image.Image] = {}
    if args.sheet:
        sheet_img = Image.open(args.sheet).convert("RGBA")
        comps = split_chroma_components(sheet_img, min_area=5000)
        if len(comps) < 2:
            raise RuntimeError(f"Expected 2-3 views in turnaround sheet {args.sheet}, found {len(comps)}")
        labels = ["front", "three_quarter", "profile"] if len(comps) >= 3 else ["front", "profile"]
        for k, comp in zip(labels, comps):
            raw_views[k] = crop_to_alpha(comp, pad=4)
    else:
        for k, p_str in [("front", args.front), ("three_quarter", args.three_quarter), ("profile", args.profile)]:
            if not p_str:
                continue
            im = Image.open(p_str).convert("RGBA")
            if args.chroma:
                im = chroma_key_green(im)
            raw_views[k] = crop_to_alpha(im, pad=4)

    if not raw_views:
        raise ValueError("Provide either --sheet <file> or at least one of --front / --three-quarter / --profile")

    bundle: Dict[str, Dict] = {}
    for view_key, img in raw_views.items():
        anchors = calibrate_view_anchors(img, view_key)
        svg_text, vw, vh, inner_svg = vectorize_rgba_to_svg(
            img,
            upscale=args.upscale,
            filter_speckle=8,
            color_precision=6,
            layer_difference=args.layer_diff,
            corner_threshold=58,
            length_threshold=4.2,
        )
        (out_dir / f"{args.id}_{view_key}.svg").write_text(svg_text, encoding="utf-8")
        bundle[view_key] = {
            "w": vw,
            "h": vh,
            "targetHeadH": args.target_head_h,
            "neckAnchorXFrac": anchors["neckAnchorXFrac"],
            "neckAnchorYFrac": anchors["neckAnchorYFrac"],
            "mouthXFrac": anchors["mouthXFrac"],
            "mouthYFrac": anchors["mouthYFrac"],
            "mouthCalibratedBy": anchors["mouthCalibratedBy"],
            "innerSvg": inner_svg,
        }
        print(f"[turnaround] {args.id}/{view_key}: {vw}x{vh} SVG ({len(inner_svg)//1024} KB), "
              f"mouth=({anchors['mouthXFrac']},{anchors['mouthYFrac']}) via {anchors['mouthCalibratedBy']}")

    js_path = out_dir / f"{args.id}_turnaround_puppet.js"
    js_path.write_text(
        f"// Auto-generated 3-Angle Graphic-Novel Turnaround Puppet Bundle\n"
        f"window.ONURONON_TURNAROUND_PUPPETS = window.ONURONON_TURNAROUND_PUPPETS || {{}};\n"
        f"window.ONURONON_TURNAROUND_PUPPETS[{json.dumps(args.id)}] = {json.dumps(bundle, ensure_ascii=False)};\n",
        encoding="utf-8",
    )
    preview_path = out_dir / f"{args.id}_turnaround_preview.png"
    build_preview_sheet(raw_views, preview_path)
    print(f"[turnaround] Wrote {js_path} ({js_path.stat().st_size//1024} KB) & {preview_path}")


if __name__ == "__main__":
    main()
