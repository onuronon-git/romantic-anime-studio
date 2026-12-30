#!/usr/bin/env python3
"""
High-craft PyCairo + PIL + NumPy 1920x1080 Rainy Train Station Midground Plate Generator.
Produces an original, atmospheric 2D anime-style commuter station platform (TRAIN_STATION_001, rainy)
with 1-point perspective canopy, steel columns, glass windbreak, wooden bench, tactile strip,
approaching warm-lit commuter train, and wet concrete reflections.
"""
import math
import random
from pathlib import Path
import cairo
import numpy as np
from PIL import Image, ImageFilter

REPO_ROOT = Path(__file__).resolve().parent.parent
LAYERS_DIR = REPO_ROOT / "universe" / "locations" / "train_station_layers"


def render_station_midground(out_path: Path, w: int = 1920, h: int = 1080):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)

    # Vanishing point (upper right-center)
    vp_x, vp_y = 1285.0, 475.0

    # 1. Deep rainy evening sky gradient
    sky_grad = cairo.LinearGradient(0, 0, 0, h * 0.62)
    sky_grad.add_color_stop_rgb(0.0, 0.06, 0.09, 0.16)
    sky_grad.add_color_stop_rgb(0.55, 0.11, 0.16, 0.27)
    sky_grad.add_color_stop_rgb(1.0, 0.17, 0.24, 0.37)
    ctx.set_source(sky_grad)
    ctx.rectangle(0, 0, w, h)
    ctx.fill()

    # Distant city skyline silhouettes behind tracks
    rng = random.Random(2026)
    x = 580
    while x < w:
        bw = rng.randint(42, 110)
        bh = rng.randint(60, 215)
        ctx.set_source_rgba(0.07, 0.10, 0.17, 0.92)
        ctx.rectangle(x, vp_y + 15 - bh, bw, bh + 40)
        ctx.fill()
        # Distant glowing city windows
        for wy in range(int(vp_y + 10 - bh) + 12, int(vp_y + 5), 14):
            for wx in range(x + 8, x + bw - 8, 12):
                if rng.random() < 0.22:
                    if rng.random() < 0.72:
                        ctx.set_source_rgba(0.96, 0.76, 0.45, rng.uniform(0.35, 0.75))
                    else:
                        ctx.set_source_rgba(0.55, 0.78, 0.96, rng.uniform(0.28, 0.60))
                    ctx.rectangle(wx, wy, 4, 6)
                    ctx.fill()
        x += bw - rng.randint(2, 12)

    # 2. Track bed & steel rails receding to vanishing point
    track_grad = cairo.LinearGradient(0, vp_y, 0, h)
    track_grad.add_color_stop_rgb(0.0, 0.08, 0.11, 0.17)
    track_grad.add_color_stop_rgb(1.0, 0.05, 0.07, 0.11)
    ctx.set_source(track_grad)
    ctx.move_to(vp_x - 30, vp_y)
    ctx.line_to(w, vp_y + 10)
    ctx.line_to(w, h)
    ctx.line_to(1160, h)
    ctx.close_path()
    ctx.fill()

    # Receding railway rails (wet specular highlights)
    for rx_bottom in (1480, 1790):
        ctx.set_source_rgba(0.42, 0.54, 0.68, 0.65)
        ctx.set_line_width(4.0)
        ctx.move_to(vp_x + 15, vp_y + 8)
        ctx.line_to(rx_bottom, h)
        ctx.stroke()

    # 3. Sleek approaching commuter train (right side, receding toward VP)
    # Train side body (trapezoid in perspective)
    t_near_x = 1520.0
    t_near_top = 195.0
    t_near_bot = 825.0
    t_far_x = 1320.0
    t_far_top = 428.0
    t_far_bot = 515.0

    # Train body silver-navy gradient
    body_grad = cairo.LinearGradient(t_far_x, 0, w, 0)
    body_grad.add_color_stop_rgb(0.0, 0.14, 0.19, 0.28)
    body_grad.add_color_stop_rgb(0.5, 0.22, 0.29, 0.40)
    body_grad.add_color_stop_rgb(1.0, 0.18, 0.24, 0.34)
    ctx.set_source(body_grad)
    ctx.move_to(t_far_x, t_far_top)
    ctx.line_to(w, t_near_top - 45)
    ctx.line_to(w, t_near_bot + 75)
    ctx.line_to(t_far_x, t_far_bot)
    ctx.close_path()
    ctx.fill()

    # Train front face (facing camera-left-front)
    front_grad = cairo.LinearGradient(t_far_x - 75, t_far_top, t_far_x + 20, t_far_bot)
    front_grad.add_color_stop_rgb(0.0, 0.20, 0.27, 0.38)
    front_grad.add_color_stop_rgb(1.0, 0.10, 0.14, 0.22)
    ctx.set_source(front_grad)
    ctx.move_to(t_far_x - 72, t_far_top + 6)
    ctx.line_to(t_far_x, t_far_top)
    ctx.line_to(t_far_x, t_far_bot)
    ctx.line_to(t_far_x - 72, t_far_bot - 4)
    ctx.close_path()
    ctx.fill()

    # Front windshield & twin glowing warm headlights
    ctx.set_source_rgba(0.06, 0.09, 0.14, 0.95)
    ctx.rectangle(t_far_x - 62, t_far_top + 18, 52, 28)
    ctx.fill()
    for hx in (t_far_x - 55, t_far_x - 22):
        rad = cairo.RadialGradient(hx, t_far_bot - 16, 2, hx, t_far_bot - 16, 36)
        rad.add_color_stop_rgba(0.0, 1.0, 0.96, 0.84, 1.0)
        rad.add_color_stop_rgba(0.3, 1.0, 0.86, 0.56, 0.75)
        rad.add_color_stop_rgba(1.0, 1.0, 0.78, 0.42, 0.0)
        ctx.set_source(rad)
        ctx.arc(hx, t_far_bot - 16, 36, 0, 2 * math.pi)
        ctx.fill()

    # Navy horizontal accent stripe on commuter train
    ctx.set_source_rgba(0.11, 0.17, 0.30, 0.95)
    ctx.move_to(t_far_x, t_far_top + 56)
    ctx.line_to(w, t_near_top + 295)
    ctx.line_to(w, t_near_top + 355)
    ctx.line_to(t_far_x, t_far_top + 66)
    ctx.close_path()
    ctx.fill()

    # Warm amber glowing commuter train windows receding in perspective
    def lerp(a, b, u):
        return a + (b - a) * u

    for i in range(9):
        u0 = 0.06 + i * 0.105
        u1 = u0 + 0.072
        if u1 > 0.99:
            break
        # Perspective foreshortening
        p0 = u0 ** 1.45
        p1 = u1 ** 1.45
        wx0 = lerp(t_far_x + 8, w, p0)
        wx1 = lerp(t_far_x + 8, w, p1)
        wt0 = lerp(t_far_top + 14, t_near_top + 35, p0)
        wt1 = lerp(t_far_top + 14, t_near_top + 35, p1)
        wb0 = lerp(t_far_top + 48, t_near_top + 255, p0)
        wb1 = lerp(t_far_top + 48, t_near_top + 255, p1)

        # Warm glowing window pane
        wg = cairo.LinearGradient(wx0, wt0, wx0, wb0)
        wg.add_color_stop_rgb(0.0, 0.98, 0.84, 0.56)
        wg.add_color_stop_rgb(0.65, 0.94, 0.70, 0.38)
        wg.add_color_stop_rgb(1.0, 0.78, 0.52, 0.28)
        ctx.set_source(wg)
        ctx.move_to(wx0, wt0)
        ctx.line_to(wx1, wt1)
        ctx.line_to(wx1, wb1)
        ctx.line_to(wx0, wb0)
        ctx.close_path()
        ctx.fill()

        # Subtle window mullion / seat silhouette inside
        ctx.set_source_rgba(0.14, 0.16, 0.24, 0.78)
        ctx.set_line_width(max(1.5, 5.0 * p1))
        ctx.move_to(wx0, wt0)
        ctx.line_to(wx1, wt1)
        ctx.line_to(wx1, wb1)
        ctx.line_to(wx0, wb0)
        ctx.close_path()
        ctx.stroke()

    # 4. Wet Concrete Platform (left-to-center-right receding to VP)
    plat_grad = cairo.LinearGradient(0, vp_y + 10, 0, h)
    plat_grad.add_color_stop_rgb(0.0, 0.16, 0.22, 0.32)
    plat_grad.add_color_stop_rgb(0.5, 0.20, 0.27, 0.38)
    plat_grad.add_color_stop_rgb(1.0, 0.13, 0.18, 0.27)
    ctx.set_source(plat_grad)
    ctx.move_to(0, vp_y + 42)
    ctx.line_to(vp_x - 32, vp_y + 18)
    ctx.line_to(1465, h)
    ctx.line_to(0, h)
    ctx.close_path()
    ctx.fill()

    # Platform drop-off vertical concrete lip
    ctx.set_source_rgb(0.09, 0.12, 0.19)
    ctx.move_to(vp_x - 32, vp_y + 18)
    ctx.line_to(1465, h)
    ctx.line_to(1415, h)
    ctx.line_to(vp_x - 32, vp_y + 28)
    ctx.close_path()
    ctx.fill()

    # Warm amber reflections smeared smoothly across wet platform concrete (full-canvas fill so ZERO rectangle clipping seams!)
    for cx_r, cy_r, rad_r, a in [
        (1260, 820, 290, 0.24),
        (1040, 860, 220, 0.16),
        (620, 870, 260, 0.17),
        (360, 900, 230, 0.14),
    ]:
        rg = cairo.RadialGradient(cx_r, cy_r, 8, cx_r, cy_r, rad_r)
        rg.add_color_stop_rgba(0.0, 0.96, 0.74, 0.40, a)
        rg.add_color_stop_rgba(0.55, 0.96, 0.74, 0.40, a * 0.35)
        rg.add_color_stop_rgba(1.0, 0.96, 0.74, 0.40, 0.0)
        ctx.save()
        ctx.move_to(0, vp_y + 42)
        ctx.line_to(vp_x - 32, vp_y + 18)
        ctx.line_to(1465, h)
        ctx.line_to(0, h)
        ctx.close_path()
        ctx.clip()
        ctx.set_source(rg)
        ctx.rectangle(0, 0, w, h)
        ctx.fill()
        ctx.restore()

    # Concrete expansion joints receding to VP
    ctx.set_source_rgba(0.08, 0.11, 0.18, 0.42)
    ctx.set_line_width(2.0)
    for j in range(1, 12):
        u = (j / 12.0) ** 1.65
        jy = lerp(vp_y + 32, h, u)
        jx_r = lerp(vp_x - 32, 1465, u)
        ctx.move_to(0, jy)
        ctx.line_to(jx_r, jy)
        ctx.stroke()

    # Safety yellow tactile warning strip along right platform edge
    ctx.set_source_rgba(0.86, 0.70, 0.24, 0.88)
    ctx.move_to(vp_x - 42, vp_y + 20)
    ctx.line_to(vp_x - 36, vp_y + 19)
    ctx.line_to(1392, h)
    ctx.line_to(1322, h)
    ctx.close_path()
    ctx.fill()

    # 5. Glass Windbreak Shelter & Wooden Slatted Waiting Bench (left-mid)
    # Back shelter wall frame
    ctx.set_source_rgba(0.10, 0.14, 0.22, 0.92)
    ctx.move_to(0, 220)
    ctx.line_to(720, 395)
    ctx.line_to(720, 680)
    ctx.line_to(0, 815)
    ctx.close_path()
    ctx.fill()

    # Translucent misty glass panels inside shelter
    for i in range(4):
        u0, u1 = i * 0.24 + 0.02, (i + 1) * 0.24 - 0.02
        gx0, gx1 = lerp(30, 700, u0), lerp(30, 700, u1)
        gt0, gt1 = lerp(245, 405, u0), lerp(245, 405, u1)
        gb0, gb1 = lerp(740, 665, u0), lerp(740, 665, u1)
        ctx.set_source_rgba(0.28, 0.39, 0.54, 0.42)
        ctx.move_to(gx0, gt0)
        ctx.line_to(gx1, gt1)
        ctx.line_to(gx1, gb1)
        ctx.line_to(gx0, gb0)
        ctx.close_path()
        ctx.fill()
        ctx.set_source_rgba(0.55, 0.70, 0.86, 0.30)
        ctx.set_line_width(2.0)
        ctx.stroke()

    # Grounded 1-point-perspective commuter waiting bench under shelter (aligned to vanishing point)
    # Near end (x~165) receding to far end (x~495) along the shelter base line
    b_near_x, b_far_x = 175.0, 485.0
    floor_near_y, floor_far_y = 782.0, 722.0
    seat_near_y, seat_far_y = 722.0, 678.0
    back_near_y, back_far_y = 674.0, 642.0
    depth_near_dx, depth_far_dx = 52.0, 32.0
    depth_near_dy, depth_far_dy = 16.0, 10.0

    # Grounded contact shadow on wet concrete beneath the bench
    ctx.set_source_rgba(0.04, 0.06, 0.10, 0.58)
    ctx.move_to(b_near_x - 10, floor_near_y + 4)
    ctx.line_to(b_far_x + 8, floor_far_y + 2)
    ctx.line_to(b_far_x + depth_far_dx + 14, floor_far_y + depth_far_dy + 4)
    ctx.line_to(b_near_x + depth_near_dx + 16, floor_near_y + depth_near_dy + 8)
    ctx.close_path()
    ctx.fill()

    # Back steel legs (touching floor plane)
    ctx.set_source_rgb(0.11, 0.14, 0.20)
    for bx, by_top, by_bot, lw in [
        (b_near_x + 12, back_near_y + 10, floor_near_y, 10.0),
        (b_far_x - 16, back_far_y + 8, floor_far_y, 7.0),
    ]:
        ctx.rectangle(bx, by_top, lw, by_bot - by_top)
        ctx.fill()

    # Wooden backrest slat
    ctx.set_source_rgb(0.28, 0.20, 0.15)
    ctx.move_to(b_near_x, back_near_y)
    ctx.line_to(b_far_x, back_far_y)
    ctx.line_to(b_far_x, back_far_y + 26)
    ctx.line_to(b_near_x, back_near_y + 34)
    ctx.close_path()
    ctx.fill()

    # Front steel legs (touching exact floor plane at front edge)
    ctx.set_source_rgb(0.13, 0.17, 0.24)
    for bx, by_top, by_bot, lw in [
        (b_near_x + depth_near_dx - 4, seat_near_y + depth_near_dy, floor_near_y + depth_near_dy, 10.0),
        (b_far_x + depth_far_dx - 18, seat_far_y + depth_far_dy, floor_far_y + depth_far_dy, 7.0),
    ]:
        ctx.rectangle(bx, by_top, lw, by_bot - by_top)
        ctx.fill()

    # Wooden seat plank (top surface with subtle warm sheen)
    ctx.set_source_rgb(0.36, 0.26, 0.20)
    ctx.move_to(b_near_x, seat_near_y)
    ctx.line_to(b_far_x, seat_far_y)
    ctx.line_to(b_far_x + depth_far_dx, seat_far_y + depth_far_dy)
    ctx.line_to(b_near_x + depth_near_dx, seat_near_y + depth_near_dy)
    ctx.close_path()
    ctx.fill()
    # Front lip of seat plank
    ctx.set_source_rgb(0.22, 0.15, 0.11)
    ctx.move_to(b_near_x + depth_near_dx, seat_near_y + depth_near_dy)
    ctx.line_to(b_far_x + depth_far_dx, seat_far_y + depth_far_dy)
    ctx.line_to(b_far_x + depth_far_dx, seat_far_y + depth_far_dy + 8)
    ctx.line_to(b_near_x + depth_near_dx, seat_near_y + depth_near_dy + 11)
    ctx.close_path()
    ctx.fill()

    # 6. Overhanging Steel-and-Glass Canopy Roof & Receding Columns
    # Canopy roof underside
    roof_grad = cairo.LinearGradient(0, 0, 0, 420)
    roof_grad.add_color_stop_rgb(0.0, 0.08, 0.11, 0.18)
    roof_grad.add_color_stop_rgb(1.0, 0.15, 0.21, 0.31)
    ctx.set_source(roof_grad)
    ctx.move_to(0, 0)
    ctx.line_to(1560, 0)
    ctx.line_to(vp_x + 25, vp_y - 68)
    ctx.line_to(0, 225)
    ctx.close_path()
    ctx.fill()

    # Translucent glass roof bays letting indigo rainy sky glow through
    for i in range(6):
        u0 = i * 0.155
        u1 = u0 + 0.12
        p0, p1 = u0 ** 1.35, u1 ** 1.35
        x0l, x1l = lerp(120, vp_x - 30, p0), lerp(120, vp_x - 30, p1)
        y0l, y1l = lerp(145, vp_y - 72, p0), lerp(145, vp_y - 72, p1)
        x0r, x1r = lerp(980, vp_x + 15, p0), lerp(980, vp_x + 15, p1)
        y0r, y1r = lerp(18, vp_y - 78, p0), lerp(18, vp_y - 78, p1)
        ctx.set_source_rgba(0.24, 0.35, 0.50, 0.45)
        ctx.move_to(x0l, y0l)
        ctx.line_to(x0r, y0r)
        ctx.line_to(x1r, y1r)
        ctx.line_to(x1l, y1l)
        ctx.close_path()
        ctx.fill()

    # Steel support columns + warm-white linear overhead platform lamps receding to VP
    col_us = [0.06, 0.26, 0.46, 0.66, 0.82]
    for u in col_us:
        p = u ** 1.35
        cx = lerp(240, vp_x - 85, p)
        cy_top = lerp(125, vp_y - 74, p)
        cy_bot = lerp(890, vp_y + 38, p)
        cw = max(6.0, lerp(36.0, 5.0, p))
        ctx.set_source_rgb(0.10, 0.14, 0.22)
        ctx.rectangle(cx - cw / 2, cy_top, cw, cy_bot - cy_top)
        ctx.fill()
        # Cool specular rim on right face of column
        ctx.set_source_rgba(0.45, 0.60, 0.78, 0.48)
        ctx.rectangle(cx + cw / 2 - max(2.0, cw * 0.15), cy_top, max(2.0, cw * 0.15), cy_bot - cy_top)
        ctx.fill()

        # Overhead warm linear lamp beside each column
        lx = lerp(520, vp_x - 30, p)
        ly = lerp(112, vp_y - 68, p)
        lw = max(14.0, lerp(130.0, 14.0, p))
        lh = max(4.0, lerp(14.0, 3.0, p))
        # Warm halo
        lgrad = cairo.RadialGradient(lx, ly, 4, lx, ly, lw * 1.45)
        lgrad.add_color_stop_rgba(0.0, 1.0, 0.92, 0.75, 0.85)
        lgrad.add_color_stop_rgba(0.35, 0.97, 0.80, 0.50, 0.35)
        lgrad.add_color_stop_rgba(1.0, 0.97, 0.80, 0.50, 0.0)
        ctx.set_source(lgrad)
        ctx.arc(lx, ly, lw * 1.45, 0, 2 * math.pi)
        ctx.fill()
        # Lamp tube core
        ctx.set_source_rgb(1.0, 0.96, 0.86)
        ctx.rectangle(lx - lw / 2, ly - lh / 2, lw, lh)
        ctx.fill()

    # Convert Cairo ARGB32 (BGRA on little-endian) to PIL RGB
    buf = surf.get_data()
    arr = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 4))
    rgb = arr[:, :, [2, 1, 0]].copy()
    img = Image.fromarray(rgb, "RGB")

    # Subtle painterly anime softness + crispness pass
    soft = img.filter(ImageFilter.GaussianBlur(radius=1.2))
    out = Image.blend(img, soft, 0.22)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path)
    print(f"Rendered original PyCairo rainy station midground: {out_path}")


if __name__ == "__main__":
    render_station_midground(LAYERS_DIR / "02_midground_platform_train.png")
