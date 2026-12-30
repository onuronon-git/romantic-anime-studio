/* Engine2D view warp + live face.
   Drawings of the same part from several angles are bent toward each other through named
   landmarks, so a turn is one continuous movement. Eyes, brows and mouth are not in the
   drawing at all: they are live shapes that follow the same landmarks. */
(function (g) {
  const E = g.Engine2D, { clamp, lerp, smooth, Warp } = E;
  const GX = 20, GY = 26;
  class ViewSet {
    constructor(views, hold, sizeOf) {
      this.hold = hold;
      this.names = Object.keys(views).sort((a, b) => views[a].yaw - views[b].yaw); this.v = views; this.keys = Object.keys(views[this.names[0]].lm);
      this.g = {};
      for (const n of this.names) {
        const v = views[n], [w, h] = sizeOf(n), pts = [], uv = [], idx = [];
        for (let j = 0; j <= GY; j++) for (let i = 0; i <= GX; i++) { pts.push([w * i / GX, h * j / GY]); uv.push(i / GX, j / GY); }
        for (let j = 0; j < GY; j++) for (let i = 0; i < GX; i++) { const a = j * (GX + 1) + i; idx.push(a, a + 1, a + GX + 1, a + 1, a + GX + 2, a + GX + 1); }
        // turned half away, the ear itself can be the outline. Points of the hair edge that lie on it would pull the ear out of shape in a turn
        const onEar = v.lm.earL && v.yaw > 20 && v.yaw < 75 ? ['hairL', 'hairL2'].filter(k => v.lm[k] && v.lm.earL[0] - v.lm[k][0] < 70) : [];
        const use = this.keys.filter(k => !(v.skip || []).includes(k) && !onEar.includes(k)), src = use.map(k => v.lm[k]), W = new Warp(src, 1e-5);
        this.g[n] = { own: pts.map(p => [p[0] - v.anchor[0], p[1] - v.anchor[1]]), basis: W.basis(pts), uv: new Float32Array(uv), idx: new Uint32Array(idx), W, use };
      }
    }
    /* Which two views are active and how far between them. yaw is 0..90 (mirroring is outside). */
    locate(yaw) {
      const N = this.names, V = this.v; yaw = clamp(yaw, V[N[0]].yaw, V[N[N.length - 1]].yaw); let i = 0; while (i < N.length - 2 && yaw > V[N[i + 1]].yaw) i++;
      const a = N[i], b = N[Math.min(i + 1, N.length - 1)], A = V[a].yaw * Math.PI / 180, B = V[b].yaw * Math.PI / 180, y = yaw * Math.PI / 180;
      let t = a === b ? 0 : (Math.sin(y - (A + B) / 2) / Math.sin((B - A) / 2) + 1) / 2;   // turn like a round head, not a slide
      // stay close to the original drawings and do most of the reshaping mid-turn
      if (this.hold) t = lerp(t, smooth(smooth(t)), this.hold);
      return { a, b, t, half: V[b].back && !V[a].back ? .17 : .085 };      // the moment when the face goes out of sight changes the most, so it gets more pictures
    }
    /* Nobody should stand still exactly between two drawings: angles near the middle are passed quickly (or, with hard, never chosen). */
    clear(yaw, m = 4, hard) { const s = Math.sign(yaw) || 1, a = Math.abs(yaw), Y = this.names.map(n => this.v[n].yaw); for (let i = 1; i < Y.length; i++) { const c = (Y[i - 1] + Y[i]) / 2, d = a - c, w = this.v[this.names[i]].back && !this.v[this.names[i - 1]].back ? m * 2 : m; if (Math.abs(d) < w) return s * (c + (d < 0 ? -1 : 1) * w * (hard ? 1 : Math.pow(Math.abs(d / w), .3))); } return yaw; }
    landmarks(L) { const A = this.v[L.a], B = this.v[L.b], o = {}; for (const k of this.keys) o[k] = [lerp(A.lm[k][0] - A.anchor[0], B.lm[k][0] - B.anchor[0], L.t), lerp(A.lm[k][1] - A.anchor[1], B.lm[k][1] - B.anchor[1], L.t)]; return o; }
    mesh(name, dst) { return Warp.apply(this.g[name].basis, this.g[name].use.map(k => dst[k])); }
    /* The points of a drawing where they were drawn, measured from its anchor. */
    own(name) { return this.g[name].own; }
    /* Crossfade in two halves so the part never turns see-through. */
    fade(t, mid = .5, half = .085) { const f = smooth((t - (mid - half)) / (2 * half)); return { a: f >= 1 ? 0 : 1 - smooth((f - .6) / .4), b: smooth(f / .6) }; }
  }
  /* 9 mouth shapes (Rhubarb letters). open/width/round 0..1, top/bottom teeth, tongue. */
  const MOUTH = {
    X: { open: 0, wide: 0, round: 0, tt: 0, tb: 0, tg: 0, press: 0 }, A: { open: 0, wide: -.03, round: 0, tt: 0, tb: 0, tg: 0, press: 1 },
    B: { open: .20, wide: .05, round: 0, tt: 1, tb: .7, tg: 0, press: 0 }, C: { open: .48, wide: .02, round: 0, tt: .9, tb: 0, tg: .5, press: 0 },
    D: { open: .92, wide: -.02, round: .08, tt: .9, tb: 0, tg: .75, press: 0 }, E: { open: .50, wide: -.17, round: .5, tt: .5, tb: 0, tg: .5, press: 0 },
    F: { open: .26, wide: -.36, round: 1, tt: 0, tb: 0, tg: .2, press: 0 }, G: { open: .14, wide: .02, round: 0, tt: 1.6, tb: 0, tg: 0, press: 0, bite: 1 },
    H: { open: .42, wide: .02, round: 0, tt: .9, tb: 0, tg: 1.5, press: 0 }
  };
  const mk = Object.keys(MOUTH.X);
  function mixMouth(list) { const o = { bite: 0 }; mk.forEach(k => o[k] = 0); let W = 0; list.forEach(([n, w]) => { W += w; for (const k in o) o[k] += (MOUTH[n][k] || 0) * w; }); for (const k in o) o[k] /= W || 1; return o; }
  /* Lip sync: average the letters around time t with a window of about one syllable part,
     which gives the overlap a real mouth has, and drop flickers too short to be seen. */
  function lipsync(cues, minHold = .06) {
    const c = []; for (const q of cues) { const s = q.start, v = q.value; if (c.length && (s - c[c.length - 1].s < minHold) && v !== 'A' && c[c.length - 1].v !== 'A') { if (c[c.length - 1].v === 'B') c[c.length - 1].v = v; continue; } if (!c.length || c[c.length - 1].v !== v) c.push({ s, v }); }
    return (t, loud) => { const Q = E.SPEECH || {}, win = Q.window ?? .055, L = []; t += Q.lead ?? .02;
      for (let i = 0; i < c.length; i++) { const a = c[i].s, b = i + 1 < c.length ? c[i + 1].s : 1e9; if (b < t - win || a > t + win) continue; const F = x => { x = clamp((x - t) / win, -1, 1); return x * .75 - x * x * x * .25; }; L.push([c[i].v, Math.max(1e-6, F(b) - F(a)) * (c[i].v === 'A' ? 1.8 : 1)]); }
      const m = mixMouth(L.length ? L : [['X', 1]]);
      // the letter gives the shape, the loudness gives the size: loud vowels open wide, quiet ones barely
      if (loud !== undefined) { const g = lerp(Q.floor ?? .5, 1.6, clamp(loud * 1.5)) * (Q.gain ?? 1); m.open = clamp(m.open * g); }
      return m; };
  }
  function spline(ctx, pts, move = true) { // Catmull-Rom through points
    if (move) ctx.moveTo(pts[0][0], pts[0][1]); else ctx.lineTo(pts[0][0], pts[0][1]);
    for (let i = 0; i < pts.length - 1; i++) { const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
      ctx.bezierCurveTo(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6, p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1]); }
  }
  const NEUTRAL = { browL: 0, browR: 0, browIn: 0, furrow: 0, lidL: 0, lidR: 0, squint: 0, smile: 0, sad: 0 };
  const EXPRESSIONS = {
    neutral: {}, curious: { browL: .7, browR: .25, lidL: -.12, lidR: -.05 }, thinking: { browIn: -.35, furrow: .5, squint: .35, lidL: .12, lidR: .12 },
    surprised: { browL: 1, browR: 1, browIn: .4, lidL: -.4, lidR: -.4 }, happy: { smile: 1, squint: .55, browL: .25, browR: .25 }, worried: { browIn: .9, browL: -.05, browR: -.05, sad: .5, furrow: .3 },
    determined: { browIn: -.8, furrow: .8, squint: .3, browL: -.3, browR: -.3 }, sad: { browIn: 1, browL: -.25, browR: -.25, lidL: .3, lidR: .3, sad: 1 }
  };
  const mixExpr = (a, b, t) => { const o = {}; const A = { ...NEUTRAL, ...(typeof a === 'string' ? EXPRESSIONS[a] : a) }, B = { ...NEUTRAL, ...(typeof b === 'string' ? EXPRESSIONS[b] : b) }; for (const k in NEUTRAL) o[k] = lerp(A[k], B[k], t); return o; };

  /* Draw the live face. Every coordinate is in head pixels relative to the neck anchor, then
     goes through `toScreen`, which includes tilt, camera and the small depth shifts. */
  function drawFace(ctx, vs, L, st, C, toScreen, k) {
    const A = vs.v[L.a], B = vs.v[L.b], t = L.t, P = (p, q) => [lerp(p[0] - A.anchor[0], q[0] - B.anchor[0], t), lerp(p[1] - A.anchor[1], q[1] - B.anchor[1], t)], PA = (a, b) => a.map((p, i) => P(p, b[i]));
    const ex = { ...NEUTRAL, ...st.expr }, S = pts => pts.map(toScreen);
    const poly = (pts, col) => { ctx.beginPath(); S(pts).forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); ctx.fillStyle = col; ctx.fill(); };
    const ribbon = (pts, w0, wm, w1, col) => { const q = S(pts), n = q.length, N = 28, at = u => { const f = u * (n - 1), i = Math.min(n - 2, Math.floor(f)), s = f - i, p0 = q[Math.max(0, i - 1)], p1 = q[i], p2 = q[i + 1], p3 = q[Math.min(n - 1, i + 2)]; const h = (a, b, c, d) => .5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s * s * s); return [h(p0[0], p1[0], p2[0], p3[0]), h(p0[1], p1[1], p2[1], p3[1])]; };
      const l = [], r = []; for (let i = 0; i <= N; i++) { const u = i / N, a = at(Math.max(0, u - .02)), b = at(Math.min(1, u + .02)), p = at(u), d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, w = (u < .5 ? lerp(w0, wm, Math.sin(u * Math.PI)) : lerp(w1, wm, Math.sin(u * Math.PI))) * k / 2; l.push([p[0] - (b[1] - a[1]) / d * w, p[1] + (b[0] - a[0]) / d * w]); r.push([p[0] + (b[1] - a[1]) / d * w, p[1] - (b[0] - a[0]) / d * w]); }
      ctx.beginPath(); l.concat(r.reverse()).forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); ctx.fillStyle = col; ctx.fill(); };
    const bez = (up, n = 24) => { const o = []; for (let j = 0; j <= n; j++) { const f = j / n * (up.length - 1), i = Math.min(up.length - 2, Math.floor(f)), s = f - i, p0 = up[Math.max(0, i - 1)], p1 = up[i], p2 = up[i + 1], p3 = up[Math.min(up.length - 1, i + 2)]; const h = (a, b, c, d) => .5 * (2 * b + (c - a) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (3 * b - a - 3 * c + d) * s * s * s); o.push([h(p0[0], p1[0], p2[0], p3[0]), h(p0[1], p1[1], p2[1], p3[1])]); } return o; };
    // --- eyes
    for (const side of ['R', 'L']) {
      const a = A['eye' + side], b = B['eye' + side], vis = lerp(a.vis ?? 1, b.vis ?? 1, t); const show = smooth((vis - .3) / .35); if (show <= .01) continue;
      ctx.save(); ctx.globalAlpha *= show;
      const up0 = bez(PA(a.up, b.up)), lo0 = bez(PA(a.lo, b.lo)), blink = clamp(st.blink), lid = ex['lid' + side] + clamp(-st.gaze[1]) * .3 /* the upper lid goes down with the eye */;
      const n = up0.length - 1, sq = ex.squint * .16;
      // open 1 = as drawn. The upper lid travels almost all the way, the lower lid lifts a little.
      const cover = clamp(blink + lid * (1 - blink), -.45, 1);
      const arc = i => Math.sin(Math.PI * i / n);
      const up = up0.map((p, i) => cover >= 0 ? [p[0], lerp(p[1], lerp(p[1], lo0[i][1], .9) + 3 * arc(i), cover)] : [p[0], p[1] + cover * 26 * arc(i)]);
      const lo = lo0.map((p, i) => [p[0], lerp(p[1], up0[i][1], (sq + blink * .08) * arc(i))]);
      const eye = up.concat(lo.slice().reverse());
      const skinTop = up0.map((p, i) => [p[0], p[1] - (15 + 12 * arc(i)) * (1 - .25 * blink)]);
      // lid skin first, so a blink closes over the eye instead of fading it
      poly(skinTop.concat(up.slice().reverse()), C.lid);
      poly(eye, C.sclera);
      ctx.save(); ctx.beginPath(); S(eye).forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); ctx.clip();
      const ir = P(a.iris, b.iris), rx = lerp(a.iris[2], b.iris[2], t), ry = lerp(a.iris[3], b.iris[3], t), W = Math.abs(up0[n][0] - up0[0][0]);
      const gx = st.gaze[0] * W * .24, gy = -st.gaze[1] * 15, c = toScreen([ir[0] + gx, ir[1] + gy]), e1 = toScreen([ir[0] + gx + 10, ir[1] + gy]), rot = Math.atan2(e1[1] - c[1], Math.abs(e1[0] - c[0]));
      const el = (dx, dy, x, y, col) => { const q = toScreen([ir[0] + gx + dx, ir[1] + gy + dy]); ctx.beginPath(); ctx.ellipse(q[0], q[1], Math.max(.1, x * k), Math.max(.1, y * k), rot, 0, 7); ctx.fillStyle = col; ctx.fill(); };
      el(0, 0, rx, ry, C.ink); el(0, 1, rx * .86, ry * .88, C.irisDark); el(0, 7, rx * .72, ry * .62, C.iris); el(0, 0, rx * .42, ry * .44, '#0b0504');
      // shadow the upper lid throws on the eyeball
      poly(up.concat(up.map((p, i) => [p[0], p[1] + 11 * arc(i) + 2]).reverse()), 'rgba(40,18,14,.45)');
      el(-rx * .34, -ry * .30, rx * .20, ry * .20, '#fffaf0');
      ctx.restore();
      ribbon(up0.map((p, i) => [p[0], p[1] - (13 + 8 * arc(i)) * (1 - .45 * blink)]).filter((_, i) => i > 2 && i < n - 1), 1, 5, 1, C.skinDark);
      ribbon(up, 7, 13 - 3 * blink, 6, C.ink);                                    // lash line
      const o0 = up[0], o1 = up[2]; ribbon([o1, o0, [o0[0] + (o0[0] - o1[0]) * .9, o0[1] + 7 - 6 * blink]], 8, 6, 1, C.ink); // outer lash tail
      ribbon(lo.filter((_, i) => i > 1), 1, 4, 5, C.skinDark);
      ctx.restore();
    }
    // --- brows
    for (const side of ['R', 'L']) {
      const a = A['brow' + side], b = B['brow' + side], vis = lerp(A['eye' + side].vis ?? 1, B['eye' + side].vis ?? 1, t), show = smooth((vis - .3) / .35); if (show <= .01) continue;
      const q = PA(a, b), inward = [0, .33, .67, 1, 1, .67, .33, 0], dir = side === 'L' ? 1 : -1, up = ex['brow' + side], w = (q[3][0] - q[0][0]) * dir;
      const rise = ((q[3][1] + q[4][1]) - (q[0][1] + q[7][1])) / 2, calm = (ex.rest || 0) * clamp((rise - 6) / 30, -.85, 0) * (1 - .75 * (L.a === 'profile' ? 1 : L.b === 'profile' ? t : 0)) /* many drawings have brows that rise toward the nose: that reads as worry all the time */;
      const m = q.map((p, i) => [p[0] + dir * ex.furrow * 12 * inward[i] * clamp(w / 200), p[1] - up * (26 + 10 * Math.sin(inward[i] * Math.PI)) - (ex.browIn + calm) * 30 * Math.pow(inward[i], 1.5) + (st.blink || 0) * 3]);
      ctx.save(); ctx.globalAlpha *= show; const s = S(m); ctx.beginPath(); spline(ctx, s.slice(0, 4)); spline(ctx, s.slice(4), false); ctx.closePath(); ctx.fillStyle = C.brow; ctx.fill();
      ctx.clip(); ribbon([m[1], m[2], m[3]].map((p, i) => [p[0], p[1] + 9]), 1, 7, 1, C.browLight || '#4d352b'); ctx.restore();
      if (ex.furrow > .15 && side === 'L') { const f = m[3]; ribbon([[f[0] + 14, f[1] + 2], [f[0] + 17, f[1] + 20], [f[0] + 12, f[1] + 40]], 1, 5 * ex.furrow, 1, C.skinDark); }
    }
    // --- mouth
    const ma = A.mouth, mb = B.mouth, m = st.mouth; let l = P(ma.L, mb.L), r = P(ma.R, mb.R); const top = PA(ma.top, mb.top), bot = PA(ma.bot, mb.bot), jaw = m.open * 72;
    const prof = L.a === 'profile' ? 1 : clamp(L.b === 'profile' ? t : 0), cx = lerp((l[0] + r[0]) / 2, r[0], prof), shrink = 1 + m.wide + ex.smile * .10 - ex.sad * .04;
    const sx = p => [cx + (p[0] - cx) * shrink + (1 - Math.abs(p[0] - cx) / 200) * 0, p[1]];
    const cr = ex.smile * -16 + ex.sad * 11; l = sx([l[0], l[1] + cr + jaw * .16]); r = sx([r[0], r[1] + cr * (1 - prof) + jaw * .16 * (1 - prof) + jaw * .1 * prof]);
    const seam = u => { const y = lerp(l[1], r[1], u), c = Math.sin(Math.PI * u); return [lerp(l[0], r[0], u), y - (cr * .9) * c]; };
    const lipU = -5 * m.round - m.open * 7, N = 14, upIn = [], loIn = [], mid0 = P(ma.top[2], mb.top[2])[1], thin = 1 - .35 * m.press;
    for (let i = 0; i <= N; i++) { const u = i / N, c = Math.pow(Math.sin(Math.PI * Math.min(1, lerp(u, u * .62, prof))), lerp(.72, .5, m.round)), s = seam(u); upIn.push([s[0], s[1] + lipU * c - jaw * .10 * c]); loIn.push([s[0], s[1] + (jaw * .86) * c - 1]); }
    const topO = top.map(p => { const q = sx(p); return [q[0], q[1] + lipU * .8 + cr * .35 + 6 * m.press + ex.smile * 4]; });
    const cavity = upIn.concat(loIn.slice().reverse());
    const lowLift = m.bite ? -7 * m.bite : 0, botO = bot.map(p => { const q = sx(p); return [q[0], q[1] + jaw * .86 + cr * .25 + 3 * m.round + lowLift - 5 * m.press]; });
    // lower lip
    poly(bez([l].concat(botO, [r]), 30).concat(loIn.slice().reverse()), C.lipBot);
    if (m.open > .02) {
      poly(cavity, C.cavity); ctx.save(); ctx.beginPath(); S(cavity).forEach((p, i) => i ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1])); ctx.closePath(); ctx.clip();
      const H = jaw * .96, ins = (u, d) => { const i = clamp(u) * N, j = Math.min(N - 1, Math.floor(i)), f = i - j; return E.lerpP(d[j], d[j + 1], f); }, strip = (d, h, u0, u1, col) => { const e = []; for (let i = 0; i <= 10; i++) { const u = lerp(u0, u1, i / 10), p = ins(u, d); e.push(p); } poly(e.concat(e.map((p, i) => [p[0], p[1] + h * Math.pow(Math.sin(Math.PI * (.12 + .76 * i / 10)), .4)]).reverse()), col); };
      if (m.tg > .05) { const c = ins(.5 + .06 * prof, loIn), W = Math.abs(r[0] - l[0]) * .33, th = H * .30 * Math.min(m.tg, 1.6), e = []; for (let i = 0; i <= 16; i++) { const a = Math.PI + Math.PI * i / 16; e.push([c[0] + Math.cos(a) * W, c[1] + 6 + Math.sin(a) * th]); } poly(e.concat([[c[0] + W, c[1] + 30], [c[0] - W, c[1] + 30]]), C.tongue); }
      if (m.tt > .05) strip(upIn, Math.min(H * .62, 15) * Math.min(1.3, m.tt), .08, lerp(.92, 1, prof), C.teeth);
      if (m.tb > .05) strip(loIn.map(p => [p[0], p[1]]), -Math.min(H * .36, 9) * m.tb, .14, lerp(.86, 1, prof), C.teethShade || '#dccfbc');
      ctx.restore();
    }
    poly(bez([l].concat(topO, [r]), 30).concat(upIn.slice().reverse()), C.lipTop);
    if (m.bite > .3) strip2();
    function strip2() { const e = []; for (let i = 3; i <= N - 3; i++) e.push([upIn[i][0], upIn[i][1]]); poly(e.concat(e.map(p => [p[0], p[1] + 9 * m.bite]).reverse()), C.teeth); }
    ribbon(upIn, 6 + 2 * ex.smile, m.open > .05 ? 7 : 6, prof > .5 ? 7 : 6, C.lipLine || '#3a1512');
    if (m.open > .06) ribbon(loIn.slice(1, N), 1, 4, 1, C.lipLine || '#3a1512');
    if (ex.smile > .3) [l, r].forEach((p, i) => { if (i && prof > .4) return; const d = i ? 1 : -1; ribbon([[p[0] + d * 8, p[1] - 14], [p[0] + d * 17, p[1]], [p[0] + d * 10, p[1] + 14]], 1, 5 * ex.smile, 1, C.skinDark); });
    return { jaw };
  }
  Object.assign(E, { ViewSet, MOUTH, mixMouth, lipsync, EXPRESSIONS, mixExpr, drawFace });
})(window);
