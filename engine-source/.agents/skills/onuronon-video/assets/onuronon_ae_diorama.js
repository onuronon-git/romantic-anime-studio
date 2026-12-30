/**
 * ============================================================================
 * Onuronon After-Effects 3D Multi-Layer Documentary & One-Take Engine v1.0
 * ============================================================================
 * True 3D Z-space camera rig with:
 *  - Continuous organic camera drift (ZERO parked/static frames!)
 *  - Real optical aperture Depth-of-Field & Rack Focus (`blur()` computed
 *    analytically from |layerZ - cam.focusZ| * cam.aperture per frame!)
 *  - Deterministic Canvas Physics (old-era floating dust motes, snowfall,
 *    storm rain, flickering oil-lamp/candlelight, rising steam, radium glow,
 *    glowing rays & floating sparks — 100% deterministic for parallel render!)
 *  - One-Take Motivated Transitions (`transitionWhip`, `transitionDollyThrough`)
 *    that carry directional momentum seamlessly across shots with zero cuts!
 */
(function (global) {
  "use strict";

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function hash(n) {
    const x = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
    return x - Math.floor(x);
  }

  function smoothstep(e0, e1, x) {
    const u = clamp((x - e0) / (e1 - e0 || 1e-6), 0, 1);
    return u * u * (3 - 2 * u);
  }

  /**
   * Standard Cinema Lens Presets (24mm Wide -> 135mm Extreme Close-Up).
   * Each preset defines authentic optical focal length, default f-stop aperture,
   * and telephoto/wide zoom framing!
   */
  const CINEMA_LENSES = {
    wide_24mm:     { focalLengthMm: 24,  fStop: 8.0,  zoom: 1.04 }, // Wide establishing, deep focus (zoom >= 1.04 prevents black frame borders!)
    doc_35mm:      { focalLengthMm: 35,  fStop: 4.0,  zoom: 1.06 }, // Documentary narrative standard
    medium_50mm:   { focalLengthMm: 50,  fStop: 2.8,  zoom: 1.16 }, // Classic 50mm medium shot
    closeup_85mm:  { focalLengthMm: 85,  fStop: 1.8,  zoom: 1.48 }, // Portrait close-up, creamy bokeh
    ecu_135mm:     { focalLengthMm: 135, fStop: 1.4,  zoom: 1.88 }, // Extreme close-up, razor shallow DoF
  };

  /**
   * Create an After-Effects Cinema 3D Camera Rig v2.0 bound to `.ae-world`.
   * Models REAL cinema optics:
   *  - `focalLengthMm` (18mm–135mm): drives true CSS perspective distance AND
   *    optical FOV compression (wide-angle parallax vs telephoto compression!).
   *  - `fStop` (1.4–16.0): drives real Circle-of-Confusion DoF blur scaled by
   *    `(focalLengthMm / 50) * (2.0 / fStop)`, keeping the focal plane strictly
   *    `0.00px` tack-sharp while off-plane layers fall smoothly into bokeh!
   *  - `cam.setLensShot`, `cam.rackFocus`, `cam.dollyZoom` cinema helpers!
   */
  function createAE3DCamera(worldEl, opts) {
    const o = Object.assign({
      perspective: 1400,
      maxBlur: 11.0,
      dofBand: 30,     // tack-sharp focus band (+/- 30px around focusZ)
      dofFalloff: 250, // smooth optical CoC falloff distance
      driftAmpX: 5,
      driftAmpY: 3.5,
      driftRot: 0.22,
      driftSpeed: 0.45,
    }, opts || {});

    const rigEl = worldEl.parentElement;

    const state = {
      x: 0,
      y: 0,
      z: 0,
      rx: 0,
      ry: 0,
      rz: 0,
      scale: 1,
      zoom: 1.0,          // optical lens magnification multiplier
      focalLengthMm: 50,  // real cinema focal length (24mm wide -> 135mm ECU)
      fStop: 2.8,         // real cinema aperture (f/1.4 shallow -> f/11 deep focus)
      focusZ: 0,
      aperture: 1.0,      // legacy multiplier (kept 100% backward-compatible!)
      drift: 1.0,
      t: 0,
    };

    const planes = Array.from(worldEl.querySelectorAll("[data-z]")).map((el) => ({
      el,
      z: parseFloat(el.getAttribute("data-z") || "0"),
      baseX: parseFloat(el.getAttribute("data-x") || "0"),
      baseY: parseFloat(el.getAttribute("data-y") || "0"),
      baseScale: parseFloat(el.getAttribute("data-scale") || "1"),
      baseRot: parseFloat(el.getAttribute("data-rot") || "0"),
      noBlur: el.hasAttribute("data-no-blur"),
      extraFilter: el.getAttribute("data-filter") || "",
    }));

    function apply(timeSec) {
      const t = typeof timeSec === "number" ? timeSec : state.t;
      const d = state.drift;
      const dx = d * (Math.sin(t * o.driftSpeed) * o.driftAmpX + Math.sin(t * o.driftSpeed * 1.9 + 1.1) * (o.driftAmpX * 0.3));
      const dy = d * (Math.cos(t * o.driftSpeed * 0.8) * o.driftAmpY + Math.cos(t * o.driftSpeed * 1.7 + 0.5) * (o.driftAmpY * 0.25));
      const drz = d * Math.sin(t * o.driftSpeed * 0.55 + 0.4) * o.driftRot;

      // Real optical perspective distance from focal length (24mm = dramatic 680px wide; 135mm = compressed 3600px tele!)
      const fl = clamp(state.focalLengthMm || 50, 16, 200);
      if (rigEl && rigEl.classList && rigEl.classList.contains("ae-camera-rig")) {
        rigEl.style.perspective = `${(fl * 28.0).toFixed(0)}px`;
      }

      const netScale = state.scale * (state.zoom || 1.0);
      worldEl.style.transform =
        `translate3d(${(-state.x + dx).toFixed(2)}px, ${(-state.y + dy).toFixed(2)}px, ${(state.z).toFixed(2)}px) ` +
        `scale(${netScale.toFixed(4)}) ` +
        `rotateX(${(state.rx).toFixed(3)}deg) rotateY(${(state.ry).toFixed(3)}deg) rotateZ(${(state.rz + drz).toFixed(3)}deg)`;

      // True optical Circle-of-Confusion DoF factor: longer focal length & wider aperture (lower fStop) = stronger bokeh!
      const fStop = clamp(state.fStop || 2.8, 1.2, 16.0);
      const opticalBlurGain = clamp((fl / 50.0) * (2.4 / fStop) * state.aperture, 0, 2.2);

      for (let i = 0; i < planes.length; i++) {
        const p = planes[i];
        p.el.style.transform =
          `translate3d(${p.baseX}px, ${p.baseY}px, ${p.z}px) scale(${p.baseScale}) rotate(${p.baseRot}deg)`;
        if (!p.noBlur) {
          const dist = Math.abs(p.z - state.focusZ);
          const coc = smoothstep(o.dofBand, o.dofFalloff, dist);
          const blurPx = clamp(coc * o.maxBlur * opticalBlurGain, 0, o.maxBlur * 1.35);
          const f = blurPx > 0.14 ? `blur(${blurPx.toFixed(2)}px)` : "";
          p.el.style.filter = (p.extraFilter + " " + f).trim() || "none";
        }
      }
    }

    function bindClock(tl, totalDur) {
      tl.to(state, { t: totalDur, duration: totalDur, ease: "none", onUpdate: () => apply(state.t) }, 0);
      // Draw once more after ALL camera moves of this moment are set. The tween above runs first, so without this
      // the camera is one picture late, and wrong on the first picture after every jump (parallel rendering).
      const before = tl.eventCallback("onUpdate");
      tl.eventCallback("onUpdate", function () { if (typeof before === "function") before.apply(this, arguments); apply(state.t); });
      apply(0);
    }

    function moveTo(tl, target, startTime, duration, ease) {
      tl.to(state, Object.assign({ duration: duration || 1.6, ease: ease || "power2.inOut" }, target), startTime);
    }

    /** Transition smoothly to a real cinema lens shot preset (`wide_24mm`..`ecu_135mm`)! */
    function setLensShot(tl, presetName, overrides, startTime, duration, ease) {
      const preset = CINEMA_LENSES[presetName] || CINEMA_LENSES.medium_50mm;
      const tgt = Object.assign({}, preset, overrides || {});
      if (!duration || duration <= 0.01) {
        tl.set(state, tgt, startTime || 0);
      } else {
        tl.to(state, Object.assign({ duration, ease: ease || "power2.inOut" }, tgt), startTime || 0);
      }
    }

    /** True cinema optical rack-focus pull between Z depth planes! */
    function rackFocus(tl, toFocusZ, startTime, duration, ease) {
      tl.to(state, { focusZ: toFocusZ, duration: duration || 0.9, ease: ease || "power2.inOut" }, startTime || 0);
    }

    /** True Dolly-Zoom (Vertigo effect): focal length compresses while Z compensates! */
    function dollyZoom(tl, fromMm, toMm, zDelta, startTime, duration, ease) {
      const s = startTime || 0;
      const d = duration || 2.0;
      tl.fromTo(state, { focalLengthMm: fromMm }, { focalLengthMm: toMm, z: state.z + (zDelta || -120), duration: d, ease: ease || "sine.inOut" }, s);
    }

    return { state, planes, apply, bindClock, moveTo, setLensShot, rackFocus, dollyZoom, CINEMA_LENSES };
  }

  /**
   * Natural Cinema Editorial Cuts (NEVER fake one-take zoom-blur between unrelated locations!):
   *  - "cut"      : Crisp motivated straight cut on vocal breath (Hollywood documentary standard!)
   *  - "dissolve" : Gentle cinema cross-dissolve ONLY for genuine multi-year time jumps
   *  - "dip"      : Brief dramatic dip-through-black between major acts
   */
  function cinemaCut(tl, outEl, inEl, atTime, mode, dur) {
    const m = mode || "cut";
    if (m === "cut") {
      tl.set(inEl, { visibility: "visible", opacity: 1, scale: 1, x: 0, y: 0, filter: "none" }, atTime);
      tl.set(outEl, { visibility: "hidden", opacity: 0 }, atTime + 0.001);
    } else if (m === "dissolve") {
      const d = dur || 0.45;
      tl.set(inEl, { visibility: "visible", opacity: 0, scale: 1, x: 0, y: 0, filter: "none" }, Math.max(0, atTime - 0.01));
      tl.to(inEl, { opacity: 1, duration: d, ease: "power1.inOut" }, atTime);
      tl.to(outEl, { opacity: 0, duration: d, ease: "power1.inOut" }, atTime);
      tl.set(outEl, { visibility: "hidden" }, atTime + d + 0.02);
    } else if (m === "dip") {
      const d = dur || 0.50;
      tl.to(outEl, { opacity: 0, duration: d * 0.5, ease: "power2.in" }, atTime);
      tl.set(outEl, { visibility: "hidden" }, atTime + d * 0.52);
      tl.set(inEl, { visibility: "visible", opacity: 0, scale: 1, x: 0, y: 0, filter: "none" }, atTime + d * 0.48);
      tl.to(inEl, { opacity: 1, duration: d * 0.5, ease: "power2.out" }, atTime + d * 0.50);
    }
  }

  /**
   * One-Take Motivated Beat Transitions inside a multi-beat HyperFrames composition!
   * Modes:
   *  - "dolly-in"  : Outgoing beat zooms past the lens & blurs out while incoming zooms cleanly from Z-depth into focus
   *  - "dolly-out" : Outgoing beat recedes into depth while incoming pulls back smoothly into frame
   *  - "whip-left" : Outgoing whips left with motion stretch while incoming glides smoothly from right
   *  - "whip-right": Outgoing whips right while incoming glides smoothly from left
   *  - "whip-up"   : Outgoing pans upward while incoming rises seamlessly from below
   */
  function oneTakeTransition(tl, outEl, inEl, atTime, mode, dur) {
    const d = dur || 0.72;
    const m = mode || "dolly-in";
    tl.set(inEl, { visibility: "visible" }, Math.max(0, atTime - 0.02));

    if (m === "dolly-in") {
      tl.to(outEl, { scale: 1.55, opacity: 0, filter: "blur(12px)", duration: d * 0.78, ease: "power2.in" }, atTime);
      tl.set(outEl, { visibility: "hidden" }, atTime + d * 0.80);
      tl.fromTo(
        inEl,
        { scale: 0.74, opacity: 0, filter: "blur(9px)" },
        { scale: 1.0, opacity: 1, filter: "blur(0px)", duration: d, ease: "power3.out", immediateRender: false },
        atTime + d * 0.14
      );
    } else if (m === "dolly-out") {
      tl.to(outEl, { scale: 0.72, opacity: 0, filter: "blur(10px)", duration: d * 0.78, ease: "power2.in" }, atTime);
      tl.set(outEl, { visibility: "hidden" }, atTime + d * 0.80);
      tl.fromTo(
        inEl,
        { scale: 1.38, opacity: 0, filter: "blur(9px)" },
        { scale: 1.0, opacity: 1, filter: "blur(0px)", duration: d, ease: "power3.out", immediateRender: false },
        atTime + d * 0.14
      );
    } else if (m === "whip-left" || m === "whip-right" || m === "whip-up") {
      const dxOut = m === "whip-left" ? -1920 : m === "whip-right" ? 1920 : 0;
      const dyOut = m === "whip-up" ? -1080 : 0;
      tl.to(outEl, { x: dxOut, y: dyOut, opacity: 0.25, filter: "blur(10px)", duration: d, ease: "power3.inOut" }, atTime);
      tl.set(outEl, { visibility: "hidden" }, atTime + d + 0.02);
      tl.fromTo(
        inEl,
        { x: -dxOut, y: -dyOut, opacity: 0.35, filter: "blur(10px)" },
        { x: 0, y: 0, opacity: 1, filter: "blur(0px)", duration: d, ease: "power3.out", immediateRender: false },
        atTime
      );
    }
  }

  /**
   * Deterministic Natural-Physics & Old-Era Atmosphere Renderer (100% seek-safe!)
   * Supports layered presets in ONE crisp canvas pass:
   *  - dust    : golden vintage dust motes drifting in shaft of light
   *  - snow    : falling 1890s winter snow (Warsaw / Paris winter attic)
   *  - rain    : diagonal windswept storm rain streaks
   *  - steam   : turbulent rising cauldron/train steam plumes
   *  - radium  : luminous emerald-cyan ionizing motes & gentle glow aura
   *  - candle  : warm organic flickering oil-lamp / candlelight vignette pulse
   *  - sparks  : drifting golden embers / electrical sparks
   */
  function createEraPhysicsCanvas(canvasEl, layers) {
    const ctx = canvasEl.getContext("2d");
    const W = canvasEl.width || 1920;
    const H = canvasEl.height || 1080;

    function render(t) {
      ctx.clearRect(0, 0, W, H);
      for (let li = 0; li < layers.length; li++) {
        const cfg = layers[li];
        const type = cfg.type;
        const alpha = cfg.alpha !== undefined ? cfg.alpha : 1.0;
        if (alpha <= 0.005) continue;

        ctx.save();
        ctx.globalAlpha = alpha;

        if (type === "dust") {
          const count = cfg.count || 75;
          const color = cfg.color || "255, 224, 160";
          for (let i = 0; i < count; i++) {
            const x0 = hash(i * 3.1 + 1) * W;
            const y0 = hash(i * 5.7 + 2) * H;
            const spdX = (hash(i * 7.3) - 0.35) * 28;
            const spdY = -6 - hash(i * 11.1) * 18;
            const r = 1.2 + hash(i * 13.7) * 3.8;
            const x = ((x0 + t * spdX + Math.sin(t * 0.9 + i) * 22) % W + W) % W;
            const y = ((y0 + t * spdY + Math.cos(t * 0.7 + i) * 14) % H + H) % H;
            const tw = 0.35 + 0.65 * Math.abs(Math.sin(t * (0.8 + hash(i) * 1.4) + i));
            const g = ctx.createRadialGradient(x, y, 0, x, y, r * 3.2);
            g.addColorStop(0, `rgba(${color}, ${(0.75 * tw).toFixed(3)})`);
            g.addColorStop(1, `rgba(${color}, 0)`);
            ctx.fillStyle = g;
            ctx.beginPath();
            ctx.arc(x, y, r * 3.2, 0, Math.PI * 2);
            ctx.fill();
          }
        } else if (type === "snow") {
          const count = cfg.count || 110;
          for (let i = 0; i < count; i++) {
            const depth = 0.35 + hash(i * 2.3) * 0.85;
            const x0 = hash(i * 4.7 + 9) * W;
            const y0 = hash(i * 6.1 + 3) * H;
            const vy = (55 + hash(i * 9.2) * 85) * depth;
            const vx = -22 * depth + Math.sin(t * (1.2 + hash(i) * 1.4) + i) * 30 * depth;
            const x = ((x0 + t * vx) % W + W) % W;
            const y = ((y0 + t * vy) % H + H) % H;
            const r = (1.6 + hash(i * 12.1) * 3.6) * depth;
            ctx.fillStyle = `rgba(232, 240, 255, ${(0.35 + 0.45 * depth).toFixed(2)})`;
            ctx.beginPath();
            ctx.arc(x, y, r, 0, Math.PI * 2);
            ctx.fill();
          }
        } else if (type === "rain") {
          const count = cfg.count || 150;
          ctx.strokeStyle = cfg.color || "rgba(185, 215, 245, 0.36)";
          ctx.lineCap = "round";
          for (let i = 0; i < count; i++) {
            const depth = 0.45 + hash(i * 3.7) * 0.85;
            const x0 = hash(i * 8.1) * (W + 300);
            const y0 = hash(i * 5.3) * H;
            const vy = 780 * depth;
            const vx = -165 * depth;
            const x = ((x0 + t * vx) % (W + 300) + (W + 300)) % (W + 300) - 150;
            const y = ((y0 + t * vy) % H + H) % H;
            const len = 28 * depth;
            ctx.lineWidth = 1.1 * depth;
            ctx.beginPath();
            ctx.moveTo(x, y);
            ctx.lineTo(x - len * 0.21, y + len);
            ctx.stroke();
          }
        } else if (type === "steam") {
          const count = cfg.count || 28;
          const cx = cfg.cx !== undefined ? cfg.cx : W * 0.5;
          const cy = cfg.cy !== undefined ? cfg.cy : H * 0.72;
          const spread = cfg.spread || 260;
          const rise = cfg.rise || 520;
          const rgb = cfg.color || "220, 232, 242";
          for (let i = 0; i < count; i++) {
            const phase = (t * (0.22 + hash(i * 4.1) * 0.18) + hash(i * 9.7)) % 1.0;
            const x = cx + (hash(i * 3.3) - 0.5) * spread + Math.sin(phase * 5.0 + i) * 48 * phase;
            const y = cy - phase * rise;
            const r = (45 + hash(i * 6.7) * 55) * (0.55 + phase * 1.45);
            const a = Math.sin(phase * Math.PI) * (cfg.maxAlpha || 0.22);
            const g = ctx.createRadialGradient(x, y, 0, x, y, r);
            g.addColorStop(0, `rgba(${rgb}, ${a.toFixed(3)})`);
            g.addColorStop(1, `rgba(${rgb}, 0)`);
            ctx.fillStyle = g;
            ctx.beginPath();
            ctx.arc(x, y, r, 0, Math.PI * 2);
            ctx.fill();
          }
        } else if (type === "radium") {
          const cx = cfg.cx !== undefined ? cfg.cx : W * 0.5;
          const cy = cfg.cy !== undefined ? cfg.cy : H * 0.6;
          const radius = cfg.radius || 340;
          const pulse = 0.84 + 0.16 * Math.sin(t * 2.4) + 0.06 * Math.sin(t * 5.7);
          const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius * pulse);
          g.addColorStop(0, "rgba(72, 245, 200, 0.34)");
          g.addColorStop(0.45, "rgba(42, 210, 175, 0.14)");
          g.addColorStop(1, "rgba(18, 130, 110, 0)");
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.arc(cx, cy, radius * pulse, 0, Math.PI * 2);
          ctx.fill();

          const motes = cfg.count || 36;
          for (let i = 0; i < motes; i++) {
            const phase = (t * (0.18 + hash(i * 5.1) * 0.22) + hash(i * 8.3)) % 1.0;
            const ang = hash(i * 2.9) * Math.PI * 2 + Math.sin(t + i) * 0.3;
            const dist = 20 + phase * (radius * 0.95);
            const x = cx + Math.cos(ang) * dist * 0.85;
            const y = cy - phase * (radius * 0.85) + Math.sin(ang) * 28;
            const a = Math.sin(phase * Math.PI) * 0.85;
            const r = 1.8 + hash(i * 11.3) * 3.0;
            ctx.fillStyle = `rgba(110, 255, 218, ${a.toFixed(3)})`;
            ctx.beginPath();
            ctx.arc(x, y, r, 0, Math.PI * 2);
            ctx.fill();
          }
        } else if (type === "candle") {
          const cx = cfg.cx !== undefined ? cfg.cx : W * 0.36;
          const cy = cfg.cy !== undefined ? cfg.cy : H * 0.56;
          const radius = cfg.radius || 520;
          const flick = 0.88 + 0.08 * Math.sin(t * 7.3) + 0.05 * Math.sin(t * 13.7 + 1.2) + 0.03 * Math.cos(t * 21.1);
          const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius * flick);
          g.addColorStop(0, "rgba(255, 198, 108, 0.24)");
          g.addColorStop(0.5, "rgba(235, 138, 52, 0.09)");
          g.addColorStop(1, "rgba(180, 80, 20, 0)");
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.arc(cx, cy, radius * flick, 0, Math.PI * 2);
          ctx.fill();
        } else if (type === "sparks") {
          const count = cfg.count || 32;
          const cx = cfg.cx !== undefined ? cfg.cx : W * 0.5;
          const cy = cfg.cy !== undefined ? cfg.cy : H * 0.65;
          for (let i = 0; i < count; i++) {
            const phase = (t * (0.45 + hash(i * 3.1) * 0.4) + hash(i * 7.7)) % 1.0;
            const x = cx + (hash(i * 4.9) - 0.5) * 600 + Math.sin(phase * 6 + i) * 35;
            const y = cy - phase * 480;
            const a = Math.sin(phase * Math.PI) * 0.9;
            ctx.fillStyle = `rgba(255, 208, 112, ${a.toFixed(3)})`;
            ctx.beginPath();
            ctx.arc(x, y, 1.5 + hash(i * 9.1) * 2.5, 0, Math.PI * 2);
            ctx.fill();
          }
        }

        ctx.restore();
      }
    }

    return { render, layers };
  }

  /**
   * Subtle 12fps Character Living Loop (breathing + micro head bob + blink opacity)
   * keeps illustrated 2D characters alive on every frame without unnatural distortion.
   */
  function attachLivingCharacterMotion(tl, el, startTime, duration, opts) {
    const o = Object.assign({
      breathScaleY: 0.012,
      bobY: 3.5,
      swayDeg: 0.7,
      period: 3.4,
      transformOrigin: "50% 85%",
    }, opts || {});
    tl.set(el, { transformOrigin: o.transformOrigin }, Math.max(0, startTime - 0.01));
    const driver = { t: 0 };
    tl.to(driver, {
      t: duration,
      duration,
      ease: "none",
      onUpdate: () => {
        // Quantize to ~12fps stepped cinema cartoon cadence
        const qt = Math.floor(driver.t * 12) / 12;
        const ph = (qt / o.period) * Math.PI * 2;
        const sy = 1 + Math.sin(ph) * o.breathScaleY;
        const y = -Math.sin(ph) * o.bobY;
        const r = Math.sin(ph * 0.5 + 0.6) * o.swayDeg;
        el.style.transform = `translate3d(0px, ${y.toFixed(2)}px, 0px) scaleY(${sy.toFixed(4)}) rotate(${r.toFixed(2)}deg)`;
      },
    }, startTime);
  }

  global.OnurononAE = {
    createAE3DCamera,
    cinemaCut,
    oneTakeTransition,
    createEraPhysicsCanvas,
    attachLivingCharacterMotion,
  };
  global.OnurononAEDiorama = global.OnurononAE;
})(window);
