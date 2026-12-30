# Onuronon Manim CE Standards & Dynamic Cinema Engine v1.0
Sounds: `self.sound("impact")` marks a moment, `sound.py scan FILE.py` collects them ([sound.md](sound.md)).

Derived from `Previous_Manim_Codes/`, Manim Community Awesome showcase patterns (`manim.community/awesome/`: Reducible neon glow bloom & focus frames, Tomáš Sláma `Flash` + color-emphasis cues, 3Blue1Brown color-coded storytelling), and Onuronon's zero-overlap / zero-cutoff layout engine. MiKTeX (`latex`, `pdflatex`, `xelatex`, `dvisvgm`), Manim CE `0.22.1`, NumPy, SciPy, and SymPy are installed locally.

## 0. Mandatory Reusable Engine: `assets/onuronon_manim.py`

ALWAYS import and subclass **`OnurononMathScene(MovingCameraScene)`** from `.agents/skills/onuronon-video/assets/onuronon_manim.py` instead of writing raw unguarded `Scene` scripts:

- **Zero-Cutoff Safe Zones (`SafeZones`, `fit_to_zone`, `place_in_zone`)**: Pre-defined non-overlapping regions for `16:9` YouTube (`TITLE_16_9`, `LEFT_GRAPH_16_9`, `RIGHT_PANEL_16_9`, `CENTER_HERO_16_9`, `BOTTOM_BAR_16_9`) and `9:16` Shorts (`TITLE_9_16`, `TOP_GRAPH_9_16`, `BOTTOM_EQ_9_16`). Any oversized `MathTex` or `VGroup` is auto-scaled to fit strictly inside its zone.
- **Collision-Free Labels (`smart_curve_label`, `resolve_label_overlaps`, `halo_label`)**: Evaluates 12 candidate offset directions around any curve point to dodge curve polylines, asymptotes, axes, sibling labels, and screen edges — works dynamically inside `always_redraw`.
- **Exact Asymptote-Safe Plotter & Neon Glow (`safe_plot`, `glow_curve`, `draw_glow_curve`, `glow_frame`, `glass_card`)**: Analytically bisects `y_range` boundary crossings and vertical poles (e.g. `1/(x-1)`, `\tan(x)`) to 6 decimals, splitting into clean continuous branches with zero vertical glitch bridges. ALWAYS animate glowing curves via `draw_glow_curve(...)` (`lag_ratio=0.0`) so core + glow bloom draw in lockstep!
- **Clean Integer Ticks (`self.make_clean_axes`)**: Automatically snaps ticks to clean multiples of `step`, skips `0` (origin), and skips tip-adjacent end ticks so axis labels (`x`, `\theta`, `f(x)`) NEVER collide with tick numbers.
- **SciPy Dynamical Systems (`plot_ode_trajectory`, `create_phase_vector_field`, `live_readout_badge`)**: Real RK45 trajectories + magnitude-colored clipped vector fields + zero-LaTeX-recompile `DecimalNumber` live badges (20× faster than rebuilding `MathTex` inside `always_redraw`!).
- **Aligned Multi-Step Derivations (`EquationStepper`)**: Vertical `=` alignment, semantic token coloring, and horizontal zone containment.
- **One-Take Camera Director (`self.focus_on(mob, padding=0.18)`, `self.pan_to_board(center)`)**: Aspect-aware camera framing that mathematically prevents zoom cutoffs and enables seamless multi-board spatial pans on one shared lattice (zero slideshow cuts!).
- **Automated Geometry Oracle (`self.audit_checkpoint(tag, labels=..., watched=...)`)**: Runs inside the scene at every major beat and verifies `cutoffs=0` and `overlaps=0` against the active `camera.frame`.
- **Complex Multi-Part SVG Rigging & Mechanical/Human Kinematics (v1.1)**:
  - **External Multi-Part SVG Loader (`load_svg_rig(svg_path, height=...)`)**: Parses any Inkscape/Illustrator/Wikimedia/generated SVG by its `<g id="...">` groups using an invisible full-`viewBox` calibration rect so every sub-part (`rig["chassis"]`, `rig["front_tyre"]`, `rig["rear_tyre"]`) loads at pixel-exact relative alignment and uniform world scale — and each part's `get_center()` / `height * 0.5` is its exact true pivot & radius (zero eccentric wobble!).
  - **Exact No-Slip Rolling Physics (`attach_no_slip_rolling`)**: Translates any vehicle/disk by `dx` while rotating every wheel around its exact local center by `Δθ = -Δx / R` (zero slip, works with `TracedPath` cycloid proofs!).
  - **Parametric Mechanical Shapes (`make_spoked_wheel`, `make_gear`, `place_meshing_gear`, `link_meshing_gears`, `make_train_rig`)**: Exact involute-style pitch-aligned gears (`d = R_p1 + R_p2`, ratio `-(N1/N2)`), spoked wheels, and multi-car relativity trains with live reciprocating crank-pin drive rods (`drive_rod`).
  - **Articulated 2D Vector Humans (`VectorHumanRig`)**: Hierarchical FK figure with anatomical elbow/knee limits, biomechanical sinusoidal walking (`set_walk_phase`), and pointing/observing arm blending (`raise_right_arm`).
- **Expert Physics, Math & 3D Cinema Suite (v1.2 — Option A)**:
  - **True 3D Math Cinema (`Onuronon3DScene(ThreeDScene)`)**: Renders 3D spacetime gravity wells (`make_gravity_well_surface`), orthogonal 3D electromagnetic waves (`make_em_wave_3d`), and 3D Lorenz chaos attractors (`plot_lorenz_3d`) with screen-pinned 2D LaTeX HUD titles & cards (`add_hud_title`, `add_hud_card`) — zero Blender required!
  - **One-Line Viral Physics & Math Primitives**: `make_fourier_epicycles` (exact FFT circles tracing any contour/SVG), `make_optics_lens_bench` (CSG biconvex lens converging parallel rays cleanly through focal point `F`), `make_double_slit_demo` (live coherent semicircular wavefronts + exact Fraunhofer intensity curve), `make_eigen_matrix_panel` (zone-contained matrix shearing + NumPy invariant eigenvectors), and `safe_traced_path` (`LineJointType.ROUND` — zero sharp 180° cusp spikes!).
  - **Fast Pre-Render Geometry Dry-Run (`scripts/audit_manim_scene.py`)**: Run `python .agents/skills/onuronon-video/scripts/audit_manim_scene.py --file <file.py> --scene <Scene>` BEFORE any heavy 1080p render to verify `cutoffs=0` and `overlaps=0` across all checkpoints in ~10–15 seconds!
- **AI / Deep Learning, Quantum 3D & Classical Physics Suite (v1.3 — Distilled from `adithya-s-k/manim_skill`, Deduplicated)**:
  - **AI / Transformers**: `make_neural_network` + `animate_forward_pass` (multi-layer MLP with signed Cyan/Crimson weights + `ShowPassingFlash` forward signal wave), `make_attention_diagram` + `animate_context_flow` (curved weight-scaled Self-Attention arcs + glowing pulses), `make_softmax_bars` (live temperature-sharpening Softmax probability bars), and `make_numeric_embedding` / `make_weight_matrix` + `RandomizeMatrixEntries`.
  - **Quantum 3D**: `make_bloch_sphere_3d` (native Manim CE 3D Bloch Sphere with billboarded `|0>, |1>, |+>, |->` basis labels, live $(\theta, \phi)$ `Arrow3D` state vector, and surface `safe_traced_path` unitary trajectory).
  - **Classical Physics & Complex Analysis**: `SpringMassRig` (exact analytical damped harmonic oscillator $m\ddot{x}+\mu\dot{x}+kx=0$ with stretchy coil spring, zero Euler drift) and `make_rotating_phasor_panel` (3b1b complex exponential $e^{(\sigma+i\omega)t}$ coupled live to its time-domain wave).

---

## 1. Mandatory LaTeX Typography (`MathTex` & `Tex` Everywhere)

**NEVER use plain `Text()` for equations, variables, titles, axis labels, or tick numbers.** Use Computer Modern LaTeX (`MathTex` / `Tex`) so every scene has authentic mathematical typesetting:

1. **Blackboard-Bold Stylized LaTeX Titles**:
   ```python
   title = MathTex(
       r"\mathbb{D}\text{ifferential }\mathbb{C}\text{alculus}",
       color=WHITE,
   ).scale(1.15).to_edge(UP, buff=0.45)
   # Optional multi-color gradient for Shorts/Reels hooks:
   # title.set_color_by_gradient(BLUE_A, TEAL_A, YELLOW)
   ```
2. **Token-Split Semantic Color-Coding**:
   Define semantic variable colors once per scene and split `MathTex` into tokens so every symbol keeps a consistent color across equations, graphs, and labels:
   ```python
   TIME_VAR_COLOR = WHITE
   DIST_VAR_COLOR = "#C7FF30"      # or YELLOW
   SPEED_VAR_COLOR = "#E5FF9E"     # or TEAL_A
   OPERATOR_COLOR = "#ADD8E6"      # or WHITE
   EQUATION_COLOR = "#00FF00"      # or GREEN_A / BLUE_B

   eq = MathTex("s", "(", "t", "+", "h", ")", "=", "4.9", "(", "t", "+", "h", ")", "^2", font_size=34)
   for idx in [0, 7]: eq[idx].set_color(DIST_VAR_COLOR)
   for idx in [2, 4, 9, 11]: eq[idx].set_color(TIME_VAR_COLOR)
   for idx in [1, 3, 5, 6, 8, 10, 12, 13]: eq[idx].set_color(OPERATOR_COLOR)
   ```
3. **Vertical `=` Sign Alignment in Multi-Step Derivations**:
   When stacking algebraic steps (`line2.next_to(line1, DOWN, buff=0.3)`), align their `=` tokens horizontally:
   ```python
   eq_shift = line1[eq_idx_1].get_center()[0] - line2[eq_idx_2].get_center()[0]
   line2.shift(RIGHT * eq_shift)
   ```
4. **LaTeX Axis Labels, Tick Numbers & Dynamic Values**:
   - Axis labels: `MathTex("t")`, `MathTex("f(t)")`, `MathTex(r"\dot{f}(t)")`, `MathTex(r"\text{Re}")`, `MathTex(r"\text{Im}")`.
   - Custom tick labels: build `MathTex(str(v)).scale(0.6)` and **skip `0`** so origin labels never collide with axis lines.
   - Live changing numbers: use `DecimalNumber(..., num_decimal_places=2)` paired with `MathTex` labels, or `always_redraw(lambda: MathTex(...))`.

---

## 2. Exact Mathematical Plot Precision (Zero Approximation Errors)

Every curve, tangent, projection line, and shaded integral MUST be mathematically exact:

1. **Analytical Domain Clamping (Never Overshoot `axes.y_range`)**:
   Before calling `axes.plot(func, x_range=[x_min, x_max])`, analytically solve where `func(x)` hits `y_min` or `y_max`:
   ```python
   # Example: y = c * t^2 on y_range=[0, 125], x_range=[0, 10]
   x_max = min(10.0, np.sqrt(125.0 / c))
   graph = axes.plot(lambda t: c * t**2, x_range=[0, x_max], use_smoothing=True)
   ```
   Never let a curve shoot past the top/bottom of the axes or clip arbitrarily.

2. **Exact Secants, Tangents & Coordinate Projections**:
   - Use Manim's built-in exact slope group for secants and tangents:
     ```python
     secant_group = always_redraw(lambda: axes.get_secant_slope_group(
         x=x_tracker.get_value(),
         graph=graph,
         dx=dx_tracker.get_value(),   # animate dx from e.g. 1.5 -> 0.005 for tangent limit
         dx_line_color=YELLOW,
         dy_line_color=GREEN_A,
         dx_label=MathTex(r"\Delta t").scale(0.65) if dx_tracker.get_value() > 0.35 else None,
         dy_label=MathTex(r"\Delta s").scale(0.65) if dx_tracker.get_value() > 0.35 else None,
         secant_line_color=AMBER,
         secant_line_length=3.2,
     ))
     ```
   - Anchor moving points with `axes.c2p(x, func(x))` (`z_index=100`) and connect them to axes using crisp `DashedLine` projections (`axes.c2p(x, 0) -> axes.c2p(x, func(x))` and `axes.c2p(0, func(x)) -> axes.c2p(x, func(x))`).

3. **Exact Riemann Sums & Definite Integrals**:
   - Always mark integration bounds `[a, b]` explicitly with vertical boundary lines (`axes.get_vertical_line(axes.i2gp(a, graph))` and `b`) and `MathTex("a")`, `MathTex("b")` labels on the horizontal axis.
   - Refine `axes.get_riemann_rectangles(graph, x_range=[a, b], dx=...)` through decreasing `dx`, then **finish by transforming into `axes.get_area(graph, x_range=[a, b], color=[BLUE_D, TEAL_A], opacity=0.75)`** so the final integral fills the exact continuous region under the curve with zero stair-step gap at `x = b`!

4. **Coupled Multi-Plot & Hybrid Historical-Panel Layouts**:
   - Link stacked plots (e.g., `f(x)` above `\dot{f}(x)`, or `ComplexPlane` unit circle coupled to orthogonal `\sin(\omega t)` and `\cos(\omega t)` waves) using live `always_redraw` connector lines.
   - When combining historical context with Manim physics (as in `Falling body PART 3_modified.txt`), place an `ImageMobject` at `z_index = -100` behind a `#001f3d` `RoundedRectangle(..., fill_opacity=0.96, stroke_color=WHITE, stroke_width=1, z_index=-1)` measurement window.

---

## 3. Cinematic Camera Motion (`MovingCameraScene`) & Zero-Overlap Layout

Static Manim frames feel like slideshows. Keep mathematical scenes cinematically alive:

1. **Default to `MovingCameraScene`** (or `ThreeDScene` when parametric surfaces/waves require 3D projection):
   - Zoom smoothly into points of tangency (`self.play(self.camera.frame.animate.scale(0.45).move_to(dot), run_time=1.8)`) to visually prove *local linearity*, then pull back (`Restore(self.camera.frame)`) after saving state with `self.camera.frame.save_state()`.
   - Pan smoothly from a Physical Trajectory zone on the left to Coupled Plots & Aligned Equations on the right.
2. **Strict Anti-Overlap & Safe-Box Discipline**:
   - `16:9` YouTube: `1920x1080`, background `#001f3d`.
   - `9:16` Shorts/Reels: `1080x1920`, `frame_width=9.0`, `frame_height=16.0`, background `#001f3d` (keep top 12% and bottom 22% clear of platform UI).
   - Clear or `ReplacementTransform` / `TransformMatchingTex` old equations before introducing new ones in the same zone.
   - Add `BackgroundRectangle(label, color="#001f3d", fill_opacity=0.88, buff=0.08)` behind any `MathTex` label that can cross an axis or curve.
3. **Mandatory Multi-Frame Visual Audit**:
   - Extract and inspect stills at **every major mathematical state** (initial plot, mid-transition secant/Riemann state, final tangent/area/equation state) to confirm: (a) genuine LaTeX `MathTex` rendering, (b) curves clamped strictly within axes, (c) tangents/areas touching the curve cleanly with zero gap or overhang, and (d) zero overlapping labels.

---

## 4. 3Blue1Brown Pedagogical Storytelling & Animation Grammar *(Distilled from `manim-composer`)*

When designing any math, AI, or physics explainer scene, apply these four proven retention rules:
1. **Pick One Narrative Structure per Concept**:
   - *Mystery → Investigation → Resolution* (paradoxes, Euler's identity, quantum weirdness)
   - *Build Up → Payoff* (Neural Networks, Transformers, Fourier Series)
   - *Two Perspectives → Unity* (Complex Phasor ↔ Wave, Matrix ↔ Geometry)
   - *Wrong → Less Wrong → Right* (common misconceptions → exact intuition)
   - *Specific → General* or *History as Narrative*
2. **Progressive Disclosure**: Never drop a complete dense equation or full neural network on frame 1 — build complexity term-by-term or layer-by-layer.
3. **Transform, Don't Replace**: Prefer `TransformMatchingTex`, `ReplacementTransform`, `TransformFromCopy`, `MoveToTarget`, and `path_arc` over abrupt `FadeOut` → `FadeIn` swaps so viewers track visual continuity.
4. **Fast-Fast-SLOW Pacing + Attention Cues**: Use brisk `0.5–1.0s` setup animations, then slow down (`1.8–2.5s`) and highlight the exact "Aha!" insight with `Indicate`, `Circumscribe`, `Flash`, or `ShowPassingFlash`.
