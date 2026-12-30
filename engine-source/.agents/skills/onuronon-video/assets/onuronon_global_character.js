/**
 * ============================================================================
 * Onuronon Global Parametric 2.5D Vector Character Engine (v10.0 Pillar 2 Suite)
 * ============================================================================
 * Universal, character-agnostic 2D/2.5D animation rig built to animate ANY
 * historical or modern scientist, narrator, or citizen consistently across an
 * entire film — NOT tuned to a single hardcoded sprite!
 *
 * Core Studio Guarantees (v6.0 -> v10.0):
 *  1. TRUE Continuous 2.5D Cylindrical Head & Torso Turn (`yaw: -1 .. +1`)
 *     + Multi-View Graphic-Novel Turnaround Head Mounting (`dna.turnaroundHead`).
 *  2. TRUE Illustrated Graphic-Novel Body/Coat + Articulated Sleeve Vector Rig
 *     (`dna.bodyRigPuppet` / `attachBodyRigPuppet`, Pillar 2!):
 *     - Auto-switches `vtracer` illustrated coat torsos (`front | 3/4 | profile`),
 *       mounts matching articulated `upper_sleeve` + `forearm_sleeve` onto BOTH
 *       2-bone IK arms with seamless elbow joint caps, depth-shaded far arm,
 *       collar-wrap neck occlusion, and subtle soft-cloth secondary sway!
 *  3. TRUE 468-Point MediaPipe Facial Geometry Sculptor (`dna.faceGeometry`).
 *  4. TRUE Richard Williams Walk Cycle + Video-to-2D Pose Mocap (`o.mocapTrack`).
 *  5. TRUE Seamless 15-DOF Articulated 5-Finger Skeletal Hands (`OnurononVectorHands` v8.0)
 *     + Cosmos Noir shading + Audio-Synced Jaw-Drop/Whisper Lip-Sync + QA Anchors!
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

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function smoothstep(a, b, x) {
    const t = clamp((x - a) / (b - a || 1e-6), 0, 1);
    return t * t * (3 - 2 * t);
  }

  // ==========================================================================
  // GLOBAL CHARACTER DNA PRESETS (Extensible to ANY Historical/Modern Figure!)
  // ==========================================================================
  const GLOBAL_DNA_PRESETS = {
    isaac_newton: {
      name: "Isaac Newton (1665)",
      gender: "male",
      hairStyle: "scholar_locks",
      facialHair: "none",
      glasses: false,
      outfit: "scholar_coat",
      noseProfile: "aquiline",
      palette: {
        skinLight: "#f2ba7a", skinMid: "#dc9758", skinShadow: "#a96738",
        hairLight: "#6f492a", hairMid: "#472c18", hairDark: "#24140a",
        coatLight: "#4c3f35", coatMid: "#362d26", coatDark: "#1f1915",
        vestColor: "#2d241e", shirtColor: "#f2eadb", cuffShadow: "#c4b69f",
        pantColor: "#26201c", stockingColor: "#463c35", bootColor: "#191310",
        accentColor: "#d6a856", lipUpper: "#9e5c3e", lipLower: "#c9815a",
        irisColor: "#3c4b57", ink: "#17110e",
      },
    },
    marie_curie: {
      name: "Marie Curie (1898)",
      gender: "female",
      hairStyle: "victorian_bun",
      facialHair: "none",
      glasses: false,
      outfit: "victorian_blouse",
      noseProfile: "refined",
      palette: {
        skinLight: "#f3cfb3", skinMid: "#dda989", skinShadow: "#aa7457",
        hairLight: "#8a623c", hairMid: "#5b3d24", hairDark: "#2d1d12",
        coatLight: "#384457", coatMid: "#222938", coatDark: "#131722",
        vestColor: "#1b212e", shirtColor: "#e8ecf2", cuffShadow: "#9aa7b8",
        pantColor: "#1c222e", stockingColor: "#2b3240", bootColor: "#141216",
        accentColor: "#d9ccb4", lipUpper: "#9c564e", lipLower: "#c97f74",
        irisColor: "#4a7882", ink: "#151217",
      },
    },
    albert_einstein: {
      name: "Albert Einstein (1919)",
      gender: "male",
      hairStyle: "einstein_wild",
      facialHair: "mustache",
      glasses: false,
      outfit: "modern_blazer",
      noseProfile: "aquiline",
      palette: {
        skinLight: "#f1c7a6", skinMid: "#d7a07d", skinShadow: "#a56f51",
        hairLight: "#e4e6ea", hairMid: "#b8bec8", hairDark: "#7e8592",
        coatLight: "#55504a", coatMid: "#3c3834", coatDark: "#23201e",
        vestColor: "#4b453f", shirtColor: "#eef0f2", cuffShadow: "#bcc2ca",
        pantColor: "#34312e", stockingColor: "#4a4642", bootColor: "#1d1815",
        accentColor: "#7e3a32", lipUpper: "#9f6250", lipLower: "#c58672",
        irisColor: "#4f3e32", ink: "#181514",
      },
    },
    modern_scientist: {
      name: "Modern Physicist / Engineer",
      gender: "female",
      hairStyle: "sleek_bob",
      facialHair: "none",
      glasses: "round",
      outfit: "lab_coat",
      noseProfile: "refined",
      palette: {
        skinLight: "#ecc19d", skinMid: "#d19b74", skinShadow: "#9d6a49",
        hairLight: "#4c382c", hairMid: "#2a1e18", hairDark: "#150e0b",
        coatLight: "#f1f5f9", coatMid: "#dbe3ec", coatDark: "#9eb0c4",
        vestColor: "#2a4563", shirtColor: "#1f324a", cuffShadow: "#b7c4d3",
        pantColor: "#1e293b", stockingColor: "#334155", bootColor: "#151b24",
        accentColor: "#38bdf8", lipUpper: "#9e544c", lipLower: "#c87b72",
        irisColor: "#3f5a4a", ink: "#131720",
      },
    },
    cosmos_faraday: {
      name: "Michael Faraday (1845 — Cosmos Noir)",
      gender: "male",
      hairStyle: "scholar_locks",
      facialHair: "none",
      glasses: false,
      outfit: "scholar_coat",
      noseProfile: "aquiline",
      cosmosNoir: true,
      palette: {
        skinLight: "#e3b883", skinMid: "#b88652", skinShadow: "#6d4827",
        hairLight: "#dcdad1", hairMid: "#aba89e", hairDark: "#5c5952",
        coatLight: "#2c382a", coatMid: "#192218", coatDark: "#090c09",
        vestColor: "#121811", shirtColor: "#e8e2d0", cuffShadow: "#9c9482",
        pantColor: "#121512", stockingColor: "#1f241f", bootColor: "#090809",
        accentColor: "#14110f", lipUpper: "#7c4c34", lipLower: "#b8825a",
        irisColor: "#2a241e", ink: "#080709",
      },
    },
  };

  // ==========================================================================
  // BIOMECHANICAL RICHARD WILLIAMS WALK CYCLE SOLVER (NO CROUCHED KNEES!)
  // ==========================================================================
  function solve2BoneLegIK(hipX, hipY, footX, footY, L1, L2, facing) {
    const f = facing >= 0 ? 1 : -1;
    const dx = footX - hipX;
    const dy = footY - hipY;
    const maxReach = (L1 + L2) * 0.996;
    const minReach = Math.abs(L1 - L2) + 8;
    const d = clamp(Math.hypot(dx, dy), minReach, maxReach);

    const baseFwd = Math.atan2(dx, dy);
    const cosA = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
    const alpha = Math.acos(cosA);
    const cosB = clamp((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1);
    const kneeFlex = Math.PI - Math.acos(cosB);

    return {
      thighRotDeg: -(baseFwd + f * alpha) * DEG,
      shinLocalRotDeg: (f * kneeFlex) * DEG,
      kneeAngleDeg: 180 - kneeFlex * DEG,
    };
  }

  /**
   * Richard Williams 4-Phase Biomechanical Walk Gait (Contact -> Down -> Passing -> Up).
   * Guarantees tall upright posture (`hipY = -0.946..-0.990 * (L1+L2)`),
   * near-straight `168°–177°` stance knees, gentle `18°` recoil flex (NEVER crouched!),
   * and natural low `0.16H` swing foot clearance!
   */
  function solveNaturalWalk(t, opts) {
    const o = Object.assign({
      mode: "walk",          // "walk" | "stand" | "sit"
      H: 100,
      L1: 172,
      L2: 166,
      ankleDrop: 24,
      cyclesPerSec: 0.78,    // calm dignified human walking cadence (~94 steps/min)
      strideFrac: 1.04,      // natural stride half-span (~1.04H total step distance!)
      liftFrac: 0.165,       // natural low foot lift (NOT high-stepping march!)
      fps: 24,               // smooth cinema 24fps walk interpolation
    }, opts || {});

    const C2D = global.OnurononCinema2D;
    const qt = C2D ? C2D.steppedTime(t, o.fps) : t;
    const H = o.H;
    const legTotal = o.L1 + o.L2;
    const groundAnkleY = -o.ankleDrop;

    if (o.mode === "stand") {
      const sway = Math.sin(qt * 1.3) * (0.04 * H);
      const hipY = groundAnkleY - legTotal * 0.986 + Math.sin(qt * 2.6) * (0.012 * H);
      return {
        hipX: sway, hipY,
        frontFoot: { x: 0.22 * H, y: groundAnkleY, pitchDeg: 0 },
        backFoot: { x: -0.22 * H, y: groundAnkleY, pitchDeg: 0 },
        armSwingDeg: Math.sin(qt * 1.3) * 2.5,
        coatLagDeg: Math.sin(qt * 1.3 - 0.5) * 2,
        torsoLeanDeg: 1.0,
        yawTwist: Math.sin(qt * 1.3) * 0.02,
      };
    }

    if (o.mode === "sit") {
      return {
        hipX: 0, hipY: groundAnkleY - legTotal * 0.56,
        frontFoot: { x: 1.52 * H, y: groundAnkleY, pitchDeg: 0 },
        backFoot: { x: 1.18 * H, y: groundAnkleY, pitchDeg: 0 },
        armSwingDeg: 0, coatLagDeg: 8, torsoLeanDeg: 4, yawTwist: 0,
      };
    }

    const phase = qt * o.cyclesPerSec * Math.PI * 2;
    const halfStride = o.strideFrac * H * 0.52;
    const liftH = o.liftFrac * H;

    // Richard Williams pelvis vertical curve:
    // Lowest at Down (45° / 225° -> 0.948 * legTotal)
    // Highest at Up (135° / 315° -> 0.988 * legTotal)
    // Contact (0° / 180°) ≈ 0.968 * legTotal -> front & back legs extend naturally to ~168°-174°!
    const hipFrac = 0.968 - 0.020 * Math.sin(2 * phase);
    const hipY = groundAnkleY - legTotal * hipFrac;

    function evalFoot(ph) {
      const p = ((ph % (Math.PI * 2)) + Math.PI * 2) % (Math.PI * 2);
      if (p <= Math.PI) {
        // STANCE PHASE: Foot glides backward at constant ground speed (ZERO sliding / ZERO sinking!)
        const u = p / Math.PI; // 0 = heel strike front, 0.5 = flat under hip, 1 = toe push-off back
        const x = lerp(halfStride, -halfStride, u);
        const y = groundAnkleY;
        // Heel-strike (-13 deg at u=0) -> flat stance (0 deg across u=0.14..0.78) -> toe push-off (+18 deg at u=1)
        let pitchDeg = 0;
        if (u < 0.14) pitchDeg = -13 * (1 - u / 0.14);
        else if (u > 0.78) pitchDeg = 18 * ((u - 0.78) / 0.22);
        return { x, y, pitchDeg };
      } else {
        // SWING PHASE: Low natural arc lifting only ~0.165H off ground!
        const u = (p - Math.PI) / Math.PI; // 0 = leaving back toe, 1 = approaching front heel strike
        const x = lerp(-halfStride, halfStride, smoothstep(0, 1, u));
        // Slight asymmetric swing height peak near u = 0.42 (passing)
        const y = groundAnkleY - Math.sin(Math.pow(u, 0.85) * Math.PI) * liftH;
        // Toe lags slightly pointing down at lift-off (+14 deg), levels at passing, cocks up (-12 deg) for heel-strike!
        const pitchDeg = lerp(14, -12, smoothstep(0.15, 0.92, u));
        return { x, y, pitchDeg };
      }
    }

    const frontFoot = evalFoot(phase);
    const backFoot = evalFoot(phase + Math.PI);

    // Opposite-phase arm swing (right arm swings back as right leg steps forward!)
    const armSwingDeg = -Math.cos(phase) * 19;
    // Coat & hair lag gently behind forward stride
    const coatLagDeg = 6 + Math.sin(2 * phase - 0.9) * 3.8;
    // Natural counter-rotation of shoulders during walking
    const yawTwist = Math.cos(phase) * 0.045;

    return {
      hipX: 0, hipY, frontFoot, backFoot, armSwingDeg, coatLagDeg,
      torsoLeanDeg: 2.8 + Math.sin(2 * phase) * 0.8,
      yawTwist,
    };
  }

  // ==========================================================================
  // WHISPER WORD-LEVEL PHONEME-TO-VISEME MAPPER (WITH JAW DROP AMPLITUDE!)
  // ==========================================================================
  const VISEME_RULES = [
    [/[aāä]/i, { code: "A", jaw: 1.00, w: 0.95, h: 1.00 }],
    [/[oōuūw]/i, { code: "O", jaw: 0.78, w: 0.58, h: 0.90 }],
    [/[eēiīy]/i, { code: "E", jaw: 0.46, w: 1.08, h: 0.56 }],
    [/[fv]/i, { code: "F", jaw: 0.22, w: 0.92, h: 0.30 }],
    [/[ltdnrsz]/i, { code: "L", jaw: 0.35, w: 0.88, h: 0.42 }],
    [/[mbp]/i, { code: "M", jaw: 0.00, w: 0.96, h: 0.00 }],
  ];

  function evaluateWhisperLipSync(words, t) {
    if (!words || !words.length) return { code: "closed", jaw: 0, w: 1, h: 0, activeWord: null };
    for (let i = 0; i < words.length; i++) {
      const item = words[i];
      if (t >= item.start && t <= item.end) {
        const clean = String(item.word || "").replace(/[^a-zA-Z]/g, "");
        if (!clean) return { code: "closed", jaw: 0, w: 1, h: 0, activeWord: item };
        const dur = Math.max(0.05, item.end - item.start);
        const u = clamp((t - item.start) / dur, 0, 0.999);
        // Smooth envelope at very start/end of word so mouth doesn't snap abruptly
        const edgeEnv = smoothstep(0, 0.08, u) * smoothstep(1, 0.90, u);
        const ch = clean[Math.floor(u * clean.length)];
        let spec = { code: "E", jaw: 0.45, w: 0.95, h: 0.50 };
        for (let k = 0; k < VISEME_RULES.length; k++) {
          if (VISEME_RULES[k][0].test(ch)) {
            spec = VISEME_RULES[k][1];
            break;
          }
        }
        return {
          code: spec.code,
          jaw: spec.jaw * edgeEnv,
          w: spec.w,
          h: spec.h * edgeEnv,
          activeWord: item,
        };
      }
    }
    return { code: "closed", jaw: 0, w: 1, h: 0, activeWord: null };
  }

  // ==========================================================================
  // UNIVERSAL PARAMETRIC 2.5D CHARACTER BUILDER (WORKS FOR ANY CHARACTER!)
  // ==========================================================================
  function createGlobalCharacter(parentSvg, opts) {
    const presetDna = (opts && opts.preset && GLOBAL_DNA_PRESETS[opts.preset]) || GLOBAL_DNA_PRESETS.isaac_newton;
    const dna = Object.assign({
      id: "gchar",
      x: 960,
      y: 780,
      scale: 1.0,
      H: 100, // Single Loomis cranial unit!
      mode: "waist_up", // "waist_up" | "full_body"
      initialYaw: 0.48, // -1 (Left 90°) .. 0 (Front) .. +1 (Right 90°)
      rightPose: "open_explain",
      leftPose: "relaxed_walk",
    }, presetDna, opts || {});
    const P = Object.assign({}, presetDna.palette, (opts && opts.palette) || {});
    const H = dna.H;
    const isFemale = dna.gender === "female";
    const isNoir = !!dna.cosmosNoir;
    const ink = isNoir ? "#070609" : (P.ink || "#16110e");

    // Strict Loomis 7.5-Head Parametric Proportions derived from H!
    const M = {
      H,
      frontShoulderW: (isFemale ? 1.54 : 1.78) * H,
      sideTorsoDepth: (isFemale ? 1.08 : 1.24) * H,
      waistFrontW: (isFemale ? 1.08 : 1.32) * H,
      waistSideD: (isFemale ? 0.88 : 1.04) * H,
      torsoH: (isFemale ? 1.98 : 2.06) * H,
      neckH: (isFemale ? 0.30 : 0.25) * H,
      upperArmLen: (isFemale ? 1.32 : 1.38) * H,
      forearmLen: (isFemale ? 1.12 : 1.18) * H,
      upperArmHalfW: (isFemale ? 0.175 : 0.205) * H,
      forearmHalfW: (isFemale ? 0.135 : 0.160) * H,
      handLen: (isFemale ? 0.74 : 0.78) * H,
      thighLen: (isFemale ? 1.68 : 1.72) * H,
      shinLen: (isFemale ? 1.62 : 1.66) * H,
      ankleDrop: 0.24 * H,
    };

    const root = el("g", {
      id: dna.id,
      class: "v2d-global-char",
      "data-rig-part": "root",
      "data-char-id": dna.id,
      transform: `translate(${dna.x}, ${dna.y}) scale(${dna.scale})`,
    }, parentSvg);

    // STRICT ANATOMICAL PAINTER'S Z-ORDER (Physically impossible for near arm to clip behind legs or coat!):
    // 1. shadow -> 2. farArmRoot -> 3. legsBack -> 4. legsFront -> 5. bodyRoot(torso -> head -> collarFront -> nearArmLayer)
    const shadow = el("ellipse", {
      cx: 0, cy: 3, rx: (0.95 * H).toFixed(1), ry: (0.14 * H).toFixed(1),
      fill: "rgba(8, 6, 12, 0.38)", opacity: dna.mode === "full_body" ? 1 : 0,
    }, root);

    const farArmRoot = el("g", { class: "v2d-g-far-arm-root", "data-rig-part": "far_arm" }, root);
    const farArmLayer = el("g", { class: "v2d-g-far-arm" }, farArmRoot);
    const legsBack = el("g", { class: "v2d-g-legs-back", "data-rig-part": "legs_back" }, root);
    const legsFront = el("g", { class: "v2d-g-legs-front", "data-rig-part": "legs_front" }, root);
    const bodyRoot = el("g", { class: "v2d-g-body-root", "data-rig-part": "body" }, root);
    const torsoGroup = el("g", { class: "v2d-g-torso", "data-rig-part": "torso" }, bodyRoot);
    const headGroup = el("g", { class: "v2d-g-head", "data-rig-part": "head" }, bodyRoot);
    const collarFrontGroup = el("g", { class: "v2d-g-collar-front", "data-rig-part": "collar" }, bodyRoot);
    const nearArmLayer = el("g", { class: "v2d-g-near-arm", "data-rig-part": "near_arm" }, bodyRoot);

    // Invisible 1px semantic QA anchors (used by `audit_vector_rig.py` to verify 0px joint detachment!)
    const qaNeckTorso = el("circle", { r: "1", fill: "none", "data-rig-anchor": "neck_torso" }, torsoGroup);
    const qaNeckHead = el("circle", { r: "1", fill: "none", "data-rig-anchor": "neck_head" }, headGroup);
    const qaEyeCenter = el("circle", { r: "1", fill: "none", "data-rig-anchor": "eye_center" }, headGroup);
    const qaNearShoulderTorso = el("circle", { r: "1", fill: "none", "data-rig-anchor": "near_shoulder_torso" }, torsoGroup);

    // Multi-View Graphic-Novel Turnaround Container (Feature #1: Front | 3/4 | Profile `vtracer` SVG heads!)
    const proceduralHeadLayer = el("g", { class: "v2d-g-procedural-head" }, headGroup);
    const turnaroundHeadLayer = el("g", { class: "v2d-g-turnaround-head", opacity: "0" }, headGroup);
    const turnaroundSlots = {};
    let hasTurnaroundHead = false;

    // Shared per-character SVG <defs> for far-arm depth shading & collar-wrap clip paths!
    const charDefs = el("defs", {}, root);
    const farShadeId = `${dna.id}-far-arm-shade`;
    const farShadeF = el("filter", { id: farShadeId, x: "-10%", y: "-10%", width: "120%", height: "120%" }, charDefs);
    el("feColorMatrix", {
      type: "matrix",
      values: "0.70 0 0 0 0  0 0.68 0 0 0  0 0 0.66 0 0  0 0 0 1 0",
    }, farShadeF);

    // ------------------------------------------------------------------------
    // A. FULL-BODY LEGS + COAT TAIL / SKIRT (ONLY WHEN mode === "full_body")
    // ------------------------------------------------------------------------
    let frontLeg = null, backLeg = null, coatTailBack = null, coatFlapFront = null, skirtG = null;
    if (dna.mode === "full_body") {
      const legW = (isFemale ? 0.21 : 0.24) * H;
      const makeLeg = (parent, isBack) => {
        const thigh = el("g", {}, parent);
        const fP = isBack ? P.coatDark : P.pantColor;
        const fS = isBack ? "#26211e" : P.stockingColor;
        el("path", {
          d: `M ${-legW * 0.90},0 C ${-legW * 0.92},${-legW * 0.55} ${legW * 0.92},${-legW * 0.55} ${legW * 0.90},0 L ${legW * 0.66},${M.thighLen} C ${legW * 0.56},${M.thighLen + legW * 0.48} ${-legW * 0.56},${M.thighLen + legW * 0.48} ${-legW * 0.66},${M.thighLen} Z`,
          fill: fP, stroke: ink, "stroke-width": 2.6, "stroke-linejoin": "round",
        }, thigh);
        const shin = el("g", { transform: `translate(0, ${M.thighLen})` }, thigh);
        el("circle", { cx: 0, cy: 0, r: (legW * 0.62).toFixed(1), fill: fP }, shin);
        el("path", {
          d: `M ${-legW * 0.62},0 L ${-legW * 0.42},${M.shinLen * 0.58} L ${legW * 0.42},${M.shinLen * 0.58} L ${legW * 0.62},0 Z`,
          fill: fS, stroke: ink, "stroke-width": 2.4, "stroke-linejoin": "round",
        }, shin);
        el("path", {
          d: `M ${-legW * 0.46},${M.shinLen * 0.50} L ${-legW * 0.38},${M.shinLen} L ${legW * 0.40},${M.shinLen} L ${legW * 0.46},${M.shinLen * 0.50} Z`,
          fill: P.bootColor, stroke: ink, "stroke-width": 2.4, "stroke-linejoin": "round",
        }, shin);
        const foot = el("g", { transform: `translate(0, ${M.shinLen})` }, shin);
        const fh = M.ankleDrop;
        const fl = 0.84 * H;
        el("path", {
          d: `M ${-legW * 0.40},-4 L ${-legW * 0.44},${fh} L ${fl * 0.86},${fh} C ${fl * 1.04},${fh} ${fl * 1.04},${fh * 0.36} ${fl * 0.72},${fh * 0.26} L ${legW * 0.42},-4 Z`,
          fill: P.bootColor, stroke: ink, "stroke-width": 2.4, "stroke-linejoin": "round",
        }, foot);
        el("rect", {
          x: (fl * 0.25).toFixed(1), y: (fh * 0.16).toFixed(1), width: (0.14 * H).toFixed(1), height: (0.11 * H).toFixed(1), rx: 2,
          fill: P.accentColor, stroke: ink, "stroke-width": 1.3,
        }, foot);
        return { thigh, shin, foot };
      };
      backLeg = makeLeg(legsBack, true);
      frontLeg = makeLeg(legsFront, false);

      coatTailBack = el("g", {}, legsBack);
      if (dna.outfit === "victorian_blouse") {
        skirtG = el("g", {}, legsFront);
        el("path", {
          d: `M ${-0.54 * H},-8 L ${0.50 * H},-8 L ${0.98 * H},${2.88 * H} Q 0,${3.04 * H} ${-1.02 * H},${2.86 * H} Z`,
          fill: P.coatMid, stroke: ink, "stroke-width": 2.8, "stroke-linejoin": "round",
        }, skirtG);
      } else {
        // Subtle rear split coat vent tucked cleanly behind back thigh (front coat hem is unified into torsoBody!)
        el("path", {
          d: `M ${-0.44 * H},-6 L ${0.14 * H},-6 C ${0.12 * H},${0.34 * H} ${0.02 * H},${0.70 * H} ${-0.14 * H},${0.86 * H} Q ${-0.38 * H},${0.92 * H} ${-0.58 * H},${0.76 * H} Z`,
          fill: P.coatDark, stroke: ink, "stroke-width": 2.4, "stroke-linejoin": "round",
        }, coatTailBack);
      }
    }

    // ------------------------------------------------------------------------
    // B. UNIFIED CONTINUOUS 2.5D SUIT TORSO + WRAPPED FRONT COLLAR OVERLAY!
    // ------------------------------------------------------------------------
    const proceduralTorsoLayer = el("g", { class: "v2d-g-procedural-torso" }, torsoGroup);
    const illustratedTorsoLayer = el("g", { class: "v2d-g-illustrated-torso", opacity: "0" }, torsoGroup);
    const torsoBody = el("path", { fill: P.coatMid, stroke: ink, "stroke-width": isNoir ? 3.5 : 3.0, "stroke-linejoin": "round" }, proceduralTorsoLayer);
    const torsoShade = el("path", { fill: isNoir ? "#070609" : P.coatDark, opacity: isNoir ? "0.92" : "0.78" }, proceduralTorsoLayer);
    const torsoNoirFold = el("path", { fill: "#070609", opacity: isNoir ? "0.86" : "0" }, proceduralTorsoLayer);
    const torsoHighlight = el("path", { fill: P.coatLight, opacity: isNoir ? "0.62" : "0.72" }, proceduralTorsoLayer);
    const placketLine = el("path", { fill: "none", stroke: ink, "stroke-width": 2.4, "stroke-linecap": "round" }, proceduralTorsoLayer);
    const buttonsG = el("g", {}, proceduralTorsoLayer);
    const buttons = [0, 1, 2, 3].map(() => el("circle", { r: (0.040 * H).toFixed(1), fill: P.accentColor, stroke: ink, "stroke-width": 1.6 }, buttonsG));

    // Shirt V, collar wings, and suit lapels live in `collarFrontGroup` (drawn ON TOP of the neck base
    // so the collar genuinely wraps AROUND the neck with ZERO horizontal cut line!)
    const proceduralCollarLayer = el("g", { class: "v2d-g-procedural-collar" }, collarFrontGroup);
    const illustratedCollarLayer = el("g", { class: "v2d-g-illustrated-collar", opacity: "0" }, collarFrontGroup);
    const shirtV = el("path", { fill: P.shirtColor, stroke: ink, "stroke-width": 2.3, "stroke-linejoin": "round" }, proceduralCollarLayer);
    const collarLeft = el("path", { fill: P.shirtColor, stroke: ink, "stroke-width": 2.4, "stroke-linejoin": "round" }, proceduralCollarLayer);
    const collarRight = el("path", { fill: P.shirtColor, stroke: ink, "stroke-width": 2.4, "stroke-linejoin": "round" }, proceduralCollarLayer);
    const lapelLeft = el("path", { fill: P.coatLight, stroke: ink, "stroke-width": 2.3, "stroke-linejoin": "round" }, proceduralCollarLayer);
    const lapelRight = el("path", { fill: P.coatLight, stroke: ink, "stroke-width": 2.3, "stroke-linejoin": "round" }, proceduralCollarLayer);

    const bodyRigTorsoSlots = {};
    const bodyRigCollarSlots = {};
    let hasBodyRigTorso = false;
    let hasBodyRigSleeves = false;
    let activeBodyRigMeta = null;

    // ------------------------------------------------------------------------
    // C. CONTINUOUS 2.5D PARAMETRIC HEAD (TRUE FRONT <-> 3/4 <-> 90° PROFILE!)
    // ------------------------------------------------------------------------
    const hairBackG = el("g", { class: "v2d-g-hair-back" }, proceduralHeadLayer);
    const hairBackPath = el("path", { fill: P.hairDark, stroke: ink, "stroke-width": 2.8, "stroke-linejoin": "round" }, hairBackG);
    const hairBackMid = el("path", { fill: P.hairMid, opacity: "0.86" }, hairBackG);
    const chignonBun = el("ellipse", { fill: P.hairMid, stroke: ink, "stroke-width": 2.7, opacity: dna.hairStyle === "victorian_bun" ? 1 : 0 }, hairBackG);

    const farEar = el("path", { fill: P.skinShadow, stroke: ink, "stroke-width": 2.3, "stroke-linejoin": "round" }, proceduralHeadLayer);
    const neckPath = el("path", { fill: P.skinMid, stroke: ink, "stroke-width": 2.7, "stroke-linejoin": "round" }, proceduralHeadLayer);
    const neckShadow = el("path", { fill: P.skinShadow, opacity: "0.78" }, proceduralHeadLayer);

    // Sculpted 2.5D Cranium + Lower Jaw (jaw drops dynamically during lip-sync!)
    const headBase = el("path", { fill: P.skinLight, stroke: ink, "stroke-width": isNoir ? 3.3 : 2.9, "stroke-linejoin": "round" }, proceduralHeadLayer);
    const cheekShadow = el("path", { fill: P.skinMid, opacity: isNoir ? "0.88" : "0.68" }, proceduralHeadLayer);
    const noirFaceBlock = el("path", { fill: "#08070a", opacity: isNoir ? "0.82" : "0" }, proceduralHeadLayer);
    const jawShadow = el("path", { fill: isNoir ? "#08070a" : P.skinShadow, opacity: isNoir ? "0.90" : "0.42" }, proceduralHeadLayer);
    const faceEtchLines = el("path", { fill: "none", stroke: ink, "stroke-width": 1.8, "stroke-linecap": "round", opacity: isNoir ? "0.72" : "0" }, proceduralHeadLayer);

    // Far Eye & Near Eye (Cosmos Noir uses sharp angular almond lids, warm parchment sclera & orbital shadows!)
    function makeEye(parent) {
      const g = el("g", {}, parent);
      const orbitalShade = el("path", { fill: P.skinShadow, opacity: isNoir ? "0.55" : "0" }, g);
      const sclera = el("path", { fill: isNoir ? "#e3dac6" : "#f6f2eb", stroke: ink, "stroke-width": isNoir ? 2.2 : 1.9, "stroke-linejoin": "round" }, g);
      const irisG = el("g", {}, g);
      const iris = el("ellipse", { cx: 0, cy: 0, rx: ((isNoir ? 0.038 : 0.048) * H).toFixed(1), ry: ((isNoir ? 0.040 : 0.050) * H).toFixed(1), fill: P.irisColor, stroke: ink, "stroke-width": 1.1 }, irisG);
      const pupil = el("circle", { cx: 0, cy: 0, r: ((isNoir ? 0.022 : 0.025) * H).toFixed(1), fill: "#0a080c" }, irisG);
      el("circle", { cx: (0.014 * H).toFixed(1), cy: (-0.014 * H).toFixed(1), r: ((isNoir ? 0.008 : 0.014) * H).toFixed(1), fill: "#f8f4e8", opacity: isNoir ? "0.65" : "1" }, irisG);
      const upperLash = el("path", { fill: "none", stroke: ink, "stroke-width": isNoir ? 4.2 : (isFemale ? 3.2 : 2.6), "stroke-linecap": "round" }, g);
      const lid = el("path", { fill: P.skinMid, stroke: ink, "stroke-width": 2.0, opacity: 0 }, g);
      return { g, orbitalShade, sclera, irisG, iris, pupil, upperLash, lid };
    }
    const farEye = makeEye(proceduralHeadLayer);
    const nearEye = makeEye(proceduralHeadLayer);

    // Expressive Brows (independent mood arcs!)
    const farBrow = el("path", { fill: "none", stroke: P.hairDark, "stroke-width": isFemale ? 3.2 : 4.4, "stroke-linecap": "round" }, proceduralHeadLayer);
    const nearBrow = el("path", { fill: "none", stroke: P.hairDark, "stroke-width": isFemale ? 3.4 : 4.8, "stroke-linecap": "round" }, proceduralHeadLayer);

    // Sculpted Nose (bridge + underside shadow + protruding profile contour!)
    const noseFill = el("path", { fill: P.skinLight, stroke: ink, "stroke-width": 2.5, "stroke-linejoin": "round", "stroke-linecap": "round" }, proceduralHeadLayer);
    const noseShade = el("path", { fill: P.skinShadow, opacity: "0.42" }, proceduralHeadLayer);

    // Real Multi-Part Speaking Mouth (mounted on headGroup so BOTH procedural AND turnaround heads speak!)
    const mouthGroup = el("g", { class: "v2d-g-mouth", "data-rig-part": "mouth" }, headGroup);
    const mouthCavity = el("path", { fill: "#341215", stroke: ink, "stroke-width": 2.1, "stroke-linejoin": "round" }, mouthGroup);
    const mouthTeeth = el("path", { fill: "#f5f0e6", opacity: 0 }, mouthGroup);
    const mouthTongue = el("path", { fill: "#b85555", opacity: 0 }, mouthGroup);
    const mouthUpperLip = el("path", { fill: P.lipUpper, stroke: ink, "stroke-width": 1.8, "stroke-linejoin": "round" }, mouthGroup);
    const mouthLowerLip = el("path", { fill: P.lipLower, stroke: ink, "stroke-width": 1.6, "stroke-linejoin": "round" }, mouthGroup);

    // Optional Mustache & True 2.5D Rotating Glasses (foreshortened lenses + side temple arm over ear!)
    const mustache = el("path", { fill: P.hairMid, stroke: ink, "stroke-width": 2.2, opacity: dna.facialHair === "mustache" ? 1 : 0 }, proceduralHeadLayer);
    const glassesG = el("g", { opacity: dna.glasses ? 1 : 0 }, proceduralHeadLayer);
    const glassFar = el("ellipse", { fill: "rgba(180,235,255,0.18)", stroke: "#2d2620", "stroke-width": 2.4 }, glassesG);
    const glassBridge = el("path", { fill: "none", stroke: "#2d2620", "stroke-width": 2.4, "stroke-linecap": "round" }, glassesG);
    const glassTemple = el("path", { fill: "none", stroke: "#2d2620", "stroke-width": 2.6, "stroke-linecap": "round" }, glassesG);
    const glassNear = el("ellipse", { fill: "rgba(180,235,255,0.22)", stroke: "#2d2620", "stroke-width": 2.8 }, glassesG);

    const nearEar = el("path", { fill: P.skinMid, stroke: ink, "stroke-width": 2.4, "stroke-linejoin": "round" }, proceduralHeadLayer);
    const hairFrontG = el("g", { class: "v2d-g-hair-front" }, proceduralHeadLayer);
    const hairFrontPath = el("path", { fill: P.hairMid, stroke: ink, "stroke-width": 2.8, "stroke-linejoin": "round" }, hairFrontG);
    const hairFrontHi = el("path", { fill: "none", stroke: P.hairLight, "stroke-width": 3.8, "stroke-linecap": "round", opacity: "0.78" }, hairFrontG);

    /**
     * Mount a 3-Angle Graphic-Novel `vtracer` Turnaround Head (`front`, `three_quarter`, `profile`)
     * directly onto this Global Character with locked Loomis cranial scale & calibrated lip-sync!
     */
    function attachTurnaroundHead(viewsObj) {
      if (!viewsObj) return;
      ["front", "three_quarter", "profile"].forEach((viewKey) => {
        const v = viewsObj[viewKey];
        if (!v || !v.innerSvg) return;
        const slot = el("g", { class: `v2d-turnaround-slot-${viewKey}`, opacity: "0" }, turnaroundHeadLayer);
        // Normalize every view to identical Loomis cranial height (~1.42H including hair/neck!)
        const targetH = (v.targetHeadH || 1.44) * H;
        const s = targetH / Math.max(1, v.h);
        const ax = (v.neckAnchorXFrac !== undefined ? v.neckAnchorXFrac : 0.50) * v.w;
        const ay = (v.neckAnchorYFrac !== undefined ? v.neckAnchorYFrac : 0.90) * v.h;
        const viewShiftX = (viewKey === "profile" ? 0.02 * H : 0) + (v.offsetX || 0);
        const viewShiftY = (v.offsetY !== undefined ? v.offsetY : (viewKey === "profile" ? 0.30 * H : 0.24 * H));
        const inner = el("g", {
          transform: `translate(${viewShiftX.toFixed(1)}, ${viewShiftY.toFixed(1)}) scale(${s.toFixed(4)}) translate(${(-ax).toFixed(1)}, ${(-ay).toFixed(1)})`,
        }, slot);
        inner.innerHTML = v.innerSvg;
        turnaroundSlots[viewKey] = { slot, meta: v, scale: s, ax, ay };
        hasTurnaroundHead = true;
      });
      if (hasTurnaroundHead) {
        proceduralHeadLayer.setAttribute("opacity", "0");
        turnaroundHeadLayer.setAttribute("opacity", "1");
        headGroup.appendChild(mouthGroup); // Ensure lip-sync mouth renders cleanly on top of turnaround art!
      }
    }
    if (dna.turnaroundHead) attachTurnaroundHead(dna.turnaroundHead);

    // ------------------------------------------------------------------------
    // D. BOTH ARMS WITH TRUE 15-DOF ARTICULATED 5-FINGER SKELETAL HANDS!
    // ------------------------------------------------------------------------
    function makeArticulatedArm(parent, side, initPose) {
      const isLeft = side === "left";
      const upper = el("g", { class: `v2d-g-arm-upper-${side}`, "data-rig-part": `${side}_upper_arm` }, parent);
      const fore = el("g", { class: `v2d-g-arm-fore-${side}`, "data-rig-part": `${side}_forearm` }, upper);
      const hand = el("g", { class: `v2d-g-arm-hand-${side}`, "data-rig-part": `${side}_hand` }, fore);
      const propSocket = el("g", { class: `v2d-g-prop-${side}` }, hand);
      el("circle", { cx: 0, cy: 0, r: "1", fill: "none", "data-rig-anchor": `${side}_shoulder_arm` }, upper);
      el("circle", { cx: 0, cy: M.forearmLen, r: "1", fill: "none", "data-rig-anchor": `${side}_wrist_arm` }, fore);
      el("circle", { cx: 0, cy: 0, r: "1", fill: "none", "data-rig-anchor": `${side}_wrist_hand` }, hand);

      const L1 = M.upperArmLen, L2 = M.forearmLen;
      const w1 = M.upperArmHalfW, w2 = M.forearmHalfW;
      const cL = isLeft ? P.coatMid : P.coatLight;
      const cM = isLeft ? P.coatDark : P.coatMid;
      const cD = P.coatDark;

      // Upper sleeve (procedural fallback + illustrated Pillar 2 sleeve slot!)
      const ua = el("g", { class: "v2d-g-proc-upper-sleeve" }, upper);
      const uaIllus = el("g", { class: "v2d-g-illus-upper-sleeve", opacity: "0" }, upper);
      upper.insertBefore(ua, fore);
      upper.insertBefore(uaIllus, fore);
      el("path", {
        d: `M ${-w1},2 C ${-w1 * 1.04},${-w1 * 0.90} ${-w1 * 0.42},${-w1 * 1.12} ${w1 * 0.14},${-w1 * 1.06} C ${w1 * 0.78},${-w1 * 0.96} ${w1 * 1.02},${-w1 * 0.42} ${w1 * 0.96},10 L ${w2 * 0.98},${L1} C ${w2 * 0.86},${L1 + w2 * 0.70} ${-w2 * 0.86},${L1 + w2 * 0.70} ${-w2 * 0.98},${L1} Z`,
        fill: cM, stroke: ink, "stroke-width": 2.7, "stroke-linejoin": "round",
      }, ua);
      if (!isLeft) {
        el("path", {
          d: `M ${-w1 * 0.74},-6 C ${-w1 * 0.54},${-w1 * 0.86} ${w1 * 0.22},${-w1 * 0.88} ${w1 * 0.68},${-w1 * 0.48} L ${w2 * 0.68},${L1 - 10} L ${w2 * 0.08},${L1 - 12} L ${-w1 * 0.30},6 Z`,
          fill: cL, opacity: isNoir ? "0.62" : "0.75",
        }, ua);
        if (isNoir) {
          // Angular black graphic-novel crease wedge on inner elbow/bicep!
          el("path", {
            d: `M ${-w1 * 0.94},12 L ${-w1 * 0.25},${L1 * 0.45} L ${-w2 * 0.92},${L1} L ${-w2 * 0.98},${L1} Z`,
            fill: "#070609", opacity: "0.86",
          }, ua);
        }
      }

      // Forearm sleeve (procedural fallback + illustrated Pillar 2 sleeve slot!)
      const fa = el("g", { class: "v2d-g-proc-fore-sleeve" }, fore);
      const faIllus = el("g", { class: "v2d-g-illus-fore-sleeve", opacity: "0" }, fore);
      fore.insertBefore(fa, hand);
      fore.insertBefore(faIllus, hand);
      el("circle", { cx: 0, cy: 0, r: (w2 * 0.95).toFixed(1), fill: cM }, fa);
      el("path", {
        d: `M ${-w2 * 0.96},-2 L ${-w2 * 0.84},${L2 - 16} L ${w2 * 0.82},${L2 - 16} L ${w2 * 0.94},-2`,
        fill: cM, stroke: ink, "stroke-width": 2.6, "stroke-linejoin": "round",
      }, fa);
      el("path", {
        d: `M ${-w2 * 0.98},${L2 - 20} L ${w2 * 0.94},${L2 - 20} L ${w2 * 0.92},${L2 - 6} L ${-w2 * 0.96},${L2 - 6} Z`,
        fill: cD, stroke: ink, "stroke-width": 2.5, "stroke-linejoin": "round",
      }, fa);

      // Articulated 5-finger skeletal hand (v8.0 with optional Cosmos Noir core shadows!)
      const handRig = global.OnurononVectorHands.mountAnatomicalHand(hand, propSocket, {
        side, pose: initPose, handLen: M.handLen,
        skinLight: P.skinLight, skinMid: P.skinMid, skinShadow: P.skinShadow, ink,
        cosmosNoir: isNoir,
      });

      // White shirt/linen cuff rendered ON TOP of tapered wrist entrance!
      const cuff = el("g", { class: "v2d-g-proc-cuff" }, fore);
      el("path", {
        d: `M ${-w2 * 0.86},${L2 - 7} L ${-w2 * 0.96},${L2 + 6} Q ${-w2 * 0.42},${L2 + 9} 0,${L2 + 4} Q ${w2 * 0.42},${L2 + 9} ${w2 * 0.92},${L2 + 6} L ${w2 * 0.84},${L2 - 7} Z`,
        fill: isLeft ? P.cuffShadow : P.shirtColor, stroke: ink, "stroke-width": 2.1, "stroke-linejoin": "round",
      }, cuff);
      // Illustrated wrist cuff lip overlay slot (keeps hand tucked cleanly inside the illustrated cuff!)
      const cuffIllus = el("g", { class: "v2d-g-illus-cuff", opacity: "0" }, fore);

      return { upper, fore, hand, propSocket, handRig, ua, uaIllus, fa, faIllus, cuff, cuffIllus };
    }

    const nearArm = makeArticulatedArm(nearArmLayer, "right", dna.rightPose);
    const farArm = makeArticulatedArm(farArmLayer, "left", dna.leftPose);

    /**
     * Pillar 2: Mount an Illustrated Graphic-Novel Body/Coat + Articulated Sleeve
     * Vector Rig Puppet (`scripts/build_body_rig_puppet.py`) onto this Global Character!
     * Automatically wires multi-view torsos (`front | 3/4 | profile`), exact shoulder
     * socket anchors, collar-wrap neck masking, seamless elbow joint caps, and
     * depth-shaded far arm sleeves so the ENTIRE character matches the face!
     */
    function attachBodyRigPuppet(puppetObj) {
      if (!puppetObj) return;
      const torsos = puppetObj.torsos || {};
      const sleeves = puppetObj.sleeves || {};
      const shTopY = -M.torsoH + 0.22 * H;

      // 1. Mount Illustrated Multi-View Coat Torsos + Center Collar-Wrap Overlays!
      ["front", "three_quarter", "profile"].forEach((viewKey) => {
        const tv = torsos[viewKey];
        if (!tv || !tv.innerSvg) return;
        const targetH = (tv.targetTorsoH || 2.22) * H;
        const s = targetH / Math.max(1, tv.h);
        const ax = (tv.neckAnchorXFrac !== undefined ? tv.neckAnchorXFrac : 0.50) * tv.w;
        const ay = (tv.neckAnchorYFrac !== undefined ? tv.neckAnchorYFrac : 0.09) * tv.h;
        const placeX = (viewKey === "front" ? 0 : (viewKey === "three_quarter" ? 0.03 * H : -0.02 * H)) + (tv.offsetX || 0);
        const placeY = shTopY + (tv.offsetY || 0);
        const xf = `translate(${placeX.toFixed(1)}, ${placeY.toFixed(1)}) scale(${s.toFixed(4)}) translate(${(-ax).toFixed(1)}, ${(-ay).toFixed(1)})`;

        const slot = el("g", { class: `v2d-body-torso-slot-${viewKey}`, opacity: "0" }, illustratedTorsoLayer);
        const inner = el("g", { transform: xf }, slot);
        inner.innerHTML = tv.innerSvg;

        // Collar-wrap front lip duplicate: covers bare lower-neck flare cleanly inside the
        // real hand-drawn collar & coat shoulders while keeping chin, jaw, ears & upper hair in front!
        const clipId = `${dna.id}-collar-clip-${viewKey}`;
        const cp = el("clipPath", { id: clipId }, charDefs);
        const lipTopY = placeY + (dna.collarWrapTopOffsetH !== undefined ? dna.collarWrapTopOffsetH : 0.00) * H;
        const customHalfW = viewKey === "profile"
          ? Math.min(0.32, dna.collarWrapHalfWH !== undefined ? dna.collarWrapHalfWH : 0.28)
          : (dna.collarWrapHalfWH !== undefined ? dna.collarWrapHalfWH : 0.42);
        const lipHalfW = customHalfW * H;
        const lipCenterX = placeX + (viewKey === "profile" ? 0.04 * H : 0);
        if (viewKey === "profile") {
          // Follow natural anatomical front-to-back diagonal slope of a profile collar (zero flat cut step, covers rear edge!)
          el("path", {
            d: `M ${(lipCenterX - lipHalfW * 1.38).toFixed(1)},${(lipTopY + 0.00 * H).toFixed(1)} ` +
               `L ${(lipCenterX + lipHalfW * 1.05).toFixed(1)},${(lipTopY + 0.14 * H).toFixed(1)} ` +
               `L ${(lipCenterX + lipHalfW * 1.02).toFixed(1)},${(lipTopY + 0.44 * H).toFixed(1)} ` +
               `L ${(lipCenterX - lipHalfW * 1.38).toFixed(1)},${(lipTopY + 0.44 * H).toFixed(1)} Z`,
          }, cp);
        } else {
          el("path", {
            d: `M ${(lipCenterX - lipHalfW).toFixed(1)},${(lipTopY + 0.06 * H).toFixed(1)} ` +
               `Q ${lipCenterX.toFixed(1)},${(lipTopY - 0.03 * H).toFixed(1)} ${(lipCenterX + lipHalfW).toFixed(1)},${(lipTopY + 0.06 * H).toFixed(1)} ` +
               `L ${(lipCenterX + lipHalfW * 0.96).toFixed(1)},${(lipTopY + 0.44 * H).toFixed(1)} ` +
               `L ${(lipCenterX - lipHalfW * 0.96).toFixed(1)},${(lipTopY + 0.44 * H).toFixed(1)} Z`,
          }, cp);
        }
        const colSlot = el("g", { class: `v2d-body-collar-slot-${viewKey}`, opacity: "0", "clip-path": `url(#${clipId})` }, illustratedCollarLayer);
        const colInner = el("g", { transform: xf }, colSlot);
        colInner.innerHTML = tv.innerSvg;

        // Compute exact local shoulder socket coordinates measured directly from the garment art!
        const mapPt = (xf_frac, yf_frac) => ({
          x: placeX + (xf_frac * tv.w - ax) * s,
          y: placeY + (yf_frac * tv.h - ay) * s,
        });
        const nearSh = mapPt(tv.nearShXFrac !== undefined ? tv.nearShXFrac : 0.22, (tv.nearShYFrac !== undefined ? tv.nearShYFrac : 0.26) + 0.025);
        const farSh = mapPt(tv.farShXFrac !== undefined ? tv.farShXFrac : 0.78, (tv.farShYFrac !== undefined ? tv.farShYFrac : 0.26) + 0.035);
        const halfWidthLocal = (tv.w * s) * 0.5;

        bodyRigTorsoSlots[viewKey] = { slot, meta: tv, scale: s, nearSh, farSh, placeX, placeY, halfWidthLocal };
        bodyRigCollarSlots[viewKey] = colSlot;
        hasBodyRigTorso = true;
      });

      if (hasBodyRigTorso) {
        proceduralTorsoLayer.setAttribute("opacity", "0");
        proceduralCollarLayer.setAttribute("opacity", "0");
        illustratedTorsoLayer.setAttribute("opacity", "1");
        illustratedCollarLayer.setAttribute("opacity", "1");
      }

      // 2. Mount Illustrated Articulated Upper & Forearm Sleeves onto BOTH Near & Far Arms!
      const uSl = sleeves.upper_sleeve;
      const fSl = sleeves.forearm_sleeve;
      if (uSl && uSl.innerSvg && fSl && fSl.innerSvg) {
        const mountArmSleeves = (armObj, isFar) => {
          // Clear previous illustrated nodes if re-attaching
          while (armObj.uaIllus.firstChild) armObj.uaIllus.removeChild(armObj.uaIllus.firstChild);
          while (armObj.faIllus.firstChild) armObj.faIllus.removeChild(armObj.faIllus.firstChild);
          while (armObj.cuffIllus.firstChild) armObj.cuffIllus.removeChild(armObj.cuffIllus.firstChild);

          const filterAttr = isFar ? `url(#${farShadeId})` : "";
          const coatFill = isFar ? (uSl.coatDarkHex || P.coatDark) : (uSl.coatMidHex || P.coatMid);

          // Upper sleeve scaling & tilt alignment along exact (0,0) -> (0, M.upperArmLen) bone axis
          const uAxisPx = Math.max(10, (uSl.axisLenFrac || 0.76) * uSl.h);
          const sU = (M.upperArmLen / uAxisPx) * 0.96;
          const uPx = (uSl.topPivotXFrac !== undefined ? uSl.topPivotXFrac : 0.50) * uSl.w;
          const uPy = (uSl.topPivotYFrac !== undefined ? uSl.topPivotYFrac : 0.12) * uSl.h;
          const uCapR = Math.max(M.upperArmHalfW * 0.72, 0.34 * (uSl.topWidthFrac || 0.72) * uSl.w * sU);

          // Forearm sleeve scaling & tilt alignment along exact (0,0) -> (0, M.forearmLen) bone axis
          const fAxisPx = Math.max(10, (fSl.axisLenFrac || 0.80) * fSl.h);
          const sF = (M.forearmLen / fAxisPx) * 0.98;
          const fPx = (fSl.topPivotXFrac !== undefined ? fSl.topPivotXFrac : 0.50) * fSl.w;
          const fPy = (fSl.topPivotYFrac !== undefined ? fSl.topPivotYFrac : 0.10) * fSl.h;
          const fCapR = Math.max(M.forearmHalfW * 0.74, 0.36 * (fSl.topWidthFrac || 0.76) * fSl.w * sF);

          // Tightly sized shoulder & elbow bridge discs (zero protruding black halo on far arm!)
          el("circle", { cx: 0, cy: 0, r: (uCapR * (isFar ? 0.72 : 0.86)).toFixed(1), fill: coatFill }, armObj.uaIllus);
          el("circle", { cx: 0, cy: M.upperArmLen, r: (fCapR * 0.88).toFixed(1), fill: coatFill }, armObj.uaIllus);

          const uG = el("g", {
            transform: `rotate(${(-(uSl.tiltCorrectionDeg || 0)).toFixed(2)}) scale(${(sU * (isFar ? 0.84 : 1.0)).toFixed(4)}, ${sU.toFixed(4)}) translate(${(-uPx).toFixed(1)}, ${(-uPy).toFixed(1)})`,
            filter: filterAttr,
          }, armObj.uaIllus);
          uG.innerHTML = uSl.innerSvg;

          el("circle", { cx: 0, cy: 0, r: (fCapR * 0.90).toFixed(1), fill: coatFill }, armObj.faIllus);
          const fG = el("g", {
            transform: `rotate(${(-(fSl.tiltCorrectionDeg || 0)).toFixed(2)}) scale(${(sF * (isFar ? 0.86 : 1.0)).toFixed(4)}, ${sF.toFixed(4)}) translate(${(-fPx).toFixed(1)}, ${(-fPy).toFixed(1)})`,
            filter: filterAttr,
          }, armObj.faIllus);
          fG.innerHTML = fSl.innerSvg;

          // Illustrated wrist cuff lip duplicate clipped cleanly to just the white linen rim (zero dark wool seam!)
          const cuffClipId = `${dna.id}-cuff-clip-${isFar ? "far" : "near"}`;
          const ccp = el("clipPath", { id: cuffClipId }, charDefs);
          el("rect", {
            x: (-M.forearmHalfW * 2.2).toFixed(1),
            y: (M.forearmLen - 0.12 * H).toFixed(1),
            width: (M.forearmHalfW * 4.4).toFixed(1),
            height: (0.28 * H).toFixed(1),
          }, ccp);
          const cWrap = el("g", { "clip-path": `url(#${cuffClipId})` }, armObj.cuffIllus);
          const cG = el("g", {
            transform: `rotate(${(-(fSl.tiltCorrectionDeg || 0)).toFixed(2)}) scale(${(sF * (isFar ? 0.86 : 1.0)).toFixed(4)}, ${sF.toFixed(4)}) translate(${(-fPx).toFixed(1)}, ${(-fPy).toFixed(1)})`,
            filter: filterAttr,
          }, cWrap);
          cG.innerHTML = fSl.innerSvg;

          armObj.ua.setAttribute("opacity", "0");
          armObj.fa.setAttribute("opacity", "0");
          armObj.cuff.setAttribute("opacity", "0");
          armObj.uaIllus.setAttribute("opacity", "1");
          armObj.faIllus.setAttribute("opacity", "1");
          armObj.cuffIllus.setAttribute("opacity", "1");
        };

        mountArmSleeves(nearArm, false);
        mountArmSleeves(farArm, true);
        hasBodyRigSleeves = true;
      }
      activeBodyRigMeta = puppetObj;
    }
    if (dna.bodyRigPuppet) attachBodyRigPuppet(dna.bodyRigPuppet);

    // ========================================================================
    // CORE 2.5D GEOMETRY UPDATER (`yaw`, `pitch`, `jawDrop`, `mood`, `viseme`)
    // ========================================================================
    function update25DAnatomy(yawSigned, pitch, blinkOp, gaze, lip, mood, hairLagDeg) {
      // Handle facing sign via clean horizontal flip when yaw < 0 so internal math always uses yaw in [0..1]!
      const flipX = yawSigned < -0.001 ? -1 : 1;
      const y = clamp(Math.abs(yawSigned), 0, 1); // 0 = Front, 0.5 = 3/4, 1.0 = True 90° Side Profile!
      const sinY = Math.sin(y * Math.PI * 0.5);
      const cosY = Math.cos(y * Math.PI * 0.5);
      const sin2Y = sinY * sinY;
      const pitchY = clamp(pitch || 0, -1, 1) * (0.12 * H);

      bodyRoot.setAttribute("data-yaw", yawSigned.toFixed(2));
      // Mirror bodyRoot smoothly around X when looking left vs right
      const baseScaleX = flipX;

      // ---- 1. UNIFIED CONTINUOUS 2.5D SUIT TORSO + WRAPPED COLLAR ----
      const fm = dna.faceMetrics || {};
      const halfShW = 0.5 * lerp(M.frontShoulderW, M.sideTorsoDepth, sin2Y);
      const halfWaW = 0.5 * lerp(M.waistFrontW, M.waistSideD, sin2Y);
      const shY = -M.torsoH + 0.34 * H;
      const hemY = dna.mode === "full_body" && dna.outfit !== "victorian_blouse" ? 0.68 * H : 0.16 * H;
      const hemW = dna.mode === "full_body" ? halfWaW * 1.12 : halfWaW;
      const neckCx = 0.08 * H * sinY;
      const centerX = lerp(0, halfShW * 0.52, sinY);

      torsoBody.setAttribute("d",
        `M ${(-halfShW).toFixed(1)},${(shY + 0.18 * H).toFixed(1)} ` +
        `C ${(-halfShW).toFixed(1)},${(shY - 0.10 * H).toFixed(1)} ${(-halfShW * 0.42).toFixed(1)},${(shY - 0.12 * H).toFixed(1)} ${(neckCx - 0.18 * H).toFixed(1)},${(shY - 0.08 * H).toFixed(1)} ` +
        `L ${(neckCx + 0.18 * H).toFixed(1)},${(shY - 0.08 * H).toFixed(1)} ` +
        `C ${(halfShW * 0.50).toFixed(1)},${(shY - 0.10 * H).toFixed(1)} ${(halfShW * 1.00).toFixed(1)},${(shY - 0.06 * H).toFixed(1)} ${(halfShW).toFixed(1)},${(shY + 0.18 * H).toFixed(1)} ` +
        `C ${(halfShW * 1.02).toFixed(1)},${(-0.82 * H).toFixed(1)} ${(halfWaW * 1.02).toFixed(1)},${(-0.22 * H).toFixed(1)} ${(hemW).toFixed(1)},${hemY.toFixed(1)} ` +
        `Q ${(centerX * 0.4).toFixed(1)},${(hemY + 0.08 * H).toFixed(1)} ${(-hemW).toFixed(1)},${hemY.toFixed(1)} ` +
        `C ${(-halfWaW * 1.02).toFixed(1)},${(-0.26 * H).toFixed(1)} ${(-halfShW * 1.02).toFixed(1)},${(-0.84 * H).toFixed(1)} ${(-halfShW).toFixed(1)},${(shY + 0.18 * H).toFixed(1)} Z`
      );
      torsoShade.setAttribute("d",
        `M ${(-halfShW + 2).toFixed(1)},${(shY + 0.18 * H).toFixed(1)} ` +
        `L ${(lerp(-halfShW * 0.34, -halfShW * 0.14, sinY)).toFixed(1)},${(shY + 0.10 * H).toFixed(1)} ` +
        `L ${(lerp(-hemW * 0.28, -hemW * 0.10, sinY)).toFixed(1)},${(hemY - 2).toFixed(1)} ` +
        `L ${(-hemW + 2).toFixed(1)},${(hemY - 2).toFixed(1)} Z`
      );
      if (isNoir) {
        // Bold angular *Cosmos* diagonal drape shadow wedges across coat chest & lower hem!
        torsoNoirFold.setAttribute("d",
          `M ${(-halfShW * 0.18).toFixed(1)},${(shY + 0.56 * H).toFixed(1)} ` +
          `L ${(centerX * 0.28).toFixed(1)},${(shY + 0.92 * H).toFixed(1)} ` +
          `L ${(-hemW * 0.44).toFixed(1)},${(hemY - 2).toFixed(1)} ` +
          `L ${(-hemW + 2).toFixed(1)},${(hemY - 2).toFixed(1)} Z`
        );
      }
      torsoHighlight.setAttribute("d",
        `M ${(centerX * 0.48).toFixed(1)},${(shY + 0.04 * H).toFixed(1)} ` +
        `L ${(halfShW - 3).toFixed(1)},${(shY + 0.18 * H).toFixed(1)} ` +
        `L ${(hemW - 3).toFixed(1)},${(hemY - 2).toFixed(1)} ` +
        `L ${(centerX * 0.48).toFixed(1)},${(hemY - 2).toFixed(1)} Z`
      );

      // Collar wraps snugly around the ACTUAL neck base `(neckCx, shY - 0.08H)` with ZERO gap!
      const neckHalfW = (isFemale ? 0.145 : 0.175) * H;
      const colTopY = shY - 0.12 * H;
      const vBotY = shY + 0.56 * H;
      const vLeftX = neckCx - neckHalfW * 1.05;
      const vRightX = neckCx + neckHalfW * (1.05 - 0.12 * sinY);
      const vTipX = lerp(neckCx, centerX, 0.72);

      shirtV.setAttribute("d",
        `M ${vLeftX.toFixed(1)},${(colTopY + 0.08 * H).toFixed(1)} ` +
        `Q ${neckCx.toFixed(1)},${(colTopY + 0.18 * H).toFixed(1)} ${vRightX.toFixed(1)},${(colTopY + 0.08 * H).toFixed(1)} ` +
        `L ${vTipX.toFixed(1)},${vBotY.toFixed(1)} Z`
      );
      collarLeft.setAttribute("d",
        `M ${(vLeftX - 0.06 * H).toFixed(1)},${(colTopY + 0.04 * H).toFixed(1)} ` +
        `Q ${(vLeftX + 0.04 * H).toFixed(1)},${(colTopY - 0.02 * H).toFixed(1)} ${(neckCx - 0.02 * H).toFixed(1)},${(colTopY + 0.14 * H).toFixed(1)} ` +
        `L ${(vLeftX - 0.08 * H).toFixed(1)},${(colTopY + 0.30 * H).toFixed(1)} ` +
        `L ${(vLeftX - 0.14 * H).toFixed(1)},${(colTopY + 0.14 * H).toFixed(1)} Z`
      );
      collarRight.setAttribute("d",
        `M ${(neckCx + 0.02 * H).toFixed(1)},${(colTopY + 0.14 * H).toFixed(1)} ` +
        `Q ${(vRightX - 0.02 * H).toFixed(1)},${(colTopY - 0.02 * H).toFixed(1)} ${(vRightX + 0.06 * H).toFixed(1)},${(colTopY + 0.04 * H).toFixed(1)} ` +
        `L ${(vRightX + 0.10 * H * (0.4 + 0.6 * cosY)).toFixed(1)},${(colTopY + 0.26 * H).toFixed(1)} ` +
        `L ${(vTipX + 0.04 * H).toFixed(1)},${(colTopY + 0.28 * H).toFixed(1)} Z`
      );
      collarRight.setAttribute("opacity", (1 - smoothstep(0.78, 0.98, y)).toFixed(2));
      lapelLeft.setAttribute("d",
        `M ${(vLeftX - 0.12 * H).toFixed(1)},${(colTopY + 0.12 * H).toFixed(1)} ` +
        `L ${(vLeftX - 0.24 * H * (0.5 + 0.5 * cosY)).toFixed(1)},${(colTopY + 0.46 * H).toFixed(1)} ` +
        `L ${(vTipX - 0.02 * H).toFixed(1)},${(vBotY + 0.08 * H).toFixed(1)} ` +
        `L ${(vLeftX - 0.02 * H).toFixed(1)},${(colTopY + 0.26 * H).toFixed(1)} Z`
      );
      lapelRight.setAttribute("opacity", (1 - smoothstep(0.68, 0.94, y)).toFixed(2));
      lapelRight.setAttribute("d",
        `M ${(vRightX + 0.08 * H).toFixed(1)},${(colTopY + 0.12 * H).toFixed(1)} ` +
        `L ${(vRightX + 0.20 * H * cosY).toFixed(1)},${(colTopY + 0.46 * H).toFixed(1)} ` +
        `L ${(vTipX + 0.03 * H).toFixed(1)},${(vBotY + 0.08 * H).toFixed(1)} ` +
        `L ${(vRightX - 0.01 * H).toFixed(1)},${(colTopY + 0.24 * H).toFixed(1)} Z`
      );
      placketLine.setAttribute("d", `M ${vTipX.toFixed(1)},${vBotY.toFixed(1)} Q ${centerX.toFixed(1)},${(-0.45 * H).toFixed(1)} ${(centerX * 0.92).toFixed(1)},${(hemY - 0.04 * H).toFixed(1)}`);
      buttons.forEach((btn, i) => {
        const by = vBotY + (0.14 + i * 0.27) * H;
        btn.setAttribute("cx", (lerp(vTipX, centerX, i / 3) - 0.05 * H * (1 - 0.3 * sinY)).toFixed(1));
        btn.setAttribute("cy", by.toFixed(1));
        btn.setAttribute("opacity", by < hemY - 0.08 * H ? "1" : "0");
      });

      // ---- 2. HEAD 2.5D CYLINDRICAL ROTATION + 468-POINT FACE GEOMETRY + JAW DROP! ----
      const fg = dna.faceGeometry || {};
      const gSkull = clamp(fg.skullWidthScale || fm.skullWidthScale || 1.0, 0.84, 1.20);
      const gJaw = clamp(fg.jawWidthScale || 1.0, 0.78, 1.24);
      const gChin = clamp(fg.chinLengthScale || 1.0, 0.84, 1.20);
      const gEyeSp = clamp(fg.eyeSpacingScale || fm.eyeSpacingScale || 1.0, 0.82, 1.22);
      const gEyeAsp = clamp(fg.eyeAspectScale || 1.0, 0.78, 1.28);
      const gBrowArch = clamp(fg.browArchScale || 1.0, 0.70, 1.45);
      const gBrowH = clamp(fg.browHeightOffset || 0.0, -0.06, 0.06);
      const gNoseLen = clamp(fg.noseLengthScale || 1.0, 0.82, 1.22);
      const gNosePro = clamp(fg.noseProtrusionScale || 1.0, 0.78, 1.32);
      const gMouthW = clamp(fg.mouthWidthScale || 1.0, 0.80, 1.24);
      const gLipFull = clamp(fg.lipFullnessScale || 1.0, 0.75, 1.35);

      const jawDrop = (lip ? lip.jaw : 0) * (0.095 * H);
      const faceCx = 0.34 * H * sinY;
      const skullW = lerp(0.45 * H, 0.49 * H, sin2Y) * gSkull;
      const chinY = (0.02 * gChin) * H + jawDrop;
      const chinX = faceCx * 1.06;
      const browY = (-0.62 + gBrowH) * H + pitchY;
      const eyeY = -0.52 * H + pitchY;
      const noseTipY = (-0.52 + 0.18 * gNoseLen) * H + pitchY * 1.1;
      const mouthY = -0.17 * H + pitchY * 0.8 + jawDrop * 0.42;

      const neckL = neckCx - neckHalfW * 0.92;
      const neckR = neckCx + neckHalfW * 0.92;
      neckPath.setAttribute("d", `M ${neckL.toFixed(1)},${(-0.14 * H).toFixed(1)} Q ${(neckL + 0.02 * H).toFixed(1)},${(0.14 * H).toFixed(1)} ${(neckL - 0.04 * H).toFixed(1)},${(0.46 * H).toFixed(1)} L ${(neckR + 0.04 * H).toFixed(1)},${(0.46 * H).toFixed(1)} Q ${(neckR - 0.02 * H).toFixed(1)},${(0.14 * H).toFixed(1)} ${neckR.toFixed(1)},${(-0.14 * H).toFixed(1)} Z`);
      neckShadow.setAttribute("d", `M ${neckL.toFixed(1)},${(-0.12 * H).toFixed(1)} L ${(neckL - 0.01 * H).toFixed(1)},${(0.16 * H).toFixed(1)} Q ${faceCx * 0.3},${(0.12 * H).toFixed(1)} ${neckR.toFixed(1)},${(0.06 * H).toFixed(1)} L ${neckR.toFixed(1)},${(-0.12 * H).toFixed(1)} Z`);

      // Sculpted Cranium + Cheekbone + Chin silhouette (modulated by 468-point jawline/cheek ratios!)
      const frontEdgeX = lerp(skullW, 0.48 * H * gSkull, sinY);
      const backEdgeX = lerp(-skullW, -0.46 * H * gSkull, sinY);
      const jawAngleX = lerp(-skullW * 0.86 * gJaw, -0.16 * H * gJaw, sinY);
      const profileNoseBump = smoothstep(0.60, 1.0, y);
      headBase.setAttribute("d",
        `M ${backEdgeX.toFixed(1)},${(-0.56 * H).toFixed(1)} ` +
        `C ${backEdgeX.toFixed(1)},${(-1.04 * H).toFixed(1)} ${(frontEdgeX * 0.96).toFixed(1)},${(-1.06 * H).toFixed(1)} ${(frontEdgeX * 0.96).toFixed(1)},${(-0.62 * H).toFixed(1)} ` +
        `C ${(frontEdgeX * 1.02 * lerp(1, gJaw, 0.35)).toFixed(1)},${(-0.38 * H).toFixed(1)} ${(frontEdgeX * 0.94 * lerp(1, gJaw, 0.55) + profileNoseBump * 0.04 * H).toFixed(1)},${(-0.16 * H + jawDrop * 0.3).toFixed(1)} ${(chinX + 0.14 * H * gJaw * cosY + 0.08 * H * sinY).toFixed(1)},${chinY.toFixed(1)} ` +
        `Q ${chinX.toFixed(1)},${(chinY + 0.06 * H).toFixed(1)} ${(chinX - 0.16 * H * gJaw * cosY - 0.08 * H * sinY).toFixed(1)},${(chinY - 0.02 * H).toFixed(1)} ` +
        `L ${jawAngleX.toFixed(1)},${(-0.14 * H + jawDrop * 0.25).toFixed(1)} ` +
        `C ${(backEdgeX * 0.96).toFixed(1)},${(-0.28 * H).toFixed(1)} ${backEdgeX.toFixed(1)},${(-0.42 * H).toFixed(1)} ${backEdgeX.toFixed(1)},${(-0.56 * H).toFixed(1)} Z`
      );
      // Warm chiaroscuro cheekbone & back-jaw shadow + Cosmos Noir angular black ink planes!
      cheekShadow.setAttribute("d",
        `M ${(backEdgeX * 0.96).toFixed(1)},${(-0.54 * H).toFixed(1)} ` +
        `L ${(faceCx - 0.16 * H).toFixed(1)},${(-0.46 * H).toFixed(1)} ` +
        `L ${(chinX - 0.12 * H).toFixed(1)},${(chinY - 0.02 * H).toFixed(1)} ` +
        `L ${jawAngleX.toFixed(1)},${(-0.14 * H + jawDrop * 0.25).toFixed(1)} Z`
      );
      if (isNoir) {
        // Hard graphic-novel black under-jaw & deep cheek shadow block (Mike Mignola / Cosmos signature!)
        noirFaceBlock.setAttribute("d",
          `M ${(backEdgeX * 0.96).toFixed(1)},${(-0.42 * H).toFixed(1)} ` +
          `L ${(jawAngleX + 0.08 * H).toFixed(1)},${(-0.18 * H + jawDrop * 0.2).toFixed(1)} ` +
          `L ${(chinX - 0.04 * H).toFixed(1)},${(chinY + 0.01 * H).toFixed(1)} ` +
          `L ${(chinX - 0.16 * H * gJaw * cosY - 0.08 * H * sinY).toFixed(1)},${(chinY - 0.02 * H).toFixed(1)} ` +
          `L ${jawAngleX.toFixed(1)},${(-0.14 * H + jawDrop * 0.25).toFixed(1)} Z`
        );
        // Sculpted adult graphic-novel cheekbone & nasolabial character etch lines
        faceEtchLines.setAttribute("d",
          `M ${(faceCx - 0.16 * H).toFixed(1)},${(-0.34 * H + pitchY).toFixed(1)} L ${(faceCx - 0.22 * H).toFixed(1)},${(-0.22 * H + pitchY).toFixed(1)} ` +
          `M ${(faceCx - 0.08 * H).toFixed(1)},${(-0.28 * H + pitchY).toFixed(1)} L ${(faceCx - 0.13 * H).toFixed(1)},${(-0.18 * H + pitchY).toFixed(1)}`
        );
      }
      jawShadow.setAttribute("d",
        `M ${(chinX - 0.16 * H).toFixed(1)},${(chinY - 0.05 * H).toFixed(1)} L ${chinX.toFixed(1)},${(chinY + 0.04 * H).toFixed(1)} L ${(chinX + 0.14 * H).toFixed(1)},${(chinY - 0.05 * H).toFixed(1)} L ${chinX.toFixed(1)},${(chinY + 0.01 * H).toFixed(1)} Z`
      );

      // Ears slide naturally around the skull cylinder!
      const nearEarX = lerp(-skullW * 0.96, -0.14 * H, sinY);
      const earY = -0.42 * H + pitchY * 0.4;
      nearEar.setAttribute("d", `M ${nearEarX.toFixed(1)},${(earY - 0.11 * H).toFixed(1)} C ${(nearEarX - 0.11 * H).toFixed(1)},${(earY - 0.12 * H).toFixed(1)} ${(nearEarX - 0.11 * H).toFixed(1)},${(earY + 0.12 * H).toFixed(1)} ${nearEarX.toFixed(1)},${(earY + 0.11 * H).toFixed(1)}`);
      const farEarVis = 1 - smoothstep(0.18, 0.45, y);
      farEar.setAttribute("opacity", farEarVis.toFixed(2));
      const farEarX = skullW * 0.96;
      farEar.setAttribute("d", `M ${farEarX.toFixed(1)},${(earY - 0.10 * H).toFixed(1)} C ${(farEarX + 0.10 * H).toFixed(1)},${(earY - 0.11 * H).toFixed(1)} ${(farEarX + 0.10 * H).toFixed(1)},${(earY + 0.11 * H).toFixed(1)} ${farEarX.toFixed(1)},${(earY + 0.10 * H).toFixed(1)}`);

      // Eyes (Near Eye glides cleanly to profile socket; Far Eye foreshortens & hides organically behind nose past y > 0.72!)
      const eyeSpread = 0.21 * H * gEyeSp * cosY;
      const nearEyeX = faceCx - eyeSpread + (0.04 * H) * sinY;
      const farEyeX = faceCx + eyeSpread * 0.88;
      const nearEyeW = lerp(0.105 * H, 0.088 * H, sin2Y);
      const farEyeW = 0.100 * H * clamp(cosY * 1.15, 0.25, 1);
      const eyeH = (isFemale ? 0.062 : 0.052) * H * gEyeAsp;
      const farEyeOp = 1 - smoothstep(0.62, 0.82, y);

      const updateOneEye = (eyeObj, ex, ew, op) => {
        eyeObj.g.setAttribute("opacity", op.toFixed(3));
        eyeObj.g.setAttribute("transform", `translate(${ex.toFixed(1)}, ${eyeY.toFixed(1)})`);
        if (isNoir) {
          // Sharp angular Cosmos graphic-novel orbital shadow + faceted almond lid!
          eyeObj.orbitalShade.setAttribute("d", `M ${(-ew * 1.25).toFixed(1)},${(-eyeH * 0.6).toFixed(1)} L 0,${(-eyeH * 1.65).toFixed(1)} L ${(ew * 1.25).toFixed(1)},${(-eyeH * 0.4).toFixed(1)} L ${(ew * 1.05).toFixed(1)},${(eyeH * 1.35).toFixed(1)} L ${(-ew * 1.05).toFixed(1)},${(eyeH * 1.25).toFixed(1)} Z`);
          eyeObj.sclera.setAttribute("d", `M ${(-ew).toFixed(1)},0 L ${(-ew * 0.35).toFixed(1)},${(-eyeH * 0.95).toFixed(1)} L ${(ew * 0.55).toFixed(1)},${(-eyeH * 0.85).toFixed(1)} L ${ew.toFixed(1)},0 L ${(ew * 0.35).toFixed(1)},${(eyeH * 0.80).toFixed(1)} L ${(-ew * 0.45).toFixed(1)},${(eyeH * 0.75).toFixed(1)} Z`);
          eyeObj.upperLash.setAttribute("d", `M ${(-ew * 1.12).toFixed(1)},${(eyeH * 0.08).toFixed(1)} L ${(-ew * 0.35).toFixed(1)},${(-eyeH * 1.02).toFixed(1)} L ${(ew * 0.58).toFixed(1)},${(-eyeH * 0.92).toFixed(1)} L ${(ew * 1.10).toFixed(1)},0`);
        } else {
          eyeObj.sclera.setAttribute("d", `M ${(-ew).toFixed(1)},0 Q 0,${(-eyeH * 1.15).toFixed(1)} ${ew.toFixed(1)},0 Q 0,${(eyeH * 0.95).toFixed(1)} ${(-ew).toFixed(1)},0 Z`);
          eyeObj.upperLash.setAttribute("d", `M ${(-ew * 1.08).toFixed(1)},${(eyeH * 0.05).toFixed(1)} Q 0,${(-eyeH * 1.24).toFixed(1)} ${(ew * 1.06).toFixed(1)},0`);
        }
        eyeObj.lid.setAttribute("d", `M ${(-ew * 1.06).toFixed(1)},0 Q 0,${(-eyeH * 1.18).toFixed(1)} ${(ew * 1.06).toFixed(1)},0 Q 0,${(eyeH * 0.95).toFixed(1)} ${(-ew * 1.06).toFixed(1)},0 Z`);
        eyeObj.lid.setAttribute("opacity", clamp(blinkOp || 0, 0, 1).toFixed(3));
        const gx = ((gaze ? gaze.x : 0) + sinY * 0.022 * H);
        const gy = (gaze ? gaze.y : 0);
        eyeObj.irisG.setAttribute("transform", `translate(${gx.toFixed(1)}, ${gy.toFixed(1)}) scale(${lerp(1, 0.72, sin2Y).toFixed(2)}, 1)`);
      };
      updateOneEye(nearEye, nearEyeX, nearEyeW, 1.0);
      updateOneEye(farEye, farEyeX, farEyeW, farEyeOp);

      // Expressive Brows (`neutral`, `focused`, `curious`, `surprised`, `somber`)
      const bDy = mood === "surprised" ? -0.045 * H : mood === "curious" ? -0.022 * H : mood === "focused" ? 0.018 * H : 0;
      const bTilt = mood === "focused" ? 0.032 * H : mood === "somber" ? -0.028 * H : 0;
      nearBrow.setAttribute("d",
        `M ${(nearEyeX - nearEyeW * 1.15).toFixed(1)},${(browY + bDy - bTilt).toFixed(1)} ` +
        `Q ${nearEyeX.toFixed(1)},${(browY - 0.042 * H * gBrowArch + bDy).toFixed(1)} ${(nearEyeX + nearEyeW * 1.15).toFixed(1)},${(browY + bDy + bTilt).toFixed(1)}`
      );
      farBrow.setAttribute("opacity", farEyeOp.toFixed(3));
      farBrow.setAttribute("d",
        `M ${(farEyeX - farEyeW * 1.10).toFixed(1)},${(browY + bDy + bTilt).toFixed(1)} ` +
        `Q ${farEyeX.toFixed(1)},${(browY - 0.040 * H * gBrowArch + bDy).toFixed(1)} ${(farEyeX + farEyeW * 1.10).toFixed(1)},${(browY + bDy - bTilt).toFixed(1)}`
      );

      // Sculpted 2.5D Nose (glides from centered frontal ridge -> 3/4 -> true 90° aquiline/refined profile!)
      const noseProtrude = (dna.noseProfile === "aquiline" ? 0.22 : 0.16) * H * gNosePro * sinY;
      const nTopX = faceCx + 0.04 * H * sinY;
      const nTipX = faceCx + noseProtrude;
      const nBaseX = faceCx + 0.02 * H * sinY;
      noseFill.setAttribute("d",
        `M ${nTopX.toFixed(1)},${(browY + 0.05 * H).toFixed(1)} ` +
        `Q ${(nTopX + noseProtrude * 0.48).toFixed(1)},${((browY + noseTipY) * 0.5).toFixed(1)} ${nTipX.toFixed(1)},${noseTipY.toFixed(1)} ` +
        `Q ${(nTipX + 0.02 * H * sinY).toFixed(1)},${(noseTipY + 0.05 * H).toFixed(1)} ${(nBaseX - 0.04 * H * cosY).toFixed(1)},${(noseTipY + 0.045 * H).toFixed(1)}`
      );
      noseShade.setAttribute("d",
        `M ${nTipX.toFixed(1)},${(noseTipY + 0.01 * H).toFixed(1)} L ${(nBaseX - 0.05 * H).toFixed(1)},${(noseTipY + 0.065 * H).toFixed(1)} L ${(nBaseX + 0.03 * H * cosY).toFixed(1)},${(noseTipY + 0.05 * H).toFixed(1)} Z`
      );

      // Multi-View Graphic-Novel Turnaround Switcher (Feature #1: Front | 3/4 | Profile!)
      let activeMouthX = faceCx + 0.06 * H * sinY;
      let activeMouthY = mouthY;
      let hideClosedMouthForTurnaround = false;
      if (hasTurnaroundHead) {
        const viewKey = y < 0.28 ? "front" : (y < 0.72 ? "three_quarter" : "profile");
        const fallbackKey = turnaroundSlots[viewKey] ? viewKey : (turnaroundSlots.three_quarter ? "three_quarter" : Object.keys(turnaroundSlots)[0]);
        Object.keys(turnaroundSlots).forEach((k) => {
          turnaroundSlots[k].slot.setAttribute("opacity", k === fallbackKey ? "1" : "0");
        });
        const activeSlot = turnaroundSlots[fallbackKey];
        if (activeSlot && activeSlot.meta) {
          const m = activeSlot.meta;
          const mxf = m.mouthXFrac !== undefined ? m.mouthXFrac : (fallbackKey === "front" ? 0.50 : fallbackKey === "three_quarter" ? 0.62 : 0.78);
          const myf = m.mouthYFrac !== undefined ? m.mouthYFrac : 0.72;
          const offX = m.offsetX || 0;
          const offY = m.offsetY !== undefined ? m.offsetY : 0.24 * H;
          activeMouthX = offX + (mxf * m.w - activeSlot.ax) * activeSlot.scale;
          activeMouthY = offY + (myf * m.h - activeSlot.ay) * activeSlot.scale;
          hideClosedMouthForTurnaround = true; // Preserve illustrated closed lips until character speaks!
        }
      }

      // Real Multi-Part Lip-Sync Mouth (visible in Front, 3/4, AND true 90° Profile!)
      const mw = (0.145 * H * gMouthW) * (0.48 + 0.52 * cosY) * (lip ? lip.w : 1);
      const mh = (0.078 * H) * (lip ? lip.h : 0);
      const mx = activeMouthX;
      mouthGroup.setAttribute("transform", `translate(${mx.toFixed(1)}, ${activeMouthY.toFixed(1)})`);
      if (mh < 1.2) {
        mouthGroup.setAttribute("opacity", hideClosedMouthForTurnaround ? "0" : "1");
        // Closed calm graphic-novel lips
        mouthCavity.setAttribute("d", `M ${(-mw).toFixed(1)},0 Q 0,${(0.012 * H).toFixed(1)} ${mw.toFixed(1)},0`);
        mouthCavity.setAttribute("fill", "none");
        mouthTeeth.setAttribute("opacity", "0");
        mouthTongue.setAttribute("opacity", "0");
        mouthUpperLip.setAttribute("d", `M ${(-mw).toFixed(1)},0 Q ${(-mw * 0.35).toFixed(1)},${(-0.022 * H * gLipFull).toFixed(1)} 0,${(-0.014 * H * gLipFull).toFixed(1)} Q ${(mw * 0.35).toFixed(1)},${(-0.022 * H * gLipFull).toFixed(1)} ${mw.toFixed(1)},0 Z`);
        mouthLowerLip.setAttribute("d", `M ${(-mw * 0.85).toFixed(1)},1 Q 0,${(0.032 * H * gLipFull).toFixed(1)} ${(mw * 0.85).toFixed(1)},1 Z`);
      } else {
        mouthGroup.setAttribute("opacity", "1");
        // Open speaking mouth with teeth, tongue hint, & active lips!
        mouthCavity.setAttribute("fill", "#341215");
        mouthCavity.setAttribute("d", `M ${(-mw).toFixed(1)},0 Q 0,${(-mh * 0.52).toFixed(1)} ${mw.toFixed(1)},0 Q 0,${(mh * 1.25).toFixed(1)} ${(-mw).toFixed(1)},0 Z`);
        mouthTeeth.setAttribute("opacity", (mh > 0.025 * H ? 0.94 : 0).toFixed(2));
        mouthTeeth.setAttribute("d", `M ${(-mw * 0.78).toFixed(1)},${(-mh * 0.12).toFixed(1)} Q 0,${(mh * 0.20).toFixed(1)} ${(mw * 0.78).toFixed(1)},${(-mh * 0.12).toFixed(1)} L ${(mw * 0.66).toFixed(1)},${(-mh * 0.38).toFixed(1)} Q 0,${(-mh * 0.24).toFixed(1)} ${(-mw * 0.66).toFixed(1)},${(-mh * 0.38).toFixed(1)} Z`);
        mouthTongue.setAttribute("opacity", (mh > 0.042 * H ? 0.78 : 0).toFixed(2));
        mouthTongue.setAttribute("d", `M ${(-mw * 0.56).toFixed(1)},${(mh * 0.55).toFixed(1)} Q 0,${(mh * 0.25).toFixed(1)} ${(mw * 0.56).toFixed(1)},${(mh * 0.55).toFixed(1)} Q 0,${(mh * 1.05).toFixed(1)} ${(-mw * 0.56).toFixed(1)},${(mh * 0.55).toFixed(1)} Z`);
        mouthUpperLip.setAttribute("d", `M ${(-mw * 1.04).toFixed(1)},0 Q ${(-mw * 0.32).toFixed(1)},${(-mh * 0.82 - 0.018 * H * gLipFull).toFixed(1)} 0,${(-mh * 0.52 - 0.010 * H * gLipFull).toFixed(1)} Q ${(mw * 0.32).toFixed(1)},${(-mh * 0.82 - 0.018 * H * gLipFull).toFixed(1)} ${(mw * 1.04).toFixed(1)},0 Q 0,${(-mh * 0.42).toFixed(1)} ${(-mw * 1.04).toFixed(1)},0 Z`);
        mouthLowerLip.setAttribute("d", `M ${(-mw * 0.90).toFixed(1)},${(mh * 0.18).toFixed(1)} Q 0,${(mh * 1.48 + 0.022 * H * gLipFull).toFixed(1)} ${(mw * 0.90).toFixed(1)},${(mh * 0.18).toFixed(1)} Q 0,${(mh * 1.08).toFixed(1)} ${(-mw * 0.90).toFixed(1)},${(mh * 0.18).toFixed(1)} Z`);
      }

      // Optional Mustache & Glasses (iconic bushy mustache sits naturally above upper lip while jaw drops cleanly!)
      if (dna.facialHair === "mustache") {
        const mustW = (0.20 * H) * (0.58 + 0.42 * cosY);
        const mustY = mouthY - 0.032 * H - jawDrop * 0.30;
        mustache.setAttribute("d",
          `M ${(mx - mustW).toFixed(1)},${(mustY + 0.04 * H).toFixed(1)} ` +
          `C ${(mx - mustW * 0.72).toFixed(1)},${(mustY - 0.075 * H).toFixed(1)} ${(mx - mustW * 0.18).toFixed(1)},${(mustY - 0.08 * H).toFixed(1)} ${mx.toFixed(1)},${(mustY - 0.04 * H).toFixed(1)} ` +
          `C ${(mx + mustW * 0.18).toFixed(1)},${(mustY - 0.08 * H).toFixed(1)} ${(mx + mustW * 0.72).toFixed(1)},${(mustY - 0.075 * H).toFixed(1)} ${(mx + mustW).toFixed(1)},${(mustY + 0.04 * H).toFixed(1)} ` +
          `Q ${(mx + mustW * 0.42).toFixed(1)},${(mustY + 0.055 * H).toFixed(1)} ${mx.toFixed(1)},${(mustY + 0.025 * H).toFixed(1)} ` +
          `Q ${(mx - mustW * 0.42).toFixed(1)},${(mustY + 0.055 * H).toFixed(1)} ${(mx - mustW).toFixed(1)},${(mustY + 0.04 * H).toFixed(1)} Z`
        );
      }
      // TRUE 2.5D Rotating Glasses (lenses foreshorten cleanly to thin profile rim at yaw=90° + side temple arm over ear!)
      if (dna.glasses) {
        const fullLensRx = 0.142 * H;
        const lensRy = eyeH * 1.92;
        const nearRx = Math.max(0.040 * H, fullLensRx * (0.20 + 0.80 * cosY));
        const farRx = Math.max(0.028 * H, fullLensRx * cosY * 0.92);
        const nearLensX = nearEyeX + 0.055 * H * sinY;
        const farLensX = farEyeX + 0.03 * H * sinY;

        glassNear.setAttribute("cx", nearLensX.toFixed(1));
        glassNear.setAttribute("cy", eyeY.toFixed(1));
        glassNear.setAttribute("rx", nearRx.toFixed(1));
        glassNear.setAttribute("ry", lensRy.toFixed(1));

        glassFar.setAttribute("cx", farLensX.toFixed(1));
        glassFar.setAttribute("cy", eyeY.toFixed(1));
        glassFar.setAttribute("rx", farRx.toFixed(1));
        glassFar.setAttribute("ry", (lensRy * 0.96).toFixed(1));
        glassFar.setAttribute("opacity", farEyeOp.toFixed(2));

        glassBridge.setAttribute("d", `M ${(nearLensX + nearRx).toFixed(1)},${(eyeY - 0.02 * H).toFixed(1)} Q ${((nearLensX + farLensX) * 0.5).toFixed(1)},${(eyeY - 0.06 * H).toFixed(1)} ${(farLensX - farRx).toFixed(1)},${(eyeY - 0.02 * H).toFixed(1)}`);
        glassBridge.setAttribute("opacity", farEyeOp.toFixed(2));

        const hingeX = nearLensX - nearRx * 0.95;
        const earTopY = earY - 0.09 * H;
        glassTemple.setAttribute("d", `M ${hingeX.toFixed(1)},${(eyeY - 0.02 * H).toFixed(1)} L ${(nearEarX - 0.02 * H).toFixed(1)},${earTopY.toFixed(1)} Q ${(nearEarX - 0.09 * H).toFixed(1)},${(earTopY + 0.03 * H).toFixed(1)} ${(nearEarX - 0.08 * H).toFixed(1)},${(earTopY + 0.10 * H).toFixed(1)}`);
        glassTemple.setAttribute("opacity", smoothstep(0.12, 0.35, y).toFixed(2));
      }

      // ---- 3. HAIR STYLES WITH 2.5D TURN + SPRING LAG ----
      const partX = faceCx * 0.55;
      const hbShift = -0.22 * H * sinY;
      hairBackG.setAttribute("transform", `translate(${hbShift.toFixed(1)}, ${(-0.55 * H).toFixed(1)}) rotate(${(hairLagDeg || 0).toFixed(2)}) translate(${(-hbShift).toFixed(1)}, ${(0.55 * H).toFixed(1)})`);

      if (dna.hairStyle === "scholar_locks") {
        hairBackPath.setAttribute("d",
          `M ${(backEdgeX - 0.08 * H).toFixed(1)},${(-0.88 * H).toFixed(1)} ` +
          `C ${(backEdgeX - 0.34 * H).toFixed(1)},${(-0.62 * H).toFixed(1)} ${(backEdgeX - 0.38 * H).toFixed(1)},${(-0.10 * H).toFixed(1)} ${(backEdgeX - 0.28 * H).toFixed(1)},${(0.18 * H).toFixed(1)} ` +
          `C ${(backEdgeX - 0.06 * H).toFixed(1)},${(0.28 * H).toFixed(1)} ${(backEdgeX + 0.16 * H).toFixed(1)},${(0.18 * H).toFixed(1)} ${(backEdgeX + 0.24 * H).toFixed(1)},${(0.24 * H).toFixed(1)} ` +
          `L ${(frontEdgeX * 0.45).toFixed(1)},${(-0.16 * H).toFixed(1)} L ${(frontEdgeX * 0.90).toFixed(1)},${(-0.88 * H).toFixed(1)} Z`
        );
        hairBackMid.setAttribute("d",
          `M ${(backEdgeX - 0.06 * H).toFixed(1)},${(-0.82 * H).toFixed(1)} ` +
          `C ${(backEdgeX - 0.26 * H).toFixed(1)},${(-0.52 * H).toFixed(1)} ${(backEdgeX - 0.26 * H).toFixed(1)},${(-0.08 * H).toFixed(1)} ${(backEdgeX - 0.16 * H).toFixed(1)},${(0.10 * H).toFixed(1)} ` +
          `L ${(backEdgeX + 0.08 * H).toFixed(1)},${(-0.18 * H).toFixed(1)} Z`
        );
        hairFrontPath.setAttribute("d",
          `M ${(frontEdgeX * 0.98).toFixed(1)},${(-0.82 * H).toFixed(1)} ` +
          `C ${(frontEdgeX * 0.92).toFixed(1)},${(-1.14 * H).toFixed(1)} ${(backEdgeX * 0.96).toFixed(1)},${(-1.16 * H).toFixed(1)} ${(backEdgeX * 1.12).toFixed(1)},${(-0.78 * H).toFixed(1)} ` +
          `C ${(backEdgeX * 1.18).toFixed(1)},${(-0.46 * H).toFixed(1)} ${(nearEarX - 0.08 * H).toFixed(1)},${(-0.22 * H).toFixed(1)} ${(nearEarX + 0.04 * H).toFixed(1)},${(-0.42 * H).toFixed(1)} ` +
          `C ${(nearEarX + 0.06 * H).toFixed(1)},${(-0.68 * H).toFixed(1)} ${(partX - 0.06 * H).toFixed(1)},${(-0.84 * H).toFixed(1)} ${(partX + 0.10 * H).toFixed(1)},${(-0.82 * H).toFixed(1)} ` +
          `Q ${(frontEdgeX * 0.72).toFixed(1)},${(-0.88 * H).toFixed(1)} ${(frontEdgeX * 0.98).toFixed(1)},${(-0.82 * H).toFixed(1)} Z`
        );
        hairFrontHi.setAttribute("d", `M ${(partX + 0.18 * H).toFixed(1)},${(-0.98 * H).toFixed(1)} Q ${(backEdgeX * 0.35).toFixed(1)},${(-1.06 * H).toFixed(1)} ${(backEdgeX * 0.92).toFixed(1)},${(-0.66 * H).toFixed(1)}`);
      } else if (dna.hairStyle === "victorian_bun") {
        chignonBun.setAttribute("cx", (backEdgeX - 0.14 * H * sinY - 0.06 * H).toFixed(1));
        chignonBun.setAttribute("cy", (-0.42 * H).toFixed(1));
        chignonBun.setAttribute("rx", (0.24 * H).toFixed(1));
        chignonBun.setAttribute("ry", (0.21 * H).toFixed(1));
        hairBackPath.setAttribute("d", `M ${backEdgeX.toFixed(1)},${(-0.86 * H).toFixed(1)} Q ${(backEdgeX - 0.16 * H).toFixed(1)},${(-0.46 * H).toFixed(1)} ${(backEdgeX + 0.02 * H).toFixed(1)},${(-0.20 * H).toFixed(1)} L 0,${(-0.48 * H).toFixed(1)} Z`);
        hairFrontPath.setAttribute("d",
          `M ${(frontEdgeX * 0.96).toFixed(1)},${(-0.78 * H).toFixed(1)} ` +
          `C ${(frontEdgeX * 0.94).toFixed(1)},${(-1.14 * H).toFixed(1)} ${(backEdgeX * 0.98).toFixed(1)},${(-1.16 * H).toFixed(1)} ${(backEdgeX * 1.08).toFixed(1)},${(-0.76 * H).toFixed(1)} ` +
          `C ${(backEdgeX * 1.08).toFixed(1)},${(-0.50 * H).toFixed(1)} ${(nearEarX - 0.02 * H).toFixed(1)},${(-0.40 * H).toFixed(1)} ${(nearEarX + 0.06 * H).toFixed(1)},${(-0.50 * H).toFixed(1)} ` +
          `Q ${(partX).toFixed(1)},${(-0.86 * H).toFixed(1)} ${(frontEdgeX * 0.96).toFixed(1)},${(-0.78 * H).toFixed(1)} Z`
        );
        hairFrontHi.setAttribute("d", `M ${(partX + 0.16 * H).toFixed(1)},${(-0.98 * H).toFixed(1)} Q ${(backEdgeX * 0.30).toFixed(1)},${(-1.05 * H).toFixed(1)} ${(backEdgeX * 0.86).toFixed(1)},${(-0.68 * H).toFixed(1)}`);
      } else if (dna.hairStyle === "einstein_wild") {
        // Fluffy, organically layered wavy silver mane framing temples & ears (NO smooth helmet cap!)
        hairBackPath.setAttribute("d",
          `M ${(backEdgeX - 0.16 * H).toFixed(1)},${(-0.92 * H).toFixed(1)} ` +
          `C ${(backEdgeX - 0.46 * H).toFixed(1)},${(-0.82 * H).toFixed(1)} ${(backEdgeX - 0.50 * H).toFixed(1)},${(-0.46 * H).toFixed(1)} ${(backEdgeX - 0.38 * H).toFixed(1)},${(-0.28 * H).toFixed(1)} ` +
          `C ${(backEdgeX - 0.44 * H).toFixed(1)},${(-0.14 * H).toFixed(1)} ${(backEdgeX - 0.24 * H).toFixed(1)},${(-0.04 * H).toFixed(1)} ${(backEdgeX - 0.04 * H).toFixed(1)},${(-0.12 * H).toFixed(1)} ` +
          `L ${(frontEdgeX + 0.16 * H * cosY).toFixed(1)},${(-0.14 * H).toFixed(1)} ` +
          `C ${(frontEdgeX + 0.34 * H * cosY).toFixed(1)},${(-0.34 * H).toFixed(1)} ${(frontEdgeX + 0.30 * H * cosY).toFixed(1)},${(-0.76 * H).toFixed(1)} ${(frontEdgeX * 0.90).toFixed(1)},${(-1.08 * H).toFixed(1)} ` +
          `C ${(0.35 * H).toFixed(1)},${(-1.26 * H).toFixed(1)} ${(-0.35 * H).toFixed(1)},${(-1.26 * H).toFixed(1)} ${(backEdgeX - 0.16 * H).toFixed(1)},${(-0.92 * H).toFixed(1)} Z`
        );
        hairFrontPath.setAttribute("d",
          `M ${(frontEdgeX * 0.96).toFixed(1)},${(-0.80 * H).toFixed(1)} ` +
          `C ${(frontEdgeX * 1.06).toFixed(1)},${(-1.12 * H).toFixed(1)} ${(0.45 * H).toFixed(1)},${(-1.28 * H).toFixed(1)} ${(0.08 * H).toFixed(1)},${(-1.20 * H).toFixed(1)} ` +
          `C ${(-0.28 * H).toFixed(1)},${(-1.30 * H).toFixed(1)} ${(backEdgeX * 1.10).toFixed(1)},${(-1.14 * H).toFixed(1)} ${(backEdgeX * 1.24).toFixed(1)},${(-0.80 * H).toFixed(1)} ` +
          `C ${(backEdgeX * 1.32).toFixed(1)},${(-0.56 * H).toFixed(1)} ${(nearEarX - 0.22 * H).toFixed(1)},${(-0.32 * H).toFixed(1)} ${(nearEarX - 0.06 * H).toFixed(1)},${(-0.34 * H).toFixed(1)} ` +
          `C ${(nearEarX - 0.04 * H).toFixed(1)},${(-0.62 * H).toFixed(1)} ${(backEdgeX * 0.45).toFixed(1)},${(-0.84 * H).toFixed(1)} ${(partX).toFixed(1)},${(-0.84 * H).toFixed(1)} ` +
          `Q ${(frontEdgeX * 0.62).toFixed(1)},${(-0.92 * H).toFixed(1)} ${(frontEdgeX * 0.96).toFixed(1)},${(-0.80 * H).toFixed(1)} Z`
        );
        hairFrontHi.setAttribute("d", `M ${(backEdgeX * 0.92).toFixed(1)},${(-0.74 * H).toFixed(1)} Q ${(-0.22 * H).toFixed(1)},${(-1.16 * H).toFixed(1)} ${(0.24 * H).toFixed(1)},${(-1.08 * H).toFixed(1)} Q ${(frontEdgeX * 0.72).toFixed(1)},${(-1.04 * H).toFixed(1)} ${(frontEdgeX * 0.86).toFixed(1)},${(-0.88 * H).toFixed(1)}`);
      } else {
        // sleek_bob / modern_short
        hairBackPath.setAttribute("d", `M ${(backEdgeX - 0.06 * H).toFixed(1)},${(-0.86 * H).toFixed(1)} C ${(backEdgeX - 0.22 * H).toFixed(1)},${(-0.56 * H).toFixed(1)} ${(backEdgeX - 0.20 * H).toFixed(1)},${(-0.16 * H).toFixed(1)} ${(backEdgeX + 0.06 * H).toFixed(1)},${(-0.08 * H).toFixed(1)} L 0,${(-0.46 * H).toFixed(1)} Z`);
        hairFrontPath.setAttribute("d", `M ${(frontEdgeX * 0.96).toFixed(1)},${(-0.80 * H).toFixed(1)} C ${(frontEdgeX * 0.92).toFixed(1)},${(-1.14 * H).toFixed(1)} ${(backEdgeX * 0.98).toFixed(1)},${(-1.16 * H).toFixed(1)} ${(backEdgeX * 1.10).toFixed(1)},${(-0.74 * H).toFixed(1)} C ${(backEdgeX * 1.10).toFixed(1)},${(-0.46 * H).toFixed(1)} ${(nearEarX - 0.04 * H).toFixed(1)},${(-0.34 * H).toFixed(1)} ${(nearEarX + 0.06 * H).toFixed(1)},${(-0.52 * H).toFixed(1)} Q ${partX.toFixed(1)},${(-0.86 * H).toFixed(1)} ${(frontEdgeX * 0.96).toFixed(1)},${(-0.80 * H).toFixed(1)} Z`);
        hairFrontHi.setAttribute("d", `M ${(partX + 0.14 * H).toFixed(1)},${(-0.98 * H).toFixed(1)} Q ${(backEdgeX * 0.28).toFixed(1)},${(-1.05 * H).toFixed(1)} ${(backEdgeX * 0.84).toFixed(1)},${(-0.68 * H).toFixed(1)}`);
      }

      // Compute exact 2.5D shoulder socket positions on the cylinder (or directly from illustrated garment art!)
      let nearShX = lerp(-halfShW * 0.82, -0.08 * H, sin2Y);
      let nearShY = shY + 0.24 * H;
      let farShX = lerp(halfShW * 0.82, 0.14 * H, sin2Y);
      let farShY = shY + 0.22 * H;

      if (hasBodyRigTorso) {
        const tViewKey = y < 0.28 ? "front" : (y < 0.72 ? "three_quarter" : "profile");
        const tFb = bodyRigTorsoSlots[tViewKey] ? tViewKey : (bodyRigTorsoSlots.three_quarter ? "three_quarter" : Object.keys(bodyRigTorsoSlots)[0]);
        Object.keys(bodyRigTorsoSlots).forEach((k) => {
          const on = k === tFb ? "1" : "0";
          bodyRigTorsoSlots[k].slot.setAttribute("opacity", on);
          if (bodyRigCollarSlots[k]) bodyRigCollarSlots[k].setAttribute("opacity", on);
        });
        const actSlot = bodyRigTorsoSlots[tFb];
        if (actSlot) {
          nearShX = actSlot.nearSh.x;
          nearShY = actSlot.nearSh.y;
          farShX = actSlot.farSh.x;
          farShY = actSlot.farSh.y;
        }
      }

      // Keep semantic QA anchors synced with exact joint centers!
      const headY = -M.torsoH + (hasBodyRigTorso ? 0.14 * H : 0.04 * H);
      qaNeckTorso.setAttribute("cx", neckCx.toFixed(1));
      qaNeckTorso.setAttribute("cy", (headY + 0.24 * H).toFixed(1));
      qaNeckHead.setAttribute("cx", neckCx.toFixed(1));
      qaNeckHead.setAttribute("cy", (0.24 * H).toFixed(1));
      qaEyeCenter.setAttribute("cx", faceCx.toFixed(1));
      qaEyeCenter.setAttribute("cy", eyeY.toFixed(1));
      qaNearShoulderTorso.setAttribute("cx", nearShX.toFixed(1));
      qaNearShoulderTorso.setAttribute("cy", nearShY.toFixed(1));

      return { flipX: baseScaleX, nearShX, nearShY, farShX, farShY, headY, eyeY, faceCx };
    }

    // Live world transform tracker for StudioLighting & DialogueDirector!
    const liveWorld = { x: dna.x, y: dna.y, scale: dna.scale, yaw: dna.initialYaw || 0.48, hipY: 0 };

    /**
     * Evaluate a MediaPipe Pose Motion-Capture Track (`extract_mocap_pose.py`) at time `t`!
     * Deterministically interpolates joint channels (100% scrub-safe!).
     */
    function evaluateMocapTrack(track, t, loop) {
      if (!track || !track.frames || !track.frames.length) return null;
      const frames = track.frames;
      const dur = track.duration || frames[frames.length - 1].t || 1;
      const tt = loop ? (((t % dur) + dur) % dur) : clamp(t, frames[0].t, frames[frames.length - 1].t);
      let idx = 0;
      for (let i = 0; i < frames.length - 1; i++) {
        if (tt >= frames[i].t && tt <= frames[i + 1].t) { idx = i; break; }
        if (tt > frames[i + 1].t) idx = i + 1;
      }
      const a = frames[idx];
      const b = frames[Math.min(frames.length - 1, idx + 1)];
      const span = Math.max(1e-4, b.t - a.t);
      const u = clamp((tt - a.t) / span, 0, 1);
      const s = u * u * (3 - 2 * u); // smooth cubic Hermite blend
      const lerpPt = (pa, pb) => (pa && pb ? { x: lerp(pa.x, pb.x, s) * (H / 100), y: lerp(pa.y, pb.y, s) * (H / 100) } : null);
      return {
        yaw: lerp(a.yaw, b.yaw, s),
        pitch: lerp(a.pitch || 0, b.pitch || 0, s),
        torsoLean: lerp(a.torsoLean || 0, b.torsoLean || 0, s),
        headRot: lerp(a.headRot || 0, b.headRot || 0, s),
        rightHandTarget: lerpPt(a.rHand, b.rHand),
        leftHandTarget: lerpPt(a.lHand, b.lHand),
        hipDx: lerp(a.hipDx || 0, b.hipDx || 0, s) * (H / 100),
        hipDy: lerp(a.hipDy || 0, b.hipDy || 0, s) * (H / 100),
        frontFoot: lerpPt(a.rFoot, b.rFoot),
        backFoot: lerpPt(a.lFoot, b.lFoot),
      };
    }

    // ========================================================================
    // PER-FRAME MASTER UPDATE
    // ========================================================================
    function update(t, p) {
      const rawO = p || {};
      let o = rawO;
      if (rawO.mocapTrack) {
        const mcT = rawO.mocapTime !== undefined ? rawO.mocapTime : t;
        const mc = evaluateMocapTrack(rawO.mocapTrack, mcT, rawO.mocapLoop !== false);
        if (mc) {
          o = Object.assign({}, mc, rawO);
          if (rawO.rightHandTarget === undefined && mc.rightHandTarget) o.rightHandTarget = mc.rightHandTarget;
          if (rawO.leftHandTarget === undefined && mc.leftHandTarget) o.leftHandTarget = mc.leftHandTarget;
          if (rawO.yaw === undefined) o.yaw = mc.yaw;
          if (rawO.torsoLean === undefined) o.torsoLean = mc.torsoLean;
          if (rawO.headRot === undefined) o.headRot = mc.headRot;
        }
      }
      const C2D = global.OnurononCinema2D;
      const qt = C2D ? C2D.steppedTime(t, o.fps || 24) : t;
      const breath = C2D ? C2D.asymmetricBreath(qt, o.breathsPerMin || 15, o.breathPhase || 0) : 0.5 + 0.5 * Math.sin(t * 1.5);

      // 1. Optional Full-Body Natural Biomechanical Gait (Richard Williams Walk!)
      let hipX = 0, hipY = 0, gait = null;
      if (dna.mode === "full_body") {
        gait = solveNaturalWalk(t, {
          mode: o.gaitMode || "walk", H, L1: M.thighLen, L2: M.shinLen, ankleDrop: M.ankleDrop,
          cyclesPerSec: o.walkSpeed || 0.78, strideFrac: o.strideFrac !== undefined ? o.strideFrac : 1.04,
        });
        hipX = gait.hipX + (o.hipDx || 0);
        hipY = gait.hipY + (o.hipDy || 0);
        const fFoot = o.frontFoot || gait.frontFoot;
        const bFoot = o.backFoot || gait.backFoot;
        const ikF = solve2BoneLegIK(hipX, hipY, fFoot.x, fFoot.y, M.thighLen, M.shinLen, 1);
        const ikB = solve2BoneLegIK(hipX, hipY, bFoot.x, bFoot.y, M.thighLen, M.shinLen, 1);

        frontLeg.thigh.setAttribute("transform", `translate(${(hipX - 0.04 * H).toFixed(1)}, ${hipY.toFixed(1)}) rotate(${ikF.thighRotDeg.toFixed(2)})`);
        frontLeg.shin.setAttribute("transform", `translate(0, ${M.thighLen}) rotate(${ikF.shinLocalRotDeg.toFixed(2)})`);
        frontLeg.foot.setAttribute("transform", `translate(0, ${M.shinLen}) rotate(${(-(ikF.thighRotDeg + ikF.shinLocalRotDeg) + (fFoot.pitchDeg || 0)).toFixed(2)})`);

        backLeg.thigh.setAttribute("transform", `translate(${(hipX + 0.12 * H).toFixed(1)}, ${hipY.toFixed(1)}) rotate(${ikB.thighRotDeg.toFixed(2)})`);
        backLeg.shin.setAttribute("transform", `translate(0, ${M.thighLen}) rotate(${ikB.shinLocalRotDeg.toFixed(2)})`);
        backLeg.foot.setAttribute("transform", `translate(0, ${M.shinLen}) rotate(${(-(ikB.thighRotDeg + ikB.shinLocalRotDeg) + (bFoot.pitchDeg || 0)).toFixed(2)})`);

        coatTailBack.setAttribute("transform", `translate(${hipX.toFixed(1)}, ${hipY.toFixed(1)}) rotate(${gait.coatLagDeg.toFixed(2)})`);
        if (coatFlapFront) coatFlapFront.setAttribute("transform", `translate(${hipX.toFixed(1)}, ${hipY.toFixed(1)}) rotate(${(gait.coatLagDeg * 0.72).toFixed(2)})`);
        if (skirtG) skirtG.setAttribute("transform", `translate(${hipX.toFixed(1)}, ${hipY.toFixed(1)}) rotate(${(gait.coatLagDeg * 0.36).toFixed(2)})`);
      }

      // 2. Real Whisper Lip-Sync + Blink + 2.5D Yaw/Pitch Anatomy!
      const yawVal = (o.yaw !== undefined ? o.yaw : dna.initialYaw) + (gait ? gait.yawTwist : 0);
      const blinkOp = C2D ? C2D.evaluateBlink(t, o.blinkTimes || [1.3, 4.4, 7.8, 11.2, 14.5]) : 0;
      const lip = o.whisperWords ? evaluateWhisperLipSync(o.whisperWords, t) : (o.lip || { code: "closed", jaw: 0, w: 1, h: 0 });
      const hairLag = o.hairLagDeg !== undefined ? o.hairLagDeg : (gait ? gait.coatLagDeg * 0.75 : Math.sin(qt * 2.2) * 1.8);

      const geom = update25DAnatomy(yawVal, o.pitch || 0, blinkOp, o.gaze, lip, o.mood || "neutral", hairLag);

      // 3. Body Breathing, Torso Lean, & Head Nod (sync farArmRoot identically with bodyRoot!)
      const lean = (o.torsoLean !== undefined ? o.torsoLean : (gait ? gait.torsoLeanDeg : 1.0)) + (breath - 0.5) * 0.9;
      const bodyXf = `translate(${hipX.toFixed(1)}, ${(hipY - breath * 3.0).toFixed(1)}) scale(${geom.flipX}, 1) rotate(${lean.toFixed(2)})`;
      bodyRoot.setAttribute("transform", bodyXf);
      farArmRoot.setAttribute("transform", bodyXf);

      const hRot = (o.headRot || 0) - breath * 1.0;
      headGroup.setAttribute("transform", `translate(0, ${geom.headY.toFixed(1)}) rotate(${hRot.toFixed(2)})`);

      // Subtle deterministic 2D soft-cloth secondary drape bend on illustrated wool coat!
      if (hasBodyRigTorso) {
        const clothSkew = clamp((lean - 1.0) * 0.32 + Math.sin(qt * 1.65) * 0.55 + (gait ? gait.coatLagDeg * 0.08 : 0), -2.2, 2.2);
        const clothBreathY = 1.0 + (breath - 0.5) * 0.014;
        const clothXf = `translate(0, ${(0.12 * H).toFixed(1)}) skewX(${clothSkew.toFixed(2)}) scale(1, ${clothBreathY.toFixed(4)}) translate(0, ${(-0.12 * H).toFixed(1)})`;
        illustratedTorsoLayer.setAttribute("transform", clothXf);
        illustratedCollarLayer.setAttribute("transform", clothXf);
      }

      // 4. Articulated 2-Bone Arm IK + 15-DOF 5-Finger Pose Morphing (BOTH Arms!)
      const solveArm = (armObj, shX, shY, target, wristRot, poseSpec, propWorldDeg) => {
        let tgt = target;
        if (!tgt && gait && (o.gaitMode || "walk") === "walk") {
          const swing = (armObj === nearArm ? gait.armSwingDeg : -gait.armSwingDeg) * RAD;
          // Natural relaxed hanging arm swing (~16° elbow flex, NEVER tucked behind coat flap!)
          tgt = { x: Math.sin(swing) * (M.upperArmLen + M.forearmLen) * 0.42 + 22, y: Math.cos(swing) * (M.upperArmLen + M.forearmLen) * 0.92 };
        }
        if (!tgt) tgt = { x: 45, y: 185 };

        const ik = C2D.solve2BoneIK(0, 0, tgt.x, tgt.y, M.upperArmLen, M.forearmLen, 1, {
          restUpperDeg: 90, restLowerDeg: 90, upperRange: [-55, 165], maxFlexDeg: 138,
        });
        armObj.upper.setAttribute("transform", `translate(${shX.toFixed(1)}, ${shY.toFixed(1)}) rotate(${ik.localUpperRot.toFixed(2)})`);
        armObj.fore.setAttribute("transform", `translate(0, ${M.upperArmLen}) rotate(${ik.localLowerRot.toFixed(2)})`);
        const wRot = wristRot !== undefined ? wristRot : 0;
        armObj.hand.setAttribute("transform", `translate(0, ${M.forearmLen}) rotate(${wRot.toFixed(2)})`);

        let pOff = armObj.handRig.getPropOffset();
        if (poseSpec) {
          if (typeof poseSpec === "string") pOff = armObj.handRig.setPose(poseSpec, t);
          else if (poseSpec.from && poseSpec.to) pOff = armObj.handRig.blendPoses(poseSpec.from, poseSpec.to, poseSpec.u, t);
        }
        if (propWorldDeg !== undefined) {
          const netDeg = lean + ik.localUpperRot + ik.localLowerRot + wRot;
          armObj.propSocket.setAttribute("transform", `translate(${pOff.x.toFixed(1)}, ${pOff.y.toFixed(1)}) rotate(${(propWorldDeg - netDeg).toFixed(2)})`);
        }
      };

      solveArm(nearArm, geom.nearShX, geom.nearShY, o.rightHandTarget, o.rightWristRot, o.rightPose, o.rightPropWorldDeg);
      if (o.showLeftArm !== false) {
        farArmLayer.setAttribute("opacity", "1");
        solveArm(farArm, geom.farShX, geom.farShY, o.leftHandTarget, o.leftWristRot, o.leftPose, o.leftPropWorldDeg);
      } else {
        farArmLayer.setAttribute("opacity", "0");
      }

      // 5. Dynamic World Position / Scale + Live State Export
      const rx = o.x !== undefined ? o.x : dna.x;
      const ry = o.y !== undefined ? o.y : dna.y;
      const rs = o.scale !== undefined ? o.scale : dna.scale;
      liveWorld.x = rx; liveWorld.y = ry; liveWorld.scale = rs; liveWorld.yaw = yawVal; liveWorld.hipY = hipY;
      if (o.x !== undefined || o.y !== undefined || o.scale !== undefined) {
        root.setAttribute("transform", `translate(${rx.toFixed(1)}, ${ry.toFixed(1)}) scale(${rs.toFixed(4)})`);
      }
    }

    function getWorldState() {
      return Object.assign({}, liveWorld);
    }

    function getEyeWorldPos() {
      const sign = liveWorld.yaw < -0.001 ? -1 : 1;
      const eyLocal = liveWorld.hipY - M.torsoH - 0.48 * H;
      const exLocal = sign * 0.24 * H * Math.sin(Math.abs(liveWorld.yaw) * Math.PI * 0.5);
      return {
        x: liveWorld.x + exLocal * liveWorld.scale,
        y: liveWorld.y + eyLocal * liveWorld.scale,
      };
    }

    return {
      root, bodyRoot, torsoGroup, headGroup, nearArm, farArm, metrics: M, dna,
      attachTurnaroundHead, attachBodyRigPuppet, evaluateMocapTrack, getWorldState, getEyeWorldPos,
      update,
    };
  }

  global.OnurononGlobalCharacter = {
    GLOBAL_DNA_PRESETS,
    solve2BoneLegIK,
    solveNaturalWalk,
    evaluateWhisperLipSync,
    createGlobalCharacter,
  };
  if (global.OnurononVector2D) {
    global.OnurononVector2D.Global = global.OnurononGlobalCharacter;
    global.OnurononVector2D.createGlobalCharacter = createGlobalCharacter;
    global.OnurononVector2D.solveNaturalWalk = solveNaturalWalk;
    global.OnurononVector2D.evaluateWhisperLipSync = evaluateWhisperLipSync;
  }
})(window);
