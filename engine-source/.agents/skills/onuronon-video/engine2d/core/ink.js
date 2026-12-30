/* Engine2D ink: code-drawn parts in the same flat shading and ink line as the drawings.
   A limb is ONE continuous shape (a chain of discs along a curved centre line), so there
   is no elbow or knee joint that could open up or show a ring. */
(function (g) {
  const E = g.Engine2D, { lerp, clamp, smooth } = E, TAU = Math.PI * 2;
  /* Round the corner of a 3D bone chain so cloth bends instead of folding like card. */
  function centreline(pts, corner = .38, n = 46) {
    const out = [], q = [];
    for (let i = 0; i < pts.length; i++) {
      if (i === 0 || i === pts.length - 1) { q.push({ p: pts[i], s: i }); continue; }
      const a = E.V.mix(pts[i], pts[i - 1], corner), b = E.V.mix(pts[i], pts[i + 1], corner);
      for (let k = 0; k <= 10; k++) { const t = k / 10; q.push({ p: E.V.mix(E.V.mix(a, pts[i], t), E.V.mix(pts[i], b, t), t), s: i - corner + 2 * corner * t }); }
    }
    let L = [0]; for (let i = 1; i < q.length; i++) L.push(L[i - 1] + E.V.len(E.V.sub(q[i].p, q[i - 1].p)));
    const T = L[L.length - 1]; let j = 1;
    for (let k = 0; k <= n; k++) {
      const d = T * k / n; while (j < q.length - 1 && L[j] < d) j++;
      const f = clamp((d - L[j - 1]) / ((L[j] - L[j - 1]) || 1));
      out.push({ p: E.V.mix(q[j - 1].p, q[j].p, f), s: k / n });
    }
    return out;
  }
  const radiusAt = (R, s) => { for (let i = 1; i < R.length; i++) if (s <= R[i][0]) return lerp(R[i - 1][1], R[i][1], smooth((s - R[i - 1][0]) / (R[i][0] - R[i - 1][0]))); return R[R.length - 1][1]; };

  /* Build a projected tube: screen points, radii and side normals. proj: 3D cm -> [x,y,z] px */
  function tube(bones, radii, proj, k, opt = {}) {
    const c = centreline(bones, opt.corner, opt.n), P = c.map(o => { const q = proj(o.p); return { x: q[0], y: q[1], z: q[2], s: o.s, r: radiusAt(radii, o.s) * k }; });
    let nx = 0, ny = 1;
    for (let i = 0; i < P.length; i++) {
      const a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)]; let dx = b.x - a.x, dy = b.y - a.y, l = Math.hypot(dx, dy);
      if (l > .01 * k) { nx = -dy / l; ny = dx / l; }
      P[i].nx = nx; P[i].ny = ny; P[i].a1 = P[i].a0 = 1;
    }
    // cut cloth ends straight: discs near an open end are squashed along the limb
    if (opt.flat) { const D = [0]; for (let i = 1; i < P.length; i++) D.push(D[i - 1] + Math.hypot(P[i].x - P[i - 1].x, P[i].y - P[i - 1].y));
      const total = D[D.length - 1], d3 = E.V.norm(E.V.sub(bones[bones.length - 1], bones[bones.length - 2])), turn = Math.abs(E.V.dot(d3, proj.depthDir || [0, 0, 1]));
      P.forEach((q, i) => { q.a1 = clamp((total - D[i]) / q.r + Math.max(opt.flat[1], turn), 0, 1); q.a0 = clamp(D[i] / q.r + Math.max(opt.flat[0], turn), 0, 1); }); }
    return P;
  }
  function discs(P, grow = 0, ox = 0, oy = 0, scale = 1, from = 0, to = 1) {
    // filled discs plus the quads between them: exact union of the swept shape
    const p = new Path2D(); let last = null;
    for (const q of P) {
      if (q.s < from - 1e-6 || q.s > to + 1e-6) continue;
      const r = Math.max(.1, q.r * scale + grow), x = q.x + ox * q.r, y = q.y + oy * q.r;
      const sq = Math.min(q.a0, q.a1);
      if (sq > .99) { p.moveTo(x + r, y); p.arc(x, y, r, 0, TAU); }
      else { const an = Math.atan2(-q.nx, q.ny), rl = q.r * scale * sq + grow; p.moveTo(x + Math.cos(an) * rl, y + Math.sin(an) * rl); p.ellipse(x, y, Math.max(.1, rl), r, an, 0, TAU); }
      if (last) {
        const d = Math.hypot(x - last.x, y - last.y);
        if (d > .3) { const ux = -(y - last.y) / d, uy = (x - last.x) / d;
          p.moveTo(last.x + ux * last.r, last.y + uy * last.r); p.lineTo(last.x - ux * last.r, last.y - uy * last.r); p.lineTo(x - ux * r, y - uy * r); p.lineTo(x + ux * r, y + uy * r); p.closePath(); }
      }
      last = { x, y, r };
    }
    return p;
  }
  /* A brush mark living on the tube surface: from (s0,t0) to (s1,t1), t = -1..1 across. */
  function mark(ctx, P, m, col, k) {
    const at = (s, t) => { const f = clamp(s) * (P.length - 1), i = Math.min(P.length - 2, Math.floor(f)), u = f - i, a = P[i], b = P[i + 1];
      const r = lerp(a.r, b.r, u); return [lerp(a.x, b.x, u) + lerp(a.nx, b.nx, u) * r * t, lerp(a.y, b.y, u) + lerp(a.ny, b.ny, u) * r * t]; };
    brush(ctx, at(m[0], m[1]), at((m[0] + m[2]) / 2 + .015, (m[1] + m[3]) / 2 + .12), at(m[2], m[3]), m[4] * k, col);
  }
  /* Tapered ink stroke through three points. */
  function brush(ctx, a, b, c, w, col) {
    const L = [], R = [], N = 12, q = [2 * b[0] - (a[0] + c[0]) / 2, 2 * b[1] - (a[1] + c[1]) / 2];
    for (let i = 0; i <= N; i++) { const t = i / N, u = 1 - t, x = u * u * a[0] + 2 * u * t * q[0] + t * t * c[0], y = u * u * a[1] + 2 * u * t * q[1] + t * t * c[1];
      const dx = u * (q[0] - a[0]) + t * (c[0] - q[0]), dy = u * (q[1] - a[1]) + t * (c[1] - q[1]), l = Math.hypot(dx, dy) || 1, h = w * Math.pow(Math.sin(Math.PI * Math.min(1, .12 + t * .88)), .8) / 2;
      L.push([x - dy / l * h, y + dx / l * h]); R.push([x + dy / l * h, y - dx / l * h]); }
    ctx.beginPath(); L.concat(R.reverse()).forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); ctx.fillStyle = col; ctx.fill();
  }
  /* Paint a tube in cel style. light: 2D unit vector pointing TO the light. */
  function paint(ctx, P, col, k, o = {}) {
    const L = o.light || [-.6, -.8], ink = (o.ink ?? .42) * k, from = o.from ?? 0, to = o.to ?? 1;
    // heavier line on the shadow side, like a brush pen
    ctx.fillStyle = col.ink; ctx.fill(discs(P, ink, 0, 0, 1, o.inkFrom ?? from, o.inkTo ?? to));
    if (o.cap) ctx.fill(discs(P, 0, o.cap[0] * ink / P[0].r, o.cap[1] * ink / P[0].r, 1, 0, .24));
    const body = discs(P, 0, L[0] * .0, L[1] * .0, 1, from, to);
    ctx.save(); ctx.fillStyle = col.shade; ctx.fill(body); ctx.clip(body);
    ctx.fillStyle = col.base; ctx.fill(discs(P, 0, L[0] * .30, L[1] * .30, .93, 0, 1));
    if (o.highlight !== false) for (const h of [o.hl === undefined ? [.1, .42] : o.hl, o.hl2]) if (h) {
      const i = Math.round((h[0] + h[1]) / 2 * (P.length - 1)), q = P[i], d = clamp(q.nx * L[0] + q.ny * L[1], -.62, .62), w = q.r / k * .34;
      mark(ctx, P, [h[0], d - .06, h[1], d + .02, w], col.light, k); mark(ctx, P, [h[0] + (h[1] - h[0]) * .3, d * .45, h[1] + .02, d * .55, w * .45], col.light, k);
    }
    (o.folds || []).forEach(f => mark(ctx, P, f, col.fold || col.ink, k));
    ctx.restore();
  }
  /* Creases on the inner side of a bend, growing with the bend angle. */
  function bendFolds(P, at, bend, side) {
    if (bend < .25) return []; const a = clamp((bend - .25) / 1.4);
    const e = side * (.62 - .5 * a);
    return [[at - .035, side * 1.05, at - .085 - .03 * a, e, .55 + a * .5], [at, side * 1.05, at + .004, e - side * .1 * a, .6 + a * .7], [at + .035, side * 1.05, at + .09 + .03 * a, e, .55 + a * .5]];
  }
  /* Strong bend: cloth bunches where the two halves of the sleeve meet, so the creases
     fan out from that corner and never cross in the middle of the arm. */
  function creases(ctx, a, e, w, r, amt, k, col) {
    const n = (x, y) => { const l = Math.hypot(x, y) || 1; return [x / l, y / l]; }, u = n(a[0] - e[0], a[1] - e[1]), v = n(w[0] - e[0], w[1] - e[1]); let b = [u[0] + v[0], u[1] + v[1]]; if (Math.hypot(b[0], b[1]) < .15) return; b = n(b[0], b[1]);
    const half = Math.acos(clamp(b[0] * u[0] + b[1] * u[1], -1, 1)), D = Math.min(r / Math.max(.3, Math.sin(half)), r * 2.3), c = [e[0] + b[0] * D, e[1] + b[1] * D];
    for (const [ang, len, wd] of [[0, .95, .75], [.62, .8, .5], [-.62, .8, .5]]) { const d = [-b[0] * Math.cos(ang) + b[1] * Math.sin(ang), -b[1] * Math.cos(ang) - b[0] * Math.sin(ang)], L = len * r * (.5 + .5 * amt);
      brush(ctx, [c[0], c[1]], [c[0] + d[0] * L * .5 + b[1] * ang * .12 * r, c[1] + d[1] * L * .5 - b[0] * ang * .12 * r], [c[0] + d[0] * L, c[1] + d[1] * L], wd * k * (.5 + .6 * amt), col); }
  }
  Object.assign(E, { creases, centreline, tube, discs, brush, paintTube: paint, bendFolds, mark });
})(window);
