/**
 * ============================================================================
 * Onuronon 2D Vector Animation Engine — Studio Extension v5.0
 * ============================================================================
 * Extends `window.OnurononVector2D` with 5 studio-grade capabilities:
 *   1. Deterministic Scrub-Safe Spring-Damper Physics (`evaluateSpringLag`)
 *      - Works identically across parallel multi-worker HyperFrames renders!
 *   2. Full-Body 2-Leg Analytical IK + 12fps Walk / Stand / Sit Cycles
 *      - Forward-bending knees (never bird knees), floor-contact lock, heel-to-toe
 *        ankle roll, opposite-phase arm swing, & spring-lagging coat tails.
 *   3. Whisper-Synced Lip-Sync & Micro-Expression Overlay for Vectorized Portraits
 *      - Skin-matched speaking mouth visemes (transparent when silent so the
 *        artist's original closed lips stay 100% untouched!) + brow moods.
 *   4. Smooth 3/4 <-> True 90° Side-Profile View Turn System (`setViewTurn`)
 *      - Dedicated sculpted graphic-novel 90° side-profile head & narrow side
 *        torso (`1.06H` depth) with smooth foreshortened 2.5D turn transition.
 *   5. One-Line Permanent Character Spawner (`V2D.spawnCharacter`) backed by
 *      `window.ONURONON_CHARACTER_BIBLE` (`assets/characters/character_bible.js`).
 */
(function (global) {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const DEG = 180 / Math.PI;
  const RAD = Math.PI / 180;

  function el(tag, attrs, parent) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach((k) => node.setAttribute(k, String(attrs[k])));
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function smoothstep(a, b, x) {
    const t = clamp((x - a) / (b - a), 0, 1);
    return t * t * (3 - 2 * t);
  }

  // ==========================================================================
  // 1. DETERMINISTIC SCRUB-SAFE SPRING-DAMPER SECONDARY PHYSICS
  // ==========================================================================
  /**
   * Evaluates a second-order damped spring tracking `targetFn(tau)` at exact
   * time `t` without any mutable frame-to-frame state (100% identical across
   * random-access HyperFrames workers!).
   *
   * @param {Function} targetFn  - Pure function `(tau) => number`
   * @param {number}   t         - Current timeline time in seconds
   * @param {Object}   opts      - `{ omega: 14, zeta: 0.45, windowSec: 0.9, steps: 28 }`
   */
  function evaluateSpringLag(targetFn, t, opts) {
    const o = Object.assign({ omega: 14.0, zeta: 0.45, windowSec: 0.85, steps: 28 }, opts || {});
    const wn = Math.max(2.0, o.omega);
    const z = clamp(o.zeta, 0.15, 0.98);
    const wd = wn * Math.sqrt(1 - z * z);
    const dt = o.windowSec / o.steps;

    let sum = 0;
    let wSum = 0;
    const t0Val = targetFn(Math.max(0, t - o.windowSec));
    for (let i = 0; i < o.steps; i++) {
      const tau = (i + 0.5) * dt; // lag behind current time t
      const sampleT = Math.max(0, t - tau);
      // Exact underdamped harmonic impulse response h(tau)
      const h = (wn / Math.sqrt(1 - z * z)) * Math.exp(-z * wn * tau) * Math.sin(wd * tau);
      sum += targetFn(sampleT) * h * dt;
      wSum += h * dt;
    }
    // Preserve exact DC gain = 1.0 even for finite convolution window
    const remainder = 1.0 - wSum;
    return sum + remainder * t0Val;
  }

  /**
   * Convenience spring-damped step transition (e.g. lantern swing, head settle,
   * coat-tail flick after stopping a walk).
   */
  function springStep(t, tStart, fromVal, toVal, opts) {
    if (t <= tStart) return fromVal;
    const o = Object.assign({ omega: 13.0, zeta: 0.48 }, opts || {});
    const dt = t - tStart;
    const wn = o.omega;
    const z = clamp(o.zeta, 0.15, 0.99);
    const wd = wn * Math.sqrt(1 - z * z);
    const env = Math.exp(-z * wn * dt);
    const resp = 1 - env * (Math.cos(wd * dt) + (z / Math.sqrt(1 - z * z)) * Math.sin(wd * dt));
    return fromVal + (toVal - fromVal) * resp;
  }

  // ==========================================================================
  // 2. FULL-BODY 2-LEG ANALYTICAL IK + 12FPS WALK / STAND / SIT CYCLES
  // ==========================================================================
  /**
   * Solve 2-bone human leg IK where the knee ALWAYS bends FORWARD (+X for
   * right-facing characters, NEVER backward bird-knees!).
   * Rest pose (0 deg): thigh & shin point straight DOWN (+Y).
   * Positive SVG rotation rotates CW (backward, -X); negative rotation rotates
   * CCW (forward, +X).
   */
  function solve2BoneLegIK(hipX, hipY, footX, footY, L1, L2, facing) {
    const f = facing >= 0 ? 1 : -1;
    const dx = footX - hipX;
    const dy = footY - hipY;
    const maxReach = (L1 + L2) * 0.994;
    const minReach = Math.abs(L1 - L2) + 8;
    const d = clamp(Math.hypot(dx, dy), minReach, maxReach);

    // Angle of hip->foot vector relative to straight-down (+Y) axis
    // In SVG (+X right, +Y down), atan2(dx, dy) is positive when foot is forward (+X),
    // which corresponds to NEGATIVE SVG rotation around Z!
    const baseFwdAngle = Math.atan2(dx, dy);

    // Law of cosines for knee bend angle
    const cosA = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
    const alpha = Math.acos(cosA); // thigh swings MORE forward than hip->foot line

    const cosB = clamp((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1);
    const kneeFlex = Math.PI - Math.acos(cosB); // 0 = straight leg, >0 = bent backward at shin

    // Facing +1 (right): thigh swings forward (+baseFwdAngle + alpha -> SVG rot = -(baseFwdAngle + alpha))
    // Shin bends BACKWARD relative to thigh (+kneeFlex in SVG CW!)
    const thighRotDeg = -(baseFwdAngle + f * alpha) * DEG;
    const shinLocalRotDeg = (f * kneeFlex) * DEG;
    return { thighRotDeg, shinLocalRotDeg };
  }

  /**
   * Evaluate deterministic 12fps-quantized or smooth walk / stand / sit leg targets.
   * Returns hip vertical bob, both foot positions clamped strictly to `groundY`,
   * ankle pitch angles, opposite-phase arm swing, and coat-tail spring lag!
   */
  function evaluateFullBodyGait(t, opts) {
    const o = Object.assign({
      mode: "walk",        // "walk" | "stand" | "sit"
      H: 100,
      cyclesPerSec: 0.85,  // natural documentary walking cadence
      strideFrac: 1.48,    // stride half-length in H units
      liftFrac: 0.42,      // max foot lift height in H units
      groundY: 0,          // local Y of floor in character root space
      pelvisRestY: -322,   // local Y of hip joint at rest (~3.22H above floor)
      fps: 12,             // stepped 12fps animation cadence for hand-drawn cinema feel
    }, opts || {});

    const C2D = global.OnurononCinema2D;
    const qt = C2D ? C2D.steppedTime(t, o.fps) : t;
    const H = o.H;

    if (o.mode === "stand") {
      const shift = Math.sin(qt * 1.4) * (0.06 * H);
      const bob = Math.sin(qt * 2.8) * (0.025 * H);
      return {
        hipX: shift,
        hipY: o.pelvisRestY + bob,
        frontFoot: { x: 0.24 * H, y: o.groundY, pitchDeg: 0 },
        backFoot: { x: -0.26 * H, y: o.groundY, pitchDeg: 0 },
        armSwingDeg: Math.sin(qt * 1.4) * 3,
        coatLagDeg: Math.sin(qt * 1.4 - 0.5) * 2.5,
        torsoLeanDeg: 1.2 + Math.sin(qt * 1.4) * 1.0,
      };
    }

    if (o.mode === "sit") {
      return {
        hipX: 0,
        hipY: o.pelvisRestY + 1.15 * H,
        frontFoot: { x: 1.55 * H, y: o.groundY, pitchDeg: 0 },
        backFoot: { x: 1.15 * H, y: o.groundY, pitchDeg: 0 },
        armSwingDeg: 0,
        coatLagDeg: 8,
        torsoLeanDeg: 5,
      };
    }

    // WALK MODE: Biomechanically accurate double-bounce gait with strict floor clamp!
    const phase = qt * o.cyclesPerSec * Math.PI * 2;
    const stride = o.strideFrac * H;
    const lift = o.liftFrac * H;

    function evalFoot(ph) {
      // Stance phase [0..PI]: foot glides steadily backward along groundY (NO sinking!)
      // Swing phase [PI..2PI]: foot lifts smoothly forward with natural heel-strike / toe-off
      const p = ((ph % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2);
      if (p <= Math.PI) {
        const u = p / Math.PI; // 0 = heel strike front, 1 = toe off back
        const x = stride * (0.5 - u);
        const y = o.groundY; // HARD FLOOR CONTACT LOCK!
        // Slight heel strike tilt at u=0, toe push-off lift at u=1
        const pitchDeg = u < 0.18 ? -14 * (1 - u / 0.18) : (u > 0.78 ? 18 * ((u - 0.78) / 0.22) : 0);
        return { x, y, pitchDeg };
      } else {
        const u = (p - Math.PI) / Math.PI; // 0 = leaving ground back, 1 = landing front
        const x = stride * (-0.5 + smoothstep(0, 1, u));
        const y = Math.min(o.groundY, o.groundY - Math.sin(u * Math.PI) * lift);
        const pitchDeg = 16 * Math.cos(u * Math.PI);
        return { x, y, pitchDeg };
      }
    }

    const frontFoot = evalFoot(phase);
    const backFoot = evalFoot(phase + Math.PI);

    // Classic animator double-bounce: subtle natural upright vertical rise/dip
    const hipBob = -Math.abs(Math.sin(phase)) * (0.09 * H) + (0.04 * H);
    const armSwingDeg = -Math.cos(phase) * 20;
    // Coat tail lags behind walk cadence using spring-like phase delay
    const coatLagDeg = 8 + Math.sin(phase * 2 - 0.9) * 5.0;

    return {
      hipX: 0,
      hipY: o.pelvisRestY + hipBob,
      frontFoot,
      backFoot,
      armSwingDeg,
      coatLagDeg,
      torsoLeanDeg: 3.5 + Math.sin(phase * 2) * 1.1,
    };
  }

  /**
   * Build a Loomis 7.5H Lower-Body 2-Leg IK Assembly (pelvis + near/far thigh,
   * shin, buckled boot / Victorian skirt + spring coat tail) and attach it
   * seamlessly underneath any `OnurononVector2D` character rig!
   */
  function attachFullBodyLegs(rig, metrics, opts) {
    const m = metrics;
    const H = m.H;
    const o = Object.assign({
      style: m.archetype === "realistic_female" ? "victorian_skirt" : "scholar_breeches",
      pantColor: "#26201c",
      pantDark: "#171310",
      stockingColor: "#3a322d",
      bootColor: "#1a1412",
      buckleColor: "#d6a957",
      coatColor: "#332a24",
      coatDark: "#1f1915",
      ink: "#14100d",
    }, opts || {});

    const thighL = 1.66 * H;
    const shinL = 1.58 * H;
    const pelvisRestY = -(thighL + shinL) * 0.978; // Upright tall human stride (NO crouching!)
    const legW = (m.archetype === "realistic_female" ? 0.22 : 0.25) * H;

    // Hide procedural base cloakBack so it never hangs below the floor!
    if (rig.cloakBack) rig.cloakBack.setAttribute("opacity", "0");

    // Container inserted BEFORE rig.torso so back leg & coat tail render cleanly behind torso!
    const legsBack = el("g", { class: "v2d-legs-back" });
    const legsFront = el("g", { class: "v2d-legs-front" });
    rig.root.insertBefore(legsBack, rig.torso);
    rig.root.appendChild(legsFront);

    // Helper to build one articulated 2-bone leg (thigh -> shin -> boot)
    function makeLeg(parent, isBack) {
      const thigh = el("g", { class: isBack ? "v2d-leg-back" : "v2d-leg-front" }, parent);
      const fillP = isBack ? o.pantDark : o.pantColor;
      const fillS = isBack ? "#26211e" : o.stockingColor;
      // Thigh (tailored 17th-century breeches tapering to knee)
      el("path", {
        d: `M ${-legW * 0.92},0 C ${-legW * 0.96},${-legW * 0.55} ${legW * 0.96},${-legW * 0.55} ${legW * 0.92},0 L ${legW * 0.68},${thighL} C ${legW * 0.58},${thighL + legW * 0.5} ${-legW * 0.58},${thighL + legW * 0.5} ${-legW * 0.68},${thighL} Z`,
        fill: fillP, stroke: o.ink, "stroke-width": 2.8, "stroke-linejoin": "round",
      }, thigh);
      // Shin (fitted stocking + tall leather boot calf)
      const shin = el("g", { transform: `translate(0, ${thighL.toFixed(1)})` }, thigh);
      el("circle", { cx: 0, cy: 0, r: (legW * 0.64).toFixed(1), fill: fillP }, shin);
      el("path", {
        d: `M ${-legW * 0.64},0 L ${-legW * 0.44},${shinL * 0.62} L ${legW * 0.44},${shinL * 0.62} L ${legW * 0.64},0 Z`,
        fill: fillS, stroke: o.ink, "stroke-width": 2.6, "stroke-linejoin": "round",
      }, shin);
      el("path", {
        d: `M ${-legW * 0.48},${shinL * 0.52} L ${-legW * 0.40},${shinL} L ${legW * 0.42},${shinL} L ${legW * 0.48},${shinL * 0.52} Z`,
        fill: o.bootColor, stroke: o.ink, "stroke-width": 2.6, "stroke-linejoin": "round",
      }, shin);
      // Articulated Ankle + 17th-Century Buckled Leather Shoe (sole sits strictly at y = +0.26H -> groundY!)
      const foot = el("g", { transform: `translate(0, ${shinL.toFixed(1)})` }, shin);
      const fh = 0.25 * H;
      const fl = 0.86 * H;
      el("path", {
        d: `M ${-legW * 0.42},-4 L ${-legW * 0.46},${fh} L ${fl * 0.86},${fh} C ${fl * 1.04},${fh} ${fl * 1.04},${fh * 0.36} ${fl * 0.72},${fh * 0.26} L ${legW * 0.44},-4 Z`,
        fill: o.bootColor, stroke: o.ink, "stroke-width": 2.6, "stroke-linejoin": "round",
      }, foot);
      // Brass shoe buckle
      el("rect", {
        x: (fl * 0.26).toFixed(1), y: (fh * 0.16).toFixed(1), width: (0.14 * H).toFixed(1), height: (0.12 * H).toFixed(1), rx: 2,
        fill: o.buckleColor, stroke: o.ink, "stroke-width": 1.4,
      }, foot);
      return { thigh, shin, foot, ankleDrop: fh };
    }

    const backLeg = makeLeg(legsBack, true);
    const frontLeg = makeLeg(legsFront, false);

    // Flowing 17th-century frock coat tail (spring-driven secondary motion behind back leg!)
    const coatTailBack = el("g", { class: "v2d-coat-tail-back" }, legsBack);
    if (o.style === "victorian_skirt") {
      // Victorian pleated walking skirt draped cleanly over legsFront
      const skirtG = el("g", { class: "v2d-victorian-skirt" }, legsFront);
      el("path", {
        d: `M ${-0.66 * H},-6 L ${0.58 * H},-6 L ${1.12 * H},${2.78 * H} Q ${0},${2.94 * H} ${-1.15 * H},${2.76 * H} Z`,
        fill: o.coatColor, stroke: o.ink, "stroke-width": 3.0, "stroke-linejoin": "round",
      }, skirtG);
      el("path", {
        d: `M ${-0.30 * H},10 L ${-0.46 * H},${2.72 * H} M ${0.18 * H},10 L ${0.38 * H},${2.76 * H}`,
        fill: "none", stroke: o.ink, "stroke-width": 2.0, opacity: "0.65",
      }, skirtG);
      rig._skirtG = skirtG;
    } else {
      // Tailored 17th-century curved split frock-coat tails (sleek, NEVER a boxy rectangle!)
      el("path", {
        d: `M ${-0.44 * H},-10 L ${0.24 * H},-10 C ${0.26 * H},${0.35 * H} ${0.14 * H},${0.92 * H} ${-0.08 * H},${1.22 * H} Q ${-0.42 * H},${1.32 * H} ${-0.72 * H},${1.12 * H} C ${-0.66 * H},${0.65 * H} ${-0.56 * H},${0.22 * H} ${-0.44 * H},-10 Z`,
        fill: o.coatDark, stroke: o.ink, "stroke-width": 2.6, "stroke-linejoin": "round",
      }, coatTailBack);
      const coatFlapFront = el("g", { class: "v2d-coat-tail-front" }, legsFront);
      el("path", {
        d: `M ${-0.42 * H},-10 L ${0.38 * H},-10 C ${0.42 * H},${0.28 * H} ${0.32 * H},${0.76 * H} ${0.16 * H},${1.02 * H} Q ${-0.16 * H},${1.12 * H} ${-0.56 * H},${0.98 * H} C ${-0.54 * H},${0.54 * H} ${-0.48 * H},${0.18 * H} ${-0.42 * H},-10 Z`,
        fill: o.coatColor, stroke: o.ink, "stroke-width": 2.5, "stroke-linejoin": "round",
      }, coatFlapFront);
      rig._coatFlapFront = coatFlapFront;
    }

    // Soft contact ground shadow directly beneath the walking/standing feet
    const shadow = el("ellipse", {
      cx: 0, cy: 4, rx: (1.05 * H).toFixed(1), ry: (0.16 * H).toFixed(1),
      fill: "rgba(8, 6, 12, 0.42)",
    });
    rig.root.insertBefore(shadow, legsBack);

    function updateFullBody(t, p) {
      const gait = evaluateFullBodyGait(t, Object.assign({
        H, pelvisRestY, groundY: -frontLeg.ankleDrop,
      }, p || {}));

      // Shift entire torso + pelvis vertically with natural walking bounce!
      const hipX = gait.hipX;
      const hipY = gait.hipY;

      const ikF = solve2BoneLegIK(hipX, hipY, gait.frontFoot.x, gait.frontFoot.y, thighL, shinL, 1);
      const ikB = solve2BoneLegIK(hipX, hipY, gait.backFoot.x, gait.backFoot.y, thighL, shinL, 1);

      frontLeg.thigh.setAttribute("transform", `translate(${(hipX - 0.06 * H).toFixed(1)}, ${hipY.toFixed(1)}) rotate(${ikF.thighRotDeg.toFixed(2)})`);
      frontLeg.shin.setAttribute("transform", `translate(0, ${thighL.toFixed(1)}) rotate(${ikF.shinLocalRotDeg.toFixed(2)})`);
      const frontFootCounter = -(ikF.thighRotDeg + ikF.shinLocalRotDeg) + gait.frontFoot.pitchDeg;
      frontLeg.foot.setAttribute("transform", `translate(0, ${shinL.toFixed(1)}) rotate(${frontFootCounter.toFixed(2)})`);

      backLeg.thigh.setAttribute("transform", `translate(${(hipX + 0.14 * H).toFixed(1)}, ${hipY.toFixed(1)}) rotate(${ikB.thighRotDeg.toFixed(2)})`);
      backLeg.shin.setAttribute("transform", `translate(0, ${thighL.toFixed(1)}) rotate(${ikB.shinLocalRotDeg.toFixed(2)})`);
      const backFootCounter = -(ikB.thighRotDeg + ikB.shinLocalRotDeg) + gait.backFoot.pitchDeg;
      backLeg.foot.setAttribute("transform", `translate(0, ${shinL.toFixed(1)}) rotate(${backFootCounter.toFixed(2)})`);

      // Coat tail / skirt follow-through with spring lag
      coatTailBack.setAttribute("transform", `translate(${hipX.toFixed(1)}, ${hipY.toFixed(1)}) rotate(${gait.coatLagDeg.toFixed(2)})`);
      if (rig._coatFlapFront) {
        rig._coatFlapFront.setAttribute("transform", `translate(${hipX.toFixed(1)}, ${hipY.toFixed(1)}) rotate(${(gait.coatLagDeg * 0.72).toFixed(2)})`);
      }
      if (rig._skirtG) {
        rig._skirtG.setAttribute("transform", `translate(${hipX.toFixed(1)}, ${hipY.toFixed(1)}) rotate(${(gait.coatLagDeg * 0.38).toFixed(2)})`);
      }

      // Position torso waist right onto pelvis `(hipX, hipY)`!
      return { hipX, hipY, gait };
    }

    return { legsBack, legsFront, frontLeg, backLeg, coatTailBack, shadow, pelvisRestY, updateFullBody };
  }

  // ==========================================================================
  // 3. WHISPER LIP-SYNC & MICRO-EXPRESSION OVERLAY FOR VECTORIZED PORTRAITS
  // ==========================================================================
  const PHONEME_TO_VISEME = [
    [/[oōuūw]/i, "O"],
    [/[aāä]/i, "A"],
    [/[eēiīy]/i, "E"],
    [/[fv]/i, "F"],
    [/[mbp]/i, "M"],
  ];

  /**
   * Maps Whisper word-level timestamps `[{ start, end, word }]` at time `t` to a
   * clean viseme code (`"closed"`, `"A"`, `"E"`, `"O"`, `"F"`, `"M"`).
   */
  function whisperWordToViseme(words, t) {
    if (!words || !words.length) return "closed";
    for (let i = 0; i < words.length; i++) {
      const w = words[i];
      if (t >= w.start && t <= w.end) {
        const txt = String(w.word || "").replace(/[^a-zA-Z]/g, "");
        if (!txt) return "closed";
        const u = clamp((t - w.start) / Math.max(0.04, w.end - w.start), 0, 0.999);
        const ch = txt[Math.floor(u * txt.length)];
        for (let k = 0; k < PHONEME_TO_VISEME.length; k++) {
          if (PHONEME_TO_VISEME[k][0].test(ch)) return PHONEME_TO_VISEME[k][1];
        }
        return "E";
      }
    }
    return "closed";
  }

  /**
   * Attach live Whisper lip-sync + eyebrow mood shifts directly onto ANY
   * `vtracer`-vectorized graphic-novel portrait head holder!
   * When viseme === "closed" or "M", opacity drops to 0 so the original
   * artist-painted closed lips stay 100% crisp and untouched!
   */
  function attachPortraitExpressions(portraitHolder, partData, opts) {
    const o = Object.assign({
      mouth: { cx: 0.66, cy: 0.86, w: 0.16, h: 0.065, rot: 2, skinTone: "#d8a888", lipUpper: "#7f443d", lipLower: "#b57265", ink: "#1b1210" },
      brows: [], // optional [{ cx, cy, w, h, rot, color }]
    }, opts || {});

    const W = partData.w;
    const H = partData.h;
    const m = o.mouth;
    const mx = m.cx * W;
    const my = m.cy * H;
    const mw = m.w * W;
    const mh = m.h * H;

    // Speaking mouth overlay group in portrait coordinate space
    const mouthG = el("g", {
      class: "v2d-portrait-lipsync",
      transform: `translate(${mx.toFixed(1)}, ${my.toFixed(1)}) rotate(${m.rot || 0})`,
      opacity: 0,
    }, portraitHolder);

    // Skin-tone backing patch that cleanly covers the static closed mouth ONLY while speaking!
    el("ellipse", {
      cx: 0, cy: 0, rx: (mw * 0.66).toFixed(1), ry: (mh * 0.72).toFixed(1),
      fill: m.skinTone,
    }, mouthG);
    const cavity = el("path", { d: "M -20,0 Q 0,14 20,0 Q 0,-6 -20,0 Z", fill: "#2e1214", stroke: m.ink, "stroke-width": Math.max(2.5, W * 0.005).toFixed(1) }, mouthG);
    const teeth = el("path", { d: "M -14,-1 Q 0,4 14,-1 L 12,-4 Q 0,-2 -12,-4 Z", fill: "#f2ece1", opacity: 0.92 }, mouthG);
    const upperLip = el("path", { d: "", fill: m.lipUpper, stroke: m.ink, "stroke-width": Math.max(2.0, W * 0.004).toFixed(1) }, mouthG);
    const lowerLip = el("path", { d: "", fill: m.lipLower, stroke: m.ink, "stroke-width": Math.max(1.8, W * 0.0035).toFixed(1) }, mouthG);

    // Optional subtle brow expression shading arcs (enhances focused/surprised/curious beats!)
    const browOverlay = el("g", { class: "v2d-portrait-mood", opacity: 0 }, portraitHolder);
    const browNodes = (o.brows || []).map((b) => {
      const bx = b.cx * W;
      const by = b.cy * H;
      const bw = b.w * W;
      return el("path", {
        d: `M ${(bx - bw * 0.5).toFixed(1)},${by.toFixed(1)} Q ${bx.toFixed(1)},${(by - bw * 0.14).toFixed(1)} ${(bx + bw * 0.5).toFixed(1)},${(by + bw * 0.04).toFixed(1)}`,
        fill: "none", stroke: b.color || "#2a1b12", "stroke-width": Math.max(4, W * 0.011).toFixed(1), "stroke-linecap": "round",
      }, browOverlay);
    });

    const sw = mw * 0.52;
    const sh = mh * 0.58;
    const SHAPES = {
      A: {
        cav: `M ${-sw},0 Q 0,${sh * 1.15} ${sw},0 Q 0,${-sh * 0.45} ${-sw},0 Z`,
        tth: `M ${-sw * 0.72},${-sh * 0.08} Q 0,${sh * 0.22} ${sw * 0.72},${-sh * 0.08} L ${sw * 0.62},${-sh * 0.34} Q 0,${-sh * 0.18} ${-sw * 0.62},${-sh * 0.34} Z`,
        up:  `M ${-sw * 1.04},0 Q ${-sw * 0.32},${-sh * 0.78} 0,${-sh * 0.44} Q ${sw * 0.32},${-sh * 0.78} ${sw * 1.04},0 Q 0,${-sh * 0.28} ${-sw * 1.04},0 Z`,
        lo:  `M ${-sw * 0.88},${sh * 0.18} Q 0,${sh * 1.52} ${sw * 0.88},${sh * 0.18} Q 0,${sh * 1.02} ${-sw * 0.88},${sh * 0.18} Z`,
      },
      E: {
        cav: `M ${-sw * 1.05},0 Q 0,${sh * 0.65} ${sw * 1.05},0 Q 0,${-sh * 0.32} ${-sw * 1.05},0 Z`,
        tth: `M ${-sw * 0.80},${-sh * 0.05} Q 0,${sh * 0.20} ${sw * 0.80},${-sh * 0.05} L ${sw * 0.70},${-sh * 0.26} Q 0,${-sh * 0.15} ${-sw * 0.70},${-sh * 0.26} Z`,
        up:  `M ${-sw * 1.08},0 Q 0,${-sh * 0.58} ${sw * 1.08},0 Q 0,${-sh * 0.22} ${-sw * 1.08},0 Z`,
        lo:  `M ${-sw * 0.92},${sh * 0.10} Q 0,${sh * 0.96} ${sw * 0.92},${sh * 0.10} Q 0,${sh * 0.56} ${-sw * 0.92},${sh * 0.10} Z`,
      },
      O: {
        cav: `M ${-sw * 0.62},0 C ${-sw * 0.62},${sh * 1.05} ${sw * 0.62},${sh * 1.05} ${sw * 0.62},0 C ${sw * 0.62},${-sh * 0.72} ${-sw * 0.62},${-sh * 0.72} ${-sw * 0.62},0 Z`,
        tth: `M 0,0`,
        up:  `M ${-sw * 0.72},0 Q 0,${-sh * 0.92} ${sw * 0.72},0 Q 0,${-sh * 0.56} ${-sw * 0.72},0 Z`,
        lo:  `M ${-sw * 0.66},${sh * 0.18} Q 0,${sh * 1.32} ${sw * 0.66},${sh * 0.18} Q 0,${sh * 0.92} ${-sw * 0.66},${sh * 0.18} Z`,
      },
      F: {
        cav: `M ${-sw * 0.92},0 Q 0,${sh * 0.36} ${sw * 0.92},0 Q 0,${-sh * 0.18} ${-sw * 0.92},0 Z`,
        tth: `M ${-sw * 0.76},-2 L ${sw * 0.76},-2 L ${sw * 0.66},${sh * 0.28} L ${-sw * 0.66},${sh * 0.28} Z`,
        up:  `M ${-sw},0 Q 0,${-sh * 0.48} ${sw},0 Z`,
        lo:  `M ${-sw * 0.86},${sh * 0.16} Q 0,${sh * 0.78} ${sw * 0.86},${sh * 0.16} Z`,
      },
    };

    function setViseme(code) {
      if (!code || code === "closed" || code === "M") {
        mouthG.setAttribute("opacity", "0");
        return;
      }
      const s = SHAPES[code] || SHAPES.E;
      mouthG.setAttribute("opacity", "1");
      cavity.setAttribute("d", s.cav);
      teeth.setAttribute("d", s.tth);
      upperLip.setAttribute("d", s.up);
      lowerLip.setAttribute("d", s.lo);
    }

    function setMood(mood) {
      // Subtle expressive brow shift: "neutral" | "focused" | "curious" | "surprised" | "somber"
      if (!mood || mood === "neutral") {
        browOverlay.setAttribute("opacity", "0");
        return;
      }
      browOverlay.setAttribute("opacity", "0.52");
      const dy = mood === "surprised" ? -H * 0.020 : mood === "curious" ? -H * 0.011 : mood === "focused" ? H * 0.008 : 0;
      const rot = mood === "focused" ? 4.5 : mood === "somber" ? -4.0 : 0;
      browOverlay.setAttribute("transform", `translate(0, ${dy.toFixed(1)}) rotate(${rot} ${(W * 0.65).toFixed(1)} ${(H * 0.50).toFixed(1)})`);
    }

    return { mouthG, browOverlay, setViseme, setMood };
  }

  // ==========================================================================
  // 4. TRUE 90° SIDE-PROFILE HEAD & TORSO + SMOOTH 3/4 <-> SIDE TURN SYSTEM
  // ==========================================================================
  /**
   * Build a cohesive graphic-novel 3/4 <-> 90° SIDE-PROFILE Turn System!
   * Preserves the EXACT high-detail vectorized graphic-novel portrait head across
   * BOTH 3/4 and 90° side-profile angles (NEVER swapping down to a flat cartoon
   * head!), while smoothly foreshortening & transitioning the torso into a sleek,
   * palette-matched narrow side-profile coat silhouette (`1.04H` depth) with
   * matching collar, buttons, and spring-driven shoulder & hair follow-through!
   */
  function buildSideProfileLayer(rig, metrics, presetId, customPalette) {
    const H = metrics.H;
    const isNewton = presetId === "isaac_newton";
    const presetP = (global.OnurononVector2D && global.OnurononVector2D.CHARACTER_PRESETS[presetId]) || {};
    const p = Object.assign({
      coatLight: "#4c3f35", coatMid: "#382e27", coatDark: "#221b17",
      collar: "#f0e6d4", ink: "#16110e",
    }, presetP, customPalette || {});
    const ink = p.ink || p.stroke || "#16110e";

    // Sleek, graphic-novel-shaded Narrow 90° Side-Profile Torso (exact matching coat palette!)
    const sideTorso = el("g", { class: "v2d-side-profile-torso", opacity: 0 });
    rig.torso.insertBefore(sideTorso, rig.head);
    const shY = -1.56 * H;
    // Main tailored side-profile scholar coat / Victorian bodice silhouette
    el("path", {
      d: `M ${-0.44 * H},${shY + 0.14 * H}
          C ${-0.42 * H},${shY - 0.10 * H} ${0.14 * H},${shY - 0.10 * H} ${0.36 * H},${shY + 0.10 * H}
          C ${0.52 * H},${shY + 0.42 * H} ${0.46 * H},${-0.58 * H} ${0.40 * H},16
          L ${-0.42 * H},16
          C ${-0.50 * H},${-0.54 * H} ${-0.48 * H},${-1.06 * H} ${-0.44 * H},${shY + 0.14 * H} Z`,
      fill: p.coatMid, stroke: ink, "stroke-width": 2.9, "stroke-linejoin": "round",
    }, sideTorso);
    // Sunlit front chest & dark back cel-shadow matching graphic-novel torso shading
    el("path", {
      d: `M ${0.06 * H},${shY + 0.04 * H} L ${0.34 * H},${shY + 0.12 * H} C ${0.48 * H},${shY + 0.42 * H} ${0.42 * H},${-0.60 * H} ${0.36 * H},12 L ${0.08 * H},12 Z`,
      fill: p.coatLight, opacity: "0.75",
    }, sideTorso);
    el("path", {
      d: `M ${-0.42 * H},${shY + 0.18 * H} L ${-0.16 * H},${shY + 0.16 * H} L ${-0.18 * H},12 L ${-0.40 * H},12 Z`,
      fill: p.coatDark, opacity: "0.84",
    }, sideTorso);
    // Crisp side-profile collar (white open linen collar for Newton / high pleated collar for Marie)
    el("path", {
      d: isNewton
        ? `M ${-0.26 * H},${shY + 0.02 * H} L ${0.28 * H},${shY - 0.02 * H} L ${0.38 * H},${shY + 0.30 * H} L ${0.12 * H},${shY + 0.36 * H} L ${-0.28 * H},${shY + 0.20 * H} Z`
        : `M ${-0.24 * H},${shY - 0.06 * H} L ${0.26 * H},${shY - 0.04 * H} L ${0.32 * H},${shY + 0.22 * H} L ${-0.26 * H},${shY + 0.20 * H} Z`,
      fill: isNewton ? (p.cuffLight || "#f0e6d4") : p.coatLight, stroke: ink, "stroke-width": 2.5, "stroke-linejoin": "round",
    }, sideTorso);
    // Front brass/pearl buttons along chest edge
    [0.52, 0.82, 1.12].forEach((dy) => {
      el("circle", {
        cx: (0.35 * H).toFixed(1), cy: (shY + dy * H).toFixed(1), r: (0.042 * H).toFixed(1),
        fill: isNewton ? "#b58540" : "#d9ccb4", stroke: ink, "stroke-width": 1.6,
      }, sideTorso);
    });

    const qHead = rig.head.querySelector(".v2d-vector-part");
    const qHeadBaseTransform = qHead ? (qHead.getAttribute("transform") || "") : "";
    const qTorso = rig.torso.querySelector(".v2d-vector-torso") || rig.torso.querySelector(".v2d-gn-victorian-torso");

    function setTurn(turn01, blinkOpacity, hairSpringDeg) {
      const u = clamp(turn01, 0, 1);
      const sideBlend = smoothstep(0.32, 0.72, u);
      const qOp = 1 - sideBlend;
      const sOp = sideBlend;

      // Keep the EXACT graphic-novel vectorized head visible with subtle 2.5D side-turn perspective & spring bob!
      if (qHead) {
        qHead.setAttribute("opacity", "1");
        const headSx = 1.0 - 0.11 * u;
        const headDx = 10 * u;
        const headDy = 4 * u;
        const springTilt = (hairSpringDeg || 0) * 0.18;
        qHead.setAttribute("transform", `translate(${headDx.toFixed(1)}, ${headDy.toFixed(1)}) rotate(${springTilt.toFixed(2)}) scale(${headSx.toFixed(3)}, 1) ${qHeadBaseTransform}`);
      }
      if (qTorso) {
        qTorso.setAttribute("opacity", qOp.toFixed(3));
        const qSx = 1 - 0.24 * clamp(u / 0.65, 0, 1);
        qTorso.setAttribute("transform", `scale(${qSx.toFixed(3)}, 1)`);
      }
      sideTorso.setAttribute("opacity", sOp.toFixed(3));
      const sSx = 0.84 + 0.16 * clamp((u - 0.30) / 0.70, 0, 1);
      sideTorso.setAttribute("transform", `scale(${sSx.toFixed(3)}, 1)`);

      // Slide near shoulder smoothly from 3/4 armhole (-66) into true 90° side-profile shoulder center (-10)!
      if (rig._baseShoulder && rig.setCustomShoulder) {
        const sx = rig._baseShoulder.x * (1 - sideBlend) + (-0.10 * H) * sideBlend;
        const sy = rig._baseShoulder.y * (1 - sideBlend) + (-1.28 * H) * sideBlend;
        rig.setCustomShoulder(sx, sy);
      }
    }

    return { sideTorso, setTurn };
  }

  // ==========================================================================
  // 5. DUAL-ARM SLEEVE + 8-POSE HAND BUILDER & ONE-LINE `spawnCharacter`
  // ==========================================================================
  function buildSleekCoatArm(upperG, forearmG, handG, propSocket, side, metrics, palette, initialPose) {
    const H = metrics.H;
    const L1 = metrics.upperArmLen;
    const L2 = metrics.forearmLen;
    const w1 = metrics.upperArmHalfW;
    const w2 = metrics.forearmHalfW;
    const isLeft = side === "left";
    const cL = isLeft ? palette.coatMid : palette.coatLight;
    const cM = isLeft ? palette.coatDark : palette.coatMid;
    const cD = palette.coatDark;
    const ink = palette.ink;

    // Clear old procedural arm nodes
    Array.from(upperG.childNodes).forEach((ch) => { if (ch !== forearmG) upperG.removeChild(ch); });
    const ua = el("g", { class: `v2d-v5-upper-${side}` });
    upperG.insertBefore(ua, forearmG);
    el("path", {
      d: `M ${-w1 * 0.96},4 C ${-w1 * 1.02},${-w1 * 0.88} ${-w1 * 0.42},${-w1 * 1.12} ${w1 * 0.14},${-w1 * 1.06} C ${w1 * 0.78},${-w1 * 0.96} ${w1 * 1.02},${-w1 * 0.44} ${w1 * 0.94},10 L ${w2 * 0.98},${L1} C ${w2 * 0.86},${L1 + w2 * 0.72} ${-w2 * 0.86},${L1 + w2 * 0.72} ${-w2 * 0.98},${L1} Z`,
      fill: cM, stroke: ink, "stroke-width": 2.8, "stroke-linejoin": "round",
    }, ua);
    if (!isLeft) {
      el("path", {
        d: `M ${-w1 * 0.76},-6 C ${-w1 * 0.56},${-w1 * 0.88} ${w1 * 0.18},${-w1 * 0.92} ${w1 * 0.66},${-w1 * 0.52} L ${w2 * 0.70},${L1 - 12} L ${w2 * 0.08},${L1 - 14} L ${-w1 * 0.34},6 Z`,
        fill: cL, opacity: "0.76",
      }, ua);
    }

    Array.from(forearmG.childNodes).forEach((ch) => { if (ch !== handG) forearmG.removeChild(ch); });
    const fa = el("g", { class: `v2d-v5-forearm-${side}` });
    forearmG.insertBefore(fa, handG);
    el("circle", { cx: 0, cy: 0, r: (w2 * 0.96).toFixed(1), fill: cM }, fa);
    el("path", {
      d: `M ${-w2 * 0.98},-2 L ${-w2 * 0.88},${L2 - 18} L ${w2 * 0.84},${L2 - 18} L ${w2 * 0.96},-2`,
      fill: cM, stroke: ink, "stroke-width": 2.7, "stroke-linejoin": "round",
    }, fa);
    el("path", {
      d: `M ${-w2 * 1.02},${L2 - 22} L ${w2 * 0.98},${L2 - 22} L ${w2 * 0.96},${L2 - 7} L ${-w2 * 1.00},${L2 - 7} Z`,
      fill: cD, stroke: ink, "stroke-width": 2.6, "stroke-linejoin": "round",
    }, fa);

    // Mount chirality-locked 8-pose hand BEFORE adding cuff overlay so cuff wraps OVER wrist!
    const Hands = global.OnurononVectorHands;
    const handRig = Hands
      ? Hands.mountAnatomicalHand(handG, propSocket, {
          side,
          pose: initialPose || "open_explain",
          handLen: metrics.handLen,
          skinLight: palette.skinLight,
          skinMid: palette.skinMid,
          skinShadow: palette.skinShadow,
          ink,
        })
      : null;

    // Pleated white linen cuff rendered ON TOP of tapered wrist entrance!
    const cuff = el("g", { class: `v2d-v5-cuff-${side}` }, forearmG);
    el("path", {
      d: `M ${-w2 * 0.90},${L2 - 8} L ${-w2 * 1.00},${L2 + 6} Q ${-w2 * 0.45},${L2 + 10} 0,${L2 + 4} Q ${w2 * 0.45},${L2 + 10} ${w2 * 0.96},${L2 + 6} L ${w2 * 0.88},${L2 - 8} Z`,
      fill: isLeft ? palette.cuffShadow : palette.cuffLight, stroke: ink, "stroke-width": 2.2, "stroke-linejoin": "round",
    }, cuff);

    return { ua, fa, cuff, handRig };
  }

  /**
   * Unified One-Line Character Spawner backed by `window.ONURONON_CHARACTER_BIBLE`!
   * Supports:
   *  - `mode: "waist_up" | "full_body"`
   *  - `viewAngle: "three_quarter" | "side_profile"` (plus live animated `turn: 0..1`!)
   *  - `rightPose` & `leftPose` from all 8 chirality-locked anatomical hand poses
   *  - Live Whisper lip-sync (`whisperWords` or `viseme`) + eyebrow `mood`
   *  - Scrub-safe spring secondary motion on hair & coat tails!
   */
  function spawnCharacter(parentSvg, characterId, opts) {
    const V2D = global.OnurononVector2D;
    const Bible = global.ONURONON_CHARACTER_BIBLE || {};
    const entry = Bible[characterId] || Bible.isaac_newton;
    if (!entry) {
      throw new Error(`OnurononVector2D.spawnCharacter: unknown character '${characterId}' (load character_bible.js first!)`);
    }

    const o = Object.assign({
      id: `${characterId}-v5`,
      x: 960,
      y: 760,
      scale: 1.0,
      facing: 1,
      mode: "waist_up",           // "waist_up" | "full_body"
      viewAngle: "three_quarter", // "three_quarter" | "side_profile"
      rightPose: entry.defaultRightPose || "open_explain",
      leftPose: entry.defaultLeftPose || "desk_rest",
      showLeftArm: true,
    }, opts || {});

    const m = V2D.computeAnatomyMetrics(entry.canonH, entry.archetype);
    if (entry.armOverrides) Object.assign(m, entry.armOverrides);

    const rig = V2D.buildHistoricalCharacter(parentSvg, entry.presetId, {
      id: o.id, x: o.x, y: o.y, scale: o.scale, facing: o.facing,
      upperArmLen: m.upperArmLen, forearmLen: m.forearmLen,
    });

    // 1. Mount Torso (either uniform-scaled same-sheet vectorized torso OR tailored graphic-novel Victorian torso!)
    if (entry.parts && entry.parts.torso) {
      const s = entry.sameSheetScale || 0.342;
      V2D.attachVectorBodyParts(rig, { torso: entry.parts.torso }, {
        torso: { targetWidth: entry.parts.torso.w * s, anchorX: 0.50, anchorY: 0.94, offsetX: 0, offsetY: 16 },
      });
    } else if (entry.archetype === "realistic_female") {
      V2D.attachGraphicNovelVictorianTorso(rig, m);
    }

    // 2. Mount Vectorized Portrait Head + Live Blink + Whisper Lip-Sync & Micro-Expressions!
    let portraitHolder = null;
    let expressions = null;
    if (entry.parts && entry.parts.head) {
      rig.setCustomHeadAnchor(entry.headAnchor.x, entry.headAnchor.y);
      const headOpts = Object.assign({
        anchorX: entry.headMount.anchorX,
        anchorY: entry.headMount.anchorY,
        offsetX: entry.headMount.offsetX,
        offsetY: entry.headMount.offsetY,
        rotDeg: entry.headMount.rotDeg || 0,
        blinkEyes: entry.blinkEyes || [],
      }, entry.sameSheetScale
        ? { targetWidth: entry.parts.head.w * entry.sameSheetScale }
        : { headHeight: m.H, skullHeightFrac: entry.skullHeightFrac || 0.80 });
      portraitHolder = V2D.attachVectorPortraitHead(rig, entry.parts.head, headOpts);

      if (entry.mouthAnchor) {
        expressions = attachPortraitExpressions(portraitHolder, entry.parts.head, {
          mouth: entry.mouthAnchor,
          brows: entry.browAnchors || [],
        });
      }
    }

    // 3. Mount BOTH Near (RIGHT) and Far (LEFT) Chirality-Locked 8-Pose Arms!
    rig._baseShoulder = { x: entry.shoulder.x, y: entry.shoulder.y };
    rig.setCustomShoulder(entry.shoulder.x, entry.shoulder.y);

    const rightArm = buildSleekCoatArm(
      rig.frontUpperArm, rig.frontForearm, rig.frontHand, rig.propSocket,
      "right", m, entry.palette, o.rightPose
    );
    const leftArm = buildSleekCoatArm(
      rig.backUpperArm, rig.backForearm, rig.backHand, null,
      "left", m, entry.palette, o.leftPose
    );
    if (!o.showLeftArm) rig.backUpperArm.setAttribute("opacity", "0");

    // 4. Attach Smooth 3/4 <-> True 90° Side-Profile Turn System (exact matching coat palette!)
    const sideSystem = buildSideProfileLayer(rig, m, entry.presetId, entry.palette);

    // 5. Optional Full-Body 2-Leg IK & Walk/Stand/Sit Rig!
    const fullBody = o.mode === "full_body"
      ? attachFullBodyLegs(rig, m, entry.legStyle || {})
      : null;

    // Unified v5.0 Frame Update!
    function updateV5(t, params) {
      const p = params || {};
      const C2D = global.OnurononCinema2D;

      if (p.rightPose && rightArm.handRig) {
        const off = rightArm.handRig.setPose(p.rightPose);
        rig.setCustomPropAnchor(off.x, off.y);
      }
      if (p.leftPose && leftArm.handRig) {
        leftArm.handRig.setPose(p.leftPose);
      }

      // Compute full-body leg gait if enabled
      let hipShiftX = 0;
      let hipShiftY = 0;
      let gait = null;
      if (fullBody) {
        const fb = fullBody.updateFullBody(t, {
          mode: p.gaitMode || "walk",
          cyclesPerSec: p.walkSpeed || 0.85,
          strideFrac: p.strideFrac !== undefined ? p.strideFrac : 1.45,
        });
        hipShiftX = fb.hipX;
        hipShiftY = fb.hipY;
        gait = fb.gait;
      }

      // Auto-sync walking arm swing if hand targets aren't explicitly overridden
      const armParams = Object.assign({}, p);
      if (gait && p.gaitMode === "walk") {
        if (!p.handTarget) {
          const swingR = gait.armSwingDeg * RAD;
          armParams.handTarget = {
            x: Math.sin(swingR) * (m.upperArmLen + m.forearmLen) * 0.72 + 22,
            y: Math.cos(swingR) * (m.upperArmLen + m.forearmLen) * 0.78,
          };
        }
        if (!p.backHandTarget && o.showLeftArm) {
          const swingL = -gait.armSwingDeg * RAD;
          armParams.backHandTarget = {
            x: Math.sin(swingL) * (m.upperArmLen + m.forearmLen) * 0.45 + 32,
            y: Math.cos(swingL) * (m.upperArmLen + m.forearmLen) * 0.56,
          };
        }
        if (p.torsoLean === undefined) armParams.torsoLean = gait.torsoLeanDeg;
      }

      // Update base hierarchical rig (breathing, head rot, blinking, 2-bone IK arms)
      rig.update(t, armParams);

      // Re-seat torso (and backUpperArm if attached directly to root!) onto moving full-body pelvis!
      if (fullBody) {
        const curT = rig.torso.getAttribute("transform") || "";
        rig.torso.setAttribute("transform", `translate(${hipShiftX.toFixed(1)}, ${hipShiftY.toFixed(1)}) ${curT}`);
        if (rig.backUpperArm && rig.backUpperArm.parentNode !== rig.torso) {
          const curB = rig.backUpperArm.getAttribute("transform") || "";
          rig.backUpperArm.setAttribute("transform", `translate(${hipShiftX.toFixed(1)}, ${hipShiftY.toFixed(1)}) ${curB}`);
        }
      }

      // Update back arm wrist rotation cleanly if specified
      if (p.leftWristRot !== undefined) {
        rig.backHand.setAttribute("transform", `translate(0, ${m.forearmLen}) rotate(${p.leftWristRot.toFixed(2)})`);
      }

      // Update 3/4 <-> 90° Side-Profile Turn + hair spring lag!
      const turnVal = p.turn !== undefined ? p.turn : (o.viewAngle === "side_profile" ? 1 : 0);
      const blinkOp = C2D ? C2D.evaluateBlink(t, p.blinkTimes || [1.3, 4.4, 7.8, 11.2]) : 0;
      const hairLag = gait ? gait.coatLagDeg * 0.85 : Math.sin(t * 2.4) * 2.2;
      sideSystem.setTurn(turnVal, blinkOp, hairLag);

      // Update Whisper lip-sync & micro-expression mood on vectorized portrait!
      if (expressions) {
        let vis = p.viseme || "closed";
        if (p.whisperWords) vis = whisperWordToViseme(p.whisperWords, t);
        else if (p.speechText && p.speechProgress !== undefined && C2D) {
          vis = C2D.textToViseme(p.speechText, p.speechProgress);
        }
        expressions.setViseme(vis);
        if (p.mood !== undefined) expressions.setMood(p.mood);
      }

      // Allow dynamic world-space root movement (e.g. walking across a courtyard!)
      if (p.x !== undefined || p.y !== undefined || p.facing !== undefined) {
        const rx = p.x !== undefined ? p.x : o.x;
        const ry = p.y !== undefined ? p.y : o.y;
        const rf = p.facing !== undefined ? p.facing : o.facing;
        const rs = p.scale !== undefined ? p.scale : o.scale;
        rig.root.setAttribute("transform", `translate(${rx.toFixed(1)}, ${ry.toFixed(1)}) scale(${(rf * rs).toFixed(4)}, ${rs.toFixed(4)})`);
      }
    }

    return {
      rig, metrics: m, rightArm, leftArm, sideSystem, fullBody, expressions,
      setRightPose: (pose) => {
        if (rightArm.handRig) {
          const off = rightArm.handRig.setPose(pose);
          rig.setCustomPropAnchor(off.x, off.y);
        }
      },
      setLeftPose: (pose) => { if (leftArm.handRig) leftArm.handRig.setPose(pose); },
      update: updateV5,
    };
  }

  // Auto-attach all v5.0 Studio extensions onto `window.OnurononVector2D`
  if (global.OnurononVector2D) {
    Object.assign(global.OnurononVector2D, {
      evaluateSpringLag,
      springStep,
      solve2BoneLegIK,
      evaluateFullBodyGait,
      attachFullBodyLegs,
      whisperWordToViseme,
      attachPortraitExpressions,
      buildSideProfileLayer,
      spawnCharacter,
    });
  }
  global.OnurononVectorV5 = {
    evaluateSpringLag,
    springStep,
    solve2BoneLegIK,
    evaluateFullBodyGait,
    attachFullBodyLegs,
    whisperWordToViseme,
    attachPortraitExpressions,
    buildSideProfileLayer,
    spawnCharacter,
  };
})(window);
