"""Onuronon 2D Rig Asset Extractor v2.0 — Auto-Component Sprite Slicer, De-Spill, Rim-Light & Shadow Generator.

Modes:
  - single          : Key & crop one painted prop/character cutout (+ optional rim-light & cast shadow).
  - grid            : Slice an RxC uniform grid sprite sheet (--grid 2x3).
  - auto-components : Connected-component segmentation (via SciPy) that automatically detects and
                      extracts every separate painted body part / limb / hair-lock / prop from an
                      ungridded AI sprite sheet, writing individual transparent PNGs + `rig_manifest.json`!

Usage examples:
  # Auto-slice an ungridded painted character sheet (head, torso, arms, hands, props) + manifest:
  python .agents/skills/onuronon-video/scripts/extract_cutout_layers.py ^
    --input assets/character_rig_sheet.jpg --outdir assets/rig --mode auto-components --bg auto --rim-light left --shadow

  # Single painted cutout with zero green halo:
  python .agents/skills/onuronon-video/scripts/extract_cutout_layers.py ^
    --input assets/quill_arm.jpg --outdir assets/rig --name quill_arm --bg auto --tol 78 --rim-light left
"""

import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage


def detect_bg_color(arr: np.ndarray) -> np.ndarray:
    corners = np.concatenate([
        arr[:14, :14].reshape(-1, 3),
        arr[:14, -14:].reshape(-1, 3),
        arr[-14:, :14].reshape(-1, 3),
        arr[-14:, -14:].reshape(-1, 3),
    ], axis=0)
    return np.median(corners, axis=0)


def key_background(img: Image.Image, bg_mode: str = "auto", tol: float = 68.0, feather: float = 1.1) -> Image.Image:
    rgb = np.array(img.convert("RGB"), dtype=np.float32)
    if bg_mode == "green":
        bg = np.array([0.0, 255.0, 68.0], dtype=np.float32)
    elif bg_mode == "white":
        bg = np.array([255.0, 255.0, 255.0], dtype=np.float32)
    else:
        bg = detect_bg_color(rgb)

    dist = np.linalg.norm(rgb - bg[None, None, :], axis=2)
    lo, hi = tol * 0.65, tol * 1.35
    alpha = np.clip((dist - lo) / max(1.0, hi - lo), 0.0, 1.0)

    # Chroma green de-spill & JPEG halo elimination (clamps green edge rings to dark ink #0b0d10)
    if bg[1] > bg[0] + 35 and bg[1] > bg[2] + 35:
        green_excess = rgb[:, :, 1] - np.maximum(rgb[:, :, 0], rgb[:, :, 2])
        fringe_mask = (green_excess > 8.0) & (alpha < 0.98)
        rgb[fringe_mask] = np.array([11.0, 13.0, 16.0], dtype=np.float32)
        spill = np.maximum(0.0, green_excess)
        rgb[:, :, 1] = np.maximum(0.0, rgb[:, :, 1] - spill * 1.15)

    alpha_img = Image.fromarray((alpha * 255).astype(np.uint8), mode="L")
    alpha_img = alpha_img.filter(ImageFilter.MinFilter(3))
    if feather > 0:
        alpha_img = alpha_img.filter(ImageFilter.GaussianBlur(radius=feather))

    out = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), np.array(alpha_img)])
    return Image.fromarray(out, mode="RGBA")


def make_rim_light(rgba: Image.Image, direction: str = "left", width_px: int = 4, color=(255, 158, 44)) -> Image.Image:
    arr = np.array(rgba)
    alpha = arr[:, :, 3].astype(np.float32) / 255.0
    h, w = alpha.shape

    def shift_alpha(sx, sy):
        shifted = np.zeros_like(alpha)
        src_x0, src_x1 = max(0, -sx), min(w, w - sx)
        dst_x0, dst_x1 = max(0, sx), min(w, w + sx)
        src_y0, src_y1 = max(0, -sy), min(h, h - sy)
        dst_y0, dst_y1 = max(0, sy), min(h, h + sy)
        shifted[dst_y0:dst_y1, dst_x0:dst_x1] = alpha[src_y0:src_y1, src_x0:src_x1]
        return shifted

    if direction == "all":
        rim_alpha = np.clip(
            alpha - np.minimum.reduce([shift_alpha(width_px, 0), shift_alpha(-width_px, 0), shift_alpha(0, width_px), shift_alpha(0, -width_px)]),
            0.0, 1.0
        ) * alpha
    else:
        sx = width_px if direction == "left" else (-width_px if direction == "right" else 0)
        sy = width_px if direction == "top" else 0
        rim_alpha = np.clip(alpha - shift_alpha(sx, sy), 0.0, 1.0) * alpha

    rim_rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rim_rgba[:, :, 0], rim_rgba[:, :, 1], rim_rgba[:, :, 2] = color
    rim_rgba[:, :, 3] = (rim_alpha * 235).astype(np.uint8)
    return Image.fromarray(rim_rgba, mode="RGBA").filter(ImageFilter.GaussianBlur(radius=0.8))


def make_contact_shadow(rgba: Image.Image, blur_px: float = 8.0, opacity: float = 0.48) -> Image.Image:
    arr = np.array(rgba)
    h, w, _ = arr.shape
    sh = np.zeros((h, w, 4), dtype=np.uint8)
    sh[:, :, 0], sh[:, :, 1], sh[:, :, 2] = (8, 6, 4)
    sh[:, :, 3] = (arr[:, :, 3].astype(np.float32) * opacity).astype(np.uint8)
    return Image.fromarray(sh, mode="RGBA").filter(ImageFilter.GaussianBlur(radius=blur_px))


def save_part(rgba: Image.Image, outdir: Path, name: str, rim_dir: str, with_shadow: bool, src_bbox):
    out_p = outdir / f"{name}.png"
    rgba.save(out_p)
    arr = np.array(rgba)
    ys, xs = np.where(arr[:, :, 3] > 128)
    cx = float(np.mean(xs)) if len(xs) else rgba.width / 2.0
    cy = float(np.mean(ys)) if len(ys) else rgba.height / 2.0

    entry = {
        "name": name,
        "file": out_p.name,
        "width": rgba.width,
        "height": rgba.height,
        "source_bbox": [int(v) for v in src_bbox],
        "center_of_mass": [round(cx, 1), round(cy, 1)],
        "suggested_pivot_top": [round(cx, 1), round(rgba.height * 0.14, 1)],
    }
    if rim_dir != "none":
        rim_p = outdir / f"{name}_rim.png"
        make_rim_light(rgba, direction=rim_dir).save(rim_p)
        entry["rim_file"] = rim_p.name
    if with_shadow:
        sh_p = outdir / f"{name}_shadow.png"
        make_contact_shadow(rgba).save(sh_p)
        entry["shadow_file"] = sh_p.name
    print(f"[OK] Saved {out_p.name} ({rgba.width}x{rgba.height})")
    return entry


def main():
    ap = argparse.ArgumentParser(description="Onuronon 2D Rig Asset Extractor v2.0")
    ap.add_argument("--input", required=True, help="Input painted character/prop sheet")
    ap.add_argument("--outdir", required=True, help="Output directory for transparent PNG rig parts")
    ap.add_argument("--name", default=None, help="Base name for outputs")
    ap.add_argument("--mode", choices=["single", "grid", "auto-components"], default="single")
    ap.add_argument("--bg", choices=["auto", "green", "white"], default="auto")
    ap.add_argument("--tol", type=float, default=72.0, help="Color-key tolerance")
    ap.add_argument("--grid", default=None, help="RxC grid slice (implies --mode grid), e.g. 2x2")
    ap.add_argument("--min-area", type=int, default=1800, help="Min pixel area for auto-components mode")
    ap.add_argument("--pad", type=int, default=4, help="Padding px around auto-cropped parts")
    ap.add_argument("--rim-light", choices=["none", "left", "right", "top", "all"], default="none")
    ap.add_argument("--shadow", action="store_true", help="Also export soft contact shadow PNG")
    args = ap.parse_args()

    inp = Path(args.input)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stem = args.name or inp.stem
    mode = "grid" if args.grid else args.mode

    img = Image.open(inp)
    rgba = key_background(img, bg_mode=args.bg, tol=args.tol)
    manifest = {"source": str(inp), "mode": mode, "parts": []}

    if mode == "grid":
        rows, cols = [int(v) for v in args.grid.lower().split("x")]
        w, h = rgba.size
        cw, ch = w // cols, h // rows
        idx = 0
        for r in range(rows):
            for c in range(cols):
                cell = rgba.crop((c * cw, r * ch, (c + 1) * cw, (r + 1) * ch))
                bbox = cell.getbbox()
                if bbox:
                    cropped = cell.crop(bbox)
                    abs_bbox = (c * cw + bbox[0], r * ch + bbox[1], c * cw + bbox[2], r * ch + bbox[3])
                    manifest["parts"].append(save_part(cropped, outdir, f"{stem}_part{idx:02d}", args.rim_light, args.shadow, abs_bbox))
                idx += 1

    elif mode == "auto-components":
        arr = np.array(rgba)
        mask = arr[:, :, 3] > 60
        # Slight binary closing merges hairline ink gaps inside one body part without merging separate limbs
        closed = ndimage.binary_closing(mask, iterations=2)
        labeled, n_comp = ndimage.label(closed)
        slices = ndimage.find_objects(labeled)

        found = []
        for cid, sl in enumerate(slices, start=1):
            if sl is None:
                continue
            area = int(np.sum(labeled[sl] == cid))
            if area < args.min_area:
                continue
            y0, y1 = max(0, sl[0].start - args.pad), min(arr.shape[0], sl[0].stop + args.pad)
            x0, x1 = max(0, sl[1].start - args.pad), min(arr.shape[1], sl[1].stop + args.pad)
            found.append((y0 // 120, x0, cid, (x0, y0, x1, y1), area))

        # Sort left-to-right, top-to-bottom cleanly
        found.sort(key=lambda item: (item[0], item[1]))
        for idx, (_, _, cid, (x0, y0, x1, y1), _) in enumerate(found):
            sub_arr = arr[y0:y1, x0:x1].copy()
            comp_mask = (labeled[y0:y1, x0:x1] == cid)
            sub_arr[~comp_mask, 3] = 0
            part_img = Image.fromarray(sub_arr, mode="RGBA")
            manifest["parts"].append(save_part(part_img, outdir, f"{stem}_part{idx:02d}", args.rim_light, args.shadow, (x0, y0, x1, y1)))

    else:
        bbox = rgba.getbbox() or (0, 0, rgba.width, rgba.height)
        cropped = rgba.crop(bbox)
        manifest["parts"].append(save_part(cropped, outdir, f"{stem}_cutout", args.rim_light, args.shadow, bbox))

    manifest_p = outdir / f"{stem}_rig_manifest.json"
    manifest_p.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[OK] Wrote rig manifest: {manifest_p} ({len(manifest['parts'])} part(s))")


if __name__ == "__main__":
    main()
