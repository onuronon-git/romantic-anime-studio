#!/usr/bin/env python3
"""
Builds Adrian's Phase-1 Rig-Derived Expression & Viseme Sheet from his approved
illustrated turnaround front portrait (`adrian_turnaround_sheet.png`).
Honestly labelled as Phase-1 Rig-Derived Placeholder Overlays (Nano Banana HTTP 503 fallback)
so face/hair/palette remain 100% locked to the approved turnaround.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent
TURN_PATH = REPO_ROOT / "universe" / "characters" / "adrian" / "adrian_turnaround_sheet.png"
OUT_PATH = REPO_ROOT / "universe" / "characters" / "adrian" / "adrian_expression_viseme_sheet.png"
ASSETS_OUT = REPO_ROOT / "episodes" / "episode_001" / "assets" / "adrian_expression_viseme_sheet.png"


def make_expression_cell(base_head: Image.Image, expr: str) -> Image.Image:
    im = base_head.copy().convert("RGBA")
    w, h = im.size
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov, "RGBA")

    # Anchor coordinates matched precisely to Adrian's front turnaround portrait crop
    lx, rx = int(w * 0.442), int(w * 0.558)
    by = int(h * 0.320)
    ey = int(h * 0.372)
    mx, my = int(w * 0.500), int(h * 0.482)
    skin = (242, 214, 194, 255)
    ink = (42, 31, 27, 255)

    def clear_mouth():
        d.ellipse([mx - 12, my - 6, mx + 12, my + 8], fill=skin)

    def clear_brows():
        d.rectangle([lx - 14, by - 7, lx + 12, by + 6], fill=skin)
        d.rectangle([rx - 12, by - 7, rx + 14, by + 6], fill=skin)

    if expr == "Gentle Smile":
        clear_mouth()
        d.arc([mx - 10, my - 7, mx + 10, my + 5], 15, 165, fill=ink, width=2)
    elif expr == "Genuine Laugh":
        clear_mouth()
        for ex in (lx, rx):
            d.ellipse([ex - 11, ey - 7, ex + 11, ey + 7], fill=skin)
            d.arc([ex - 10, ey - 5, ex + 10, ey + 7], 195, 345, fill=ink, width=2)
        d.chord([mx - 12, my - 5, mx + 12, my + 10], 0, 180, fill=(145, 68, 64, 255), outline=ink, width=2)
        d.line([(mx - 11, my - 1), (mx + 11, my - 1)], fill=(250, 248, 246, 255), width=2)
    elif expr == "Shy / Slight Blush":
        clear_mouth()
        bl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bl, "RGBA")
        bd.ellipse([lx - 16, ey + 10, lx + 8, ey + 24], fill=(235, 125, 125, 115))
        bd.ellipse([rx - 8, ey + 10, rx + 16, ey + 24], fill=(235, 125, 125, 115))
        bl = bl.filter(ImageFilter.GaussianBlur(radius=4))
        ov = Image.alpha_composite(ov, bl)
        d = ImageDraw.Draw(ov, "RGBA")
        d.arc([mx - 8, my - 4, mx + 8, my + 4], 20, 160, fill=ink, width=2)
    elif expr == "Sad / Downcast":
        clear_brows()
        clear_mouth()
        d.line([(lx - 11, by + 3), (lx + 10, by - 4)], fill=ink, width=2)
        d.line([(rx - 10, by - 4), (rx + 11, by + 3)], fill=ink, width=2)
        d.arc([mx - 8, my - 1, mx + 8, my + 8], 205, 335, fill=ink, width=2)
    elif expr == "Crying / Quiet Tears":
        clear_brows()
        clear_mouth()
        d.line([(lx - 11, by + 4), (lx + 10, by - 4)], fill=ink, width=2)
        d.line([(rx - 10, by - 4), (rx + 11, by + 4)], fill=ink, width=2)
        d.line([(lx - 2, ey + 6), (lx - 4, ey + 24)], fill=(215, 238, 255, 210), width=3)
        d.line([(rx + 2, ey + 6), (rx + 4, ey + 22)], fill=(215, 238, 255, 210), width=3)
        d.ellipse([lx - 6, ey + 21, lx - 1, ey + 27], fill=(230, 245, 255, 225))
        d.arc([mx - 9, my - 1, mx + 9, my + 8], 200, 340, fill=ink, width=2)
    elif expr == "Surprised":
        clear_brows()
        clear_mouth()
        d.arc([lx - 11, by - 8, lx + 10, by + 3], 200, 340, fill=ink, width=2)
        d.arc([rx - 10, by - 8, rx + 11, by + 3], 200, 340, fill=ink, width=2)
        d.ellipse([mx - 5, my - 4, mx + 5, my + 7], fill=(135, 62, 60, 255), outline=ink, width=2)
    elif expr == "Angry-Controlled":
        clear_brows()
        clear_mouth()
        d.line([(lx - 11, by - 4), (lx + 11, by + 3)], fill=ink, width=3)
        d.line([(rx - 11, by + 3), (rx + 11, by - 4)], fill=ink, width=3)
        d.line([(mx - 9, my + 1), (mx + 9, my + 1)], fill=ink, width=2)
    elif expr == "In-Love":
        clear_mouth()
        bl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bl, "RGBA")
        bd.ellipse([lx - 15, ey + 10, lx + 8, ey + 22], fill=(240, 140, 140, 95))
        bd.ellipse([rx - 8, ey + 10, rx + 15, ey + 22], fill=(240, 140, 140, 95))
        bl = bl.filter(ImageFilter.GaussianBlur(radius=4))
        ov = Image.alpha_composite(ov, bl)
        d = ImageDraw.Draw(ov, "RGBA")
        d.ellipse([lx - 3, ey - 3, lx, ey], fill=(255, 255, 255, 235))
        d.ellipse([rx - 3, ey - 3, rx, ey], fill=(255, 255, 255, 235))
        d.arc([mx - 10, my - 6, mx + 10, my + 5], 15, 165, fill=ink, width=2)
    elif expr == "Worried":
        clear_brows()
        clear_mouth()
        d.line([(lx - 11, by + 2), (lx + 10, by - 3)], fill=ink, width=2)
        d.line([(rx - 10, by - 3), (rx + 11, by + 2)], fill=ink, width=2)
        d.rounded_rectangle([mx - 7, my - 2, mx + 7, my + 5], radius=2, fill=(140, 68, 66, 255), outline=ink, width=2)

    return Image.alpha_composite(im, ov).convert("RGB")


def draw_viseme_box(w: int, h: int, label: str) -> Image.Image:
    im = Image.new("RGB", (w, h), (238, 206, 184))
    d = ImageDraw.Draw(im)
    mx, my = w // 2, h // 2
    ink = (42, 31, 27)
    if label == "REST":
        d.arc([mx - 28, my - 12, mx + 28, my + 12], 15, 165, fill=ink, width=3)
    elif label == "MBP":
        d.line([(mx - 30, my), (mx + 30, my)], fill=ink, width=4)
    elif label == "AA":
        d.ellipse([mx - 28, my - 22, mx + 28, my + 24], fill=(138, 62, 60), outline=ink, width=3)
        d.chord([mx - 22, my + 2, mx + 22, my + 22], 0, 180, fill=(195, 108, 104))
        d.rectangle([mx - 18, my - 19, mx + 18, my - 11], fill=(248, 246, 244))
    elif label == "EE":
        d.rounded_rectangle([mx - 34, my - 14, mx + 34, my + 14], radius=8, fill=(248, 246, 244), outline=ink, width=3)
        d.line([(mx - 32, my), (mx + 32, my)], fill=(195, 188, 184), width=2)
    elif label == "OO":
        d.ellipse([mx - 16, my - 17, mx + 16, my + 18], fill=(125, 56, 56), outline=ink, width=3)
    elif label == "FV":
        d.rounded_rectangle([mx - 28, my - 10, mx + 28, my + 4], radius=5, fill=(248, 246, 244), outline=ink, width=3)
        d.arc([mx - 26, my - 2, mx + 26, my + 14], 10, 170, fill=ink, width=3)
    elif label == "L":
        d.ellipse([mx - 24, my - 14, mx + 24, my + 16], fill=(138, 62, 60), outline=ink, width=3)
        d.chord([mx - 16, my - 6, mx + 16, my + 14], 180, 360, fill=(204, 118, 114))
    d.rectangle([0, 0, w - 1, h - 1], outline=(145, 152, 164), width=2)
    return im


def build():
    turn = Image.open(TURN_PATH).convert("RGB")
    tw, th = turn.size
    # Crop Front view head-and-shoulders cleanly from the approved turnaround
    front_head = turn.crop((int(tw * 0.025), int(th * 0.065), int(tw * 0.180), int(th * 0.345)))
    front_head = front_head.resize((270, 270), Image.Resampling.LANCZOS)

    sheet = Image.new("RGB", (1920, 1080), (234, 236, 239))
    draw = ImageDraw.Draw(sheet)
    try:
        f_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
        f_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
        f_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    except Exception:
        f_title = f_sub = f_lbl = ImageFont.load_default()

    draw.text((40, 20), "ADRIAN (ADRIAN_001) — EXPRESSION & VISEME SHEET", fill=(30, 35, 45), font=f_title)
    draw.text((40, 58), "PHASE-1 RIG-DERIVED PROOF (Overlays on approved illustrated turnaround head; Nano Banana HTTP 503 fallback)", fill=(115, 58, 52), font=f_sub)

    exprs = [
        "Neutral", "Gentle Smile", "Genuine Laugh", "Shy / Slight Blush", "Sad / Downcast",
        "Crying / Quiet Tears", "Surprised", "Angry-Controlled", "In-Love", "Worried",
    ]
    xs = [95, 445, 795, 1145, 1495]
    ys = [100, 440]
    for i, name in enumerate(exprs):
        col, row = i % 5, i // 5
        cell = make_expression_cell(front_head, name)
        px, py = xs[col], ys[row]
        sheet.paste(cell, (px, py))
        draw.rectangle([px, py, px + 270, py + 270], outline=(190, 196, 206), width=2)
        bb = draw.textbbox((0, 0), name, font=f_lbl)
        draw.text((px + (270 - (bb[2] - bb[0])) // 2, py + 278), name, fill=(32, 38, 48), font=f_lbl)

    visemes = ["REST", "MBP", "AA", "EE", "OO", "FV", "L"]
    vx0 = 110
    vw, vh, vgap = 215, 130, 32
    vy = 845
    for idx, v in enumerate(visemes):
        vx = vx0 + idx * (vw + vgap)
        vb = draw_viseme_box(vw, vh, v)
        sheet.paste(vb, (vx, vy))
        bb = draw.textbbox((0, 0), v, font=f_lbl)
        draw.text((vx + (vw - (bb[2] - bb[0])) // 2, vy + vh + 10), v, fill=(32, 38, 48), font=f_lbl)

    sheet.save(OUT_PATH)
    sheet.save(ASSETS_OUT)
    print(f"Saved Adrian Phase-1 rig-derived expression sheet: {OUT_PATH}")


if __name__ == "__main__":
    build()
