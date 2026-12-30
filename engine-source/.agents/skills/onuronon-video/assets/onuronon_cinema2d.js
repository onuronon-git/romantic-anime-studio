/**
 * ============================================================================
 * Onuronon 2D Cartoon Cinema Engine v2.0 (Deterministic Studio Animation Core)
 * ============================================================================
 * Built for HyperFrames (GSAP), HTML5/SVG/Canvas, and paired with Remotion bridge.
 *
 * 8 Studio Subsystems (100% pure deterministic functions of time `t`):
 *   1. Timing & Cadence     — 12fps "on-twos" stepped character acting inside 30/60fps camera.
 *   2. 2-Bone Analytical IK — Law-of-cosines 2D Inverse Kinematics (arms, hands, legs) + Walk Cycle.
 *   3. Hierarchical Rigging — Multi-joint bone tree + damped secondary follow-through (hair/cloak/sleeves).
 *   4. Facial Micro-Acting  — Asymmetric breathing, ballistic pupil saccades, blinks, brows & lip-sync visemes.
 *   5. Micro-Motion Shaders — Deterministic SVG feTurbulence cloth/hair/flame/water & 8fps hand-drawn line boil.
 *   6. Cel Sprite Sequencer — Deterministic multi-frame sprite-sheet player (loop / pingpong / once).
 *   7. Optical Cinema Cam   — Lens presets (24-135mm), calibrated f/1.2-f/11 DoF blur, Rack-Focus, Dolly-Zoom, Shake.
 *   8. Lighting & Optics    — 4-harmonic fire/candle flicker, moving cast shadows, 3-tier particles & 35mm film grain.
 */
(function (global) {
  "use strict";

  const RAD2DEG = 180 / Math.PI;
  const DEG2RAD = Math.PI / 180;

  /* ==========================================================================
   * 1. TIMING, CADENCE & DETERMINISTIC PRNG
   * ========================================================================== */

  /** Quantize continuous time `t` to stepped animation cadence (e.g., 12fps "on twos", 8fps line boil). */
  function steppedTime(t, fps) {
    const f = fps || 12;
    return Math.floor(t * f + 1e-6) / f;
  }

  /** Fast deterministic pseudo-random generator (Mulberry32) for parallel worker safety. */
  function createPRNG(seed) {
    let a = (seed >>> 0) || 1337;
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  /** Smooth cubic Hermite interpolation in [0, 1]. */
  function smoothstep(edge0, edge1, x) {
    const u = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0 || 1e-6)));
    return u * u * (3 - 2 * u);
  }

  /* ==========================================================================
   * 2. BIOMECHANICAL LIMITS, CALIBRATED 2-BONE 2D IK & PROCEDURAL WALK CYCLE
   * ========================================================================== */

  /** Real human 2D anatomical Range-of-Motion limits (degrees) to prevent unnatural joint kinks. */
  const ANATOMY_LIMITS = {
    shoulder: [-55, 145],    // backward extension to forward/overhead raise
    elbow: [-142, 0],        // bends inward only (0 = straight, -142 = max flexion; bendDir=+1 uses [0, 142])
    elbowFlex: [0, 142],     // magnitude of elbow flexion (never hyperextends backward!)
    wrist: [-48, 52],        // natural radial/ulnar & palmar/dorsal wrist flex
    neck: [-24, 28],         // natural head pitch up/down
    spine: [-18, 24],        // natural torso lean
    hip: [-45, 115],
    kneeFlex: [0, 138],
  };

  function clampVal(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  /**
   * Solve biomechanically constrained 2-bone 2D Inverse Kinematics with rest-angle calibration.
   *
   * Eliminates manual CSS angle offset guesswork and guarantees natural human joint flexion:
   *   - Pass `opts.restUpperDeg` & `opts.restLowerDeg` (world angles of the straight painted sprites at rot=0).
   *   - Returns ready-to-apply `localUpperRot` and `localLowerRot` clamped to human ROM!
   *
   * @param {number} rx, ry     - Root joint position (shoulder or hip)
   * @param {number} tx, ty     - End-effector target position (wrist or ankle)
   * @param {number} L1, L2     - Bone lengths (upper arm & forearm, or thigh & shin)
   * @param {number} bendDir    - +1 or -1 for natural elbow/knee bend side (for character facing right: elbow bendDir = +1 bends forearm UP/forward, knee bendDir = -1 bends shin BACK)
   * @param {object} [opts]     - { restUpperDeg, restLowerDeg, upperRange, maxFlexDeg }
   */
  function solve2BoneIK(rx, ry, tx, ty, L1, L2, bendDir, opts) {
    const dir = bendDir === -1 ? -1 : 1;
    const cfg = Object.assign(
      { restUpperDeg: 0, restLowerDeg: 0, upperRange: [-180, 180], maxFlexDeg: 142 },
      opts || {}
    );
    const dx = tx - rx;
    const dy = ty - ry;
    const rawDist = Math.hypot(dx, dy);
    const minFlexRad = (180 - cfg.maxFlexDeg) * DEG2RAD;
    const minDistByFlex = Math.sqrt(Math.max(1, L1 * L1 + L2 * L2 - 2 * L1 * L2 * Math.cos(minFlexRad)));
    const minDist = Math.max(Math.abs(L1 - L2) + 1.0, minDistByFlex);
    const maxDist = L1 + L2 - 0.5;
    const d = Math.max(minDist, Math.min(maxDist, rawDist));

    const baseAngle = Math.atan2(dy, dx);
    const cosA = clampVal((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
    const cosB = clampVal((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1);

    let upperDeg = (baseAngle + dir * Math.acos(cosA)) * RAD2DEG;
    // Clamp shoulder/hip within anatomical range
    upperDeg = clampVal(upperDeg, cfg.upperRange[0], cfg.upperRange[1]);

    // Natural flexion angle (always bends ONLY in anatomically valid direction, never hyperextends)
    const flexMag = clampVal((Math.PI - Math.acos(cosB)) * RAD2DEG, 0, cfg.maxFlexDeg);
    const lowerLocalDeg = -dir * flexMag;
    const lowerWorldDeg = upperDeg + lowerLocalDeg;

    // Calibrated CSS rotations relative to painted sprite rest orientation
    const localUpperRot = upperDeg - cfg.restUpperDeg;
    const localLowerRot = lowerLocalDeg - (cfg.restLowerDeg - cfg.restUpperDeg);

    const uRad = upperDeg * DEG2RAD;
    const lwRad = lowerWorldDeg * DEG2RAD;
    const jx = rx + L1 * Math.cos(uRad);
    const jy = ry + L1 * Math.sin(uRad);
    const ex = jx + L2 * Math.cos(lwRad);
    const ey = jy + L2 * Math.sin(lwRad);

    return {
      upperDeg,
      lowerLocalDeg,
      lowerWorldDeg,
      localUpperRot,
      localLowerRot,
      flexMagDeg: flexMag,
      jointX: jx,
      jointY: jy,
      endX: ex,
      endY: ey,
      clamped: rawDist > maxDist || rawDist < minDist,
    };
  }

  /**
   * Bind a hierarchical 2-bone limb DOM pair (upper bone + child lower bone + optional child hand)
   * with automatic rest-angle calibration & anatomical ROM validation.
   */
  function createLimbChain(upperSel, lowerSel, cfg) {
    const c = Object.assign(
      { L1: 180, L2: 180, bendDir: 1, restUpperDeg: 90, restLowerDeg: 90, upperRange: [-20, 145], maxFlexDeg: 138, handSel: null, wristRange: ANATOMY_LIMITS.wrist },
      cfg || {}
    );
    return {
      solveTo(tx, ty, wristWorldDeg) {
        const ik = solve2BoneIK(0, 0, tx, ty, c.L1, c.L2, c.bendDir, c);
        poseBone(upperSel, { rot: ik.localUpperRot });
        poseBone(lowerSel, { rot: ik.localLowerRot });
        if (c.handSel && wristWorldDeg !== undefined) {
          const desiredLocal = clampVal(wristWorldDeg - ik.lowerWorldDeg, c.wristRange[0], c.wristRange[1]);
          poseBone(c.handSel, { rot: desiredLocal });
        }
        return ik;
      },
    };
  }

  /**
   * Validate a character rig pose against real human biomechanics; returns list of any warnings.
   */
  function validateRigAnatomy(pose) {
    const warnings = [];
    if (pose.elbowFlexDeg !== undefined && (pose.elbowFlexDeg < 0 || pose.elbowFlexDeg > 145)) {
      warnings.push(`Unnatural elbow flexion: ${pose.elbowFlexDeg.toFixed(1)}deg (human ROM: 0..145deg)`);
    }
    if (pose.wristDeg !== undefined && (pose.wristDeg < -55 || pose.wristDeg > 55)) {
      warnings.push(`Unnatural wrist angle: ${pose.wristDeg.toFixed(1)}deg (human ROM: -55..+55deg)`);
    }
    if (pose.neckDeg !== undefined && (pose.neckDeg < -26 || pose.neckDeg > 30)) {
      warnings.push(`Unnatural neck pitch: ${pose.neckDeg.toFixed(1)}deg (human ROM: -26..+30deg)`);
    }
    return warnings;
  }

  /**
   * Compute natural 2D cartoon walk-cycle pose at time `t` (quantized to `poseFps`, default 12fps).
   * Returns hip bob, torso lean, foot targets, opposite arm swing angles, and coat-tail drag.
   */
  function evaluateWalkCycle(t, opts) {
    const cfg = Object.assign(
      { cycleHz: 0.95, strideX: 78, liftY: 28, bobY: 11, poseFps: 12 },
      opts || {}
    );
    const qt = steppedTime(t, cfg.poseFps);
    const ph = qt * cfg.cycleHz * Math.PI * 2;

    const footL_x = Math.sin(ph) * cfg.strideX;
    const footL_y = -Math.max(0, Math.cos(ph)) * cfg.liftY;
    const footR_x = Math.sin(ph + Math.PI) * cfg.strideX;
    const footR_y = -Math.max(0, Math.cos(ph + Math.PI)) * cfg.liftY;

    // Double-frequency hip bounce (highest at passing pose, lowest at contact)
    const hipBobY = -Math.abs(Math.sin(ph)) * cfg.bobY;
    const torsoLeanDeg = 4.5 + Math.cos(ph * 2) * 1.4;
    const headBobDeg = -Math.cos(ph * 2 - 0.5) * 2.2;

    // Counter-phase arm swings + delayed forearm & coat-tail follow-through
    const armLDeg = -Math.sin(ph) * 26;
    const armRDeg = Math.sin(ph) * 26;
    const forearmLDeg = -14 - Math.max(0, -Math.sin(ph - 0.35)) * 22;
    const forearmRDeg = -14 - Math.max(0, Math.sin(ph - 0.35)) * 22;
    const coatTailDeg = -8 - Math.sin(ph * 2 - 0.7) * 7.5;

    return {
      hipBobY,
      torsoLeanDeg,
      headBobDeg,
      footL: { x: footL_x, y: footL_y },
      footR: { x: footR_x, y: footR_y },
      armLDeg,
      armRDeg,
      forearmLDeg,
      forearmRDeg,
      coatTailDeg,
    };
  }

  /* ==========================================================================
   * 3. HIERARCHICAL BONE RIGGING & SECONDARY FOLLOW-THROUGH
   * ========================================================================== */

  /**
   * Compute damped secondary follow-through angle (for hair locks, cloak hems, quill feathers, sleeves)
   * by sampling a parent motion function slightly in the past + velocity drag.
   */
  function dampedFollowThrough(parentAngleFn, t, lagSec, dragGain, windAmp) {
    const lag = lagSec !== undefined ? lagSec : 0.11;
    const gain = dragGain !== undefined ? dragGain : 0.55;
    const wind = windAmp !== undefined ? windAmp : 1.6;
    const aNow = parentAngleFn(t);
    const aPrev = parentAngleFn(Math.max(0, t - lag));
    const vel = (aNow - aPrev) / Math.max(0.01, lag);
    const flutter = wind * (0.65 * Math.sin(t * 4.2 + 0.5) + 0.35 * Math.sin(t * 9.1 + 1.7));
    return -vel * 0.045 * gain + flutter;
  }

  /**
   * Apply transform to a `.c2d-bone` DOM element cleanly with optional squash-and-stretch.
   */
  function poseBone(elOrSelector, pose) {
    const el = typeof elOrSelector === "string" ? document.querySelector(elOrSelector) : elOrSelector;
    if (!el) return;
    const x = pose.x || 0;
    const y = pose.y || 0;
    const rot = pose.rot || 0;
    const sx = pose.scaleX !== undefined ? pose.scaleX : 1;
    const sy = pose.scaleY !== undefined ? pose.scaleY : 1;
    const skewX = pose.skewX || 0;
    el.style.transform = `translate3d(${x.toFixed(2)}px, ${y.toFixed(2)}px, 0px) rotate(${rot.toFixed(2)}deg) scale(${sx.toFixed(3)}, ${sy.toFixed(3)}) skewX(${skewX.toFixed(2)}deg)`;
  }

  /* ==========================================================================
   * 4. FACIAL MICRO-ACTING, ASYMMETRIC BREATHING & LIP-SYNC VISEMES
   * ========================================================================== */

  /**
   * Asymmetric living-stillness breathing curve in [0, 1] (38% inhale, 62% relaxed exhale).
   * Drive chest scaleY (+0.8%), shoulder rise (-2.5px), and collar micro-shift so no character is frozen.
   */
  function asymmetricBreath(t, breathsPerMin, phaseOffset) {
    const hz = (breathsPerMin || 15) / 60.0;
    const u = ((t * hz + (phaseOffset || 0)) % 1 + 1) % 1;
    if (u < 0.38) {
      return 0.5 - 0.5 * Math.cos((u / 0.38) * Math.PI);
    }
    return 0.5 + 0.5 * Math.cos(((u - 0.38) / 0.62) * Math.PI);
  }

  /**
   * Deterministic natural eye blink closure factor in [0, 1] (0 = open, 1 = fully closed).
   * Fast 0.05s lid drop, 0.03s hold, 0.09s open, repeating naturally at `intervalSec` or explicit timestamps.
   */
  function evaluateBlink(t, blinkTimes) {
    const times = blinkTimes || [1.15, 3.85, 6.40];
    let closed = 0;
    for (let i = 0; i < times.length; i++) {
      const dt = t - times[i];
      if (dt >= 0 && dt <= 0.17) {
        if (dt < 0.05) closed = Math.max(closed, dt / 0.05);
        else if (dt < 0.08) closed = 1.0;
        else closed = Math.max(closed, 1.0 - (dt - 0.08) / 0.09);
      }
    }
    return closed;
  }

  /**
   * Ballistic eye-pupil saccade interpolator: eyes jump rapidly (0.06s) between gaze targets & hold cleanly.
   * @param {number} t
   * @param {Array<{t:number, x:number, y:number}>} keyframes - Sorted gaze targets in px offset
   */
  function evaluateEyeSaccade(t, keyframes) {
    if (!keyframes || keyframes.length === 0) return { x: 0, y: 0 };
    if (t <= keyframes[0].t) return { x: keyframes[0].x, y: keyframes[0].y };
    for (let i = 0; i < keyframes.length - 1; i++) {
      const a = keyframes[i];
      const b = keyframes[i + 1];
      if (t < b.t) {
        const moveStart = b.t - 0.065;
        if (t <= moveStart) return { x: a.x, y: a.y };
        const p = smoothstep(moveStart, b.t, t);
        return { x: a.x + (b.x - a.x) * p, y: a.y + (b.y - a.y) * p };
      }
    }
    const last = keyframes[keyframes.length - 1];
    return { x: last.x, y: last.y };
  }

  /**
   * Map spoken text to a deterministic sequence of 2D animation Lip-Sync Viseme codes at 12fps:
   * REST, MBP (closed lips), AI (wide open), E (stretched), O (round), FV (lip bite).
   */
  function textToViseme(text, progress01) {
    if (!text || progress01 <= 0.01 || progress01 >= 0.99) return "REST";
    const clean = text.toLowerCase().replace(/[^a-z ]/g, "");
    if (!clean.length) return "REST";
    const idx = Math.min(clean.length - 1, Math.floor(progress01 * clean.length));
    const ch = clean[idx];
    if (ch === " ") return "REST";
    if ("mbp".includes(ch)) return "MBP";
    if ("fv".includes(ch)) return "FV";
    if ("ouqw".includes(ch)) return "O";
    if ("ei".includes(ch)) return "E";
    if ("a".includes(ch)) return "AI";
    return idx % 2 === 0 ? "E" : "AI";
  }

  /** Standard expressive SVG mouth paths (centered around 0,0, ~70px wide) for quick cel lip-sync & acting. */
  const VISEME_SVG_PATHS = {
    REST: "M -30 0 Q 0 5 30 -1",
    MBP: "M -28 1 Q 0 2 28 1",
    FV: "M -26 0 Q 0 6 26 0 M -16 3 Q 0 8 16 3",
    AI: "M -28 -3 Q 0 -7 28 -3 Q 20 18 0 19 Q -20 18 -28 -3 Z",
    E: "M -34 -2 Q 0 -5 34 -2 Q 24 10 0 11 Q -24 10 -34 -2 Z",
    O: "M -14 -7 Q 0 -13 14 -7 Q 19 8 0 14 Q -19 8 -14 -7 Z",
    SMILE: "M -34 -3 Q 0 14 34 -6",
    FROWN: "M -30 8 Q 0 -6 30 7",
  };

  /* ==========================================================================
   * 5. MICRO-MOTION SHADERS (CLOTH/HAIR/FLAME/WATER & 8fps HAND-DRAWN LINE BOIL)
   * ========================================================================== */

  /**
   * Inject a complete reusable SVG filter bank into the page (line boil, cloth wave, flame flicker,
   * water caustic, chromatic-aberration micro fringe, and directional velocity blur slots).
   */
  function injectStudioFilterBank(container) {
    const host = container || document.body;
    if (document.getElementById("c2d-studio-filter-bank")) return;
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.id = "c2d-studio-filter-bank";
    svg.setAttribute("width", "0");
    svg.setAttribute("height", "0");
    svg.style.position = "absolute";
    svg.innerHTML = `
      <defs>
        <!-- Classic 8fps Hand-Drawn Cel "Line Boil" (subtle organic ink wobble) -->
        <filter id="c2d-line-boil" x="-6%" y="-6%" width="112%" height="112%">
          <feTurbulence id="c2d-boil-turb" type="fractalNoise" baseFrequency="0.022" numOctaves="2" seed="1" result="bn" />
          <feDisplacementMap id="c2d-boil-disp" in="SourceGraphic" in2="bn" scale="1.6" xChannelSelector="R" yChannelSelector="G" />
        </filter>
        <!-- Organic Cloth / Hair / Curtain Wind Ripple -->
        <filter id="c2d-cloth-ripple" x="-10%" y="-10%" width="120%" height="120%">
          <feTurbulence id="c2d-cloth-turb" type="turbulence" baseFrequency="0.012 0.028" numOctaves="2" seed="5" result="cn" />
          <feDisplacementMap id="c2d-cloth-disp" in="SourceGraphic" in2="cn" scale="6" xChannelSelector="R" yChannelSelector="G" />
        </filter>
        <!-- Candle / Fireplace Heat Shimmer & Flame Distortion -->
        <filter id="c2d-flame-shimmer" x="-15%" y="-15%" width="130%" height="130%">
          <feTurbulence id="c2d-flame-turb" type="fractalNoise" baseFrequency="0.03 0.065" numOctaves="3" seed="9" result="fn" />
          <feDisplacementMap id="c2d-flame-disp" in="SourceGraphic" in2="fn" scale="8" xChannelSelector="R" yChannelSelector="G" />
        </filter>
        <!-- Water Reflection / Glass Caustic Ripple -->
        <filter id="c2d-water-ripple" x="-10%" y="-10%" width="120%" height="120%">
          <feTurbulence id="c2d-water-turb" type="fractalNoise" baseFrequency="0.014 0.075" numOctaves="2" seed="11" result="wn" />
          <feDisplacementMap id="c2d-water-disp" in="SourceGraphic" in2="wn" scale="9" xChannelSelector="R" yChannelSelector="G" />
        </filter>
        <!-- Neon Physics / Cyan Optical Ray Glow -->
        <filter id="c2d-physics-glow" x="-40%" y="-40%" width="180%" height="180%">
          <feGaussianBlur stdDeviation="5.5" result="gb" />
          <feMerge><feMergeNode in="gb" /><feMergeNode in="SourceGraphic" /></feMerge>
        </filter>
      </defs>
    `;
    host.appendChild(svg);
  }

  /**
   * Update deterministic SVG micro-motion shaders for timestamp `t`.
   * Call inside your GSAP onUpdate or frame loop to animate line-boil, cloth, flame, and water deterministically.
   */
  function updateMicroShaders(t, opts) {
    const cfg = Object.assign({ boilFps: 8, boilScale: 1.5, clothScale: 5.5, flameScale: 7.5 }, opts || {});
    const boilTurb = document.getElementById("c2d-boil-turb");
    const boilDisp = document.getElementById("c2d-boil-disp");
    if (boilTurb && boilDisp) {
      const seed = (Math.floor(t * cfg.boilFps) % 16) + 1;
      boilTurb.setAttribute("seed", String(seed));
      boilDisp.setAttribute("scale", cfg.boilScale.toFixed(2));
    }

    const clothTurb = document.getElementById("c2d-cloth-turb");
    const clothDisp = document.getElementById("c2d-cloth-disp");
    if (clothTurb && clothDisp) {
      const bfX = 0.011 + 0.003 * Math.sin(t * 2.1);
      const bfY = 0.026 + 0.005 * Math.cos(t * 1.7);
      clothTurb.setAttribute("baseFrequency", `${bfX.toFixed(4)} ${bfY.toFixed(4)}`);
      clothDisp.setAttribute("scale", (cfg.clothScale * (0.85 + 0.25 * Math.sin(t * 2.8))).toFixed(2));
    }

    const flameTurb = document.getElementById("c2d-flame-turb");
    const flameDisp = document.getElementById("c2d-flame-disp");
    if (flameTurb && flameDisp) {
      const fSeed = (Math.floor(t * 15) % 24) + 1;
      flameTurb.setAttribute("seed", String(fSeed));
      flameDisp.setAttribute("scale", (cfg.flameScale * deterministicFlicker(t, 0.28, 3.3)).toFixed(2));
    }
  }

  /* ==========================================================================
   * 6. CEL SPRITE-SHEET SEQUENCER (FRAME-BY-FRAME 2D ANIMATION)
   * ========================================================================== */

  /**
   * Deterministically step a horizontal or grid sprite sheet (e.g. 6-frame flying bird, ink splash, page flip).
   */
  function updateSpriteCel(elOrSelector, t, cfg) {
    const el = typeof elOrSelector === "string" ? document.querySelector(elOrSelector) : elOrSelector;
    if (!el) return;
    const cols = cfg.cols || 4;
    const rows = cfg.rows || 1;
    const total = cfg.totalFrames || cols * rows;
    const fps = cfg.fps || 12;
    const mode = cfg.mode || "loop"; // loop | pingpong | once

    let rawIdx = Math.floor(Math.max(0, t) * fps);
    let idx = 0;
    if (mode === "once") {
      idx = Math.min(total - 1, rawIdx);
    } else if (mode === "pingpong" && total > 1) {
      const span = (total - 1) * 2;
      const m = rawIdx % span;
      idx = m < total ? m : span - m;
    } else {
      idx = rawIdx % total;
    }
    const c = idx % cols;
    const r = Math.floor(idx / cols);
    el.style.backgroundSize = `${cols * 100}% ${rows * 100}%`;
    el.style.backgroundPosition = `${cols > 1 ? (c / (cols - 1)) * 100 : 0}% ${rows > 1 ? (r / (rows - 1)) * 100 : 0}%`;
  }

  /* ==========================================================================
   * 7. OPTICAL CINEMA CAMERA (LENSES, CALIBRATED APERTURE DoF, RACK-FOCUS, DOLLY-ZOOM)
   * ========================================================================== */

  const LENS_PRESETS = {
    "24mm": { perspective: 720, lensK: 14.0 },
    "28mm": { perspective: 820, lensK: 15.5 },
    "35mm": { perspective: 950, lensK: 17.5 },
    "50mm": { perspective: 1150, lensK: 20.0 },
    "85mm": { perspective: 1550, lensK: 26.0 },
    "135mm": { perspective: 2100, lensK: 32.0 },
  };

  /**
   * Cinema Shot Framing & Optical Coverage Presets.
   * Use directly with `stage.defineCameras(...)`, `stage.cutTo(...)`, `stage.moveTo(...)`, or `stage.whipPan(...)`.
   */
  const SHOT_PRESETS = {
    EXTREME_WIDE:        { lens: "24mm", camX: 0, camY: -12, camZ: -145, camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 5.6, focusZ: -120, handheld: 0.25 },
    WIDE_ESTABLISHING:   { lens: "24mm", camX: 0, camY: 0,   camZ: -85,  camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 3.5, focusZ: -60,  handheld: 0.40 },
    MEDIUM_STORY:        { lens: "35mm", camX: 0, camY: 0,   camZ: 0,    camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 2.2, focusZ: 0,    handheld: 0.55 },
    MEDIUM_CLOSE:        { lens: "50mm", camX: 0, camY: 0,   camZ: 120,  camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 1.8, focusZ: 0,    handheld: 0.65 },
    CLOSE_UP:            { lens: "85mm", camX: 0, camY: 0,   camZ: 235,  camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 1.5, focusZ: 0,    handheld: 0.72 },
    EXTREME_CLOSE_UP:    { lens: "135mm",camX: 0, camY: 0,   camZ: 345,  camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 1.4, focusZ: 0,    handheld: 0.85 },
    LOW_ANGLE_HERO:      { lens: "28mm", camX: 0, camY: 42,  camZ: 75,   camRot: 0, camPitch: 5.5, camYaw: 0,   fStop: 1.8, focusZ: 0,    handheld: 0.55 },
    HIGH_ANGLE_OVERVIEW: { lens: "35mm", camX: 0, camY: -55, camZ: -70,  camRot: 0, camPitch: -6.5,camYaw: 0,   fStop: 3.2, focusZ: 0,    handheld: 0.45 },
    DUTCH_TENSION:       { lens: "35mm", camX: 0, camY: 0,   camZ: 95,   camRot: -5.5, camPitch: 0, camYaw: 0,  fStop: 1.6, focusZ: 0,    handheld: 0.95 },
    ORBIT_LEFT:          { lens: "50mm", camX: -45, camY: 0, camZ: 60,   camRot: 0, camPitch: 0,   camYaw: -9.5,fStop: 1.8, focusZ: 0,    handheld: 0.55 },
    ORBIT_RIGHT:         { lens: "50mm", camX: 45,  camY: 0, camZ: 60,   camRot: 0, camPitch: 0,   camYaw: 9.5, fStop: 1.8, focusZ: 0,    handheld: 0.55 },
  };

  function resolveCameraSpec(specOrName, cameraMap) {
    let raw = typeof specOrName === "string"
      ? ((cameraMap && cameraMap[specOrName]) || SHOT_PRESETS[specOrName] || {})
      : (specOrName || {});
    if (raw.preset && SHOT_PRESETS[raw.preset]) {
      raw = Object.assign({}, SHOT_PRESETS[raw.preset], raw);
    }
    const out = Object.assign({}, raw);
    if (out.lens && LENS_PRESETS[out.lens]) {
      out.perspective = LENS_PRESETS[out.lens].perspective;
      out.lensK = LENS_PRESETS[out.lens].lensK;
    }
    delete out.preset;
    delete out.lens;
    return out;
  }

  /**
   * Calibrated Circle-of-Confusion Depth-of-Field blur radius (px at 1080p).
   * Includes a realistic 25px focal dead-zone so subjects near focusZ stay 100% razor sharp.
   */
  function calcOpticalBlurPx(planeZ, focusZ, fStop, lensK) {
    const f = Math.max(1.0, fStop || 1.8);
    const k = lensK || 20.0;
    const rawDist = Math.abs(planeZ - focusZ);
    const effectiveDist = Math.max(0.0, rawDist - 25.0);
    const denom = Math.max(260, 680 - focusZ * 0.25);
    const blur = (k / f) * (effectiveDist / denom) * 2.1;
    return Math.min(13.0, Math.max(0.0, blur));
  }

  /** Deterministic 4-harmonic candle / fireplace / torch flicker intensity. */
  function deterministicFlicker(t, depth, seed) {
    const d = depth !== undefined ? depth : 0.16;
    const s = seed || 1.7;
    const w =
      0.45 * Math.sin(2 * Math.PI * 2.3 * t + s) +
      0.30 * Math.sin(2 * Math.PI * 5.7 * t + s * 2.1) +
      0.16 * Math.sin(2 * Math.PI * 11.3 * t + s * 3.4) +
      0.09 * Math.sin(2 * Math.PI * 17.9 * t + s * 0.7);
    return 1.0 + d * w;
  }

  /** Deterministic organic 35mm cinema handheld/tripod micro-breathing float. */
  function handheldFloat(t, amount) {
    const a = amount !== undefined ? amount : 1.0;
    return {
      x: a * (3.2 * Math.sin(0.85 * t + 0.4) + 1.4 * Math.sin(1.95 * t + 1.8)),
      y: a * (2.4 * Math.cos(0.72 * t + 1.1) + 1.1 * Math.sin(2.15 * t + 0.2)),
      rot: a * 0.18 * Math.sin(0.63 * t + 2.2),
    };
  }

  /**
   * Create a Virtual Multi-Plane Cinema Stage controller (`CinemaCamera3D`).
   * Drives 3D perspective, lens focal-length, Circle-of-Confusion aperture blur, Rack-Focus,
   * Dolly-Zoom, Impact Micro-Shake, and optional deterministic 35mm film grain.
   */
  function createCinemaStage(stageSelector, opts) {
    const stageEl = typeof stageSelector === "string" ? document.querySelector(stageSelector) : stageSelector;
    const rigEl = stageEl.querySelector(".c2d-camera-rig") || stageEl;
    const lensPreset = LENS_PRESETS[(opts && opts.lens) || "50mm"] || LENS_PRESETS["50mm"];

    const planes = Array.from(stageEl.querySelectorAll(".c2d-plane")).map((el) => ({
      el,
      z: parseFloat(el.getAttribute("data-z") || "0"),
      brightness: parseFloat(el.getAttribute("data-brightness") || "1"),
      extraFilter: el.getAttribute("data-filter") || "",
    }));

    const angleLayers = Array.from(stageEl.querySelectorAll("[data-cam-angle]"));
    const cameras = {};

    const state = Object.assign(
      {
        camX: 0,
        camY: 0,
        camZ: 0,
        camRot: 0,
        camPitch: 0,     // 2.5D vertical tilt (clamped [-12, +12] deg)
        camYaw: 0,       // 2.5D orbital parallax sweep (clamped [-14, +14] deg)
        perspective: lensPreset.perspective,
        lensK: lensPreset.lensK,
        focusZ: 0,
        fStop: 1.8,
        handheld: 0.65,
        shakeAmp: 0,
        whipBlur: 0,
        activeAngle: null,
        t: 0,
      },
      opts || {}
    );

    planes.forEach((p) => {
      p.el.style.transform = `translate3d(0px, 0px, ${p.z}px)`;
    });

    function syncAngleLayers() {
      if (!angleLayers.length || !state.activeAngle) return;
      for (let i = 0; i < angleLayers.length; i++) {
        const el = angleLayers[i];
        const allowed = (el.getAttribute("data-cam-angle") || "").split(",").map((s) => s.trim());
        el.style.display = allowed.includes(state.activeAngle) || allowed.includes("*") ? "" : "none";
      }
    }

    function render() {
      syncAngleLayers();
      stageEl.style.perspective = `${state.perspective.toFixed(1)}px`;
      const fl = state.handheld > 0.001 ? handheldFloat(state.t, state.handheld) : { x: 0, y: 0, rot: 0 };
      const sx = state.shakeAmp > 0.01 ? state.shakeAmp * Math.sin(state.t * 95.0) : 0;
      const sy = state.shakeAmp > 0.01 ? state.shakeAmp * Math.cos(state.t * 112.0) : 0;
      const pitch = clampVal(state.camPitch || 0, -12, 12);
      const yaw = clampVal(state.camYaw || 0, -14, 14);
      const roll = (state.camRot || 0) + fl.rot;

      // Apply clean rectilinear camera slider translation first, then only add 3D rotation when explicitly non-zero
      const parts = [
        `translate3d(${(-state.camX + fl.x + sx).toFixed(2)}px, ${(-state.camY + fl.y + sy).toFixed(2)}px, ${state.camZ.toFixed(2)}px)`,
      ];
      if (Math.abs(pitch) > 0.001) parts.push(`rotateX(${pitch.toFixed(3)}deg)`);
      if (Math.abs(yaw) > 0.001) parts.push(`rotateY(${yaw.toFixed(3)}deg)`);
      if (Math.abs(roll) > 0.001) parts.push(`rotateZ(${roll.toFixed(3)}deg)`);
      rigEl.style.transform = parts.join(" ");

      rigEl.style.filter = state.whipBlur > 0.25 ? `blur(${state.whipBlur.toFixed(1)}px)` : "none";

      for (let i = 0; i < planes.length; i++) {
        const p = planes[i];
        const b = calcOpticalBlurPx(p.z, state.focusZ, state.fStop, state.lensK);
        const fParts = [];
        if (b > 0.18) fParts.push(`blur(${b.toFixed(2)}px)`);
        if (p.brightness !== 1) fParts.push(`brightness(${p.brightness.toFixed(2)})`);
        if (p.extraFilter) fParts.push(p.extraFilter);
        p.el.style.filter = fParts.length ? fParts.join(" ") : "none";
      }
    }

    /** Register named multi-camera coverage angles for this scene (merges SHOT_PRESETS). */
    function defineCameras(map) {
      Object.keys(map || {}).forEach((k) => {
        cameras[k] = map[k];
      });
      return cameras;
    }

    /** Instant frame-exact cinema cut to a named camera, SHOT_PRESET, or custom spec object. */
    function cutTo(tl, camSpec, atTime) {
      const target = resolveCameraSpec(camSpec, cameras);
      const patch = {};
      ["camX", "camY", "camZ", "camRot", "camPitch", "camYaw", "perspective", "lensK", "focusZ", "fStop", "handheld"].forEach((k) => {
        if (target[k] !== undefined) patch[k] = target[k];
      });
      if (target.angle !== undefined) patch.activeAngle = target.angle;
      patch.onComplete = render;
      tl.set(state, patch, atTime);
      // Guarantee immediate render on backward/forward deterministic seek
      tl.call(render, null, atTime + 1e-4);
    }

    /** Smooth cinematic camera move (dolly, pan, lens shift, rack-focus & pitch/yaw) to target camera. */
    function moveTo(tl, camSpec, startTime, duration, ease) {
      const target = resolveCameraSpec(camSpec, cameras);
      const tweenVars = { duration: duration || 1.4, ease: ease || "power2.inOut", onUpdate: render };
      ["camX", "camY", "camZ", "camRot", "camPitch", "camYaw", "perspective", "lensK", "focusZ", "fStop", "handheld"].forEach((k) => {
        if (target[k] !== undefined) tweenVars[k] = target[k];
      });
      if (target.angle !== undefined) tl.set(state, { activeAngle: target.angle }, startTime);
      tl.to(state, tweenVars, startTime);
    }

    /** Sweeping cinema crane / jib vertical reveal combining Y travel, Z push/pull & pitch tilt. */
    function craneMove(tl, cfg, startTime, duration) {
      const c = cfg || {};
      const fromVars = {};
      const toVars = { duration: duration || 2.2, ease: c.ease || "power1.inOut", onUpdate: render };
      if (c.fromY !== undefined) fromVars.camY = c.fromY;
      if (c.toY !== undefined) toVars.camY = c.toY;
      if (c.fromZ !== undefined) fromVars.camZ = c.fromZ;
      if (c.toZ !== undefined) toVars.camZ = c.toZ;
      if (c.fromPitch !== undefined) fromVars.camPitch = c.fromPitch;
      if (c.toPitch !== undefined) toVars.camPitch = c.toPitch;
      if (c.focusZ !== undefined) toVars.focusZ = c.focusZ;
      if (Object.keys(fromVars).length) tl.fromTo(state, fromVars, toVars, startTime);
      else tl.to(state, toVars, startTime);
    }

    /** Smooth 2.5D orbital parallax sweep across depth layers (clamped safely to [-14, +14] deg). */
    function orbitParallax(tl, fromYaw, toYaw, startTime, duration, focusZ) {
      const toVars = { camYaw: clampVal(toYaw, -14, 14), duration: duration || 2.0, ease: "sine.inOut", onUpdate: render };
      if (focusZ !== undefined) toVars.focusZ = focusZ;
      tl.fromTo(state, { camYaw: clampVal(fromYaw, -14, 14) }, toVars, startTime);
    }

    /** Fast motion-blurred whip-pan transition onto another camera angle or preset. */
    function whipPan(tl, targetCamSpec, atTime, duration, dir) {
      const dur = duration || 0.28;
      const half = dur * 0.5;
      const sign = dir === -1 ? -1 : 1;
      const target = resolveCameraSpec(targetCamSpec, cameras);
      const arrivalX = target.camX !== undefined ? target.camX : 0;

      // Phase 1: Accelerate out + blur peak
      tl.to(state, { camX: "+=" + (sign * 260), whipBlur: 11, duration: half, ease: "power3.in", onUpdate: render }, atTime);
      // Midpoint: Cut optical parameters & activeAngle cleanly behind peak blur
      cutTo(tl, Object.assign({}, target, { camX: arrivalX - sign * 260 }), atTime + half);
      // Phase 2: Decelerate sharply onto target framing & clear blur
      tl.to(state, { camX: arrivalX, whipBlur: 0, duration: half, ease: "power3.out", onUpdate: render }, atTime + half + 1e-3);
    }

    /** Live optical Rack-Focus pull between depth planes. */
    function rackFocus(tl, fromZ, toZ, startTime, duration, fStopOverride) {
      if (fStopOverride !== undefined) tl.set(state, { fStop: fStopOverride }, startTime);
      tl.fromTo(
        state,
        { focusZ: fromZ },
        { focusZ: toZ, duration: duration || 0.72, ease: "power2.inOut", onUpdate: render },
        startTime
      );
    }

    /** Dramatic Vertigo / Dolly-Zoom: push camera Z while widening perspective to warp background depth. */
    function dollyZoom(tl, deltaZ, targetPerspective, startTime, duration) {
      tl.to(
        state,
        { camZ: state.camZ + deltaZ, perspective: targetPerspective, duration: duration || 1.6, ease: "power2.inOut", onUpdate: render },
        startTime
      );
    }

    /** Directional impact micro-shake (stamp slam, footstep, door thud, optical flash). */
    function impactShake(tl, startTime, amplitude, duration) {
      tl.fromTo(
        state,
        { shakeAmp: amplitude || 9.0 },
        { shakeAmp: 0, duration: duration || 0.28, ease: "power3.out", onUpdate: render },
        startTime
      );
    }

    render();
    return {
      state, render, planes, cameras,
      defineCameras, cutTo, moveTo, craneMove, orbitParallax, whipPan,
      rackFocus, dollyZoom, impactShake,
    };
  }

  /** Bind a 12fps ("on-twos") stepped character/facial pose callback inside a smooth 30fps timeline. */
  function addSteppedCharacterAction(tl, startTime, duration, poseFps, poseFn) {
    const proxy = { p: 0 };
    const totalSteps = Math.max(1, Math.round(duration * (poseFps || 12)));
    tl.to(
      proxy,
      {
        p: 1,
        duration: duration,
        ease: "none",
        onUpdate: function () {
          const raw = proxy.p;
          const stepped = Math.floor(raw * totalSteps + 1e-6) / totalSteps;
          poseFn(Math.min(1, stepped), raw);
        },
      },
      startTime
    );
  }

  /* ==========================================================================
   * 8. LIGHTING, 3-TIER DEPTH PARTICLES & DETERMINISTIC 35mm FILM GRAIN
   * ========================================================================== */

  /**
   * Populate 3 depth tiers of atmospheric particles (dust, snow, embers, rain, or bokeh).
   * Automatically inherits physical optical aperture blur from CinemaCamera3D!
   */
  function populateDepthParticles(stageEl, tl, startTime, duration, config) {
    const cfg = Object.assign(
      { type: "dust", count: 28, color: "rgba(255, 226, 155, 0.78)", vx: 45, vy: -55, seed: 13 },
      config || {}
    );
    const tiers = [
      { z: 220, count: Math.round(cfg.count * 0.22), size: [11, 17], speed: 1.85, opacity: 0.56 },
      { z: 15, count: Math.round(cfg.count * 0.43), size: [4, 8], speed: 1.0, opacity: 0.84 },
      { z: -210, count: Math.round(cfg.count * 0.35), size: [2, 4], speed: 0.48, opacity: 0.46 },
    ];

    const rand = createPRNG(cfg.seed);
    const rig = stageEl.querySelector(".c2d-camera-rig") || stageEl;

    tiers.forEach((tier) => {
      const plane = document.createElement("div");
      plane.className = "c2d-plane";
      plane.setAttribute("data-z", String(tier.z));
      rig.appendChild(plane);

      for (let i = 0; i < tier.count; i++) {
        const el = document.createElement("div");
        const sz = tier.size[0] + rand() * (tier.size[1] - tier.size[0]);
        const x0 = rand() * 1920;
        const y0 = rand() * 1080;

        if (cfg.type === "rain") {
          el.className = "c2d-rain-drop";
          el.style.cssText = `left:${x0.toFixed(1)}px;top:${y0.toFixed(1)}px;height:${(sz * 6.5).toFixed(1)}px;opacity:${tier.opacity};`;
        } else if (cfg.type === "ember") {
          el.className = "c2d-ember";
          el.style.cssText = `left:${x0.toFixed(1)}px;top:${y0.toFixed(1)}px;width:${(sz * 1.4).toFixed(1)}px;height:${(sz * 1.4).toFixed(1)}px;opacity:${tier.opacity};`;
        } else {
          el.style.cssText = `position:absolute;left:${x0.toFixed(1)}px;top:${y0.toFixed(1)}px;width:${sz.toFixed(1)}px;height:${sz.toFixed(1)}px;border-radius:50%;background:${cfg.color};opacity:${tier.opacity};`;
        }
        plane.appendChild(el);

        const dx = cfg.vx * tier.speed * duration * (0.7 + 0.6 * rand());
        const dy = cfg.vy * tier.speed * duration * (0.7 + 0.6 * rand());
        tl.to(el, { x: dx, y: dy, duration: duration, ease: "none" }, startTime);
      }
    });
  }

  /**
   * Render deterministic 35mm organic film grain into a `<canvas class="c2d-film-grain">` (low-res 320x180 upscaled for authentic cinema softness & zero lag).
   */
  function renderFilmGrain(canvasEl, t, grainFps) {
    if (!canvasEl) return;
    const w = 320, h = 180;
    if (canvasEl.width !== w || canvasEl.height !== h) {
      canvasEl.width = w;
      canvasEl.height = h;
    }
    const ctx = canvasEl.getContext("2d");
    const frameKey = Math.floor(t * (grainFps || 18));
    if (canvasEl._lastGrainKey === frameKey) return;
    canvasEl._lastGrainKey = frameKey;

    const img = ctx.createImageData(w, h);
    const data = img.data;
    const rand = createPRNG(frameKey * 7919 + 421);
    for (let i = 0; i < data.length; i += 4) {
      const v = (rand() * 255) | 0;
      data[i] = v;
      data[i + 1] = v;
      data[i + 2] = v;
      data[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
  }

  /**
   * 4-Phase Physical Action Helper: Anticipation -> Velocity-Blurred Strike -> Hard Impact Shake + Squash/Stretch -> Settle.
   */
  function addFourPhaseStrike(tl, elSelector, blurNodeSelector, stage, cfg) {
    const c = Object.assign(
      { startTime: 0, fromX: 0, fromY: -180, toX: 0, toY: 0, windUpY: -45, strikeDur: 0.18, blurXY: "0,14", shakeAmp: 9.0, squashX: 1.07, squashY: 0.93 },
      cfg || {}
    );
    const t0 = c.startTime;
    const tStrike = t0 + 0.22;
    const tHit = tStrike + c.strikeDur;

    // Phase 1: Anticipation wind-up
    tl.fromTo(elSelector, { x: c.fromX, y: c.fromY }, { x: c.fromX, y: c.fromY + c.windUpY, duration: 0.22, ease: "power2.out" }, t0);
    // Phase 2: Velocity-blurred strike
    if (blurNodeSelector) tl.set(blurNodeSelector, { attr: { stdDeviation: c.blurXY } }, tStrike);
    tl.to(elSelector, { x: c.toX, y: c.toY, duration: c.strikeDur, ease: "power4.in" }, tStrike);
    // Phase 3: Instant blur clear + impact squash & camera micro-shake
    if (blurNodeSelector) tl.set(blurNodeSelector, { attr: { stdDeviation: "0,0" } }, tHit);
    if (stage) stage.impactShake(tl, tHit, c.shakeAmp, 0.26);
    tl.to(elSelector, { scaleX: c.squashX, scaleY: c.squashY, duration: 0.06, ease: "power2.out" }, tHit);
    // Phase 4: Elastic settle
    tl.to(elSelector, { scaleX: 1.0, scaleY: 1.0, duration: 0.22, ease: "elastic.out(1, 0.5)" }, tHit + 0.06);
  }

  global.OnurononCinema2D = {
    version: "3.1.0",
    ANATOMY_LIMITS,
    LENS_PRESETS,
    SHOT_PRESETS,
    resolveCameraSpec,
    VISEME_SVG_PATHS,
    steppedTime,
    createPRNG,
    smoothstep,
    solve2BoneIK,
    createLimbChain,
    validateRigAnatomy,
    evaluateWalkCycle,
    dampedFollowThrough,
    poseBone,
    asymmetricBreath,
    evaluateBlink,
    evaluateEyeSaccade,
    textToViseme,
    injectStudioFilterBank,
    updateMicroShaders,
    updateSpriteCel,
    calcOpticalBlurPx,
    deterministicFlicker,
    handheldFloat,
    createCinemaStage,
    addSteppedCharacterAction,
    populateDepthParticles,
    renderFilmGrain,
    addFourPhaseStrike,
  };
})(window);
