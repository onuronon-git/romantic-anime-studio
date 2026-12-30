# Motion graphics (`assets/onuronon_mograph.js`, `.css`)

In a film made with `edit`, use the `chart` layer (`references/charts.md`) for charts, timelines, diagrams, and `fly through / into` (`references/world.md`) for one-take transitions: they follow the voice and the camera. This web engine stays for interface mockups, glass cards, callouts and page scenes.

Read this for charts, callouts, interface mockups, glass cards and one-take transitions. Working example: `examples/page/motion_elements`, `examples/page/liquid_onetake`. Functions: `studio.py api motion`.

Start a scene: `python .agents/skills/onuronon-video/scripts/build_rig_scaffold.py --project Projects/FILM/SCENE --tier mograph --duration 10 --aspect 16:9`. Render: see [film-workflow.md](film-workflow.md), stage 5.

- `mograph` (`onuronon_mograph.js` + `onuronon_mograph.css` + `onuronon_mograph_remotion.mjs`): After-Effects-grade multilayer motion graphics & UI/UX studio running directly inside `createCinemaStage`:
    - **Kinetic Typography & Stat Slams (MoGraph helpers)**: `animateKineticText`, `animateOdometer`, `createBrushStat` / `animateBrushStat` (crimson/gold/cyan painted highlight sweeps).
    - **Data Viz & Charts**: `createLineAreaChart` (3D-tilted glowing spline + area bloom + peak odometer), `createDepthBarChart` (glowing bars engineered to sit BEHIND foreground cutouts), `createFlowPipeline` (glassmorphic pill nodes + animated arrows).
    - **Object Breakdowns & Annotations**: `createCalloutAnnotation` (pulsing reticle + elbow leader-line), `createComparisonArc` (curved parabolic value trajectory), `createTimelineGrid` (3D calendar/milestone matrix), `createIconBreakdown` (glowing icon checklist), `createSplitPanels` (multi-panel frames + studio floor reflection).
    - **Interactive UI/UX Motion Studio**: `createUIWindow` (realistic dark/light app/dashboard mockup with search bar, metric cards, scrollable feed, toggle switches, glass glare & floor reflection), `createAnimatedCursor` + `animateCursorMove` (curved easing + click ripple ring), `animateTyping`, `animateUIToggle`, `animateUIScroll`, `popToast`.
    - **Themes**: `.mg-theme-dark`, `.mg-theme-navy` (`#001f3d`), and `.mg-theme-editorial` (crisp white editorial contrast switch).
- **Motion Graphics, Camera Dynamics & Choreography Playbook (All Capabilities Active On Demand!)**:
  1. **Context-Driven Camera Dynamics (Never Disabled, Never Forced)**:
     - Clean charts / dense UI reading beats: `handheld: 0` (smooth motorized slider), `camPitch/Yaw/Rot: 0`, `0px` focus on readable text/data.
     - Dramatic reveals, historic impacts, scientific discoveries, or energetic transitions: freely activate subtle organic float (`handheld: 0.15–0.35`), subtle impact pulse (`impactShake(..., 2.5–4.0)`) or heavy dramatic shake (`7–10`), 3D camera angles (`camPitch`/`camYaw`/`camRot`), `rackFocus`, `dollyZoom`, or `whipPan` whenever it genuinely elevates the moment!
  - **Four Motion & Transition Modes (Pick Based on Scene Demand!)**:
     - **Mode 1 — True Continuous One-Take Carry (`MG.createOneTakeCamera`, `MG.morphContainer`, `zoomThrough`, `irisStage`, or standalone `/onetake` skill)**: Use whenever you want **zero slideshow feel** — a Liquid Glass pill physically morphs into the next full dashboard (`morphContainer`), the camera dives straight through a card until it fills the frame (`zoomThrough`), or the next stage blooms outward from a focal dot (`irisStage`) across multi-depth `[data-depth]` parallax layers & subtle `.mg-onetake-lattice`. For standalone 10–30s shutter-blurred promos or UI reels, you can also invoke `.agents/skills/onetake/` directly (`lib/motion.js`, `scripts/render.py`).
     - **Mode 2 — Independent Per-Element Enter & Exit Choreography** (`MG.enterElement`, `MG.exitElement`, `MG.choreographStage`, Remotion `evaluateElementStyle`): Move individual titles, cards, charts, callouts, and cutouts in and out independently with **13 studio styles** (`fade`, `slide-left/right/up/down`, `mask-up/left/right`, `pop-scale`, `zoom-drop`, `blur-focus`, `flip-3d`, `iris-circle`) on a steady or gently drifting frame.
     - **Mode 3 — Single-Page Infinite Canvas Glides** (`MG.createInfiniteWorld` + `world.glideTo` left/right/up/down/zoom-in/out): Move the whole continuous presentation board (Google Keynote / After Effects Null-Camera style).
     - **Mode 4 — Smooth Cross-Engine Scene Transitions** (`MG.transitionScene` + FFmpeg `xfade` in `render_episode_batch.py`): Automatically smooth transitions whenever switching between Motion Graphics ↔ 2D Cartoon ↔ Manim ↔ `/cinematic-film` Documentary.
  - **Apple iOS 26 Liquid Glass UI Style (`mg-liquid-glass`, `injectLiquidGlassFilters`, `createLiquidGlassCard`, `createLiquidGlassDock`, `moveLiquidDockThumb`, `animateLiquidSheen`)**: Use translucent refractive Fresnel glass surfaces (`backdrop-filter: blur(24px) saturate(190%)`, bright specular rim, live caustic sheen sweep, fluid sliding dock lens thumb) over glowing ambient orbs or dark cosmic backdrops whenever modern tech, AI, space, or sleek UI/UX presentation elevates the topic!
  - **MoGraph v2.2 Breakdown-Engineered Commercial-Safe Upgrades** *(100% original code in `onuronon_mograph.js` + `onuronon_mograph_remotion.mjs`)*:
    - **Stateless Hyperbolic Logarithmic Scale-Dive Camera (`MG.createLogScaleCamera` + `logDiveTo`, `evaluateLogScaleDive`)**: Exponential `1× → 300× → 1×` zoom with **exact screen-space hyperbolic panning** (`x(u) = x1 - (x1 - x0)*(1 - u)*(z0/z)` zooming in; exact reverse zooming out) so targets glide in a straight monotonic screen-space line without EVER flying off-screen; gentle `power2.inOut` easing (never double-exponential `expo.inOut`), deterministic `evaluateAt(t)` safe across parallel random-seek Chromium workers, smoothstep `[data-zoom-in-start/end]` & `[data-zoom-out-start/end]` non-overlapping LOD crossfades, and crisp `0px` default optics (opt-in blur only).
    - **Native-Resolution 1:1 Continuous Shell Morphing**: When diving `N×` into a circular node that morphs into a full-screen card, build the morphing shell at **native `1:1` micro pixels** inside a `scale(1/N)` anchor (`1776×1776` → `1600×770`) and use `.mg-liquid-glass-micro` (no `backdrop-filter` stall) so typography stays 100% vector-sharp at `N×` zoom AND renders 15–20× faster!
    - **Single-Carrier Focus Thread (`MG.createCarrierHalo`, `MG.createCarrierDot`)**: Persistent dot-screen luminous focus halo or glowing photon dot leading the eye seamlessly across cards, charts, and equations.
    - **Physical Cause-and-Effect Collisions (`MG.triggerCollisionBeat`, `MG.spawnImpactRipple`)**: One element physically collides into the next, triggering absolute-position spring recoil (parallel-seek safe) + concentric energy ripples.
    - **Material-Ordered Archival Reveals (`MG.animateThermalReveal`, `MG.animateInterferenceRegister`)**: Strictly hidden (`opacity: 0`) prior to `startTime` (zero pre-reveal double-text overlap!); reveal historical photos via false-color infrared thermal cooling, and reserve tight (`<=14px`) optical interference registration lock strictly for single-line hero headlines/stats (never multi-line body paragraphs).
    - **Automated Motion Quality Oracle (`scripts/audit_motion_quality.py`)**: Automatically measures reading-hold stillness %, burst contrast (`p95/p50`), hard cuts, and carry score during Gate 3 QA.
  3. **Razor-Sharp Readable Data & Voiceover-Synced Pacing**: Keep readable numbers, labels, and active UI at `0px` blur, and give dense information beats **4.5–6.5s** synced to narration with **1.5–2.0s** calm reading holds.
- **Layout & Overflow Safety**:
  - Wrap cards/panels with explicit `overflow: hidden` or verified padding.
  - For right-side SVG `<text>`, ALWAYS set `text-anchor="end"` with `x <= viewBoxWidth - 40` so labels never clip at panel edges.
  - Render at 30 or 60 fps (`hyperframes render --fps 30 --output ...`) and inspect extracted PNG frames from **every** shot before final FFmpeg assembly.

---

## 4. Two Natural Transition Systems (Zero Abrupt Snaps!)
- Match resolution (`1920x1080` or `1080x1920`), frame rate (`30` or `60` fps), and `yuv420p` across all clips.
- **Style A — Single-Page Infinite Canvas Glide (Default *within* Motion Graphics & UI/UX)**:
  - Use `MG.createInfiniteWorld` + `world.registerBoard(id, el, x, y)` + `world.glideTo(tl, id, t, 0.85, { liftScale: 0.94 })` (or `evaluateWorldCamera` in Remotion) so consecutive motion-graphics beats live on **one shared continuous page** and glide naturally Left, Right, Up, Down, Zoom-In, or Zoom-Out (Google Keynote / Apple / After Effects style) instead of snapping abruptly!
- **Style B — Smooth Cross-Engine Scene Transitions (Default *between* different engines: Motion Graphics ↔ 2D Cartoon ↔ Manim ↔ Documentary)**:
  - Inside HyperFrames: `MG.transitionScene(tl, fromEl, toEl, atTime, { style: "crossfade" | "dip-dark" | "slide-left" | "slide-right" | "slide-up" | "slide-down" | "zoom-in" | "zoom-out", duration: 0.55 })`.
  - Across separate MP4 engine renders (`render_episode_batch.py`): configure `"transition_in": { "type": "fade" | "fadeblack" | "smoothleft" | "smoothright" | "smoothup" | "smoothdown" | "dissolve", "duration": 0.45 }` in `episode_manifest.json` (or rely on automatic `0.45s` smooth `fade` whenever adjacent scenes switch engines!).

