# Onuronon Brand Identity & Visual Style Guide

Codifies Onuronon's visual language derived from `Previous_Manim_Codes/` and `Style_References/`.

> **Logo Policy (Active):** Do **NOT** add an Onuronon logo intro, watermark, or outro right now. Logo animation and placement rules will be added by the user later.

---

## 1. Signature Color Palette

- **Deep Midnight Navy (Primary Manim & Science Canvas)**: `#001f3d`
- **Dark Documentary Charcoal (Alt Motion-Graphics Canvas)**: `#0d1117` / `#121418`
- **Resonance Cyan / Teal (Primary Accents)**:
  - Light Sky: `#C7E9F1` (`BLUE_A`)
  - Soft Teal: `#ACEAD7` (`TEAL_A`)
  - Vibrant Cyan: `#29ABCA` (`BLUE_D`) / `#00E5FF` (glowing physics overlays)
- **Documentary Warm Gold / Amber (Chiaroscuro Light & Key Highlights)**: `#F4B942` / `#E5A93C`
- **Semantic Manim Variable Palette** *(from `Previous_Manim_Codes/`)*:
  - Time / Independent Variable (`t`, `x`): `#FFFFFF` (`WHITE`)
  - Position / Distance (`s`, `y`): `#C7FF30` or `YELLOW`
  - Velocity / Derivative (`v`, `\dot{f}`): `#E5FF9E` or `GREEN_A`
  - Operators (`=`, `+`, `()`, `\Rightarrow`): `#ADD8E6` or `WHITE`
  - Primary Equations / Curves: `#00FF00`, `GREEN_A`, or `BLUE_B`

---

## 2. Bilingual Typography & Kinetic Caption System (English + বাংলা)

All offline SIL Open Font License (OFL, 100% commercial-safe) fonts are bundled directly in `.agents/skills/onuronon-video/assets/fonts/` and driven by **`assets/onuronon_typography.css`** + **`assets/onuronon_typography.js`** (`window.OnurononTypography`):

| Role | English Font (Offline OFL) | Bengali / বাংলা Font (Offline OFL) | 16:9 Size (`1920×1080`) | 9:16 Size (`1080×1920`) | Color Token |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Hero Display / Titles** | `Space Grotesk` (700) | `Hind Siliguri` (700 Bold) | `72–96px` | `64–84px` | `#F8FAFC` + `*#F4B942*` / `~#00E5FF~` |
| **Section Kicker** | `Space Grotesk` (700, `+0.16em` tracking) | `Hind Siliguri` (600, **`0` tracking**) | `20–24px` | `24–28px` | `#F4B942` (Gold) / `#00E5FF` (Cyan) |
| **Documentary Editorial / Quotes** | `Playfair Display` (600/Italic) | `Noto Serif Bengali` (600) | `34–44px` | `36–46px` | `#F8FAFC` + Gold highlighter swipe |
| **Body / UI Labels** | `Inter` (500–600) | `Hind Siliguri` (500–600) | `28–36px` | `32–40px` | `#CBD5E1` |
| **Odometer Stats / Code / Telemetry** | `JetBrains Mono` (700, `tnum`) | `Hind Siliguri` (`0–9` -> `০–৯` `toBengaliDigits`) | `64–110px` | `64–96px` | `#F4B942` / `#00E5FF` |
| **Live Captions** | `Inter` / `Space Grotesk` (700–800) | `Hind Siliguri` (700 Bold) | `42–52px` | `46–58px` | `#F8FAFC` base -> `#F4B942` active word |

### Critical Bengali (`বাংলা`) Shaping Rules (Mandatory!)
1. **NEVER split Bengali text character-by-character** (`split("")`) — it breaks conjuncts (`যুক্তাক্ষর` like `ক্ষ`, `জ্ঞ`, `স্ট`, `দ্ব`, `ক্র`) into disconnected halants! Always animate at **word** or **line** level (`OT.animateMaskReveal`, `OT.animateWordPop`).
2. **NEVER apply positive `letter-spacing` to Bengali** — it cracks the continuous top horizontal bar (`মাত্রা`). Always apply `.ot-bn` (enforces `letter-spacing: 0 !important`), and `OT.animateTrackingBloom` automatically falls back to scale + opacity bloom for Bengali.
3. **Generous Diacritic Mask Padding**: Keep `line-height: 1.38–1.42` and `.ot-word-mask` padding (`0.14em` top, `0.18em` bottom) so upper/lower vowel signs (`ি`, `ী`, `ু`, `ূ`, `ৃ`, `ঁ`) never clip during mask reveals.
4. **HarfBuzz Shaping Always**: Use Chromium/HyperFrames (`onuronon_typography.js`) or **`scripts/render_captions.py`** (Playwright HarfBuzz PNG alpha overlay) for captions — **NEVER** FFmpeg `drawtext` for Bengali!
5. **Manim LaTeX & Bengali**:
   - **English Math & Labels**: Always `MathTex` / `Tex` (MiKTeX installed; never plain sans-serif `Text()` for equations or plot axes, and never wrap digits inside `\mathbb{}`).
   - **Bengali Labels in Manim**: Use **`OM.make_bengali_tex("আইনস্টাইনের আপেক্ষিকতা", ...)`** (XeLaTeX + `fontspec` + bundled `HindSiliguri-Bold.ttf` / `NotoSerifBengali-Variable.ttf`).

### 6 Kinetic Typography Animations & 3 Caption Modes (`window.OnurononTypography`)
- **Kinetic Presets**: `animateMaskReveal` (word baseline clip slide-up with `*gold*` / `~cyan~`), `animateTrackingBloom` (auto-switches to scale bloom for বাংলা), `animateMarkerSwipe` (`wrapMarkerPhrase` warm gold/cyan highlighter sweep), `animateWordPop` (spring punch), `animateOdometerStat` (tabular numbers + optional `bengaliDigits: true`), `animateEditorialQuote` (serif quote card + glowing bar + timed marker highlight).
- **3 Word-Synced Broadcast Caption Styles** (`OT.renderCaptionTrack` inside HyperFrames OR `scripts/render_captions.py` onto any MP4):
  1. `doc-pill` *(Default YouTube 16:9)*: Dark frosted pill, 5–6 words, active spoken word pops in `#F4B942` Gold (`1.045×`).
  2. `kinetic-pop` *(High-energy explainers / 9:16 Reels)*: 3–4 punchy words, transparent background, crisp multi-layer shadow, active word pops (`1.09×`) in Gold.
  3. `editorial-bar` *(Historical documentary / interviews)*: Clean bottom editorial strip with glowing left accent rule.

---

## 3. Four High-Motion Visual Modes (Cut / Transform Every 2.5–4.0s)

1. **LaTeX-First Manim Science (`#001f3d` + `MovingCameraScene`)**
   - Token-colored `MathTex` derivations with aligned `=` signs, analytically clamped curves, exact `get_secant_slope_group` / `get_area` calculus geometry, coupled dual plots, and dynamic camera zooms/pans.
2. **Cosmos-Style Cinematic 2D Historical Animation** *(from `Style_References/2D_Cartoon_References/`)*
   - Bold angular black ink outlines (`#0B0D10`), two-tone graphic-novel cel shading, warm amber chiaroscuro, blurred painterly backgrounds, parchment technical sketches, and glowing cyan physics waves.
   - **Must move like a real animated film**: a new shot every 2.5 to 4.5 seconds (wide, medium action, close insert), people and places drawn and moved by `engine2d`.
3. **Hybrid Documentary & 3D-Tilted Evidence Boards** *(from `Motion_graphics_Example.mp4`)*
   - Real archival manuscripts/photos, 3D-tilted boards/calendars, yellow highlighter sweeps, red connecting paths, and spotlight glides.
4. **Foreground Cutouts + Dynamic Background Data** *(from `Motion_graphics_Example.mp4`)*
   - Isolated foreground subjects/objects paired with live animated charts, timer pie-slices, glowing wireframe diagrams, and floating depth particles behind them.

---

## 4. Aspect Ratios & Safe Zones

| Platform | Resolution | FPS | Safe Margin (Keep Text & Math Inside) |
| :--- | :--- | :--- | :--- |
| **YouTube Long-Form** | `1920x1080` (`16:9`) | `30` or `60` | 8% outer margin (`x`: 154–1766, `y`: 86–994) |
| **Facebook Reels / YT Shorts** | `1080x1920` (`9:16`) | `30` or `60` | Top 12%, Bottom 22% (clears Reels/Shorts UI), Left/Right 8% |
