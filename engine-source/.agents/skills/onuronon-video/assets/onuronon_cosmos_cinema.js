/**
 * ============================================================================
 * Onuronon Cosmos Cinema Noir Atmosphere, 3-Plane Depth & Film-Look Engine (v1.0)
 * ============================================================================
 * Reverse-engineered directly from broadcast-grade 2D graphic-novel cinema
 * (*Cosmos: A Spacetime Odyssey*):
 *  1. 3-Plane Theatrical Depth Framing (`addForegroundOccluder`):
 *     - Places rich, softly blurred dark/backlit foreground framing elements
 *       (`apothecary_bottles`, `audience_shoulders`, `candle_lamp`, `desk_books`)
 *       at `Z = +120..+150` so every shot looks filmed through a real cinema lens!
 *  2. Volumetric Diagonal Window Light Shafts & Floating Dust Motes (`addLightShaft`):
 *     - Soft angled sunbeams/moonbeams/gas-lamp cones with 100% deterministic
 *       drifting dust motes (scrub-safe across parallel HyperFrames workers!).
 *  3. Cinematic Film Finishing (`mountFilmFinish`):
 *     - Authentic warm chiaroscuro vignette, subtle 24fps deterministic 35mm
 *       organic grain texture, and warm baroque amber-teal color grade!
 *  4. Poetic Double-Exposure Cross-Dissolve (`cosmosDissolve`):
 *     - Signature *Cosmos* storytelling transition where an incoming experiment
 *       or close-up ghostly-overlaps the scientist's face before resolving!
 */
(function (global) {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs, parent) {
    const n = document.createElementNS(SVG_NS, tag);
    if (attrs) Object.keys(attrs).forEach((k) => n.setAttribute(k, String(attrs[k])));
    if (parent) parent.appendChild(n);
    return n;
  }

  function hash(n) {
    const x = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
    return x - Math.floor(x);
  }

  function ensureDefs(svg) {
    let defs = svg.querySelector("defs");
    if (!defs) {
      defs = el("defs", {}, null);
      svg.insertBefore(defs, svg.firstChild);
    }
    return defs;
  }

  /**
   * Build a 3-Plane Foreground Bokeh Occluder SVG (bottles, audience shoulders,
   * antique books, brass candle) placed in a foreground `.ae-plane[data-z="130"]`!
   */
  function addForegroundOccluder(fgSvg, preset, opts) {
    const o = Object.assign({
      side: "left",         // "left" | "right" | "both"
      blurPx: 7.5,
      opacity: 0.96,
      tint: "#c4451c",      // backlit amber/red liquid glow for bottles
    }, opts || {});

    const defs = ensureDefs(fgSvg);
    const gid = `cosmos-occ-${preset}-${o.side}-${Math.floor(Math.random() * 9999)}`;
    const g = el("g", {
      class: `cosmos-occluder cosmos-occ-${preset}`,
      style: `filter: blur(${o.blurPx}px); opacity: ${o.opacity}; pointer-events: none;`,
    }, fgSvg);

    if (preset === "apothecary_bottles") {
      const makeBottle = (bx, by, bw, bh, liquidHex) => {
        const bgId = `${gid}-liq-${bx}`;
        const lg = el("linearGradient", { id: bgId, x1: "0", y1: "0", x2: "1", y2: "1" }, defs);
        el("stop", { offset: "0%", "stop-color": "#ff9e42", "stop-opacity": "0.88" }, lg);
        el("stop", { offset: "45%", "stop-color": liquidHex || o.tint, "stop-opacity": "0.92" }, lg);
        el("stop", { offset: "100%", "stop-color": "#1a0704", "stop-opacity": "0.98" }, lg);
        const bg = el("g", { transform: `translate(${bx}, ${by})` }, g);
        // Dark thick glass bottle silhouette + glowing backlit amber/crimson liquid core
        el("path", {
          d: `M ${bw * 0.28},0 L ${bw * 0.72},0 L ${bw * 0.72},${bh * 0.14} Q ${bw},${bh * 0.22} ${bw},${bh * 0.34} L ${bw},${bh} L 0,${bh} L 0,${bh * 0.34} Q 0,${bh * 0.22} ${bw * 0.28},${bh * 0.14} Z`,
          fill: "#0d0706", stroke: "#050303", "stroke-width": "5",
        }, bg);
        el("rect", { x: bw * 0.12, y: bh * 0.30, width: bw * 0.76, height: bh * 0.66, rx: 14, fill: `url(#${bgId})` }, bg);
        // Specular glass rim highlight on inner edge
        el("rect", { x: bw * 0.76, y: bh * 0.28, width: bw * 0.08, height: bh * 0.62, rx: 6, fill: "#ffd79c", opacity: "0.42" }, bg);
        // Glass stopper
        el("rect", { x: bw * 0.18, y: -26, width: bw * 0.64, height: 28, rx: 6, fill: "#130b09" }, bg);
      };
      if (o.side === "left" || o.side === "both") {
        makeBottle(-36, 260, 210, 740, "#b83012");
        makeBottle(150, 420, 140, 580, "#d97718");
      }
      if (o.side === "right" || o.side === "both") {
        makeBottle(1745, 310, 215, 690, "#b85a14");
      }
    } else if (preset === "audience_shoulders") {
      // Dark foreground lecture-hall audience silhouettes framing the speaker!
      const sil = (d) => el("path", { d, fill: "#08070a", stroke: "#1f1814", "stroke-width": "3" }, g);
      if (o.side === "left" || o.side === "both") {
        sil("M -40,1080 L -40,480 C 60,460 175,510 235,610 C 280,685 330,780 380,1080 Z");
        el("ellipse", { cx: 115, cy: 385, rx: 95, ry: 118, fill: "#0a080c" }, g);
      }
      if (o.side === "right" || o.side === "both") {
        sil("M 1960,1080 L 1960,500 C 1840,480 1730,540 1665,640 C 1615,720 1560,820 1520,1080 Z");
        el("ellipse", { cx: 1805, cy: 405, rx: 98, ry: 120, fill: "#0a080c" }, g);
      }
    } else if (preset === "desk_books") {
      const makeStack = (sx, sy) => {
        const bg = el("g", { transform: `translate(${sx}, ${sy})` }, g);
        el("rect", { x: 0, y: 80, width: 290, height: 64, rx: 6, fill: "#1a110d", stroke: "#080504", "stroke-width": "4" }, bg);
        el("rect", { x: 18, y: 24, width: 256, height: 58, rx: 6, fill: "#281b12", stroke: "#080504", "stroke-width": "4" }, bg);
        el("rect", { x: 14, y: 34, width: 22, height: 38, rx: 3, fill: "#b88a44", opacity: "0.55" }, bg);
      };
      if (o.side === "left" || o.side === "both") makeStack(-30, 790);
      if (o.side === "right" || o.side === "both") makeStack(1660, 790);
    }
    return g;
  }

  /**
   * Volumetric Diagonal Light Shaft + Deterministic Floating Dust Motes
   * (100% scrub-safe across parallel HyperFrames workers!).
   */
  function createVolumetricShaft(parentSvg, opts) {
    const o = Object.assign({
      xTop: 220,
      yTop: 0,
      topWidth: 260,
      xBot: 1120,
      yBot: 1080,
      botWidth: 680,
      color: "#ffd896",
      intensity: 0.24,
      moteCount: 38,
      moteColor: "#ffefc7",
    }, opts || {});

    const defs = ensureDefs(parentSvg);
    const gid = `cosmos-shaft-${Math.floor(Math.random() * 99999)}`;
    const lg = el("linearGradient", { id: gid, x1: "0", y1: "0", x2: "0.4", y2: "1" }, defs);
    el("stop", { offset: "0%", "stop-color": o.color, "stop-opacity": String(o.intensity) }, lg);
    el("stop", { offset: "55%", "stop-color": o.color, "stop-opacity": String(o.intensity * 0.45) }, lg);
    el("stop", { offset: "100%", "stop-color": o.color, "stop-opacity": "0" }, lg);

    const bf = el("filter", { id: `${gid}-blur`, x: "-20%", y: "-20%", width: "140%", height: "140%" }, defs);
    el("feGaussianBlur", { stdDeviation: "18" }, bf);

    const g = el("g", { class: "cosmos-volumetric-shaft", style: "pointer-events:none; mix-blend-mode:screen;" }, parentSvg);
    el("polygon", {
      points: `${o.xTop - o.topWidth * 0.5},${o.yTop} ${o.xTop + o.topWidth * 0.5},${o.yTop} ${o.xBot + o.botWidth * 0.5},${o.yBot} ${o.xBot - o.botWidth * 0.5},${o.yBot}`,
      fill: `url(#${gid})`,
      filter: `url(#${gid}-blur)`,
    }, g);

    // Deterministic floating dust motes strictly inside the light shaft cone!
    const motes = [];
    for (let i = 0; i < o.moteCount; i++) {
      const u = hash(i * 11.3 + 1);
      const v = hash(i * 17.9 + 3);
      const r = 1.4 + hash(i * 23.1 + 7) * 2.8;
      const speed = 10 + hash(i * 31.7 + 5) * 18;
      const phase = hash(i * 41.3 + 9) * Math.PI * 2;
      const circle = el("circle", { r: r.toFixed(1), fill: o.moteColor, opacity: "0.4" }, g);
      motes.push({ u, v, r, speed, phase, circle });
    }

    function update(t) {
      for (let i = 0; i < motes.length; i++) {
        const m = motes[i];
        const fracY = ((m.v + t * (m.speed / 1080)) % 1.0 + 1.0) % 1.0;
        const cx = o.xTop + (o.xBot - o.xTop) * fracY;
        const halfW = (o.topWidth + (o.botWidth - o.topWidth) * fracY) * 0.44;
        const x = cx + (m.u - 0.5) * 2 * halfW + Math.sin(t * 0.9 + m.phase) * 18;
        const y = o.yTop + (o.yBot - o.yTop) * fracY + Math.cos(t * 0.7 + m.phase) * 8;
        const op = (0.18 + 0.52 * (0.5 + 0.5 * Math.sin(t * 2.1 + m.phase))) * (1 - fracY * 0.65);
        m.circle.setAttribute("cx", x.toFixed(1));
        m.circle.setAttribute("cy", y.toFixed(1));
        m.circle.setAttribute("opacity", op.toFixed(3));
      }
    }

    update(0);
    return { g, update };
  }

  /**
   * Mount Authentic *Cosmos* Cinema Film Finishing Overlay onto any 1920x1080 container:
   *  - Rich dark chiaroscuro vignette (draws the eye straight into the lit face!)
   *  - Warm baroque sepia/amber + deep teal shadow grade
   *  - Deterministic 24fps subtle 35mm organic grain (zero render flicker!)
   */
  function mountFilmFinish(containerEl, opts) {
    const o = Object.assign({
      vignetteStrength: 0.72,
      warmGradeOpacity: 0.08,
      grainOpacity: 0.055,
    }, opts || {});

    const wrap = document.createElement("div");
    wrap.className = "cosmos-film-finish";
    wrap.style.cssText = "position:absolute; inset:0; width:1920px; height:1080px; pointer-events:none; z-index:55; overflow:hidden;";

    // 1. Chiaroscuro perimeter vignette
    const vig = document.createElement("div");
    vig.style.cssText = `position:absolute; inset:0; background: radial-gradient(ellipse 76% 74% at 50% 48%, rgba(0,0,0,0) 44%, rgba(6,4,8,${(o.vignetteStrength * 0.55).toFixed(2)}) 78%, rgba(3,2,5,${o.vignetteStrength.toFixed(2)}) 100%);`;
    wrap.appendChild(vig);

    // 2. Subtle warm oil-glaze tint
    const glaze = document.createElement("div");
    glaze.style.cssText = `position:absolute; inset:0; background: linear-gradient(155deg, rgba(255,196,112,${o.warmGradeOpacity}) 0%, rgba(16,28,52,${(o.warmGradeOpacity * 1.1).toFixed(3)}) 100%); mix-blend-mode: soft-light;`;
    wrap.appendChild(glaze);

    // 3. Deterministic 24fps SVG fractal grain layer
    const grainSvg = el("svg", {
      viewBox: "0 0 1920 1080",
      style: `position:absolute; inset:0; width:1920px; height:1080px; opacity:${o.grainOpacity}; mix-blend-mode:overlay;`,
    }, null);
    const defs = el("defs", {}, grainSvg);
    const filt = el("filter", { id: "cosmos-grain-filter" }, defs);
    const turb = el("feTurbulence", { type: "fractalNoise", baseFrequency: "0.78", numOctaves: "2", seed: "7", stitchTiles: "stitch" }, filt);
    el("rect", { width: "1920", height: "1080", filter: "url(#cosmos-grain-filter)" }, grainSvg);
    wrap.appendChild(grainSvg);

    containerEl.appendChild(wrap);

    function update(t) {
      // Quantize grain seed to 12fps deterministic film cadence
      const seed = (Math.abs(Math.floor(t * 12)) % 24) + 1;
      turb.setAttribute("seed", String(seed));
    }

    return { wrap, update };
  }

  /**
   * Signature *Cosmos* Poetic Double-Exposure Cross-Dissolve Transition!
   * Smoothly ghosts an incoming experiment/macro-insert OVER the outgoing scientist's face!
   */
  function cosmosDissolve(tl, outEl, inEl, atTime, dur) {
    const d = dur || 0.85;
    tl.set(inEl, { visibility: "visible", opacity: 0 }, Math.max(0, atTime - 0.01));
    tl.to(inEl, { opacity: 1, duration: d, ease: "sine.inOut" }, atTime);
    tl.to(outEl, { opacity: 0, duration: d, ease: "sine.inOut" }, atTime + d * 0.12);
    tl.set(outEl, { visibility: "hidden" }, atTime + d * 1.15);
  }

  global.OnurononCosmosCinema = {
    addForegroundOccluder,
    createVolumetricShaft,
    mountFilmFinish,
    cosmosDissolve,
  };
})(window);
