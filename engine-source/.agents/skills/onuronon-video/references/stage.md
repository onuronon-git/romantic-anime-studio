# Camera stage for pictures, nature effects, SVG places

`assets/onuronon_cinema2d.js` (lens, cuts, particles), `onuronon_nature_fx.js` (wind, rain, water, trees), `onuronon_vector2d.js` (SVG places and props), `onuronon_studio_lighting.js`. For new scenes with people use `engine2d`; it draws places, weather and light by itself. Use this page only for pictures and cutouts on layers. Working example: `examples/page/vector_places`.

Flags, cloth and dark foreground objects: see [simple.md](simple.md).

## 3. Virtual Cinema Camera & Scientific Shot Grammar

Every 10–15 second story beat must be directed like a live-action cinematographer using **3D Multi-Plane Camera Staging**:

- **Camera Moves**: Combine slow **Dolly-In/Out** (`camZ: 0 -> +110px`), lateral **Truck** (`camX: -35 -> +35px`), vertical **Crane/Pedestal** (`camY`), and **Deterministic Handheld Float** (`handheldFloat(t, 0.65)` in `onuronon_cinema2d.js`—eliminates robotic deadness while staying 100% deterministic for parallel workers!).
- **Cut-on-Action**: Start an action in an Extreme Close-Up (e.g., eyes looking down at desk) and cut mid-motion to the Medium Shot as the hands lift the manuscript.
- **Signature Scientific 3-Shot Sequence** *(from Faraday's polarimeter @ `295s`)*:
  1. **Shot 1 — Side-Profile Silhouette Against Giant Notebook Backdrop**: Stage the scientist & apparatus in dark high-contrast profile (`z = 0`) while the far background (`z = -240`) is their **giant handwritten aged lab notebook page** recording experimental trials, pierced by a bright cyan/white optical ray!
  2. **Shot 2 — Circular Brass Eyepiece POV (`.c2d-eyepiece-mask`)**: Cut directly inside what the scientist sees—softly blurred brass eyepiece ring framing the glowing optical/microscopic/telescopic phenomenon.
  3. **Shot 3 — 180° Reverse Beam Close-Up**: Cut outside the instrument looking *back* down the glowing cyan beam straight into the eyepiece pressed to the scientist's eye!
- ***Cosmos* Portal Match-Cuts**: Push `camZ` *through* an archway, window, chalkboard, mirror reflection, or notebook diagram (`camZ: 0 -> +750px`) to transition seamlessly into Manim `#001f3d` mathematical space.

---

## 4. Optical Aperture (`f-stop`), Depth-of-Field & Live Rack-Focus

Simulated lens optics are mandatory in every 2D shot—never render all depth planes equally sharp!

1. **Physical Circle-of-Confusion Formula** (built into `OnurononCinema2D.calcOpticalBlurPx`):
   $$\text{blur}_{\text{px}}(z) = \text{clamp}\!\left(\frac{26}{f\text{-stop}} \cdot \frac{|z - z_{\text{focus}}|}{650 - 0.35\,z_{\text{focus}}} \cdot 18,\; 0,\; 18\right)$$
   - At **`f/1.4`–`f/1.8`** with `focusZ = 0` (character):
     - Foreground framing occluder (`z = +240`): **`~7–10px` blur**
     - Character & active prop (`z = 0`): **`0px` razor-sharp ink lines**
     - Midground wall/bookshelves (`z = -180`): **`~4–6px` blur**
     - Distant courtyard/sky/mural (`z = -380`): **`~9–13px` blur**
2. **Live Optical Rack-Focus Pulls (`stage.rackFocus`)** *(from Sumerian clay tablet @ `190s`)*:
   - Open a shot focused on the background environment/mural (`focusZ = -260`, foreground hands blurred at `10px` as they rise into frame), then execute a **`0.75s` rack-focus pull** (`stage.rackFocus(tl, -260, +140, tStart, 0.75, 1.4)`) so the foreground hands snap to `0px` sharp while the background melts into `9px` bokeh!

---

## 5. Environments, Chiaroscuro Lighting & Atmospheric Physics

1. **5-to-7 Plane Environment Staging**:
   - `z = -380`: Sky / distant architecture / giant notebook backdrop
   - `z = -220`: `.c2d-aerial-haze` + midground walls / windows / bookshelves
   - `z = -80`: Volumetric `.c2d-godray` light shafts / background crowd silhouettes
   - `z = 0`: Main rigged character + desk/bench
   - `z = +80`: Active foreground hands / apparatus / glowing cyan physics waves
   - `z = +240`: Out-of-focus dark foreground framing elements (bedposts, stone archways, iron bars, hunched audience shoulders covering 15–22% of left/right frame edges!)
   - Top UI/Lens Overlay (`z-index: 900+`): `.c2d-vignette-48` + optional `.c2d-distressed-gate`
2. **90%-Black Chiaroscuro Silhouettes + `2–4px` Rim-Light** *(from Woolsthorpe fireplace @ `745s`)*:
   - In night, tavern, prison, or fireplace interiors, render characters mostly in deep ink black (`#080706`), sculpted along the light-facing edge by a **sharp `2–4px` warm orange-gold rim-light (`#FF9E2C` / `#FFD166`)** (generated automatically via `extract_cutout_layers.py --rim-light left|right`).
   - Modulate the rim-light opacity, warm radial glow, and cast-shadow skew using `OnurononCinema2D.deterministicFlicker(t, 0.18)` so firelight breathes organically across every frame.
3. **3-Tier Depth Weather & Dust Particles (`populateDepthParticles`)**:
   - Always spawn snow, rain, embers, or floating dust across **three separate `data-z` planes** (`z = +220` large blurred fast foreground, `z = +15` crisp focal particles, `z = -210` tiny slow distant particles) so particles automatically inherit true optical aperture blur from `createCinemaStage`!

---

### Heavy Natural Module APIs (`window.OnurononCinema2D.Nature` & `.Mesh`)
1. **Procedural Nature Physics (`assets/onuronon_nature_fx.js`)** — 100% deterministic pure functions of time `t`:
   - `Nature.sampleWind(x, y, t, opts)` & `Nature.sampleAtmosphere(presetA, presetB, blend)` (`dawn`, `day`, `golden`, `dusk`, `storm`, `night`).
   - `Nature.drawSkyBackdrop(ctx, w, h, t, opts)`, `Nature.drawCloudBank(...)`, `Nature.drawGodRays(...)`.
   - `Nature.drawWindTree(ctx, x, y, t, opts)` (recursive wind-flexed trunk/branches + fluttering leaf clusters) & `Nature.drawGrassField(...)`.
   - `Nature.drawWaterSurface(ctx, w, h, horizonY, t, opts)` (perspective multi-octave waves + specular moon/sun shimmer track).
   - `Nature.drawFlock(...)` (wing-flapping + soaring birds), `Nature.drawFireflies(...)`, `Nature.drawDriftingLeaves(...)`.
   - `Nature.getLightningFlash(t, strikeTimes)`, `Nature.drawLightningBolt(...)` (fractal branching discharge synced with sky flash), `Nature.drawRainSheet(...)` (wind-slanted rain + elliptical ground/water splash rings).
2. **2D Organic Mesh Skinning (`assets/onuronon_mesh_rig.js`)** — seamless Canvas 2D affine triangle-strip warping (zero WebGL crashes, zero subpixel seams):
   - `Mesh.evaluateWindRibbon(anchorX, anchorY, length, segments, t, opts)` — travelling-wave cloth/cloak/banner spine driven by `Nature.sampleWind`.
   - `Mesh.drawSpineMesh(ctx, img, spinePts, { axis })` — smoothly warps any PNG sprite or procedural canvas along a curved spine chain.
   - `Mesh.drawPaintedClothRibbon(ctx, spinePts, opts)` — painterly chiaroscuro shaded fabric with crest highlights & shadow troughs.
   - `Mesh.drawSkinnedLimb(ctx, img, rx, ry, jx, jy, ex, ey, halfWidth, opts)` — bends a single painted arm/leg sprite across a 2-bone IK joint with quadratic Bézier joint rounding (zero hard seam cut).
   - `Mesh.createProceduralClothCanvas(w, h, opts)` — instant textured fabric generator.
3. **Multi-Scene 5–10 Minute Batch Orchestrator (`scripts/render_episode_batch.py`)**:
   - Renders each scene (`hyperframes` `lite`/`natural`, `manim`, or pre-rendered `clip`) in an isolated process, automatically extracts `>=960px` Gate-3 audit PNGs (`--qa`), and stitches + loudnorm-masters the verified scenes (`--assemble`).

---

## 10. Cinema Multi-Camera Director Rig (Engine v3.1 — Automatic Story-Beat Coverage)

Available in **both `lite` and `natural` tiers** (`onuronon_cinema2d.js` & `onuronon_cinema2d_remotion.mjs`). Always select the natural cinema framing, focal length, and camera move that serves each narration beat — **do not** stick to one static medium shot:

| Story / Narration Beat | Preset / Lens | Director Method | Why It Works |
| :--- | :--- | :--- | :--- |
| **Setting location, era, or vast natural scale** | `EXTREME_WIDE` / `WIDE_ESTABLISHING` (`24mm`, `f/3.5–5.6`) | `stage.craneMove(...)` | Establishes geography, horizon, weather, and small human scale. |
| **Character acting, dialogue, or walking** | `MEDIUM_STORY` (`35mm`) / `MEDIUM_CLOSE` (`50mm`, `f/1.8–2.2`) | `stage.moveTo(...)` or `stage.orbitParallax(-7, +7, ...)` | Natural chest-up acting with subtle 2.5D depth parallax across layers. |
| **Emotional reaction, realization, or breakthrough** | `CLOSE_UP` (`85mm`, `f/1.5`) or `LOW_ANGLE_HERO` (`28mm`, `camPitch: +5.5°`) | `stage.cutTo(...)` or `stage.dollyZoom(...)` | Isolates face with rich bokeh or gives heroic monumental presence. |
| **Micro-detail (eyes, quill tip, compass, prism, dial)** | `EXTREME_CLOSE_UP` (`135mm`, `f/1.4`) | `stage.cutTo("ecu", t)` + `stage.rackFocus(...)` | Telephoto compression + razor-thin focal plane locks viewer attention. |
| **Scientific mystery, paradox, or impending danger** | `DUTCH_TENSION` (`35mm`, `camRot: -5.5°`, `handheld: 0.95`) | `stage.cutTo(...)` + `stage.impactShake(...)` | Subconscious visual unease without cheesy overlays. |
| **Bird's-eye overview / vulnerability / map setup** | `HIGH_ANGLE_OVERVIEW` (`35mm`, `camPitch: -6.5°`) | `stage.craneMove(...)` | Shows spatial relationships or character smallness. |
| **Fast cause-and-effect jump or energetic transition** | Any target camera | `stage.whipPan(tl, "target", t, 0.28, +1)` | Motion-blurred swish-pan hiding a clean optical/angle cut. |
| **Reverse-angle / Over-the-Shoulder (OTS) cut** | Custom camera with `angle: "ots"` or `"front"` | Tag HTML groups with `data-cam-angle="profile"` vs `data-cam-angle="ots"` | Frame-exact 2D multi-angle coverage (true feature-animation technique). |

### Overscan & Safety Rules for Wide / Pitch / Yaw Camera Moves
- Whenever using `EXTREME_WIDE`, `WIDE_ESTABLISHING`, `craneMove`, `camPitch`, or `camYaw`, background planes (`data-z < 0`) **MUST** have generous overscan (`inset: -24%; width: 148%; height: 148%;`) so CSS 3D perspective never reveals black rectangular frame edges!
- `camPitch` is clamped safely to `[-12°, +12°]` and `camYaw` to `[-14°, +14°]` inside `render()` so 2D cutout layers stay volumetric without flat-card distortion.
- Always tween `stage.state.t` with `ease: "none"` on its own linear tween so physics events (lightning, blinking, beats) stay 100% locked to video timestamps even while `moveTo` / `craneMove` ease smoothly.

---

