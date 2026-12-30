/**
 * ============================================================================
 * Onuronon Scene-Reactive Studio Lighting, Cast Shadows & Organic Ink Engine (v1.0)
 * ============================================================================
 * Elevates 2D vector characters from flat overlaid drawings into physically lit
 * cinema subjects sitting INSIDE the 2D environment:
 *  1. Dynamic Scene Light Rig (`point` lights like candles/radium vials/lamps +
 *     `directional` lights like moonlight/sunlight) with inverse-square falloff
 *     and deterministic flicker (100% scrub-safe across parallel render workers!).
 *  2. Scene-Reactive Rim Lighting: Automatically illuminates each character's
 *     lit face, hair, and shoulder edge in the exact direction and color of the
 *     nearest dominant light source as the character walks or turns!
 *  3. Real Directional Ground Cast Shadows: Projects dynamic skewed shadows
 *     away from the active key/point light (shrinking when overhead, stretching
 *     when low-angle!).
 *  4. Tapered Graphic-Novel Ink Hierarchy & Deterministic 12fps Hand-Drawn
 *     "Line Boil" (`feTurbulence` + `feDisplacementMap` quantized to 12Hz).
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

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function hash1(n) {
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

  function installStudioFilters(svg, prefix) {
    const defs = ensureDefs(svg);
    const idPrefix = prefix || "onuronon-studio";
    if (defs.querySelector(`#${idPrefix}-shadow-blur`)) return idPrefix;

    // Soft cast shadow blur
    const shF = el("filter", { id: `${idPrefix}-shadow-blur`, x: "-40%", y: "-40%", width: "180%", height: "180%" }, defs);
    el("feGaussianBlur", { stdDeviation: "6" }, shF);

    // Optical rim glow bloom
    const rimF = el("filter", { id: `${idPrefix}-rim-glow`, x: "-30%", y: "-30%", width: "160%", height: "160%" }, defs);
    el("feGaussianBlur", { stdDeviation: "3.2", result: "blur" }, rimF);
    const merge = el("feMerge", {}, rimF);
    el("feMergeNode", { in: "blur" }, merge);
    el("feMergeNode", { in: "SourceGraphic" }, merge);

    // 3 Deterministic 12fps Hand-Drawn Ink "Line Boil" displacement filters
    for (let i = 0; i < 3; i++) {
      const bf = el("filter", { id: `${idPrefix}-boil-${i}`, x: "-4%", y: "-4%", width: "108%", height: "108%" }, defs);
      el("feTurbulence", {
        type: "fractalNoise",
        baseFrequency: "0.022",
        numOctaves: "2",
        seed: String(17 + i * 31),
        result: "noise",
      }, bf);
      el("feDisplacementMap", {
        in: "SourceGraphic",
        in2: "noise",
        scale: "1.45",
        xChannelSelector: "R",
        yChannelSelector: "G",
      }, bf);
    }
    return idPrefix;
  }

  function createSceneLightRig(parentSvg, opts) {
    const o = Object.assign({
      prefix: "onuronon-studio",
      floorY: 880,
      ambientIntensity: 0.22,
      renderLightHalos: true,
    }, opts || {});

    const idPrefix = installStudioFilters(parentSvg, o.prefix);
    const defs = ensureDefs(parentSvg);
    const lights = [];
    const attachments = [];

    // Dedicated cast-shadow layer (placed behind characters if possible) and additive light halo layer
    const castShadowLayer = el("g", { class: "v2d-studio-cast-shadows" }, parentSvg);
    const lightHaloLayer = el("g", {
      class: "v2d-studio-light-halos",
      style: "pointer-events:none; mix-blend-mode:screen;",
    }, parentSvg);

    function addLight(cfg) {
      const l = Object.assign({
        id: `light_${lights.length}`,
        type: "point",        // "point" | "directional"
        x: 960,
        y: 420,
        angleDeg: -35,        // for directional lights (0 = right, -90 = straight overhead)
        color: "#ffd080",
        intensity: 0.9,
        radius: 560,
        flicker: 0.0,         // e.g. 0.09 for candlelight, 0.04 for radium pulse
        flickerHz: 7.5,
        showHalo: o.renderLightHalos,
      }, cfg || {});

      if (l.type === "point" && l.showHalo) {
        const gradId = `${idPrefix}-halo-${l.id}`;
        const rg = el("radialGradient", { id: gradId, cx: "50%", cy: "50%", r: "50%" }, defs);
        el("stop", { offset: "0%", "stop-color": l.color, "stop-opacity": "0.52" }, rg);
        el("stop", { offset: "38%", "stop-color": l.color, "stop-opacity": "0.18" }, rg);
        el("stop", { offset: "100%", "stop-color": l.color, "stop-opacity": "0.0" }, rg);
        l._haloEl = el("circle", {
          cx: l.x, cy: l.y, r: l.radius * 0.72,
          fill: `url(#${gradId})`,
          opacity: clamp(l.intensity * 0.65, 0, 0.85).toFixed(3),
        }, lightHaloLayer);
      }
      lights.push(l);
      return l;
    }

    function getLight(id) {
      return lights.find((l) => l.id === id) || null;
    }

    function updateLight(id, patch) {
      const l = getLight(id);
      if (l && patch) Object.assign(l, patch);
      return l;
    }

    /**
     * Apply organic graphic-novel tapered ink stroke hierarchy to any GlobalCharacter:
     * bold outer contour, medium inner fold lines, fine facial details.
     */
    function applyTaperedInk(charInst, inkOpts) {
      const io = Object.assign({
        contourScale: 1.18,
        detailScale: 0.78,
        inkColor: null,
      }, inkOpts || {});
      const root = charInst && charInst.root;
      if (!root) return;

      const paths = root.querySelectorAll("path, ellipse, circle, rect");
      paths.forEach((p) => {
        const sw = parseFloat(p.getAttribute("stroke-width") || "0");
        if (!sw) return;
        const isFacialDetail = !!(p.closest(".v2d-g-mouth") || p.closest(".v2d-g-hand"));
        const isSilhouette = sw >= 2.65;
        const nextSw = isSilhouette ? sw * io.contourScale : (isFacialDetail ? sw * io.detailScale : sw * 0.94);
        p.setAttribute("stroke-width", clamp(nextSw, 1.0, 4.2).toFixed(2));
        p.setAttribute("stroke-linecap", "round");
        p.setAttribute("stroke-linejoin", "round");
        if (io.inkColor && p.getAttribute("stroke") && p.getAttribute("stroke") !== "none") {
          // Preserve white/hair highlight strokes
          const cur = p.getAttribute("stroke").toLowerCase();
          if (cur.startsWith("#1") || cur.startsWith("#2") || cur === "black") {
            p.setAttribute("stroke", io.inkColor);
          }
        }
      });
    }

    /**
     * Attach a GlobalCharacter to receive live directional rim highlights,
     * dynamic floor cast shadows, and optional 12fps hand-drawn ink line-boil.
     */
    function attachCharacter(charInst, cfg) {
      const c = Object.assign({
        rimStrength: 0.85,
        castShadow: true,
        lineBoil: false,
        boilFps: 12,
        taperedInk: true,
        floorY: null,
      }, cfg || {});

      const H = (charInst.metrics && charInst.metrics.H) || 100;
      const headGroup = charInst.headGroup;
      const torsoGroup = charInst.torsoGroup;

      // 1. Directional Rim Highlight Strokes mounted cleanly inside headGroup & torsoGroup
      const headRim = el("path", {
        class: "v2d-studio-rim-head",
        fill: "none",
        stroke: "#ffd080",
        "stroke-width": (0.048 * H).toFixed(1),
        "stroke-linecap": "round",
        opacity: "0",
        filter: `url(#${idPrefix}-rim-glow)`,
      }, headGroup);

      const torsoRim = el("path", {
        class: "v2d-studio-rim-torso",
        fill: "none",
        stroke: "#ffd080",
        "stroke-width": (0.052 * H).toFixed(1),
        "stroke-linecap": "round",
        opacity: "0",
        filter: `url(#${idPrefix}-rim-glow)`,
      }, torsoGroup);

      // 2. Dynamic Projected Ground Cast Shadow
      const shadowPoly = el("ellipse", {
        class: "v2d-studio-cast-shadow",
        cx: 0, cy: 0, rx: (0.85 * H).toFixed(1), ry: (0.16 * H).toFixed(1),
        fill: "rgba(6, 5, 14, 0.42)",
        filter: `url(#${idPrefix}-shadow-blur)`,
        opacity: c.castShadow ? "0.42" : "0",
      }, castShadowLayer);

      if (c.taperedInk) applyTaperedInk(charInst);

      const entry = { charInst, cfg: c, headRim, torsoRim, shadowPoly };
      attachments.push(entry);
      return entry;
    }

    function evalFlicker(l, t) {
      if (!l.flicker || l.flicker <= 0) return 1.0;
      const step = Math.floor(t * (l.flickerHz || 7.5));
      const a = hash1(step + l.id.length * 13);
      const b = hash1(step + 1 + l.id.length * 13);
      const f = (t * (l.flickerHz || 7.5)) - step;
      const smooth = a + (b - a) * (f * f * (3 - 2 * f));
      return 1.0 + (smooth - 0.5) * 2.0 * l.flicker;
    }

    function update(t) {
      // 1. Update visual point-light halos deterministically
      for (let i = 0; i < lights.length; i++) {
        const l = lights[i];
        const flk = evalFlicker(l, t);
        l._liveIntensity = l.intensity * flk;
        if (l._haloEl) {
          l._haloEl.setAttribute("cx", l.x.toFixed(1));
          l._haloEl.setAttribute("cy", l.y.toFixed(1));
          l._haloEl.setAttribute("r", (l.radius * (0.68 + 0.06 * flk)).toFixed(1));
          l._haloEl.setAttribute("opacity", clamp(l._liveIntensity * 0.62, 0, 0.88).toFixed(3));
        }
      }

      // Keep cast shadows cleanly behind characters and halos cleanly on top
      if (parentSvg.lastChild !== lightHaloLayer) {
        parentSvg.appendChild(lightHaloLayer);
      }

      // 2. Compute dominant incident light vector for each attached character!
      for (let i = 0; i < attachments.length; i++) {
        const at = attachments[i];
        const ch = at.charInst;
        const H = (ch.metrics && ch.metrics.H) || 100;
        const pos = ch.getWorldState ? ch.getWorldState() : { x: ch.dna.x, y: ch.dna.y, scale: ch.dna.scale, yaw: 0.4 };
        const charCx = pos.x;
        const charChestY = pos.y - (ch.dna.mode === "full_body" ? 3.8 * H : 1.5 * H) * pos.scale;

        let bestScore = -1;
        let dom = null;
        let domDx = 1;
        let domDy = -0.5;
        let domDist = 400;

        for (let j = 0; j < lights.length; j++) {
          const l = lights[j];
          let dx, dy, dist, contrib;
          if (l.type === "point") {
            dx = l.x - charCx;
            dy = l.y - charChestY;
            dist = Math.max(40, Math.hypot(dx, dy));
            const falloff = clamp(1.0 - dist / (l.radius * 1.45), 0.05, 1.0);
            contrib = l._liveIntensity * falloff * falloff;
          } else {
            const rad = (l.angleDeg || -35) * Math.PI / 180;
            dx = Math.cos(rad) * 500;
            dy = Math.sin(rad) * 500;
            dist = 500;
            contrib = l._liveIntensity * 0.72;
          }
          if (contrib > bestScore) {
            bestScore = contrib;
            dom = l;
            domDx = dx;
            domDy = dy;
            domDist = dist;
          }
        }

        if (dom && bestScore > 0.03) {
          // Transform world light X direction into character's local flipped space (`flipX`)!
          const flipX = (pos.yaw || 0) < -0.001 ? -1 : 1;
          const absYaw = clamp(Math.abs(pos.yaw || 0), 0, 1);
          const sinY = Math.sin(absYaw * Math.PI * 0.5);
          const cosY = Math.cos(absYaw * Math.PI * 0.5);
          const localSide = (domDx * flipX) >= 0 ? 1 : -1; // +1 = front/nose side lit, -1 = back/hair side lit!
          const rimOp = clamp(bestScore * at.cfg.rimStrength * 0.72, 0, 0.72);

          // Hug the ACTUAL outer silhouette edge (never cutting across the eye/brow!)
          const skullW = (0.45 + 0.04 * sinY * sinY) * H;
          const headEdgeX = localSide > 0
            ? (skullW + 0.08 * H * sinY)
            : (-skullW - 0.04 * H);
          at.headRim.setAttribute("stroke", dom.color);
          at.headRim.setAttribute("stroke-width", (0.034 * H).toFixed(1));
          at.headRim.setAttribute("opacity", rimOp.toFixed(3));
          at.headRim.setAttribute("d",
            `M ${(headEdgeX * 0.88).toFixed(1)},${(-0.88 * H).toFixed(1)} ` +
            `Q ${(headEdgeX * 1.05).toFixed(1)},${(-0.52 * H).toFixed(1)} ${(headEdgeX * 0.90).toFixed(1)},${(-0.14 * H).toFixed(1)}`
          );

          // Hug the ACTUAL outer coat shoulder/chest edge!
          const shY = -ch.metrics.torsoH + 0.34 * H;
          const halfShW = 0.5 * (ch.metrics.frontShoulderW * (1 - sinY * sinY) + ch.metrics.sideTorsoDepth * (sinY * sinY));
          const shEdgeX = localSide * (halfShW - 0.03 * H);
          at.torsoRim.setAttribute("stroke", dom.color);
          at.torsoRim.setAttribute("stroke-width", (0.036 * H).toFixed(1));
          at.torsoRim.setAttribute("opacity", (rimOp * 0.78).toFixed(3));
          at.torsoRim.setAttribute("d",
            `M ${(shEdgeX * 0.78).toFixed(1)},${(shY - 0.05 * H).toFixed(1)} ` +
            `Q ${(shEdgeX * 1.02).toFixed(1)},${(shY + 0.22 * H).toFixed(1)} ${(shEdgeX * 0.92).toFixed(1)},${(-0.30 * H).toFixed(1)}`
          );

          // Project Directional Floor Cast Shadow AWAY from dominant light source!
          if (at.cfg.castShadow && ch.dna.mode === "full_body") {
            const fy = at.cfg.floorY !== null ? at.cfg.floorY : pos.y;
            const normX = clamp(-domDx / Math.max(180, domDist), -1.2, 1.2);
            const stretch = clamp(1.0 + Math.abs(normX) * 1.15, 0.85, 2.25);
            const shiftX = normX * 0.68 * H * pos.scale;
            at.shadowPoly.setAttribute("cx", (charCx + shiftX).toFixed(1));
            at.shadowPoly.setAttribute("cy", (fy + 4).toFixed(1));
            at.shadowPoly.setAttribute("rx", (0.85 * H * pos.scale * stretch).toFixed(1));
            at.shadowPoly.setAttribute("ry", (0.15 * H * pos.scale).toFixed(1));
            at.shadowPoly.setAttribute("opacity", clamp(0.18 + bestScore * 0.36, 0.14, 0.56).toFixed(3));
          } else {
            at.shadowPoly.setAttribute("opacity", "0");
          }
        }

        // 3. Optional Deterministic 12fps Hand-Drawn Ink Line Boil
        if (at.cfg.lineBoil) {
          const idx = Math.abs(Math.floor(t * (at.cfg.boilFps || 12))) % 3;
          ch.bodyRoot.setAttribute("filter", `url(#${idPrefix}-boil-${idx})`);
        } else if (ch.bodyRoot.getAttribute("filter")) {
          ch.bodyRoot.removeAttribute("filter");
        }
      }
    }

    return {
      lights,
      attachments,
      castShadowLayer,
      lightHaloLayer,
      addLight,
      getLight,
      updateLight,
      attachCharacter,
      applyTaperedInk,
      update,
    };
  }

  global.OnurononStudioLighting = {
    createSceneLightRig,
    installStudioFilters,
  };
})(window);
