/* Engine2D hand: a real 3D finger skeleton drawn as inked shapes, so one hand works
   from every side. Poses are finger bends in degrees. */
(function (g) {
  const E = g.Engine2D, { V, lerp, clamp } = E, R = Math.PI / 180;
  // f: [knuckle, middle] bend for index, middle, ring, little. spread, thumb: [out, across, bend]
  const POSES = {
    box: { f: [[8, 10], [10, 12], [12, 14], [16, 16]], spread: 6, th: [.75, .3, 14] },      // flat on the side of something large
    relaxed: { f: [[18, 28], [24, 34], [30, 38], [34, 40]], spread: 4, th: [.55, .35, 22] },
    open: { f: [[4, 10], [6, 12], [9, 14], [12, 16]], spread: 9, th: [1.05, .15, 6] },
    explain: { f: [[8, 16], [22, 26], [30, 32], [34, 34]], spread: 7, th: [.9, .3, 12] },
    point: { f: [[2, 4], [72, 88], [78, 92], [80, 92]], spread: 1, th: [.35, .95, 46] },
    fist: { f: [[76, 92], [80, 94], [82, 94], [84, 94]], spread: 0, th: [.25, 1.0, 50] },
    hold: { f: [[34, 44], [36, 46], [38, 48], [40, 50]], spread: 8, th: [.75, .95, 26] },
    pinch: { f: [[48, 52], [40, 40], [30, 34], [22, 28]], spread: 5, th: [.5, .95, 24] },
    flat: { f: [[0, 3], [0, 3], [0, 3], [0, 4]], spread: 2, th: [.45, .1, 6] }
  };
  const mixPose = (a, b, t) => ({ f: a.f.map((q, i) => [lerp(q[0], b.f[i][0], t), lerp(q[1], b.f[i][1], t)]), spread: lerp(a.spread, b.spread, t), th: [0, 1, 2, 3, 4].map(i => lerp(a.th[i] || 0, b.th[i] || 0, t)) });
  const getPose = p => typeof p === 'string' ? POSES[p] : Array.isArray(p) ? flowPose(p[0], p[1], p[2]) : p;
  /* Fingers never move as one block: the thumb and index lead, the little finger follows. */
  const DELAY = [.04, .09, .14, .2], ease = g.Engine2D.EASE.human;
  function flowPose(a, b, u) {
    a = getPose(a); b = getPose(b); if (u <= 0) return a; if (u >= 1) return b;
    const q = d => ease(clamp((u - d) / .8)), m = q(.1);
    return { f: a.f.map((v, i) => [lerp(v[0], b.f[i][0], q(DELAY[i])), lerp(v[1], b.f[i][1], q(DELAY[i]))]), spread: lerp(a.spread, b.spread, m), th: [0, 1, 2, 3, 4].map(i => lerp(a.th[i] || 0, b.th[i] || 0, q(0))) };
  }
  /* ---- the wrist as a joint ----
     A hand is described by three angles against its forearm, in degrees:
     tw  twist, + turns the palm down, - turns it up;  fx  bend, + toward the palm;  dv  sideways, + toward the thumb.
     Moving between two hand positions means moving these angles, so the hand can never flip through itself. */
  const WRIST = { tw: [-88, 88], fx: [-55, 62], dv: [-28, 18] };
  /* arm: { u: shoulder to wrist direction, pole, fd: forearm direction } */
  function forearmFrame(u, pole, fd, side) {
    const hinge = V.norm(V.cross(u, pole)), b = V.norm(V.cross(fd, hinge)); // b: where the thumb points when the forearm is relaxed
    const n = V.cross(b, fd); return { fd, b, n: side === 'L' ? V.mul(n, -1) : n };
  }
  function wristPose(F, j) {
    const c = Math.cos, S = Math.sin, t = j.tw * R, f = j.fx * R, v = j.dv * R;
    let n = V.sub(V.mul(F.n, c(t)), V.mul(F.b, S(t))); const s = V.add(V.mul(F.b, c(t)), V.mul(F.n, S(t)));
    let d = V.add(V.mul(F.fd, c(f)), V.mul(n, S(f))); n = V.sub(V.mul(n, c(f)), V.mul(F.fd, S(f)));
    d = V.add(V.mul(d, c(v)), V.mul(s, S(v))); return { d, n };
  }
  /* The most comfortable wrist angles that bring the palm (and, if given, the fingers) where they are wanted. */
  function solveWrist(F, palm, aim) {
    const p = V.norm(palm), a = aim && V.norm(aim); let best = null, bc = 1e9;
    const cost = (tw, fx, dv) => { const q = wristPose(F, { tw, fx, dv }); return (1 - V.dot(q.n, p)) + (a ? 1.4 * (1 - V.dot(q.d, a)) : 0) + .12 * ((tw / 88) ** 2 + (fx / 55) ** 2 + (dv / 22) ** 2); };
    const scan = (c, w, st) => { for (let tw = Math.max(WRIST.tw[0], c.tw - w[0]); tw <= Math.min(WRIST.tw[1], c.tw + w[0]); tw += st) for (let fx = Math.max(WRIST.fx[0], c.fx - w[1]); fx <= Math.min(WRIST.fx[1], c.fx + w[1]); fx += st) for (let dv = Math.max(WRIST.dv[0], c.dv - w[2]); dv <= Math.min(WRIST.dv[1], c.dv + w[2]); dv += st) { const k = cost(tw, fx, dv); if (k < bc) { bc = k; best = { tw, fx, dv }; } } };
    scan({ tw: 0, fx: 0, dv: 0 }, [90, 65, 30], 11); scan(best, [10, 10, 10], 2.5); return best;
  }
  const MCP = [[2.75, 8.4], [.95, 8.8], [-.85, 8.5], [-2.45, 7.7]], LEN = [[4.1, 2.6, 2.1], [4.6, 2.9, 2.2], [4.3, 2.7, 2.2], [3.3, 2.1, 1.9]], RAD = [.98, 1.0, .95, .82];
  function hull(pts) {
    pts = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]); const h = []; const c = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    for (const q of [pts, pts.slice().reverse()]) { const s = h.length; for (const p of q) { while (h.length >= s + 2 && c(h[h.length - 2], h[h.length - 1], p) <= 0) h.pop(); h.push(p); } h.pop(); } return h;
  }
  /* The bones of a hand in its own cm: [toward the thumb, along the fingers, out of the palm]. */
  function bones(pose) {
    const P = []; for (let i = 0; i < 4; i++) {
      const [a, b] = MCP[i], sp = (1.5 - i) * pose.spread * R, p = [[a, b, 0]]; let ang = pose.f[i][0] * R; const bends = [0, pose.f[i][1] * R, pose.f[i][1] * .62 * R];
      for (let j = 0; j < 3; j++) { ang += bends[j]; const dir = V.norm([Math.sin(sp) * Math.max(0, Math.cos(ang)), Math.cos(ang), Math.sin(ang)]); p.push(V.add(p[j], V.mul(dir, LEN[i][j]))); }
      const r = RAD[i]; P.push({ i, p, rad: [[0, r * 1.02], [.42, r * 1.0], [.72, r * .92], [1, r * .74]], dorsal: V.norm([0, Math.sin(ang), -Math.cos(ang)]), r });
    }
    const [out, opp, tb, dn = 0, bk = 0] = pose.th, t1 = V.norm([out, .75 - bk, opp]), toward = V.norm([-.55 * opp, .8 - bk, .5 * opp - dn]), t2 = V.norm(V.mix(t1, toward, clamp(tb / 60))), t3 = V.norm(V.mix(t1, toward, clamp(tb / 38))), tp = [[2.3, 2.6, .5]]; [[t1, 4.2], [t2, 3.2], [t3, 2.6]].forEach(([v, l], j) => tp.push(V.add(tp[j], V.mul(v, l))));
    P.push({ i: 4, thumb: true, p: tp, rad: [[0, 1.75], [.35, 1.22], [.7, 1.08], [1, .82]], dorsal: V.norm([.7, 0, -.55]), r: 1.05 }); return P;
  }
  const pinchPoint = () => { const B = bones(POSES.pinch); return V.mul(V.add(B[0].p[3], B[4].p[3]), .5); };
  /* How far a point of the hand is outside the held thing, in cm (less than 0 = inside). */
  function gap(it, q) {
    const c = E.seatOf(it), r = E.rOf(it), K = E.kindOf(it), v = V.sub(q, c); if (K === 'upright') return Math.hypot(v[1], v[2]) - (c[2] - .9); if (K === 'flat') { const h = E.halfOf(it), w = c[1] - 5.2, x = Math.abs(v[0]) - r, y = Math.abs(v[1]) - w, z = Math.abs(v[2]) - h, o = Math.hypot(Math.max(x, 0), Math.max(y, 0), Math.max(z, 0)); return o || Math.max(x, y, z); } return K === 'thin' ? 9 : Math.hypot(...v) - r;
  }
  /* The hand shape that closes round a thing of this size: every finger bends until it touches, none goes through. */
  const GRIPS = {}; function gripFor(it) {
    const K = E.kindOf(it), id = K + E.rOf(it) + (K === 'flat' ? it.is : ''); if (GRIPS[id]) return GRIPS[id]; if (K === 'thin') return POSES.pinch;
    const P = { f: [], spread: K === 'round' ? 7 : 2, th: [.75, .95, 26] }, clear = (p, a, b, rad) => { let m = 1e9; for (let u = 0; u <= 1; u += .1) m = Math.min(m, gap(it, V.mix(p[a], p[b], u)) - rad); return m; };
    for (let i = 0; i < 4; i++) { if (K === 'flat') { P.f.push([-2, 1]); continue; } let best = null, bs = 1e9; for (let a = -12; a <= 88; a += 2) for (let b = 4; b <= 96; b += 3) { const B = bones({ f: Array(4).fill([a, b]), spread: P.spread, th: P.th })[i].p, rad = RAD[i], g1 = clear(B, 0, 1, rad), g2 = clear(B, 1, 2, rad), g3 = clear(B, 2, 3, rad * .85), bad = Math.max(0, -.15 - g1) + Math.max(0, -.15 - g2) + Math.max(0, -.15 - g3), s = 30 * bad + Math.max(0, g2) + 1.4 * Math.max(0, g3) + .35 * Math.max(0, g1) + .004 * Math.abs(b - a); if (s < bs) { bs = s; best = [a, b]; } } P.f.push(best); }
    let bs = 1e9, th = P.th; for (let out = -.1; out <= 1.3; out += .1) for (let opp = 0; opp <= 1.9; opp += .1) for (let tb = 0; tb <= 60; tb += 10) for (const dn of K === 'flat' ? [0, .5, 1, 1.5, 2] : [0]) for (const bk of K === 'upright' ? [0, .3, .6, .9, 1.2] : [0]) { const B = bones({ f: P.f, spread: 0, th: [out, opp, tb, dn, bk] })[4].p, g1 = clear(B, 0, 1, 1.0), g2 = clear(B, 1, 2, 1.0), g3 = clear(B, 2, 3, .85), top = K === 'flat' && B[3][2] < E.seatOf(it)[2] + E.halfOf(it) ? 8 : 0, s = 30 * (Math.max(0, -.2 - g1) + Math.max(0, -.15 - g2) + Math.max(0, -.15 - g3)) + Math.max(0, g3) + .6 * Math.max(0, g2) + top + (K === 'round' ? 0 : 1.2 * Math.max(0, Math.abs(B[3][0]) - 1.8)) + (K === 'upright' ? 1.5 * Math.max(0, E.seatOf(it)[2] + .5 - B[3][2]) : 0) + .15 * Math.abs(out - .6) + .1 * Math.abs(opp - .9); if (s < bs) { bs = s; th = [out, opp, tb, dn, bk]; } }
    { // the last millimetres: small steps along the real, rounded thumb
      const cost = q => { const B = bones({ f: P.f, spread: 0, th: q })[4], L = E.centreline(B.p, .3, 26); let deep = 0; L.forEach((c, i) => { if (i > 8) deep = Math.max(deep, B.r - .1 - gap(it, c.p)); }); return 30 * deep + Math.abs(gap(it, B.p[3]) - .75) + (K === 'flat' && B.p[3][2] < E.seatOf(it)[2] + E.halfOf(it) ? 8 : 0) + (K === 'round' ? 0 : 1.2 * Math.max(0, Math.abs(B.p[3][0]) - 1.8)) + (K === 'upright' ? 1.5 * Math.max(0, E.seatOf(it)[2] + .5 - B.p[3][2]) : 0) + .1 * Math.abs(q[0] - .5); };
      let c = cost(th); for (let k = 1; k > .1; k *= .6) for (let n = 0; n < 6; n++) for (const [j, d] of [[0, .16], [1, .2], [2, 10], [3, .5], [4, .3]]) for (const s of [-1, 1]) { const q = [...th]; if ((j === 3 && K !== 'flat') || (j === 4 && K !== 'upright')) continue; q[j] = clamp(q[j] + s * d * k, j ? 0 : -.6, [1.5, 2.6, 60, 4, 1.4][j]); const v = cost(q); if (v < c) { c = v; th = q; } } }
    P.th = th; return GRIPS[id] = P;
  }
  /* Is this point of the hand (hand cm) nearer to the eye than the thing? view = direction to the eye in hand cm. */
  function before(it, q, view) {
    const c = E.seatOf(it), K = E.kindOf(it), v = V.sub(q, c); if (K === 'upright') return v[1] * view[1] + v[2] * view[2] > 0; if (K === 'flat') { const h = E.halfOf(it), w = c[1] - 5.2, o = [Math.abs(v[0]) - E.rOf(it), Math.abs(v[1]) - w, Math.abs(v[2]) - h], a = o.indexOf(Math.max(...o)); return Math.sign(v[a]) * view[a] > 0; }
    if (K === 'thin') { /* a pen: compare with that part of it which is seen at the same place of the picture */ const flat = p => V.sub(p, V.mul(view, V.dot(p, view))), A = flat(E.PEN), u = clamp(V.dot(flat(v), A) / Math.max(1e-4, V.dot(A, A)), -3, 26); return V.dot(V.sub(v, V.mul(E.PEN, u)), view) > 0; }
    return V.dot(v, view) > 0;
  }
  /* W wrist, d finger direction, n palm direction, side 'R'|'L' of the character */
  function drawHand(ctx, W, d, n, side, pose, proj, k, col, o = {}) {
    pose = getPose(pose); d = V.norm(d); n = V.norm(V.sub(n, V.mul(d, V.dot(n, d)))); let s = V.cross(d, n); if (side === 'L') s = V.mul(s, -1);
    const light = o.light || [-.6, -.8], at = (a, b, c) => V.add(W, V.add(V.add(V.mul(s, a), V.mul(d, b)), V.mul(n, c)));
    const ink = (o.ink ?? .34) * k, view = proj.depthDir; // unit vector toward the camera, in body space
    const palmFacing = V.dot(n, view);
    const parts = bones(pose).map(q => { const p = q.p.map(v => at(...v)), tip = p[3], dorsal = V.add(V.add(V.mul(s, q.dorsal[0]), V.mul(d, q.dorsal[1])), V.mul(n, q.dorsal[2])); return { ...q, p, tip, dorsal, tdir: V.norm(V.sub(p[3], p[2])), z: (V.dot(p[1], view) + V.dot(p[2], view) + V.dot(tip, view)) / 3 }; });
    const lim = lerp(.3, 2.4, E.smooth((.2 - palmFacing) / .4)), palmZ = V.dot(at(0, 6, 0), view);
    // palm outline: hull of discs so it keeps volume from the side
    const pd = [[at(1.7, -.6, 0), 1.9], [at(-1.6, -.6, 0), 1.9], [at(2.8, 8.0, 0), 1.35], [at(-2.4, 7.3, 0), 1.25], [at(.9, 8.5, 0), 1.35], [at(2.5, 3.6, .5), 1.75], [at(-2.4, 3, .4), 1.6]], ring = [];
    pd.forEach(([p, r]) => { const q = proj(p); for (let a = 0; a < 16; a++) ring.push([q[0] + Math.cos(a / 16 * 6.2832) * r * k, q[1] + Math.sin(a / 16 * 6.2832) * r * k]); });
    const H = hull(ring), palm = new Path2D(); H.forEach((p, i) => i ? palm.lineTo(p[0], p[1]) : palm.moveTo(p[0], p[1])); palm.closePath();
    const C = { base: col.skin, shade: col.skinShade, light: col.skinLight || '#fbdcb9', ink: col.ink, fold: col.skinDark };
    const finger = f => {
      const T = E.tube(f.p, f.rad, proj, k, { corner: .3, n: 26 }), front = f.z > palmZ - lim || f.thumb;
      E.paintTube(ctx, T, C, k, { light, ink: o.ink ?? .34, inkFrom: front ? (f.thumb ? .3 : .2) : 0, highlight: false });
      const nail = V.dot(f.dorsal, view);
      if (nail > .1) { ctx.globalAlpha = E.smooth((nail - .1) / .3); const c = proj(V.add(V.sub(f.tip, V.mul(f.tdir, .15)), V.mul(f.dorsal, f.r * .45))), e = proj(V.add(V.add(f.tip, V.mul(f.tdir, .75)), V.mul(f.dorsal, f.r * .4)));
        const L = Math.max(.25 * k, Math.hypot(e[0] - c[0], e[1] - c[1])); ctx.beginPath(); ctx.ellipse(c[0], c[1], L * .95, f.r * .52 * k * clamp(nail + .25), Math.atan2(e[1] - c[1], e[0] - c[0]), 0, 7); ctx.fillStyle = '#f9dfc8'; ctx.fill(); ctx.strokeStyle = col.skinDark; ctx.lineWidth = .1 * k; ctx.stroke(); ctx.globalAlpha = 1; }
      // knuckle creases
      if (!f.thumb && nail > .1) { ctx.globalAlpha = E.smooth((nail - .1) / .3); [.42, .74].forEach(u => { const q = T[Math.round(u * (T.length - 1))]; E.brush(ctx, [q.x + q.nx * q.r * .45, q.y + q.ny * q.r * .45], [q.x, q.y], [q.x - q.nx * q.r * .45, q.y - q.ny * q.r * .45], .16 * k, col.skinDark); }); ctx.globalAlpha = 1; }
    };
    parts.sort((a, b) => a.z - b.z);
    const whole = () => {
    parts.filter(f => f.z <= palmZ - lim && !(f.thumb && palmFacing > 0)).forEach(finger);
    ctx.fillStyle = col.ink; ctx.strokeStyle = col.ink; ctx.lineWidth = ink * 2; ctx.lineJoin = 'round'; ctx.stroke(palm);
    ctx.save(); ctx.clip(palm); ctx.fillStyle = C.shade; ctx.fill(palm); ctx.translate(light[0] * 1.0 * k, light[1] * 1.0 * k); ctx.fillStyle = C.base; ctx.fill(palm); ctx.translate(-light[0] * 1.0 * k, -light[1] * 1.0 * k);
    if (palmFacing > .1) { ctx.globalAlpha = E.smooth((palmFacing - .1) / .3); // palm lines
      const q = (a, b) => proj(at(a, b, .8)); E.brush(ctx, q(2.6, 6.2), q(.6, 5.2), q(-2.6, 6.6), .2 * k, col.skinDark); E.brush(ctx, q(2.7, 5.9), q(.9, 4.0), q(.6, .6), .22 * k, col.skinDark);
    } else if (palmFacing < -.1) { ctx.globalAlpha = E.smooth((-.1 - palmFacing) / .3); [0, 1, 2, 3].forEach(i => { const [a, b] = MCP[i], q = y => proj(at(a * .92, y, -.6)); E.brush(ctx, q(b - 1.2), q(b - 2.4), q(b - 3.8), .13 * k, col.skinShade); }); }
    ctx.restore();
    parts.filter(f => !(f.z <= palmZ - lim && !(f.thumb && palmFacing > 0))).forEach(finger);
    };
    whole(); if (!o.held) return; o.held(at, k); if (!o.item) return;
    /* The thing covers what is behind it. What is before it comes back on top, cut exactly where a finger goes round the edge: so a finger is always whole. */
    const eye = [V.dot(s, view), V.dot(d, view), V.dot(n, view)], loc = p => { const v = V.sub(p, W); return [V.dot(v, s), V.dot(v, d), V.dot(v, n)]; }, front = new Path2D(); let some = false;
    for (const f of parts) { const T = E.tube(f.p, f.rad, proj, k, { corner: .3, n: 26 }), L = E.centreline(f.p, .3, 26); let run = []; const flush = () => { if (run.length) { front.addPath(E.discs(run, ink * .96)); some = true; } run = []; }; T.forEach((q, i) => before(o.item, loc(L[i].p), eye) ? run.push(q) : flush()); flush(); }
    const thin = E.kindOf(o.item) === 'thin', near = thin ? pd.filter(([p]) => before(o.item, loc(p), eye)) : pd;
    if (thin ? near.length > 1 : palmFacing < 0) { const big = []; near.forEach(([p, r]) => { const q = proj(p); for (let a = 0; a < 16; a++) big.push([q[0] + Math.cos(a / 16 * 6.2832) * (r * k + ink * .96), q[1] + Math.sin(a / 16 * 6.2832) * (r * k + ink * .96)]); }); const B = hull(big), a2 = B.reduce((m, p, i) => { const q = B[(i + 1) % B.length]; return m + p[0] * q[1] - q[0] * p[1]; }, 0); if (a2 < 0) B.reverse(); const p = new Path2D(); B.forEach((q, i) => i ? p.lineTo(...q) : p.moveTo(...q)); p.closePath(); front.addPath(p); some = true; }
    if (some) { ctx.save(); ctx.clip(front); whole(); ctx.restore(); }
  }
  Object.assign(E, { before, hull, handBones: bones, gripFor, pinchPoint, handGap: gap, HAND_POSES: POSES, drawHand, mixHand: mixPose, getHandPose: getPose, flowPose, forearmFrame, wristPose, solveWrist, WRIST });
})(window);
