/**
 * ============================================================================
 * Onuronon 2D Cartoon Cinema Engine v3.0 — 2D Organic Mesh Skinning Module
 * ============================================================================
 * Deterministic Canvas 2D affine triangle-strip mesh deformation for smooth
 * organic bending without rigid cutout joint breaks:
 *   - Flowing cloaks, scarves, banners, ribbons, ropes & flags
 *   - Smoothly skinned organic limbs (arms/legs/tails/tentacles) over 2-bone IK
 *   - Bending botanical vines & painterly shaded fabric waves
 *
 * Attached to `window.OnurononCinema2D.Mesh`.
 */
(function (global) {
  "use strict";

  const C2D = global.OnurononCinema2D || (global.OnurononCinema2D = {});

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  /**
   * Draw one affine UV-mapped triangle from `img` onto `ctx`, with tiny outward
   * edge expansion (0.65px) to eliminate anti-aliasing seam gaps between adjacent quads.
   */
  function drawTexturedTriangle(ctx, img, x0, y0, u0, v0, x1, y1, u1, v1, x2, y2, u2, v2) {
    const denom = u0 * (v1 - v2) - v0 * (u1 - u2) + (u1 * v2 - u2 * v1);
    if (Math.abs(denom) < 1e-5) return;

    // Tiny centroid expansion prevents subpixel cracks on Canvas 2D
    const cx = (x0 + x1 + x2) / 3;
    const cy = (y0 + y1 + y2) / 3;
    const pad = 0.65;
    const ex = (x, y) => {
      const dx = x - cx, dy = y - cy;
      const d = Math.hypot(dx, dy) || 1;
      return [x + (dx / d) * pad, y + (dy / d) * pad];
    };
    const [px0, py0] = ex(x0, y0);
    const [px1, py1] = ex(x1, y1);
    const [px2, py2] = ex(x2, y2);

    const a = (x0 * (v1 - v2) - v0 * (x1 - x2) + (x1 * v2 - x2 * v1)) / denom;
    const b = (y0 * (v1 - v2) - v0 * (y1 - y2) + (y1 * v2 - y2 * v1)) / denom;
    const c = (u0 * (x1 - x2) - x0 * (u1 - u2) + (u1 * x2 - u2 * x1)) / denom;
    const d = (u0 * (y1 - y2) - y0 * (u1 - u2) + (u1 * y2 - u2 * y1)) / denom;
    const e = (u0 * (v1 * x2 - v2 * x1) - v0 * (u1 * x2 - u2 * x1) + x0 * (u1 * v2 - u2 * v1)) / denom;
    const f = (u0 * (v1 * y2 - v2 * y1) - v0 * (u1 * y2 - u2 * y1) + y0 * (u1 * v2 - u2 * v1)) / denom;

    ctx.save();
    ctx.beginPath();
    ctx.moveTo(px0, py0);
    ctx.lineTo(px1, py1);
    ctx.lineTo(px2, py2);
    ctx.closePath();
    ctx.clip();
    ctx.transform(a, b, c, d, e, f);
    ctx.drawImage(img, 0, 0);
    ctx.restore();
  }

  /**
   * Compute perpendicular unit normals along an array of spine points `[{x, y, halfWidth}]`.
   */
  function computeSpineRibbonEdges(spinePts, defaultHalfWidth) {
    const n = spinePts.length;
    const left = new Array(n);
    const right = new Array(n);
    for (let i = 0; i < n; i++) {
      const pPrev = spinePts[Math.max(0, i - 1)];
      const pNext = spinePts[Math.min(n - 1, i + 1)];
      const tx = pNext.x - pPrev.x;
      const ty = pNext.y - pPrev.y;
      const len = Math.hypot(tx, ty) || 1;
      const nx = -ty / len;
      const ny = tx / len;
      const hw = spinePts[i].halfWidth !== undefined ? spinePts[i].halfWidth : (defaultHalfWidth || 32);
      left[i] = { x: spinePts[i].x + nx * hw, y: spinePts[i].y + ny * hw };
      right[i] = { x: spinePts[i].x - nx * hw, y: spinePts[i].y - ny * hw };
    }
    return { left, right };
  }

  /**
   * Smoothly deform ANY HTMLImageElement or HTMLCanvasElement along a curved spine chain
   * `[{x, y, halfWidth}]` via affine triangle-strip skinning.
   *
   * @param {CanvasRenderingContext2D} ctx
   * @param {HTMLImageElement|HTMLCanvasElement} img
   * @param {Array<{x:number, y:number, halfWidth?:number}>} spinePts
   * @param {Object} [opts] - { axis: "x"|"y", defaultHalfWidth: 32 }
   */
  function drawSpineMesh(ctx, img, spinePts, opts) {
    if (!img || !spinePts || spinePts.length < 2) return;
    const iw = img.naturalWidth || img.width;
    const ih = img.naturalHeight || img.height;
    if (!iw || !ih) return;

    const o = opts || {};
    const axis = o.axis || "x";
    const { left, right } = computeSpineRibbonEdges(spinePts, o.defaultHalfWidth || (axis === "x" ? ih * 0.5 : iw * 0.5));
    const segs = spinePts.length - 1;

    for (let i = 0; i < segs; i++) {
      const u0 = i / segs;
      const u1 = (i + 1) / segs;
      const L0 = left[i], R0 = right[i];
      const L1 = left[i + 1], R1 = right[i + 1];

      let lu0, lv0, ru0, rv0, lu1, lv1, ru1, rv1;
      if (axis === "x") {
        lu0 = u0 * iw; lv0 = 0;
        ru0 = u0 * iw; rv0 = ih;
        lu1 = u1 * iw; lv1 = 0;
        ru1 = u1 * iw; rv1 = ih;
      } else {
        lu0 = 0;  lv0 = u0 * ih;
        ru0 = iw; rv0 = u0 * ih;
        lu1 = 0;  lv1 = u1 * ih;
        ru1 = iw; rv1 = u1 * ih;
      }

      drawTexturedTriangle(ctx, img, L0.x, L0.y, lu0, lv0, L1.x, L1.y, lu1, lv1, R0.x, R0.y, ru0, rv0);
      drawTexturedTriangle(ctx, img, L1.x, L1.y, lu1, lv1, R1.x, R1.y, ru1, rv1, R0.x, R0.y, ru0, rv0);
    }
  }

  /**
   * Deterministic travelling-wave cloth / cloak / scarf / banner spine evaluator.
   * Integrates wind velocity, gravity droop, and progressive tip whip along `segments`.
   */
  function evaluateWindRibbon(anchorX, anchorY, length, segments, t, opts) {
    const o = opts || {};
    const segCount = Math.max(4, segments || 14);
    const baseAngle = o.baseAngle !== undefined ? o.baseAngle : Math.PI * 0.62; // hangs down-left by default
    const windStrength = o.windStrength !== undefined ? o.windStrength : 1.0;
    const gravity = o.gravity !== undefined ? o.gravity : 0.42;
    const waveSpeed = o.waveSpeed !== undefined ? o.waveSpeed : 5.2;
    const waveFreq = o.waveFreq !== undefined ? o.waveFreq : 2.1;
    const startHalfW = o.startHalfWidth !== undefined ? o.startHalfWidth : 28;
    const endHalfW = o.endHalfWidth !== undefined ? o.endHalfWidth : 74;
    const windDir = o.windDir !== undefined ? o.windDir : -1; // -1 blows left, +1 blows right

    const windSample =
      C2D.Nature && C2D.Nature.sampleWind
        ? C2D.Nature.sampleWind(anchorX, anchorY, t, o.wind || { base: 0.55, gust: 0.65, freq: 1.0 })
        : 0.6 + 0.4 * Math.sin(t * 1.4);

    const pts = [];
    let x = anchorX;
    let y = anchorY;
    const stepLen = length / segCount;

    for (let i = 0; i <= segCount; i++) {
      const s = i / segCount;
      const hw = startHalfW + (endHalfW - startHalfW) * Math.pow(s, 0.85);
      pts.push({ x, y, halfWidth: hw, wave: 0 });
      if (i === segCount) break;

      const flex = Math.pow(s, 1.15);
      const ripple =
        Math.sin(s * Math.PI * waveFreq - t * waveSpeed) * 0.24 * flex +
        Math.sin(s * Math.PI * waveFreq * 1.9 - t * waveSpeed * 1.45 + 1.1) * 0.11 * flex;

      // Blend from anchor angle toward wind-blown horizontal + gravity droop
      const windPush = clamp(windSample * windStrength, -0.5, 2.2) * flex;
      const dx = Math.cos(baseAngle) * (1 - 0.35 * flex) + windDir * windPush * 0.95;
      const dy = Math.sin(baseAngle) * (1 - 0.25 * flex) + gravity * (1 - 0.35 * windPush) + ripple;
      const norm = Math.hypot(dx, dy) || 1;
      x += (dx / norm) * stepLen;
      y += (dy / norm) * stepLen;
      pts[i].wave = ripple;
    }
    return pts;
  }

  /**
   * Draw a painterly chiaroscuro shaded fabric cloak / banner directly from spine points
   * with dynamic wind-fold lighting (highlights on wave crests, deep ink folds in troughs).
   */
  function drawPaintedClothRibbon(ctx, spinePts, opts) {
    if (!spinePts || spinePts.length < 2) return;
    const o = opts || {};
    const baseColor = o.baseColor || "#1a2333";
    const highlightColor = o.highlightColor || "#4e6d94";
    const shadowColor = o.shadowColor || "#090d16";
    const inkColor = o.inkColor || "#07090d";
    const rimColor = o.rimColor || "#d4a86a";
    const { left, right } = computeSpineRibbonEdges(spinePts, o.defaultHalfWidth || 40);
    const n = spinePts.length;

    ctx.save();
    // Base filled silhouette
    ctx.beginPath();
    ctx.moveTo(left[0].x, left[0].y);
    for (let i = 1; i < n; i++) ctx.lineTo(left[i].x, left[i].y);
    for (let i = n - 1; i >= 0; i--) ctx.lineTo(right[i].x, right[i].y);
    ctx.closePath();

    const grad = ctx.createLinearGradient(spinePts[0].x, spinePts[0].y, spinePts[n - 1].x, spinePts[n - 1].y);
    grad.addColorStop(0.0, shadowColor);
    grad.addColorStop(0.45, baseColor);
    grad.addColorStop(1.0, shadowColor);
    ctx.fillStyle = grad;
    ctx.fill();

    // Dynamic shading folds along travelling wind ripples
    ctx.save();
    ctx.clip();
    for (let i = 1; i < n - 1; i++) {
      const wv = spinePts[i].wave || 0;
      const foldAlpha = clamp(Math.abs(wv) * 2.4, 0, 0.45);
      if (foldAlpha < 0.04) continue;
      ctx.strokeStyle = wv > 0 ? highlightColor : shadowColor;
      ctx.globalAlpha = foldAlpha;
      ctx.lineWidth = Math.max(8, (spinePts[i].halfWidth || 30) * 0.55);
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(left[i].x, left[i].y);
      ctx.lineTo(right[i].x, right[i].y);
      ctx.stroke();
    }
    ctx.restore();

    // Chiaroscuro ink contour + upper warm/moonlight rim edge
    ctx.strokeStyle = inkColor;
    ctx.lineWidth = o.inkWidth || 2.6;
    ctx.lineJoin = "round";
    ctx.stroke();

    ctx.strokeStyle = rimColor;
    ctx.globalAlpha = 0.65;
    ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.moveTo(left[0].x, left[0].y);
    for (let i = 1; i < n; i++) ctx.lineTo(left[i].x, left[i].y);
    ctx.stroke();
    ctx.restore();
  }

  /**
   * Smoothly skin a single straight painted limb sprite (root -> elbow/knee -> end)
   * using a quadratic Bézier rounded joint spine so there is ZERO rigid cutout seam!
   */
  function drawSkinnedLimb(ctx, img, rx, ry, jx, jy, ex, ey, halfWidth, opts) {
    const o = opts || {};
    const segments = Math.max(8, o.segments || 14);
    const blend = clamp(o.jointRoundness !== undefined ? o.jointRoundness : 0.32, 0.1, 0.48);

    // Build smooth C1 curve: straight upper -> quadratic elbow curve -> straight lower
    const pA = { x: rx + (jx - rx) * (1 - blend), y: ry + (jy - ry) * (1 - blend) };
    const pB = { x: jx + (ex - jx) * blend, y: jy + (ey - jy) * blend };

    const pts = [];
    for (let i = 0; i <= segments; i++) {
      const s = i / segments;
      let x, y;
      if (s < 0.35) {
        const u = s / 0.35;
        x = rx + (pA.x - rx) * u;
        y = ry + (pA.y - ry) * u;
      } else if (s <= 0.65) {
        const u = (s - 0.35) / 0.3;
        const inv = 1 - u;
        x = inv * inv * pA.x + 2 * inv * u * jx + u * u * pB.x;
        y = inv * inv * pA.y + 2 * inv * u * jy + u * u * pB.y;
      } else {
        const u = (s - 0.65) / 0.35;
        x = pB.x + (ex - pB.x) * u;
        y = pB.y + (ey - pB.y) * u;
      }
      const taper = o.taperEnd ? 1.0 - s * o.taperEnd : 1.0;
      pts.push({ x, y, halfWidth: halfWidth * taper });
    }

    drawSpineMesh(ctx, img, pts, { axis: o.axis || "x", defaultHalfWidth: halfWidth });
    return pts;
  }

  /**
   * Synthesize a richly textured painterly fabric canvas for immediate use with `drawSpineMesh`.
   */
  function createProceduralClothCanvas(w, h, opts) {
    const o = opts || {};
    const c = document.createElement("canvas");
    c.width = w || 320;
    c.height = h || 140;
    const ctx = c.getContext("2d");

    const grad = ctx.createLinearGradient(0, 0, c.width, c.height);
    grad.addColorStop(0, o.colorTop || "#2b384e");
    grad.addColorStop(0.5, o.colorMid || "#1b2436");
    grad.addColorStop(1, o.colorBottom || "#0e131e");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, c.width, c.height);

    // Painterly weave & fold streaks
    for (let y = 0; y < c.height; y += 6) {
      ctx.fillStyle = y % 12 === 0 ? "rgba(255,235,205,0.045)" : "rgba(0,0,0,0.09)";
      ctx.fillRect(0, y, c.width, 3);
    }
    // Gold/ochre decorative hem along trailing edge
    if (o.trim !== false) {
      ctx.fillStyle = o.trimColor || "#c99b52";
      ctx.fillRect(c.width - 14, 0, 7, c.height);
      ctx.fillStyle = "rgba(8,10,14,0.65)";
      ctx.fillRect(c.width - 17, 0, 3, c.height);
    }
    // Subtle dark chiaroscuro outline along top & bottom edges
    ctx.fillStyle = "#080b10";
    ctx.fillRect(0, 0, c.width, 4);
    ctx.fillRect(0, c.height - 4, c.width, 4);
    return c;
  }

  C2D.Mesh = {
    drawTexturedTriangle,
    computeSpineRibbonEdges,
    drawSpineMesh,
    evaluateWindRibbon,
    drawPaintedClothRibbon,
    drawSkinnedLimb,
    createProceduralClothCanvas,
  };
})(typeof window !== "undefined" ? window : globalThis);
