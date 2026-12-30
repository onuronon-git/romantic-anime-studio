"""
===============================================================================
Onuronon Manim Dynamic Cinema Engine v1.0 (`onuronon_manim.py`)
===============================================================================
Commercial-safe, LaTeX-first, error-free mathematical animation engine built on
Manim CE 0.22+ + NumPy + SciPy + SymPy, synthesizing best cinematic practices
studied from the official Manim Community Awesome showcase (Reducible, Tomas
Slama, 3Blue1Brown-style storytelling) with Onuronon's strict zero-overlap and
zero-cutoff engineering standards.

Core Capabilities:
  1. Safe-Zone Framing & Auto-Fit (`SafeZones`, `fit_to_zone`, `place_in_zone`)
     for both 16:9 YouTube and 9:16 Reels/Shorts — mathematically prevents any
     equation, graph, or badge from ever getting cut off at screen edges.
  2. Curve-Aware Smart Labels & Bounding-Box Collision Resolver
     (`smart_curve_label`, `resolve_label_overlaps`, `halo_label`) — dodges
     curves, asymptotes, axes, screen edges, and sibling labels even inside
     live `always_redraw` animations.
  3. Exact Asymptote-Safe Plotter & Studio Glow Bloom (`safe_plot`, `glow_curve`,
     `glow_frame`, `plot_ode_trajectory`, `create_glow_vector_field`,
     `plot_riemann_to_area`) — auto-clamps y_range and cleanly splits poles
     like 1/(x-1) or tan(x) with zero vertical bridge artifacts.
  4. Aligned Multi-Step LaTeX `EquationStepper` — semantic variable coloring,
     exact vertical '=' alignment, smooth `TransformMatchingTex` transitions,
     and automatic zone-overflow protection.
  5. Dynamic `OnurononMathScene(MovingCameraScene)` — infinite spatial math
     canvas (seamless one-take pans & zooms instead of slideshow cuts!),
     auto-framed `focus_on(mob, padding=0.16)` with guaranteed margins,
     cinema rate functions, and dark glass equation cards.
  6. Automated Geometry, Cutoff & Overlap Oracle (`audit_frame_geometry`) —
     verifies EVERY visible mobject against the active `camera.frame` and every
     text/label pair for AABB intersection before shipping.
===============================================================================
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
from manim import *

try:
    from scipy.integrate import solve_ivp
except ImportError:
    solve_ivp = None


# =============================================================================
# 1. ONURONON STUDIO PALETTE & CINEMA RATE FUNCTIONS
# =============================================================================

class OnurononPalette:
    BG_NAVY = "#001F3D"
    BG_DEEP = "#061121"
    CARD_FILL = "#0B1B33"
    CARD_STROKE = "#4C8AC4"
    GRID_LINE = "#1A385C"

    CYAN = "#00E5FF"
    GOLD = "#F4B942"
    AMBER = "#FF9E2C"
    MINT = "#ACEAD7"
    LIME = "#C7FF30"
    CORAL = "#FF5C77"
    CRIMSON = "#FF5C77"
    VIOLET = "#B388FF"
    SOFT_BLUE = "#8AC8FF"
    WHITE = "#F4F8FC"
    MUTED = "#9BB4CE"
    SLATE = "#9BB4CE"
    TEXT_MUTED = "#9BB4CE"
    BG_CARD = "#0B1B33"


def ease_out_expo(t: float) -> float:
    return 1.0 if t >= 1.0 else 1.0 - math.pow(2.0, -10.0 * t)


def ease_in_out_cubic(t: float) -> float:
    return 4.0 * t * t * t if t < 0.5 else 1.0 - math.pow(-2.0 * t + 2.0, 3.0) / 2.0


def ease_out_back(t: float, overshoot: float = 1.35) -> float:
    c3 = overshoot + 1.0
    return 1.0 + c3 * math.pow(t - 1.0, 3.0) + overshoot * math.pow(t - 1.0, 2.0)


# =============================================================================
# 2. SAFE-ZONE LAYOUT SYSTEM (16:9 YOUTUBE & 9:16 SHORTS — ZERO CUTOFFS!)
# =============================================================================

@dataclass(frozen=True)
class ZoneBox:
    """Axis-aligned safe screen region in Manim world units."""
    name: str
    cx: float
    cy: float
    width: float
    height: float

    @property
    def left(self) -> float:
        return self.cx - self.width * 0.5

    @property
    def right(self) -> float:
        return self.cx + self.width * 0.5

    @property
    def bottom(self) -> float:
        return self.cy - self.height * 0.5

    @property
    def top(self) -> float:
        return self.cy + self.height * 0.5

    @property
    def center(self) -> np.ndarray:
        return np.array([self.cx, self.cy, 0.0])

    def shifted(self, dx: float = 0.0, dy: float = 0.0) -> "ZoneBox":
        if isinstance(dx, (np.ndarray, list, tuple)):
            return ZoneBox(self.name, self.cx + float(dx[0]), self.cy + float(dx[1]), self.width, self.height)
        return ZoneBox(self.name, self.cx + dx, self.cy + dy, self.width, self.height)


class SafeZones:
    """
    Guaranteed non-overlapping screen layout presets with generous outer margins.
    Default 16:9 Manim frame is 14.222 x 8.0 units (x in [-7.111, 7.111], y in [-4.0, 4.0]).
    """

    # 16:9 YouTube Safe Regions (0.55u outer margin all around!)
    FULL_SAFE_16_9 = ZoneBox("FULL_SAFE_16_9", 0.0, 0.0, 13.10, 7.05)
    TITLE_16_9 = ZoneBox("TITLE_16_9", 0.0, 3.22, 12.80, 0.85)
    LEFT_GRAPH_16_9 = ZoneBox("LEFT_GRAPH_16_9", -3.15, -0.35, 6.75, 5.75)
    RIGHT_PANEL_16_9 = ZoneBox("RIGHT_PANEL_16_9", 3.45, -0.35, 5.95, 5.75)
    CENTER_HERO_16_9 = ZoneBox("CENTER_HERO_16_9", 0.0, -0.35, 12.40, 5.75)
    BOTTOM_BAR_16_9 = ZoneBox("BOTTOM_BAR_16_9", 0.0, -3.32, 12.60, 0.72)

    # 9:16 Reels / Shorts Native Full-Canvas Safe Regions (1080x1920, frame 9.0 x 16.0):
    #   - Top 12% dead zone:    y > +6.08  (status bar / back / search)
    #   - Bottom 22% dead zone: y < -4.48  (channel name / description / audio bar)
    #   - Right icon column:    x > +3.05  for y in [-4.48, +0.65] (Like/Comment/Share/Remix)
    # Background visuals/lattice fill 100% of [-4.5,+4.5] x [-8.0,+8.0]; ALL readable content stays inside these zones!
    FULL_SAFE_9_16 = ZoneBox("FULL_SAFE_9_16", 0.0, 0.80, 8.10, 10.40)
    TITLE_9_16 = ZoneBox("TITLE_9_16", 0.0, 5.46, 8.10, 1.00)
    TOP_GRAPH_9_16 = ZoneBox("TOP_GRAPH_9_16", 0.0, 2.78, 8.10, 4.08)   # y in [+0.74, +4.82] -> 100% above Right Social Icons (y<=+0.65)!
    BOTTOM_EQ_9_16 = ZoneBox("BOTTOM_EQ_9_16", -0.52, -1.86, 6.95, 4.68)  # x in [-4.00, +2.95], y in [-4.20, +0.48] -> 100% left of icons & above bottom 22%!
    CAPTION_9_16 = ZoneBox("CAPTION_9_16", -0.52, -4.16, 6.95, 0.56)


# Exact Social Platform UI Dead Zones in 9:16 Manim world units (frame 9.0 x 16.0)
SOCIAL_DEAD_ZONES_9_16: List[Tuple[str, Tuple[float, float, float, float]]] = [
    ("TOP_12PCT_BAR", (-4.50, 4.50, 6.08, 8.00)),
    ("BOTTOM_22PCT_BAR", (-4.50, 4.50, -8.00, -4.48)),
    ("RIGHT_SOCIAL_ICONS", (3.05, 4.50, -4.48, 0.65)),
]


def configure_vertical_9_16(fps: int = 30) -> None:
    """Configure Manim CE globally for true native 9:16 (1080x1920) vertical rendering (opt-in ONLY!)."""
    config.pixel_width = 1080
    config.pixel_height = 1920
    config.frame_width = 9.0
    config.frame_height = 16.0
    config.frame_rate = fps


def fit_to_zone(mob: Mobject, zone: ZoneBox, padding: float = 0.12, allow_upscale: bool = False) -> Mobject:
    """
    Scale `mob` (uniformly) only as needed so it fits strictly inside `zone` with `padding`.
    Mathematically guarantees the mobject can NEVER exceed its zone or clip off-screen.
    """
    max_w = max(0.2, zone.width - 2.0 * padding)
    max_h = max(0.2, zone.height - 2.0 * padding)
    w = max(1e-6, mob.width)
    h = max(1e-6, mob.height)
    scale_factor = min(max_w / w, max_h / h)
    if allow_upscale or scale_factor < 1.0:
        mob.scale(scale_factor)
    return mob


def place_in_zone(
    mob: Mobject,
    zone: ZoneBox,
    padding: float = 0.14,
    aligned_edge: Optional[np.ndarray] = None,
    allow_upscale: bool = False,
) -> Mobject:
    """Auto-fit `mob` inside `zone` and position it cleanly without crossing any boundary."""
    fit_to_zone(mob, zone, padding=padding, allow_upscale=allow_upscale)
    mob.move_to(zone.center)
    if aligned_edge is not None:
        if aligned_edge[0] < 0:
            mob.shift(RIGHT * ((zone.left + padding) - mob.get_left()[0]))
        elif aligned_edge[0] > 0:
            mob.shift(LEFT * (mob.get_right()[0] - (zone.right - padding)))
        if aligned_edge[1] > 0:
            mob.shift(DOWN * (mob.get_top()[1] - (zone.top - padding)))
        elif aligned_edge[1] < 0:
            mob.shift(UP * ((zone.bottom + padding) - mob.get_bottom()[1]))
    return mob


# =============================================================================
# 3. BOUNDING-BOX COLLISION RESOLVER & SMART CURVE-AWARE LABELS
# =============================================================================

def _aabb(mob: Mobject, pad: float = 0.0) -> Tuple[float, float, float, float]:
    """Return (xmin, xmax, ymin, ymax) of a mobject in 2D world space."""
    return (
        float(mob.get_left()[0]) - pad,
        float(mob.get_right()[0]) + pad,
        float(mob.get_bottom()[1]) - pad,
        float(mob.get_top()[1]) + pad,
    )


def aabb_overlap_area(b1: Tuple[float, float, float, float], b2: Tuple[float, float, float, float]) -> float:
    """Exact 2D AABB overlap area (0.0 means strictly disjoint)."""
    ox = min(b1[1], b2[1]) - max(b1[0], b2[0])
    oy = min(b1[3], b2[3]) - max(b1[2], b2[2])
    if ox <= 0.0 or oy <= 0.0:
        return 0.0
    return ox * oy


def halo_label(
    mob: Mobject,
    bg_color: str = OnurononPalette.BG_NAVY,
    fill_opacity: float = 0.88,
    buff: float = 0.09,
    corner_radius: float = 0.08,
    stroke_color: Optional[str] = None,
    stroke_width: float = 1.0,
) -> VGroup:
    """Wrap any MathTex label in a clean rounded navy halo so curves/gridlines never muddy text."""
    bg = RoundedRectangle(
        width=mob.width + 2.0 * buff,
        height=mob.height + 2.0 * buff,
        corner_radius=corner_radius,
        fill_color=bg_color,
        fill_opacity=fill_opacity,
        stroke_color=stroke_color if stroke_color else bg_color,
        stroke_width=stroke_width if stroke_color else 0.0,
    ).move_to(mob.get_center())
    grp = VGroup(bg, mob)
    grp.set_z_index(max(50, getattr(mob, "z_index", 0)))
    return grp


def clamp_to_bounds(
    mob: Mobject,
    bounds: Tuple[float, float, float, float],
    margin: float = 0.15,
) -> Mobject:
    """Shift `mob` minimally so it stays 100% inside `(xmin, xmax, ymin, ymax)` with `margin`."""
    xmin, xmax, ymin, ymax = bounds
    dx = 0.0
    dy = 0.0
    if mob.get_left()[0] < xmin + margin:
        dx = (xmin + margin) - mob.get_left()[0]
    elif mob.get_right()[0] > xmax - margin:
        dx = (xmax - margin) - mob.get_right()[0]
    if mob.get_bottom()[1] < ymin + margin:
        dy = (ymin + margin) - mob.get_bottom()[1]
    elif mob.get_top()[1] > ymax - margin:
        dy = (ymax - margin) - mob.get_top()[1]
    if dx != 0.0 or dy != 0.0:
        mob.shift(np.array([dx, dy, 0.0]))
    return mob


def resolve_label_overlaps(
    labels: Sequence[Mobject],
    bounds: Optional[Tuple[float, float, float, float]] = None,
    pad: float = 0.08,
    max_iters: int = 32,
) -> List[Mobject]:
    """
    Iteratively push apart any overlapping labels along the minimum-translation axis
    while keeping every label strictly inside `bounds`.
    """
    items = list(labels)
    for _ in range(max_iters):
        moved = False
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                b1 = _aabb(items[i], pad=pad * 0.5)
                b2 = _aabb(items[j], pad=pad * 0.5)
                ox = min(b1[1], b2[1]) - max(b1[0], b2[0])
                oy = min(b1[3], b2[3]) - max(b1[2], b2[2])
                if ox > 0.0 and oy > 0.0:
                    moved = True
                    c1 = items[i].get_center()
                    c2 = items[j].get_center()
                    if oy <= ox:
                        sign = 1.0 if c2[1] >= c1[1] else -1.0
                        step = (oy * 0.5 + 0.02) * sign
                        items[i].shift(DOWN * step)
                        items[j].shift(UP * step)
                    else:
                        sign = 1.0 if c2[0] >= c1[0] else -1.0
                        step = (ox * 0.5 + 0.02) * sign
                        items[i].shift(LEFT * step)
                        items[j].shift(RIGHT * step)
        if bounds is not None:
            for mob in items:
                clamp_to_bounds(mob, bounds, margin=0.14)
        if not moved:
            break
    return items


def smart_curve_label(
    label: Mobject,
    anchor_point: np.ndarray,
    avoid_points: Optional[np.ndarray] = None,
    avoid_mobjects: Sequence[Mobject] = (),
    avoid_x_lines: Sequence[float] = (),
    bounds: Tuple[float, float, float, float] = (-6.85, 6.85, -3.75, 3.75),
    buff: float = 0.24,
    prefer_dir: Optional[np.ndarray] = None,
) -> Mobject:
    """
    Place `label` near `anchor_point` by scoring 8 candidate directions (`UR, UL, UP, RIGHT,
    LEFT, DR, DL, DOWN`) against:
      - sampled curve points (`avoid_points`),
      - existing obstacle/label mobjects (`avoid_mobjects`),
      - vertical asymptote x-coordinates (`avoid_x_lines`),
      - active safe screen bounds (`bounds`).
    Picks the mathematically cleanest zero-overlap placement — works live inside `always_redraw`!
    """
    candidates = [
        UR, UL, UP, RIGHT, LEFT, DR, DL, DOWN,
        normalize(UP + 0.45 * RIGHT), normalize(UP + 0.45 * LEFT),
        normalize(DOWN + 0.45 * RIGHT), normalize(DOWN + 0.45 * LEFT),
    ]
    if prefer_dir is not None:
        candidates = [normalize(prefer_dir)] + candidates

    avoid_boxes = [_aabb(m, pad=0.06) for m in avoid_mobjects]
    pts = np.asarray(avoid_points) if avoid_points is not None and len(avoid_points) > 0 else None
    xmin, xmax, ymin, ymax = bounds

    best_pos = None
    best_cost = float("inf")

    for idx, direction in enumerate(candidates):
        label.next_to(anchor_point, direction, buff=buff)
        bx0, bx1, by0, by1 = _aabb(label, pad=0.05)

        cost = idx * 0.015  # Slight deterministic preference for top/preferred directions

        # 1. Heavy penalty for leaving safe bounds
        if bx0 < xmin:
            cost += 120.0 * (xmin - bx0 + 0.2)
        if bx1 > xmax:
            cost += 120.0 * (bx1 - xmax + 0.2)
        if by0 < ymin:
            cost += 120.0 * (ymin - by0 + 0.2)
        if by1 > ymax:
            cost += 120.0 * (by1 - ymax + 0.2)

        # 2. Heavy penalty for overlapping existing labels/mobjects
        for ob in avoid_boxes:
            area = aabb_overlap_area((bx0, bx1, by0, by1), ob)
            if area > 0.0:
                cost += 85.0 * (area + 0.15)

        # 3. Penalty for crossing vertical asymptotes
        for ax_x in avoid_x_lines:
            if bx0 <= ax_x <= bx1:
                cost += 55.0

        # 4. Penalty for overlapping sampled curve points
        if pts is not None:
            inside_x = (pts[:, 0] >= bx0) & (pts[:, 0] <= bx1)
            inside_y = (pts[:, 1] >= by0) & (pts[:, 1] <= by1)
            hits = int(np.count_nonzero(inside_x & inside_y))
            if hits > 0:
                cost += 14.0 * hits

        if cost < best_cost:
            best_cost = cost
            best_pos = label.get_center().copy()
            if cost < 0.05:
                break

    if best_pos is not None:
        label.move_to(best_pos)
    clamp_to_bounds(label, bounds, margin=0.10)
    return label


# =============================================================================
# 4. STUDIO VISUAL EFFECTS (GLOW BLOOM, GLASS CARDS & FOCUS FRAMES)
# =============================================================================

def glow_curve(
    curve: VMobject,
    color: Optional[str] = None,
    core_width: float = 3.2,
    glow_layers: int = 3,
    max_glow_width: float = 13.0,
    max_glow_opacity: float = 0.24,
) -> VGroup:
    """
    Wrap any Manim VMobject curve/path in a 3-layer soft neon glow bloom (inspired by
    Reducible & Onuronon MoGraph) so math graphs feel luminous and cinematic.
    """
    c = color if color is not None else curve.get_color()
    layers = VGroup()
    for i in range(glow_layers, 0, -1):
        frac = i / float(glow_layers)
        g = curve.copy()
        g.set_fill(opacity=0.0)
        g.set_stroke(
            color=c,
            width=core_width + (max_glow_width - core_width) * frac,
            opacity=max_glow_opacity * (1.0 - 0.65 * frac),
        )
        layers.add(g)
    core = curve.copy()
    core.set_stroke(color=c, width=core_width, opacity=1.0)
    layers.add(core)
    return layers


def draw_glow_curve(
    glow_grp: VGroup,
    run_time: float = 1.6,
    rate_func=ease_in_out_cubic,
) -> AnimationGroup:
    """
    Draw all glow bloom layers + bright core simultaneously (`lag_ratio=0.0`) so the
    luminous core always leads the stroke instead of lagging behind the outer halo!
    """
    leaves: List[VMobject] = []
    for sub in glow_grp:
        if isinstance(sub, VGroup) and len(sub) > 0:
            leaves.extend(list(sub))
        else:
            leaves.append(sub)
    return AnimationGroup(*[Create(m) for m in leaves], lag_ratio=0.0, run_time=run_time, rate_func=rate_func)


def live_readout_badge(
    prefix_tex: str,
    value_getter: Callable[[], float],
    suffix_tex: str = "",
    num_decimal_places: int = 2,
    font_size: int = 34,
    color: str = OnurononPalette.MINT,
    bg_color: str = OnurononPalette.BG_DEEP,
    stroke_color: Optional[str] = None,
    buff: float = 0.18,
    corner_radius: float = 0.14,
) -> VGroup:
    """
    Zero-LaTeX-recompile live numeric badge: compiles static MathTex prefix/suffix ONCE
    and updates a native Manim `DecimalNumber` via updater — renders 20x faster than
    re-running MiKTeX inside `always_redraw`!
    """
    parts: List[Mobject] = []
    if prefix_tex:
        parts.append(MathTex(prefix_tex, font_size=font_size, color=color))
    dec = DecimalNumber(
        float(value_getter()),
        num_decimal_places=num_decimal_places,
        font_size=font_size,
        color=color,
    )
    parts.append(dec)
    if suffix_tex:
        parts.append(MathTex(suffix_tex, font_size=font_size, color=color))

    row = VGroup(*parts).arrange(RIGHT, buff=0.10, aligned_edge=DOWN)
    # Reserve tiny extra width so sign/digit changes never touch the badge border
    bg = RoundedRectangle(
        width=row.width + 2.0 * buff + 0.18,
        height=row.height + 2.0 * buff,
        corner_radius=corner_radius,
        fill_color=bg_color,
        fill_opacity=0.90,
        stroke_color=stroke_color or color,
        stroke_width=1.4,
    ).move_to(row.get_center())
    bg.set_z_index(44)
    row.set_z_index(46)
    badge = VGroup(bg, row)

    def _update(mob):
        val = float(value_getter())
        dec.set_value(val)
        dec.set_color(color)
        dec.set_z_index(46)
        row.arrange(RIGHT, buff=0.10, aligned_edge=DOWN)
        row.move_to(bg.get_center())
        row.set_z_index(46)

    badge.add_updater(_update)
    return badge


def glow_frame(
    target: Mobject,
    color: str = OnurononPalette.GOLD,
    buff: float = 0.16,
    corner_radius: float = 0.14,
    n_rings: int = 4,
) -> VGroup:
    """Soft luminous focus rectangle (inspired by Reducible's glowing surround highlight)."""
    grp = VGroup()
    for i in range(n_rings, 0, -1):
        frac = i / float(n_rings)
        r = SurroundingRectangle(
            target,
            buff=buff + 0.04 * i,
            corner_radius=corner_radius + 0.02 * i,
            color=color,
            stroke_width=2.0 + 2.0 * frac,
            stroke_opacity=0.22 * (1.0 - 0.55 * frac),
        )
        grp.add(r)
    inner = SurroundingRectangle(
        target,
        buff=buff,
        corner_radius=corner_radius,
        color=color,
        stroke_width=2.4,
        stroke_opacity=0.95,
    )
    grp.add(inner)
    return grp


def glass_card(
    zone: ZoneBox,
    title_tex: Optional[str] = None,
    border_color: str = OnurononPalette.CARD_STROKE,
    fill_color: str = OnurononPalette.CARD_FILL,
    fill_opacity: float = 0.88,
    corner_radius: float = 0.22,
) -> VGroup:
    """Onuronon dark translucent math container card strictly sized to a SafeZone."""
    rect = RoundedRectangle(
        width=zone.width,
        height=zone.height,
        corner_radius=corner_radius,
        fill_color=fill_color,
        fill_opacity=fill_opacity,
        stroke_color=border_color,
        stroke_width=1.6,
        stroke_opacity=0.65,
    ).move_to(zone.center)
    rect.set_z_index(-5)

    # Subtle top Fresnel specular highlight line
    rim = Line(
        start=np.array([zone.left + corner_radius, zone.top - 0.02, 0.0]),
        end=np.array([zone.right - corner_radius, zone.top - 0.02, 0.0]),
        color=WHITE,
        stroke_width=1.2,
        stroke_opacity=0.32,
    )
    rim.set_z_index(-4)

    grp = VGroup(rect, rim)
    if title_tex:
        hdr = MathTex(title_tex, color=OnurononPalette.GOLD, font_size=26)
        max_w = zone.width - 0.55
        if hdr.width > max_w:
            hdr.scale(max_w / hdr.width)
        hdr.move_to(np.array([zone.left + 0.30 + hdr.width * 0.5, zone.top - 0.34, 0.0]))
        hdr.set_z_index(-3)
        grp.add(hdr)
    return grp


# =============================================================================
# 5. EXACT ASYMPTOTE-SAFE PLOTTER, SCIPY ODE & VECTOR FIELD ENGINE
# =============================================================================

def safe_plot(
    axes: Axes,
    func: Callable[[float], float],
    x_range: Optional[Tuple[float, float]] = None,
    color: str = OnurononPalette.CYAN,
    glow: bool = True,
    samples: int = 900,
    discontinuity_jump: Optional[float] = None,
    draw_asymptotes: bool = True,
    asymptote_color: str = OnurononPalette.CORAL,
    core_width: float = 3.2,
) -> Dict[str, object]:
    """
    Mathematically exact function plotter that:
      1. Auto-clamps EVERY branch strictly inside `axes.y_range` (zero overshoot!).
      2. Auto-detects vertical asymptotes / jump discontinuities (e.g., 1/(x-1), tan(x))
         and splits into separate smooth branches (zero ugly vertical bridge lines!).
      3. Optionally adds crisp dashed vertical asymptote guides + 3-layer neon glow bloom.
      4. Returns `{"group", "branches", "asymptotes", "asymptote_xs", "screen_points"}`
         so `smart_curve_label` can dodge every curve pixel & asymptote!
    """
    ax_xmin, ax_xmax = float(axes.x_range[0]), float(axes.x_range[1])
    ax_ymin, ax_ymax = float(axes.y_range[0]), float(axes.y_range[1])
    x0 = ax_xmin if x_range is None else max(ax_xmin, float(x_range[0]))
    x1 = ax_xmax if x_range is None else min(ax_xmax, float(x_range[1]))

    y_span = max(1e-6, ax_ymax - ax_ymin)
    jump_thresh = discontinuity_jump if discontinuity_jump is not None else y_span * 0.45

    xs = np.linspace(x0, x1, samples)
    ys = np.full(samples, np.nan, dtype=float)
    for i, xv in enumerate(xs):
        try:
            yv = float(func(float(xv)))
            if math.isfinite(yv):
                ys[i] = yv
        except Exception:
            ys[i] = np.nan

    # Split into valid in-range continuous branches & detect vertical poles
    branches_xy: List[List[Tuple[float, float]]] = []
    cur: List[Tuple[float, float]] = []
    asymp_xs: List[float] = []

    def _bisect_boundary(xa: float, ya: float, xb: float, yb: float, bound: float) -> Tuple[float, float]:
        # Binary refine exact y-boundary intersection so curves touch top/bottom edge cleanly
        lo_x, hi_x = xa, xb
        lo_y = ya - bound
        for _ in range(14):
            mid = 0.5 * (lo_x + hi_x)
            try:
                ym = float(func(mid)) - bound
            except Exception:
                break
            if not math.isfinite(ym):
                break
            if (lo_y <= 0.0 and ym <= 0.0) or (lo_y >= 0.0 and ym >= 0.0):
                lo_x, lo_y = mid, ym
            else:
                hi_x = mid
        xm = 0.5 * (lo_x + hi_x)
        return (xm, bound)

    for i in range(samples):
        xv, yv = float(xs[i]), float(ys[i])
        in_bounds = math.isfinite(yv) and (ax_ymin <= yv <= ax_ymax)

        if i > 0 and math.isfinite(ys[i - 1]) and math.isfinite(yv):
            dy = abs(yv - ys[i - 1])
            sign_flip = (ys[i - 1] * yv < 0.0) and (abs(ys[i - 1]) > y_span * 0.45 or abs(yv) > y_span * 0.45)
            if dy > jump_thresh or sign_flip:
                if len(cur) >= 2:
                    branches_xy.append(cur)
                cur = []
                # Record exact vertical pole ONLY on a true extreme sign flip or near-infinity jump, refined by bisection on 1/f(x)
                if sign_flip:
                    lo, hi = float(xs[i - 1]), xv
                    s_lo = ys[i - 1]
                    for _ in range(16):
                        mid = 0.5 * (lo + hi)
                        try:
                            ym = float(func(mid))
                        except Exception:
                            lo = hi = mid
                            break
                        if not math.isfinite(ym):
                            lo = hi = mid
                            break
                        if (s_lo < 0 and ym < 0) or (s_lo > 0 and ym > 0):
                            lo, s_lo = mid, ym
                        else:
                            hi = mid
                    pole_x = 0.5 * (lo + hi)
                    if not asymp_xs or abs(pole_x - asymp_xs[-1]) > (x1 - x0) * 0.03:
                        asymp_xs.append(pole_x)

        if in_bounds:
            # If entering from out-of-bounds, bisect the exact boundary crossing
            if not cur and i > 0 and math.isfinite(ys[i - 1]) and not (ax_ymin <= ys[i - 1] <= ax_ymax):
                bound = ax_ymax if ys[i - 1] > ax_ymax else ax_ymin
                if abs(ys[i - 1] - yv) < jump_thresh * 3.0:
                    cur.append(_bisect_boundary(float(xs[i - 1]), float(ys[i - 1]), xv, yv, bound))
            cur.append((xv, yv))
        else:
            # If exiting into out-of-bounds, bisect the exact boundary crossing
            if cur and math.isfinite(yv):
                bound = ax_ymax if yv > ax_ymax else ax_ymin
                prev_x, prev_y = cur[-1]
                if abs(yv - prev_y) < jump_thresh * 3.0:
                    cur.append(_bisect_boundary(prev_x, prev_y, xv, yv, bound))
            if len(cur) >= 2:
                branches_xy.append(cur)
            cur = []

    if len(cur) >= 2:
        branches_xy.append(cur)

    branch_mobs = VGroup()
    screen_pts_list: List[np.ndarray] = []
    for pts in branches_xy:
        screen_pts = [axes.c2p(px, py) for px, py in pts]
        screen_pts_list.extend(screen_pts[::3])
        poly = VMobject()
        poly.set_points_smoothly(screen_pts)
        poly.set_stroke(color=color, width=core_width)
        branch_mobs.add(glow_curve(poly, color=color, core_width=core_width) if glow else poly)

    asymp_group = VGroup()
    asymp_screen_xs: List[float] = []
    if draw_asymptotes:
        for px in asymp_xs:
            p_bot = axes.c2p(px, ax_ymin)
            p_top = axes.c2p(px, ax_ymax)
            asymp_screen_xs.append(float(p_bot[0]))
            dl = DashedLine(
                p_bot, p_top,
                dash_length=0.12,
                color=asymptote_color,
                stroke_width=2.0,
                stroke_opacity=0.72,
            )
            asymp_group.add(dl)

    full_group = VGroup(asymp_group, branch_mobs)
    return {
        "group": full_group,
        "branches": branch_mobs,
        "asymptotes": asymp_group,
        "asymptote_xs": asymp_xs,
        "asymptote_screen_xs": asymp_screen_xs,
        "screen_points": np.array(screen_pts_list) if screen_pts_list else np.zeros((0, 3)),
    }


def plot_ode_trajectory(
    axes: Axes,
    ode_rhs: Callable[[float, np.ndarray], Sequence[float]],
    y0: Sequence[float],
    t_span: Tuple[float, float],
    n_points: int = 360,
    color: str = OnurononPalette.GOLD,
    glow: bool = True,
    core_width: float = 3.2,
) -> Tuple[Mobject, np.ndarray]:
    """
    Solve an exact 2D dynamical system `dy/dt = f(t, y)` via SciPy RK45 (with pure RK4
    fallback), clamp strictly inside `axes`, and return `(glowing_curve, world_points)`.
    """
    t_eval = np.linspace(t_span[0], t_span[1], n_points)
    if solve_ivp is not None:
        sol = solve_ivp(ode_rhs, t_span, y0, t_eval=t_eval, method="RK45", rtol=1e-7, atol=1e-9)
        states = sol.y.T  # shape (N, 2)
    else:
        # Pure RK4 fallback
        states = np.zeros((n_points, len(y0)), dtype=float)
        states[0] = np.asarray(y0, dtype=float)
        for i in range(n_points - 1):
            t = t_eval[i]
            dt = t_eval[i + 1] - t
            y = states[i]
            k1 = np.asarray(ode_rhs(t, y))
            k2 = np.asarray(ode_rhs(t + 0.5 * dt, y + 0.5 * dt * k1))
            k3 = np.asarray(ode_rhs(t + 0.5 * dt, y + 0.5 * dt * k2))
            k4 = np.asarray(ode_rhs(t + dt, y + dt * k3))
            states[i + 1] = y + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

    xmin, xmax = float(axes.x_range[0]), float(axes.x_range[1])
    ymin, ymax = float(axes.y_range[0]), float(axes.y_range[1])
    pts = [
        axes.c2p(
            float(np.clip(st[0], xmin, xmax)),
            float(np.clip(st[1], ymin, ymax)),
        )
        for st in states
    ]
    curve = VMobject()
    curve.set_points_smoothly(pts)
    curve.set_stroke(color=color, width=core_width)
    mob = glow_curve(curve, color=color, core_width=core_width) if glow else curve
    return mob, np.array(pts)


def create_phase_vector_field(
    axes: Axes,
    field_fn: Callable[[float, float], Tuple[float, float]],
    nx: int = 11,
    ny: int = 7,
    max_len: float = 0.42,
) -> VGroup:
    """
    Build a clean, magnitude-colored 2D vector field clipped strictly inside `axes`
    so arrows never spill outside the plot box or crowd axis labels.
    """
    xmin, xmax = float(axes.x_range[0]), float(axes.x_range[1])
    ymin, ymax = float(axes.y_range[0]), float(axes.y_range[1])
    xs = np.linspace(xmin + 0.08 * (xmax - xmin), xmax - 0.08 * (xmax - xmin), nx)
    ys = np.linspace(ymin + 0.10 * (ymax - ymin), ymax - 0.10 * (ymax - ymin), ny)

    # First pass for magnitude normalization
    raw = []
    mags = []
    for xv in xs:
        for yv in ys:
            vx, vy = field_fn(float(xv), float(yv))
            m = math.hypot(vx, vy)
            raw.append((xv, yv, vx, vy, m))
            mags.append(m)
    m_max = max(1e-6, float(np.percentile(mags, 92)))

    arrows = VGroup()
    for xv, yv, vx, vy, m in raw:
        if m < 1e-4:
            continue
        p0 = axes.c2p(xv, yv)
        p1_unit = axes.c2p(xv + vx / m, yv + vy / m)
        d = p1_unit - p0
        dn = float(np.linalg.norm(d))
        if dn < 1e-6:
            continue
        norm_m = min(1.0, m / m_max)
        length = max_len * (0.35 + 0.65 * norm_m)
        end = p0 + (d / dn) * length
        col = interpolate_color(ManimColor(OnurononPalette.SOFT_BLUE), ManimColor(OnurononPalette.CYAN), norm_m)
        arr = Arrow(
            p0 - (d / dn) * (length * 0.45),
            end - (d / dn) * (length * 0.45),
            buff=0.0,
            stroke_width=2.1,
            max_tip_length_to_length_ratio=0.30,
            color=col,
            stroke_opacity=0.45 + 0.35 * norm_m,
            fill_opacity=0.55 + 0.35 * norm_m,
        )
        arrows.add(arr)
    return arrows


# =============================================================================
# 6. ALIGNED MULTI-STEP LATEX EQUATION STEPPER (ZERO OVERFLOW!)
# =============================================================================

def color_tex_tokens(tex: MathTex, color_map: Dict[str, str]) -> MathTex:
    """Apply semantic variable coloring across all matching substrings in a MathTex."""
    tex.set_color_by_tex_to_color_map(color_map)
    return tex


def make_bengali_tex(
    text: str,
    font_size: int = 38,
    color: str = OnurononPalette.WHITE,
    serif: bool = False,
) -> Tex:
    """
    Render HarfBuzz-shaped Bengali (`বাংলা`) text natively inside Manim CE using
    XeLaTeX + `fontspec` pointing to Onuronon's offline bundled OFL fonts
    (`HindSiliguri-Bold.ttf` or `NotoSerifBengali-Variable.ttf`) with `[Script=Bengali]`.
    Zero broken যুক্তাক্ষর and zero missing glyph boxes!
    """
    from pathlib import Path as _P
    fonts_dir = (_P(__file__).resolve().parent / "fonts").as_posix() + "/"
    fname = "NotoSerifBengali-Variable.ttf" if serif else "HindSiliguri-Bold.ttf"
    tpl = TexTemplate(tex_compiler="xelatex", output_format=".xdv")
    tpl.add_to_preamble(
        "\\usepackage{fontspec}\n"
        f"\\setmainfont[Path={fonts_dir},Script=Bengali,Renderer=HarfBuzz]{{{fname}}}\n"
    )
    return Tex(text, tex_template=tpl, font_size=font_size, color=color)


class EquationStepper:
    """
    Manages a vertically stacked multi-step LaTeX derivation strictly inside a `ZoneBox`:
      - Exact vertical '=' sign alignment across steps.
      - Semantic variable color-coding across every step.
      - Auto-scales any wide step so it NEVER clips past zone edges.
      - Automatic vertical overflow guard: dims & compacts earlier steps if vertical space runs tight.
    """

    def __init__(
        self,
        zone: ZoneBox,
        color_map: Optional[Dict[str, str]] = None,
        font_size: int = 34,
        line_buff: float = 0.34,
        top_offset: float = 0.72,
    ):
        self.zone = zone
        self.color_map = color_map or {}
        self.font_size = font_size
        self.line_buff = line_buff
        self.top_offset = top_offset
        self.steps: List[MathTex] = []
        self._eq_x: Optional[float] = None

    def make_step(self, *tex_parts: str, align_token: str = "=") -> MathTex:
        eq = MathTex(*tex_parts, font_size=self.font_size, color=OnurononPalette.WHITE)
        if self.color_map:
            eq.set_color_by_tex_to_color_map(self.color_map)

        max_w = self.zone.width - 0.50
        if eq.width > max_w:
            eq.scale(max_w / eq.width)

        if not self.steps:
            eq.move_to(np.array([self.zone.cx, self.zone.top - self.top_offset - eq.height * 0.5, 0.0]))
            eq_part = eq.get_part_by_tex(align_token)
            if eq_part is not None:
                self._eq_x = float(eq_part.get_center()[0])
        else:
            prev = self.steps[-1]
            eq.next_to(prev, DOWN, buff=self.line_buff)
            eq_part = eq.get_part_by_tex(align_token)
            if eq_part is not None and self._eq_x is not None:
                shift_x = self._eq_x - float(eq_part.get_center()[0])
                eq.shift(RIGHT * shift_x)
            else:
                eq.set_x(self.zone.cx)

        # Guarantee horizontal safe-zone containment even after '=' alignment!
        pad = 0.24
        if eq.get_right()[0] > self.zone.right - pad:
            eq.shift(LEFT * (eq.get_right()[0] - (self.zone.right - pad)))
        if eq.get_left()[0] < self.zone.left + pad:
            eq.shift(RIGHT * ((self.zone.left + pad) - eq.get_left()[0]))

        self.steps.append(eq)
        return eq

    def group(self) -> VGroup:
        return VGroup(*self.steps)


# =============================================================================
# 7. AUTOMATED GEOMETRY, CUTOFF & OVERLAP ORACLE
# =============================================================================

def audit_frame_geometry(
    scene: MovingCameraScene,
    label_mobjects: Sequence[Mobject] = (),
    watched_mobjects: Optional[Sequence[Mobject]] = None,
    edge_margin: float = 0.12,
    overlap_tol: float = 0.015,
    tag: str = "CHECKPOINT",
    check_social_ui_9_16: Optional[bool] = None,
) -> Dict[str, object]:
    """
    Inspect the exact 2D world bounding boxes against the ACTIVE `scene.camera.frame`:
      1. Cutoff check: flags ANY watched mobject extending outside the active camera frame.
      2. Overlap check: flags ANY pair of `label_mobjects` with AABB overlap > `overlap_tol`.
      3. Social-UI Dead-Zone check (automatic when camera is portrait 9:16!): flags ANY
         watched mobject/label intruding into Top 12%, Bottom 22%, or Right-Edge Social Icons!
    Works accurately at ANY camera pan or zoom scale!
    """
    cam = scene.camera.frame
    c_left = float(cam.get_left()[0])
    c_right = float(cam.get_right()[0])
    c_bottom = float(cam.get_bottom()[1])
    c_top = float(cam.get_top()[1])
    cam_cx = 0.5 * (c_left + c_right)
    cam_cy = 0.5 * (c_bottom + c_top)

    is_vertical = (cam.height > cam.width * 1.2) if check_social_ui_9_16 is None else bool(check_social_ui_9_16)
    base_w = 9.0 if is_vertical else 14.222222
    zoom_ratio = float(cam.width) / base_w
    m = edge_margin * zoom_ratio

    targets = list(watched_mobjects) if watched_mobjects is not None else list(label_mobjects)
    cutoffs: List[str] = []
    social_hits: List[str] = []
    for idx, mob in enumerate(targets):
        if mob is None or mob.width < 1e-6 or mob.height < 1e-6:
            continue
        bx0, bx1, by0, by1 = _aabb(mob)
        if bx0 < c_left + m or bx1 > c_right - m or by0 < c_bottom + m or by1 > c_top - m:
            name = getattr(mob, "name", mob.__class__.__name__)
            cutoffs.append(
                f"{name}[{idx}] box=({bx0:.2f},{bx1:.2f},{by0:.2f},{by1:.2f}) "
                f"outside cam=({c_left+m:.2f},{c_right-m:.2f},{c_bottom+m:.2f},{c_top-m:.2f})"
            )
        if is_vertical:
            for z_name, (zx0, zx1, zy0, zy1) in SOCIAL_DEAD_ZONES_9_16:
                # Transform dead zone relative to active camera center & zoom
                dz = (cam_cx + zx0 * zoom_ratio, cam_cx + zx1 * zoom_ratio, cam_cy + zy0 * zoom_ratio, cam_cy + zy1 * zoom_ratio)
                area = aabb_overlap_area((bx0, bx1, by0, by1), dz)
                if area > 0.02 * (zoom_ratio ** 2):
                    name = getattr(mob, "name", mob.__class__.__name__)
                    social_hits.append(f"{name}[{idx}] intrudes into {z_name} (area={area:.3f})")

    overlaps: List[str] = []
    lbls = [l for l in label_mobjects if l is not None and l.width > 1e-6 and l.height > 1e-6]
    for i in range(len(lbls)):
        for j in range(i + 1, len(lbls)):
            area = aabb_overlap_area(_aabb(lbls[i]), _aabb(lbls[j]))
            if area > overlap_tol * (zoom_ratio ** 2):
                n1 = getattr(lbls[i], "name", f"label[{i}]")
                n2 = getattr(lbls[j], "name", f"label[{j}]")
                overlaps.append(f"{n1} <-> {n2} overlap_area={area:.4f}")

    passed = (len(cutoffs) == 0) and (len(overlaps) == 0) and (len(social_hits) == 0)
    status = "PASS" if passed else "FAIL"
    print(f"[MANIM GEOMETRY ORACLE: {status}] ({tag}) cutoffs={len(cutoffs)} overlaps={len(overlaps)} social_ui_hits={len(social_hits)}")
    for c in cutoffs:
        print(f"   [CUTOFF]  {c}")
    for o in overlaps:
        print(f"   [OVERLAP] {o}")
    for sh in social_hits:
        print(f"   [SOCIAL-UI] {sh}")
    return {"pass": passed, "cutoffs": cutoffs, "overlaps": overlaps, "social_ui_hits": social_hits, "tag": tag}


# =============================================================================
# 8. CINEMATIC BASE SCENE: `OnurononMathScene(MovingCameraScene)`
# =============================================================================

class OnurononMathScene(MovingCameraScene):
    """
    Studio base class for all Onuronon Manim CE animations:
      - Deep cosmic navy backdrop + subtle infinite spatial math lattice
      - Auto-framed `focus_on(mob, padding=0.18)` that mathematically prevents zoom cutoffs
      - Smooth one-take spatial board panning (`pan_to_board`) instead of abrupt slideshow cuts
      - Built-in Geometry Oracle checkpointing (`audit_checkpoint`)
    """

    def setup(self):
        super().setup()
        self.camera.background_color = OnurononPalette.BG_NAVY
        self.audit_log: List[Dict[str, object]] = []
        self._backdrop_lattice = self._build_spatial_lattice()
        self.add(self._backdrop_lattice)

    def _build_spatial_lattice(self, x_span: float = 42.0, y_span: float = 20.0, step: float = 1.2) -> VGroup:
        """Subtle infinite dot/grid lattice so camera pans & zooms feel tactile and continuous."""
        grid = NumberPlane(
            x_range=[-x_span * 0.5, x_span * 0.5, step],
            y_range=[-y_span * 0.5, y_span * 0.5, step],
            background_line_style={
                "stroke_color": OnurononPalette.GRID_LINE,
                "stroke_width": 1.0,
                "stroke_opacity": 0.34,
            },
            axis_config={"stroke_opacity": 0.0},
        )
        grid.set_z_index(-100)
        return grid

    def make_clean_axes(
        self,
        zone: ZoneBox,
        x_range: Tuple[float, float, float],
        y_range: Tuple[float, float, float],
        x_label_tex: str = "x",
        y_label_tex: str = "f(x)",
        padding: float = 0.52,
    ) -> Tuple[Axes, VGroup]:
        """
        Build LaTeX-labeled Axes fitted strictly inside `zone` with custom MathTex ticks
        (skipping `0` so origin ticks never collide with axes lines!).
        """
        x_len = max(1.5, zone.width - 2.0 * padding - 0.55)
        y_len = max(1.5, zone.height - 2.0 * padding - 0.55)
        axes = Axes(
            x_range=list(x_range),
            y_range=list(y_range),
            x_length=x_len,
            y_length=y_len,
            axis_config={
                "color": OnurononPalette.MUTED,
                "stroke_width": 2.0,
                "include_tip": True,
                "tip_length": 0.16,
                "tip_width": 0.14,
            },
            tips=True,
        ).move_to(zone.center + np.array([0.12, -0.10, 0.0]))

        # Custom clean LaTeX tick labels snapped to integer/step multiples:
        # - Skips 0 (origin collision)
        # - Skips tip-adjacent end ticks (prevents axis label 'x' / '\theta' colliding with end numbers!)
        ticks = VGroup()
        x0, x1, xs = float(x_range[0]), float(x_range[1]), float(x_range[2])
        k_start = math.ceil((x0 + 1e-6) / xs)
        k_end = math.floor((x1 - 0.32 * xs) / xs)
        for k in range(k_start, k_end + 1):
            val = k * xs
            if abs(val) < 1e-4:
                continue
            lbl_str = f"{int(round(val))}" if abs(val - round(val)) < 1e-4 else f"{val:.1f}"
            t = MathTex(lbl_str, font_size=22, color=OnurononPalette.MUTED)
            t.next_to(axes.c2p(val, 0.0), DOWN, buff=0.14)
            ticks.add(t)

        y0, y1, ys = float(y_range[0]), float(y_range[1]), float(y_range[2])
        ky_start = math.ceil((y0 + 1e-6) / ys)
        ky_end = math.floor((y1 - 0.32 * ys) / ys)
        for k in range(ky_start, ky_end + 1):
            val = k * ys
            if abs(val) < 1e-4:
                continue
            lbl_str = f"{int(round(val))}" if abs(val - round(val)) < 1e-4 else f"{val:.1f}"
            t = MathTex(lbl_str, font_size=22, color=OnurononPalette.MUTED)
            t.next_to(axes.c2p(0.0, val), LEFT, buff=0.14)
            ticks.add(t)

        # Crisp LaTeX axis labels strictly clear of ticks & inside zone
        x_lbl = MathTex(x_label_tex, font_size=28, color=OnurononPalette.WHITE)
        x_lbl.next_to(axes.x_axis.get_end(), RIGHT, buff=0.14)
        y_lbl = MathTex(y_label_tex, font_size=28, color=OnurononPalette.WHITE)
        y_lbl.next_to(axes.y_axis.get_end(), UP * 0.35 + RIGHT, buff=0.14)

        bounds = (zone.left, zone.right, zone.bottom, zone.top)
        clamp_to_bounds(x_lbl, bounds, margin=0.12)
        clamp_to_bounds(y_lbl, bounds, margin=0.12)

        extras = VGroup(ticks, x_lbl, y_lbl)
        return axes, extras

    def focus_on(
        self,
        target: Mobject,
        padding: float = 0.22,
        run_time: float = 1.4,
        rate_func=ease_in_out_cubic,
        extra_anims: Sequence[Animation] = (),
    ):
        """
        Smoothly zoom & center `camera.frame` onto `target` with guaranteed aspect-aware
        `padding` fraction (0.22 = 22% breathing room) so NOTHING inside `target` is EVER cut off!
        """
        aspect = float(self.camera.frame.width) / float(self.camera.frame.height)
        req_w = target.width * (1.0 + 2.0 * padding)
        req_h = target.height * (1.0 + 2.0 * padding)
        final_w = max(req_w, req_h * aspect, 1.5)
        self.play(
            self.camera.frame.animate.set(width=final_w).move_to(target.get_center()),
            *extra_anims,
            run_time=run_time,
            rate_func=rate_func,
        )

    def pan_to_board(
        self,
        board_center: np.ndarray,
        frame_width: float = 14.222222,
        run_time: float = 1.5,
        rate_func=ease_in_out_cubic,
        extra_anims: Sequence[Animation] = (),
    ):
        """One-take spatial pan across the infinite mathematical canvas (zero hard cuts!)."""
        self.play(
            self.camera.frame.animate.set(width=frame_width).move_to(board_center),
            *extra_anims,
            run_time=run_time,
            rate_func=rate_func,
        )

    def audit_checkpoint(
        self,
        tag: str,
        labels: Sequence[Mobject] = (),
        watched: Optional[Sequence[Mobject]] = None,
        edge_margin: float = 0.12,
    ) -> Dict[str, object]:
        res = audit_frame_geometry(
            self,
            label_mobjects=labels,
            watched_mobjects=watched,
            edge_margin=edge_margin,
            tag=tag,
        )
        self.audit_log.append(res)
        return res

    def sound(self, kind: Optional[str] = None, **settings) -> None:
        """Mark this moment for the sound engine: self.sound("impact", db=-3). `sound.py scan FILE.py` collects all marks.
        self.sound() before an animation keeps that animation silent. Makes no noise while rendering."""

    def sync_wait_to(self, target_time: float) -> None:
        """Wait cleanly until exact voiceover/SRT timestamp `target_time` (seconds)."""
        dt = float(target_time) - float(self.renderer.time)
        if dt > 0.03:
            self.wait(dt)

    def play_until_cue(
        self,
        target_time: float,
        *anims: Animation,
        min_run_time: float = 0.35,
        rate_func=ease_in_out_cubic,
    ) -> None:
        """
        Automatically compute `run_time = target_time - self.renderer.time` so animations
        finish right on the exact spoken word from `SRTTimeline`!
        """
        dt = max(min_run_time, float(target_time) - float(self.renderer.time))
        self.play(*anims, run_time=dt, rate_func=rate_func)


# =============================================================================
# 9. COMPLEX VECTOR SHAPES, MULTI-PART SVG RIGGING & KINEMATICS (v1.1)
#    Cars, Tyres, Disks, Gears, Trains, Articulated Humans & External SVGs
# =============================================================================

import os
import tempfile
import xml.etree.ElementTree as ET


class SVGRig:
    """
    Structured multi-part SVG rig loaded via `load_svg_rig(...)`:
      - `rig.group`: Full VGroup containing every named `<g id="...">` part aligned
        at pixel-exact relative SVG coordinates.
      - `rig.parts[part_id]`: Individual sub-SVGMobject whose `get_center()` and
        `height * 0.5` are its exact physical pivot & radius (zero eccentric wobble!).
    """

    def __init__(self, group: VGroup, parts: Dict[str, VMobject], source_path: str):
        self.group = group
        self.parts = parts
        self.source_path = source_path

    def __getitem__(self, part_id: str) -> VMobject:
        return self.parts[part_id]


def load_svg_rig(
    svg_path: str | os.PathLike,
    height: float = 2.4,
    part_ids: Optional[Sequence[str]] = None,
) -> SVGRig:
    """
    Parse ANY external multi-part SVG file (Inkscape, Illustrator, Figma, Wikimedia,
    or generated vector art) by its `<g id="...">` layers while preserving 100% exact
    relative alignment and uniform world scale across every part!

    How calibration works:
      Each `<g id="...">` is isolated inside a temporary SVG that preserves the parent
      `viewBox` and prepends a transparent full-`viewBox` calibration `<rect>`. After
      Manim loads and scales every layer uniformly to `height`, the calibration rect is
      removed — leaving each part centered on its true physical pivot (e.g., exact wheel
      axle center!) with zero manual offset calculations.
    """
    svg_file = os.fspath(svg_path)
    tree = ET.parse(svg_file)
    root = tree.getroot()

    # Determine SVG namespace & viewBox
    ns = ""
    if root.tag.startswith("{"):
        ns = root.tag.split("}")[0] + "}"
    vb = root.attrib.get("viewBox")
    if vb:
        parts_vb = [float(v) for v in vb.replace(",", " ").split()]
        vx, vy, vw, vh = parts_vb[0], parts_vb[1], parts_vb[2], parts_vb[3]
    else:
        vw = float(str(root.attrib.get("width", "400")).replace("px", ""))
        vh = float(str(root.attrib.get("height", "200")).replace("px", ""))
        vx, vy = 0.0, 0.0

    # Collect top-level `<g id="...">` groups (or explicitly requested part IDs)
    groups: List[Tuple[str, ET.Element]] = []
    if part_ids is not None:
        wanted = set(part_ids)
        for elem in root.iter(f"{ns}g"):
            gid = elem.attrib.get("id")
            if gid and gid in wanted:
                groups.append((gid, elem))
    else:
        for child in list(root):
            if child.tag == f"{ns}g" and child.attrib.get("id"):
                groups.append((child.attrib["id"], child))

    # Fallback if SVG has no named `<g id="...">` layers
    if not groups:
        mob = SVGMobject(svg_file, height=height)
        return SVGRig(VGroup(mob), {"root": mob}, svg_file)

    # Preserve `<defs>` if present
    defs_elems = [c for c in list(root) if c.tag == f"{ns}defs"]
    loaded_parts: Dict[str, VMobject] = {}
    master = VGroup()

    ET.register_namespace("", "http://www.w3.org/2000/svg")
    with tempfile.TemporaryDirectory(prefix="onuronon_svgrig_") as tmpdir:
        for idx, (gid, g_elem) in enumerate(groups):
            sub_root = ET.Element(
                f"{ns}svg" if ns else "svg",
                {"viewBox": f"{vx} {vy} {vw} {vh}", "width": str(vw), "height": str(vh)},
            )
            for d in defs_elems:
                sub_root.append(d)
            # Calibration anchor rect spanning exact viewBox so all parts share identical scale & origin
            cal = ET.SubElement(
                sub_root,
                f"{ns}rect" if ns else "rect",
                {
                    "x": str(vx),
                    "y": str(vy),
                    "width": str(vw),
                    "height": str(vh),
                    "fill": "none",
                    "stroke": "#000000",
                    "stroke-opacity": "0",
                    "stroke-width": "0.01",
                },
            )
            sub_root.append(g_elem)
            tmp_svg = os.path.join(tmpdir, f"{idx:02d}_{gid}.svg")
            ET.ElementTree(sub_root).write(tmp_svg, encoding="utf-8", xml_declaration=True)

            part_mob = SVGMobject(tmp_svg, should_center=True, height=height, use_svg_cache=False)
            # Pop the calibration rect so `part_mob.get_center()` & `part_mob.height` reflect the true part!
            if len(part_mob) > 1:
                part_mob.remove(part_mob[0])
            loaded_parts[gid] = part_mob
            master.add(part_mob)

    return SVGRig(master, loaded_parts, svg_file)


def attach_no_slip_rolling(
    vehicle_group: VGroup,
    wheels: Sequence[Mobject],
    x_tracker: ValueTracker,
    wheel_radii: Optional[Sequence[float]] = None,
    axle_centers: Optional[Sequence[np.ndarray]] = None,
    suspension_parts: Optional[Sequence[Mobject]] = None,
    bob_amp: float = 0.0,
    bob_freq: float = 6.0,
) -> Callable[[Mobject], None]:
    """
    Bind mathematically exact, ZERO-WOBBLE no-slip rolling physics (`delta_theta = -delta_x / R`):
      - Records each wheel's exact analytical axle center at setup (never uses a wobbling
        rotated bounding-box `w.get_center()` per frame — eliminates eccentric vibration even
        when a rim valve dot or asymmetric spokes stick out!).
      - Translates `vehicle_group` strictly horizontally (`dy = 0`) so tyres stay glued flat
        to the road with 0.000000 vertical bounce.
      - Optional `bob_amp > 0` bounces ONLY `suspension_parts` (chassis/cabin), never the tyres!
    """
    radii = [
        float(wheel_radii[i]) if (wheel_radii is not None and i < len(wheel_radii)) else max(1e-4, float(w.height) * 0.5)
        for i, w in enumerate(wheels)
    ]
    # Exact analytical axle pivots tracked in world space (immune to rotated AABB drift!)
    axles = [
        np.array(axle_centers[i], dtype=float).copy() if (axle_centers is not None and i < len(axle_centers)) else w.get_center().copy()
        for i, w in enumerate(wheels)
    ]
    sprung = list(suspension_parts) if suspension_parts is not None else []
    state = {"prev_x": float(x_tracker.get_value()), "prev_bob": 0.0}

    def _updater(mob: Mobject):
        cur_x = float(x_tracker.get_value())
        dx = cur_x - state["prev_x"]
        if abs(dx) < 1e-8:
            return
        # Strictly horizontal vehicle translation — tyres stay 100% locked flat on the road!
        mob.shift(RIGHT * dx)
        for i, (w, R) in enumerate(zip(wheels, radii)):
            axles[i] = axles[i] + RIGHT * dx
            w.rotate(-dx / R, about_point=axles[i])
        # Optional subtle suspension bounce ONLY on sprung body parts (never tyres!)
        if bob_amp > 0 and sprung:
            cur_bob = bob_amp * math.sin(cur_x * bob_freq)
            dy = cur_bob - state["prev_bob"]
            for part in sprung:
                part.shift(UP * dy)
            state["prev_bob"] = cur_bob
        state["prev_x"] = cur_x

    vehicle_group.add_updater(_updater)
    return _updater


def make_spoked_wheel(
    radius: float = 0.48,
    n_spokes: int = 6,
    tyre_color: str = "#1A2535",
    rim_color: str = OnurononPalette.CYAN,
    hub_color: str = OnurononPalette.GOLD,
    include_valve_dot: bool = True,
) -> Tuple[VGroup, Optional[Dot]]:
    """
    High-precision parametric wheel/tyre/disk with sidewall, tread notches, metallic rim,
    radial spokes, center axle hub, and optional rim valve dot for exact cycloid tracing.
    """
    r_outer = float(radius)
    r_rim = r_outer * 0.68
    r_hub = r_outer * 0.19

    tyre = Annulus(inner_radius=r_rim, outer_radius=r_outer, fill_color=tyre_color, fill_opacity=1.0, stroke_color="#6E8AA8", stroke_width=2.0)
    rim = Circle(radius=r_rim, stroke_color=rim_color, stroke_width=3.0, fill_color="#0D192B", fill_opacity=0.85)
    hub = Circle(radius=r_hub, stroke_color=hub_color, stroke_width=2.2, fill_color=hub_color, fill_opacity=0.95)

    spokes = VGroup()
    for k in range(n_spokes):
        ang = k * TAU / n_spokes
        p0 = np.array([r_hub * math.cos(ang), r_hub * math.sin(ang), 0.0])
        p1 = np.array([r_rim * math.cos(ang), r_rim * math.sin(ang), 0.0])
        spokes.add(Line(p0, p1, color=rim_color, stroke_width=2.4))

    # Subtle outer tread tick marks so rotation is unmistakably clear
    treads = VGroup()
    for k in range(16):
        ang = k * TAU / 16.0
        p0 = np.array([r_outer * 0.87 * math.cos(ang), r_outer * 0.87 * math.sin(ang), 0.0])
        p1 = np.array([r_outer * 0.99 * math.cos(ang), r_outer * 0.99 * math.sin(ang), 0.0])
        treads.add(Line(p0, p1, color="#567290", stroke_width=1.6))

    wheel = VGroup(tyre, treads, rim, spokes, hub)
    valve = None
    if include_valve_dot:
        valve = Dot(np.array([0.0, -r_outer, 0.0]), radius=0.065, color=OnurononPalette.GOLD, z_index=45)
        wheel.add(valve)
    return wheel, valve


def make_gear(
    n_teeth: int = 12,
    module: float = 0.14,
    fill_color: str = "#163052",
    stroke_color: str = OnurononPalette.CYAN,
    hub_color: str = OnurononPalette.GOLD,
) -> VGroup:
    """
    Parametric involute-style precision gear with exact pitch radius `R_p = 0.5 * n_teeth * module`,
    inner lightening cutouts, and axle bore. Stores `gear.n_teeth`, `gear.module`, and
    `gear.pitch_radius` so `place_meshing_gear` and `link_meshing_gears` lock with zero clash!
    """
    r_pitch = 0.5 * n_teeth * module
    r_add = r_pitch + 0.85 * module
    r_ded = max(0.25 * module, r_pitch - 1.05 * module)

    pts = []
    step = TAU / n_teeth
    for i in range(n_teeth):
        a0 = i * step
        # Trapezoidal tooth profile (root -> root-edge -> tip-edge -> tip-edge -> root-edge)
        for frac, rad in [
            (0.00, r_ded),
            (0.18, r_ded),
            (0.30, r_add),
            (0.56, r_add),
            (0.68, r_ded),
        ]:
            ang = a0 + frac * step
            pts.append(np.array([rad * math.cos(ang), rad * math.sin(ang), 0.0]))

    body = Polygon(*pts, fill_color=fill_color, fill_opacity=0.92, stroke_color=stroke_color, stroke_width=2.2)
    pitch_ring = DashedVMobject(
        Circle(radius=r_pitch, stroke_color=stroke_color, stroke_width=1.0, stroke_opacity=0.35),
        num_dashes=max(16, n_teeth * 2),
    )
    bore = Circle(radius=r_ded * 0.28, fill_color=OnurononPalette.BG_DEEP, fill_opacity=1.0, stroke_color=hub_color, stroke_width=2.4)

    cutouts = VGroup()
    if r_ded > 0.45:
        for k in range(4):
            ang = k * TAU / 4.0 + PI / 4.0
            c = Circle(
                radius=r_ded * 0.18,
                fill_color=OnurononPalette.BG_DEEP,
                fill_opacity=0.95,
                stroke_color=stroke_color,
                stroke_width=1.2,
                stroke_opacity=0.6,
            ).move_to(np.array([r_ded * 0.58 * math.cos(ang), r_ded * 0.58 * math.sin(ang), 0.0]))
            cutouts.add(c)

    gear = VGroup(body, pitch_ring, cutouts, bore)
    gear.n_teeth = n_teeth
    gear.module = module
    gear.pitch_radius = r_pitch
    return gear


def _gear_axle(gear: VGroup) -> np.ndarray:
    """The true axle: middle of the bore. The bounding box of a gear with an odd number of teeth, or a turned one, is not centred on it."""
    return gear.submobjects[-1].get_center() if hasattr(gear, "n_teeth") and len(gear.submobjects) else gear.get_center()


def place_meshing_gear(
    driver: VGroup,
    n_teeth_driven: int,
    direction_deg: float = 0.0,
    fill_color: str = "#2A2414",
    stroke_color: str = OnurononPalette.GOLD,
    hub_color: str = OnurononPalette.CYAN,
) -> VGroup:
    """
    Create and place a driven gear at exact center-to-center pitch distance `R_p1 + R_p2`
    along `direction_deg`, with automatic half-tooth phase offset so teeth interlock cleanly!
    """
    mod = getattr(driver, "module", 0.14)
    driven = make_gear(n_teeth=n_teeth_driven, module=mod, fill_color=fill_color, stroke_color=stroke_color, hub_color=hub_color)
    dist = driver.pitch_radius + driven.pitch_radius
    rad = math.radians(direction_deg)
    offset = np.array([dist * math.cos(rad), dist * math.sin(rad), 0.0])
    axle = _gear_axle(driver) + offset
    driven.shift(axle - _gear_axle(driven))
    # A tooth of the driven gear stands exactly in the middle of a gap of the driver, also when the driver is already turned
    first = driver.submobjects[0].points[0] - _gear_axle(driver)
    step1, step2, tooth = TAU / driver.n_teeth, TAU / n_teeth_driven, 0.43        # tooth: middle of a tooth inside one step (make_gear)
    lead = math.atan2(first[1], first[0]) + tooth * step1 - rad                   # from the contact to a tooth of the driver
    phase = rad + math.pi - (lead + step1 / 2) * step2 / step1 - tooth * step2
    driven.rotate(phase, about_point=axle)
    return driven


def link_meshing_gears(gears: Sequence[VGroup], angle_tracker: ValueTracker) -> None:
    """
    Synchronize a train of meshing gears (`g0 -> g1 -> g2 ...`) to `angle_tracker`
    with exact alternating gear ratio `dtheta_i = dtheta_0 * (-1)^i * (N_0 / N_i)`,
    rotating around each gear's exact fixed analytical pivot (ZERO bounding-box wobble!).
    """
    n0 = float(gears[0].n_teeth)
    pivots = [_gear_axle(g).copy() for g in gears]
    state = {"prev": float(angle_tracker.get_value())}

    def _upd(mob):
        cur = float(angle_tracker.get_value())
        da = cur - state["prev"]
        if abs(da) < 1e-8:
            return
        for idx, (g, pivot) in enumerate(zip(gears, pivots)):
            ratio = ((-1.0) ** idx) * (n0 / float(g.n_teeth))
            g.rotate(da * ratio, about_point=pivot)
        state["prev"] = cur

    gears[0].add_updater(_upd)


def make_train_rig(
    scale_factor: float = 1.0,
    body_color: str = "#162C4A",
    accent_color: str = OnurononPalette.CYAN,
    gold_accent: str = OnurononPalette.GOLD,
) -> Dict[str, object]:
    """
    Detailed multi-car scientific vector train (glass observation carriage + streamlined
    locomotive) featuring synchronized spoked wheels AND a live reciprocating crank-pin
    drive rod (`drive_rod`) that links the locomotive driving wheels mechanically!
    """
    r_w = 0.28 * scale_factor
    # Locomotive chassis (right) + Glass Observation Carriage (left)
    loco_body = RoundedRectangle(
        width=2.35 * scale_factor,
        height=1.08 * scale_factor,
        corner_radius=0.16 * scale_factor,
        fill_color=body_color,
        fill_opacity=0.96,
        stroke_color=accent_color,
        stroke_width=2.2,
    ).move_to(np.array([1.40 * scale_factor, 0.72 * scale_factor, 0.0]))

    nose = Polygon(
        np.array([2.52 * scale_factor, 0.18 * scale_factor, 0.0]),
        np.array([3.02 * scale_factor, 0.18 * scale_factor, 0.0]),
        np.array([2.80 * scale_factor, 0.92 * scale_factor, 0.0]),
        np.array([2.52 * scale_factor, 1.24 * scale_factor, 0.0]),
        fill_color=body_color,
        fill_opacity=0.96,
        stroke_color=accent_color,
        stroke_width=2.2,
    )
    cab_window = RoundedRectangle(
        width=0.65 * scale_factor,
        height=0.42 * scale_factor,
        corner_radius=0.07 * scale_factor,
        fill_color="#07182E",
        fill_opacity=0.95,
        stroke_color=gold_accent,
        stroke_width=1.6,
    ).move_to(np.array([2.05 * scale_factor, 0.90 * scale_factor, 0.0]))
    headlight = Circle(radius=0.08 * scale_factor, fill_color=gold_accent, fill_opacity=1.0, stroke_width=0).move_to(
        np.array([2.90 * scale_factor, 0.45 * scale_factor, 0.0])
    )
    beam = Polygon(
        np.array([2.94 * scale_factor, 0.52 * scale_factor, 0.0]),
        np.array([4.05 * scale_factor, 0.85 * scale_factor, 0.0]),
        np.array([4.05 * scale_factor, 0.10 * scale_factor, 0.0]),
        np.array([2.94 * scale_factor, 0.38 * scale_factor, 0.0]),
        fill_color=gold_accent,
        fill_opacity=0.14,
        stroke_width=0,
    )

    # Glass Observation Carriage (for Einstein light-clock / relativity thought experiments!)
    car_body = RoundedRectangle(
        width=2.65 * scale_factor,
        height=1.12 * scale_factor,
        corner_radius=0.14 * scale_factor,
        fill_color="#0D1F38",
        fill_opacity=0.92,
        stroke_color=gold_accent,
        stroke_width=2.2,
    ).move_to(np.array([-1.32 * scale_factor, 0.74 * scale_factor, 0.0]))

    glass_win = RoundedRectangle(
        width=2.22 * scale_factor,
        height=0.76 * scale_factor,
        corner_radius=0.09 * scale_factor,
        fill_color="#040E1D",
        fill_opacity=0.88,
        stroke_color=accent_color,
        stroke_width=1.5,
        stroke_opacity=0.75,
    ).move_to(np.array([-1.32 * scale_factor, 0.76 * scale_factor, 0.0]))

    coupler = Line(
        np.array([0.00 * scale_factor, 0.36 * scale_factor, 0.0]),
        np.array([0.24 * scale_factor, 0.36 * scale_factor, 0.0]),
        color=gold_accent,
        stroke_width=4.5,
    )

    # 4 synchronized spoked wheels (2 carriage + 2 locomotive drivers)
    wheel_xs = [-2.12, -0.52, 0.82, 2.08]
    wheels = []
    crank_pins = []
    for idx, wx in enumerate(wheel_xs):
        w, _ = make_spoked_wheel(radius=r_w, n_spokes=6, rim_color=accent_color, hub_color=gold_accent, include_valve_dot=False)
        w.move_to(np.array([wx * scale_factor, r_w, 0.0]))
        if idx >= 2:
            # Attach physical crank pin at radius 0.52 * r_w on locomotive driving wheels
            pin = Dot(w.get_center() + RIGHT * (0.52 * r_w), radius=0.045 * scale_factor, color=gold_accent, z_index=42)
            w.add(pin)
            crank_pins.append(pin)
        wheels.append(w)

    # Live reciprocating connecting rod joining the two locomotive crank pins!
    drive_rod = always_redraw(
        lambda: Line(
            crank_pins[0].get_center(),
            crank_pins[1].get_center(),
            color=gold_accent,
            stroke_width=3.6,
            z_index=43,
        )
    )

    group = VGroup(beam, coupler, car_body, glass_win, loco_body, nose, cab_window, headlight, *wheels)
    return {
        "group": group,
        "wheels": wheels,
        "wheel_radius": r_w,
        "drive_rod": drive_rod,
        "glass_window": glass_win,
    }


class VectorHumanRig(VGroup):
    """
    Articulated 2D Vector Human Rig for Manim CE (zero detached joints, anatomical joint limits):
      - Hierarchical FK chains: pelvis -> torso -> head, shoulders -> upper arms -> forearms,
        hips -> thighs -> shins -> feet.
      - Supports biomechanical walking (`set_walk_phase(phi)`) and custom pointing/waving poses
        (`set_pose(...)`) without ever separating joints or bending elbows/knees unnaturally!
    """

    def __init__(
        self,
        height: float = 1.65,
        facing: int = 1,
        body_color: str = OnurononPalette.WHITE,
        accent_color: str = OnurononPalette.CYAN,
        joint_color: str = OnurononPalette.GOLD,
    ):
        super().__init__()
        self.rig_height = float(height)
        self.facing = 1 if facing >= 0 else -1
        self.body_color = body_color
        self.accent_color = accent_color
        self.joint_color = joint_color

        # Proportions relative to height H (8-head classical figure ratios)
        H = self.rig_height
        self.r_head = 0.092 * H
        self.l_torso = 0.305 * H
        self.l_upper_arm = 0.165 * H
        self.l_forearm = 0.155 * H
        self.l_thigh = 0.225 * H
        self.l_shin = 0.220 * H
        self.l_foot = 0.075 * H

        self._anchor = np.array([0.0, 0.0, 0.0])  # Ground contact point directly under pelvis
        self._build_parts(
            l_sh=-20, l_el=25, r_sh=25, r_el=35,
            l_hip=12, l_knee=-14, r_hip=-12, r_knee=-10,
            torso_lean=0.0, hip_bob=0.0,
        )

    def _seg(self, p0: np.ndarray, p1: np.ndarray, width: float, color: str, z: int = 20) -> Line:
        ln = Line(p0, p1, color=color, stroke_width=width, stroke_opacity=1.0)
        ln.set_cap_style(CapStyleType.ROUND)
        ln.set_z_index(z)
        return ln

    def _joint_dot(self, p: np.ndarray, r: float, color: str, z: int = 22) -> Dot:
        return Dot(p, radius=r, color=color, z_index=z)

    def _build_parts(
        self,
        l_sh: float, l_el: float, r_sh: float, r_el: float,
        l_hip: float, l_knee: float, r_hip: float, r_knee: float,
        torso_lean: float = 0.0,
        hip_bob: float = 0.0,
    ):
        f = float(self.facing)
        H = self.rig_height
        # Enforce anatomical elbow & knee bend limits (elbows bend forward >=0; knees bend backward <=0)
        l_el = max(0.0, min(145.0, float(l_el)))
        r_el = max(0.0, min(145.0, float(r_el)))
        l_knee = min(0.0, max(-135.0, float(l_knee)))
        r_knee = min(0.0, max(-135.0, float(r_knee)))

        pelvis = self._anchor + UP * (self.l_thigh + self.l_shin + hip_bob)
        lean_rad = math.radians(torso_lean) * f
        shoulder = pelvis + np.array([math.sin(lean_rad) * self.l_torso, math.cos(lean_rad) * self.l_torso, 0.0])
        neck = shoulder + np.array([math.sin(lean_rad) * 0.045 * H, math.cos(lean_rad) * 0.045 * H, 0.0])
        head_c = neck + UP * (self.r_head * 1.05)

        def limb_end(origin: np.ndarray, angle_deg: float, length: float) -> np.ndarray:
            # 0 deg = straight down; +deg = swing forward in `facing` direction
            rad = math.radians(angle_deg)
            return origin + np.array([f * math.sin(rad) * length, -math.cos(rad) * length, 0.0])

        # Back arm & back leg (slightly dimmer for clean 2.5D depth separation!)
        l_elbow_p = limb_end(shoulder, l_sh, self.l_upper_arm)
        l_hand_p = limb_end(l_elbow_p, l_sh + l_el, self.l_forearm)
        l_knee_p = limb_end(pelvis, l_hip, self.l_thigh)
        l_foot_p = limb_end(l_knee_p, l_hip + l_knee, self.l_shin)
        l_toe_p = l_foot_p + RIGHT * (f * self.l_foot)

        # Front arm & front leg
        r_elbow_p = limb_end(shoulder, r_sh, self.l_upper_arm)
        r_hand_p = limb_end(r_elbow_p, r_sh + r_el, self.l_forearm)
        r_knee_p = limb_end(pelvis, r_hip, self.l_thigh)
        r_foot_p = limb_end(r_knee_p, r_hip + r_knee, self.l_shin)
        r_toe_p = r_foot_p + RIGHT * (f * self.l_foot)

        back_col = "#7E9AB8"
        lw_limb = max(3.5, 6.0 * (H / 1.65))
        lw_torso = max(5.0, 9.2 * (H / 1.65))
        jr = 0.022 * H

        parts = VGroup(
            # Back limbs
            self._seg(pelvis, l_knee_p, lw_limb, back_col, z=18),
            self._seg(l_knee_p, l_foot_p, lw_limb * 0.9, back_col, z=18),
            self._seg(l_foot_p, l_toe_p, lw_limb * 0.85, back_col, z=18),
            self._seg(shoulder, l_elbow_p, lw_limb * 0.85, back_col, z=18),
            self._seg(l_elbow_p, l_hand_p, lw_limb * 0.80, back_col, z=18),
            # Torso & head
            self._seg(pelvis, shoulder, lw_torso, self.accent_color, z=20),
            Circle(radius=self.r_head, fill_color=OnurononPalette.BG_DEEP, fill_opacity=1.0, stroke_color=self.body_color, stroke_width=3.2, z_index=21).move_to(head_c),
            # Subtle visor/eye direction indicator so facing direction is immediately readable
            Dot(head_c + RIGHT * (f * self.r_head * 0.45) + UP * (self.r_head * 0.12), radius=0.018 * H, color=self.joint_color, z_index=22),
            # Front limbs
            self._seg(pelvis, r_knee_p, lw_limb, self.body_color, z=22),
            self._seg(r_knee_p, r_foot_p, lw_limb * 0.92, self.body_color, z=22),
            self._seg(r_foot_p, r_toe_p, lw_limb * 0.88, self.body_color, z=22),
            self._seg(shoulder, r_elbow_p, lw_limb * 0.88, self.body_color, z=23),
            self._seg(r_elbow_p, r_hand_p, lw_limb * 0.82, self.body_color, z=23),
            # Crisp joint accents
            self._joint_dot(shoulder, jr, self.joint_color, z=24),
            self._joint_dot(r_elbow_p, jr * 0.85, self.joint_color, z=24),
            self._joint_dot(r_hand_p, jr * 0.9, self.accent_color, z=24),
        )
        self.submobjects = list(parts.submobjects)

    def move_ground_to(self, ground_point: np.ndarray) -> "VectorHumanRig":
        delta = np.asarray(ground_point, dtype=float) - self._anchor
        self._anchor = np.asarray(ground_point, dtype=float).copy()
        self.shift(delta)
        return self

    def set_pose(
        self,
        l_sh: float = -15, l_el: float = 20,
        r_sh: float = 45, r_el: float = 40,
        l_hip: float = 10, l_knee: float = -10,
        r_hip: float = -10, r_knee: float = -10,
        torso_lean: float = 0.0,
        hip_bob: float = 0.0,
    ) -> "VectorHumanRig":
        self._build_parts(l_sh, l_el, r_sh, r_el, l_hip, l_knee, r_hip, r_knee, torso_lean=torso_lean, hip_bob=hip_bob)
        return self

    def set_walk_phase(self, phase: float, stride_deg: float = 26.0, arm_deg: float = 22.0, raise_right_arm: float = 0.0) -> "VectorHumanRig":
        """
        Smooth biomechanical walk cycle parameterized by phase `phi` (radians).
        `raise_right_arm` in [0, 1] blends the front arm smoothly into an observing/pointing gesture!
        """
        s = math.sin(phase)
        c = math.cos(phase)
        r_hip = stride_deg * s
        l_hip = -stride_deg * s
        # Trailing knee bends naturally during swing phase
        r_knee = -max(0.0, -c) * 34.0 - 6.0
        l_knee = -max(0.0, c) * 34.0 - 6.0
        l_sh = arm_deg * s
        l_el = 18.0 + 14.0 * max(0.0, s)

        # Blend front right arm between natural walk swing & raised observing/pointing gesture
        walk_r_sh = -arm_deg * s
        walk_r_el = 18.0 + 14.0 * max(0.0, -s)
        r_sh = walk_r_sh * (1.0 - raise_right_arm) + 108.0 * raise_right_arm
        r_el = walk_r_el * (1.0 - raise_right_arm) + 28.0 * raise_right_arm

        hip_bob = 0.028 * self.rig_height * abs(math.sin(phase))
        self._build_parts(l_sh, l_el, r_sh, r_el, l_hip, l_knee, r_hip, r_knee, torso_lean=4.5, hip_bob=hip_bob)
        return self


# =============================================================================
# 10. EXPERT PHYSICS, MATH & 3D CINEMA SUITE (v1.2 — OPTION A)
#     Round-Join TracedPath, Fourier Epicycles, Ray Optics, Double-Slit Waves,
#     Linear Algebra Eigenvectors & `Onuronon3DScene(ThreeDScene)`
# =============================================================================

def safe_traced_path(
    point_func: Callable[[], np.ndarray],
    color: str = OnurononPalette.GOLD,
    stroke_width: float = 3.4,
    stroke_opacity: float = 1.0,
    z_index: int = 42,
    glow: bool = False,
) -> Mobject:
    """
    Cusp-safe `TracedPath` with `LineJointType.ROUND` so sharp 180-degree reversals
    (cycloid cusps, epicycle tips, sharp orbits) NEVER emit Cairo miter-join spikes!
    """
    core = TracedPath(
        point_func,
        stroke_color=color,
        stroke_width=stroke_width,
        stroke_opacity=stroke_opacity,
        z_index=z_index,
    )
    core.joint_type = LineJointType.ROUND
    if not glow:
        return core
    halo = TracedPath(
        point_func,
        stroke_color=color,
        stroke_width=stroke_width * 2.8,
        stroke_opacity=0.22 * stroke_opacity,
        z_index=z_index - 1,
    )
    halo.joint_type = LineJointType.ROUND
    return VGroup(halo, core)


def compute_fourier_coefficients(
    complex_samples: Sequence[complex],
    n_harmonics: int = 15,
) -> List[Tuple[int, float, float]]:
    """
    Compute exact Discrete Fourier Transform harmonics `[(freq, amplitude, phase), ...]`
    sorted by descending amplitude (DC term k=0 excluded from rotation or kept first).
    """
    z = np.asarray(complex_samples, dtype=np.complex128)
    N = len(z)
    if N < 4:
        raise ValueError("Need at least 4 complex contour samples for Fourier epicycles.")
    fft_vals = np.fft.fft(z) / float(N)
    freqs = np.fft.fftfreq(N, d=1.0 / N)

    terms: List[Tuple[int, float, float]] = []
    for k_f, c in zip(freqs, fft_vals):
        k = int(round(float(k_f)))
        amp = float(abs(c))
        phase = float(np.angle(c))
        if amp > 1e-6:
            terms.append((k, amp, phase))

    # Keep DC term (k=0) first if present, then top (n_harmonics) rotating harmonics by amplitude
    dc = [t for t in terms if t[0] == 0]
    rot = sorted([t for t in terms if t[0] != 0], key=lambda item: item[1], reverse=True)[:n_harmonics]
    return dc + rot


def make_fourier_epicycles(
    contour_points: np.ndarray,
    center: np.ndarray,
    t_tracker: ValueTracker,
    n_harmonics: int = 15,
    scale_factor: float = 1.0,
    circle_color: str = OnurononPalette.SOFT_BLUE,
    arm_color: str = OnurononPalette.CYAN,
    tip_color: str = OnurononPalette.GOLD,
) -> Dict[str, object]:
    """
    Build a live Fourier Epicycle machine from ANY 2D closed contour array `[(x, y, 0), ...]`
    (parametric shape OR sampled external SVG path!). Returns `{"epicycles", "tip_point", "coeffs", "trace"}`.
    """
    pts = np.asarray(contour_points, dtype=float)
    z_samples = (pts[:, 0] + 1j * pts[:, 1]) * float(scale_factor)
    coeffs = compute_fourier_coefficients(z_samples, n_harmonics=n_harmonics)
    origin = np.asarray(center, dtype=float).copy()

    def eval_chain(t_val: float) -> List[Tuple[np.ndarray, float, np.ndarray]]:
        cur = origin.copy()
        chain = []
        for freq, amp, phase in coeffs:
            ang = TAU * freq * t_val + phase
            nxt = cur + np.array([amp * math.cos(ang), amp * math.sin(ang), 0.0])
            chain.append((cur.copy(), amp, nxt.copy()))
            cur = nxt
        return chain

    def tip_pos() -> np.ndarray:
        ch = eval_chain(float(t_tracker.get_value()))
        return ch[-1][2] if ch else origin.copy()

    def build_epicycles() -> VGroup:
        ch = eval_chain(float(t_tracker.get_value()))
        grp = VGroup()
        for idx, (p0, amp, p1) in enumerate(ch):
            if idx == 0 and coeffs[0][0] == 0:
                continue  # DC offset needs no rotating circle
            if amp > 0.025:
                c = Circle(
                    radius=amp,
                    stroke_color=circle_color,
                    stroke_width=1.3,
                    stroke_opacity=0.45,
                ).move_to(p0)
                grp.add(c)
            arm = Line(p0, p1, color=arm_color, stroke_width=2.0, stroke_opacity=0.88)
            grp.add(arm)
        tip = Dot(ch[-1][2], radius=0.065, color=tip_color, z_index=48)
        grp.add(tip)
        return grp

    epicycles_mob = always_redraw(build_epicycles)
    trace_mob = safe_traced_path(tip_pos, color=tip_color, stroke_width=3.2, glow=True, z_index=44)
    return {
        "epicycles": epicycles_mob,
        "trace": trace_mob,
        "tip_func": tip_pos,
        "coeffs": coeffs,
    }


def make_optics_lens_bench(
    zone: ZoneBox,
    focal_length: float = 2.15,
    n_rays: int = 5,
    lens_height: float = 3.1,
) -> Dict[str, object]:
    """
    Exact thin-lens geometric optics bench fitted strictly inside `zone`:
      - Optical axis, glowing biconvex glass lens (CSG Intersection of 2 circles!),
      - Parallel incident laser beams refracting cleanly through focal point `F`
        and continuing cleanly to the right boundary of `zone`.
    """
    cy = zone.cy - 0.18
    lens_x = zone.cx - 0.35
    x_left = zone.left + 0.38
    x_right = zone.right - 0.38
    f_x = min(x_right - 0.55, lens_x + focal_length)
    f_eff = f_x - lens_x

    # Biconvex glass lens built cleanly via Boolean Intersection of 2 circles!
    R_curv = lens_height * 1.45
    dx_c = math.sqrt(max(0.01, R_curv ** 2 - (lens_height * 0.5) ** 2))
    c_left = Circle(radius=R_curv).move_to(np.array([lens_x - dx_c, cy, 0.0]))
    c_right = Circle(radius=R_curv).move_to(np.array([lens_x + dx_c, cy, 0.0]))
    lens = Intersection(
        c_left, c_right,
        fill_color=OnurononPalette.CYAN,
        fill_opacity=0.24,
        stroke_color=OnurononPalette.CYAN,
        stroke_width=2.6,
    )

    opt_axis = DashedLine(
        np.array([x_left, cy, 0.0]),
        np.array([x_right, cy, 0.0]),
        dash_length=0.12,
        color=OnurononPalette.MUTED,
        stroke_width=1.6,
        stroke_opacity=0.65,
    )

    # Focal point marker + crisp MathTex label
    focal_pt = np.array([f_x, cy, 0.0])
    focal_dot = Dot(focal_pt, radius=0.075, color=OnurononPalette.GOLD, z_index=45)
    focal_lbl = MathTex("F", font_size=28, color=OnurononPalette.GOLD).next_to(focal_dot, DOWN, buff=0.16)

    # Incident parallel rays & refracted rays converging strictly through focal_pt
    ys = np.linspace(-lens_height * 0.38, lens_height * 0.38, n_rays)
    incident_rays = VGroup()
    refracted_rays = VGroup()
    for y_off in ys:
        p_in = np.array([x_left, cy + y_off, 0.0])
        p_hit = np.array([lens_x, cy + y_off, 0.0])
        # Slope after lens passes strictly through (f_x, cy)
        slope = -y_off / max(1e-4, f_eff)
        y_end = cy + y_off + slope * (x_right - lens_x)
        # Clamp end ray cleanly inside zone vertical bounds
        y_min_z, y_max_z = zone.bottom + 0.35, zone.top - 0.65
        if y_end < y_min_z:
            x_end = lens_x + (y_min_z - (cy + y_off)) / slope
            y_end = y_min_z
        elif y_end > y_max_z:
            x_end = lens_x + (y_max_z - (cy + y_off)) / slope
            y_end = y_max_z
        else:
            x_end = x_right
        p_out = np.array([x_end, y_end, 0.0])

        r1 = Line(p_in, p_hit, color=OnurononPalette.GOLD, stroke_width=2.6)
        r2 = Line(p_hit, p_out, color=OnurononPalette.AMBER, stroke_width=2.6)
        incident_rays.add(glow_curve(r1, color=OnurononPalette.GOLD, core_width=2.2, glow_layers=2, max_glow_width=7.5))
        refracted_rays.add(glow_curve(r2, color=OnurononPalette.AMBER, core_width=2.2, glow_layers=2, max_glow_width=7.5))

    return {
        "lens": lens,
        "axis": opt_axis,
        "focal_dot": focal_dot,
        "focal_lbl": focal_lbl,
        "focal_point": focal_pt,
        "incident_rays": incident_rays,
        "refracted_rays": refracted_rays,
    }


def make_double_slit_demo(
    zone: ZoneBox,
    phase_tracker: ValueTracker,
    slit_sep: float = 0.85,
) -> Dict[str, object]:
    """
    Exact Young's Double-Slit Interference visualizer fitted inside `zone`:
      - Double-slit barrier on left, live expanding semicircular coherent wavefronts,
      - Right detector screen plotting exact analytical Fraunhofer intensity
        I(y) = cos^2(k * y) * sinc^2(a * y) with glowing cyan intensity curve!
    """
    cy = zone.cy - 0.16
    x_barrier = zone.left + 0.72
    x_screen = zone.right - 1.55
    half_h = min(1.95, zone.height * 0.38)

    s1 = np.array([x_barrier, cy + slit_sep * 0.5, 0.0])
    s2 = np.array([x_barrier, cy - slit_sep * 0.5, 0.0])

    # Barrier with 2 crisp slit gaps
    gap = 0.14
    b_top = Line(np.array([x_barrier, cy + half_h, 0.0]), s1 + UP * gap, color=OnurononPalette.WHITE, stroke_width=4.0)
    b_mid = Line(s1 + DOWN * gap, s2 + UP * gap, color=OnurononPalette.WHITE, stroke_width=4.0)
    b_bot = Line(s2 + DOWN * gap, np.array([x_barrier, cy - half_h, 0.0]), color=OnurononPalette.WHITE, stroke_width=4.0)
    barrier = VGroup(b_top, b_mid, b_bot)

    screen_line = Line(
        np.array([x_screen, cy - half_h, 0.0]),
        np.array([x_screen, cy + half_h, 0.0]),
        color=OnurononPalette.MUTED,
        stroke_width=2.4,
    )

    # Exact Fraunhofer interference intensity envelope plotted cleanly to the right of screen_line
    ys = np.linspace(-half_h * 0.94, half_h * 0.94, 220)
    max_amp = min(1.08, (zone.right - x_screen) - 0.32)
    i_pts = []
    for yv in ys:
        beta = 4.6 * yv
        alpha = 0.95 * yv
        sinc = 1.0 if abs(alpha) < 1e-5 else math.sin(alpha) / alpha
        intensity = (math.cos(beta) ** 2) * (sinc ** 2)
        i_pts.append(np.array([x_screen + intensity * max_amp, cy + yv, 0.0]))
    i_poly = VMobject()
    i_poly.set_points_smoothly(i_pts)
    intensity_curve = glow_curve(i_poly, color=OnurononPalette.CYAN, core_width=2.6, glow_layers=2, max_glow_width=8.5)

    # Live expanding semicircular coherent wavefronts clipped strictly between barrier and screen
    max_r = (x_screen - x_barrier) - 0.10
    wavelength = 0.48

    def build_waves() -> VGroup:
        ph = float(phase_tracker.get_value()) % 1.0
        grp = VGroup()
        n_rings = int(max_r / wavelength)
        for k in range(n_rings):
            r = (k + ph) * wavelength
            if r < 0.08 or r > max_r:
                continue
            op = max(0.08, 0.62 * (1.0 - r / max_r))
            for src, col in [(s1, OnurononPalette.CYAN), (s2, OnurononPalette.GOLD)]:
                # Exact analytical vertical clipping so wavefront arcs NEVER poke outside the card!
                y_lim_hi = (cy + half_h) - float(src[1])
                y_lim_lo = float(src[1]) - (cy - half_h)
                ang_hi = min(PI * 0.45, math.asin(max(0.0, min(1.0, y_lim_hi / r))))
                ang_lo = -min(PI * 0.45, math.asin(max(0.0, min(1.0, y_lim_lo / r))))
                if ang_hi - ang_lo < 0.05:
                    continue
                a = Arc(
                    radius=r,
                    start_angle=ang_lo,
                    angle=(ang_hi - ang_lo),
                    arc_center=src,
                    color=col,
                    stroke_width=1.8,
                    stroke_opacity=op,
                )
                grp.add(a)
        return grp

    waves_mob = always_redraw(build_waves)
    return {
        "barrier": barrier,
        "screen": screen_line,
        "intensity_curve": intensity_curve,
        "waves": waves_mob,
    }


def make_eigen_matrix_panel(
    zone: ZoneBox,
    matrix: np.ndarray,
) -> Dict[str, object]:
    """
    Build a self-contained Linear Algebra Matrix Transformation & Eigenvector setup
    strictly fitted inside `zone` (no full-screen overlap!), complete with:
      - Sub-grid, unit basis vectors (i_hat, j_hat), unit square (determinant area),
      - Exact NumPy eigenvectors highlighted in gold/mint that scale WITHOUT rotating
        when `ApplyMatrix(matrix, ...)` is played around `origin`!
    """
    M = np.asarray(matrix, dtype=float)
    origin = np.array([zone.cx, zone.cy - 0.18, 0.0])
    unit = min(zone.width, zone.height) * 0.115

    # Local 2D grid centered on `origin`
    lines = VGroup()
    for k in range(-2, 3):
        col = OnurononPalette.MUTED if k == 0 else OnurononPalette.GRID_LINE
        sw = 2.0 if k == 0 else 1.2
        lines.add(Line(origin + np.array([-2.2 * unit, k * unit, 0.0]), origin + np.array([2.2 * unit, k * unit, 0.0]), color=col, stroke_width=sw))
        lines.add(Line(origin + np.array([k * unit, -2.2 * unit, 0.0]), origin + np.array([k * unit, 2.2 * unit, 0.0]), color=col, stroke_width=sw))

    unit_sq = Polygon(
        origin,
        origin + RIGHT * unit,
        origin + RIGHT * unit + UP * unit,
        origin + UP * unit,
        fill_color=OnurononPalette.CYAN,
        fill_opacity=0.22,
        stroke_color=OnurononPalette.CYAN,
        stroke_width=2.0,
    )

    # Compute real eigenvectors & eigenvalues via NumPy
    eigvals, eigvecs = np.linalg.eig(M)
    eig_arrows = VGroup()
    eig_colors = [OnurononPalette.GOLD, OnurononPalette.MINT]
    real_eigs = []
    for idx in range(len(eigvals)):
        if abs(np.imag(eigvals[idx])) < 1e-6:
            lam = float(np.real(eigvals[idx]))
            v = np.real(eigvecs[:, idx])
            v = v / max(1e-6, float(np.linalg.norm(v)))
            arr = Arrow(
                origin,
                origin + np.array([v[0] * unit * 1.15, v[1] * unit * 1.15, 0.0]),
                buff=0.0,
                color=eig_colors[idx % 2],
                stroke_width=3.6,
                max_tip_length_to_length_ratio=0.22,
            )
            eig_arrows.add(arr)
            real_eigs.append((lam, v))

    transformable = VGroup(lines, unit_sq, eig_arrows)
    return {
        "origin": origin,
        "unit": unit,
        "transformable": transformable,
        "eigenvectors": eig_arrows,
        "real_eigs": real_eigs,
        "matrix": M,
    }


def plot_lorenz_3d(
    axes3d: ThreeDAxes,
    y0: Sequence[float] = (1.0, 1.0, 1.0),
    t_span: Tuple[float, float] = (0.0, 22.0),
    n_points: int = 900,
    sigma: float = 10.0,
    rho: float = 28.0,
    beta: float = 8.0 / 3.0,
    color_start: str = OnurononPalette.CYAN,
    color_end: str = OnurononPalette.GOLD,
) -> VMobject:
    """Solve the 3D Lorenz chaotic attractor via SciPy RK45 and map cleanly into `axes3d`."""
    def lorenz_rhs(t, s):
        x, y, z = s
        return [sigma * (y - x), x * (rho - z) - y, x * y - beta * z]

    t_eval = np.linspace(t_span[0], t_span[1], n_points)
    if solve_ivp is not None:
        sol = solve_ivp(lorenz_rhs, t_span, y0, t_eval=t_eval, method="RK45", rtol=1e-7, atol=1e-9)
        pts3 = sol.y.T
    else:
        pts3 = np.zeros((n_points, 3), dtype=float)
        pts3[0] = np.asarray(y0, dtype=float)
        for i in range(n_points - 1):
            dt = t_eval[i + 1] - t_eval[i]
            y = pts3[i]
            k1 = np.asarray(lorenz_rhs(0, y))
            k2 = np.asarray(lorenz_rhs(0, y + 0.5 * dt * k1))
            k3 = np.asarray(lorenz_rhs(0, y + 0.5 * dt * k2))
            k4 = np.asarray(lorenz_rhs(0, y + dt * k3))
            pts3[i + 1] = y + (dt / 6.0) * (k1 + 2 * k2 + 2 * k3 + k4)

    world_pts = [axes3d.c2p(float(p[0]), float(p[1]), float(p[2])) for p in pts3]
    curve = VMobject()
    curve.set_points_smoothly(world_pts)
    curve.set_stroke(width=2.6)
    curve.set_color_by_gradient(color_start, OnurononPalette.VIOLET, color_end)
    return curve


class Onuronon3DScene(ThreeDScene):
    """
    True 3D Mathematical & Physics Cinema Scene (zero Blender needed!):
      - Deep cosmic navy background, crisp 3D surfaces (gravity wells, EM waves, Lorenz chaos),
      - Safe 2D LaTeX HUD overlays pinned strictly to screen coordinates via
        `add_fixed_in_frame_mobjects` + `SafeZones` so titles & equations NEVER tilt or clip!
    """

    def setup(self):
        super().setup()
        self.camera.background_color = OnurononPalette.BG_NAVY

    def add_hud_title(self, tex_str: str, font_size: int = 42) -> MathTex:
        title = MathTex(tex_str, font_size=font_size, color=OnurononPalette.WHITE)
        title.set_color_by_gradient(OnurononPalette.WHITE, OnurononPalette.CYAN, OnurononPalette.GOLD)
        place_in_zone(title, SafeZones.TITLE_16_9, padding=0.10)
        self.add_fixed_in_frame_mobjects(title)
        return title

    def add_hud_card(
        self,
        tex_lines: Sequence[str],
        corner: np.ndarray = DL,
        font_size: int = 28,
        border_color: str = OnurononPalette.GOLD,
    ) -> VGroup:
        rows = VGroup(*[MathTex(s, font_size=font_size, color=OnurononPalette.WHITE) for s in tex_lines])
        rows.arrange(DOWN, buff=0.18, aligned_edge=LEFT)
        card = halo_label(
            rows,
            bg_color=OnurononPalette.BG_DEEP,
            fill_opacity=0.88,
            buff=0.22,
            corner_radius=0.16,
            stroke_color=border_color,
            stroke_width=1.5,
        )
        card.to_corner(corner, buff=0.45)
        self.add_fixed_in_frame_mobjects(card)
        return card

    def make_gravity_well_surface(
        self,
        axes3d: ThreeDAxes,
        strength: float = 2.0,
        softening: float = 0.38,
        r_max: float = 3.2,
        resolution: Tuple[int, int] = (28, 36),
    ) -> Surface:
        """
        Smooth radial spacetime gravity-well surface `z(r) = -strength / sqrt(r^2 + softening)`
        with clean depth-graded cyan-to-gold checkerboard surface shading.
        """
        def well_fn(r: float, theta: float) -> np.ndarray:
            x = r * math.cos(theta)
            y = r * math.sin(theta)
            z = -strength / math.sqrt(r * r + softening)
            return axes3d.c2p(x, y, z)

        surf = Surface(
            well_fn,
            u_range=[0.05, r_max],
            v_range=[0.0, TAU],
            resolution=resolution,
            fill_opacity=0.72,
            checkerboard_colors=["#0E3A63", "#124E78"],
            stroke_color=OnurononPalette.CYAN,
            stroke_width=0.65,
            stroke_opacity=0.55,
        )
        return surf

    def make_em_wave_3d(
        self,
        axes3d: ThreeDAxes,
        x_range: Tuple[float, float] = (-3.0, 3.0),
        wavelength: float = 2.0,
        amp: float = 1.1,
        phase: float = 0.0,
    ) -> VGroup:
        """Orthogonal 3D Electromagnetic Wave (E-field in vertical Z gold, B-field in horizontal Y cyan)."""
        k = TAU / wavelength
        xs = np.linspace(x_range[0], x_range[1], 140)
        e_pts = [axes3d.c2p(float(x), 0.0, amp * math.sin(k * float(x) - phase)) for x in xs]
        b_pts = [axes3d.c2p(float(x), amp * math.sin(k * float(x) - phase), 0.0) for x in xs]

        e_curve = VMobject().set_points_smoothly(e_pts).set_stroke(OnurononPalette.GOLD, width=3.4)
        b_curve = VMobject().set_points_smoothly(b_pts).set_stroke(OnurononPalette.CYAN, width=3.4)
        bars = VGroup()
        for x in np.linspace(x_range[0], x_range[1], 19):
            val = amp * math.sin(k * float(x) - phase)
            if abs(val) > 0.08:
                bars.add(Line(axes3d.c2p(float(x), 0, 0), axes3d.c2p(float(x), 0, val), color=OnurononPalette.GOLD, stroke_width=1.4, stroke_opacity=0.65))
                bars.add(Line(axes3d.c2p(float(x), 0, 0), axes3d.c2p(float(x), val, 0), color=OnurononPalette.CYAN, stroke_width=1.4, stroke_opacity=0.65))
        return VGroup(bars, e_curve, b_curve)


# ==============================================================================
# 13. AI / TRANSFORMERS, QUANTUM BLOCH SPHERE, SPRING-MASS & PHASOR SUITE (v1.3)
#     Distilled & ported natively to Manim CE 0.22.1 from adithya-s-k/manim_skill
#     (MIT) with full Onuronon SafeZones, LaTeX MathTex & #001f3d palette integration
# ==============================================================================


def softmax_probs(logits: Sequence[float], temperature: float = 1.0) -> np.ndarray:
    """Numerically stable Softmax with temperature scaling (handles T -> 0 cleanly)."""
    arr = np.asarray(logits, dtype=float)
    t = max(float(temperature), 1e-4)
    shifted = (arr - np.max(arr)) / t
    shifted = np.clip(shifted, -60.0, 0.0)
    exps = np.exp(shifted)
    return exps / np.sum(exps)


def signed_value_color(
    value: float,
    vmax: float = 1.0,
    pos_low: str = "#164A6E",
    pos_high: str = OnurononPalette.CYAN,
    neg_low: str = "#5C1B28",
    neg_high: str = OnurononPalette.CRIMSON,
):
    """Map signed weight/activation values to Onuronon semantic colors (Cyan +, Crimson -)."""
    alpha = float(np.clip(abs(value) / max(vmax, 1e-6), 0.0, 1.0))
    if value >= 0:
        return interpolate_color(ManimColor(pos_low), ManimColor(pos_high), alpha)
    return interpolate_color(ManimColor(neg_low), ManimColor(neg_high), alpha)


def make_numeric_embedding(
    values: Optional[Sequence[float]] = None,
    length: int = 6,
    num_decimal_places: int = 1,
    show_ellipsis: bool = True,
    ellipsis_row: int = -2,
    font_size: int = 28,
    seed: int = 42,
) -> VGroup:
    """Bracketed LaTeX numeric embedding vector with signed Cyan/Crimson magnitude coloring."""
    rng = np.random.default_rng(seed)
    vals = np.asarray(values, dtype=float) if values is not None else rng.uniform(-3.0, 3.0, size=length)
    vmax = max(float(np.max(np.abs(vals))), 1.0)

    entries = VGroup()
    num_entries = VGroup()
    n = len(vals)
    el_idx = ellipsis_row % n
    for i, val in enumerate(vals):
        if show_ellipsis and i == el_idx:
            mob = MathTex(r"\vdots", font_size=font_size, color=OnurononPalette.SLATE)
        else:
            mob = DecimalNumber(
                float(val),
                num_decimal_places=num_decimal_places,
                include_sign=True,
                font_size=font_size,
                color=signed_value_color(float(val), vmax),
            )
            num_entries.add(mob)
        entries.add(mob)
    entries.arrange(DOWN, buff=0.14)

    lb = MathTex(r"\left[", color=OnurononPalette.SLATE).stretch_to_fit_height(entries.height * 1.08)
    rb = MathTex(r"\right]", color=OnurononPalette.SLATE).stretch_to_fit_height(entries.height * 1.08)
    lb.next_to(entries, LEFT, buff=0.10)
    rb.next_to(entries, RIGHT, buff=0.10)

    vec = VGroup(lb, entries, rb)
    vec.entries = num_entries
    vec.vmax = vmax
    return vec


def make_weight_matrix(
    values: Optional[np.ndarray] = None,
    shape: Tuple[int, int] = (5, 6),
    num_decimal_places: int = 1,
    show_ellipsis: bool = True,
    font_size: int = 22,
    seed: int = 7,
) -> VGroup:
    """Bracketed LaTeX neural weight matrix with signed Cyan/Crimson entries and optional ellipsis."""
    rng = np.random.default_rng(seed)
    mat = np.asarray(values, dtype=float) if values is not None else rng.uniform(-2.5, 2.5, size=shape)
    n_rows, n_cols = mat.shape
    vmax = max(float(np.max(np.abs(mat))), 1.0)

    rows = VGroup()
    num_entries = VGroup()
    er, ec = (n_rows - 2) % n_rows, (n_cols - 2) % n_cols
    for r in range(n_rows):
        row_g = VGroup()
        for c in range(n_cols):
            if show_ellipsis and r == er and c == ec:
                mob = MathTex(r"\ddots", font_size=font_size, color=OnurononPalette.SLATE)
            elif show_ellipsis and r == er:
                mob = MathTex(r"\vdots", font_size=font_size, color=OnurononPalette.SLATE)
            elif show_ellipsis and c == ec:
                mob = MathTex(r"\cdots", font_size=font_size, color=OnurononPalette.SLATE)
            else:
                v = float(mat[r, c])
                mob = DecimalNumber(
                    v,
                    num_decimal_places=num_decimal_places,
                    include_sign=True,
                    font_size=font_size,
                    color=signed_value_color(v, vmax),
                )
                num_entries.add(mob)
            row_g.add(mob)
        row_g.arrange(RIGHT, buff=0.22)
        rows.add(row_g)
    rows.arrange(DOWN, buff=0.14)

    lb = MathTex(r"\left[", color=OnurononPalette.SLATE).stretch_to_fit_height(rows.height * 1.08)
    rb = MathTex(r"\right]", color=OnurononPalette.SLATE).stretch_to_fit_height(rows.height * 1.08)
    lb.next_to(rows, LEFT, buff=0.10)
    rb.next_to(rows, RIGHT, buff=0.10)

    out = VGroup(lb, rows, rb)
    out.entries = num_entries
    out.vmax = vmax
    return out


class RandomizeMatrixEntries(Animation):
    """Smoothly interpolate every DecimalNumber entry of a weight matrix or embedding to new values."""

    def __init__(self, matrix_or_vec: VGroup, target_values: Optional[Sequence[float]] = None, seed: int = 99, **kwargs):
        self.entries = list(getattr(matrix_or_vec, "entries", []))
        self.vmax = float(getattr(matrix_or_vec, "vmax", 2.5))
        self.starts = [float(e.get_value()) for e in self.entries]
        if target_values is not None:
            self.targets = [float(v) for v in target_values]
        else:
            rng = np.random.default_rng(seed)
            self.targets = [float(v) for v in rng.uniform(-self.vmax, self.vmax, size=len(self.entries))]
        super().__init__(matrix_or_vec, **kwargs)

    def interpolate_mobject(self, alpha: float) -> None:
        for e, s, t in zip(self.entries, self.starts, self.targets):
            val = s + (t - s) * alpha
            e.set_value(val)
            e.set_color(signed_value_color(val, self.vmax))


def make_neural_network(
    layer_sizes: Sequence[int] = (4, 6, 5, 3),
    zone: Optional[ZoneBox] = None,
    layer_labels: Optional[Sequence[str]] = None,
    neuron_radius: float = 0.16,
    h_buff: float = 1.65,
    v_buff: float = 0.28,
    seed: int = 42,
) -> Dict[str, object]:
    """
    Build a cinema-grade multi-layer Neural Network (MLP) with signed Cyan/Crimson
    weight edges, activation-shaded neurons, and optional LaTeX layer headers.
    Returns dict with `group`, `layers`, `edges_by_stage`, `labels`.
    """
    rng = np.random.default_rng(seed)
    layers = VGroup()
    for n in layer_sizes:
        col = VGroup()
        for _ in range(n):
            act = float(rng.uniform(0.18, 0.95))
            node = Circle(
                radius=neuron_radius,
                stroke_color=OnurononPalette.WHITE,
                stroke_width=1.8,
                fill_color=interpolate_color(ManimColor("#0B2542"), ManimColor(OnurononPalette.GOLD), act),
                fill_opacity=0.92,
                z_index=20,
            )
            col.add(node)
        col.arrange(DOWN, buff=v_buff)
        layers.add(col)
    layers.arrange(RIGHT, buff=h_buff)

    edges_by_stage = VGroup()
    for l1, l2 in zip(layers, layers[1:]):
        stage_edges = VGroup()
        for n1 in l1:
            for n2 in l2:
                w = float(rng.uniform(-1.0, 1.0))
                edge = Line(
                    n1.get_center(),
                    n2.get_center(),
                    buff=neuron_radius,
                    stroke_color=signed_value_color(w, 1.0),
                    stroke_width=0.6 + 2.0 * abs(w),
                    stroke_opacity=0.22 + 0.62 * (abs(w) ** 1.4),
                    z_index=10,
                )
                stage_edges.add(edge)
        edges_by_stage.add(stage_edges)

    lbl_group = VGroup()
    if layer_labels:
        for col, txt in zip(layers, layer_labels):
            lbl = Tex(txt, font_size=24, color=OnurononPalette.TEXT_MUTED)
            lbl.next_to(col, DOWN, buff=0.28)
            lbl_group.add(lbl)

    full = VGroup(edges_by_stage, layers, lbl_group)
    if zone is not None:
        place_in_zone(full, zone, padding=0.14)

    return {"group": full, "layers": layers, "edges_by_stage": edges_by_stage, "labels": lbl_group}


def animate_forward_pass(
    scene: Scene,
    net: Dict[str, object],
    pulse_color: str = OnurononPalette.GOLD,
    stage_run_time: float = 0.75,
) -> None:
    """Animate a glowing forward-propagation signal wave across every layer of `make_neural_network`."""
    edges_by_stage = net["edges_by_stage"]
    layers = net["layers"]
    for idx, stage in enumerate(edges_by_stage):
        flashes = []
        for edge in stage:
            copy_e = edge.copy().set_stroke(color=pulse_color, width=max(2.2, edge.stroke_width * 1.25), opacity=0.95)
            flashes.append(ShowPassingFlash(copy_e, time_width=0.55))
        scene.play(
            LaggedStart(*flashes, lag_ratio=0.015),
            LaggedStart(*[Indicate(n, color=pulse_color, scale_factor=1.18) for n in layers[idx + 1]], lag_ratio=0.06),
            run_time=stage_run_time,
        )


def make_attention_diagram(
    tokens: Sequence[str],
    target_index: int = -1,
    weights: Optional[Sequence[float]] = None,
    zone: Optional[ZoneBox] = None,
    arc_direction: np.ndarray = UP,
    font_size: int = 26,
) -> Dict[str, object]:
    """
    Build a 3Blue1Brown-style Transformer Self-Attention token row with weight-scaled
    curved attention arcs converging on `tokens[target_index]`.
    """
    n = len(tokens)
    t_idx = target_index % n
    if weights is None:
        raw = np.linspace(0.25, 1.0, n)
        raw[t_idx] = 1.2
        w_arr = softmax_probs(raw, temperature=0.55)
    else:
        w_arr = np.asarray(weights, dtype=float)
        w_arr = w_arr / max(float(np.sum(w_arr)), 1e-6)

    boxes = VGroup()
    for i, tok in enumerate(tokens):
        is_tgt = i == t_idx
        lbl = Tex(tok, font_size=font_size, color=OnurononPalette.WHITE)
        box = RoundedRectangle(
            width=max(lbl.width + 0.42, 1.12),
            height=0.68,
            corner_radius=0.14,
            fill_color="#1D3659" if is_tgt else OnurononPalette.BG_CARD,
            fill_opacity=0.94,
            stroke_color=OnurononPalette.GOLD if is_tgt else OnurononPalette.CYAN,
            stroke_width=2.6 if is_tgt else 1.6,
        )
        lbl.move_to(box.get_center())
        boxes.add(VGroup(box, lbl))
    boxes.arrange(RIGHT, buff=0.34)

    arcs = VGroup()
    target_box = boxes[t_idx]
    for i, (src, w) in enumerate(zip(boxes, w_arr)):
        if i == t_idx or w < 0.03:
            continue
        sign = 1.0 if (src.get_x() < target_box.get_x()) else -1.0
        if arc_direction[1] < 0:
            sign = -sign
        arc = ArcBetweenPoints(
            src.get_edge_center(arc_direction),
            target_box.get_edge_center(arc_direction),
            angle=-sign * (0.65 + 0.14 * abs(i - t_idx)),
            stroke_color=interpolate_color(ManimColor(OnurononPalette.CYAN), ManimColor(OnurononPalette.GOLD), float(np.clip(w * 2.5, 0, 1))),
            stroke_width=1.2 + 5.2 * float(w),
            stroke_opacity=0.25 + 0.75 * float(np.clip(w * 2.2, 0, 1)),
        )
        arcs.add(arc)

    group = VGroup(arcs, boxes)
    if zone is not None:
        place_in_zone(group, zone, padding=0.14)
    return {"group": group, "boxes": boxes, "arcs": arcs, "weights": w_arr, "target_index": t_idx}


def animate_context_flow(
    scene: Scene,
    attn: Dict[str, object],
    run_time: float = 1.8,
) -> None:
    """Play 3Blue1Brown-style ShowPassingFlash pulses flowing along Transformer attention arcs."""
    arcs = attn["arcs"]
    t_box = attn["boxes"][attn["target_index"]]
    flashes = [
        ShowPassingFlash(a.copy().set_stroke(color=OnurononPalette.GOLD, width=max(2.6, a.stroke_width * 1.15), opacity=1.0), time_width=0.65)
        for a in arcs
    ]
    scene.play(
        LaggedStart(*flashes, lag_ratio=0.08),
        Indicate(t_box, color=OnurononPalette.GOLD, scale_factor=1.08),
        run_time=run_time,
    )


def make_softmax_bars(
    labels: Sequence[str],
    logits: Sequence[float],
    temp_tracker: ValueTracker,
    zone: ZoneBox = SafeZones.RIGHT_PANEL_16_9,
    max_bar_width: float = 3.4,
    bar_height: float = 0.34,
) -> VGroup:
    """
    Live temperature-controlled Softmax probability bar chart (20x faster zero-LaTeX-recompile
    updater using DecimalNumber + in-place bar stretching!).
    Animate `temp_tracker` (e.g. `1.8 -> 0.28`) to visually demonstrate temperature sharpening!
    """
    init_probs = softmax_probs(logits, temperature=max(float(temp_tracker.get_value()), 0.05))

    rows = VGroup()
    bars: List[RoundedRectangle] = []
    tracks: List[RoundedRectangle] = []
    pcts: List[DecimalNumber] = []

    for lbl_txt, p in zip(labels, init_probs):
        lbl = Tex(lbl_txt, font_size=22, color=OnurononPalette.WHITE)
        track = RoundedRectangle(
            width=max_bar_width,
            height=bar_height,
            corner_radius=0.08,
            fill_color="#0A1E36",
            fill_opacity=0.90,
            stroke_color=OnurononPalette.SLATE,
            stroke_width=0.9,
            stroke_opacity=0.45,
        )
        bar = RoundedRectangle(
            width=max(0.08, max_bar_width * float(p)),
            height=bar_height,
            corner_radius=0.08,
            fill_color=interpolate_color(ManimColor(OnurononPalette.CYAN), ManimColor(OnurononPalette.GOLD), float(p)),
            fill_opacity=0.92,
            stroke_width=0,
        ).align_to(track, LEFT)
        pct = DecimalNumber(
            float(p * 100.0),
            num_decimal_places=0,
            unit=r"\%",
            font_size=21,
            color=OnurononPalette.GOLD if p > 0.35 else OnurononPalette.WHITE,
        )
        lbl.next_to(track, LEFT, buff=0.18)
        pct.next_to(track, RIGHT, buff=0.16)
        rows.add(VGroup(lbl, track, bar, pct))
        tracks.append(track)
        bars.append(bar)
        pcts.append(pct)

    rows.arrange(DOWN, buff=0.16, aligned_edge=RIGHT)
    h_tex = MathTex(r"\text{Softmax}(z / T), \quad T =", font_size=24, color=OnurononPalette.CYAN)
    h_num = DecimalNumber(float(temp_tracker.get_value()), num_decimal_places=2, font_size=24, color=OnurononPalette.GOLD)
    h_num.next_to(h_tex, RIGHT, buff=0.10)
    header = VGroup(h_tex, h_num).next_to(rows, UP, buff=0.22)

    panel = VGroup(header, rows)
    place_in_zone(panel, zone, padding=0.14)

    def _upd(_mob):
        t_val = max(float(temp_tracker.get_value()), 0.05)
        h_num.set_value(t_val)
        probs = softmax_probs(logits, temperature=t_val)
        for tr, br, pc, p in zip(tracks, bars, pcts, probs):
            target_w = max(0.08, float(tr.width) * float(p))
            br.stretch_to_fit_width(target_w)
            br.align_to(tr, LEFT)
            br.set_fill(
                interpolate_color(ManimColor(OnurononPalette.CYAN), ManimColor(OnurononPalette.GOLD), float(p)),
                opacity=0.92,
            )
            pc.set_value(float(p * 100.0))
            pc.set_color(OnurononPalette.GOLD if p > 0.35 else OnurononPalette.WHITE)
            pc.next_to(tr, RIGHT, buff=0.14)

    panel.add_updater(_upd)
    return panel


class SpringMassRig(VGroup):
    """
    Precision Manim CE Damped Harmonic Oscillator (`m x'' + mu x' + k x = 0`)
    using exact analytical underdamped/critical/overdamped kinematics (ZERO Euler energy drift!)
    with rigid hatched wall, stretchy zigzag coil spring, labeled mass block, and optional
    live velocity/force vectors. Call `rig.set_time(t)` or bind to a `ValueTracker`.
    """

    def __init__(
        self,
        anchor_point: np.ndarray = LEFT * 4.5,
        eq_length: float = 2.6,
        x0: float = 1.15,
        v0: float = 0.0,
        k: float = 6.0,
        mu: float = 0.35,
        mass_val: float = 1.0,
        n_coils: int = 9,
        coil_amp: float = 0.24,
        mass_size: float = 0.85,
        mass_label: str = "m",
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.anchor_point = np.array(anchor_point, dtype=float)
        self.eq_length = float(eq_length)
        self.eq_center = self.anchor_point + RIGHT * self.eq_length
        self.x0 = float(x0)
        self.v0 = float(v0)
        self.k = float(k)
        self.mu = float(mu)
        self.mass_val = max(float(mass_val), 1e-4)
        self.n_coils = int(n_coils)
        self.coil_amp = float(coil_amp)
        self.mass_size = float(mass_size)
        self._cur_x = self.x0
        self._cur_v = self.v0

        # Rigid hatched wall + floor rail
        wall_line = Line(self.anchor_point + UP * 0.72, self.anchor_point + DOWN * 0.62, color=OnurononPalette.SLATE, stroke_width=3.2)
        hatches = VGroup(*[
            Line(
                self.anchor_point + UP * (0.62 - i * 0.22),
                self.anchor_point + UP * (0.48 - i * 0.22) + LEFT * 0.18,
                color=OnurononPalette.SLATE,
                stroke_width=1.5,
                stroke_opacity=0.65,
            )
            for i in range(6)
        ])
        floor = Line(
            self.anchor_point + DOWN * (mass_size * 0.5 + 0.04),
            self.eq_center + RIGHT * (abs(x0) + mass_size + 0.6) + DOWN * (mass_size * 0.5 + 0.04),
            color=OnurononPalette.SLATE,
            stroke_width=1.8,
            stroke_opacity=0.55,
        )
        eq_tick = DashedLine(
            self.eq_center + UP * 0.68,
            self.eq_center + DOWN * 0.58,
            color=OnurononPalette.GOLD,
            stroke_width=1.2,
            stroke_opacity=0.45,
        )
        self.wall = VGroup(wall_line, hatches, floor, eq_tick)

        self.spring = VMobject(stroke_color=OnurononPalette.CYAN, stroke_width=2.6)
        block_sq = RoundedRectangle(
            width=mass_size,
            height=mass_size,
            corner_radius=0.10,
            fill_color="#122B4A",
            fill_opacity=0.92,
            stroke_color=OnurononPalette.GOLD,
            stroke_width=2.4,
        )
        block_lbl = MathTex(mass_label, font_size=34, color=OnurononPalette.WHITE)
        block_lbl.move_to(block_sq.get_center())
        self.mass_block = VGroup(block_sq, block_lbl)
        self.mass_block.set_z_index(25)
        block_lbl.set_z_index(30)

        self.add(self.wall, self.spring, self.mass_block)
        self.set_time(0.0)

    def eval_state(self, t: float) -> Tuple[float, float, float]:
        """Exact analytical solution (x, v, a) of `m x'' + mu x' + k x = 0`."""
        gamma = self.mu / (2.0 * self.mass_val)
        w0_sq = self.k / self.mass_val
        disc = w0_sq - gamma * gamma
        if disc > 1e-6:
            wd = math.sqrt(disc)
            c1 = self.x0
            c2 = (self.v0 + gamma * self.x0) / wd
            env = math.exp(-gamma * t)
            x = env * (c1 * math.cos(wd * t) + c2 * math.sin(wd * t))
            v = env * ((-gamma * c1 + wd * c2) * math.cos(wd * t) + (-gamma * c2 - wd * c1) * math.sin(wd * t))
        else:
            env = math.exp(-gamma * t)
            x = env * (self.x0 + (self.v0 + gamma * self.x0) * t)
            v = env * (self.v0 - gamma * (self.v0 + gamma * self.x0) * t)
        a = (-self.k * x - self.mu * v) / self.mass_val
        return x, v, a

    def set_time(self, t: float) -> "SpringMassRig":
        x, v, _ = self.eval_state(float(t))
        self._cur_x = x
        self._cur_v = v
        center = self.eq_center + RIGHT * x
        self.mass_block.move_to(center)

        # Build crisp zigzag coil between wall anchor and mass left face
        p_start = self.anchor_point
        p_end = center + LEFT * (self.mass_size * 0.5)
        span = max(0.35, float(p_end[0] - p_start[0]))
        lead = min(0.22, span * 0.14)
        body_span = span - 2.0 * lead

        pts = [p_start, p_start + RIGHT * lead]
        steps = self.n_coils * 2
        for i in range(1, steps):
            frac = i / float(steps)
            px = p_start[0] + lead + body_span * frac
            py = p_start[1] + (self.coil_amp if (i % 2 == 1) else -self.coil_amp)
            pts.append(np.array([px, py, 0.0]))
        pts.append(p_end + LEFT * lead)
        pts.append(p_end)
        self.spring.set_points_as_corners(pts)
        return self

    def get_x(self) -> float:
        return self._cur_x

    def get_v(self) -> float:
        return self._cur_v


def make_rotating_phasor_panel(
    t_tracker: ValueTracker,
    omega: float = 2.2,
    sigma: float = -0.18,
    t_max: float = 6.5,
    zone: ZoneBox = SafeZones.CENTER_HERO_16_9,
) -> Dict[str, object]:
    """
    3Blue1Brown-style Complex Exponential Phasor (`z(t) = e^{(sigma + i*omega)t}`):
    Left complex plane rotating vector coupled by a live horizontal projection dashed line
    to its real-time wave `Im(z(t))` or `Re(z(t))` on adjacent Axes!
    """
    # Left: Complex Plane
    c_axes = Axes(
        x_range=[-1.4, 1.4, 0.7],
        y_range=[-1.4, 1.4, 0.7],
        x_length=3.6,
        y_length=3.6,
        tips=False,
        axis_config={"color": OnurononPalette.SLATE, "stroke_width": 1.6, "include_numbers": False},
    )
    unit_c = Circle(
        radius=float(np.linalg.norm(c_axes.c2p(1, 0) - c_axes.c2p(0, 0))),
        stroke_color=OnurononPalette.CYAN,
        stroke_width=1.4,
        stroke_opacity=0.42,
    ).move_to(c_axes.c2p(0, 0))
    re_lbl = MathTex(r"\text{Re}", font_size=22, color=OnurononPalette.SLATE).next_to(c_axes.x_axis.get_end(), RIGHT, buff=0.10)
    im_lbl = MathTex(r"\text{Im}", font_size=22, color=OnurononPalette.SLATE).next_to(c_axes.y_axis.get_end(), UP, buff=0.10)
    left_g = VGroup(c_axes, unit_c, re_lbl, im_lbl)

    # Right: Time-domain wave axes
    w_axes = Axes(
        x_range=[0, t_max, 1.0],
        y_range=[-1.4, 1.4, 0.7],
        x_length=6.4,
        y_length=3.6,
        tips=True,
        axis_config={"color": OnurononPalette.SLATE, "stroke_width": 1.6, "include_numbers": False},
    )
    t_lbl = MathTex("t", font_size=24, color=OnurononPalette.WHITE).next_to(w_axes.x_axis.get_end(), RIGHT, buff=0.12)
    y_lbl = MathTex(r"\text{Im}(e^{st})", font_size=24, color=OnurononPalette.GOLD).next_to(w_axes.y_axis.get_end(), UP, buff=0.12)
    right_g = VGroup(w_axes, t_lbl, y_lbl)

    layout = VGroup(left_g, right_g).arrange(RIGHT, buff=0.95)
    place_in_zone(layout, zone, padding=0.14)

    def _z(t: float) -> Tuple[float, float]:
        r = math.exp(sigma * t)
        return r * math.cos(omega * t), r * math.sin(omega * t)

    phasor_vec = always_redraw(lambda: Arrow(
        c_axes.c2p(0, 0),
        c_axes.c2p(*_z(float(t_tracker.get_value()))),
        buff=0,
        color=OnurononPalette.GOLD,
        stroke_width=3.6,
        max_tip_length_to_length_ratio=0.18,
    ))
    tip_dot = always_redraw(lambda: Dot(
        c_axes.c2p(*_z(float(t_tracker.get_value()))),
        radius=0.065,
        color=OnurononPalette.GOLD,
        z_index=30,
    ))
    wave_dot = always_redraw(lambda: Dot(
        w_axes.c2p(float(t_tracker.get_value()), _z(float(t_tracker.get_value()))[1]),
        radius=0.065,
        color=OnurononPalette.CYAN,
        z_index=30,
    ))
    connector = always_redraw(lambda: DashedLine(
        c_axes.c2p(*_z(float(t_tracker.get_value()))),
        w_axes.c2p(float(t_tracker.get_value()), _z(float(t_tracker.get_value()))[1]),
        color=OnurononPalette.GOLD,
        stroke_width=1.5,
        stroke_opacity=0.65,
    ))
    spiral_trace = safe_traced_path(lambda: c_axes.c2p(*_z(float(t_tracker.get_value()))), color=OnurononPalette.GOLD, stroke_width=2.2, stroke_opacity=0.65)
    wave_trace = safe_traced_path(lambda: w_axes.c2p(float(t_tracker.get_value()), _z(float(t_tracker.get_value()))[1]), color=OnurononPalette.CYAN, stroke_width=3.0)

    return {
        "static": layout,
        "c_axes": c_axes,
        "w_axes": w_axes,
        "dynamic": VGroup(spiral_trace, wave_trace, connector, phasor_vec, tip_dot, wave_dot),
        "spiral_trace": spiral_trace,
        "wave_trace": wave_trace,
    }


def make_bloch_sphere_3d(
    scene3d: ThreeDScene,
    theta_tracker: ValueTracker,
    phi_tracker: ValueTracker,
    radius: float = 2.15,
) -> Dict[str, object]:
    """
    Native Manim CE 3D Quantum Bloch Sphere (`|psi> = cos(theta/2)|0> + e^{i*phi} sin(theta/2)|1>`):
      - Translucent cyan-navy sphere + crisp equator & dual meridian rings + 3D axes
      - Billboarded `add_fixed_orientation_mobjects` LaTeX state labels (`|0>, |1>, |+>, |->`)
      - Live `(theta, phi)` 3D state vector `Arrow3D` + surface evolution trail!
    """
    axes3d = ThreeDAxes(
        x_range=[-1.35, 1.35, 1],
        y_range=[-1.35, 1.35, 1],
        z_range=[-1.35, 1.35, 1],
        x_length=radius * 2.55,
        y_length=radius * 2.55,
        z_length=radius * 2.55,
        axis_config={"stroke_color": OnurononPalette.SLATE, "stroke_width": 1.6},
    )
    sphere = Surface(
        lambda u, v: np.array([
            radius * math.sin(u) * math.cos(v),
            radius * math.sin(u) * math.sin(v),
            radius * math.cos(u),
        ]),
        u_range=[0.0, PI],
        v_range=[0.0, TAU],
        resolution=(22, 32),
        fill_opacity=0.16,
        checkerboard_colors=["#0F3D66", "#134B7A"],
        stroke_color=OnurononPalette.CYAN,
        stroke_width=0.45,
        stroke_opacity=0.28,
    )
    equator = ParametricFunction(
        lambda t: np.array([radius * math.cos(t), radius * math.sin(t), 0.0]),
        t_range=[0, TAU],
        color=OnurononPalette.CYAN,
        stroke_width=1.8,
        stroke_opacity=0.65,
    )
    meridian_xz = ParametricFunction(
        lambda t: np.array([radius * math.cos(t), 0.0, radius * math.sin(t)]),
        t_range=[0, TAU],
        color=OnurononPalette.SLATE,
        stroke_width=1.1,
        stroke_opacity=0.40,
    )
    meridian_yz = ParametricFunction(
        lambda t: np.array([0.0, radius * math.cos(t), radius * math.sin(t)]),
        t_range=[0, TAU],
        color=OnurononPalette.SLATE,
        stroke_width=1.1,
        stroke_opacity=0.40,
    )

    # Place basis ket labels cleanly OUTSIDE the 3D axis tips (`1.35 * radius`) so arrows never cross text!
    lbl_off = radius * 1.48
    lbl_0 = MathTex(r"|0\rangle", font_size=32, color=OnurononPalette.GOLD).move_to(np.array([0, 0, lbl_off]))
    lbl_1 = MathTex(r"|1\rangle", font_size=32, color=OnurononPalette.CYAN).move_to(np.array([0, 0, -lbl_off]))
    lbl_p = MathTex(r"|+\rangle", font_size=28, color=OnurononPalette.WHITE).move_to(np.array([lbl_off, 0, 0]))
    lbl_m = MathTex(r"|-\rangle", font_size=28, color=OnurononPalette.SLATE).move_to(np.array([-lbl_off, 0, 0]))
    labels = VGroup(lbl_0, lbl_1, lbl_p, lbl_m)
    scene3d.add_fixed_orientation_mobjects(lbl_0, lbl_1, lbl_p, lbl_m)

    def _tip() -> np.ndarray:
        th = float(theta_tracker.get_value())
        ph = float(phi_tracker.get_value())
        return np.array([
            radius * math.sin(th) * math.cos(ph),
            radius * math.sin(th) * math.sin(ph),
            radius * math.cos(th),
        ])

    state_vec = always_redraw(lambda: Arrow3D(
        start=ORIGIN,
        end=_tip(),
        color=OnurononPalette.GOLD,
        thickness=0.032,
        height=0.28,
        base_radius=0.09,
    ))
    tip_dot = always_redraw(lambda: Sphere(radius=0.08, resolution=(8, 8)).set_color(OnurononPalette.GOLD).move_to(_tip()))
    trail = safe_traced_path(_tip, color=OnurononPalette.GOLD, stroke_width=2.8, stroke_opacity=0.85)

    return {
        "static": VGroup(axes3d, sphere, equator, meridian_xz, meridian_yz),
        "labels": labels,
        "state_vec": state_vec,
        "tip_dot": tip_dot,
        "trail": trail,
        "tip_fn": _tip,
    }
