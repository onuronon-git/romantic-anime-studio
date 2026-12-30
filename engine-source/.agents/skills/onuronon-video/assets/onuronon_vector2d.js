/**
 * ============================================================================
 * Onuronon Multi-Layer Vector / SVG 2D Character & Environment Engine v3.0
 * (Anatomical Historical Likeness + Kurzgesagt / Cosmos Cel-Shaded Edition)
 * ============================================================================
 * Pure-vector, infinite-resolution After-Effects-style multi-layer 2D cartoon
 * engine with **anatomically sculpted historical likeness presets** (NOT simple
 * oval cartoon faces!) — combining graphic-novel portrait craft with full
 * hierarchical SVG `<g>` bone rigging (`solve2BoneIK`, `propWorldDeg`, 12fps
 * blinks, ballistic eye saccades, speaking visemes, asymmetric breathing,
 * hair-lock follow-through, and dual-tone chiaroscuro rim lighting).
 *
 * Built-in Historical Likeness Presets (`CHARACTER_PRESETS`):
 *  - `marie_curie`  : Sculpted cheekbones, almond eyes, Victorian pompadour &
 *                     chignon bun with loose curl tendrils, pleated dark blouse.
 *  - `isaac_newton` : Sharp angular jawline, prominent aquiline nose, brooding
 *                     brows, cascading 17th-century wavy shoulder locks, lace
 *                     cravat & Cambridge scholar frock coat.
 */
(function (global) {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs, parent) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach((k) => node.setAttribute(k, String(attrs[k])));
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  function ensureDefs(svgRoot) {
    let defs = svgRoot.querySelector("defs");
    if (!defs) defs = el("defs", {}, svgRoot);
    return defs;
  }

  function addLinGrad(defs, id, x1, y1, x2, y2, stops) {
    if (defs.querySelector(`#${id}`)) return;
    const g = el("linearGradient", { id, x1, y1, x2, y2 }, defs);
    stops.forEach(([off, col, op]) => {
      const a = { offset: off, "stop-color": col };
      if (op !== undefined) a["stop-opacity"] = op;
      el("stop", a, g);
    });
  }

  function addRadGrad(defs, id, cx, cy, r, stops) {
    if (defs.querySelector(`#${id}`)) return;
    const g = el("radialGradient", { id, cx, cy, r }, defs);
    stops.forEach(([off, col, op]) => {
      const a = { offset: off, "stop-color": col };
      if (op !== undefined) a["stop-opacity"] = op;
      el("stop", a, g);
    });
  }

  const CHARACTER_PRESETS = {
    marie_curie: {
      archetype: "marie_curie",
      skinLight: "#f4d4b6",
      skinMid: "#e1b28e",
      skinShadow: "#b57e5e",
      lipUpper: "#9c544b",
      lipLower: "#c47468",
      irisColor: "#4b7b84",
      hairLight: "#986a42",
      hairMid: "#624026",
      hairDark: "#2e1c11",
      coatLight: "#344052",
      coatMid: "#1f2735",
      coatDark: "#121721",
      collar: "#eee5d4",
      rimKeyColor: "#6ef7d2",
      rimBackColor: "#ffcb74",
      stroke: "#161318",
    },
    isaac_newton: {
      archetype: "isaac_newton",
      skinLight: "#f2cfb0",
      skinMid: "#daa882",
      skinShadow: "#a67050",
      lipUpper: "#8d5044",
      lipLower: "#b56c5c",
      irisColor: "#4c5f6e",
      hairLight: "#8a5a34",
      hairMid: "#53321b",
      hairDark: "#26150b",
      coatLight: "#4c2730",
      coatMid: "#2e171e",
      coatDark: "#180b10",
      collar: "#f5efe2",
      rimKeyColor: "#74e8ff",
      rimBackColor: "#ffba58",
      stroke: "#181112",
    },
  };

  /**
   * Build a Cosmos / Graphic-Novel Quality Anatomically Sculpted Pure-Vector
   * Historical Character (`marie_curie`, `isaac_newton`, or custom overrides).
   */
  function buildVectorCharacter(parentSvg, opts) {
    const presetName = (opts && opts.preset) || "marie_curie";
    const basePreset = CHARACTER_PRESETS[presetName] || CHARACTER_PRESETS.marie_curie;
    const cfg = Object.assign({
      id: "vchar",
      x: 960,
      y: 760,
      scale: 1.0,
      facing: 1,
      strokeWidth: 2.1,
      upperArmLen: 122,
      forearmLen: 112,
    }, basePreset, opts || {});

    const isNewton = cfg.archetype === "isaac_newton";
    const svgOwner = parentSvg.ownerSVGElement || parentSvg;
    const defs = ensureDefs(svgOwner);
    const uid = cfg.id;
    const sw = cfg.strokeWidth;

    // Painterly 3-stop directional chiaroscuro cel-shading gradients
    addLinGrad(defs, `${uid}-skin-g`, "95%", "18%", "5%", "88%", [
      ["0%", cfg.skinLight],
      ["52%", cfg.skinMid],
      ["100%", cfg.skinShadow],
    ]);
    addLinGrad(defs, `${uid}-coat-g`, "95%", "12%", "0%", "90%", [
      ["0%", cfg.coatLight],
      ["50%", cfg.coatMid],
      ["100%", cfg.coatDark],
    ]);
    addLinGrad(defs, `${uid}-hair-g`, "80%", "5%", "10%", "98%", [
      ["0%", cfg.hairLight],
      ["46%", cfg.hairMid],
      ["100%", cfg.hairDark],
    ]);
    addRadGrad(defs, `${uid}-cheek-g`, "50%", "50%", "50%", [
      ["0%", "#d97268", "0.34"],
      ["100%", "#d97268", "0"],
    ]);

    const root = el("g", {
      id: uid,
      transform: `translate(${cfg.x}, ${cfg.y}) scale(${cfg.scale * cfg.facing}, ${cfg.scale})`,
    }, parentSvg);

    // Lower coat / skirt silhouette
    const cloakBack = el("g", { id: `${uid}-cloak-back` }, root);
    el("path", {
      d: "M -62 -10 Q -86 125 -98 270 L 78 270 Q 68 120 50 -10 Z",
      fill: cfg.coatDark, stroke: cfg.stroke, "stroke-width": sw, "stroke-linejoin": "round",
    }, cloakBack);

    // Back Arm (2-bone IK far shoulder at x=+22, y=-184)
    const backUpperArm = el("g", { id: `${uid}-arm-back-upper`, transform: "translate(22, -184)" }, root);
    el("path", {
      d: `M -15 -10 C -20 36 -17 86 -12 ${cfg.upperArmLen} A 12 12 0 0 0 12 ${cfg.upperArmLen} C 17 86 18 36 15 -10 A 15 15 0 0 0 -15 -10 Z`,
      fill: cfg.coatDark, stroke: cfg.stroke, "stroke-width": sw,
    }, backUpperArm);
    const backForearm = el("g", { id: `${uid}-arm-back-lower`, transform: `translate(0, ${cfg.upperArmLen})` }, backUpperArm);
    el("path", {
      d: `M -12 -5 C -14 38 -11 76 -9 ${cfg.forearmLen} A 9 9 0 0 0 9 ${cfg.forearmLen} C 11 76 14 38 12 -5 Z`,
      fill: cfg.coatDark, stroke: cfg.stroke, "stroke-width": sw,
    }, backForearm);
    const backHand = el("g", { id: `${uid}-hand-back`, transform: `translate(0, ${cfg.forearmLen})` }, backForearm);
    el("path", {
      d: "M -8 0 C -12 14 -8 29 3 31 C 12 32 16 19 12 6 C 10 0 4 -2 -8 0 Z",
      fill: cfg.skinShadow, stroke: cfg.stroke, "stroke-width": sw * 0.85,
    }, backHand);

    // =========================================================================
    // TORSO (Period-Accurate Historical Costume: Marie Victorian Blouse vs Newton 1665 Frock Coat!)
    // =========================================================================
    const torso = el("g", { id: `${uid}-torso` }, root);
    const shoulderW = isNewton ? 66 : 56;
    el("path", {
      d: `M ${-shoulderW} 12 C ${-shoulderW - 6} -76 ${-shoulderW + 4} -168 -40 -206 L 40 -206 C ${shoulderW - 2} -168 ${shoulderW + 6} -76 ${shoulderW - 4} 12 Z`,
      fill: `url(#${uid}-coat-g)`, stroke: cfg.stroke, "stroke-width": sw, "stroke-linejoin": "round",
    }, torso);
    // Deep shadow drape on back half of torso
    el("path", {
      d: `M ${-shoulderW} 12 C ${-shoulderW - 6} -76 ${-shoulderW + 4} -168 -40 -206 L -8 -206 C -24 -150 -26 -68 -16 12 Z`,
      fill: cfg.coatDark, opacity: "0.56",
    }, torso);
    // Warm back rim-light kissing back shoulder
    el("path", {
      d: `M ${-shoulderW + 3} -18 C ${-shoulderW - 2} -92 ${-shoulderW + 8} -162 -38 -202`,
      fill: "none", stroke: cfg.rimBackColor, "stroke-width": 3.4, "stroke-linecap": "round", opacity: "0.74",
    }, torso);
    // Cool front bounce rim-light along chest
    const torsoFrontRim = el("path", {
      d: `M 38 -200 C ${shoulderW - 6} -158 ${shoulderW} -84 ${shoulderW - 8} -8`,
      fill: "none", stroke: cfg.rimKeyColor, "stroke-width": 4.2, "stroke-linecap": "round", opacity: "0.66",
    }, torso);

    if (isNewton) {
      // 17th-Century Flowing White Lace Scholar Cravat & Velvet Coat Lapels!
      el("path", {
        d: "M -24 -206 L 24 -206 L 16 -156 C 24 -138 18 -116 4 -108 C -8 -116 -18 -136 -14 -156 Z",
        fill: cfg.collar, stroke: cfg.stroke, "stroke-width": sw * 0.85, "stroke-linejoin": "round",
      }, torso);
      // Cravat linen fold lines
      el("path", {
        d: "M -6 -196 Q 2 -162 -2 -120 M 8 -196 Q 12 -160 6 -124",
        fill: "none", stroke: "#c4b69c", "stroke-width": 2.0, "stroke-linecap": "round",
      }, torso);
      // Broad dark velvet coat lapels + antique brass buttons
      el("path", {
        d: "M -36 -206 L -12 -128 L -42 -148 Z M 36 -206 L 14 -128 L 44 -148 Z",
        fill: cfg.coatLight, stroke: cfg.stroke, "stroke-width": sw * 0.8, "stroke-linejoin": "round",
      }, torso);
      el("circle", { cx: 12, cy: -96, r: 4.2, fill: "#d8a846", stroke: "#2a1b05", "stroke-width": 1.2 }, torso);
      el("circle", { cx: 14, cy: -62, r: 4.2, fill: "#d8a846", stroke: "#2a1b05", "stroke-width": 1.2 }, torso);
    } else {
      // Marie Curie's High-Collar Victorian Pleated Blouse + Subtle Work Apron Straps!
      el("path", {
        d: "M -22 -214 L 22 -214 L 24 -188 Q 0 -178 -24 -188 Z",
        fill: cfg.coatMid, stroke: cfg.stroke, "stroke-width": sw * 0.85,
      }, torso);
      // Delicate ivory Victorian collar trim + pleated yoke lines
      el("path", {
        d: "M -22 -214 Q 0 -206 22 -214",
        fill: "none", stroke: cfg.collar, "stroke-width": 4.2, "stroke-linecap": "round",
      }, torso);
      el("path", {
        d: "M -14 -184 L -10 -122 M 0 -182 L 2 -118 M 14 -184 L 14 -122",
        fill: "none", stroke: cfg.coatDark, "stroke-width": 2.0, opacity: "0.7",
      }, torso);
      // Subtle buttons down blouse front
      el("circle", { cx: 3, cy: -162, r: 2.8, fill: "#c6b698" }, torso);
      el("circle", { cx: 5, cy: -136, r: 2.8, fill: "#c6b698" }, torso);
      el("circle", { cx: 6, cy: -110, r: 2.8, fill: "#c6b698" }, torso);
    }

    // =========================================================================
    // HEAD & ANATOMICALLY SCULPTED PORTRAIT LIKENESS!
    // =========================================================================
    const head = el("g", { id: `${uid}-head`, transform: "translate(0, -210)" }, torso);

    // Back flowing hair mass (pivots with damped secondary follow-through!)
    const hairBack = el("g", { id: `${uid}-hair-back`, transform: "translate(-36, -96)" }, head);
    if (isNewton) {
      // Iconic 17th-century cascading wavy shoulder-length chestnut locks!
      el("path", {
        d: "M -14 -24 C -46 8 -54 68 -36 124 C -20 144 4 146 18 124 C 8 92 14 48 16 0 Z",
        fill: `url(#${uid}-hair-g)`, stroke: cfg.stroke, "stroke-width": sw, "stroke-linejoin": "round",
      }, hairBack);
      el("path", {
        d: "M -28 24 Q -42 66 -24 114 M -14 14 Q -24 62 -8 118",
        fill: "none", stroke: cfg.hairDark, "stroke-width": 2.6, "stroke-linecap": "round", opacity: "0.7",
      }, hairBack);
      el("path", {
        d: "M -36 16 C -48 48 -46 84 -32 114",
        fill: "none", stroke: cfg.rimBackColor, "stroke-width": 3.0, "stroke-linecap": "round", opacity: "0.68",
      }, hairBack);
    } else {
      // Marie Curie's signature voluminous Victorian chignon updo bun + stray curly tendrils!
      el("path", {
        d: "M -14 -26 C -44 -28 -58 -2 -44 22 C -32 38 -4 34 6 12 Z",
        fill: `url(#${uid}-hair-g)`, stroke: cfg.stroke, "stroke-width": sw, "stroke-linejoin": "round",
      }, hairBack);
      el("path", {
        d: "M -42 -14 C -36 -26 -14 -28 -4 -18",
        fill: "none", stroke: cfg.rimBackColor, "stroke-width": 2.8, "stroke-linecap": "round", opacity: "0.75",
      }, hairBack);
      el("path", {
        d: "M -38 6 Q -22 -6 -10 12 M -26 28 Q -34 46 -22 58",
        fill: "none", stroke: cfg.hairMid, "stroke-width": 2.6, "stroke-linecap": "round",
      }, hairBack);
    }

    // Sculpted Anatomical Neck + Sternocleidomastoid Shadow
    el("path", {
      d: "M -17 12 L -15 -42 L 16 -42 L 18 12 Z",
      fill: cfg.skinMid, stroke: cfg.stroke, "stroke-width": sw * 0.8,
    }, head);
    el("path", {
      d: "M -16 -42 L 16 -42 L 16 -14 C 4 -8 -10 -14 -16 -24 Z",
      fill: cfg.skinShadow, opacity: "0.78",
    }, head);

    // ANATOMICALLY SCULPTED 3/4 CRANIUM, BROW RIDGE, CHEEKBONE & JAWLINE (NOT a flat oval!)
    const facePath = isNewton
      // Angular aristocratic Newton jawline, hollow cheek & firm chin
      ? "M -40 -106 C -42 -152 32 -158 49 -114 C 54 -102 52 -92 48 -84 C 56 -72 56 -56 46 -46 C 45 -32 38 -16 24 -8 C 8 -2 -18 -14 -34 -38 C -42 -58 -42 -82 -40 -106 Z"
      // Refined Slavic Marie Curie high cheekbone, soft brow & delicate chin
      : "M -40 -104 C -42 -150 32 -156 49 -112 C 52 -100 50 -90 48 -82 C 54 -68 50 -52 44 -42 C 40 -26 30 -12 18 -8 C 2 -4 -20 -16 -34 -40 C -42 -60 -42 -82 -40 -104 Z";

    el("path", {
      d: facePath,
      fill: `url(#${uid}-skin-g)`, stroke: cfg.stroke, "stroke-width": sw, "stroke-linejoin": "round",
    }, head);

    // Painterly Chiaroscuro Facial Planes (temple shadow, cheekbone hollow, jaw shadow!)
    el("path", {
      d: isNewton
        ? "M -38 -102 C -40 -62 -24 -26 14 -10 C -4 -22 -18 -46 -16 -72 C -12 -86 -20 -98 -38 -102 Z"
        : "M -38 -100 C -40 -60 -22 -24 12 -10 C -6 -22 -20 -46 -22 -74 C -22 -86 -28 -96 -38 -100 Z",
      fill: cfg.skinShadow, opacity: "0.52",
    }, head);
    // Subtle cheek warmth
    el("ellipse", { cx: 14, cy: -62, rx: 16, ry: 10, fill: `url(#${uid}-cheek-g)` }, head);
    // Cool front key-light rim tracing forehead, cheekbone & chin
    const faceFrontRim = el("path", {
      d: "M 42 -118 C 52 -96 52 -64 44 -40 C 40 -24 30 -14 20 -10",
      fill: "none", stroke: cfg.rimKeyColor, "stroke-width": 3.4, "stroke-linecap": "round", opacity: "0.62",
    }, head);

    // Sculpted Ear tucked cleanly at temple
    el("path", {
      d: "M -36 -82 C -46 -84 -47 -60 -34 -58",
      fill: cfg.skinMid, stroke: cfg.stroke, "stroke-width": sw * 0.78,
    }, head);
    el("path", { d: "M -38 -75 Q -42 -69 -36 -65", fill: "none", stroke: cfg.skinShadow, "stroke-width": 1.8 }, head);

    // Sculpted Historical Nose (prominent aquiline bridge for Newton; refined bridge for Marie!)
    if (isNewton) {
      el("path", {
        d: "M 32 -92 L 38 -82 L 48 -58 L 32 -54",
        fill: "none", stroke: cfg.stroke, "stroke-width": sw * 0.9, "stroke-linecap": "round", "stroke-linejoin": "round",
      }, head);
      el("path", { d: "M 31 -54 L 46 -58 L 35 -50 Z", fill: cfg.skinShadow, opacity: "0.68" }, head);
      el("path", { d: "M 30 -92 L 26 -62 L 32 -55", fill: "none", stroke: cfg.skinShadow, "stroke-width": 2.2, opacity: "0.55" }, head);
    } else {
      el("path", {
        d: "M 32 -90 L 36 -76 L 44 -60 L 31 -56",
        fill: "none", stroke: cfg.stroke, "stroke-width": sw * 0.85, "stroke-linecap": "round", "stroke-linejoin": "round",
      }, head);
      el("path", { d: "M 30 -56 L 43 -60 L 33 -52 Z", fill: cfg.skinShadow, opacity: "0.55" }, head);
    }

    // Expressive Sculpted Two-Tone Lips (supports live lip-sync visemes too!)
    const mouth = el("path", {
      id: `${uid}-mouth`,
      d: isNewton ? "M -14 2 Q 0 -1 14 2" : "M -13 0 Q 0 4 13 -1",
      transform: "translate(26, -38) scale(0.45)",
      fill: cfg.lipUpper, stroke: cfg.stroke, "stroke-width": sw * 1.25, "stroke-linecap": "round",
    }, head);
    // Subtle lower-lip pillow highlight
    el("path", {
      d: "M 20 -33 Q 27 -30 33 -33",
      fill: "none", stroke: cfg.lipLower, "stroke-width": 2.4, "stroke-linecap": "round", opacity: "0.75",
    }, head);

    // =========================================================================
    // COSMOS-GRADE ANATOMICAL ALMOND EYES (Upper Lash Line + Crease + Iris + Catchlights!)
    // =========================================================================
    const eyes = el("g", { id: `${uid}-eyes` }, head);
    // Orbital brow-socket shadow
    el("path", { d: "M -8 -96 Q 6 -102 20 -95", fill: "none", stroke: cfg.skinShadow, "stroke-width": 2.6, "stroke-linecap": "round", opacity: "0.75" }, eyes);
    el("path", { d: "M 29 -94 Q 38 -99 46 -93", fill: "none", stroke: cfg.skinShadow, "stroke-width": 2.2, "stroke-linecap": "round", opacity: "0.75" }, eyes);

    // Almond sclera shapes (far more human & lifelike than simple circles!)
    el("path", { d: "M -6 -85 Q 6 -94 18 -85 Q 6 -78 -6 -85 Z", fill: "#faf8f4", stroke: cfg.stroke, "stroke-width": 1.6 }, eyes);
    el("path", { d: "M 30 -84 Q 38 -92 46 -84 Q 38 -78 30 -84 Z", fill: "#faf8f4", stroke: cfg.stroke, "stroke-width": 1.5 }, eyes);

    // Clip pupils strictly inside almond eye openings!
    const eyeClipId = `${uid}-eye-clip`;
    const clipNode = el("clipPath", { id: eyeClipId }, defs);
    el("path", { d: "M -6 -85 Q 6 -94 18 -85 Q 6 -78 -6 -85 Z" }, clipNode);
    el("path", { d: "M 30 -84 Q 38 -92 46 -84 Q 38 -78 30 -84 Z" }, clipNode);

    const pupils = el("g", { id: `${uid}-pupils`, "clip-path": `url(#${eyeClipId})` }, eyes);
    // Near eye colored iris + pupil + dual specular catchlights
    el("circle", { cx: 8.5, cy: -85, r: 5.5, fill: cfg.irisColor }, pupils);
    el("circle", { cx: 8.8, cy: -85, r: 3.0, fill: "#11161e" }, pupils);
    el("circle", { cx: 10.6, cy: -87.0, r: 1.6, fill: "#ffffff" }, pupils);
    el("circle", { cx: 6.8, cy: -83.4, r: 0.9, fill: cfg.rimKeyColor }, pupils);
    // Far eye colored iris + pupil + catchlight
    el("circle", { cx: 38.8, cy: -84, r: 4.6, fill: cfg.irisColor }, pupils);
    el("circle", { cx: 39.0, cy: -84, r: 2.5, fill: "#11161e" }, pupils);
    el("circle", { cx: 40.4, cy: -85.8, r: 1.3, fill: "#ffffff" }, pupils);

    // Bold upper eyelash contour lines (gives instant graphic-novel soul!)
    el("path", { d: "M -7 -85 Q 6 -95 19 -85", fill: "none", stroke: cfg.stroke, "stroke-width": isNewton ? 2.6 : 3.2, "stroke-linecap": "round" }, eyes);
    el("path", { d: "M 29 -84 Q 38 -93 47 -84", fill: "none", stroke: cfg.stroke, "stroke-width": isNewton ? 2.4 : 2.8, "stroke-linecap": "round" }, eyes);

    // Skin-Matched Painted Upper Eyelids (for crisp 12fps blinks!)
    const eyelids = el("g", { id: `${uid}-eyelids`, opacity: "0" }, eyes);
    el("path", { d: "M -7 -85 Q 6 -96 19 -85 Q 6 -77 -7 -85 Z", fill: cfg.skinMid, stroke: cfg.stroke, "stroke-width": 1.8 }, eyelids);
    el("path", { d: "M -7 -84 Q 6 -78 19 -84", fill: "none", stroke: cfg.stroke, "stroke-width": 2.8, "stroke-linecap": "round" }, eyelids);
    el("path", { d: "M 29 -84 Q 38 -94 47 -84 Q 38 -77 29 -84 Z", fill: cfg.skinMid, stroke: cfg.stroke, "stroke-width": 1.7 }, eyelids);
    el("path", { d: "M 29 -83 Q 38 -78 47 -83", fill: "none", stroke: cfg.stroke, "stroke-width": 2.5, "stroke-linecap": "round" }, eyelids);

    // Expressive Sculpted Brows (focused brooding arch for Newton; refined arch for Marie!)
    const brows = el("g", { id: `${uid}-brows` }, head);
    if (isNewton) {
      el("path", { d: "M -9 -101 Q 6 -107 21 -99", fill: "none", stroke: cfg.hairDark, "stroke-width": 4.4, "stroke-linecap": "round" }, brows);
      el("path", { d: "M 28 -98 Q 38 -105 48 -99", fill: "none", stroke: cfg.hairDark, "stroke-width": 3.8, "stroke-linecap": "round" }, brows);
    } else {
      el("path", { d: "M -8 -102 Q 6 -109 20 -101", fill: "none", stroke: cfg.hairDark, "stroke-width": 3.4, "stroke-linecap": "round" }, brows);
      el("path", { d: "M 28 -100 Q 38 -106 47 -99", fill: "none", stroke: cfg.hairDark, "stroke-width": 3.0, "stroke-linecap": "round" }, brows);
    }

    // Sculpted Front Hair Crown (Marie Victorian Pompadour vs Newton Parted Cascading Waves!)
    const hairFront = el("g", { id: `${uid}-hair-front` }, head);
    if (isNewton) {
      el("path", {
        d: "M -46 -72 C -54 -146 28 -170 54 -116 C 36 -134 10 -138 -12 -112 C -24 -94 -26 -50 -20 -18 C -36 -26 -46 -46 -46 -72 Z",
        fill: `url(#${uid}-hair-g)`, stroke: cfg.stroke, "stroke-width": sw, "stroke-linejoin": "round",
      }, hairFront);
      el("path", {
        d: "M -34 -128 Q 2 -152 38 -130 M -34 -94 Q -42 -58 -28 -26",
        fill: "none", stroke: cfg.hairLight, "stroke-width": 4.2, "stroke-linecap": "round", opacity: "0.78",
      }, hairFront);
    } else {
      // Marie Curie's sweeping wavy Victorian pompadour + delicate temple curls!
      el("path", {
        d: "M -46 -78 C -56 -152 34 -174 56 -116 C 32 -128 -2 -132 -24 -106 C -32 -90 -34 -72 -46 -78 Z",
        fill: `url(#${uid}-hair-g)`, stroke: cfg.stroke, "stroke-width": sw, "stroke-linejoin": "round",
      }, hairFront);
      el("path", {
        d: "M -34 -130 Q 4 -154 40 -130 M -40 -108 Q -12 -134 26 -126",
        fill: "none", stroke: cfg.hairLight, "stroke-width": 4.4, "stroke-linecap": "round", opacity: "0.80",
      }, hairFront);
      // Warm back rim on crown + delicate loose curl at temple
      el("path", {
        d: "M -44 -106 C -46 -138 -20 -156 10 -156",
        fill: "none", stroke: cfg.rimBackColor, "stroke-width": 2.8, "stroke-linecap": "round", opacity: "0.72",
      }, hairFront);
      el("path", {
        d: "M -28 -86 Q -34 -72 -24 -64",
        fill: "none", stroke: cfg.hairMid, "stroke-width": 2.6, "stroke-linecap": "round",
      }, hairFront);
    }

    // =========================================================================
    // FRONT 2-BONE IK ARM + SCULPTED HAND + WORLD-SPACE PROP SOCKET
    // =========================================================================
    const frontUpperArm = el("g", { id: `${uid}-arm-front-upper`, transform: "translate(-26, -182)" }, torso);
    el("path", {
      d: `M -18 -14 C -24 38 -20 88 -14 ${cfg.upperArmLen} A 14 14 0 0 0 14 ${cfg.upperArmLen} C 20 88 22 38 18 -14 A 18 18 0 0 0 -18 -14 Z`,
      fill: `url(#${uid}-coat-g)`, stroke: cfg.stroke, "stroke-width": sw,
    }, frontUpperArm);
    el("path", {
      d: `M -17 4 C -20 44 -18 82 -13 ${cfg.upperArmLen - 12}`,
      fill: "none", stroke: cfg.rimBackColor, "stroke-width": 2.6, "stroke-linecap": "round", opacity: "0.55",
    }, frontUpperArm);

    const frontForearm = el("g", { id: `${uid}-arm-front-lower`, transform: `translate(0, ${cfg.upperArmLen})` }, frontUpperArm);
    el("path", {
      d: `M -14 -6 C -16 38 -12 78 -10 ${cfg.forearmLen} A 10 10 0 0 0 10 ${cfg.forearmLen} C 12 78 16 38 14 -6 Z`,
      fill: `url(#${uid}-coat-g)`, stroke: cfg.stroke, "stroke-width": sw,
    }, frontForearm);
    // Period cuff (lace ruffle for Newton, crisp linen cuff for Marie!)
    el("rect", {
      x: -13, y: cfg.forearmLen - (isNewton ? 18 : 13), width: 26, height: isNewton ? 18 : 13,
      rx: 4, fill: cfg.collar, stroke: cfg.stroke, "stroke-width": 2.0,
    }, frontForearm);

    const frontHand = el("g", { id: `${uid}-hand-front`, transform: `translate(0, ${cfg.forearmLen})` }, frontForearm);
    el("path", {
      d: "M -10 0 C -14 16 -8 32 4 34 C 14 35 20 22 15 8 C 12 0 4 -3 -10 0 Z",
      fill: `url(#${uid}-skin-g)`, stroke: cfg.stroke, "stroke-width": sw * 0.85,
    }, frontHand);
    const propSocket = el("g", { id: `${uid}-prop-socket`, transform: "translate(6, 18)" }, frontHand);

    function update(t, pose) {
      const C2D = global.OnurononCinema2D;
      const p = pose || {};
      const qt = C2D ? C2D.steppedTime(t, p.fps || 12) : t;
      const breath = C2D ? C2D.asymmetricBreath(qt, p.breathsPerMin || 15, p.breathPhase || 0) : 0.5 + 0.5 * Math.sin(t * 1.5);

      const lean = (p.torsoLean || 0) + (breath - 0.5) * 1.1;
      torso.setAttribute("transform", `translate(0, ${(-breath * 4.2).toFixed(2)}) rotate(${lean.toFixed(2)}) scale(1, ${(1 + breath * 0.012).toFixed(4)})`);

      const hRot = (p.headRot || 0) - breath * 1.2;
      const hx = customHeadAnchor ? customHeadAnchor.x : 0;
      const hy = customHeadAnchor ? customHeadAnchor.y : -210;
      head.setAttribute("transform", `translate(${hx}, ${hy}) rotate(${hRot.toFixed(2)})`);

      const hairSway = -hRot * 0.45 + Math.sin(qt * 2.9) * (isNewton ? 2.2 : 1.3);
      hairBack.setAttribute("transform", `translate(-36, -96) rotate(${hairSway.toFixed(2)})`);

      if (p.rimIntensity !== undefined) {
        const ri = Math.max(0, Math.min(1, p.rimIntensity));
        torsoFrontRim.setAttribute("opacity", (0.28 + ri * 0.65).toFixed(2));
        faceFrontRim.setAttribute("opacity", (0.25 + ri * 0.68).toFixed(2));
      }

      if (C2D) {
        const blink = C2D.evaluateBlink(t, p.blinkTimes || [1.3, 4.4, 7.8, 11.2]);
        eyelids.setAttribute("opacity", blink.toFixed(3));
        if (customBlinkGroup) customBlinkGroup.setAttribute("opacity", blink.toFixed(3));
        if (p.gazeKeyframes) {
          const g = C2D.evaluateEyeSaccade(t, p.gazeKeyframes);
          pupils.setAttribute("transform", `translate(${g.x.toFixed(2)}, ${g.y.toFixed(2)})`);
        }
        if (p.viseme && C2D.VISEME_SVG_PATHS[p.viseme]) {
          mouth.setAttribute("d", C2D.VISEME_SVG_PATHS[p.viseme]);
        }
      }

      if (p.handTarget && C2D && C2D.solve2BoneIK) {
        const ik = C2D.solve2BoneIK(
          0, 0, p.handTarget.x, p.handTarget.y,
          cfg.upperArmLen, cfg.forearmLen,
          p.elbowBendDir !== undefined ? p.elbowBendDir : 1,
          { restUpperDeg: 90, restLowerDeg: 90, upperRange: [-45, 165], maxFlexDeg: 138 }
        );
        const shX = customShoulder ? customShoulder.x : -26;
        const shY = customShoulder ? customShoulder.y : -182;
        frontUpperArm.setAttribute("transform", `translate(${shX}, ${shY}) rotate(${ik.localUpperRot.toFixed(2)})`);
        frontForearm.setAttribute("transform", `translate(0, ${cfg.upperArmLen}) rotate(${ik.localLowerRot.toFixed(2)})`);
        const wRot = p.wristRot !== undefined ? p.wristRot : 0;
        frontHand.setAttribute("transform", `translate(0, ${cfg.forearmLen}) rotate(${wRot.toFixed(2)})`);

        if (p.propWorldDeg !== undefined) {
          const netHandWorldDeg = lean + ik.localUpperRot + ik.localLowerRot + wRot;
          const localPropRot = p.propWorldDeg - netHandWorldDeg;
          const px = customPropAnchor ? customPropAnchor.x : 6;
          const py = customPropAnchor ? customPropAnchor.y : 18;
          propSocket.setAttribute("transform", `translate(${px.toFixed(1)}, ${py.toFixed(1)}) rotate(${localPropRot.toFixed(2)})`);
        }
      }

      if (p.backHandTarget && C2D && C2D.solve2BoneIK) {
        const ik2 = C2D.solve2BoneIK(
          0, 0, p.backHandTarget.x, p.backHandTarget.y,
          cfg.upperArmLen, cfg.forearmLen,
          p.elbowBendDir !== undefined ? p.elbowBendDir : 1,
          { restUpperDeg: 90, restLowerDeg: 90, upperRange: [-45, 165], maxFlexDeg: 138 }
        );
        backUpperArm.setAttribute("transform", `translate(22, -184) rotate(${ik2.localUpperRot.toFixed(2)})`);
        backForearm.setAttribute("transform", `translate(0, ${cfg.upperArmLen}) rotate(${ik2.localLowerRot.toFixed(2)})`);
      }
    }

    let customBlinkGroup = null;
    let customShoulder = null;
    let customHeadAnchor = null;
    let customPropAnchor = null;

    function setCustomBlinkGroup(g) { customBlinkGroup = g; }
    function setCustomShoulder(x, y) { customShoulder = { x, y }; }
    function setCustomHeadAnchor(x, y) { customHeadAnchor = { x, y }; }
    function setCustomPropAnchor(x, y) { customPropAnchor = { x, y }; }

    return {
      root, torso, head, hairBack, hairFront, eyes, pupils, eyelids, brows, mouth,
      frontUpperArm, frontForearm, frontHand, propSocket,
      backUpperArm, backForearm, backHand, cloakBack, torsoFrontRim, faceFrontRim,
      cfg, setCustomBlinkGroup, setCustomShoulder, setCustomHeadAnchor, setCustomPropAnchor,
      update,
    };
  }

  /**
   * Mount a `vtracer`-vectorized graphic-novel SVG part (`{ w, h, innerSvg }`)
   * into any SVG bone `<g>` with normalized anchor pivot & target scale.
   */
  function mountVectorPart(parentGroup, partData, opts) {
    if (!partData || !partData.innerSvg) {
      throw new Error("OnurononVector2D.mountVectorPart: missing partData.innerSvg");
    }
    const o = Object.assign({
      targetWidth: 160,
      anchorX: 0.5, // normalized 0..1 pivot inside partData.w
      anchorY: 0.85,
      offsetX: 0,
      offsetY: 0,
      rotDeg: 0,
      flipX: false,
      clearParent: false,
    }, opts || {});

    if (o.clearParent) {
      while (parentGroup.firstChild) parentGroup.removeChild(parentGroup.firstChild);
    }

    const s = o.targetWidth / partData.w;
    const sx = o.flipX ? -s : s;
    const tx = -partData.w * o.anchorX;
    const ty = -partData.h * o.anchorY;

    const holder = el("g", {
      class: "v2d-vector-part",
      transform: `translate(${o.offsetX}, ${o.offsetY}) rotate(${o.rotDeg}) scale(${sx.toFixed(4)}, ${s.toFixed(4)}) translate(${tx.toFixed(2)}, ${ty.toFixed(2)})`,
    }, parentGroup);

    // Inject true multi-path SVG elements inside the holder group
    const inner = el("g", { class: "v2d-vector-paths" }, holder);
    inner.innerHTML = partData.innerSvg;
    return holder;
  }

  /**
   * Loomis / Vitruvian Master Human Proportion Canon (v4.0).
   * EVERY limb, torso width, neck height, and hand length is derived mathematically
   * from ONE master unit `H` (cranial skull height) so bobbleheads and tiny hands
   * become structurally impossible!
   */
  const ANATOMY_CANON = {
    realistic_male: {
      neckH: 0.26,
      shoulderWidth34: 2.02,
      torsoH: 2.15,
      headAnchorY: 1.98,
      shoulderX: -0.68,
      shoulderY: -1.56,
      upperArmLen: 1.38,
      upperArmHalfW: 0.24,
      forearmLen: 1.18,
      forearmHalfW: 0.175,
      handLen: 0.78, // Matches real human face height (chin to hairline)
    },
    realistic_female: {
      neckH: 0.30,
      shoulderWidth34: 1.68,
      torsoH: 2.06,
      headAnchorY: 1.94,
      shoulderX: -0.54,
      shoulderY: -1.52,
      upperArmLen: 1.32,
      upperArmHalfW: 0.20,
      forearmLen: 1.12,
      forearmHalfW: 0.145,
      handLen: 0.74,
    },
  };

  function computeAnatomyMetrics(H, archetype) {
    const c = ANATOMY_CANON[archetype] || ANATOMY_CANON.realistic_male;
    const m = {
      H,
      archetype: archetype || "realistic_male",
      neckH: H * c.neckH,
      shoulderWidth34: H * c.shoulderWidth34,
      torsoH: H * c.torsoH,
      headAnchorY: -H * c.headAnchorY,
      shoulder: { x: H * c.shoulderX, y: H * c.shoulderY },
      upperArmLen: H * c.upperArmLen,
      upperArmHalfW: H * c.upperArmHalfW,
      forearmLen: H * c.forearmLen,
      forearmHalfW: H * c.forearmHalfW,
      handLen: H * c.handLen,
    };
    return m;
  }

  /** Runtime anatomical sanity guard — verifies ratios against human Loomis bounds. */
  function auditProportions(m) {
    const issues = [];
    const sRatio = m.shoulderWidth34 / m.H;
    const uaRatio = m.upperArmLen / m.H;
    const faRatio = m.forearmLen / m.H;
    const hRatio = m.handLen / m.H;
    if (sRatio < 1.45 || sRatio > 2.40) issues.push(`shoulderWidth/H=${sRatio.toFixed(2)} out of [1.45, 2.40]`);
    if (uaRatio < 1.15 || uaRatio > 1.65) issues.push(`upperArm/H=${uaRatio.toFixed(2)} out of [1.15, 1.65]`);
    if (faRatio < 0.98 || faRatio > 1.45) issues.push(`forearm/H=${faRatio.toFixed(2)} out of [0.98, 1.45]`);
    if (hRatio < 0.65 || hRatio > 0.92) issues.push(`handLen/H=${hRatio.toFixed(2)} out of [0.65, 0.92]`);
    if (issues.length && typeof console !== "undefined") {
      console.error("[OnurononVector2D] ANATOMICAL PROPORTION VIOLATION:", issues.join("; "));
    }
    return { ok: issues.length === 0, issues };
  }

  /**
   * Replace a character rig's procedural head with a real `vtracer`-vectorized
   * graphic-novel historical portrait head. Supports cranial-box calibration
   * (`headHeight` + `skullHeightFrac`) so the actual skull ALWAYS matches `1.0 * H`!
   */
  function attachVectorPortraitHead(rig, partData, opts) {
    const o = Object.assign({
      targetWidth: 168,
      headHeight: null,       // If set (Loomis H), overrides targetWidth via skullHeightFrac!
      skullHeightFrac: 0.76,  // Fraction of portrait SVG height occupied by chin-to-crown skull
      anchorX: 0.52,
      anchorY: 0.90,
      offsetX: 2,
      offsetY: 6,
      rotDeg: 0,
      blinkEyes: [],
    }, opts || {});

    if (o.headHeight) {
      const targetH = o.headHeight / o.skullHeightFrac;
      o.targetWidth = targetH * (partData.w / partData.h);
    }

    const holder = mountVectorPart(rig.head, partData, Object.assign({}, o, { clearParent: true }));

    // Add optional 12fps skin-toned vector blinking eyelids directly in portrait coordinate space
    if (o.blinkEyes && o.blinkEyes.length > 0) {
      const blinkG = el("g", { class: "v2d-portrait-blink", opacity: 0 }, holder);
      o.blinkEyes.forEach((eye) => {
        const ex = eye.cx * partData.w;
        const ey = eye.cy * partData.h;
        const rx = eye.rx * partData.w;
        const ry = eye.ry * partData.h;
        const eg = el("g", { transform: `translate(${ex.toFixed(1)}, ${ey.toFixed(1)}) rotate(${eye.rot || 0})` }, blinkG);
        el("ellipse", { cx: 0, cy: 0, rx: rx.toFixed(1), ry: ry.toFixed(1), fill: eye.lidColor || "#d49f79" }, eg);
        el("path", {
          d: `M ${(-rx * 0.92).toFixed(1)},${(ry * 0.12).toFixed(1)} Q 0,${(ry * 0.65).toFixed(1)} ${(rx * 0.92).toFixed(1)},${(ry * 0.08).toFixed(1)}`,
          fill: "none",
          stroke: "#1c1310",
          "stroke-width": Math.max(3, partData.w * 0.009).toFixed(1),
          "stroke-linecap": "round",
        }, eg);
      });
      rig.setCustomBlinkGroup(blinkG);
    }
    return holder;
  }

  /**
   * Replace torso, upper arm, and/or forearm with `vtracer`-vectorized graphic-novel
   * body parts while retaining full 2-bone IK elbow kinematics & hierarchical bones.
   */
  function attachVectorBodyParts(rig, parts, opts) {
    const o = opts || {};
    if (parts.torso) {
      // Remove procedural torso primitives while keeping head, arms, cloak intact
      const keep = new Set([rig.head, rig.frontUpperArm, rig.backUpperArm]);
      Array.from(rig.torso.childNodes).forEach((ch) => {
        if (!keep.has(ch)) rig.torso.removeChild(ch);
      });
      const torsoGroup = el("g", { class: "v2d-vector-torso" });
      // Insert torso behind head & frontUpperArm, in front of backUpperArm
      rig.torso.insertBefore(torsoGroup, rig.head);
      mountVectorPart(torsoGroup, parts.torso, Object.assign({
        targetWidth: 210, anchorX: 0.50, anchorY: 0.96, offsetX: 0, offsetY: 16,
      }, o.torso || {}));
    }
    if (o.shoulder) {
      rig.setCustomShoulder(o.shoulder.x, o.shoulder.y);
    }
    if (parts.upperArm) {
      Array.from(rig.frontUpperArm.childNodes).forEach((ch) => {
        if (ch !== rig.frontForearm) rig.frontUpperArm.removeChild(ch);
      });
      const uaG = el("g", { class: "v2d-vector-upper-arm" });
      rig.frontUpperArm.insertBefore(uaG, rig.frontForearm);
      mountVectorPart(uaG, parts.upperArm, Object.assign({
        targetWidth: 148, anchorX: 0.14, anchorY: 0.50, offsetX: 0, offsetY: 0, rotDeg: 90,
      }, o.upperArm || {}));
    }
    if (parts.forearm) {
      Array.from(rig.frontForearm.childNodes).forEach((ch) => {
        if (ch !== rig.frontHand) rig.frontForearm.removeChild(ch);
      });
      // Hide procedural hand when vectorized forearm already includes the anatomical hand
      if (o.hideProceduralHand !== false) {
        Array.from(rig.frontHand.childNodes).forEach((ch) => {
          if (ch !== rig.propSocket) rig.frontHand.removeChild(ch);
        });
      }
      const faG = el("g", { class: "v2d-vector-forearm" });
      rig.frontForearm.insertBefore(faG, rig.frontHand);
      mountVectorPart(faG, parts.forearm, Object.assign({
        targetWidth: 185, anchorX: 0.12, anchorY: 0.52, offsetX: 0, offsetY: 0, rotDeg: 90,
      }, o.forearm || {}));
    }
  }

  /**
   * Build a Loomis-proportioned (`1.68 * H` wide!) graphic-novel cel-shaded
   * 1898 Victorian female torso (Marie Curie / Victorian scholar) with high
   * pleated collar, tailored bust/waist silhouette, cloth fold ink lines, and
   * dual-tone chiaroscuro rim lighting matching graphic-novel portrait heads!
   */
  function attachGraphicNovelVictorianTorso(rig, metrics, opts) {
    const m = metrics || computeAnatomyMetrics(112, "realistic_female");
    const H = m.H;
    const o = Object.assign({
      coatLight: "#374254",
      coatMid: "#222938",
      coatDark: "#131722",
      rimBack: "#f7be68",
      rimFront: "#66f2cd",
      collarLight: "#3b4658",
      buttonColor: "#d9ccb4",
      ink: "#131015",
    }, opts || {});

    rig.setCustomHeadAnchor(0.06 * H, m.headAnchorY);

    // Clear procedural cylinder torso while keeping bone children
    const keep = new Set([rig.head, rig.frontUpperArm, rig.backUpperArm]);
    Array.from(rig.torso.childNodes).forEach((ch) => {
      if (!keep.has(ch)) rig.torso.removeChild(ch);
    });
    const tG = el("g", { class: "v2d-gn-victorian-torso" });
    rig.torso.insertBefore(tG, rig.head);

    const wL = -0.82 * H; // back shoulder width
    const wR = 0.78 * H;  // front chest / far shoulder width (total ~1.60H–1.68H!)
    const shY = -1.68 * H;
    const colY = -1.96 * H;

    // Far (left) Victorian puffed shoulder & subtle back blouse contour
    el("path", {
      d: `M ${0.26 * H},${shY - 0.08 * H} C ${0.62 * H},${shY - 0.14 * H} ${wR + 0.10 * H},${shY + 0.18 * H} ${wR - 0.02 * H},${shY + 0.62 * H} L ${0.56 * H},${shY + 0.56 * H} Z`,
      fill: o.coatDark, stroke: o.ink, "stroke-width": 3.0, "stroke-linejoin": "round",
    }, tG);

    // Main tailored 3/4 Victorian blouse torso (realistic broad shoulders tapering naturally to waist!)
    el("path", {
      d: `M ${wL},${shY + 0.24 * H}
          C ${wL - 0.04 * H},${shY - 0.12 * H} ${-0.46 * H},${shY - 0.16 * H} ${-0.22 * H},${shY - 0.06 * H}
          L ${0.24 * H},${shY - 0.08 * H}
          C ${0.54 * H},${shY - 0.10 * H} ${wR},${shY + 0.12 * H} ${wR - 0.04 * H},${shY + 0.54 * H}
          C ${wR - 0.06 * H},${-0.78 * H} ${0.62 * H},${-0.36 * H} ${0.58 * H},18
          L ${-0.66 * H},18
          C ${-0.72 * H},${-0.46 * H} ${wL + 0.04 * H},${-0.96 * H} ${wL},${shY + 0.24 * H} Z`,
      fill: o.coatMid, stroke: o.ink, "stroke-width": 3.2, "stroke-linejoin": "round",
    }, tG);

    // Sunlit / emerald-lit front chest & collar chiaroscuro plane
    el("path", {
      d: `M ${0.06 * H},${shY - 0.04 * H}
          L ${0.32 * H},${shY - 0.04 * H}
          C ${0.60 * H},${shY + 0.10 * H} ${wR - 0.08 * H},${shY + 0.50 * H} ${wR - 0.10 * H},${-0.80 * H}
          C ${0.62 * H},${-0.40 * H} ${0.56 * H},14 ${0.22 * H},14
          C ${0.14 * H},${-0.55 * H} ${0.08 * H},${-1.10 * H} ${0.06 * H},${shY - 0.04 * H} Z`,
      fill: o.coatLight, opacity: "0.72",
    }, tG);

    // Deep back-side torso shadow plane
    el("path", {
      d: `M ${wL + 0.04 * H},${shY + 0.26 * H}
          C ${-0.52 * H},${-1.10 * H} ${-0.40 * H},${-0.55 * H} ${-0.34 * H},14
          L ${-0.64 * H},14
          C ${-0.70 * H},${-0.50 * H} ${wL + 0.06 * H},${-0.98 * H} ${wL + 0.04 * H},${shY + 0.26 * H} Z`,
      fill: o.coatDark, opacity: "0.86",
    }, tG);

    // Warm golden lamp back rim + cool emerald radium front rim
    el("path", {
      d: `M ${wL + 0.03 * H},${shY + 0.20 * H} C ${wL + 0.06 * H},${-0.96 * H} ${-0.70 * H},${-0.42 * H} ${-0.64 * H},12`,
      fill: "none", stroke: o.rimBack, "stroke-width": 3.4, "stroke-linecap": "round", opacity: "0.78",
    }, tG);
    el("path", {
      d: `M ${wR - 0.07 * H},${shY + 0.24 * H} C ${wR - 0.08 * H},${-0.84 * H} ${0.62 * H},${-0.38 * H} ${0.56 * H},12`,
      fill: "none", stroke: o.rimFront, "stroke-width": 3.6, "stroke-linecap": "round", opacity: "0.84",
    }, tG);

    // Victorian high standing collar & ruffled yoke pleats + delicate front button placket
    el("path", {
      d: `M ${-0.24 * H},${colY + 0.04 * H}
          Q ${0.06 * H},${colY - 0.04 * H} ${0.30 * H},${colY + 0.05 * H}
          L ${0.36 * H},${shY + 0.10 * H}
          Q ${0.08 * H},${shY + 0.24 * H} ${-0.28 * H},${shY + 0.08 * H} Z`,
      fill: o.collarLight, stroke: o.ink, "stroke-width": 2.8, "stroke-linejoin": "round",
    }, tG);
    // Collar top rim highlight & front placket line
    el("path", {
      d: `M ${-0.22 * H},${colY + 0.05 * H} Q ${0.06 * H},${colY - 0.02 * H} ${0.28 * H},${colY + 0.06 * H}`,
      fill: "none", stroke: "#8aa0b8", "stroke-width": 2.0, opacity: "0.65",
    }, tG);
    el("path", {
      d: `M ${0.18 * H},${shY + 0.16 * H} Q ${0.26 * H},${-0.90 * H} ${0.22 * H},14`,
      fill: "none", stroke: o.ink, "stroke-width": 2.6, "stroke-linecap": "round",
    }, tG);
    // Vertical blouse yoke pleats & realistic cloth folds
    el("path", {
      d: `M ${-0.06 * H},${shY + 0.18 * H} Q ${-0.02 * H},${-1.08 * H} ${0.02 * H},${-0.78 * H}
          M ${0.42 * H},${shY + 0.16 * H} Q ${0.46 * H},${-1.12 * H} ${0.40 * H},${-0.82 * H}
          M ${-0.34 * H},${-0.66 * H} Q ${-0.08 * H},${-0.56 * H} ${0.14 * H},${-0.68 * H}`,
      fill: "none", stroke: o.ink, "stroke-width": 2.0, "stroke-linecap": "round", opacity: "0.72",
    }, tG);
    // Tiny antique Victorian bodice buttons
    [0.24, 0.52, 0.80, 1.08].forEach((dy) => {
      el("circle", {
        cx: (0.21 * H).toFixed(1), cy: (shY + dy * H).toFixed(1), r: (0.026 * H).toFixed(1),
        fill: o.buttonColor, stroke: o.ink, "stroke-width": 1.6,
      }, tG);
    });

    // Subtle dark shaded shoulder armhole cue on near side
    el("path", {
      d: `M ${-0.64 * H},${shY + 0.02 * H} C ${-0.38 * H},${shY + 0.10 * H} ${-0.34 * H},${shY + 0.56 * H} ${-0.56 * H},${shY + 0.66 * H}`,
      fill: "none", stroke: o.ink, "stroke-width": 2.8, "stroke-linecap": "round", opacity: "0.72",
    }, tG);

    return tG;
  }

  /**
   * Mount a Loomis H-scaled graphic-novel RIGHT ARM + ANATOMICAL MULTI-FINGER
   * RIGHT HAND gripping a glowing Erlenmeyer laboratory flask (for Marie Curie /
   * chemists). Every width, length, and finger scales strictly from `metrics.H`
   * so the hand is a real `0.74 * H` multi-finger gripping hand (NEVER a mitten!).
   */
  function attachGraphicNovelRightFlaskArm(rig, metrics, opts) {
    const m = metrics || computeAnatomyMetrics(112, "realistic_female");
    const H = m.H;
    const o = Object.assign({
      coatLight: "#384457",
      coatMid: "#222938",
      coatDark: "#131722",
      cuffLight: "#dfe5ec",
      cuffShadow: "#9aa8ba",
      skinLight: "#f1ccb0",
      skinMid: "#d9a584",
      skinShadow: "#a67154",
      rimBack: "#f7be68",
      rimFront: "#6ef7d2",
      ink: "#141117",
    }, opts || {});

    rig.cfg.upperArmLen = m.upperArmLen;
    rig.cfg.forearmLen = m.forearmLen;
    rig.setCustomShoulder(m.shoulder.x, m.shoulder.y);

    const L1 = m.upperArmLen;
    const L2 = m.forearmLen;
    const w1 = m.upperArmHalfW;
    const w2 = m.forearmHalfW;

    // 1. Upper Arm — Victorian gently puffed shoulder cap tapering into fitted sleeve!
    Array.from(rig.frontUpperArm.childNodes).forEach((ch) => {
      if (ch !== rig.frontForearm) rig.frontUpperArm.removeChild(ch);
    });
    const uaG = el("g", { class: "v2d-gn-victorian-upper" });
    rig.frontUpperArm.insertBefore(uaG, rig.frontForearm);
    el("path", {
      d: `M ${-w1 * 1.28},${L1 * 0.08}
          C ${-w1 * 1.42},${-w1 * 1.15} ${-w1 * 0.45},${-w1 * 1.48} ${w1 * 0.25},${-w1 * 1.38}
          C ${w1 * 1.12},${-w1 * 1.22} ${w1 * 1.38},${-w1 * 0.20} ${w1 * 1.12},${L1 * 0.28}
          L ${w2 * 1.05},${L1}
          C ${w2 * 0.90},${L1 + w2 * 0.78} ${-w2 * 0.90},${L1 + w2 * 0.78} ${-w2 * 1.05},${L1} Z`,
      fill: o.coatMid, stroke: o.ink, "stroke-width": 3.0, "stroke-linejoin": "round",
    }, uaG);
    // Warm sunlit upper shoulder puff highlight & dark underside shade
    el("path", {
      d: `M ${-w1 * 1.10},${-w1 * 0.15} C ${-w1 * 0.85},${-w1 * 1.15} ${w1 * 0.45},${-w1 * 1.18} ${w1 * 0.92},${-w1 * 0.30} L ${w2 * 0.72},${L1 * 0.86} L ${0},${L1 * 0.82} Z`,
      fill: o.coatLight, opacity: "0.72",
    }, uaG);
    el("path", {
      d: `M ${-w1 * 1.20},${L1 * 0.12} L ${-w2 * 0.98},${L1 * 0.96} C ${-w2 * 0.40},${L1 + w2 * 0.45} ${w2 * 0.20},${L1 + w2 * 0.40} ${w2 * 0.25},${L1 * 0.88} L ${-w1 * 0.35},${L1 * 0.48} Z`,
      fill: o.coatDark, opacity: "0.84",
    }, uaG);
    // Puff gather folds & amber rim light along outer sleeve
    el("path", {
      d: `M ${-w1 * 0.75},${L1 * 0.28} Q ${0},${L1 * 0.36} ${w1 * 0.72},${L1 * 0.26}
          M ${-w1 * 0.58},${L1 * 0.62} Q ${0},${L1 * 0.68} ${w2 * 0.75},${L1 * 0.60}`,
      fill: "none", stroke: o.ink, "stroke-width": 2.0, "stroke-linecap": "round", opacity: "0.70",
    }, uaG);
    el("path", {
      d: `M ${-w1 * 1.18},${L1 * 0.06} L ${-w2 * 0.96},${L1 * 0.92}`,
      fill: "none", stroke: o.rimBack, "stroke-width": 2.8, "stroke-linecap": "round", opacity: "0.72",
    }, uaG);

    // 2. Forearm — fitted Victorian sleeve + lace-trimmed wrist cuff
    Array.from(rig.frontForearm.childNodes).forEach((ch) => {
      if (ch !== rig.frontHand) rig.frontForearm.removeChild(ch);
    });
    const faG = el("g", { class: "v2d-gn-victorian-forearm" });
    rig.frontForearm.insertBefore(faG, rig.frontHand);
    el("circle", { cx: 0, cy: 0, r: (w2 * 1.02).toFixed(1), fill: o.coatMid }, faG);
    el("path", {
      d: `M ${-w2 * 1.04},-2 L ${-w2 * 0.78},${L2 - 14} L ${w2 * 0.76},${L2 - 14} L ${w2 * 1.02},-2`,
      fill: o.coatMid, stroke: o.ink, "stroke-width": 2.9, "stroke-linejoin": "round",
    }, faG);
    el("path", {
      d: `M ${w2 * 0.18},4 L ${w2 * 0.94},2 L ${w2 * 0.70},${L2 - 16} L ${w2 * 0.10},${L2 - 16} Z`,
      fill: o.coatLight, opacity: "0.72",
    }, faG);
    el("path", {
      d: `M ${-w2 * 0.96},2 L ${-w2 * 0.24},6 L ${-w2 * 0.16},${L2 - 16} L ${-w2 * 0.74},${L2 - 16} Z`,
      fill: o.coatDark, opacity: "0.84",
    }, faG);
    // Cool emerald glow catching top edge of forearm near radium flask
    el("path", {
      d: `M ${w2 * 0.88},${L2 * 0.25} L ${w2 * 0.72},${L2 - 14}`,
      fill: "none", stroke: o.rimFront, "stroke-width": 2.8, "stroke-linecap": "round", opacity: "0.78",
    }, faG);
    // Fitted lace wrist cuff
    el("path", {
      d: `M ${-w2 * 0.84},${L2 - 14} L ${w2 * 0.82},${L2 - 14} L ${w2 * 0.86},${L2 + 3} Q ${0},${L2 + 7} ${-w2 * 0.86},${L2 + 3} Z`,
      fill: o.cuffLight, stroke: o.ink, "stroke-width": 2.3, "stroke-linejoin": "round",
    }, faG);

    // 3. Anatomically TRUE & H-PROPORTIONED MULTI-FINGER RIGHT HAND gripping the flask!
    // Hand unit scale: base drawing length = 82px -> scaled cleanly to `m.handLen` (`0.74 * H`)!
    Array.from(rig.frontHand.childNodes).forEach((ch) => {
      if (ch !== rig.propSocket) rig.frontHand.removeChild(ch);
    });
    const hs = m.handLen / 80.0;
    const handRoot = el("g", { class: "v2d-gn-right-flask-hand", transform: `scale(${hs.toFixed(4)})` });
    rig.frontHand.insertBefore(handRoot, rig.propSocket);

    // Back-side curled fingers (drawn BEHIND the glass flask in propSocket!)
    // Wrist & dorsal back of right hand (viewed from right/radial-dorsal side — ZERO backward palm!)
    el("path", {
      d: "M -11,0 L 11,0 C 15,15 16,32 10,44 L -10,42 C -15,28 -15,13 -11,0 Z",
      fill: o.skinMid, stroke: o.ink, "stroke-width": 2.5, "stroke-linejoin": "round",
    }, handRoot);
    // Emerald front-edge lighting across dorsal knuckles
    el("path", {
      d: "M 0,2 L 10,2 C 14,16 14,30 9,42 L 1,41 Z",
      fill: o.skinLight, opacity: "0.86",
    }, handRoot);
    // Four articulated fingers curled snugly around the narrow glass flask neck!
    const fingerSpecs = [
      { d: "M -10,28 C -13,39 -8,50 2,51 C 8,52 10,46 6,42 C 1,38 -3,38 -5,30 Z", fill: o.skinShadow },
      { d: "M -7,31 C -9,44 -2,55 9,55 C 15,55 17,49 13,44 C 8,40 2,41 0,33 Z", fill: o.skinMid },
      { d: "M -2,33 C 0,46 8,58 18,57 C 24,56 26,50 21,45 C 15,41 10,42 6,34 Z", fill: o.skinMid },
      { d: "M 3,32 C 7,44 15,56 24,54 C 29,52 30,46 25,42 C 19,38 14,39 10,33 Z", fill: o.skinLight },
    ];
    fingerSpecs.forEach((f) => {
      el("path", { d: f.d, fill: f.fill, stroke: o.ink, "stroke-width": 2.3, "stroke-linejoin": "round" }, handRoot);
    });

    // Near-side RIGHT THUMB gripping firmly on the camera-facing front side of the flask neck!
    // Drawn in an overlay group placed AFTER rig.propSocket so the glass flask sits INSIDE her grip!
    const thumbOverlay = el("g", { class: "v2d-gn-thumb-front", transform: `scale(${hs.toFixed(4)})` }, rig.frontHand);
    el("path", {
      d: "M 4,6 C 14,10 22,19 24,31 C 26,38 20,43 13,40 C 8,37 5,29 1,22 C -2,16 -2,9 4,6 Z",
      fill: o.skinLight, stroke: o.ink, "stroke-width": 2.4, "stroke-linejoin": "round",
    }, thumbOverlay);
    el("path", {
      d: "M 17,31 C 21,30 23,34 21,37 C 18,39 15,36 15,34 Z",
      fill: "#f9e3d2", stroke: o.skinShadow, "stroke-width": 1.3,
    }, thumbOverlay);
    el("path", {
      d: "M 11,22 Q 15,24 18,21",
      fill: "none", stroke: o.ink, "stroke-width": 1.5, "stroke-linecap": "round", opacity: "0.62",
    }, thumbOverlay);

    // Mount propSocket neatly inside her right grip center
    rig.setCustomPropAnchor(12 * hs, 36 * hs);
    rig.propSocket.setAttribute("transform", `translate(${(12 * hs).toFixed(1)}, ${(36 * hs).toFixed(1)})`);
    return { uaG, faG, handRoot, thumbOverlay, handScale: hs };
  }

  /**
   * Mount a Loomis H-scaled, anatomically verified graphic-novel-inked RIGHT ARM +
   * RIGHT HAND cradling an antique open brass pocket compass (Newton / scholars).
   * Scales shoulder width, arm lengths, and hand size (`0.78 * H`) automatically from
   * `metrics.H` so hand-to-shoulder & hand-to-head proportions are ALWAYS realistic!
   */
  function attachGraphicNovelRightCompassArm(rig, metrics, opts) {
    const m = (metrics && metrics.H) ? metrics : computeAnatomyMetrics(112, "realistic_male");
    const H = m.H;
    const o = Object.assign({
      shoulder: m.shoulder,
      coatLight: "#4c3f35",
      coatMid: "#382e27",
      coatDark: "#221b17",
      cuffLight: "#f0e6d4",
      cuffShadow: "#bfb19a",
      skinLight: "#f2ba78",
      skinMid: "#dc9756",
      skinShadow: "#a96636",
      ink: "#16110e",
      upperLen: m.upperArmLen,
      forearmLen: m.forearmLen,
    }, opts || {});

    rig.cfg.upperArmLen = o.upperLen;
    rig.cfg.forearmLen = o.forearmLen;
    rig.setCustomShoulder(o.shoulder.x, o.shoulder.y);

    const L1 = o.upperLen;
    const L2 = o.forearmLen;
    const w1 = m.upperArmHalfW;
    const w2 = m.forearmHalfW;

    // 1. Replace upper arm with sleek, flush-seated graphic-novel coat sleeve (NO hunchback bulge!)
    Array.from(rig.frontUpperArm.childNodes).forEach((ch) => {
      if (ch !== rig.frontForearm) rig.frontUpperArm.removeChild(ch);
    });
    const uaG = el("g", { class: "v2d-gn-upper-arm" });
    rig.frontUpperArm.insertBefore(uaG, rig.frontForearm);
    // Cleanly tapered sleeve whose shoulder cap fits flush INSIDE the waistcoat armhole
    el("path", {
      d: `M ${-w1 * 0.96},4 C ${-w1 * 1.02},${-w1 * 0.88} ${-w1 * 0.42},${-w1 * 1.12} ${w1 * 0.14},${-w1 * 1.06} C ${w1 * 0.78},${-w1 * 0.96} ${w1 * 1.02},${-w1 * 0.44} ${w1 * 0.94},10 L ${w2 * 0.98},${L1} C ${w2 * 0.86},${L1 + w2 * 0.72} ${-w2 * 0.86},${L1 + w2 * 0.72} ${-w2 * 0.98},${L1} Z`,
      fill: o.coatMid, stroke: o.ink, "stroke-width": 2.9, "stroke-linejoin": "round",
    }, uaG);
    el("path", {
      d: `M ${-w1 * 0.76},-6 C ${-w1 * 0.56},${-w1 * 0.88} ${w1 * 0.18},${-w1 * 0.92} ${w1 * 0.66},${-w1 * 0.52} L ${w2 * 0.70},${L1 - 12} L ${w2 * 0.08},${L1 - 14} L ${-w1 * 0.34},6 Z`,
      fill: o.coatLight, opacity: "0.78",
    }, uaG);
    el("path", {
      d: `M ${-w1 * 0.88},8 L ${-w2 * 0.92},${L1 - 2} C ${-w2 * 0.62},${L1 + w2 * 0.42} ${w2 * 0.20},${L1 + w2 * 0.42} ${w2 * 0.38},${L1 - 6} L ${-w1 * 0.22},${L1 * 0.55} L ${-w1 * 0.52},14 Z`,
      fill: o.coatDark, opacity: "0.86",
    }, uaG);
    el("path", {
      d: `M ${-w1 * 0.54},${L1 * 0.34} Q ${0},${L1 * 0.44} ${w1 * 0.48},${L1 * 0.40} M ${-w1 * 0.48},${L1 * 0.68} Q ${0},${L1 * 0.74} ${w2 * 0.54},${L1 * 0.66}`,
      fill: "none", stroke: o.ink, "stroke-width": 2.1, "stroke-linecap": "round", opacity: "0.74",
    }, uaG);

    // 2. Replace forearm with H-scaled graphic-novel coat sleeve + turned cuff + pleated linen cuff
    Array.from(rig.frontForearm.childNodes).forEach((ch) => {
      if (ch !== rig.frontHand) rig.frontForearm.removeChild(ch);
    });
    const faG = el("g", { class: "v2d-gn-forearm" });
    rig.frontForearm.insertBefore(faG, rig.frontHand);
    el("circle", { cx: 0, cy: 0, r: (w2 * 0.96).toFixed(1), fill: o.coatMid }, faG);
    el("path", {
      d: `M ${-w2 * 0.98},-2 L ${-w2 * 0.88},${L2 - 22} L ${w2 * 0.84},${L2 - 22} L ${w2 * 0.96},-2`,
      fill: o.coatMid, stroke: o.ink, "stroke-width": 2.8, "stroke-linejoin": "round",
    }, faG);
    el("path", {
      d: `M ${w2 * 0.20},4 L ${w2 * 0.84},2 L ${w2 * 0.74},${L2 - 24} L ${w2 * 0.10},${L2 - 24} Z`,
      fill: o.coatLight, opacity: "0.75",
    }, faG);
    el("path", {
      d: `M ${-w2 * 0.92},2 L ${-w2 * 0.30},6 L ${-w2 * 0.26},${L2 - 24} L ${-w2 * 0.82},${L2 - 24} Z`,
      fill: o.coatDark, opacity: "0.84",
    }, faG);
    el("path", {
      d: `M ${-w2 * 0.64},18 Q ${0},24 ${w2 * 0.64},15 M ${-w2 * 0.58},${L2 * 0.48} Q ${0},${L2 * 0.54} ${w2 * 0.58},${L2 * 0.46}`,
      fill: "none", stroke: o.ink, "stroke-width": 2.0, "stroke-linecap": "round", opacity: "0.70",
    }, faG);
    // Turned-back dark coat cuff slightly flaring over wrist
    el("path", {
      d: `M ${-w2 * 1.04},${L2 - 26} L ${w2 * 1.00},${L2 - 26} L ${w2 * 0.98},${L2 - 8} L ${-w2 * 1.02},${L2 - 8} Z`,
      fill: o.coatDark, stroke: o.ink, "stroke-width": 2.7, "stroke-linejoin": "round",
    }, faG);
    el("path", {
      d: `M ${w2 * 0.14},${L2 - 24} L ${w2 * 0.88},${L2 - 24} L ${w2 * 0.86},${L2 - 10} L ${w2 * 0.14},${L2 - 10} Z`,
      fill: o.coatMid, opacity: "0.85",
    }, faG);
    // Pleated white linen cuff sits cleanly OVER the wrist entrance (rendered ON TOP of hand wrist!)
    const cuffOverlay = el("g", { class: "v2d-gn-cuff-overlay" }, rig.frontForearm);
    el("path", {
      d: `M ${-w2 * 0.92},${L2 - 9} L ${-w2 * 1.02},${L2 + 7} Q ${-w2 * 0.48},${L2 + 11} ${-w2 * 0.10},${L2 + 5} Q ${w2 * 0.30},${L2 + 11} ${w2 * 0.74},${L2 + 5} L ${w2 * 0.98},${L2 + 7} L ${w2 * 0.90},${L2 - 9} Z`,
      fill: o.cuffLight, stroke: o.ink, "stroke-width": 2.3, "stroke-linejoin": "round",
    }, cuffOverlay);
    el("path", {
      d: `M ${-w2 * 0.92},${L2 - 9} L ${-w2 * 0.98},${L2 + 6} Q ${-w2 * 0.54},${L2 + 9} ${-w2 * 0.24},${L2 + 4} L ${-w2 * 0.24},${L2 - 9} Z`,
      fill: o.cuffShadow, opacity: "0.82",
    }, cuffOverlay);

    // 3. H-PROPORTIONED Anatomically TRUE RIGHT HAND cradling an open antique brass pocket compass!
    // Base hand drawing length = 68px -> scaled strictly to `m.handLen` (`0.78 * H`)!
    Array.from(rig.frontHand.childNodes).forEach((ch) => {
      if (ch !== rig.propSocket) rig.frontHand.removeChild(ch);
    });
    const hs = m.handLen / 68.0;
    const handG = el("g", { class: "v2d-gn-right-hand-compass", transform: `scale(${hs.toFixed(4)})` });
    rig.frontHand.insertBefore(handG, rig.propSocket);

    // Tapered wrist tucked cleanly INSIDE the white linen shirt cuff (starts at y = -4!)
    el("path", {
      d: "M -9,-4 L 9,-4 C 14,12 13,30 6,42 L -11,40 C -16,28 -14,10 -9,-4 Z",
      fill: o.skinMid, stroke: o.ink, "stroke-width": 2.3, "stroke-linejoin": "round",
    }, handG);
    el("path", {
      d: "M -9,-4 C -13,12 -14,28 -10,39 L -2,39 C -5,26 -5,10 -3,-3 Z",
      fill: o.skinShadow, opacity: "0.78",
    }, handG);

    el("path", {
      d: "M -11,26 C -16,38 -12,54 -2,58 C 4,60 9,56 8,50 C 6,44 -2,45 -5,36 Z",
      fill: o.skinShadow, stroke: o.ink, "stroke-width": 2.2, "stroke-linejoin": "round",
    }, handG);
    el("path", {
      d: "M -8,32 C -12,48 -4,66 10,66 C 17,66 20,59 16,53 C 12,48 4,50 1,38 Z",
      fill: o.skinMid, stroke: o.ink, "stroke-width": 2.3, "stroke-linejoin": "round",
    }, handG);
    el("path", {
      d: "M -2,38 C 0,54 11,72 24,68 C 30,66 32,59 27,54 C 21,50 14,52 9,40 Z",
      fill: o.skinLight, stroke: o.ink, "stroke-width": 2.3, "stroke-linejoin": "round",
    }, handG);
    el("path", {
      d: "M 8,54 Q 16,60 24,58",
      fill: "none", stroke: o.skinShadow, "stroke-width": 1.9, "stroke-linecap": "round",
    }, handG);

    const compassG = el("g", { class: "v2d-compass-prop", transform: "translate(16, 40) rotate(-18)" }, handG);
    el("ellipse", {
      cx: 18, cy: 14, rx: 14, ry: 21, transform: "rotate(-22 18 14)",
      fill: "#8f652c", stroke: o.ink, "stroke-width": 2.4,
    }, compassG);
    el("ellipse", {
      cx: 16, cy: 14, rx: 10.5, ry: 17, transform: "rotate(-22 16 14)",
      fill: "#cfa358", stroke: "#5c3e16", "stroke-width": 1.5,
    }, compassG);
    el("ellipse", { cx: -5, cy: 1, rx: 17, ry: 22, fill: "#7d5622", stroke: o.ink, "stroke-width": 2.4 }, compassG);
    el("ellipse", { cx: 0, cy: 0, rx: 16.5, ry: 21.5, fill: "#d9ab5b", stroke: o.ink, "stroke-width": 2.3 }, compassG);
    el("ellipse", { cx: 1, cy: 0, rx: 12.2, ry: 16.5, fill: "#f4ebd3", stroke: "#523716", "stroke-width": 1.5 }, compassG);
    el("path", { d: "M 1,-13 L 1,13 M -9,0 L 11,0", stroke: "#7c6747", "stroke-width": 1.2, opacity: "0.75" }, compassG);
    el("polygon", { points: "1,-11 4,0 1,11 -2,0", fill: "#28394f" }, compassG);
    el("polygon", { points: "1,-11 4,0 1,0 -2,0", fill: "#c63d2d" }, compassG);
    el("circle", { cx: 1, cy: 0, r: 2.2, fill: "#d9ab5b", stroke: o.ink, "stroke-width": 1.1 }, compassG);
    el("circle", { cx: -3, cy: -24, r: 4.5, fill: "none", stroke: "#d9ab5b", "stroke-width": 2.2 }, compassG);

    el("path", {
      d: "M 4,4 C 14,8 22,18 24,30 C 26,38 20,44 13,42 C 7,40 4,32 0,25 C -4,19 -4,10 4,4 Z",
      fill: o.skinLight, stroke: o.ink, "stroke-width": 2.4, "stroke-linejoin": "round",
    }, handG);
    el("path", {
      d: "M 2,16 C 5,25 10,36 16,39 C 11,42 5,36 0,27 C -3,21 -3,14 2,16 Z",
      fill: o.skinMid, opacity: "0.85",
    }, handG);
    el("path", {
      d: "M 17,32 C 21,31 23,35 21,39 C 18,41 15,38 15,35 Z",
      fill: "#fbe1bc", stroke: o.skinShadow, "stroke-width": 1.2,
    }, handG);
    el("path", {
      d: "M 11,22 Q 15,24 18,22",
      fill: "none", stroke: o.ink, "stroke-width": 1.5, "stroke-linecap": "round", opacity: "0.65",
    }, handG);

    rig.propSocket.setAttribute("transform", `translate(${(16 * hs).toFixed(1)}, ${(40 * hs).toFixed(1)})`);
    return { uaG, faG, handG, compassG, handScale: hs };
  }

  /** Convenience helper: `V2D.buildHistoricalCharacter(svg, "isaac_newton", { x, y, scale })` */
  function buildHistoricalCharacter(parentSvg, presetName, opts) {
    return buildVectorCharacter(parentSvg, Object.assign({ preset: presetName }, opts || {}));
  }

  global.OnurononVector2D = {
    CHARACTER_PRESETS,
    ANATOMY_CANON,
    computeAnatomyMetrics,
    auditProportions,
    buildVectorCharacter,
    buildHistoricalCharacter,
    mountVectorPart,
    attachVectorPortraitHead,
    attachVectorBodyParts,
    attachGraphicNovelVictorianTorso,
    attachGraphicNovelRightFlaskArm,
    attachGraphicNovelRightCompassArm,
  };
})(window);
