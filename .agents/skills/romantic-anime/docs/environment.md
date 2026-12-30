# Environment Bible & 5-Layer Parallax Specification

## 1. Recurring Universe Locations (Phase 1)
1. `UNIVERSITY_CAMPUS_001` — Open academic quad, stone walkways, deciduous trees, glass-and-brick lecture hall.
2. `COFFEE_SHOP_001` — Intimate corner café with large street-facing windows, warm wood tables, back-right espresso counter.
3. `ADRIAN_APARTMENT_001` — Compact student studio, desk by window, bookshelves, muted slate-and-oak palette.
4. `ELENA_APARTMENT_001` — Sunlit compact apartment with sketchbook corner, warm cream textiles, potted plants.
5. `TRAIN_STATION_001` — Covered commuter railway platform with steel-and-glass canopy, bench, tracks on right, wet reflective concrete.

## 2. Five-Layer Parallax Architecture
Inspired by `engine2d` cinema planes and Rigby2D's layered film sets, every hero location is split into 5 independent layers with depth parallax multipliers (`0.0` = infinity, `1.0` = character focal plane, `>1.0` = foreground occluder):

| Layer | Depth Factor | Contents | Motion / FX |
|---|---:|---|---|
| `01_background` | `0.15` | Sky, clouds, distant city skyline, mountains | Slow cloud drift, distant bokeh twinkle |
| `02_midground` | `0.55–0.85` | Architecture, platform/walls, furniture, train | Wet reflections, passing vehicles, swaying foliage |
| `03_foreground` | `1.25–1.45` | Framing pillars, railings, table edges, umbrella rim, rain-streaked glass | Subtle defocus blur, parallax sweep on push-in |
| `04_lighting` | `1.00` | Key light shafts, lamp halation, headlight sweep, rim-light tint | Animated intensity pulse, passing train glow |
| `05_atmosphere` | `0.3–1.6` | Multi-depth rain streaks, mist, dust motes, breath vapor, water ripples | Procedurally animated per frame (never static!) |

## 3. Lighting Variants (4 Required per Location)
Every location YAML defines palette and lighting parameters for:
- `morning` — Cool-warm golden low-angle light, crisp shadows
- `afternoon` — Balanced warm daylight, soft contrast
- `evening` — Amber tungsten interiors vs. twilight indigo exteriors
- `rainy` — Cool desaturated slate-blue ambient + warm practicals (lamps/train windows) + specular wet reflections

## 4. Spatial Continuity Rules
- **180-Degree Line:** Define explicit `left`/`right` landmarks in the YAML layout map.
- **Seating & Facing Lock:** If Adrian sits on the left and Elena on the right in an establishing shot, reverse shots and over-the-shoulder angles MUST preserve screen direction unless a motivated camera move visibly crosses the line.
- **Floor Scale Calibration:** Record `floor_y` and `px_per_cm` at near/far depths (matching `engine2d` `GROUND` calibration) so 180 cm Adrian is always visibly taller than 165 cm Elena at the same depth.
