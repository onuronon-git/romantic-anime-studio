/**
 * ============================================================================
 * Onuronon 2D Cartoon Cinema Engine v3.0 — Heavy Natural Physics Module
 * ============================================================================
 * Opt-in deterministic procedural nature & atmospheric physics layer built on
 * top of Engine v2.1 (Lite). Every renderer is a pure function of time `t`
 * (zero Math.random() calls), guaranteeing 100% reproducible parallel worker
 * rendering in HyperFrames and exact frame-seeking in Remotion.
 *
 * Subsystems (attached to `window.OnurononCinema2D.Nature`):
 *   1. Unified Wind Field        — Multi-octave gusts shared across foliage, cloth & rain.
 *   2. Time-of-Day Atmosphere    — Smooth palette interpolation (dawn/day/golden/dusk/storm/night).
 *   3. Procedural Botanicals     — Wind-flexed recursive trees, swaying grass blades & leaf clusters.
 *   4. Boids & Organic Swarms    — Flocking birds (wing-flap cycles), glowing fireflies, leaves, snow.
 *   5. Dynamic Water & Glints    — Multi-octave wave surface, specular shimmer & shoreline ripples.
 *   6. Fractal Lightning & Rain  — Midpoint-displacement branching bolts, sky flash, rain + splashes.
 *   7. Volumetric Clouds & Rays  — Rim-lit drifting clouds and crepuscular god-ray shafts.
 */
(function (global) {
  "use strict";

  const C2D = global.OnurononCinema2D || (global.OnurononCinema2D = {});

  function createPRNG(seed) {
    if (C2D.createPRNG) return C2D.createPRNG(seed);
    let a = (seed >>> 0) || 1337;
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function lerp(a, b, u) {
    return a + (b - a) * u;
  }

  function smoothstep(e0, e1, x) {
    const u = clamp((x - e0) / (e1 - e0 || 1e-6), 0, 1);
    return u * u * (3 - 2 * u);
  }

  function parseHex(hex) {
    const h = hex.replace("#", "");
    const n = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h, 16);
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  }

  function lerpColor(hexA, hexB, u, alpha) {
    const a = parseHex(hexA);
    const b = parseHex(hexB);
    const r = Math.round(lerp(a[0], b[0], u));
    const g = Math.round(lerp(a[1], b[1], u));
    const bl = Math.round(lerp(a[2], b[2], u));
    return alpha !== undefined ? `rgba(${r},${g},${bl},${alpha.toFixed(3)})` : `rgb(${r},${g},${bl})`;
  }

  /* ==========================================================================
   * 1. UNIFIED WIND FIELD & TIME-OF-DAY PALETTE
   * ========================================================================== */

  /** Deterministic spatially-varying wind gust field (returns horizontal wind velocity). */
  function sampleWind(x, y, t, opts) {
    const o = opts || {};
    const base = o.base !== undefined ? o.base : 0.45;
    const gust = o.gust !== undefined ? o.gust : 0.55;
    const freq = o.freq !== undefined ? o.freq : 1.0;
    const spatial = x * 0.0022 + y * 0.0011;
    const w1 = Math.sin(t * 1.15 * freq - spatial);
    const w2 = 0.55 * Math.sin(t * 2.65 * freq - spatial * 1.9 + 1.3);
    const w3 = 0.25 * Math.sin(t * 5.4 * freq - spatial * 3.4 + 2.7);
    const surge = Math.pow(0.5 + 0.5 * Math.sin(t * 0.48 * freq + 0.4), 2.0);
    return base + gust * (0.45 * w1 + 0.35 * w2 + 0.2 * w3 + 0.55 * surge);
  }

  const ATMOSPHERE_PRESETS = {
    dawn:   { skyTop: "#131b36", skyMid: "#3c3b5e", skyLow: "#d98962", horizon: "#f5c28b", waterDeep: "#142038", waterLight: "#e09c72", fog: "#d69e7e" },
    day:    { skyTop: "#173e6b", skyMid: "#3e78a8", skyLow: "#90bed6", horizon: "#d4e6eb", waterDeep: "#0e2f4f", waterLight: "#7cb4cf", fog: "#a7cde0" },
    golden: { skyTop: "#162442", skyMid: "#5b3b4e", skyLow: "#d97b42", horizon: "#ffca7a", waterDeep: "#131d33", waterLight: "#f0a459", fog: "#d98d59" },
    dusk:   { skyTop: "#0a1124", skyMid: "#1e2a4a", skyLow: "#6b4757", horizon: "#c47d64", waterDeep: "#081224", waterLight: "#8a6063", fog: "#3e4663" },
    storm:  { skyTop: "#070c17", skyMid: "#131f30", skyLow: "#26384a", horizon: "#3e5566", waterDeep: "#060e1a", waterLight: "#3b566b", fog: "#1e2e3d" },
    night:  { skyTop: "#040812", skyMid: "#0a162b", skyLow: "#132744", horizon: "#233f5e", waterDeep: "#030914", waterLight: "#4c7aa3", fog: "#102038" },
  };

  /** Smoothly interpolate atmospheric colors between two presets (u in [0,1]). */
  function sampleAtmosphere(presetA, presetB, u) {
    const A = ATMOSPHERE_PRESETS[presetA] || ATMOSPHERE_PRESETS.night;
    const B = ATMOSPHERE_PRESETS[presetB] || A;
    const t = clamp(u || 0, 0, 1);
    return {
      skyTop: lerpColor(A.skyTop, B.skyTop, t),
      skyMid: lerpColor(A.skyMid, B.skyMid, t),
      skyLow: lerpColor(A.skyLow, B.skyLow, t),
      horizon: lerpColor(A.horizon, B.horizon, t),
      waterDeep: lerpColor(A.waterDeep, B.waterDeep, t),
      waterLight: lerpColor(A.waterLight, B.waterLight, t),
      fog: lerpColor(A.fog, B.fog, t),
    };
  }

  /** Draw multi-stop painterly sky gradient + optional moon/sun disc + twinkling stars. */
  function drawSkyBackdrop(ctx, w, h, t, opts) {
    const o = opts || {};
    const pal = o.palette || sampleAtmosphere(o.presetA || "night", o.presetB || "storm", o.blend || 0);
    const horizonY = o.horizonY !== undefined ? o.horizonY : h * 0.64;
    const flash = o.lightningFlash || 0;

    const grad = ctx.createLinearGradient(0, 0, 0, horizonY);
    grad.addColorStop(0.0, pal.skyTop);
    grad.addColorStop(0.55, pal.skyMid);
    grad.addColorStop(0.88, pal.skyLow);
    grad.addColorStop(1.0, pal.horizon);
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, w, horizonY + 4);

    // Stars (visible when starAlpha > 0)
    const starAlpha = o.starAlpha !== undefined ? o.starAlpha : 0.7;
    if (starAlpha > 0.02) {
      const rand = createPRNG(o.starSeed || 909);
      const count = o.starCount || 95;
      ctx.save();
      for (let i = 0; i < count; i++) {
        const sx = rand() * w;
        const sy = rand() * horizonY * 0.78;
        const sr = 0.7 + rand() * 1.6;
        const phase = rand() * Math.PI * 2;
        const freq = 1.2 + rand() * 2.5;
        const tw = 0.55 + 0.45 * Math.sin(t * freq + phase);
        const fadeH = 1.0 - smoothstep(horizonY * 0.55, horizonY * 0.85, sy);
        ctx.fillStyle = `rgba(232,240,255,${(starAlpha * tw * fadeH).toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(sx, sy, sr, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }

    // Moon / Sun celestial body with atmospheric halo
    if (o.celestial) {
      const c = o.celestial;
      const cx = c.x !== undefined ? c.x : w * 0.72;
      const cy = c.y !== undefined ? c.y : h * 0.22;
      const r = c.radius || 38;
      const color = c.color || "#f6eed8";
      const halo = ctx.createRadialGradient(cx, cy, r * 0.5, cx, cy, r * 6.5);
      halo.addColorStop(0, lerpColor(color, "#ffffff", 0.3, 0.55));
      halo.addColorStop(0.35, lerpColor(color, pal.skyLow, 0.4, 0.22));
      halo.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = halo;
      ctx.beginPath();
      ctx.arc(cx, cy, r * 6.5, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(cx, cy, r, 0, Math.PI * 2);
      ctx.fill();
    }

    // Lightning ambient sky illumination pulse
    if (flash > 0.01) {
      ctx.fillStyle = `rgba(195,225,255,${clamp(flash * 0.48, 0, 0.6).toFixed(3)})`;
      ctx.fillRect(0, 0, w, horizonY + 4);
    }
  }

  /* ==========================================================================
   * 2. VOLUMETRIC DRIFTING CLOUDS & CREPUSCULAR GOD-RAYS
   * ========================================================================== */

  function drawCloudBank(ctx, w, h, t, opts) {
    const o = opts || {};
    const rand = createPRNG(o.seed || 311);
    const count = o.count || 7;
    const speed = o.speed !== undefined ? o.speed : 14;
    const minY = o.minY !== undefined ? o.minY : h * 0.08;
    const maxY = o.maxY !== undefined ? o.maxY : h * 0.36;
    const baseColor = o.color || "#18273d";
    const rimColor = o.rimColor || "#55799e";
    const alpha = o.alpha !== undefined ? o.alpha : 0.72;
    const flash = o.lightningFlash || 0;

    ctx.save();
    for (let i = 0; i < count; i++) {
      const startX = rand() * (w + 600) - 300;
      const cy = lerp(minY, maxY, rand());
      const scale = 0.75 + rand() * 0.95;
      const spd = speed * (0.65 + rand() * 0.75);
      const wrapW = w + 720;
      const cx = ((((startX + t * spd) % wrapW) + wrapW) % wrapW) - 360;
      const puffs = 5 + Math.floor(rand() * 4);

      for (let p = 0; p < puffs; p++) {
        const px = cx + (p - (puffs - 1) * 0.5) * 74 * scale + Math.sin(i * 4 + p) * 26;
        const py = cy + Math.cos(i * 3 + p * 1.7) * 16 * scale;
        const rx = (95 + (p % 3) * 42) * scale;
        const ry = (36 + (p % 2) * 18) * scale;

        const g = ctx.createRadialGradient(px, py - ry * 0.25, rx * 0.05, px, py, rx);
        g.addColorStop(0, lerpColor(rimColor, "#dceeff", clamp(flash * 0.85, 0, 0.85), alpha * 0.42));
        g.addColorStop(0.45, lerpColor(baseColor, "#7ea8cf", clamp(flash * 0.45, 0, 0.55), alpha * 0.34));
        g.addColorStop(0.82, lerpColor(baseColor, "#354c66", clamp(flash * 0.2, 0, 0.3), alpha * 0.10));
        g.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.ellipse(px, py, rx, ry, 0, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    ctx.restore();
  }

  function drawGodRays(ctx, w, h, t, opts) {
    const o = opts || {};
    const ox = o.originX !== undefined ? o.originX : w * 0.72;
    const oy = o.originY !== undefined ? o.originY : h * 0.16;
    const count = o.count || 6;
    const color = o.color || "#ffe3a8";
    const alpha = o.alpha !== undefined ? o.alpha : 0.14;
    const rand = createPRNG(o.seed || 707);

    ctx.save();
    ctx.globalCompositeOperation = "screen";
    for (let i = 0; i < count; i++) {
      const baseAngle = lerp(Math.PI * 0.45, Math.PI * 0.88, i / Math.max(1, count - 1)) + (rand() - 0.5) * 0.08;
      const sway = Math.sin(t * (0.45 + rand() * 0.4) + i * 1.7) * 0.025;
      const ang = baseAngle + sway;
      const spread = 0.035 + rand() * 0.045;
      const len = h * (1.05 + rand() * 0.35);
      const pulse = 0.65 + 0.35 * Math.sin(t * (0.7 + rand() * 0.6) + i * 2.1);

      const x1 = ox + Math.cos(ang - spread) * len;
      const y1 = oy + Math.sin(ang - spread) * len;
      const x2 = ox + Math.cos(ang + spread) * len;
      const y2 = oy + Math.sin(ang + spread) * len;

      const grad = ctx.createLinearGradient(ox, oy, (x1 + x2) * 0.5, (y1 + y2) * 0.5);
      grad.addColorStop(0, lerpColor(color, "#ffffff", 0.2, alpha * pulse));
      grad.addColorStop(0.55, lerpColor(color, "#ffffff", 0.0, alpha * 0.45 * pulse));
      grad.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.moveTo(ox, oy);
      ctx.lineTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();
  }

  /* ==========================================================================
   * 3. PROCEDURAL BOTANICALS — WIND-FLEXED TREES & SWAYING GRASS FIELDS
   * ========================================================================== */

  /**
   * Draw a recursive organic botanical tree whose branches and leaf clusters flex
   * continuously with the shared wind field (stiffer trunk, softer outer twigs).
   */
  function drawWindTree(ctx, x, y, t, opts) {
    const o = opts || {};
    const trunkLen = o.trunkLen || 140;
    const trunkWidth = o.trunkWidth || 18;
    const maxDepth = clamp(o.depth || 5, 2, 7);
    const seed = o.seed || 404;
    const barkColor = o.barkColor || "#111824";
    const barkRim = o.barkRim || "#36516e";
    const leafColor = o.leafColor || "#18332f";
    const leafHighlight = o.leafHighlight || "#4b7b6c";
    const windOpts = o.wind || { base: 0.45, gust: 0.65, freq: 1.0 };
    const rand = createPRNG(seed);

    // Pre-generate deterministic branch topology so wind varies smoothly with t
    function buildNode(depth, len, width, relAngle) {
      const node = {
        depth,
        len,
        width,
        relAngle,
        phase: rand() * Math.PI * 2,
        flutterFreq: 2.2 + rand() * 2.8,
        children: [],
        leaves: [],
      };
      if (depth < maxDepth) {
        const branches = depth === 0 ? 3 : 2 + (rand() > 0.68 ? 1 : 0);
        for (let i = 0; i < branches; i++) {
          const spread = lerp(-0.56, 0.56, branches === 1 ? 0.5 : i / (branches - 1)) + (rand() - 0.5) * 0.16;
          const childLen = len * (0.64 + rand() * 0.14);
          const childW = Math.max(1.4, width * 0.63);
          node.children.push(buildNode(depth + 1, childLen, childW, spread));
        }
      }
      if (depth >= maxDepth - 2) {
        const lCount = depth === maxDepth ? 10 : 5;
        for (let j = 0; j < lCount; j++) {
          node.leaves.push({
            u: 0.35 + rand() * 0.65,
            ox: (rand() - 0.5) * 44,
            oy: (rand() - 0.5) * 32,
            rx: 12 + rand() * 16,
            ry: 7 + rand() * 9,
            ang: (rand() - 0.5) * 1.4,
            hl: rand() > 0.64,
            ph: rand() * Math.PI * 2,
          });
        }
      }
      return node;
    }

    const root = buildNode(0, trunkLen, trunkWidth, -Math.PI * 0.5 + (o.lean || 0));

    function renderNode(node, px, py, parentAngle) {
      const flex = Math.pow((node.depth + 0.4) / maxDepth, 1.45);
      const wind = sampleWind(px, py, t, windOpts);
      const localFlutter = Math.sin(t * node.flutterFreq + node.phase) * 0.035 * flex;
      const bend = (wind * 0.19 + localFlutter) * flex;
      const ang = parentAngle + node.relAngle + bend;

      const midX = px + Math.cos(ang - bend * 0.35) * (node.len * 0.52);
      const midY = py + Math.sin(ang - bend * 0.35) * (node.len * 0.52);
      const ex = px + Math.cos(ang) * node.len;
      const ey = py + Math.sin(ang) * node.len;

      // Bark body stroke
      ctx.strokeStyle = barkColor;
      ctx.lineWidth = node.width;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(px, py);
      ctx.quadraticCurveTo(midX, midY, ex, ey);
      ctx.stroke();

      // Subtle moon/sun rim highlight along top-right edge of trunk & major limbs
      if (node.depth <= 2) {
        ctx.strokeStyle = barkRim;
        ctx.lineWidth = Math.max(1.0, node.width * 0.16);
        ctx.beginPath();
        ctx.moveTo(px + node.width * 0.25, py);
        ctx.quadraticCurveTo(midX + node.width * 0.22, midY, ex + node.width * 0.18, ey);
        ctx.stroke();
      }

      for (let i = 0; i < node.children.length; i++) {
        renderNode(node.children[i], ex, ey, ang);
      }

      // Organic fluttering leaf clusters
      if (node.leaves.length) {
        for (let j = 0; j < node.leaves.length; j++) {
          const lf = node.leaves[j];
          const lx = lerp(px, ex, lf.u) + lf.ox + wind * 8 * flex;
          const ly = lerp(py, ey, lf.u) + lf.oy + Math.sin(t * 4.1 + lf.ph) * 2.2;
          const lang = lf.ang + wind * 0.42 + Math.sin(t * 5.2 + lf.ph) * 0.18;
          ctx.save();
          ctx.translate(lx, ly);
          ctx.rotate(lang);
          ctx.fillStyle = lf.hl ? leafHighlight : leafColor;
          ctx.beginPath();
          ctx.ellipse(0, 0, lf.rx, lf.ry, 0, 0, Math.PI * 2);
          ctx.fill();
          ctx.restore();
        }
      }
    }

    ctx.save();
    renderNode(root, x, y, 0);
    ctx.restore();
  }

  /** Draw a dense swaying meadow/reed grass bank driven by the travelling wind wave. */
  function drawGrassField(ctx, x0, x1, baseY, t, opts) {
    const o = opts || {};
    const count = o.count || 130;
    const minH = o.minHeight || 28;
    const maxH = o.maxHeight || 76;
    const colorBack = o.colorBack || "#0c1b1d";
    const colorFront = o.colorFront || "#1f3d38";
    const tipColor = o.tipColor || "#5f8c73";
    const windOpts = o.wind || { base: 0.45, gust: 0.65, freq: 1.0 };
    const rand = createPRNG(o.seed || 515);

    ctx.save();
    ctx.lineCap = "round";
    for (let i = 0; i < count; i++) {
      const u = i / Math.max(1, count - 1);
      const gx = lerp(x0, x1, u) + (rand() - 0.5) * 14;
      const gy = baseY + (rand() - 0.5) * (o.depthSpread || 18);
      const bh = lerp(minH, maxH, rand());
      const bw = 1.6 + rand() * 2.6;
      const lean = (rand() - 0.5) * 14;
      const ph = rand() * Math.PI * 2;
      const wind = sampleWind(gx, gy, t, windOpts);
      const tipShift = lean + wind * bh * 0.48 + Math.sin(t * 3.8 + ph) * 4.5;

      const grad = ctx.createLinearGradient(gx, gy, gx + tipShift, gy - bh);
      grad.addColorStop(0, i % 2 === 0 ? colorBack : colorFront);
      grad.addColorStop(0.75, colorFront);
      grad.addColorStop(1, tipColor);

      ctx.strokeStyle = grad;
      ctx.lineWidth = bw;
      ctx.beginPath();
      ctx.moveTo(gx, gy);
      ctx.quadraticCurveTo(gx + tipShift * 0.35, gy - bh * 0.58, gx + tipShift, gy - bh);
      ctx.stroke();
    }
    ctx.restore();
  }

  /* ==========================================================================
   * 4. DYNAMIC WATER SURFACE, MULTI-OCTAVE WAVES & SPECULAR MOON GLINTS
   * ========================================================================== */

  function drawWaterSurface(ctx, w, h, horizonY, t, opts) {
    const o = opts || {};
    const deepColor = o.deepColor || "#061121";
    const midColor = o.midColor || "#102842";
    const lightColor = o.lightColor || "#8eb8d9";
    const glintX = o.glintX !== undefined ? o.glintX : w * 0.72;
    const glintColor = o.glintColor || "#fff1cc";
    const waveAmp = o.waveAmp !== undefined ? o.waveAmp : 1.0;
    const flash = o.lightningFlash || 0;
    const waterH = h - horizonY;

    ctx.save();
    // Base water depth gradient
    const g = ctx.createLinearGradient(0, horizonY, 0, h);
    g.addColorStop(0.0, lerpColor(midColor, "#a4cce8", clamp(flash * 0.35, 0, 0.5)));
    g.addColorStop(0.35, deepColor);
    g.addColorStop(1.0, "#03070f");
    ctx.fillStyle = g;
    ctx.fillRect(0, horizonY, w, waterH);

    // Perspective wave ribbons (closer = wider, faster, taller)
    const rows = o.rows || 34;
    for (let r = 0; r < rows; r++) {
      const p = r / (rows - 1);
      const persp = p * p; // foreshortening near horizon
      const yBase = horizonY + 4 + persp * (waterH - 12);
      const amp = (1.1 + persp * 7.5) * waveAmp;
      const freq = 0.018 - persp * 0.011;
      const speed = 1.4 + persp * 2.8;

      ctx.beginPath();
      const stepX = 28;
      for (let x = 0; x <= w + stepX; x += stepX) {
        const wy =
          yBase +
          Math.sin(x * freq + t * speed + r * 0.9) * amp +
          Math.sin(x * freq * 2.3 - t * speed * 1.4 + r * 1.7) * (amp * 0.42);
        if (x === 0) ctx.moveTo(x, wy);
        else ctx.lineTo(x, wy);
      }
      ctx.strokeStyle = lerpColor(lightColor, "#ffffff", clamp(flash * 0.5, 0, 0.7), 0.08 + persp * 0.16);
      ctx.lineWidth = 1.0 + persp * 2.4;
      ctx.stroke();

      // Specular moon/sun shimmer track along glintX
      const shimmerW = 36 + persp * 210;
      const segs = 3 + Math.floor(persp * 5);
      for (let s = 0; s < segs; s++) {
        const offset = Math.sin(r * 3.1 + s * 2.4 + t * (2.2 + persp * 2.0)) * shimmerW * 0.55;
        const sx = glintX + offset;
        const sw = (14 + persp * 62) * (0.45 + 0.55 * Math.abs(Math.cos(t * 2.7 + r + s * 1.9)));
        const sa = (0.14 + (1 - Math.abs(offset) / (shimmerW + 1)) * 0.42) * (0.35 + persp * 0.65);
        ctx.fillStyle = lerpColor(glintColor, "#ffffff", 0.35, clamp(sa + flash * 0.2, 0, 0.85));
        ctx.fillRect(sx - sw * 0.5, yBase - 1.2, sw, 1.5 + persp * 2.6);
      }
    }
    ctx.restore();
  }

  /* ==========================================================================
   * 5. BOIDS FLOCKING BIRDS, GLOWING FIREFLIES, DRIFTING LEAVES & SNOW
   * ========================================================================== */

  /** Draw a deterministic flock of birds with animated curved wingbeats and glide phases. */
  function drawFlock(ctx, w, h, t, opts) {
    const o = opts || {};
    const count = o.count || 14;
    const rand = createPRNG(o.seed || 818);
    const color = o.color || "#0c1421";
    const speedX = o.speedX !== undefined ? o.speedX : 72;
    const bandY = o.bandY !== undefined ? o.bandY : h * 0.26;
    const bandSpread = o.bandSpread !== undefined ? o.bandSpread : h * 0.14;

    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineCap = "round";
    for (let i = 0; i < count; i++) {
      const depth = 0.45 + rand() * 0.85;
      const startX = rand() * (w + 300) - 150;
      const baseY = bandY + (rand() - 0.5) * bandSpread;
      const ph = rand() * Math.PI * 2;
      const flapHz = 2.6 + rand() * 1.4;
      const wrapW = w + 360;
      const bx = ((((startX + t * speedX * depth) % wrapW) + wrapW) % wrapW) - 180;
      const by = baseY + Math.sin(t * 0.9 + ph) * 22 * depth;
      const span = (10 + rand() * 10) * depth;

      // Occasional soar glide when sin(t*0.5+ph) > 0.65
      const glide = smoothstep(0.55, 0.85, Math.sin(t * 0.55 + ph));
      const flap = Math.sin(t * flapHz * Math.PI * 2 + ph) * (1 - glide * 0.8);
      const wingLift = -flap * span * 0.55;

      ctx.lineWidth = Math.max(1.3, 2.2 * depth);
      ctx.beginPath();
      ctx.moveTo(bx - span, by + wingLift);
      ctx.quadraticCurveTo(bx - span * 0.45, by - span * 0.35 + wingLift * 0.3, bx, by);
      ctx.quadraticCurveTo(bx + span * 0.45, by - span * 0.35 + wingLift * 0.3, bx + span, by + wingLift);
      ctx.stroke();
    }
    ctx.restore();
  }

  /** Draw warm glowing bioluminescent fireflies with organic curl drift and pulse halos. */
  function drawFireflies(ctx, w, h, t, opts) {
    const o = opts || {};
    const count = o.count || 28;
    const rand = createPRNG(o.seed || 222);
    const minY = o.minY !== undefined ? o.minY : h * 0.42;
    const maxY = o.maxY !== undefined ? o.maxY : h * 0.94;
    const coreColor = o.color || "#ffe58a";
    const glowColor = o.glowColor || "#ff9e2c";

    ctx.save();
    ctx.globalCompositeOperation = "screen";
    for (let i = 0; i < count; i++) {
      const bx = rand() * w;
      const by = lerp(minY, maxY, rand());
      const rx = 26 + rand() * 68;
      const ry = 14 + rand() * 40;
      const fx = 0.28 + rand() * 0.48;
      const fy = 0.35 + rand() * 0.55;
      const ph = rand() * Math.PI * 2;
      const pulseHz = 0.55 + rand() * 1.1;
      const size = 1.8 + rand() * 2.8;

      const x = bx + Math.sin(t * fx + ph) * rx + Math.cos(t * fx * 1.7 + ph) * (rx * 0.35);
      const y = by + Math.cos(t * fy + ph * 1.3) * ry;
      const pulse = Math.pow(0.5 + 0.5 * Math.sin(t * pulseHz * Math.PI * 2 + ph), 1.6);
      const alpha = 0.22 + pulse * 0.78;

      const haloR = size * (5.5 + pulse * 5.0);
      const grad = ctx.createRadialGradient(x, y, 0, x, y, haloR);
      grad.addColorStop(0.0, lerpColor(coreColor, "#ffffff", 0.5, alpha));
      grad.addColorStop(0.32, lerpColor(glowColor, coreColor, 0.3, alpha * 0.55));
      grad.addColorStop(1.0, "rgba(0,0,0,0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.arc(x, y, haloR, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.restore();
  }

  /** Draw wind-borne tumbling leaves or petals with pseudo-3D spin foreshortening. */
  function drawDriftingLeaves(ctx, w, h, t, opts) {
    const o = opts || {};
    const count = o.count || 26;
    const rand = createPRNG(o.seed || 626);
    const palette = o.colors || ["#9e472a", "#c97434", "#5c7a48", "#d9a24c"];
    const windOpts = o.wind || { base: 0.6, gust: 0.7, freq: 1.0 };

    ctx.save();
    for (let i = 0; i < count; i++) {
      const sx = rand() * (w + 200);
      const sy = rand() * (h + 200);
      const speedX = 75 + rand() * 110;
      const fallY = 32 + rand() * 55;
      const ph = rand() * Math.PI * 2;
      const size = 5.5 + rand() * 6.5;
      const color = palette[Math.floor(rand() * palette.length)];

      const wind = sampleWind(sx, sy, t, windOpts);
      const x = ((((sx + t * speedX * (0.7 + wind * 0.6)) % (w + 160)) + (w + 160)) % (w + 160)) - 80;
      const y = ((((sy + t * fallY + Math.sin(t * 2.1 + ph) * 28) % (h + 160)) + (h + 160)) % (h + 160)) - 80;
      const rot = t * (1.8 + rand() * 2.4) + ph;
      const flip = 0.28 + 0.72 * Math.abs(Math.cos(t * (2.5 + rand() * 2.0) + ph));

      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(rot);
      ctx.scale(1, flip);
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.ellipse(0, 0, size, size * 0.48, 0, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }
    ctx.restore();
  }

  /* ==========================================================================
   * 6. PROCEDURAL FRACTAL LIGHTNING & RAIN SHEETS WITH GROUND SPLASHES
   * ========================================================================== */

  /** Evaluate deterministic lightning flash intensity [0, 1] for a list of strike timestamps. */
  function getLightningFlash(t, strikeTimes) {
    const strikes = strikeTimes || [1.85, 4.4];
    let peak = 0;
    for (let i = 0; i < strikes.length; i++) {
      const dt = t - strikes[i];
      if (dt >= 0 && dt <= 0.42) {
        // Authentic double-flicker discharge envelope
        const p1 = Math.exp(-dt * 26) * (dt < 0.14 ? 1.0 : 0.25);
        const dt2 = dt - 0.13;
        const p2 = dt2 >= 0 ? 0.82 * Math.exp(-dt2 * 18) : 0;
        peak = Math.max(peak, clamp(p1 + p2, 0, 1));
      }
    }
    return peak;
  }

  /** Draw a deterministic fractal branching lightning bolt during an active strike window. */
  function drawLightningBolt(ctx, x0, y0, x1, y1, t, opts) {
    const o = opts || {};
    const strikeTimes = o.strikeTimes || [1.85, 4.4];
    const intensity = getLightningFlash(t, strikeTimes);
    if (intensity < 0.04) return 0;

    // Pick which strike index is active so each strike gets a unique seeded bolt
    let activeIdx = 0;
    for (let i = 0; i < strikeTimes.length; i++) {
      if (t >= strikeTimes[i] && t - strikeTimes[i] <= 0.45) {
        activeIdx = i;
        break;
      }
    }
    const rand = createPRNG((o.seed || 777) + activeIdx * 97);

    function subdivide(ax, ay, bx, by, disp, depth, out) {
      if (depth <= 0) {
        out.push([ax, ay, bx, by]);
        return;
      }
      const mx = (ax + bx) * 0.5 + (rand() - 0.5) * disp;
      const my = (ay + by) * 0.5 + (rand() - 0.5) * disp * 0.28;
      subdivide(ax, ay, mx, my, disp * 0.54, depth - 1, out);
      subdivide(mx, my, bx, by, disp * 0.54, depth - 1, out);
    }

    const mainSegs = [];
    subdivide(x0, y0, x1, y1, o.jitter || 135, 5, mainSegs);

    const branchSegs = [];
    for (let i = 4; i < mainSegs.length - 4; i += 5) {
      if (rand() > 0.35) {
        const s = mainSegs[i];
        const dir = rand() > 0.5 ? 1 : -1;
        const bx = s[0] + dir * (65 + rand() * 115);
        const by = s[1] + (80 + rand() * 130);
        subdivide(s[0], s[1], bx, by, 48, 3, branchSegs);
      }
    }

    ctx.save();
    ctx.globalCompositeOperation = "screen";
    ctx.lineCap = "round";
    ctx.lineJoin = "round";

    const drawSet = (segs, coreW, glowW, alphaMul) => {
      ctx.strokeStyle = `rgba(115,190,255,${(intensity * 0.45 * alphaMul).toFixed(3)})`;
      ctx.lineWidth = glowW;
      ctx.beginPath();
      for (let i = 0; i < segs.length; i++) {
        ctx.moveTo(segs[i][0], segs[i][1]);
        ctx.lineTo(segs[i][2], segs[i][3]);
      }
      ctx.stroke();

      ctx.strokeStyle = `rgba(245,252,255,${(intensity * 0.95 * alphaMul).toFixed(3)})`;
      ctx.lineWidth = coreW;
      ctx.beginPath();
      for (let i = 0; i < segs.length; i++) {
        ctx.moveTo(segs[i][0], segs[i][1]);
        ctx.lineTo(segs[i][2], segs[i][3]);
      }
      ctx.stroke();
    };

    drawSet(branchSegs, 1.4, 8.0, 0.72);
    drawSet(mainSegs, 3.2, 18.0, 1.0);
    ctx.restore();
    return intensity;
  }

  /** Draw multi-depth wind-slanted rain streaks + elliptical water/ground splash rings. */
  function drawRainSheet(ctx, w, h, t, opts) {
    const o = opts || {};
    const count = o.count || 160;
    const slant = o.slant !== undefined ? o.slant : -18;
    const speed = o.speed !== undefined ? o.speed : 1150;
    const splashY = o.splashY !== undefined ? o.splashY : h * 0.78;
    const alpha = o.alpha !== undefined ? o.alpha : 0.34;
    const rand = createPRNG(o.seed || 999);

    ctx.save();
    ctx.lineCap = "round";
    for (let i = 0; i < count; i++) {
      const depth = 0.4 + rand() * 0.85;
      const sx = rand() * (w + 260) - 130;
      const sy = rand() * (h + 260);
      const len = (24 + rand() * 34) * depth;
      const spd = speed * depth;
      const y = (sy + t * spd) % (h + 120) - 60;
      const x = ((sx + (t * spd * (slant / 120))) % (w + 240) + (w + 240)) % (w + 240) - 120;

      ctx.strokeStyle = `rgba(195,222,248,${(alpha * depth).toFixed(3)})`;
      ctx.lineWidth = 0.8 + depth * 1.1;
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x + slant * depth * 0.35, y + len);
      ctx.stroke();

      // Ground/water splash ripple rings
      if (i % 4 === 0) {
        const period = 0.55 + rand() * 0.45;
        const phase = (t + rand() * 4.0) % period;
        const u = phase / period;
        if (u < 0.75) {
          const rx = 3 + u * 22 * depth;
          const ry = rx * 0.28;
          const ryPos = splashY + rand() * (h - splashY) * 0.92;
          const rxPos = rand() * w;
          ctx.strokeStyle = `rgba(195,225,250,${((1 - u / 0.75) * 0.35 * depth).toFixed(3)})`;
          ctx.lineWidth = 1.1;
          ctx.beginPath();
          ctx.ellipse(rxPos, ryPos, rx, ry, 0, 0, Math.PI * 2);
          ctx.stroke();
        }
      }
    }
    ctx.restore();
  }

  /* ==========================================================================
   * 7. ENGINE TIER REGISTRY & EXPORTS
   * ========================================================================== */

  C2D.ENGINE_TIERS = {
    lite: {
      id: "lite",
      label: "Lightweight Cinema (v2.1)",
      description: "Fast, low-RAM cutout rigging, 12fps acting, optical DoF, and SVG micro-shaders. Best for dialogue, portraits, historical boards & rapid renders.",
      modules: ["onuronon_cinema2d.js"],
    },
    natural: {
      id: "natural",
      label: "Heavy Natural Cinema (v3.0)",
      description: "Full v2.1 engine + deterministic Canvas Nature Physics (wind trees, grass, water waves, boids flocks, fireflies, fractal lightning, rain) + 2D Organic Mesh Skinning.",
      modules: ["onuronon_cinema2d.js", "onuronon_nature_fx.js", "onuronon_mesh_rig.js"],
    },
  };

  C2D.Nature = {
    ATMOSPHERE_PRESETS,
    sampleWind,
    sampleAtmosphere,
    drawSkyBackdrop,
    drawCloudBank,
    drawGodRays,
    drawWindTree,
    drawGrassField,
    drawWaterSurface,
    drawFlock,
    drawFireflies,
    drawDriftingLeaves,
    getLightningFlash,
    drawLightningBolt,
    drawRainSheet,
  };
})(typeof window !== "undefined" ? window : globalThis);
