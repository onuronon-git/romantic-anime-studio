#!/usr/bin/env python3
"""
Onuronon Graphic-Novel Portrait & Rig-Part SVG Vectorizer (v1.0)
================================================================
Converts transparent-alpha or chroma-keyed 2D cel-shaded graphic-novel character
parts (heads, torsos, articulated arms, props) into crisp, infinitely scalable
multi-path SVG vectors via `vtracer`, preserving exact historical portrait
likenesses (e.g. Isaac Newton, Marie Curie) for mounting onto `OnurononVector2D`
2-bone IK SVG skeletal rigs inside After-Effects-style multi-layer vector scenes.

Outputs:
  - Individual clean `.svg` files (with normalized `viewBox` and stripped outer XML)
  - Optional `--bundle-js <path>` exporting `window.ONURONON_VECTOR_PARTS = { name: { w, h, innerSvg } }`
    for zero-CORS instant mounting inside HyperFrames / Remotion / browser rigs.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image
from scipy import ndimage
import vtracer


def chroma_key_green(img_rgba: Image.Image, green_thresh: float = 42.0, spill: float = 0.85) -> Image.Image:
    """Remove solid chroma-key green (#00FF00) background with clean de-spill."""
    arr = np.array(img_rgba.convert("RGBA"), dtype=np.float32)
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    green_dom = g - np.maximum(r, b)

    # Seed background from border pixels with strong green dominance
    bg_cand = (green_dom > green_thresh) & (g > 110.0)
    labeled, _ = ndimage.label(bg_cand)
    border_labels = set()
    border_labels.update(labeled[0, :].tolist())
    border_labels.update(labeled[-1, :].tolist())
    border_labels.update(labeled[:, 0].tolist())
    border_labels.update(labeled[:, -1].tolist())
    border_labels.discard(0)

    bg_mask = np.isin(labeled, list(border_labels))
    # Dilate 1px into anti-aliased fringe and de-spill remaining edge pixels
    fringe = ndimage.binary_dilation(bg_mask, iterations=2) & (~bg_mask)

    out_a = a.copy()
    out_a[bg_mask] = 0.0

    # Soft alpha on green fringe
    fringe_alpha = np.clip(1.0 - (green_dom[fringe] / 65.0), 0.0, 1.0)
    out_a[fringe] = np.minimum(out_a[fringe], fringe_alpha * 255.0)

    # De-spill green channel near border
    spill_mask = (green_dom > 8.0) & (~bg_mask)
    max_rb = np.maximum(r[spill_mask], b[spill_mask])
    g[spill_mask] = g[spill_mask] - spill * np.maximum(0.0, g[spill_mask] - max_rb)

    # Hard threshold low-alpha halo pixels so vtracer produces razor-sharp ink edges
    out_a[out_a < 150.0] = 0.0
    out_a[out_a >= 150.0] = 255.0

    out = np.stack([np.clip(r, 0, 255), np.clip(g, 0, 255), np.clip(b, 0, 255), out_a], axis=-1).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def crop_to_alpha(img_rgba: Image.Image, pad: int = 4) -> Image.Image:
    """Tightly crop an RGBA image to its non-transparent bounding box."""
    arr = np.array(img_rgba.convert("RGBA"))
    ys, xs = np.where(arr[:, :, 3] > 20)
    if len(xs) == 0:
        return img_rgba
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(arr.shape[1], int(xs.max()) + 1 + pad)
    y1 = min(arr.shape[0], int(ys.max()) + 1 + pad)
    return img_rgba.crop((x0, y0, x1, y1))


def split_chroma_components(img_rgba: Image.Image, min_area: int = 4000) -> List[Image.Image]:
    """Key chroma green and return each major disconnected body part sorted left-to-right."""
    keyed = chroma_key_green(img_rgba)
    arr = np.array(keyed)
    fg = arr[:, :, 3] > 128
    # Close tiny gaps inside thin ink outlines
    fg_closed = ndimage.binary_closing(fg, iterations=2)
    labeled, n = ndimage.label(fg_closed)
    parts: List[Tuple[int, Image.Image]] = []
    for idx in range(1, n + 1):
        mask = labeled == idx
        if int(mask.sum()) < min_area:
            continue
        ys, xs = np.where(mask)
        x0, y0 = max(0, int(xs.min()) - 4), max(0, int(ys.min()) - 4)
        x1, y1 = min(arr.shape[1], int(xs.max()) + 5), min(arr.shape[0], int(ys.max()) + 5)
        sub = arr[y0:y1, x0:x1].copy()
        sub_mask = mask[y0:y1, x0:x1]
        sub[~sub_mask, 3] = 0
        parts.append((x0, Image.fromarray(sub, mode="RGBA")))
    parts.sort(key=lambda item: item[0])
    return [p for _, p in parts]


def clean_alpha_for_vector(img_rgba: Image.Image, upscale: float = 1.0) -> Image.Image:
    """Clean semi-transparent halos & optionally upscale Lanczos for smooth SVG splines."""
    img = crop_to_alpha(img_rgba.convert("RGBA"), pad=4)
    if upscale > 1.01:
        nw = int(round(img.width * upscale))
        nh = int(round(img.height * upscale))
        img = img.resize((nw, nh), Image.Resampling.LANCZOS)
    arr = np.array(img)
    # Crisp ink edges: snap semi-transparent anti-alias halos cleanly
    alpha = arr[:, :, 3]
    arr[alpha < 140, 3] = 0
    arr[alpha >= 140, 3] = 255
    # Zero RGB on fully transparent pixels so vtracer ignores them completely
    arr[arr[:, :, 3] == 0, :3] = 0
    return Image.fromarray(arr, mode="RGBA")


def vectorize_rgba_to_svg(
    img_rgba: Image.Image,
    upscale: float = 2.0,
    filter_speckle: int = 6,
    color_precision: int = 6,
    layer_difference: int = 16,
    corner_threshold: int = 58,
    length_threshold: float = 4.0,
) -> Tuple[str, int, int, str]:
    """Trace a transparent RGBA character part into a crisp multi-path SVG."""
    clean = clean_alpha_for_vector(img_rgba, upscale=upscale)
    w, h = clean.size
    cfg = vtracer.Config(
        clustering="color-cluster",
        hierarchical="stacked",
        mode="spline",
        filter_speckle=filter_speckle,
        color_precision=color_precision,
        layer_difference=layer_difference,
        corner_threshold=corner_threshold,
        length_threshold=length_threshold,
        splice_threshold=45,
        path_precision=2,
        optimize=1,
    )
    svg_text = cfg.convert_pixels(clean.tobytes(), w, h)

    # Ensure clean viewBox and strip XML prolog for easy DOM injection
    svg_clean = re.sub(r"<\?xml[^>]*\?>\s*", "", svg_text).strip()
    if "viewBox=" not in svg_clean:
        svg_clean = svg_clean.replace(
            f'width="{w}" height="{h}"',
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}"',
            1,
        )
    # Extract inner markup (<path .../> elements) for zero-overhead SVG <g> mounting
    m = re.search(r"<svg[^>]*>(.*)</svg>", svg_clean, flags=re.DOTALL)
    inner_svg = m.group(1).strip() if m else ""
    return svg_clean, w, h, inner_svg


def write_js_bundle(parts_meta: Dict[str, Dict], bundle_path: Path) -> None:
    bundle_path.parent.mkdir(parents=True, exist_ok=True)
    js = (
        "// Auto-generated by Onuronon vectorize_character_parts.py\n"
        "window.ONURONON_VECTOR_PARTS = Object.assign(window.ONURONON_VECTOR_PARTS || {}, "
        + json.dumps(parts_meta, ensure_ascii=False)
        + ");\n"
    )
    bundle_path.write_text(js, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Vectorize 2D graphic-novel character parts into crisp multi-path SVGs.")
    ap.add_argument("--input", required=True, help="Input PNG/JPG file (transparent PNG or chroma-green sprite sheet)")
    ap.add_argument("--out-dir", required=True, help="Output directory for .svg files")
    ap.add_argument("--prefix", required=True, help="Asset name prefix (e.g. newton_head)")
    ap.add_argument("--chroma", action="store_true", help="Remove #00FF00 chroma green background")
    ap.add_argument("--split", action="store_true", help="Split chroma sheet into left-to-right components")
    ap.add_argument("--names", default="", help="Comma-separated names for split components (e.g. upper_arm,forearm)")
    ap.add_argument("--upscale", type=float, default=2.0, help="Lanczos upscale before spline tracing (default 2.0)")
    ap.add_argument("--layer-diff", type=int, default=16, help="vtracer layer_difference (lower = more cel shades)")
    ap.add_argument("--bundle-js", default="", help="Optional JS bundle output path to append/create")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    src = Image.open(args.input).convert("RGBA")

    items: List[Tuple[str, Image.Image]] = []
    if args.split:
        comps = split_chroma_components(src)
        custom_names = [n.strip() for n in args.names.split(",") if n.strip()]
        for i, comp in enumerate(comps):
            nm = custom_names[i] if i < len(custom_names) else f"{args.prefix}_{i:02d}"
            items.append((nm, comp))
    else:
        img = chroma_key_green(src) if args.chroma else src
        items.append((args.prefix, img))

    bundle_data: Dict[str, Dict] = {}
    bundle_path = Path(args.bundle_js) if args.bundle_js else None
    if bundle_path and bundle_path.exists():
        raw = bundle_path.read_text(encoding="utf-8")
        m = re.search(r"\{\s*\"[\s\S]*\}", raw)
        if m:
            try:
                bundle_data = json.loads(m.group(0))
            except Exception:
                bundle_data = {}

    for name, pil_img in items:
        svg_text, w, h, inner = vectorize_rgba_to_svg(
            pil_img, upscale=args.upscale, layer_difference=args.layer_diff
        )
        svg_path = out_dir / f"{name}.svg"
        svg_path.write_text(svg_text, encoding="utf-8")
        path_count = inner.count("<path")
        print(f"[vtracer] {name}: {w}x{h} -> {svg_path.name} ({path_count} vector paths, {len(svg_text)//1024} KB)")
        bundle_data[name] = {"w": w, "h": h, "paths": path_count, "innerSvg": inner}

    if bundle_path:
        write_js_bundle(bundle_data, bundle_path)
        print(f"[bundle] Updated {bundle_path} ({len(bundle_data)} vectorized parts)")


if __name__ == "__main__":
    main()
