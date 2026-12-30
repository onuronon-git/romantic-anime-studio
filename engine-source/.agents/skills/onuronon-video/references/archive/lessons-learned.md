# Onuronon Self-Learning & Correction Ledger

This file is the persistent institutional memory of the **`onuronon-video`** skill.
**Rule:** Before planning or coding any video, read the lines for your topic with `engine2d/tools/learn.py brief <topic>` (not this whole file), and **always append a new lesson** (plus update the relevant reference file) whenever the user corrects an output or self-review uncovers a defect.

---

## Active Lessons Learned

### Lesson #001 — Mandatory LaTeX (`MathTex` / `Tex`) in Manim (2026-12-19)
- **Category**: `manim-typography`
- **Mistake / Symptom**: Used plain `Text("dy / dt = lim ...")` and `Text("THE DERIVATIVE")` in Manim instead of real LaTeX typesetting.
- **Root Cause**: Assumed LaTeX might not be installed instead of checking MiKTeX (`latex`, `dvisvgm`) and inspecting `Previous_Manim_Codes/`.
- **Permanent Rule**: MiKTeX is installed locally. ALWAYS use `MathTex` and `Tex` for titles (e.g., `\mathbb{D}\text{ifferential }\mathbb{C}\text{alculus}`), equations, token-split semantic variable colors, vertically aligned `=` signs, axis labels, and custom tick numbers (skipping `0`). Never use plain `Text()` for math or plot labels.

### Lesson #002 — Exact Mathematical Plot Geometry & Domain Clamping (2026-12-19)
- **Category**: `manim-precision`
- **Mistake / Symptom**: Manual secant clamping looked slightly off, Riemann rectangles left discrete stair-step gaps at `x = b` instead of converging to the true continuous area, and no coordinate projection dashed lines or camera zoom-in were shown.
- **Root Cause**: Hand-rolled approximate line endpoints instead of analytical domain clamping and Manim's exact calculus primitives.
- **Permanent Rule**:
  1. Analytically clamp every plotted curve's `x_range` so `f(x)` never exceeds `axes.y_range`.
  2. Use `axes.get_secant_slope_group(...)` (or exact analytical tangent with dashed `axes.c2p` projection lines) and `MovingCameraScene` zoom-ins for local linearity.
  3. Bound definite integrals with vertical lines at `a` and `b`, and finish Riemann refinements by transforming into `axes.get_area(graph, x_range=[a, b])`.

### Lesson #003 — Movie-Like 2D Cartoon Motion vs. Static Stills (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: 2D cartoon segments looked like still pictures with a slow zoom rather than natural cinematic 2D animation like `Style_References/2D_Cartoon_References/`.
- **Root Cause**: Placed a single flat 16:9 JPG into HyperFrames and applied a 12-second Ken Burns scale/pan with no character/prop rigging, multi-plane parallax, or multi-shot cutting.
- **Permanent Rule**: Never hold a flat still cartoon image with a simple zoom. Break 2D story beats into **2.5–4.0s multi-angle cinematic shots** (Establishing Wide → Medium Character Action → Extreme Close-Up Insert → *Cosmos* Portal Match-Cut), and animate real internal motion using either AI Image-to-Video (2D cel-shaded prompts) or 4–6 depth-plane separated rigs (articulated hands/quills/walk cycles, live SVG ink/physics paths, SVG `feTurbulence` cloth/flame shaders, rack-focus blur pulls, and blurred foreground parallax).

### Lesson #004 — High-Retention Dynamic Pacing & Shot Density (2026-12-19)
- **Category**: `pacing-editing`
- **Mistake / Symptom**: Only 4 main visual setups across 53 seconds (~13s per setup), making the video feel too static to hook modern audiences.
- **Root Cause**: Mapped one static visual setup per full paragraph of narration instead of cutting per phrase/visual beat.
- **Permanent Rule**: Enforce a **visual change, camera move, or angle cut every 2.5–4.0 seconds** (max static hold 1.5s). Use multi-shot sequences, `MovingCameraScene` zooms/pans, foreground cutout + animated background charts, and 3D-tilted documentary cards.

### Lesson #005 — Omit Channel Logo Until User Specifies Logo Style (2026-12-19)
- **Category**: `branding`
- **Mistake / Symptom**: Added an Onuronon logo outro card (which also showed a rectangular CSS `drop-shadow` box around the non-transparent PNG).
- **Root Cause**: Added a brand outro prematurely before the user defined official logo integration rules.
- **Permanent Rule**: Do **NOT** include the Onuronon logo intro, watermark, or outro right now. Wait until the user explicitly adds logo style rules to the skill. (And whenever non-transparent `#001f3d` assets are used later, never apply rectangular CSS `drop-shadow` to an unmasked opaque image.)

### Lesson #006 — Text & SVG Label Clipping Prevention in HyperFrames/Remotion (2026-12-19)
- **Category**: `layout-qc`
- **Mistake / Symptom**: Long SVG `<text>` label `"Accelerating Velocity (Changing Every Instant!)"` clipped at the right border of the SVG viewBox in Beat 2.
- **Root Cause**: Placed right-side SVG `<text>` at `x=550` without `text-anchor="end"` or measuring width against `viewBox="0 0 960 410"`.
- **Permanent Rule**: For right-side SVG labels, always set `text-anchor="end"` anchored inside `viewBoxWidth - 40`, keep labels concise (3–5 words), and fix any clipped text immediately during keyframe visual inspection before final mastering.

### Lesson #007 — GSAP SVG transformOrigin and Soft Light-Beam Alpha Masks (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Rotating SVG polygon with pixel transformOrigin ('760px 175px') swung off-center, and unmasked SVG light/rainbow beams ended at a hard vertical edge mid-frame.
- **Root Cause**: GSAP interprets pixel transformOrigin relative to the element bounding box unless svgOrigin or percentage ('50% 50%') is used; polygonal light cones without linearGradient alpha masks look clipped.
- **Permanent Rule**: In GSAP SVG animations, always use transformOrigin: '50% 50%' (or svgOrigin: 'x y') for in-place element rotation, and always mask light beams/dispersion cones with a horizontal linearGradient fading stop-opacity to 0.0 at the far edge.

### Lesson #008 — Studio 2D Cinema Optics, Painted Cutout Rigging, 12fps Cadence & Rack-Focus (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Early 2D scenes used flat geometric vector limbs or uniform sharpness across depth planes instead of true cinema lens aperture, rack-focus, painted cutout rigs, and 12fps stepped character cadence.
- **Root Cause**: Needed deeper frame-by-frame pixel & optical analysis of 2D_Animation1.mp4 and 2D_Animation2.mp4 plus reusable optical/rigging engine modules.
- **Permanent Rule**: Always use assets/onuronon_cinema2d.js + .css and scripts/extract_cutout_layers.py for 2D cartoon shots: (1) key painted Cosmos-style sprite sheets into hierarchical bones with 2-4px #FF9E2C rim-lights, (2) step character/facial poses at 12fps ('on twos') with 4-phase action + velocity motion blur inside a smooth 30fps multi-plane camera, (3) apply f/1.4-f/2.0 Circle-of-Confusion blur and live 0.75s rack-focus pulls across 5-7 Z-planes, and (4) enforce low-key chiaroscuro exposure with 48% vignette and 3-tier depth particles.

### Lesson #009 — Calibrated Circle-of-Confusion DoF Dead-Zone and Exact-Coord Planes (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: calcOpticalBlurPx over-blurred planes only 40-60px from focusZ (blurring active foreground quill hands and midground characters), and -8% overscan on .c2d-plane shifted pixel-aligned SVGs and clipped split-screen UI margins.
- **Root Cause**: Extra multiplier in optical blur formula without a focal dead-zone, plus applying 116% panning overscan to UI and exact-coordinate SVG layers.
- **Permanent Rule**: Always use the calibrated calcOpticalBlurPx (25px focal dead-zone, max 13px bokeh) in onuronon_cinema2d.js, and add class 'c2d-plane-exact' (inset:0, 100%x100%) on any plane containing split-screen UI cards, pixel-tracked rig bones, or exact-coordinate SVGs.

### Lesson #010 — Onuronon 2D Cartoon Engine v2.0 (2D IK, Micro-Motion Shaders, Lip-Sync, Auto-Component Rigging) (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: v1 engine lacked analytical 2D IK, secondary cloth/hair follow-through, hand-drawn line boil, lip-sync visemes, auto-component sprite slicing, and a Remotion ES-module bridge for animating micro-details.
- **Root Cause**: Initial engine only covered camera parallax, aperture blur, and basic 12fps stepping.
- **Permanent Rule**: Use Onuronon 2D Cartoon Engine v2.0 (build_rig_scaffold.py + extract_cutout_layers.py --mode auto-components + onuronon_cinema2d.js / onuronon_cinema2d_remotion.mjs) for all future 2D cartoon animations so even micro-details (2-bone IK limbs, breathing, eye saccades/blinks, lip-sync visemes, 8fps line boil, cloth/flame/water turbulence, 35mm film grain, and 3-tier embers/rain/dust) animate deterministically.

### Lesson #011 — Strict Hand Chirality, Ball-Capped Straight Limbs, Biomechanical IK Clamping & 7-Point High-Res Audit (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: In the Engine v2.0 showcase, the painted right-arm sprite showed reversed left-hand palm/thumb chirality, had a pre-bent elbow + flat shoulder cut causing a visible double-elbow seam, and solve2BoneIK lacked rest-angle calibration and human ROM limits.
- **Root Cause**: Generic image prompt omitted camera-side dorsal/palmar hand chirality and rounded ball-joint caps; IK required manual rotation offsets; visual audit only checked small thumbnails instead of high-res anatomical inspection.
- **Permanent Rule**: 1) Always specify exact camera-side hand chirality & thumb placement in prompts; 2) Generate all rigged limb bones STRAIGHT with rounded ball-joint caps at both ends (never pre-bent or flat-cut); 3) Always use Engine v2.1 calibrated solve2BoneIK / createLimbChain with ANATOMY_LIMITS clamping; 4) NEVER deliver any final output without passing the Mandatory 7-Point High-Res (>=960px) Verification Audit checking human anatomy, joints, optics, math, framing, motion, and audio.

### Lesson #012 — Dual-Tier 2D Engine Selection (Lite v2.1 vs Heavy Natural v3.0) (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Treating every 2D shot with a single fixed engine weight either under-delivers natural outdoor physics or wastes RAM/render time on simple indoor dialogue.
- **Root Cause**: 2D scientific documentaries mix lightweight dialogue/portrait beats with heavy outdoor atmospheric scenes (wind trees, water waves, flocks, fireflies, rain, lightning, flowing cloaks).
- **Permanent Rule**: Always offer and confirm the user's engine tier choice at Gate 1/Gate 2: 'lite' (v2.1 fast cutout + DoF + SVG shaders), 'natural' (v3.0 adding onuronon_nature_fx.js procedural nature physics + onuronon_mesh_rig.js 2D organic mesh skinning), or 'hybrid' per-scene via episode_manifest.json + scripts/render_episode_batch.py for 5-10 min episodes.

### Lesson #013 — Cinema Multi-Camera Director Coverage (SHOT_PRESETS, Crane, Orbit, Whip-Pan, Angle Cuts) (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Manually animating a single static medium camera angle wastes the dramatic impact of multi-plane 2D scenes and lacks real cinema coverage (distant/wide, medium, close-up, ECU, low/high angle, Dutch tilt, whip-pans).
- **Root Cause**: Engine v3.0 lacked named cinema framing presets, 2.5D pitch/yaw clamping, and one-line multi-camera switcher methods.
- **Permanent Rule**: Use Engine v3.1 Cinema Multi-Camera Director Rig naturally on every 2D sequence: register cameras via stage.defineCameras() with SHOT_PRESETS (EXTREME_WIDE, WIDE_ESTABLISHING, MEDIUM_STORY, MEDIUM_CLOSE, CLOSE_UP, EXTREME_CLOSE_UP, LOW_ANGLE_HERO, HIGH_ANGLE_OVERVIEW, DUTCH_TENSION), drive cuts/moves with stage.cutTo/moveTo/craneMove/orbitParallax/whipPan, tag reverse-angle layers with data-cam-angle, and apply >=24% overscan (inset:-24%;width:148%;height:148%) on background planes whenever using wide-angle, pitch, or yaw moves.

### Lesson #014 — After-Effects Motion Graphics & Interactive UI/UX Engine Layered Inside Multi-Camera 3D Stage (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Hand-coding raw HTML/SVG for charts, text animations, object callouts, and UI demos produced inconsistent polish compared to After Effects documentaries.
- **Root Cause**: No standardized Motion Graphics & UI/UX engine library existed alongside the 2D Cartoon Cinema Engine.
- **Permanent Rule**: Always use assets/onuronon_mograph.js + onuronon_mograph.css (scaffolded via --tier mograph or --with-mograph) layered inside OnurononCinema2D.createCinemaStage so depth-sandwiched charts behind foreground cutouts, brush-stroke stat slams, 3D-tilted line charts, flowcharts, elbow callouts, comparison arcs, split panels, and interactive UI/UX windows (cursor moves, click ripples, typing, scrolling, toasts) inherit real 24-135mm optical camera movement, DoF bokeh, and 35mm film grain.

### Lesson #015 — Motion Graphics Restraint: Zero Shake, Smooth Rectilinear Camera, Sharp Readable Data & Calm Reading Pacing (2026-12-19)
- **Category**: `pacing-editing`
- **Mistake / Symptom**: Motion graphics showcase used thunderstorm impactShake, jittery handheld float, simultaneous CSS 3D card tilt + rotating camera yaw/pitch, out-of-focus data bars, and rushed 2.5s beat durations that were too fast to read.
- **Root Cause**: Over-applying dramatic 2D cartoon action effects (shake, shallow bokeh, yaw sweeps, 2.5s cuts) onto clean informational motion graphics and UI/UX scenes.
- **Permanent Rule**: NEVER apply an effect just because the engine supports it. For Motion Graphics & UI/UX: (1) Zero impactShake and handheld:0 motorized slider smoothness; (2) Keep camera rectilinear (camPitch:0, camYaw:0, camRot:0) when framing flat UI/charts, using smooth camX/camY/camZ tracks only; (3) Keep ALL readable text, charts, bar values, and active UI at 0px razor-sharp focus (only blur purely decorative distant grids/particles); (4) Give information-dense charts/UI/breakdowns 4.5-6.5s (synced to voiceover) with 1.5-2.0s clean reading holds after reveals.

### Lesson #016 — Dual Natural Transition Architecture (Single-Page Infinite Canvas Glides + Cross-Engine Smooth Transitions) (2026-12-19)
- **Category**: `pacing-editing`
- **Mistake / Symptom**: Hard-cutting abruptly between consecutive motion graphics scenes broke visual flow and felt sudden rather than natural.
- **Root Cause**: Motion graphics beats used instant display toggles instead of a continuous single-page camera glide or smooth transitions.
- **Permanent Rule**: Keep two natural transition systems: (1) WITHIN Motion Graphics & UI/UX, default to Single-Page Infinite Canvas glides (MG.createInfiniteWorld + world.glideTo left/right/up/down/zoom-in/zoom-out with subtle liftScale) so all beats feel like one cohesive Google/Apple/After-Effects presentation world; (2) BETWEEN different engines (Motion Graphics <-> 2D Cartoon <-> Manim <-> Documentary), use smooth scene-change transitions (MG.transitionScene crossfade/dip-dark/slide/zoom or FFmpeg xfade in scripts/render_episode_batch.py).

### Lesson #017 — Full On-Demand Dynamic Toolkit: Keep All Camera/Shake Effects Active + Independent Per-Element Enter/Exit Choreography (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Relying only on full-page glides or hard-disabling camera/shake dynamics limits visual variety in After-Effects-style motion graphics.
- **Root Cause**: Different story beats need either independent per-element enter/exit choreography on a steady frame, full-page infinite-canvas glides, or dynamic 3D camera/subtle shake accents when contextually earned.
- **Permanent Rule**: Keep ALL camera & motion effects active on demand (subtle/dramatic impactShake, organic handheld float, 3D camPitch/camYaw/camRot, SHOT_PRESETS, rackFocus, dollyZoom, whipPan) and deploy them whenever relevant without forcing them. Combine all 3 choreography modes freely: (1) Per-Element Independent Enter/Exit (MG.enterElement, MG.exitElement, MG.choreographStage across 13 styles: fade, slide-*, mask-*, pop-scale, zoom-drop, blur-focus, flip-3d, iris-circle); (2) Single-Page Infinite Canvas glides (MG.createInfiniteWorld); (3) Smooth Cross-Engine transitions (MG.transitionScene + FFmpeg xfade).

### Lesson #018 — Apple Liquid Glass UI & True Continuous One-Take Carry (morphContainer, zoomThrough, irisStage, onetake skill) (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Relying only on full-page slides or discrete beat replacements can still feel like a slideshow when continuous object transformation or modern refractive glass UI is needed.
- **Root Cause**: The engine lacked translucent Fresnel Liquid Glass UI primitives and true One-Take physical carry transitions (container morphing, zoom-through card dives, and point-origin iris blooms) pioneered in feitangyuan/onetake.
- **Permanent Rule**: Select the motion style based on scene demand: (1) Use Apple iOS Liquid Glass (.mg-liquid-glass, createLiquidGlassCard, createLiquidGlassDock, animateLiquidSheen) over luminous orbs for sleek tech/space/AI UI; (2) Use True One-Take Carry (MG.createOneTakeCamera, MG.morphContainer, zoomThrough, irisStage — or standalone .agents/skills/onetake/ with lib/motion.js for 10-30s shutter-blurred promos) whenever every beat should physically grow out of the last with zero slideshow cuts; (3) Combine freely with Per-Element Choreography, Infinite Canvas Glides, 2D Cartoon v3.1, /cinematic-film, and LaTeX Manim CE.

### Lesson #019 — MoGraph v2.1 Commercial-Safe Robustness Suite (Log Scale-Dive, Carrier Halo/Dot, Physical Collisions, Thermal/Interference Reveals & Motion Oracle) (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Linear CSS scaling drifted during deep multi-order zooms, flat opacity fades under-delivered on archival reveals, and motion rhythm/carry lacked an automated pre-delivery quantitative oracle.
- **Root Cause**: Deep zoom scales require logarithmic zoom interpolation + screen-space anchor pinning, and human still inspection alone does not measure stillness %, burst contrast, or hard-cut continuity across all frames.
- **Permanent Rule**: Use MoGraph v2.1 commercial-safe APIs when scenes demand deep scale continuity or high-craft reveals: MG.createLogScaleCamera/logDiveTo (1x->300x exponential zoom + data-zoom-min/max LOD + adaptive velocity blur), MG.createCarrierHalo/createCarrierDot (single focus thread), MG.triggerCollisionBeat (cause-and-effect spring recoil + ripples), MG.animateThermalReveal/animateInterferenceRegister (material-ordered archival reveals), and ALWAYS run scripts/audit_motion_quality.py during Gate 3 QA.

### Lesson #020 — Hyperbolic Zoom-Pan Lock, Zero-Overlap Material Reveals, Native-Res Morph & Mid-Transition QA Strips (2026-12-19)
- **Category**: `2d-animation`
- **Mistake / Symptom**: MoGraph v2.1 log-scale showcase whipped the target off-screen during dive/pullback, snapped abruptly via double-exponential easing, showed frozen overlapping double-text before animateInterferenceRegister startTime, clipped macro title into top HUD, and only audited holding stills.
- **Root Cause**: Linear world-x interpolation with exponential zoom pushes targets off-screen at mid-dive; expo.inOut over logZoom creates a double-exponential snap; GSAP fromTo immediateRender showed interference clones before startTime; nesting scale(1/N) inside overflow:hidden upscaled low-res bitmaps; and inspecting only static holding frames hid transition defects.
- **Permanent Rule**: In createLogScaleCamera v2.2 & evaluateLogScaleDive, ALWAYS use stateless evaluateAt(t) with screen-space hyperbolic zoom-pan (x(u)=x1-(x1-x0)*(1-u)*(z0/z) zooming in, reverse zooming out) and gentle power2.inOut easing; hide animateInterferenceRegister/animateThermalReveal elements at t=0 with immediateRender:false and restrict interference lock to <=14px single-line headlines; build zoomed morph shells at native 1:1 pixels inside a scale(1/N) anchor using .mg-liquid-glass-micro; fade macro headers out by zoom 1.14x before touching HUDs; and ALWAYS visually audit dense 4fps mid-transition contact strips in Gate 3 QA.

### Lesson #021 — Onuronon Manim Dynamic Engine v1.0: SafeZones, Asymptote Bisection, Smart Labels, Sync Glow & Fast DecimalNumber (2026-12-19)
- **Category**: `manim-precision`
- **Mistake / Symptom**: Raw Manim CE scenes lacked automated cutoff/overlap guards, could place axis labels right over end tick numbers (e.g. x5), drew glow layers sequentially before the bright core, and slowed 20x when compiling MathTex per frame inside always_redraw.
- **Root Cause**: Manim CE has no built-in collision/bounds oracle; tick loops starting at x0 put non-integer ticks at arrowheads; Create(VGroup) animates submobjects serially; and MathTex inside always_redraw invokes MiKTeX every frame.
- **Permanent Rule**: Always subclass OnurononMathScene from assets/onuronon_manim.py: place content via SafeZones+place_in_zone, use make_clean_axes (integer-snapped ticks skipping 0 and tip-adjacent end ticks), plot functions via safe_plot + draw_glow_curve (lag_ratio=0.0 simultaneous core+glow), position moving labels with smart_curve_label + halo_label, use live_readout_badge (DecimalNumber + static MathTex) for live numbers, pan across spatial boards via pan_to_board/focus_on, and assert cutoffs=0 & overlaps=0 with audit_checkpoint.

### Lesson #022 — Manim v1.1 Complex SVG Rigging, Exact No-Slip Rolling, Meshing Gears & Articulated VectorHumanRig (2026-12-19)
- **Category**: `manim-precision`
- **Mistake / Symptom**: Raw Manim SVGMobject centers each imported SVG fragment independently (destroying relative part offsets), making it error-prone to spin wheels of an external SVG car or articulate limbs without wobble or slip.
- **Root Cause**: SVGMobject(should_center=True) normalizes each group to its own bounding box instead of the parent SVG viewBox.
- **Permanent Rule**: Always load multi-part external SVGs via OM.load_svg_rig (which prepends a full-viewBox transparent calibration rect per <g id> layer, scales uniformly, then pops the calibration rect so every part keeps exact relative alignment and true pivot center/radius). Use OM.attach_no_slip_rolling (delta_theta = -dx/R) for cars/tyres/disks/trains, OM.place_meshing_gear + link_meshing_gears for interlocking gears, and OM.VectorHumanRig for articulated vector humans.

### Lesson #023 — Zero-Wobble Analytical Axle & Gear Pivots (Never Rotate Around Live Bounding-Box get_center()) (2026-12-19)
- **Category**: `manim-precision`
- **Mistake / Symptom**: Rolling car tyres exhibited slight uneven vibration while rolling across a flat road.
- **Root Cause**: Two root causes: (1) bob_amp shifted the entire car VGroup including the tyres vertically off the road instead of only sprung body parts, and (2) calling w.rotate(..., about_point=w.get_center()) per frame rotated around the shifting AABB center of an asymmetric wheel (especially with a rim valve dot sticking out), introducing periodic eccentric wobble.
- **Permanent Rule**: In attach_no_slip_rolling and link_meshing_gears, ALWAYS capture exact analytical wheel axle centers and gear pivots once at setup (before attaching rim markers) and advance wheel axles purely analytically (axles[i] += RIGHT * dx). Rotate every wheel/gear strictly around its analytical pivot (0.00000000 drift), keep bob_amp=0.0 on flat roads, and apply any optional suspension bob strictly to sprung body parts (never tyres).

### Lesson #024 — Manim v1.2 Option A Expert Suite: 3D Cinema, FFT Epicycles, Ray Optics, Double-Slit, Eigenvectors & Fast Dry-Run Gate (2026-12-19)
- **Category**: `manim-precision`
- **Mistake / Symptom**: Before v1.2, Manim lacked ready-made 3D scientific surfaces with pinned 2D LaTeX HUDs, one-line Fourier/Optics/Wave/Eigenvector primitives, round-join TracedPath cusp protection, and a fast pre-render dry-run gate.
- **Root Cause**: Raw ThreeDScene tilts 2D text unless explicitly fixed in frame, default TracedPath uses Cairo miter joins that spike at 180-degree cycloid cusps, and skipping a dry-run wasted 1080p render minutes on layout mistakes.
- **Permanent Rule**: Use Onuronon3DScene (add_hud_title, add_hud_card, make_gravity_well_surface, make_em_wave_3d, plot_lorenz_3d) for 3D math without Blender; use safe_traced_path (LineJointType.ROUND) for all traced cusps; leverage make_fourier_epicycles, make_optics_lens_bench, make_double_slit_demo, and make_eigen_matrix_panel; and ALWAYS run scripts/audit_manim_scene.py --file <py> --scene <Class> to verify cutoffs=0 & overlaps=0 in ~10s before rendering 1080p.

### Lesson #025 — Never Wrap Digits Inside LaTeX \\mathbb{} + Manim 3D Mechanical Assembly & Render-Time Guidelines (2026-12-20)
- **Category**: `manim-typography`
- **Mistake / Symptom**: Writing \\mathbb{3D} rendered a garbled non-digit symbol from Computer Modern msbm because standard AMS \\mathbb only defines uppercase letters A-Z.
- **Root Cause**: AMS blackboard-bold font (msbm) maps ASCII digits to unrelated mathematical symbols rather than numerals.
- **Permanent Rule**: NEVER put digits (0-9) or punctuation inside \\mathbb{...} — write 3\\mathbb{D} or \\text{3D} instead. For 3D mechanical exploded views in Manim 3D, use add_fixed_orientation_mobjects for billboarded callout tags with >=2.4u spacing on shared Z rows, keep polygon resolution lean (8-12 x 16-22), and note that multi-part solid 3D Cairo scenes render at ~1.5-3.5s/frame (~6-9 min per 14s clip).

### Lesson #026 — Case B Zero-Friction Production Suite: srt_sync, Procedural SFX/-14 LUFS Mixer, Commercial-Safe Media Scout & Dual 16:9/9:16 (2026-12-20)
- **Category**: `audio`
- **Mistake / Symptom**: Manual timestamp typing, manual FFmpeg SFX/loudnorm commands, manual stock searching, and single-aspect-ratio exports slowed down end-to-end YouTube + Facebook episode production.
- **Root Cause**: Audio sync, procedural SFX synthesis, license-verified media downloading, and 9:16 Shorts reframing were not yet automated into single-command CLI scripts.
- **Permanent Rule**: For every Onuronon episode: (1) scout verified commercial-safe Wikimedia/NASA assets with scripts/scout_media.py (auto-writes credits.md), (2) lock Manim & HyperFrames beats to spoken words via scripts/srt_sync.py (beat_cues.json + beat_cues.js), (3) synthesize subtle procedural science SFX + sidechain-ducked ambient bed + safe two-step -14 LUFS mastering with scripts/mix_episode_audio.py, and (4) export both 16:9 YouTube masters and UI-safe 9:16 Shorts via render_episode_batch.py --export-shorts.

### Lesson #027 — Strict 16:9 Default + Rigorous Native 9:16 Full-Canvas Composition (Never Blur-Letterbox) (2026-12-20)
- **Category**: `layout-qc`
- **Mistake / Symptom**: Case B test auto-exported a 9:16 video by letterboxing 16:9 into the center with blurred top/bottom bars, leaving most of the 9:16 vertical canvas unused.
- **Root Cause**: Using an FFmpeg blur-bg pillarbox wrapper on a horizontal 16:9 render instead of composing scenes natively for 1080x1920 vertical layout and respecting exact social-media UI icon dead zones.
- **Permanent Rule**: ALWAYS default strictly to 16:9 (1920x1080) and NEVER start 9:16 generation without explicit user command or approval. When 9:16 IS requested, ALWAYS compose natively at 1080x1920 full-canvas using OM.configure_vertical_9_16() + SafeZones.TITLE_9_16/TOP_GRAPH_9_16/BOTTOM_EQ_9_16 (verified with social_ui_hits=0 in audit_frame_geometry) for Manim and .mg-vertical-stage (.mg-v-header/.mg-v-hero-zone/.mg-v-lower-zone) for MoGraph, keeping Top 12%, Bottom 22%, and Right-Edge Like/Comment/Share columns strictly free of text/cards while full-bleed backgrounds fill 100% of the screen.

### Lesson #028 — Bilingual English + Bengali Typography, HarfBuzz Shaping & Kinetic Caption Engine v1.0 (2026-12-20)
- **Category**: `manim-typography`
- **Mistake / Symptom**: Typography previously relied on generic system fonts with no Bengali (বাংলা) font pairing, ASCII-only word parsing in srt_sync.py stripped Bengali words, and naive character-splitting or FFmpeg drawtext breaks Bengali conjuncts (যুক্তাক্ষর), cracks matra bars (মাত্রা), and clips diacritic vowel marks.
- **Root Cause**: Bengali uses complex Indic OpenType shaping (HarfBuzz) where conjunct clusters, matra continuity, and vertical diacritics (ি, ী, ু, ূ, ৃ, ঁ) break under per-character animation, positive letter-spacing, or ASCII regex stripping.
- **Permanent Rule**: Always use the bundled offline OFL fonts in assets/fonts/ (English: Space Grotesk, Playfair Display, Inter, JetBrains Mono; Bengali: Hind Siliguri, Noto Serif Bengali) with assets/onuronon_typography.css/.js (window.OnurononTypography). Never split Bengali per-character or apply positive letter-spacing (.ot-bn forces letter-spacing: 0 and generous mask padding); use word/line animations and toBengaliDigits for Bengali stats. For standalone MP4 captions (Manim/Cartoon/stitched), always burn via scripts/render_captions.py (Playwright HarfBuzz PNG overlay with auto Chrome/Edge fallback) in doc-pill, kinetic-pop, or editorial-bar mode; in Manim, render Bengali via OM.make_bengali_tex (XeLaTeX + fontspec).

### Lesson #029 — Animated Historical Maps (Catmull-Rom Routes + Zero Pre-Reveal) & Scouted Video B-Roll Preview Gate (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Multi-waypoint map routes built from independent quadratic segments had sharp angular corners at intermediate stops, un-triggered SVG round linecaps and area pulses peeked out before their startTime, and one scouted NASA promo clip carried burned-in broadcast trailer text.
- **Root Cause**: Piecewise quadratic curves lack C1 tangent continuity at shared waypoints, SVG stroke-linecap='round' still draws a 1-dot cap when dashoffset equals dasharray, GSAP fromTo renders initial opacity at t=0 unless immediateRender:false is set, and NASA video search can return trailers alongside clean telescope footage.
- **Permanent Rule**: Always use OnurononMaps (assets/onuronon_maps.js + offline Public Domain assets/geo/world_110m.js) with Catmull-Rom smooth splines for 3+ waypoints, keep route/pulse opacity strictly 0 until u>0.002 with immediateRender:false, project bilingual pins in screen-space so typography stays razor-sharp at any zoom, and ALWAYS visually inspect a midpoint frame of every video downloaded by scout_media.py --kind video --normalize-video before embedding it in a composition.

### Lesson #030 — Natural Earth 50m High-Detail Map Boundaries, Highlight CSS Specificity & moveToBounds Zero-Clipping (2026-12-20)
- **Category**: `layout-qc`
- **Mistake / Symptom**: In the initial map showcase, Brazil's southern boundary clipped off the bottom edge, Brazil rendered gold instead of cyan, and small islands like Principe (STP) were missing polygons and unhighlighted.
- **Root Cause**: Natural Earth 110m (177 polygons) omits small islands and simplifies coastlines at >2x zoom; SVG fill/stroke presentation attributes had lower CSS specificity than .omap-country-hl class rules; and manual lon/lat framing clipped highlighted country edges.
- **Permanent Rule**: Always bundle and load Natural Earth 50m (assets/geo/world_50m.js, 242 countries/islands, fill-rule:evenodd) in OnurononMaps. Set custom per-country highlight fill/stroke via inline element.style (never SVG attributes), enable automatic islandHalo rings for tiny territories (<20px bounds), and frame highlighted regions using map.moveToBounds(tl, lonLatList, ..., {padLeft, padRight, padTop, padBottom}) so no highlighted country boundary is ever clipped by screen edges, captions, or PiP overlays.

### Lesson #031 — After-Effects 3D Map Camera Rig (viewBox Continuous Vector Zoom, Parabolic flyTo & Geometric Dashed Sub-Paths) (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Flat ~2x map camera never zoomed in closely on small islands (Principe), CSS scale(12.8) caused Chromium GPU bitmap upscaling blur at high zoom, non-scaling-stroke + stroke-dasharray sliced animated routes under viewBox zoom, SVG masks failed under dynamic viewBox, and eclipse totality waypoints had inaccurate start/end coordinates.
- **Root Cause**: CSS transform scale() upscales a 1x-rasterized SVG texture; SVG2 non-scaling-stroke evaluates dasharray in screen pixels instead of user-space getTotalLength(); dynamic viewBox invalidates SVG mask bounds; and chained GSAP onUpdate camera tweens are unsafe for parallel random-seek workers.
- **Permanent Rule**: Always drive OnurononMaps v2.0 cameras via the stateless After-Effects Keyframe Rig (addCameraKeyframe / flyTo with Van-Wijk parabolic arcZoom / holdDrift / flyToBounds / bindCameraClock), zooming in closely (5x-14x with 20-30 deg 3D pitch) whenever highlighting small cities or islands. Drive zoom via native SVG viewBox (Continuous Vector Rasterization) + 1:1 CSS rotateX/rotateZ with analytical 3D->2D pin projection; scale route stroke-width and dasharray inversely by cam.z in SVG user-space (no non-scaling-stroke on animated routes); grow dashed routes via exact geometric sub-path truncation (zero SVG mask); and always verify true historical/geographic start & end coordinates.

### Lesson #032 — Manim Engine v1.3 Deduplicated Merge (AI/Transformers, 3D Bloch Sphere, Spring-Mass, Complex Phasor & 3b1b Grammar) (2026-12-20)
- **Category**: `manim-precision`
- **Mistake / Symptom**: Initial port of make_softmax_bars rebuilt MathTex inside always_redraw causing slow renders, and 3D Bloch sphere basis ket labels placed at radius+0.42 sat on top of 3D axis arrow tips.
- **Root Cause**: Dynamic MathTex inside always_redraw recompiles LaTeX on every frame (20x slower than DecimalNumber), and ThreeDAxes spanning 1.35*radius extend slightly beyond radius+0.42.
- **Permanent Rule**: Always use Onuronon Manim Engine v1.3 (assets/onuronon_manim.py) for AI/Deep Learning (make_neural_network, animate_forward_pass, make_attention_diagram, animate_context_flow, DecimalNumber-based make_softmax_bars, make_numeric_embedding, make_weight_matrix, RandomizeMatrixEntries), Quantum 3D (make_bloch_sphere_3d with basis ket labels placed outside 1.48*radius to clear 3D axis tips), exact analytical SpringMassRig, and coupled Complex Exponential Phasor (make_rotating_phasor_panel). Follow 3b1b pedagogical patterns (progressive disclosure, TransformMatchingTex over FadeOut/FadeIn, fast-fast-SLOW pacing) documented in references/manim-standards.md.

### Lesson #033 — Full-Episode Production Polish (Multi-Word Tokenize, Rain Z-Isolation, Exact Probed xfade Offsets & Subtle Audio Restraint) (2026-12-20)
- **Category**: `pipeline`
- **Mistake / Symptom**: In the Marie Curie episode audit, `animateMaskReveal` rendered raw `*` / `~` on multi-word highlighted phrases (`*Marie Curie*`), an outdoor rain canvas bled over a subsequent indoor ECU shot without explicit `z-index`/`isolation`, SVG gauge arcs clipped at `y=0` when `viewBox` had zero top margin, and overly loud ambient/SFX beds risk distracting from voiceover.
- **Root Cause**: `parseToken` split on whitespace before parsing `*...*` / `~...~` markers; stacked `<canvas>` overlays require `isolation: isolate` + per-shot `z-index` layering and hiding previous outdoor shots once cut; SVG thick-stroke arcs need negative top `viewBox` headroom (`y=-35`); and raw voiceover LUFS must be measured before setting ambient/SFX gain.
- **Permanent Rule**: Always use the upgraded `tokenizePhrase()` in `assets/onuronon_typography.js` (supports multi-word `*gold phrase*`, `~cyan phrase~`, `!coral phrase!` + trailing punctuation). Give every multi-shot 2D cartoon container `isolation: isolate` and monotonically increasing `z-index` per shot, hiding prior atmospheric canvases at cut time. Always compute FFmpeg `xfade` offsets from exact `ffprobe` durations of each rendered clip. Always keep ambient underscore subtle (`--ambient-db -26` or quieter, sidechain-ducked) and SFX gentle (`-24` to `-26 dB`) relative to voiceover so narration remains 100% dominant at `-14 LUFS / -1.5 dBTP`.

### Lesson #034 — Show-Don't-Type Visual Storytelling, High-Frequency 2.5–4.0s Dynamic Beats, AE 3D Multi-Layer Depth, One-Take Transitions & Audible Documentary Score (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Marie Curie v1 relied too heavily on kinetic typography cards instead of visual storytelling, parked on static maps for 13–26 seconds while narration advanced, placed archival photos flat on 2D backgrounds, used plain fade dissolves between clips instead of one-take camera transitions, and mixed the background score too quietly (`-26 dB` + `5.5:1` ducking) to be felt.
- **Root Cause**: Treating text headlines as primary visuals, assigning single maps/layouts to multi-sentence paragraphs, omitting true 3D Z-space rack-focus dioramas (`perspective` + camera-linked `blur()`), and over-attenuating the underscore.
- **Permanent Rule**:
  1. **Show, Don't Type**: Minimize kinetic text headlines to tiny 1–2s archival stamps/labels; tell historical stories primarily via **old-era 2D cartoon scenes** where the historical protagonist actively performs every narration beat, paired with natural physics (candlelight, snow, rain, steam, glow, sparks, breathing/living motion) and physical visual metaphors (e.g. mountains of ore compressing into a glowing crystal).
  2. **High-Frequency Dynamic Motion (Zero Parked Maps/Frames!)**: Change shots, camera angles, or visual beats every **2.5–4.5s** in lockstep with every spoken clause. Never linger on a map for >5–7s — swoop rapidly across the route with moving vehicles/particles, then dive seamlessly into the 2D cartoon scene at the destination. Keep continuous micro-drift/parallax/physics alive on every single frame.
  3. **After Effects 3D Multi-Layer Archival Dioramas**: Use `assets/onuronon_ae_diorama.css/.js` (`OnurononAE.createAE3DCamera`) with distinct `[data-z]` planes (`-420px`, `-160px`, `0px`, `+180px`), cast shadows, vintage dust motes, and analytical aperture rack-focus (`focusZ` / `aperture`).
  4. **One-Take Motivated Transitions**: Use `OnurononAE.oneTakeTransition` (`dolly-in`, `dolly-out`, `whip-left`, `whip-right`, `whip-up`) within acts and matched directional/zoom transitions (`zoomin`, `smoothleft`, `smoothright`, `smoothup`) across engine handoffs — avoid generic flat slideshow fades.
  5. **Warm Audible Evolving Documentary Score**: Use the upgraded multi-chord `synth_documentary_score` in `mix_episode_audio.py` at `--ambient-db -15.5` with gentle `ratio=2.8` sidechain ducking so the score is warmly felt throughout while narration stays crystal-clear at `-14 LUFS`.

### Lesson #035 — Authentic One-Take Discipline, Newton-Grade 2D Character Rigging, Accurate Masked Environment Physics, Calibrated 3D Archival Tables & Sparse Motivated SFX (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Marie Curie v2 overused whoosh SFX (31 cues), faked "one-take" transitions via blurry zoom-out/fade dissolves between unrelated scenes (looking like a slideshow), rendered flat still 2D character images without eye blinking / limb rigging / Newton-style foreground parallax, let indoor snow fall inside a closed attic room, and used basic empty-void 3D archival cards with uneven blur.
- **Root Cause**: Treating zoom-blur CSS transitions as one-takes instead of reserving one-take strictly for genuinely unified spatial worlds; omitting `onuronon_cinema2d.js` (`evaluateBlink`, `evaluateEyeSaccade`, `asymmetricBreath`, `updateMicroShaders`) and `onuronon_nature_fx.js` (ground-splash rain, clipped outdoor window weather); and over-triggering whooshes on every cut.
- **Permanent Rule**:
  1. **True One-Take Discipline (NEVER Fake Zoom-Blur Slideshows!)**: Apply true One-Take camera motion **ONLY inside genuinely unified continuous worlds** — (a) continuous Manim 2D→3D camera dives (e.g., zooming straight from a plotted data point into a 3D atomic nucleus with zero cut), (b) unified physical After-Effects 3D archival museum tables (`ae-museum-table` + spotlight + brass pins + smooth `smoothstep` optical DoF where ONE camera glides from document to portrait to artifact), and (c) continuous map flights. Between distinct eras/locations, use **clean motivated straight cuts (`AE.cinemaCut(..., "cut")`)** on vocal pauses and rare gentle dissolves (`0.45s`) only for major multi-year time jumps.
  2. **Newton-Grade 2D Character Rigging & Accurate Environment Physics**: Always combine `onuronon_cinema2d.js` + `onuronon_nature_fx.js` in character scenes: pixel-accurate skin-matched eye blinking (`C2D.evaluateBlink`), specular eye-glint saccades (`C2D.evaluateEyeSaccade`), 12fps asymmetric breathing/acting (`C2D.asymmetricBreath`, live ink/stirring/wheel motion), SVG micro-shaders (`c2d-flame-shimmer`, `c2d-water-ripple`), foreground out-of-focus depth framing (`data-z="+230"`), and physically accurate weather (mask snow/rain strictly OUTSIDE window panes when indoors; render ground puddle splashes when outdoors!).
  3. **Sparse, Motivated Sound Design**: Limit SFX to **6–10 genuinely motivated physical/story beats per 3-minute episode** (chalk stroke, atomic sub-impact, crystal reveal, brass dial tick). NEVER put whoosh SFX on every scene cut.

### Lesson #036 — True Multi-Layer Pure-Vector / SVG 2D Character & Environment Engine (`OnurononVector2D`) (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Marie Curie v1–v3 relied on AI-generated 3D-like painterly raster JPG scenes animated with overlays, rather than native multi-layer After-Effects-style pure 2D SVG/vector characters, props, and environments.
- **Root Cause**: No dedicated pure-vector multi-part SVG character & environment builder was registered as the default 2D cartoon workflow alongside raster cutout rigging.
- **Permanent Rule**: For future 2D cartoon scenes where the user wants authentic After-Effects multi-layer 2D vector animation (NOT AI-painted 3D-looking raster stills), use **`assets/onuronon_vector2d.js` (`window.OnurononVector2D`)** paired with `onuronon_cinema2d.js` + `onuronon_ae_diorama.js`:
  - Build multi-plane SVG worlds (`V2D.createVectorEnvironmentStage`: separate `data-z="-320"` sky, `data-z="-140"` architectural wall with real transparent window cutouts for accurate exterior weather, `data-z="0"` hero character/prop SVG layer, `data-z="+165"` foreground bokeh props).
  - Build hierarchical multi-part vector characters (`V2D.buildVectorCharacter` v2.0 — **Kurzgesagt / Cosmos Cel-Shaded Standard**) with 3-stop directional cel gradients, tinted deep-chroma contours (never flat solid clipart fills!), dual-tone warm-vs-cool rim lighting (`rimBackColor` + dynamic `rimKeyColor`/`rimIntensity`), rosy cheek warmth, iris rings + dual specular catchlights, independent `<g>` bones (torso, head, hair bun, eyes, pupils, eyelids, brows, mouth visemes, 2-bone IK front/back arms, hands), and world-space prop lock (`propWorldDeg` — cancels out arm bone angles so pouring flasks/quills always point precisely at their target!).
  - Combine with commercial-safe SVG vector props sourced via `scripts/scout_media.py --kind svg` or custom cel-shaded procedural SVGs so every character and environment scales cleanly at infinite vector resolution with full multi-layer After-Effects 3D camera parallax & rack-focus.

### Lesson #037 — Exact Historical Portrait Likeness Inside Pure-Vector Rigs via `vtracer` Graphic-Novel SVG Vectorization (`OnurononVector2D` v3.1) (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Pure hand-coded SVG bezier faces (even sculpted ones) look like stylized Flash-era cartoons and cannot match the realistic Cosmos graphic-novel facial likenesses of historical figures (like Marie Curie or Isaac Newton) from our illustrated episodes.
- **Root Cause**: Hand-authored SVG primitives lack the nuanced ink crosshatching, cheekbone shading, and portrait anatomy of dedicated cel-shaded graphic-novel character illustrations.
- **Permanent Rule**: Whenever an episode calls for a **recognizable historical scientist** (Isaac Newton, Marie Curie, Albert Einstein, Nikola Tesla, etc.) inside an After-Effects multi-layer vector world:
  1. Generate or extract clean cel-shaded graphic-novel character parts (`head`, `torso`, `upper_arm`, `forearm_hand`) on transparent alpha or solid `#00FF00` chroma green.
  2. Convert each part into **true infinitely scalable multi-path `<svg>` vectors** using **`scripts/vectorize_character_parts.py`** (powered by `vtracer` spline color clustering + `--bundle-js` zero-CORS export).
  3. Mount the vectorized parts directly onto our hierarchical 2-bone IK skeleton using **`OnurononVector2D.attachVectorPortraitHead(rig, part, { blinkEyes })`** (which adds live 12fps skin-matched vector eyelids directly in portrait coordinate space) and **`OnurononVector2D.attachVectorBodyParts(rig, { torso, upperArm, forearm }, { shoulder })`**.
  4. Always compute world-space prop emitters (pouring liquid streams, orbital rings, prism beams) dynamically via SVG **`getCTM()`** (`rootCtm.inverse().multiply(boneCtm)`) so pouring spouts and hand props align with pixel-perfect accuracy on every frame, AND always pass `, 0` as the GSAP timeline position parameter on master `clock` tweens!

### Lesson #038 — Mandatory Hand Chirality (Left vs. Right Hand) & Single-Neck Collar Audit (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Mounting a palm-facing-camera sprite (anatomically a **LEFT hand** when extending right) onto a right-facing character's **near (RIGHT) shoulder** produced a backward twisted wrist/grip, and mounting a portrait head with its own neck onto a torso that also had a neck stub created a double-neck artifact.
- **Root Cause**: Reusing an AI-generated forearm sprite without verifying anatomical chirality (which side of the hand faces the camera for a near-side right arm vs. far-side left arm) and not inspecting a 2× zoomed crop of the hand & collar joint.
- **Permanent Rule**:
  1. **Strict Hand Chirality Check (MANDATORY before final delivery)**:
     - On a **right-facing character (`facing: +1`)**, the near camera-facing arm is the **RIGHT ARM**. When holding an object (compass, prism, flask, quill) in front of the chest, a real **right hand** viewed from the right side MUST show its **radial/dorsal side (thumb on the near/camera-facing rim, curled fingers supporting the underside and far side)** — NEVER an open palm facing the camera with fingers in front (which is a left hand!).
     - Use **`OnurononVector2D.attachGraphicNovelRightCompassArm(rig)`** (or equivalent anatomically verified right/left SVG hand modules) rather than unverified AI hand sprites whose chirality can flip.
  2. **Single-Neck Collar Rule**: Before vectorizing a torso part that will receive a separate `head` bone (`attachVectorPortraitHead`), always erase any exposed torso neck pixels above the shirt collar rim so ONLY the head bone's single continuous neck enters the collar.
  3. **Zoomed Close-Up QA Crop**: For every character rig test or hero character shot, extract and inspect a **2× zoomed close-up crop** centered on the character's head, collar, shoulder, elbow, and hand grip (`ffmpeg -vf "crop=920:720:..."`) in addition to the full 1080p frame.

### Lesson #039 — Loomis Parametric Human Proportion Canon (`H`-Driven Rigging) & Style Cohesion (`OnurononVector2D` v4.0) (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Manually guessing pixel sizes for mounted portrait heads, torsos, and limbs produced a bobblehead effect on Marie Curie (graphic-novel head on a narrow `0.72H` stylized cylinder torso with fingerless blob hands) and undersized hands/narrow shoulders on Isaac Newton.
- **Root Cause**: Independent ad-hoc pixel dimensions for head, torso, arms, and hands — plus mixing realistic graphic-novel portrait heads with stylized cartoon torsos and mittens.
- **Permanent Rule**:
  1. **Single Master Unit `H` (Loomis / Vitruvian Canon)**: ALWAYS initialize every human character rig from ONE cranial head-height unit via `const m = V2D.computeAnatomyMetrics(H, "realistic_male" | "realistic_female"); V2D.auditProportions(m);`:
     - Realistic male (`Newton`, `Einstein`, `Tesla`): `shoulderWidth34 = 2.02H`, `upperArmLen = 1.38H`, `forearmLen = 1.18H`, `handLen = 0.78H` (matches chin-to-hairline face length!).
     - Realistic female (`Marie Curie`, `Franklin`): `shoulderWidth34 = 1.68H`, `upperArmLen = 1.32H`, `forearmLen = 1.12H`, `handLen = 0.74H`.
  2. **Cranial-Box Calibration (`skullHeightFrac`)**: When mounting vectorized portrait heads with big hair/buns, pass `{ headHeight: m.H, skullHeightFrac: 0.72–0.80 }` to `attachVectorPortraitHead` so the actual skull (not the hair bounding box) locks to `1.00 * H`.
  3. **Zero Style Clash**: NEVER bolt a detailed graphic-novel portrait head onto a flat cartoon cylinder torso or fingerless mitten hand! Always pair graphic-novel portrait heads with matching inked, H-scaled graphic-novel torsos (`attachGraphicNovelVictorianTorso` or unified vectorized torso) and articulated multi-finger hands (`attachGraphicNovelRightFlaskArm`, `attachGraphicNovelRightCompassArm`).
  4. **Unified Full-Body Vectorization Option**: For brand-new hero characters when image generation is used, generate ONE unified waist-up or full-body character turnaround first so proportions are naturally locked by the illustrator, then segment & `vtracer`-vectorize its parts from that single unified artwork.

### Lesson #040 — Uniform Same-Sheet Scale & Flush Armhole/Cuff Seating (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Multiplying an already-proportioned vectorized torso sprite (`newton_torso`) by an independent extra factor (`shoulderWidth34 * 1.18`) inflated the torso 60% larger than its companion `newton_head` from the same sheet (making Newton look giant-bodied with a hunchback shoulder bulge behind the sleeve) and left a visible step where the hand met the sleeve cuff.
- **Root Cause**: Scaling companion parts from the same character sheet with different scale factors instead of locking them to one uniform scale `s`, plus rendering the linen shirt cuff *behind* the hand instead of wrapping *over* the tapered wrist entrance.
- **Permanent Rule**:
  1. **Uniform Same-Sheet Scale**: Whenever `head` and `torso` come from the same character sprite sheet, ALWAYS multiply both by the **exact same uniform scale factor `s`** (`targetWidth = part.w * s`) so the artist's original head-to-collar-to-torso ratio stays 100% intact.
  2. **Flush Armhole & Collar Socket Coordinates**: Compute shoulder & collar pivot positions directly from the torso sprite's own normalized armhole `(u, v)` and collar `(u, v)` coordinates so the sleeve cap sits flush inside the armhole with zero hump above the collarbone.
  3. **Cuff-Over-Wrist Layering**: Always render the shirt/linen cuff in an overlay `<g>` *on top of* the tapered wrist (`frontHand` starts at `y = -4` inside the cuff) so every hand emerges naturally out of the sleeve with zero blocky joint step.

### Lesson #041 — Studio Vector Animation Engine v5.0: Full-Body 2-Leg Walk IK, 8-Pose Dual Hands, Scrub-Safe Springs, Whisper Portrait Lip-Sync, 90° Side-Turns & Permanent Character Bible (2026-12-20)
- **Category**: `2d-animation`
- **Upgrade Summary**: Upgraded the pure-vector/hybrid graphic-novel character system into a complete 3-file studio architecture (`assets/onuronon_vector2d.js` + `assets/onuronon_vector_hands.js` + `assets/onuronon_vector_v5.js` + `assets/characters/character_bible.js`):
  1. **8-Pose Chirality-Locked Left & Right Hand Library (`OnurononVectorHands`)**: `open_explain`, `point_board`, `quill_write`, `flask_grip`, `compass_cradle`, `book_hold`, `desk_rest`, `fist_resolve` — swappable mid-shot (`setRightPose`, `setLeftPose`) with cuff-over-wrist layering on both arms.
  2. **Full-Body 2-Leg Analytical IK (`attachFullBodyLegs`, `solve2BoneLegIK`, `evaluateFullBodyGait`)**: Forward-bending knees, strict `groundY` boot contact lock, heel-to-toe ankle pitch, upright `0.978*(L1+L2)` pelvis height, tailored curved frock-coat/skirt tails, and automatic `backUpperArm` pelvis sync so far-side arms track the moving hip cleanly.
  3. **Deterministic Scrub-Safe Spring-Damper Physics (`evaluateSpringLag`, `springStep`)**: Exact analytical impulse-response convolution so hair locks, coat tails, and hanging lanterns have realistic overshoot/settle across parallel out-of-order HyperFrames workers.
  4. **Whisper-Synced Portrait Lip-Sync & Micro-Expressions (`attachPortraitExpressions`, `whisperWordToViseme`)**: Skin-matched speaking mouth visemes (transparent on silence/closed `"M"` so the artist's closed lips stay untouched) + subtle eyebrow mood shifts (`neutral`, `focused`, `curious`, `surprised`, `somber`).
  5. **Cohesive 3/4 ↔ 90° Side-Profile Turn (`buildSideProfileLayer`)**: Never downgrade a vectorized graphic-novel head to a flat procedural side head during a turn! Keep the high-detail vectorized portrait head with 2.5D perspective foreshortening + smooth cross-transition into a palette-matched narrow side-profile torso (`1.04H` depth) and centered side shoulder pivot.
  6. **Permanent Character Bible (`assets/characters/character_bible.js` + `scripts/build_character_bible.py`)**: One-line `V2D.spawnCharacter(svg, "isaac_newton" | "marie_curie", { mode, viewAngle, rightPose, leftPose })` with pre-calibrated eye, mouth, collar, and shoulder anchors.

### Lesson #042 — Global Character-Agnostic 2.5D Engine v6.0: Richard Williams Walk IK, Consistent-Volume Cylindrical Yaw Turns, 15-DOF Articulated 5-Finger Hands, Cinema Optics & Real Audio-Synced Jaw-Drop Lip-Sync (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: v5.0 was tuned around static Newton cutouts, had over-bent crouched knees during walking, switched between a wide 3/4 torso and a skinny side torso while leaving the head nearly frozen ("fatty-to-slim" inconsistency), used fused blob finger paths instead of articulated phalanges, had basic perspective-only camera blur, and tested lip-sync with music-only audio (no spoken voice!).
- **Permanent Rule**:
  1. **Global Character-Agnostic Rig (`assets/onuronon_global_character.js`)**: Build ANY historical or modern character from a declarative DNA descriptor (`gender`, `hairStyle`, `facialHair`, `glasses`, `outfit`, `noseProfile`, `palette`, `H`) — NEVER hardcode animation math to one character!
  2. **Consistent-Volume 2.5D Cylindrical Turns (`yaw: -1..+1`)**: NEVER fake a side turn by swapping a wide torso for a skinny torso underneath a frozen portrait! Project ONE unified torso and head continuously around the 3D cylinder (`chestWidth` transitions naturally from frontal shoulder width to anatomical ribcage depth while collar, lapels, buttons, eyes, nose, ears, hair, and shoulders rotate together). Only turn static illustrated/vectorized portraits when matched multi-angle turnaround art exists.
  3. **Richard Williams Biomechanical Walk Cycle (`solveNaturalWalk`)**: Keep pelvis tall (`0.948–0.988 * (L1+L2)` — lowest at Down `45°`, highest at Up `135°`), extend stance knees cleanly to `168°–177°` at Contact & Passing with only `16°–20°` shock-absorption flex at Down, keep swing foot clearance low and natural (`0.165H`), and swing relaxed arms naturally beside the torso.
  4. **15-DOF Articulated 5-Finger Skeletal Hands (`assets/onuronon_vector_hands.js` v6.0)**: Rig every hand with individual MCP → PIP → DIP phalanx `<g>` bones obeying anatomical finger lengths and animate smoothly between poses via `blendPoses(poseA, poseB, u)`.
  5. **Real Cinema Lenses & Optical CoC DoF (`assets/onuronon_ae_diorama.js` v2.0)**: Use `cam.setLensShot(tl, "wide_24mm" | "doc_35mm" | "medium_50mm" | "closeup_85mm" | "ecu_135mm")`, `cam.rackFocus(tl, toFocusZ)`, and `cam.dollyZoom(...)` with true focal-length perspective + f-stop Circle-of-Confusion blur (keeping `zoom >= 1.04` on wide lenses to avoid black frame edges!).
  6. **Mandatory Real Audio + Jaw-Drop Lip-Sync**: NEVER test or ship lip-sync without real spoken audio + Whisper word-level alignment (`words.json`), and always couple lip visemes with physical lower-jaw/chin drop (`jawDrop`) + visible upper teeth on open vowels.

### Lesson #043 — Strict Painter's Z-Order, 2-Pass Seamless Articulated Fingers, Neck-Wrapped Collars, 2.5D Glasses & Real-Photo CV-to-5-Angle Turnaround Pipeline (v7.0) (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: In v6.0, placing `legsFront` (and a separate front coat flap) after `bodyRoot` caused the near arm/hand to clip behind the legs and coat; stroking each finger phalanx individually produced black cut lines across knuckles; anchoring shirt collars to `chestCenterX` instead of `neckCx` detached the collar from the neck; and round glasses stayed circular at `yaw = 90°` without a side temple arm.
- **Permanent Rule**:
  1. **Strict Impossible-to-Break Z-Order Tree (`onuronon_global_character.js` v7.0)**: ALWAYS mount character layers in exact painter's order: `shadow → farArmRoot (synced to bodyRoot) → legsBack → legsFront → bodyRoot(unified torsoBody extending to hem → headGroup → collarFrontGroup wrapping over neck base → nearArmLayer ALWAYS LAST)`. Near arms and hands can NEVER clip behind legs or suits.
  2. **2-Pass Seamless Articulated Fingers (`onuronon_vector_hands.js` v7.0)**: Render every 15-DOF 5-finger skeletal hand in two synchronized passes (`inkPass` outer contour stroke behind + `fillPass` unstroked continuous skin + knuckle circles on top) so finger joints bend organically with ZERO horizontal cut bars.
  3. **Neck-Anchored Wrapped Collar & True 2.5D Glasses**: Anchor the shirt V, collar wings, and suit lapels strictly around `neckCx` inside `collarFrontGroup` (drawn ON TOP of the neck base); foreshorten glasses lenses by `cos(yaw)` down to a thin `0.04H` profile rim at `90°` with a temple arm hooking cleanly over `nearEar`.
  4. **Real-Photo CV Face-to-DNA & 5-Angle Turnaround Pipeline (`scripts/analyze_reference_face.py`)**: For any real person or historical figure (from Wikimedia Commons or user-supplied photo), run `python scripts/analyze_reference_face.py --photo <img.jpg> --id <name> --out-dir <dir>` to automatically extract facial ratios, hair/facial-hair/glasses traits, and sepia-safe cel palettes into `<name>_turnaround.js` with **5 consistent locked view angles (`-90° | -45° | 0° | +45° | +90°`)** usable in every scene of a movie.

### Lesson #044 — 2D Vector Studio Engine v8.0: Multi-View Graphic-Novel Turnarounds, MediaPipe 468-Pt Face & 33-Pt Pose Mocap, Studio Lighting, Dialogue Director & Pre-Render QA Guard (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: v7.0 procedural 2.5D characters turned cleanly but looked geometric vs single-angle vtracer graphic-novel portraits, coarse OpenCV face boxes missed true facial structure, complex acting required manual keyframing, characters had flat static lighting, multi-character scenes lacked automated eye-line/coverage/handoffs, and rig/DOM bugs were only caught after rendering.
- **Root Cause**: Procedural rigging, graphic-novel multi-view vectorization, biometric MediaPipe perception, scene-reactive lighting, dialogue blocking, and pre-render DOM QA were not yet unified.
- **Permanent Rule**: Use the v8.0 Broadcast Studio Suite for all future 2D vector scenes: (1) scripts/build_turnaround_puppet.py auto-slices & vtracer-vectorizes 3-view Front|3/4|Profile turnaround sheets with MediaPipe-calibrated mouth anchors mounted via dna.turnaroundHead in onuronon_global_character.js v8.0; (2) scripts/analyze_reference_face.py v2.0 extracts 478 MediaPipe 3D facial landmarks into dna.faceGeometry; (3) scripts/extract_mocap_pose.py extracts Savitzky-Golay smoothed 33-pt MediaPipe Pose tracks playable via o.mocapTrack; (4) assets/onuronon_studio_lighting.js drives scene-reactive silhouette rim lighting, directional cast shadows, tapered ink hierarchy & 12fps deterministic line boil; (5) assets/onuronon_dialogue_director.js directs 2-4 characters with live eye-line gaze lock, active-listener nods, cinema lens coverage & physical prop handoffs; (6) ALWAYS run scripts/audit_vector_rig.py --strict BEFORE full HyperFrames renders to guarantee 0 JS errors, 0 joint gaps, valid Z-order & 0 caption-over-face collisions.

### Lesson #045 — Cosmos Cinema Noir Engine v9.0: 3-Plane Painterly Depth, Graphic-Novel Chiaroscuro Shadows, Foreground Bokeh Occluders & Multi-Shot Film Grammar (2026-12-20)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Earlier 2D scenes placed geometric SVG characters against simple SVG gradient backgrounds without foreground bokeh framing, volumetric shafts, film grain, or bold Mike-Mignola/Cosmos noir ink shadow blocks, making them look flatter than the Cosmos references in Style_References/2D_Cartoon_References.
- **Root Cause**: Frame-by-frame analysis of 2D_Animation1.mp4 & 2D_Animation2.mp4 (Cosmos) revealed 6 mandatory theatrical pillars: (1) 3-view graphic-novel turnaround heads + bold pure-black chiaroscuro ink shadow blocks (cosmosNoir: true), (2) painterly oil/gouache backdrops at Z=-260 blurred by cinema lens optics instead of flat gradients, (3) giant out-of-focus foreground bokeh occluders (apothecary bottles, audience shoulders, books) at Z=+130, (4) diagonal volumetric light shafts + floating dust motes, (5) chiaroscuro vignette + 12fps deterministic 35mm film grain + poetic double-exposure cross-dissolves (assets/onuronon_cosmos_cinema.js), and (6) restrained 12fps (on 2s) character micro-acting with crisp multi-shot cuts every 2.7s-5.0s including macro prop insert close-ups.
- **Permanent Rule**: For all cinematic 2D documentary character scenes in Onuronon, default to Cosmos Cinema Noir v9.0: pair 3-view turnaround graphic-novel heads (scripts/build_turnaround_puppet.py) + cosmosNoir: true heavy-ink shading with painterly oil-painted backdrops (Z=-260), foreground bokeh occluders & volumetric shafts (assets/onuronon_cosmos_cinema.js), 12fps (on 2s) restrained acting + macro prop insert cutaways every 3-5 seconds, and mountFilmFinish() vignette/grain.

### Lesson #046 — Pillar 2 v10.0: Illustrated Graphic-Novel Body/Coat + Articulated Sleeve Vector Rigging (2026-12-21)
- **Category**: `2d-animation`
- **Mistake / Symptom**: Even with movie-grade 3-view graphic-novel turnaround heads, procedural geometric SVG torsos and sleeves visually clashed with the illustrated faces, high-collar turnaround necks could flare wider than narrow coats, JPEG coat textures caused vtracer color speckles, and generic procedural rim splines floated off illustrated garment edges.
- **Root Cause**: Garment torsos and sleeves were still generated procedurally rather than vectorized from matched period garment sheets with auto-calibrated pivots and collar-wrap occlusion masks.
- **Permanent Rule**: For hero Cosmos-grade characters, build matched body-rig puppets via scripts/build_body_rig_puppet.py (bilateral denoise + vtracer on 3-view torso sheet + 2-part sleeve sheet -> <id>_body_rig_puppet.js + annotated pivot preview) and mount via bodyRigPuppet in onuronon_global_character.js v10.0: always set collarWrapHalfWH to match collar width (~0.56 for high bow-tie collars, ~0.24 for open shirt collars with long hair), use diagonal collar slope on profile views, match hand skin palette to the illustrated head, keep far-arm bridge circles scaled smaller without heavy stroke rings, and set rimStrength=0 on studio_lighting when using pre-shaded illustrated coats.
