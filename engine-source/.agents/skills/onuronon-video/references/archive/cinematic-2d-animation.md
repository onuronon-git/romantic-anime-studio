# Cinematic 2D Cartoon Animation: Rigging, Camera, Aperture, Environments & Lighting

Reverse-engineered via quantitative pixel metrics and `0.25s`-interval frame-by-frame strip analysis of `Style_References/2D_Cartoon_References/2D_Animation1.mp4` and `2D_Animation2.mp4`.

> **Retired for characters since 2026-12-23** (owner's decision): `onuronon_global_character.js`, `onuronon_vector_v5.js`, the characters of `onuronon_vector2d.js`, `onuronon_mesh_rig.js`, `onuronon_vector_hands.js`, `onuronon_cosmos_cinema.js`, `build_turnaround_puppet.py`, `build_body_rig_puppet.py`. Do not use them in new films; use `engine2d`. Keep the files: finished films need them to render again. The text below about them is kept for old films only.

## Table of Contents
1. [Measured Optical & Timing Signature](#1-measured-optical--timing-signature)
2. [Character, Hand & Facial Rigging (No Crude Vector Puppets!)](#2-character-hand--facial-rigging-no-crude-vector-puppets)
3. [Virtual Cinema Camera & Scientific Shot Grammar](#3-virtual-cinema-camera--scientific-shot-grammar)
4. [Optical Aperture (`f-stop`), Depth-of-Field & Live Rack-Focus](#4-optical-aperture-f-stop-depth-of-field--live-rack-focus)
5. [Environments, Chiaroscuro Lighting & Atmospheric Physics](#5-environments-chiaroscuro-lighting--atmospheric-physics)
6. [Drop-In Code Workflows (HyperFrames, HTML5/Canvas & Remotion)](#6-drop-in-code-workflows-hyperframes-html5canvas--remotion)

---

## 1. Measured Optical & Timing Signature

Pixel-level analysis of `2D_Animation1.mp4` (`363s`) and `2D_Animation2.mp4` (`870s`) established five hard targets that separate authentic 2D cinema from cheap slideshow/Flash animation:

| Parameter | Measured Reference Value | Production Rule in Code |
| :--- | :--- | :--- |
| **Hybrid Frame Cadence** | **37%–42% held character frames** inside a `30fps` stream | Run the 3D multi-plane camera, blur, and lighting smoothly at **30fps**, while stepping character limb/facial poses **"on twos" (`12fps`, `addSteppedCharacterAction`)** so drawings have hand-drawn film weight instead of floaty 60fps tweening. |
| **Shot Editing Rhythm** | **Median shot = `2.20s–2.40s`** (`p25 = 1.35s`, `p75 = 5.0s`) | Alternate tight `1.5–2.4s` close-up reaction/action inserts with `3.5–5.0s` sweeping multi-plane camera glides. Never hold a static shot. |
| **Aperture Sharpness Ratio** | Focal plane is **2.16× to 3.33× sharper** than outer planes | Simulate a fast **`50mm–85mm` cinema prime at `f/1.4–f/2.0`**. Every plane outside `focusZ` MUST carry physical Circle-of-Confusion blur (`3px` to `16px`). |
| **Chiaroscuro Exposure** | Mean luminance **`64–74 / 255`** (~26% low-key) | Keep rooms, streets, and skies moody and low-key so key-lit faces, parchment, and glowing cyan physics beams (`190–245 / 255`) command instant visual hierarchy. |
| **Optical Vignette Falloff** | **46%–51% corner luminance drop** (`0.49–0.54` ratio) | Apply `.c2d-vignette-48` (and `.c2d-distressed-gate` on historical flashbacks) on top of every 2D shot. |

---

## 2. Character, Hand & Facial Rigging (No Crude Vector Puppets!)

### A. Painted Cutout Rigging via `extract_cutout_layers.py` & Strict Human Anatomy Rules
**Never draw crude geometric vector blocks for hands, sleeves, or faces when close to camera—and NEVER rig anatomically reversed hands or pre-bent flat-cut limbs.**

Follow these **5 Mandatory Studio Anatomy Rules** whenever generating and rigging 2D character parts:
1. **The 2D Hand Chirality Law (Never Attach a Left Hand to a Right Shoulder!)**:
   - **Character facing RIGHT**:
     - A hand extending left-to-right with **PALM facing the camera + THUMB on TOP** is anatomically a **LEFT HAND** → ALWAYS mount its arm chain to the **FAR (LEFT) SHOULDER behind the torso (`z-index: -1`)** so the chest overlaps the shoulder naturally!
     - A hand extending left-to-right mounted on the **NEAR (RIGHT) SHOULDER in front of the torso (`z-index: +1`)** MUST show the **BACK/DORSAL side** (knuckles facing camera, thumb tucked on the far/inner side).
   - **Character facing LEFT**: Mirror symmetrically (palm-facing + thumb-on-top extending right-to-left = **RIGHT HAND** → mount to far shoulder behind torso).
2. **Straight Neutral Rest Limbs + Rounded Ball-Joint Caps**: Generate every articulated limb bone (`upper_arm`, `forearm`, `thigh`, `shin`) **STRAIGHT along a clean horizontal (`0°`) or vertical (`90°`) axis** with **smooth semi-circular rounded ball-joint caps at BOTH ends** (shoulder ball, elbow ball, wrist ball). Never bake a 90°-bent elbow or flat straight-cut sleeve ends into a rigged limb—overlapping rounded ball caps rotate seamlessly from `0°` to `140°` with zero seam gap or double-elbow kink.
3. **Biomechanical Range-of-Motion Clamping (`ANATOMY_LIMITS` + `createLimbChain`)**: Always pass `restUpperDeg`, `restLowerDeg`, `upperRange`, and `maxFlexDeg` to `C2D.solve2BoneIK(...)` or `C2D.createLimbChain(...)` (v2.1). Human elbows bend ONLY `0°..142°` inward (never hyperextend backward); wrists stay within `-48°..+52°`; necks within `-24°..+28°`. Run `C2D.validateRigAnatomy(...)` during verification.
4. **Auto-Slice Zero-Fringe PNGs + Rim-Lights**:
```powershell
python .agents/skills/onuronon-video/scripts/extract_cutout_layers.py `
  --input Projects/<slug>/assets/newton_parts_sheet.jpg `
  --outdir Projects/<slug>/hf_scenes/assets/rig `
  --mode auto-components --bg auto --rim-light left --shadow
```
5. **High-Res Human Realism Check Before Final Delivery**: Always inspect a full-resolution (`>= 960px` wide) crop of the assembled character at peak limb motion—physically check the hand grip, thumb side, elbow bend, and shoulder overlap against a real human arm before shipping!

### B. 4-Phase Physical Action Grammar + Velocity Motion Blur
Observed directly in the *Giordano Bruno wax-seal slam* (`2D_Animation2.mp4` @ `480s`) and *Sumerian clay-tablet stylus* (`@ 190s`):
1. **Rest / Grip Settle (`0.2–0.3s`)**: Left hand pins the parchment/prop; subtle breathing idle (`scaleY: 1.0 -> 1.012`).
2. **Anticipation Wind-Up (`0.25–0.35s`, `power2.out`)**: Move the limb in the **opposite** direction first (lift stamp high up and back; pull quill slightly up before a stroke).
3. **Fast Strike / Action + Directional Velocity Motion Blur (`0.12–0.18s`, `power4.in`)**: During high-velocity limb travel, apply an SVG directional `<feGaussianBlur stdDeviation="8, 1">` **only to the fast-moving arm/prop layer** while keeping the rest of the frame razor-sharp!
4. **Hard Compression Hold + Micro-Shake & Settle (`0.35–0.5s`)**: Zero motion blur instantaneously on impact, trigger `stage.impactShake(tl, hitTime, 8, 0.24)`, hold compression for `0.3s`, then lift smoothly (`power2.out`) to reveal the result (embossed wax seal, drawn diagram, split light ray).

### C. 4-Layer Facial Micro-Acting Rig (For Close-Ups)
Observed in *Faraday's emotional close-up* (`2D_Animation1.mp4` @ `212s`):
Even when a character's head barely tilts (`1.5°`), bring close-ups alive on `12fps` twos by rigging four subtle SVG/PNG facial overlays over a clean painted base face:
1. **Eyebrows** (`left_brow`, `right_brow`): inner-brow vertical shift (`±5px`) + slight rotation (`±6°`) from furrowed concentration to realization.
2. **Pupil Saccades**: Eyes never drift slowly unless tracking a moving object—dart pupils crisply (`4–7px` in `0.08s`) between thought beats, plus occasional `0.12s` **eyelid blinks**.
3. **Lower Eyelids / Cheek Squint**: Push lower lid upward `2–3px` during a smile or intense squinting into bright light.
4. **Mouth Corner Crease**: Morph SVG path between neutral, slight frown, and subtle realization smile.

---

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

## 6. Drop-In Code Workflows (Engine v2.0 — HyperFrames, HTML5/Canvas & Remotion)

### A. One-Command Project Scaffold + Auto-Component Painted Rig Slicer
1. **Scaffold a pre-wired 2D Cinema v2.0 project**:
   ```powershell
   python .agents/skills/onuronon-video/scripts/build_rig_scaffold.py `
     --project Projects/<slug>/hf_scenes --duration 12.0 --aspect 16:9
   ```
2. **Auto-slice an ungridded AI painted character rig sheet** (head, torso, upper_arm, forearm, hand, hair_lock, cloak_tail, prop) into zero-fringe transparent PNGs + rim-lights + contact shadows + `rig_manifest.json`:
   ```powershell
   python .agents/skills/onuronon-video/scripts/extract_cutout_layers.py `
     --input Projects/<slug>/assets/character_sheet.jpg `
     --outdir Projects/<slug>/hf_scenes/assets/rig `
     --mode auto-components --bg auto --rim-light left --shadow
   ```

### B. Engine v2.0 Micro-Detail API (`assets/onuronon_cinema2d.js`)
Every function is **100% pure & deterministic at timestamp `t`** (safe for HyperFrames multi-worker parallel rendering):
- **2-Bone Analytical 2D IK & Walk Cycle**:
  - `C2D.solve2BoneIK(rx, ry, tx, ty, L1, L2, bendDir)` — solves exact shoulder/elbow or hip/knee angles to reach any animated target `(tx, ty)`.
  - `C2D.evaluateWalkCycle(t, { cycleHz: 0.95, strideX: 78, liftY: 28, bobY: 11, poseFps: 12 })` — full 12fps stepped walk cycle with hip bob, torso lean, foot lifts, opposite arm swings, and coat-tail drag.
  - `C2D.dampedFollowThrough(parentAngleFn, t, lagSec, dragGain, windAmp)` — organic lagging follow-through on hair curls, cloak tails, sleeves, and feathers.
- **Micro-Detail Facial & Living-Stillness Rig**:
  - `C2D.asymmetricBreath(t, 15)` — 38% inhale / 62% relaxed exhale breathing cycle for chest, shoulders, and collar.
  - `C2D.evaluateBlink(t, [1.1, 3.8])` — natural 0.17s asymmetric blink closure.
  - `C2D.evaluateEyeSaccade(t, [{t:0,x:0,y:0}, {t:1.4,x:-7,y:4}])` — crisp 0.065s ballistic eye darts.
  - `C2D.textToViseme(lineText, progress01)` + `C2D.VISEME_SVG_PATHS` — 12fps lip-sync viseme mouth shapes (`REST`, `MBP`, `AI`, `E`, `O`, `FV`, `SMILE`, `FROWN`).
- **Organic Micro-Shaders & Cel Sprite Sequencer**:
  - `C2D.injectStudioFilterBank(document.body)` + `C2D.updateMicroShaders(t)` — activates deterministic `8fps` hand-drawn cel **line boil** (`url(#c2d-line-boil)`), **cloth/hair wind ripple** (`url(#c2d-cloth-ripple)`), **flame heat shimmer** (`url(#c2d-flame-shimmer)`), and **water reflection ripples** (`url(#c2d-water-ripple)`).
  - `C2D.updateSpriteCel(el, t, { cols: 4, rows: 1, fps: 12, mode: "loop" })` — frame-by-frame sprite-sheet player.
- **Virtual Cinema Camera, 4-Phase Strikes & Atmosphere**:
  - `C2D.createCinemaStage(sel, { lens: "50mm", focusZ: 0, fStop: 1.6 })` — lens presets `24mm`, `35mm`, `50mm`, `85mm`, `135mm`, calibrated Circle-of-Confusion blur (`25px` focal dead-zone), `stage.rackFocus(...)`, `stage.dollyZoom(...)`, `stage.impactShake(...)`.
  - `C2D.addFourPhaseStrike(tl, el, blurNode, stage, cfg)` — anticipation wind-up → directional velocity blur strike → squash-and-stretch impact shake → elastic settle.
  - `C2D.populateDepthParticles(stageEl, tl, t0, dur, { type: "dust"|"ember"|"rain", count: 28 })` & `C2D.renderFilmGrain(canvasEl, t, 18)`.

### C. Remotion (React + `useCurrentFrame()`) Bridge
Import the exact same deterministic math from `.agents/skills/onuronon-video/assets/onuronon_cinema2d_remotion.mjs` inside React compositions driven by `const frame = useCurrentFrame(); const { fps } = useVideoConfig(); const t = frame / fps;`.

---

## 9. Dual-Tier Engine v3.0 Architecture: Lightweight (`lite`) vs. Heavy Natural (`natural`)

Always ask the user (at Gate 1 / Gate 2) which 2D animation tier they want for the episode or per-scene:

| Tier | Flag / Module Stack | Render Cost | Best Use Cases |
| :--- | :--- | :--- | :--- |
| **Lightweight Cinema (`lite` — v2.1)** | `--tier lite` (`onuronon_cinema2d.js` + `.css`) | **Fast / Low RAM** (4 workers) | Indoor portraits, dialogue, historical boards, study/lab explainers, fast tests & rapid iteration. |
| **Heavy Natural Cinema (`natural` — v3.0)** | `--tier natural` (`onuronon_cinema2d.js` + `onuronon_nature_fx.js` + `onuronon_mesh_rig.js`) | **Heavier Canvas** (2 workers recommended) | Outdoor storytelling, nature physics, wind-flexed trees & swaying grass, dynamic water waves & moon glints, flocking birds, glowing fireflies, drifting leaves, fractal lightning + rain splashes, and seamless 2D organic mesh-skinned cloaks/limbs. |
| **Hybrid Episode (Recommended for 5–10 min)** | Per-scene `"tier": "lite"` or `"natural"` in `episode_manifest.json` | **Optimal balance** | Use `lite` for 60–70% of dialogue/explainer beats and `natural` for atmospheric hero shots, batched via `scripts/render_episode_batch.py`. |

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

## 2D Vector Studio Engine v8.0 (Broadcast Studio Suite)

> **Retired for characters since 2026-12-23** (owner's decision): `onuronon_global_character.js`, `onuronon_vector_v5.js`, the characters of `onuronon_vector2d.js`, `onuronon_mesh_rig.js`, `onuronon_vector_hands.js`, `onuronon_cosmos_cinema.js`, `build_turnaround_puppet.py`, `build_body_rig_puppet.py`. Do not use them in new films; use `engine2d`. Keep the files: finished films need them to render again. The text below about them is kept for old films only.

Use these 6 modular tools together inside `OnurononGlobalCharacter` (`assets/onuronon_global_character.js` v8.0) whenever building multi-layer vector documentary character scenes:

1. **Multi-View Graphic-Novel Turnaround Pipeline (`scripts/build_turnaround_puppet.py`)**:
   - Auto-slices a 3-view `#00FF00` chroma-green turnaround sheet (`Front | 3/4 | 90° Profile`) or 3 separate view cutouts, normalizes all views to identical Loomis cranial scale, auto-calibrates mouth anchors via MediaPipe 468 landmarks, and traces each view with `vtracer` into `<id>_turnaround_puppet.js`.
   - Mount via `dna.turnaroundHead` or `char.attachTurnaroundHead(ONURONON_TURNAROUND_PUPPETS[id])` for automatic `yaw`-driven view switching with Whisper lip-sync.
2. **Real-Photo 468-Point 3D Face Sculptor (`scripts/analyze_reference_face.py` v2.0)**:
   - Uses `mediapipe.tasks.vision.FaceLandmarker` (`assets/models/face_landmarker.task`) to extract 478 3D landmarks (`skullWidthScale`, `jawWidthScale`, `chinLengthScale`, `eyeSpacingScale`, `eyeAspectScale`, `browArchScale`, `noseLengthScale`, `noseProtrusionScale`, `mouthWidthScale`, `lipFullnessScale`) + landmark-anchored mustache & sepia-safe cel palettes into `dna.faceGeometry`.
3. **Video-to-2D Motion Capture (`scripts/extract_mocap_pose.py`)**:
   - Uses `mediapipe.tasks.vision.PoseLandmarker` (`assets/models/pose_landmarker_lite.task`) + Savitzky-Golay smoothing on any MP4/MOV/WEBM clip to export Loomis-normalized 24fps rig channels (`<name>_mocap.js`). Drive any character via `char.update(t, { mocapTrack: ONURONON_MOCAP[name] })`.
4. **Scene-Reactive Cinema Lighting, Cast Shadows & Organic Ink (`assets/onuronon_studio_lighting.js`)**:
   - `OnurononStudioLighting.createSceneLightRig(svg)` projects live silhouette-hugging directional rim highlights, dynamic ground cast shadows, tapered calligraphic ink hierarchy, and optional deterministic 12fps hand-drawn line boil (`feTurbulence` + `feDisplacementMap`).
5. **Multi-Character Dialogue Director (`assets/onuronon_dialogue_director.js`)**:
   - `OnurononDialogueDirector.createDialogueDirector({ camera })` orchestrates 2–4 characters with live eye-line gaze locking (`lockGaze`), active-listener blinks & nods, automatic cinema coverage (`master_2shot`, `cu_speaker`, `ots_left`, `ots_right`), and physical prop handoffs (`scheduleHandoff`).
6. **Automated Pre-Render Rig & Frame QA Guard (`scripts/audit_vector_rig.py`)**:
   - **MANDATORY pre-render gate**: `python scripts/audit_vector_rig.py --html <index.html> --duration <sec> --step 0.5 --strict` scrubs live headless Chromium across the entire timeline and fails fast on any JS/network error, joint gap, Z-order violation, head cropping, or caption-over-face collision BEFORE burning render time.

---

## Cosmos Cinema Noir Engine v9.0 (Theatrical Feature-Film Standard)

Reverse-engineered frame-by-frame from `Style_References/2D_Cartoon_References/2D_Animation1.mp4` & `2D_Animation2.mp4` (*Cosmos: A Spacetime Odyssey*):

1. **Characters (`cosmosNoir: true` + 3-View Turnaround Heads)**:
   - Always generate a unified 3-view graphic-novel turnaround head (`Front | 3/4 | Profile`) via `scripts/build_turnaround_puppet.py` for hero historical figures, paired with `cosmosNoir: true` in `onuronon_global_character.js` & `onuronon_vector_hands.js` for bold pure-black chiaroscuro ink shadow blocks, angular coat drape wedges, and faceted adult anatomy.
2. **3-Plane Theatrical Depth (`assets/onuronon_cosmos_cinema.js`)**:
   - **Plane 1 (`Z = -260`, `data-scale="1.36"`)**: Rich painterly oil/gouache historical environment painting (ZERO flat gradients!), softened naturally by cinema lens bokeh (`50mm–85mm`, `f/1.8–f/2.8`).
   - **Plane 2 (`Z = 0`)**: Sharp ink-lined characters + diagonal volumetric light shafts (`createVolumetricShaft`) with deterministic drifting dust motes + scene-reactive rim lighting (`onuronon_studio_lighting.js`).
   - **Plane 3 (`Z = +90..+140`)**: Out-of-focus foreground framing occluders (`addForegroundOccluder`: backlit `apothecary_bottles`, `audience_shoulders`, `desk_books`).
3. **Motion Cadence & Multi-Shot Film Grammar**:
   - Animate hero character acting on **2s (`fps: 12`)** with restrained, dignified gestures while keeping camera pushes smooth on 1s.
   - Cut cleanly every **2.7s–5.0s** between establishing shots, foreground-framed medium close-ups, and **macro prop insert close-ups** (hands touching books, prisms, pouring beakers), using poetic double-exposure `cosmosDissolve()` transitions between narrative thoughts.
   - Finish every composition with `mountFilmFinish()` (chiaroscuro vignette + warm baroque oil glaze + 12fps deterministic 35mm grain).

---

## Pillar 2 — Illustrated Graphic-Novel Body/Coat + Articulated Sleeve Vector Rigging (v10.0)

Eliminates the visual mismatch between movie-quality graphic-novel faces and geometric SVG coats/sleeves so the **entire character** shares one cohesive *Cosmos* ink & cel-shading style:

1. **Reusable CLI Pipeline (`scripts/build_body_rig_puppet.py`)**:
   - Feed two focused `#00FF00` chroma-green sheets (`--torso-sheet <Front|3/4|Profile>` and `--sleeve-sheet <Upper|Forearm>`) or individual cutouts (`--torso-front`, `--torso-3q`, `--torso-profile`, `--upper-sleeve`, `--forearm-sleeve`).
   - Runs edge-preserving bilateral denoising (`cv2.bilateralFilter`) + `vtracer` (`filter_speckle=14`, `layer_difference=24`) to remove JPEG speckle and emit crisp flat cel-shaded vector coats.
   - Auto-calibrates neck opening, view-aware armhole sockets (`nearSh`, `farSh`), sleeve bone axes, tilt corrections, and coat fabric colors — exporting `<id>_body_rig_puppet.js` (`window.ONURONON_BODY_RIG_PUPPETS[id]`) AND an annotated pivot QA contact sheet (`<id>_body_rig_preview.png`).
2. **Global Mounting API (`onuronon_global_character.js` v10.0)**:
   - Pass `bodyRigPuppet: ONURONON_BODY_RIG_PUPPETS[id]` (or call `char.attachBodyRigPuppet(puppetObj)`) alongside `turnaroundHead`.
   - Automatically wires: multi-view coat torso switching (`front | 3/4 | profile`), exact garment-measured armhole sockets, collar-wrap neck masking (`collarWrapHalfWH`, `collarWrapTopOffsetH`, diagonal slope on `profile` so bare lower-neck flare tucks cleanly inside high collars!), articulated illustrated upper/forearm sleeves with tight seamless elbow bridge discs, depth-shaded far arm (`feColorMatrix`), clipped white linen wrist cuff lip overlapping the seamless 15-DOF 5-finger hand, and subtle deterministic 2D soft-cloth sway (`skewX` + breath `scaleY`).
   - Match hand skin palettes (`palette: { skinLight, skinMid, skinShadow }`) to the illustrated head's actual skin tone and set `rimStrength: 0` on `studio_lighting.js` when illustrated coats already carry their own painted chiaroscuro shading.
