/**
 * ============================================================================
 * Onuronon Seamless Articulated 5-Finger Skeletal Hand Rig (v7.0 — Global)
 * ============================================================================
 * Permanently eliminates "cut / segmented wooden puppet finger joints"!
 * Uses the authentic broadcast 2-pass continuous-skin silhouette technique:
 *   - Every articulated digit (`thumb`, `index`, `middle`, `ring`, `pinky`) is
 *     rigged with real hierarchical MCP -> PIP -> DIP phalanx `<g>` bones,
 *   - Drawn in TWO synchronized passes (`inkPass` outer contour behind +
 *     `fillPass` unstroked continuous skin + rounded knuckle circles on top!),
 *     so EVERY joint bends smoothly with ZERO horizontal black cut lines across
 *     knuckles or wrist, plus delicate organic crease ticks and fingernails!
 *
 * Works globally for ANY character, skin tone, scale `H`, and left/right hand!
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

  function lerp(a, b, t) {
    return a + (b - a) * t;
  }

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  const POSE_ANGLES = {
    open_explain: {
      thumbBase: -24, thumbMid: -10,
      indexMCP: -10, indexPIP: -12, indexDIP: -6,
      middleMCP: -4, middlePIP: -10, middleDIP: -6,
      ringMCP: 5, ringPIP: -14, ringDIP: -8,
      pinkyMCP: 14, pinkyPIP: -18, pinkyDIP: -10,
      propOffset: { x: 16, y: 46 },
    },
    relaxed_walk: {
      thumbBase: -14, thumbMid: -14,
      indexMCP: -18, indexPIP: -22, indexDIP: -12,
      middleMCP: -22, middlePIP: -26, middleDIP: -14,
      ringMCP: -26, ringPIP: -30, ringDIP: -16,
      pinkyMCP: -30, pinkyPIP: -34, pinkyDIP: -18,
      propOffset: { x: 14, y: 42 },
    },
    point_board: {
      thumbBase: -34, thumbMid: -28,
      indexMCP: -5, indexPIP: -4, indexDIP: -2,
      middleMCP: -74, middlePIP: -72, middleDIP: -38,
      ringMCP: -80, ringPIP: -76, ringDIP: -40,
      pinkyMCP: -84, pinkyPIP: -78, pinkyDIP: -42,
      propOffset: { x: 18, y: 92 },
    },
    quill_write: {
      thumbBase: -38, thumbMid: -22,
      indexMCP: -32, indexPIP: -42, indexDIP: -20,
      middleMCP: -48, middlePIP: -56, middleDIP: -28,
      ringMCP: -74, ringPIP: -74, ringDIP: -40,
      pinkyMCP: -80, pinkyPIP: -78, pinkyDIP: -42,
      propOffset: { x: 20, y: 58 },
      builtinProp: "quill",
    },
    flask_grip: {
      thumbBase: -42, thumbMid: -22,
      indexMCP: -40, indexPIP: -52, indexDIP: -30,
      middleMCP: -44, middlePIP: -56, middleDIP: -32,
      ringMCP: -48, ringPIP: -60, ringDIP: -34,
      pinkyMCP: -52, pinkyPIP: -62, pinkyDIP: -36,
      propOffset: { x: 18, y: 50 },
    },
    compass_cradle: {
      thumbBase: -36, thumbMid: -16,
      indexMCP: -28, indexPIP: -42, indexDIP: -26,
      middleMCP: -32, middlePIP: -46, middleDIP: -28,
      ringMCP: -38, ringPIP: -50, ringDIP: -30,
      pinkyMCP: -44, pinkyPIP: -54, pinkyDIP: -32,
      propOffset: { x: 22, y: 52 },
      builtinProp: "compass",
    },
    book_hold: {
      thumbBase: -30, thumbMid: -14,
      indexMCP: -20, indexPIP: -30, indexDIP: -18,
      middleMCP: -22, middlePIP: -32, middleDIP: -20,
      ringMCP: -26, ringPIP: -36, ringDIP: -22,
      pinkyMCP: -30, pinkyPIP: -40, pinkyDIP: -24,
      propOffset: { x: 20, y: 40 },
      builtinProp: "book",
    },
    desk_rest: {
      thumbBase: -16, thumbMid: -10,
      indexMCP: -10, indexPIP: -18, indexDIP: -10,
      middleMCP: -12, middlePIP: -20, middleDIP: -10,
      ringMCP: -14, ringPIP: -22, ringDIP: -12,
      pinkyMCP: -16, pinkyPIP: -24, pinkyDIP: -12,
      propOffset: { x: 14, y: 48 },
    },
    fist_resolve: {
      thumbBase: -48, thumbMid: -44,
      indexMCP: -82, indexPIP: -84, indexDIP: -48,
      middleMCP: -84, middlePIP: -86, middleDIP: -50,
      ringMCP: -86, ringPIP: -86, ringDIP: -50,
      pinkyMCP: -88, pinkyPIP: -88, pinkyDIP: -52,
      propOffset: { x: 12, y: 42 },
    },
  };

  const HAND_POSES = Object.keys(POSE_ANGLES);

  /**
   * Build ONE seamless 3-phalanx finger using 2-pass continuous skin rendering:
   *  - `inkParent` receives the bold outer silhouette stroke (`stroke-width: 4.4`)
   *  - `fillParent` receives the smooth unstroked skin capsules + knuckle circles
   *    drawn ON TOP -> ZERO black cut lines across ANY finger joint!
   */
  function createSeamlessFinger(inkParent, fillParent, cfg) {
    const { x, y, l1, l2, l3, w1, w2, w3, fill, shadow, ink, nail } = cfg;

    function buildBranch(parent, isInkPass) {
      const mcp = el("g", { transform: `translate(${x}, ${y})` }, parent);
      const sw = isInkPass ? 4.4 : 0;
      const st = isInkPass ? ink : "none";
      const fl = isInkPass ? ink : fill;

      const cap1 = `M ${(-w1 * 0.5).toFixed(1)},0 C ${(-w1 * 0.52).toFixed(1)},${(-w1 * 0.48).toFixed(1)} ${(w1 * 0.52).toFixed(1)},${(-w1 * 0.48).toFixed(1)} ${(w1 * 0.5).toFixed(1)},0 L ${(w2 * 0.5).toFixed(1)},${l1} C ${(w2 * 0.48).toFixed(1)},${(l1 + w2 * 0.48).toFixed(1)} ${(-w2 * 0.48).toFixed(1)},${(l1 + w2 * 0.48).toFixed(1)} ${(-w2 * 0.5).toFixed(1)},${l1} Z`;
      el("path", { d: cap1, fill: fl, stroke: st, "stroke-width": sw, "stroke-linejoin": "round" }, mcp);

      const pip = el("g", { transform: `translate(0, ${l1})` }, mcp);
      el("circle", { cx: 0, cy: 0, r: (w2 * 0.50).toFixed(1), fill: fl, stroke: st, "stroke-width": sw }, pip);
      const cap2 = `M ${(-w2 * 0.5).toFixed(1)},0 L ${(-w3 * 0.5).toFixed(1)},${l2} C ${(-w3 * 0.48).toFixed(1)},${(l2 + w3 * 0.46).toFixed(1)} ${(w3 * 0.48).toFixed(1)},${(l2 + w3 * 0.46).toFixed(1)} ${(w3 * 0.5).toFixed(1)},${l2} L ${(w2 * 0.5).toFixed(1)},0 Z`;
      el("path", { d: cap2, fill: fl, stroke: st, "stroke-width": sw, "stroke-linejoin": "round" }, pip);

      const dip = el("g", { transform: `translate(0, ${l2})` }, pip);
      el("circle", { cx: 0, cy: 0, r: (w3 * 0.50).toFixed(1), fill: fl, stroke: st, "stroke-width": sw }, dip);
      const cap3 = `M ${(-w3 * 0.5).toFixed(1)},0 L ${(-w3 * 0.44).toFixed(1)},${(l3 * 0.70).toFixed(1)} C ${(-w3 * 0.42).toFixed(1)},${(l3 * 1.18).toFixed(1)} ${(w3 * 0.42).toFixed(1)},${(l3 * 1.18).toFixed(1)} ${(w3 * 0.44).toFixed(1)},${(l3 * 0.70).toFixed(1)} L ${(w3 * 0.5).toFixed(1)},0 Z`;
      el("path", { d: cap3, fill: fl, stroke: st, "stroke-width": sw, "stroke-linejoin": "round" }, dip);

      if (!isInkPass) {
        // Subtle organic knuckle crease ticks (soft shadow, NOT black cut bars!)
        el("path", { d: `M ${(-w2 * 0.28).toFixed(1)},0 Q 0,1.4 ${(w2 * 0.26).toFixed(1)},0`, fill: "none", stroke: shadow, "stroke-width": 1.1, opacity: "0.52", "stroke-linecap": "round" }, pip);
        el("path", { d: `M ${(-w3 * 0.26).toFixed(1)},0 Q 0,1.2 ${(w3 * 0.24).toFixed(1)},0`, fill: "none", stroke: shadow, "stroke-width": 1.0, opacity: "0.48", "stroke-linecap": "round" }, dip);
        el("ellipse", {
          cx: (w3 * 0.14).toFixed(1), cy: (l3 * 0.62).toFixed(1),
          rx: (w3 * 0.24).toFixed(1), ry: (l3 * 0.28).toFixed(1),
          fill: nail, stroke: shadow, "stroke-width": 0.85, opacity: "0.9",
        }, dip);
      }
      return { mcp, pip, dip };
    }

    const inkB = buildBranch(inkParent, true);
    const fillB = buildBranch(fillParent, false);

    function setAngles(a1, a2, a3) {
      const t1 = `translate(${x}, ${y}) rotate(${a1.toFixed(1)})`;
      const t2 = `translate(0, ${l1}) rotate(${a2.toFixed(1)})`;
      const t3 = `translate(0, ${l2}) rotate(${a3.toFixed(1)})`;
      inkB.mcp.setAttribute("transform", t1); fillB.mcp.setAttribute("transform", t1);
      inkB.pip.setAttribute("transform", t2); fillB.pip.setAttribute("transform", t2);
      inkB.dip.setAttribute("transform", t3); fillB.dip.setAttribute("transform", t3);
    }
    return { setAngles };
  }

  /** Seamless 2-pass articulated opposable thumb (ZERO joint cut lines!). */
  function createSeamlessThumb(inkParent, fillParent, cfg) {
    const { x, y, l1, l2, w1, w2, fill, shadow, ink, nail } = cfg;

    function buildBranch(parent, isInkPass) {
      const base = el("g", { transform: `translate(${x}, ${y})` }, parent);
      const sw = isInkPass ? 4.5 : 0;
      const st = isInkPass ? ink : "none";
      const fl = isInkPass ? ink : fill;

      const cap1 = `M ${(-w1 * 0.62).toFixed(1)},-5 C ${(-w1 * 0.68).toFixed(1)},${(-w1 * 0.50).toFixed(1)} ${(w1 * 0.68).toFixed(1)},${(-w1 * 0.50).toFixed(1)} ${(w1 * 0.58).toFixed(1)},0 L ${(w2 * 0.52).toFixed(1)},${l1} C ${(w2 * 0.48).toFixed(1)},${(l1 + w2 * 0.45).toFixed(1)} ${(-w2 * 0.48).toFixed(1)},${(l1 + w2 * 0.45).toFixed(1)} ${(-w2 * 0.52).toFixed(1)},${l1} Z`;
      el("path", { d: cap1, fill: fl, stroke: st, "stroke-width": sw, "stroke-linejoin": "round" }, base);

      const mid = el("g", { transform: `translate(0, ${l1})` }, base);
      el("circle", { cx: 0, cy: 0, r: (w2 * 0.52).toFixed(1), fill: fl, stroke: st, "stroke-width": sw }, mid);
      const cap2 = `M ${(-w2 * 0.52).toFixed(1)},0 L ${(-w2 * 0.44).toFixed(1)},${(l2 * 0.68).toFixed(1)} C ${(-w2 * 0.42).toFixed(1)},${(l2 * 1.18).toFixed(1)} ${(w2 * 0.42).toFixed(1)},${(l2 * 1.18).toFixed(1)} ${(w2 * 0.44).toFixed(1)},${(l2 * 0.68).toFixed(1)} L ${(w2 * 0.52).toFixed(1)},0 Z`;
      el("path", { d: cap2, fill: fl, stroke: st, "stroke-width": sw, "stroke-linejoin": "round" }, mid);

      if (!isInkPass) {
        el("path", { d: `M ${(-w2 * 0.28).toFixed(1)},0 Q 0,1.5 ${(w2 * 0.28).toFixed(1)},0`, fill: "none", stroke: shadow, "stroke-width": 1.1, opacity: "0.52", "stroke-linecap": "round" }, mid);
        el("ellipse", {
          cx: (w2 * 0.16).toFixed(1), cy: (l2 * 0.58).toFixed(1),
          rx: (w2 * 0.26).toFixed(1), ry: (l2 * 0.28).toFixed(1),
          fill: nail, stroke: shadow, "stroke-width": 0.9,
        }, mid);
      }
      return { base, mid };
    }

    const inkB = buildBranch(inkParent, true);
    const fillB = buildBranch(fillParent, false);

    function setAngles(a1, a2) {
      const t1 = `translate(${x}, ${y}) rotate(${a1.toFixed(1)})`;
      const t2 = `translate(0, ${l1}) rotate(${a2.toFixed(1)})`;
      inkB.base.setAttribute("transform", t1); fillB.base.setAttribute("transform", t1);
      inkB.mid.setAttribute("transform", t2); fillB.mid.setAttribute("transform", t2);
    }
    return { setAngles };
  }

  function buildBuiltinProp(propLayer, type, ink) {
    while (propLayer.firstChild) propLayer.removeChild(propLayer.firstChild);
    if (!type) return;
    if (type === "quill") {
      const q = el("g", { transform: "translate(20, 56) rotate(24)" }, propLayer);
      el("path", { d: "M 0,-8 C -14,-34 -16,-66 -5,-88 C 7,-68 12,-38 5,-8 Z", fill: "#f4ede0", stroke: ink, "stroke-width": 2.2, "stroke-linejoin": "round" }, q);
      el("path", { d: "M -5,-85 Q -2,-42 1,24", fill: "none", stroke: "#d9ccb4", "stroke-width": 2.3 }, q);
      el("path", { d: "M -1.5,10 L 3.5,10 L 1,30 Z", fill: "#1b2434", stroke: ink, "stroke-width": 1.6 }, q);
    } else if (type === "compass") {
      const c = el("g", { transform: "translate(22, 52) rotate(-18)" }, propLayer);
      el("ellipse", { cx: 20, cy: 16, rx: 15, ry: 23, transform: "rotate(-22 20 16)", fill: "#8f652c", stroke: ink, "stroke-width": 2.4 }, c);
      el("ellipse", { cx: 18, cy: 16, rx: 11, ry: 18, transform: "rotate(-22 18 16)", fill: "#cfa358", stroke: "#5c3e16", "stroke-width": 1.5 }, c);
      el("ellipse", { cx: -5, cy: 1, rx: 19, ry: 24, fill: "#7d5622", stroke: ink, "stroke-width": 2.4 }, c);
      el("ellipse", { cx: 0, cy: 0, rx: 18, ry: 23, fill: "#d9ab5b", stroke: ink, "stroke-width": 2.3 }, c);
      el("ellipse", { cx: 1, cy: 0, rx: 13.5, ry: 18, fill: "#f4ebd3", stroke: "#523716", "stroke-width": 1.4 }, c);
      el("path", { d: "M 1,-14 L 1,14 M -10,0 L 12,0", stroke: "#7c6747", "stroke-width": 1.2, opacity: "0.75" }, c);
      el("polygon", { points: "1,-12 4.5,0 1,12 -2.5,0", fill: "#28394f" }, c);
      el("polygon", { points: "1,-12 4.5,0 1,0 -2.5,0", fill: "#c63d2d" }, c);
      el("circle", { cx: 1, cy: 0, r: 2.3, fill: "#d9ab5b", stroke: ink, "stroke-width": 1.1 }, c);
    } else if (type === "book") {
      const b = el("g", { transform: "translate(22, 34) rotate(-14)" }, propLayer);
      el("path", { d: "M -14,-40 L 32,-34 L 32,42 L -14,36 Z", fill: "#4a231c", stroke: ink, "stroke-width": 2.5, "stroke-linejoin": "round" }, b);
      el("path", { d: "M -7,-35 L 26,-30 L 26,36 L -7,31 Z", fill: "#f2e6cc", stroke: "#7a6648", "stroke-width": 1.5 }, b);
      el("path", { d: "M 1,-24 L 20,-22 M 1,-12 L 20,-10 M 1,0 L 16,2 M 1,12 L 18,14", stroke: "#6c5940", "stroke-width": 1.4, opacity: "0.72" }, b);
    }
  }

  /**
   * Mount a SEAMLESS 2-Pass Articulated 5-Finger Skeletal Hand Rig!
   * ZERO cut lines at finger joints; full 15-DOF smooth pose morphing!
   */
  function mountAnatomicalHand(handGroup, propSocket, opts) {
    const o = Object.assign({
      side: "right",
      pose: "open_explain",
      handLen: 82,
      skinLight: "#f2ba78",
      skinMid: "#dc9756",
      skinShadow: "#a96636",
      nail: "#fbe5cd",
      ink: "#16110e",
      cosmosNoir: false,
    }, opts || {});

    Array.from(handGroup.childNodes).forEach((ch) => {
      if (ch !== propSocket) handGroup.removeChild(ch);
    });

    const isLeft = o.side === "left";
    const sL = isLeft ? o.skinMid : o.skinLight;
    const sM = isLeft ? o.skinShadow : o.skinMid;
    const sD = o.skinShadow;
    const ink = o.ink;

    const hs = o.handLen / 100.0;
    const backG = el("g", { class: `v2d-skel-hand-back v2d-side-${o.side}`, transform: `scale(${hs.toFixed(4)})` });
    const propG = el("g", { class: "v2d-skel-hand-prop", transform: `scale(${hs.toFixed(4)})` });
    const frontG = el("g", { class: `v2d-skel-hand-front v2d-side-${o.side}`, transform: `scale(${hs.toFixed(4)})` });

    if (propSocket && propSocket.parentNode === handGroup) {
      handGroup.insertBefore(backG, propSocket);
      handGroup.insertBefore(propG, propSocket);
      handGroup.appendChild(frontG);
    } else {
      handGroup.appendChild(backG);
      handGroup.appendChild(propG);
      handGroup.appendChild(frontG);
    }

    // Two synchronized passes for back fingers + palm (outer silhouette ink pass -> seamless skin fill pass!)
    const backInk = el("g", { class: "v2d-hand-ink-pass" }, backG);
    const backFill = el("g", { class: "v2d-hand-fill-pass" }, backG);

    const palmD = "M -11,-7 L 11,-7 C 16,12 18,32 13,50 L -14,48 C -19,30 -17,11 -11,-7 Z";
    el("path", { d: palmD, fill: ink, stroke: ink, "stroke-width": o.cosmosNoir ? 5.2 : 4.4, "stroke-linejoin": "round" }, backInk);
    el("path", { d: palmD, fill: sM }, backFill);
    el("path", { d: "M -11,-7 C -15,12 -16,30 -13,47 L -3,47 C -6,29 -6,11 -3,-6 Z", fill: sD, opacity: o.cosmosNoir ? "0.92" : "0.72" }, backFill);
    el("path", { d: "M 2,-5 L 10,-5 C 14,13 15,31 11,48 L 2,48 Z", fill: sL, opacity: "0.75" }, backFill);
    if (o.cosmosNoir) {
      // Bold *Cosmos* Mike-Mignola graphic-novel black core-shadow wedge along shadow side of palm & wrist!
      el("path", { d: "M -11,-7 L -16,24 L -13,47 L -7,46 L -10,18 L -6,-7 Z", fill: "#09070a", opacity: "0.84" }, backFill);
      el("path", { d: "M -9,34 L 9,38", fill: "none", stroke: "#09070a", "stroke-width": 1.8, "stroke-linecap": "round", opacity: "0.68" }, backFill);
    }

    // Four seamless articulated multi-phalanx fingers (drawn cleanly into ink + fill passes!)
    const pinky = createSeamlessFinger(backInk, backFill, {
      x: -11, y: 44, l1: 16, l2: 10, l3: 9, w1: 7.4, w2: 6.4, w3: 5.4,
      fill: sD, shadow: sD, ink, nail: o.nail,
    });
    const ring = createSeamlessFinger(backInk, backFill, {
      x: -5, y: 46, l1: 20, l2: 13, l3: 10, w1: 8.4, w2: 7.2, w3: 6.0,
      fill: sM, shadow: sD, ink, nail: o.nail,
    });
    const middle = createSeamlessFinger(backInk, backFill, {
      x: 2, y: 48, l1: 23, l2: 14, l3: 11, w1: 9.2, w2: 7.8, w3: 6.5,
      fill: sM, shadow: sD, ink, nail: o.nail,
    });
    const index = createSeamlessFinger(backInk, backFill, {
      x: 9, y: 46, l1: 21, l2: 12, l3: 10, w1: 8.8, w2: 7.6, w3: 6.4,
      fill: sL, shadow: sD, ink, nail: o.nail,
    });

    // Seamless 2-pass articulated thumb (rendered in frontG on right hand so it wraps IN FRONT of props!)
    const thumbTarget = isLeft ? backG : frontG;
    const thumbInk = el("g", { class: "v2d-thumb-ink-pass" }, thumbTarget);
    const thumbFill = el("g", { class: "v2d-thumb-fill-pass" }, thumbTarget);
    const thumb = createSeamlessThumb(thumbInk, thumbFill, {
      x: 11, y: 15, l1: 20, l2: 17, w1: 11.2, w2: 8.6,
      fill: sL, shadow: sD, ink, nail: o.nail,
    });

    let currentPose = null;
    let currentPropType = null;
    let lastPropOffset = { x: 18 * hs, y: 48 * hs };

    function applyAngles(a, breathT) {
      const micro = breathT !== undefined ? Math.sin(breathT * 2.4) * 2.2 : 0;
      thumb.setAngles(a.thumbBase + micro * 0.5, a.thumbMid + micro * 0.4);
      index.setAngles(a.indexMCP + micro * 0.6, a.indexPIP + micro * 0.5, a.indexDIP);
      middle.setAngles(a.middleMCP + micro * 0.8, a.middlePIP + micro * 0.6, a.middleDIP);
      ring.setAngles(a.ringMCP + micro * 1.0, a.ringPIP + micro * 0.8, a.ringDIP);
      pinky.setAngles(a.pinkyMCP + micro * 1.2, a.pinkyPIP + micro * 0.9, a.pinkyDIP);
    }

    function setPose(poseName, breathT) {
      const key = POSE_ANGLES[poseName] ? poseName : "open_explain";
      const spec = POSE_ANGLES[key];
      currentPose = key;
      applyAngles(spec, breathT);
      if (spec.builtinProp !== currentPropType) {
        currentPropType = spec.builtinProp || null;
        buildBuiltinProp(propG, currentPropType, ink);
      }
      lastPropOffset = { x: spec.propOffset.x * hs, y: spec.propOffset.y * hs };
      if (propSocket) {
        propSocket.setAttribute("transform", `translate(${lastPropOffset.x.toFixed(1)}, ${lastPropOffset.y.toFixed(1)})`);
      }
      return lastPropOffset;
    }

    function blendPoses(poseA, poseB, u, breathT) {
      const sA = POSE_ANGLES[poseA] || POSE_ANGLES.open_explain;
      const sB = POSE_ANGLES[poseB] || POSE_ANGLES.open_explain;
      const t = clamp(u, 0, 1);
      const st = t * t * (3 - 2 * t);
      const blended = {};
      ["thumbBase", "thumbMid", "indexMCP", "indexPIP", "indexDIP", "middleMCP", "middlePIP", "middleDIP", "ringMCP", "ringPIP", "ringDIP", "pinkyMCP", "pinkyPIP", "pinkyDIP"].forEach((k) => {
        blended[k] = lerp(sA[k], sB[k], st);
      });
      applyAngles(blended, breathT);
      const targetProp = (st > 0.5 ? sB.builtinProp : sA.builtinProp) || null;
      if (targetProp !== currentPropType) {
        currentPropType = targetProp;
        buildBuiltinProp(propG, currentPropType, ink);
      }
      lastPropOffset = {
        x: lerp(sA.propOffset.x, sB.propOffset.x, st) * hs,
        y: lerp(sA.propOffset.y, sB.propOffset.y, st) * hs,
      };
      if (propSocket) {
        propSocket.setAttribute("transform", `translate(${lastPropOffset.x.toFixed(1)}, ${lastPropOffset.y.toFixed(1)})`);
      }
      return lastPropOffset;
    }

    setPose(o.pose, 0);
    return {
      backG, propG, frontG, fingers: { thumb, index, middle, ring, pinky },
      handScale: hs, side: o.side,
      setPose, blendPoses, applyAngles,
      getPose: () => currentPose,
      getPropOffset: () => lastPropOffset,
    };
  }

  global.OnurononVectorHands = {
    HAND_POSES,
    POSE_ANGLES,
    mountAnatomicalHand,
  };
})(window);
