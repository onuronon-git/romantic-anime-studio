---
name: onuronon-video
description: >-
  Self-improving end-to-end 2D scientific documentary and explainer video production skill for the
  "Onuronon" YouTube channel and Facebook page. Use this skill whenever the user asks to find viral
  mathematics, physics, engineering, scientific mystery, or scientific history topics, or to
  research, script, source royalty-free archival/modern media, animate, voice, edit, or refine a
  video for Onuronon. Combines LaTeX-first Manim CE (MathTex, exact analytical plots,
  MovingCameraScene), movie-like cinematic 2D cartoon animation (multi-shot film grammar,
  multi-plane rigged 2.5D parallax & AI Image-to-Video), HyperFrames, Remotion, cinematic-film
  documentary boards, Whisper SRT alignment, Edge TTS or user-supplied voiceover, Demucs stem
  separation, subtle SFX, and FFmpeg mastering (2D only; no Blender; no logo until specified).
---

# Onuronon Scientific Video Production Skill (Self-Learning Edition)

Produce high-retention, cinema-grade 2D scientific documentaries, mathematical/physics explainers, and short-form Reels/Shorts for **Onuronon** (*"Resonance"*).

> **Scope & Brand Boundaries:**
> 1. **2D & Documentary Only**: Do **not** invoke Blender or 3D modeling pipelines right now.
> 2. **No Channel Logo Right Now**: Do **not** add an Onuronon logo intro, watermark, or outro—the user will add logo style specifications later.
> 3. **Show-Don't-Type & High-Frequency Cinema Pacing Rule**:
>    - **Visual-First ("Show, Don't Type")**: Tell the story through **old-era character-driven 2D cartoon scenes** (where the historical figure actively acts out the voiceover), **After-Effects 3D multi-layer archival dioramas** (`assets/onuronon_ae_diorama.css/.js` with `[data-z]` planes, real aperture rack-focus `focusZ`, cast shadows & vintage dust/physics), physical visual metaphors, and **Manim physics** — NOT big kinetic typography text slides! Keep text to compact archival stamps/labels.
>    - **High-Frequency Dynamic Beats (2.5–4.5s — Zero Parked Frames!)**: Never leave a map, photo, or card parked still while narration advances. Maps get **4–6s max** with rapid 3D camera swoops + moving route markers before diving straight into the character cartoon scene at the destination. Keep continuous organic camera drift, parallax, living character motion, and natural particle physics active on every frame.
>    - **Authentic One-Take Discipline (NEVER Fake Zoom-Blur Slideshows!)**: Apply true One-Take camera motion **ONLY inside genuinely unified continuous spatial worlds** — unified Manim 2D→3D camera dives, unified physical AE 3D archival tables (`ae-museum-table` + smooth `smoothstep` optical DoF), or continuous maps. Between distinct locations/eras, use **clean motivated straight cuts (`AE.cinemaCut(..., "cut")`)** on vocal pauses and rare dissolves (`0.45s`) only for major time jumps.
>    - **Newton-Grade 2D Character Rigging & Accurate Physics**: Always pair `onuronon_cinema2d.js` (`evaluateBlink`, `evaluateEyeSaccade`, `asymmetricBreath`, `updateMicroShaders`) with `onuronon_nature_fx.js` (ground-splash rain, polygon-clipped outdoor window weather—NEVER snow/rain indoors!) and foreground parallax planes (`data-z="+230"`).
>    - **Sparse Motivated SFX & Audible Score**: Keep SFX sparse (**6–10 physical/story hits per 3-min episode**; NEVER put whooshes on every cut!). Use the evolving multi-chord documentary score (`scripts/mix_episode_audio.py --ambient --ambient-db -15.5`, gentle `2.8:1` sidechain ducking) mastered to `-14 LUFS`.

---

## Step 0: Mandatory Pre-Flight Memory Check (Read First!)

Before planning, scripting, or writing any code, read only the lessons that belong to the job (one line each):
```powershell
python .agents/skills/onuronon-video/engine2d/tools/learn.py brief <topic>
```
Topics: `engine2d`, `2d-animation`, `manim-precision`, `manim-typography`, `pacing-editing`, `layout-qc`, `audio`, `branding`, `pipeline`. Open a full lesson with `learn.py show <number>` only when its line fits the task. The complete ledger stays in [references/lessons-learned.md](./references/lessons-learned.md); do not load it whole.

If tools haven't been verified in the current session, run:
```powershell
python .agents/skills/onuronon-video/scripts/check_onuronon_env.py
```

---

## Progressive Reference Guides (Read On Demand)

Load the exact reference guide required for each stage:

| Stage / Domain | Reference File |
| :--- | :--- |
| Past user corrections & permanent quality rules | `learn.py brief <topic>` (Step 0), full text in [references/lessons-learned.md](./references/lessons-learned.md) |
| **Character animation (default): `engine2d`**, any character from photos, hands, speech, multi-camera, focus, light | [engine2d/README.md](./engine2d/README.md), [PIPELINE.md](./engine2d/docs/PIPELINE.md), [CHARACTER_SHEETS.md](./engine2d/docs/CHARACTER_SHEETS.md) |
| Brand palette (`#001f3d`), LaTeX typography, 4 visual modes, safe zones | [references/brand-and-style.md](./references/brand-and-style.md) |
| **LaTeX-first Manim CE** (`MathTex`, exact clamped plots, `MovingCameraScene`) | [references/manim-standards.md](./references/manim-standards.md) |
| **Movie-like 2D cartoon motion**, `12fps` stepped rigging, `f/1.4` aperture & rack-focus, chiaroscuro lighting, `onuronon_cinema2d.js` & `extract_cutout_layers.py` | [references/cinematic-2d-animation.md](./references/cinematic-2d-animation.md) |
| Routing & building compositions in HyperFrames, Remotion, and `cinematic-film` | [references/2d-motion-engines.md](./references/2d-motion-engines.md) |
| Royalty-free media sourcing, Voiceover/Edge TTS, Whisper SRT, Demucs, SFX & FFmpeg | [references/audio-media-pipeline.md](./references/audio-media-pipeline.md) |

## What Every Engine Can Do (written by the engines themselves)

Do not edit these two lists by hand. **After every change of any engine run `python engine2d/tools/capabilities.py`** (`film.py` also runs it at the start of every film). A new engine file in `assets/` shows up by itself; give it a line in `USE` of that tool. All public functions: [references/engine-capabilities.md](./references/engine-capabilities.md).

<!-- engines:start -->
| Engine | What it is | Use it for | Do not use it for |
|---|---|---|---|
| `engine2d/` | Characters and drawn scenes | every scene with a person who acts, speaks or handles objects; places with weather; close-ups; writing; crowds, animals, running and collisions, flying camera, space, hats, dresses, people from behind | charts, maps, equations |
| `assets/onuronon_manim.py` | Mathematics and physics | equations, graphs, geometry, 3D surfaces, neural networks, waves | people, places |
| `assets/onuronon_maps.js` | Historical maps and routes | journeys, countries, borders, camera flights over a map | long stays, 4 to 6 seconds at most |
| `assets/onuronon_mograph.js` | Motion graphics | charts, callouts, interface mockups, one-take transitions | telling a story with people |
| `assets/onuronon_typography.js` | Text and captions | English and Bengali titles, quotes, word-synced captions | long text slides |
| `assets/onuronon_ae_diorama.js` | Archive photos in depth | documents and photos on layers with camera and focus | moving characters |
| `assets/onuronon_cinema2d.js` | Camera stage for pictures | lens, cuts and particles over pictures and cutouts | new characters: use engine2d |
| `assets/onuronon_nature_fx.js` | Wind, rain, water, trees | nature effects on a canvas; engine2d already uses it inside its places | indoor scenes |
| `assets/onuronon_studio_lighting.js` | Light on SVG figures | lamps and shadows for vector2d scenes | engine2d: it has its own light |
| `assets/onuronon_vector2d.js` | SVG places and props | environments and props of older films | characters (retired) |
| `assets/onuronon_dialogue_director.js` | Dialogue timing for old cutout figures | finished films only | new films: engine2d does this with "auto": true |
| `assets/onuronon_global_character.js` | Retired character engine | finished films only | new films |
| `assets/onuronon_vector_v5.js` | Retired character engine | finished films only | new films |
| `assets/onuronon_mesh_rig.js` | Retired character engine | finished films only | new films |
| `assets/onuronon_vector_hands.js` | Retired hands | finished films only | new films |
| `assets/onuronon_cosmos_cinema.js` | Retired character engine | finished films only | new films |

This table and the lists are written by `engine2d/tools/capabilities.py`. Run it after every change of an engine. Every function: [references/engine-capabilities.md](./references/engine-capabilities.md).
<!-- engines:end -->

---

## 6-Stage High-Retention Production Pipeline

Pause for user approval at the **3 Gates** unless the user asks for an immediate end-to-end test run.

### Stage 1: Viral Topic Discovery & Deep Research
1. Search the web for high-curiosity math, physics, engineering, scientific mystery, or scientific history stories with strong visual + mathematical payoffs.
2. Pitch **3–5 viral concepts** (5-second curiosity hook, scientific core, target format `16:9` YouTube or `9:16` Reels/Shorts, and planned visual mix across Cosmos-style 2D cinema, LaTeX Manim, and hybrid documentary motion graphics).
3. **Gate 1 — Topic, Format & 2D Engine Tier Approval**: Confirm topic, aspect ratio, language, voiceover choice (user audio/SRT vs. Edge TTS), AND the user's preferred **2D Animation Engine Tier**:
   - **Theatre-Grade Character Cinema (`engine2d`, Recommended Default for every scene with a character that acts or speaks)**: continuous head and body turns, live eyes, brows and mouth from the voice, a real wrist and finger skeleton, several cameras with focus and light. Start every new film with `engine2d/tools/new_film.py` and write only its `scene.json` (`engine2d/docs/SCENES.md`): no engine code. Then `engine2d/tools/film.py FOLDER --pictures` does the rest: names mistakes in the scene file, makes mouth movement and sound, sets the length and runs all checks. With `"auto": true` and `"shots": "auto"` people react, gesture and get their camera shots by themselves; people can `give` objects to each other and `put` them down. Places (`room`, `street`, `country`, `sea`) with weather, wind and light are drawn by code: `new_film.py FOLDER --people NAME --place sea --time night --weather storm`. Do not add blur without a reason in the story. Head from photos or a head sheet, clothes by `clothes.py`, everything else by code. Do not draw or render on the owner's computer unless they ask. New characters: `engine2d/tools/person.py` (photos to finished character). It draws with the free local model (`--with local`) or Antigravity's image tool (`--with antigravity`); use the one the user asks for, local if they do not say. `film.py` also checks the film (the same checks as `learn.py film <project>`). The engines below stay available for scenes without such a character.
     <!-- engine2d:start -->
   **`engine2d` can do now** (written by `engine2d/tools/capabilities.py`, do not edit by hand): actions walk, turn, sit, stand, pick, put, give, look, gesture, feel, nod, bang, inspect, write; objects apple, ball, book, paper, cup, candle, flask, bulb, magnifier, quill, key; places room, street, country, sea with weather and time of day; shot sizes wide, full, medium, bust, close, tight, insert, camera from above on a table; characters einstein, newton, tesla; background people clerk, lady, maid, worker; everybody turns all the way round (back view); clothes suit, dress; hats tophat, bowler, fedora, straw, sunhat, tricorn, wide, cap; crowds of up to 120 with `"crowd"` who step aside, talk and greet; real physics (nobody walks through anybody, bumps, falls, loose things: apple, ball, crate, box, barrel, basket, bucket, table, book, cone); animals dog, horse, sheep, birds; a second player for films with a camera that moves through the place (`new_film.py --cinema`, `engine2d/docs/CINEMA.md`): street, meadow, sky, ridge, treeAt, house, tower, stall, cart, fountain, rain, bolt, flock, globe, starry, galaxy, slow motion, focus, aperture. Details: `engine2d/docs/CAPABILITIES.md`.
   <!-- engine2d:end -->
   - **Retired for characters since 2026-12-23** (owner's decision): `onuronon_global_character.js`, `onuronon_vector_v5.js`, the characters of `onuronon_vector2d.js`, `onuronon_mesh_rig.js`, `onuronon_vector_hands.js`, `onuronon_cosmos_cinema.js`, `build_turnaround_puppet.py`, `build_body_rig_puppet.py`. Do not use them in new films; use `engine2d`. Keep the files: finished films need them to render again.
   - **Multi-Layer Pure Vector / SVG Cinema (`vector-svg` — `assets/onuronon_vector2d.js`)**: for environments and props only, its characters are retired. Crisp, infinite-resolution multi-layer SVG environments (separate sky, wall with real window cutouts, hero workbench, foreground bokeh `data-z` planes) + fully articulated hierarchical SVG character rigs (`V2D.buildVectorCharacter` driven by `C2D.solve2BoneIK`, `evaluateBlink`, `evaluateEyeSaccade`, `asymmetricBreath`, `VISEME_SVG_PATHS`) + `scout_media.py --kind svg` vector props—zero AI-painted 3D-raster look!
   - **Lightweight Cinema (`lite` — Engine v2.1)**: Faster cutout rigging, 12fps acting, optical DoF, SVG micro-shaders — best for archival boards, portraits & rapid iteration.
   - **Heavy Natural Cinema (`natural` — Engine v3.0)**: Full v2.1 + deterministic Canvas **Procedural Nature Physics** (wind-flexed trees & grass, dynamic water waves & specular glints, boids bird flocks, fireflies, tumbling leaves, fractal lightning, rain + splashes) + **2D Organic Mesh Skinning** (retired for characters).
   - **Hybrid Per-Scene**: Mix `vector-svg`, `lite`, and `natural` shots across 5–10 min episodes via `scripts/render_episode_batch.py`.

### Stage 2: High-Density Script & Multi-Shot Beat Sheet (2.5–4.0s Beats)
Create `Projects/<slug>/script.md` and `Projects/<slug>/beats.md`:
- Break every 10–12 second narration sentence into **3–4 distinct visual shots (2.5–4.0s each)**—never assign one static visual setup to an entire paragraph!
- Route each shot intentionally:
  - **Mathematical equations, derivations, geometry, AI/Transformers, Quantum 3D, waves, physics & mechanical/SVG kinematics** → **Onuronon Manim Dynamic Cinema Engine v1.3 (`assets/onuronon_manim.py`)** (`OnurononMathScene(MovingCameraScene)` + **`Onuronon3DScene(ThreeDScene)`** with fixed-in-frame HUD overlays, 3D gravity wells, EM waves, Lorenz chaos & **3D Quantum Bloch Sphere** `make_bloch_sphere_3d`; `MathTex`/`Tex` only, `SafeZones` + `place_in_zone` zero-cutoff auto-fit, `safe_plot` exact pole splitting + `draw_glow_curve`, `smart_curve_label` + `resolve_label_overlaps`, `EquationStepper`, SciPy RK45 `plot_ode_trajectory` & `create_phase_vector_field`, fast `DecimalNumber` `live_readout_badge`, **AI/Deep Learning suite** `make_neural_network`/`animate_forward_pass`/`make_attention_diagram`/`animate_context_flow`/`make_softmax_bars`/`make_weight_matrix`/`RandomizeMatrixEntries`, **Fourier epicycles** (`make_fourier_epicycles`), **Analytical Spring-Mass** (`SpringMassRig`), **3b1b Complex Exponential Phasor** (`make_rotating_phasor_panel`), **Ray Optics & Double-Slit Waves** (`make_optics_lens_bench`, `make_double_slit_demo`), **Matrix Eigenvectors** (`make_eigen_matrix_panel`), round-join `safe_traced_path`, **multi-part SVG rigging** (`load_svg_rig`), exact zero-wobble `attach_no_slip_rolling`, meshing gears, articulated `VectorHumanRig`, seamless spatial `pan_to_board` / `focus_on`, 3b1b storytelling grammar in `manim-standards.md`, and fast pre-render dry-run `scripts/audit_manim_scene.py` verifying `cutoffs=0, overlaps=0` before 1080p render).
  - **Historical scientist stories, dramatic discoveries, thought experiments** → **Cinematic 2D Cartoon Sequence** with automatic **Multi-Camera Director Coverage** (`stage.defineCameras` + `SHOT_PRESETS`): open distant/wide (`EXTREME_WIDE` / `WIDE_ESTABLISHING` + `craneMove`) → cut/push to character acting (`MEDIUM_STORY` / `MEDIUM_CLOSE` + `orbitParallax` / `rackFocus`) → cut tight on emotional reactions or props (`CLOSE_UP` `85mm` / `EXTREME_CLOSE_UP` `135mm`) → use `LOW_ANGLE_HERO` for breakthroughs, `DUTCH_TENSION` for paradox/mystery, `whipPan` for rapid cause-and-effect transitions, and `[data-cam-angle]` swaps for reverse-angle / over-the-shoulder (OTS) cuts! Never hold a single static framing for an entire paragraph.
  - **After-Effects Motion Graphics, Information Breakdowns, Charts, Object Callouts & UI/UX Demos** → **Onuronon Motion Graphics & UI/UX Engine v2.0 (`onuronon_mograph.js` + `.css`)** — dynamically select the style that fits the scene:
    - **Apple iOS Liquid Glass UI** (`mg-liquid-glass`, `createLiquidGlassCard`, `createLiquidGlassDock`, `animateLiquidSheen`): futuristic science/AI/space explainers, modern translucent floating UI & telemetry over luminous backgrounds.
    - **True Continuous One-Take Carry** (`MG.createOneTakeCamera`, `MG.morphContainer`, `zoomThrough`, `irisStage`, OR standalone `/onetake` skill at `.agents/skills/onetake/` with `lib/motion.js` for 10–30s shutter-blurred one-take promos/UI reels): whenever you want **zero slideshow cuts** — every beat physically morphs or dives out of the previous object!
    - **Single-Page Infinite Canvas Glide** (`MG.createInfiniteWorld`) or **Per-Element Independent Choreography** (`MG.choreographStage`, 13 styles): Keynote-style spatial glides or steady-frame staggered reveals, with all camera & shake dynamics available on demand (`0px` sharp focus on readable data, calm 4.5–6.5s voiceover-synced reading holds).
    - **Bilingual Typography & Kinetic Captions (`assets/onuronon_typography.css/.js` + offline OFL `assets/fonts/`)**: Offline commercial-safe English (`Space Grotesk`, `Playfair Display`, `Inter`, `JetBrains Mono`) + Bengali (`Hind Siliguri`, `Noto Serif Bengali`) engine with `.ot-bn` `যুক্তাক্ষর`/`মাত্রা` protection, 6 kinetic text presets (`animateMaskReveal`, `animateTrackingBloom`, `animateMarkerSwipe`, `animateWordPop`, `animateOdometerStat` with Bengali numerals `০–৯`, `animateEditorialQuote`), and live word-synced `renderCaptionTrack` (`doc-pill`, `kinetic-pop`, `editorial-bar`). For Bengali labels inside Manim, use `OM.make_bengali_tex(...)`.
    - **Animated Historical Maps & Expedition Routes v2.0 (`assets/onuronon_maps.css/.js` + offline Public Domain `assets/geo/world_50m.js`)**: 242 high-detail Natural Earth `50m` countries & islands in 3 documentary themes (`navy-cosmos`, `archival-parchment`, `dark-telemetry`), **After-Effects Stateless 3D Keyframe Camera Rig** (`addCameraKeyframe`, `flyTo` with Van-Wijk parabolic `arcZoom`, `holdDrift`, `flyToBounds`, `bindCameraClock` — zoom `5×–14×` closely onto small cities/islands with `22°–30°` 3D tilt, **Continuous Vector Rasterization via native SVG `viewBox` zoom**, and exact analytical 3D→2D screen-space bilingual pins), inverse-zoom user-space Catmull-Rom routes & geometric sub-path dashed arcs (zero mask bugs, exact endpoints), inline-colored highlights + tiny-island halos, area pulses, live Date + Lat/Lon/Zoom HUD, and `.omap-broll-pip` video overlays.
  - **Sprawling Archival Evidence Boards, Public-Domain Photos & Map Routes** → **`cinematic-film`** (Skia Python + `fetch_commons.py` license-verified Wikimedia Commons sourcing).
- **Gate 2 — Script, Shot-List & Tier Routing Approval**: Confirm facts, shot rhythm, and which shots use `lite` (v2.1), `natural` (v3.0), or `manim` before heavy rendering.

### Stage 3: Audio Foundation & Word-Level Timing Lock
Read [references/audio-media-pipeline.md](./references/audio-media-pipeline.md).
- Use user-supplied voiceover + `.srt` from `Voice_Sub_titles_and_Sound_Effects/` (cleaning background noise via **Demucs** if needed), OR generate narration via **Edge TTS** (`edge-tts`).
- Run **`scripts/srt_sync.py`** (`--input vo.srt` or `--transcribe vo.mp3` via **Whisper** `--word_timestamps True`) to auto-generate **`beat_cues.json`** (used by Manim's `self.play_until_cue(...)` / `self.sync_wait_to(...)`) AND **`beat_cues.js`** (`window.ONURONON_CUES.at("keyword")` for HyperFrames/Remotion) so every shot cut, camera zoom, equation step, and SFX hit locks to the exact spoken word.

### Stage 4: Automated Commercial-Safe Media & Video B-Roll Sourcing
- Run **`scripts/scout_media.py --query "<topic>" --kind <image|svg|video|all> --normalize-video --out-dir Projects/<slug>/media --credits Projects/<slug>/credits.md`** to automatically search NASA Image & Video Library, Wikimedia Commons (plus optional Pexels/Pixabay when API keys are set), enforce a strict commercial-safe license whitelist (Public Domain, CC0, NASA PD, CC-BY, CC-BY-SA — auto-rejects NC/copyrighted assets), download/normalize high-res stills, SVGs, or silent 1080p 30fps HD B-roll MP4s, and populate `Projects/<slug>/credits.md`. Always visually inspect a preview frame of scouted video B-roll to avoid broadcast title/promo slates.

### Stage 5: Visual Production & Mandatory Pre-Delivery Verification Gate
1. **Manim CE**: Follow [references/manim-standards.md](./references/manim-standards.md). Use `MathTex`/`Tex` exclusively (MiKTeX is installed), clamp all plotted functions analytically within `axes.y_range`, use exact `get_secant_slope_group` / `get_area` primitives, and drive dynamic `MovingCameraScene` zooms/pans.
2. **Cinematic 2D Cartoon & Motion Graphics**: Follow [references/cinematic-2d-animation.md](./references/cinematic-2d-animation.md) and [references/2d-motion-engines.md](./references/2d-motion-engines.md). Scaffold each shot with `scripts/build_rig_scaffold.py --tier <lite|natural>` matching the user's chosen tier. Always generate straight ball-capped rig limbs with explicit camera-side hand chirality, enforce `ANATOMY_LIMITS` via `createLimbChain` / `solve2BoneIK`, and maintain continuous micro-motion and 2.5–4.0s shot changes. For 5–10 minute multi-scene episodes, render scene-by-scene via `scripts/render_episode_batch.py --manifest episode_manifest.json --render --qa` so memory stays safe and every scene automatically exports `>=960px` audit stills.
3. **Gate 3 — Mandatory 7-Point Pre-Delivery Verification Audit (NEVER SKIP!)**:
   Before giving ANY final video, animation, or Manim deliverable to the user, extract **high-resolution verification frames (`>= 960px` wide)** at `start`, `mid`, and `peak-action` timestamps **PLUS dense mid-transition 4fps contact strips** across every camera dive, morph, or scene handoff (never inspect holding stills alone!), inspect them via `read_file`, and explicitly pass ALL 7 checks:
   1. **Human Anatomy & Hand Chirality**: Compare every character pose directly against a real human—check left vs. right hand chirality, thumb side, grip realism, elbow/knee bend direction (never hyperextended or double-bent), and natural head/neck alignment. Reject & regenerate any anatomically wrong limb immediately.
   2. **Joint Seams & Alpha Keying**: Inspect shoulder, elbow, wrist, and neck overlaps at full zoom for zero flat cut-lines, zero joint gaps, and zero green/white chroma halos.
   3. **Optical Aperture & Focus Calibration**: Confirm active focal subjects are `0px` razor-sharp (never accidentally blurred by DoF math) while out-of-focus foreground/background planes show realistic bokeh.
   4. **Mathematical & LaTeX Precision** *(Manim)*: Verify native `MathTex` typography, clamped curve domains, exact tangent/area convergence, and zero overlapping labels.
   5. **Framing, Text & Light-Mask Safety**: Confirm zero clipped text, SVGs, UI margins, or hard-edged unmasked light beams.
   6. **Dynamic Pacing, Carry & Automated Motion Oracle**: Run `python .agents/skills/onuronon-video/scripts/audit_motion_quality.py --video <mp4> --mode <mograph|onetake|cartoon>` (automatically executed by `render_episode_batch.py --qa`) to verify balanced reading holds (`20%–78%` still), dynamic burst contrast, continuous carry (`carry_score`), and zero unintended strobing or >1.5s dead holds in action shots.
   7. **Audio-Visual Sync & Stream Integrity**: Verify final `ffprobe` duration, resolution, FPS, and clean audio streams.
   If ANY check fails, **fix the root cause, log a lesson in `lessons-learned.md`, re-render, and re-verify** before handing the final output to the user.

### Stage 6: Beat-Driven Procedural SFX, `-14 LUFS` Mastering & Aspect Ratio Policy
Read [references/audio-media-pipeline.md](./references/audio-media-pipeline.md).
- **Default Format is ALWAYS `16:9` (`1920×1080`)**: Normalize & stitch all clips via **`scripts/render_episode_batch.py --manifest episode_manifest.json --assemble`** with natural transitions (`MG.createInfiniteWorld` / `One-Take` within MoGraph, `xfade` across engines).
- **Opt-In Native `9:16` (`1080×1920`) ONLY After Explicit User Command/Approval**: NEVER auto-generate a `9:16` version and NEVER shrink a `16:9` video into a lazy blurred-pillarbox middle strip. When the user explicitly requests `9:16`, compose **natively for full-canvas `1080×1920`** (Manim `OM.configure_vertical_9_16()` + `SafeZones.*_9_16` + automatic `SOCIAL_DEAD_ZONES_9_16` Oracle; MoGraph `.mg-vertical-stage` + `.mg-v-header` / `.mg-v-hero-zone` / `.mg-v-lower-zone`) so visuals fill 100% of the vertical screen while Top 12%, Bottom 22%, and the Right-Edge Like/Comment/Share icon column stay strictly clear of text and key objects!
- Run **`scripts/mix_episode_audio.py`** to synthesize beat-synced subtle copyright-free procedural science SFX (`whoosh_soft`, `ui_glass_tick`, `chalk_stroke`, `quill_write`, `impact_sub`, `gear_tick`, `reveal_shimmer`, `transition_swell`) + optional `--ambient` underscore sidechain-ducked under narration (`sidechaincompress`), mastered via Windows-safe two-step **`loudnorm=I=-14:TP=-1.5:LRA=11`**, optionally burn HarfBuzz-accurate word-synced English/Bengali captions via **`scripts/render_captions.py --style <doc-pill|kinetic-pop|editorial-bar>`**, and export MP4 + `.srt` + `credits.md` to `Export/`.

---

## Continuous Self-Learning Protocol (Mandatory on Every Correction!)

This skill is designed to **learn permanently from every mistake or user critique**.

Whenever **(a)** the user corrects, critiques, or refines any output (Manim style, plot accuracy, 2D motion, pacing, typography, audio, framing, etc.) OR **(b)** you catch a non-trivial defect during Stage 5 visual/math self-review:

1. **Fix the active project** to satisfy the correction.
2. **Persist the lesson immediately** into [references/lessons-learned.md](./references/lessons-learned.md) by running:
   ```powershell
   python .agents/skills/onuronon-video/scripts/log_lesson.py `
     --title "<Concise rule title>" `
     --category "<manim-precision|manim-typography|2d-animation|pacing-editing|audio|layout-qc|branding>" `
     --mistake "<What went wrong or felt underwhelming>" `
     --cause "<Root technical or design cause>" `
     --rule "<Exact permanent rule / code pattern to follow in all future runs>"
   ```
   Standing rule of the owner: every body part keeps its natural ratio, and people and creatures have a natural size in their environment. `engine2d` measures both (`proportions.py`, `E.floorScale`, `learn.py film`).
   For anything in `engine2d`, use `engine2d/tools/learn.py add` instead: it stores the wrong and the corrected version with a check that must tell them apart, and then try to build the fix into the engine (`learn.py builtin`), so the lesson costs no reading later.
3. **Upgrade the core reference file**: If the lesson introduces or refines a standard workflow, edit the corresponding file in `.agents/skills/onuronon-video/references/` (or `SKILL.md`) in the same turn so the main instructions stay current and contradiction-free.
4. **Re-validate the skill**: Ensure `quick_validate.py` reports `Skill is valid!` (handled automatically by `log_lesson.py`).
