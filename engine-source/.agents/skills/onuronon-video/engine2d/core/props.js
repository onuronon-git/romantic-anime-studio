/* Engine2D props: things people can hold. Real solid shapes in cm, so they look right from every side, in the hand and on a table.
   A new thing: E.PROPS.name = E.thing({ kind, r, hh, c }, draw). See docs/SCENES.md. */
(function (g) {
  const E = g.Engine2D, { V, lerp, clamp, smooth } = E, INK = '#170c08', TAU = Math.PI * 2;
  const hull = E.hull, poly = pts => { const p = new Path2D(); pts.forEach((q, i) => i ? p.lineTo(q[0], q[1]) : p.moveTo(q[0], q[1])); p.closePath(); return p; };
  const inked = (c, p, fill, k, w = .34) => { c.lineJoin = 'round'; c.strokeStyle = INK; c.lineWidth = w * 2 * k; c.stroke(p); c.fillStyle = fill; c.fill(p); };
  const area = q => q.reduce((s, a, i) => { const b = q[(i + 1) % q.length]; return s + a[0] * b[1] - b[0] * a[1]; }, 0);
  const ring = (P, y, r, n = 28) => Array.from({ length: n }, (_, i) => P(Math.cos(i / n * TAU) * r, y, Math.sin(i / n * TAU) * r));
  /* A turned shape: prof = [[height, radius], ...] from bottom to top. */
  function lathe(c, P, k, prof, col, { ink = .34, alpha = 1 } = {}) {
    const R = prof.map(([y, r]) => ring(P, y, Math.max(.05, r))), all = new Path2D(); for (let i = 1; i < R.length; i++) all.addPath(poly(hull([...R[i - 1], ...R[i]])));
    c.lineJoin = 'round'; if (ink) { c.strokeStyle = INK; c.lineWidth = ink * 2 * k; c.stroke(all); } c.save(); c.globalAlpha *= alpha; c.fillStyle = col.shade; c.fill(all); c.clip(all);
    const w = Math.max(...prof.map(p => p[1])) * k; c.translate(-.34 * w, -.12 * w); c.fillStyle = col.base; c.fill(all); if (col.light) { c.translate(-.95 * w, 0); c.fillStyle = col.light; c.globalAlpha *= .8; c.fill(all); } c.restore(); return R;
  }
  function lid(c, pts, fill, k, w = .26) { inked(c, poly(pts), fill, k, w); }
  function faces(c, P, k, h, cols, at = [0, 0, 0]) { // a box, half sizes h; cols: { top, side, end, bottom }
    const Q = (x, y, z) => P(at[0] + x * h[0], at[1] + y * h[1], at[2] + z * h[2]), F = [['bottom', [[-1, -1, -1], [1, -1, -1], [1, -1, 1], [-1, -1, 1]]], ['top', [[-1, 1, 1], [1, 1, 1], [1, 1, -1], [-1, 1, -1]]], ['side', [[-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]]], ['back', [[1, -1, -1], [-1, -1, -1], [-1, 1, -1], [1, 1, -1]]], ['end', [[1, -1, 1], [1, -1, -1], [1, 1, -1], [1, 1, 1]]], ['spine', [[-1, -1, -1], [-1, -1, 1], [-1, 1, 1], [-1, 1, -1]]]];
    const out = {}; for (const [n, v] of F) { const q = v.map(p => Q(...p)); if (area(q) < 0) { out[n] = q; inked(c, poly(q), cols[n] || cols.side, k, .3); } } return out;
  }
  /* writing on a flat face: q = [origin, end of the x side, end of the y side] in picture points, drawn in cm */
  function sheet(c, o, x, y, w, h, fn) { c.save(); c.transform((x[0] - o[0]) / w, (x[1] - o[1]) / w, (y[0] - o[0]) / h, (y[1] - o[1]) / h, o[0], o[1]); fn(w, h); c.restore(); }
  function write(c, w, h, text, size, ink = '#2a1c14', shown = 1) { // text, or only lines that look like writing. shown = how much of it is written already
    if (shown <= 0) return;
    c.fillStyle = c.strokeStyle = ink; if (text) { const T = String(text).split('\n'); let s = Math.min(size || 9, h * .72 / T.length); c.font = `italic ${s}px Georgia, serif`; const m = Math.max(...T.map(q => c.measureText(q).width)); if (m > w * .84) { s *= w * .84 / m; c.font = `italic ${s}px Georgia, serif`; } c.textAlign = 'center'; c.textBaseline = 'middle'; T.forEach((q, i) => { const f = clamp((shown * T.length - i) / .9), y = h / 2 + (i - (T.length - 1) / 2) * Math.max(s * 1.25, h * .7 / T.length); if (f <= 0) return; c.save(); if (f < 1) { c.beginPath(); c.rect(0, y - s, w * (.08 + .84 * f), 2 * s); c.clip(); } c.fillText(q, w / 2, y); c.restore(); }); return; }
    c.lineWidth = .16; for (let y = h * .16, i = 0; y < h * .88; y += .95, i++) { c.beginPath(); const e = w * (i % 5 === 4 ? .55 : .88); for (let x = w * .12; x < e; x += .32) { const v = y + Math.sin(x * 5.1 + i * 2) * .13 + Math.sin(x * 2.3 + i) * .1; x === w * .12 ? c.moveTo(x, v) : c.lineTo(x, v); } c.stroke(); }
  }
  /* spec: kind = how a hand takes it ('round', 'upright', 'flat', 'thin'), r = usual size, hh(r) = half height when it stands or lies, w(r) = half depth of a flat thing */
  function thing(spec, draw) {
    const f = (c, r) => { const P = (x, y, z) => [x * r / spec.r, -y * r / spec.r * .94 + z * r / spec.r * .34]; draw(c, P, r / spec.r, { r: spec.r }); }; f.kind = spec.kind; f.r = spec.r; f.hh = spec.hh; f.w = spec.w; f.solid = draw; return f;
  }
  const PROPS = E.PROPS = E.PROPS || {};
  const apple = { base: '#d84032', shade: '#a32820' };
  PROPS.apple = Object.assign((c, r) => { c.lineJoin = 'round'; const b = new Path2D('M0,-.72C.5,-1.12 1.12,-.72 1.03,0C.96,.68 .48,1.1 0,.92C-.48,1.1 -.96,.68 -1.03,0C-1.12,-.72 -.5,-1.12 0,-.72Z'); c.scale(r, r); c.lineWidth = .2; c.strokeStyle = '#180706'; c.stroke(b); c.fillStyle = apple.shade; c.fill(b); c.save(); c.clip(b); c.fillStyle = apple.base; c.beginPath(); c.arc(.26, -.24, .95, 0, 7); c.fill(); c.fillStyle = '#ffb08c'; c.beginPath(); c.ellipse(.48, -.42, .22, .32, -.7, 0, 7); c.fill(); c.restore(); c.lineWidth = .16; c.strokeStyle = '#2a160c'; c.beginPath(); c.moveTo(0, -.7); c.quadraticCurveTo(.05, -1.1, .22, -1.28); c.stroke(); }, { kind: 'round', r: 4.2, hh: r => r * .95 });
  PROPS.ball = Object.assign((c, r) => { c.fillStyle = '#160d0a'; c.beginPath(); c.arc(0, 0, r * 1.1, 0, 7); c.fill(); c.fillStyle = '#7d8b98'; c.beginPath(); c.arc(0, 0, r, 0, 7); c.fill(); c.save(); c.clip(); c.fillStyle = '#b7c4cf'; c.beginPath(); c.arc(r * .25, -r * .3, r * .85, 0, 7); c.fill(); c.restore(); }, { kind: 'round', r: 4, hh: r => r });
  /* r = half its height; it lies flat. "open": true shows two pages, "text" writes on them */
  PROPS.book = thing({ kind: 'flat', r: 9, hh: () => 1.3, w: r => r * .72 }, (c, P, k, o) => {
    const L = o.r, W = L * .72, cover = o.color || '#7a2a20', page = '#e8dcc0';
    if (o.open) { for (const s of [-1, 1]) { const q = [P(0, .5, -W), P(s * L * 1.45, 1.1, -W), P(s * L * 1.45, 1.1, W), P(0, .5, W)], b = [P(0, -.6, -W - .5), P(s * L * 1.5, 0, -W - .5), P(s * L * 1.5, 0, W + .5), P(0, -.6, W + .5)]; inked(c, poly(b), cover, k); inked(c, poly(q), s < 0 ? '#dccfae' : page, k, .22); if ((area(s < 0 ? [...q].reverse() : q) > 0)) { const a = s < 0 ? [q[1], q[0], q[2]] : [q[0], q[1], q[3]]; sheet(c, a[0], a[1], a[2], L * 1.45, 2 * W, (w, h) => write(c, w, h, s > 0 ? o.text : '', 0)); } } return; }
    const f = faces(c, P, k, [L, 1.3, W], { top: cover, bottom: cover, side: page, end: page, back: '#5c1f18', spine: page }), T = f.top; if (T) { sheet(c, T[3], T[2], T[0], 2 * L, 2 * W, (w, h) => { c.strokeStyle = '#c79a4a'; c.lineWidth = .3; c.strokeRect(1, 1, w - 2, h - 2); if (o.text) write(c, w, h, o.text, 4, '#e2bd6c'); }); }
    c.strokeStyle = cover; c.lineWidth = .5 * k; c.lineJoin = 'round'; for (const n of ['side', 'end', 'spine']) if (f[n]) { const q = f[n]; for (const [a, b] of [[0, 1], [3, 2]]) { c.beginPath(); c.moveTo(q[a][0], q[a][1]); c.lineTo(q[b][0], q[b][1]); c.stroke(); } }
  });
  PROPS.paper = thing({ kind: 'flat', r: 11, hh: () => .3, w: r => r * .7 }, (c, P, k, o) => {
    const L = o.r, W = L * .7, n = 8, row = (z, d = 0) => Array.from({ length: n + 1 }, (_, i) => { const x = (i / n * 2 - 1) * L; return P(x, d + .5 * Math.cos(x / L * 2.2), z); }), a = row(-W), b = row(W), q = poly([...a, ...[...b].reverse()]); inked(c, q, o.color || '#efe5cc', k, .24);
    if (area([a[0], a[n], b[n], b[0]]) > 0) sheet(c, a[0], a[n], b[0], 2 * L, 2 * W, (w, h) => o.maths && E.maths ? E.maths.page(c, w, h, o, o.shown?.t ?? 1e6) : write(c, w, h, o.text, 9, o.ink, o.shown ?? 1));
  });
  PROPS.cup = thing({ kind: 'upright', r: 3.8, hh: r => r * 1.15 }, (c, P, k, o) => {
    const r = o.r, h = r * 1.15, col = { base: o.color || '#e6ded0', shade: '#a99f92', light: '#fbf7ee' }; c.lineCap = 'round'; const E1 = Array.from({ length: 13 }, (_, i) => { const a = -1.35 + i / 12 * 2.7; return P(-r * .8 - Math.cos(a) * r * .75, Math.sin(a) * h * .62, 0); }); for (const [cl, w] of [[INK, 1.5], [col.base, .85]]) { c.strokeStyle = cl; c.lineWidth = w * k; c.beginPath(); E1.forEach((q, i) => i ? c.lineTo(...q) : c.moveTo(...q)); c.stroke(); }
    const R = lathe(c, P, k, [[-h, r * .62], [-h * .8, r * .78], [h * .1, r * .95], [h, r]], col), top = ring(P, h, r); if (area(top) < 0) { lid(c, top, '#8f8578', k); c.save(); c.clip(poly(top)); c.fillStyle = o.fill || '#5a3420'; c.fill(poly(ring(P, h * .68, r * .97))); c.restore(); }
  });
  PROPS.candle = thing({ kind: 'upright', r: 2.4, hh: r => r * 3.2 }, (c, P, k, o) => {
    const r = o.r, h = r * 3.2; lathe(c, P, k, [[-h, r * 1.9], [-h * .93, r * 1.9]], { base: '#b98a3c', shade: '#7c5720', light: '#e0b867' }); lathe(c, P, k, [[-h * .93, r * .8], [h * .55, r * .72]], { base: '#ece0c4', shade: '#b8a583', light: '#fff8e2' }); const t = P(0, h * .55, 0), f = P(0, h, 0), w = r * .5 * k, u = [f[0] - t[0], f[1] - t[1]];
    c.save(); c.globalCompositeOperation = 'lighter'; const m = [t[0] + u[0] * .5, t[1] + u[1] * .5], G = c.createRadialGradient(m[0], m[1], 0, m[0], m[1], r * 6 * k); G.addColorStop(0, 'rgba(255,190,90,.5)'); G.addColorStop(1, 'rgba(255,150,40,0)'); c.fillStyle = G; c.fillRect(m[0] - r * 6 * k, m[1] - r * 6 * k, r * 12 * k, r * 12 * k); c.restore();
    for (const [s, cl] of [[1, '#ff9d2e'], [.6, '#ffe59a']]) { c.fillStyle = cl; c.beginPath(); c.moveTo(t[0], t[1]); c.quadraticCurveTo(t[0] + w * 1.5 * s, t[1] + u[1] * .3, t[0] + u[0] * s, t[1] + u[1] * s); c.quadraticCurveTo(t[0] - w * 1.5 * s, t[1] + u[1] * .3, t[0], t[1]); c.fill(); }
  });
  PROPS.flask = thing({ kind: 'upright', r: 2.1, hh: r => r * 4.4 }, (c, P, k, o) => {
    const r = o.r, h = r * 4.4, glass = [[-h, r * 2.5], [-h * .9, r * 2.7], [-h * .1, r * .95], [h * .9, r * .9], [h, r * 1.15]]; lathe(c, P, k, glass, { base: '#a9c4cc', shade: '#7596a2', light: '#dcecef' }); lathe(c, P, k, [[-h * .97, r * 2.42], [-h * .88, r * 2.5], [-h * .5, r * 1.85]], { base: o.fill || '#3f9a72', shade: '#2a6b50', light: '#79c79e' }, { ink: 0 }); const T = ring(P, h, r * 1.15); if (area(T) < 0) lid(c, T, '#cfe0e4', k);
  });
  PROPS.bulb = thing({ kind: 'upright', r: 1.9, hh: r => r * 3 }, (c, P, k, o) => {
    const r = o.r, h = r * 3, on = o.on !== false; lathe(c, P, k, [[-h, r * .5], [-h * .92, r * .9], [-h * .35, r * .95]], { base: '#a9a091', shade: '#6d665b', light: '#ded6c6' });
    if (on) { const m = P(0, h * .35, 0); c.save(); c.globalCompositeOperation = 'lighter'; const G = c.createRadialGradient(m[0], m[1], 0, m[0], m[1], r * 7 * k); G.addColorStop(0, 'rgba(255,214,120,.6)'); G.addColorStop(1, 'rgba(255,180,60,0)'); c.fillStyle = G; c.fillRect(m[0] - r * 7 * k, m[1] - r * 7 * k, r * 14 * k, r * 14 * k); c.restore(); }
    const prof = [[-h * .35, .95], [-h * .15, 1.15], [h * .1, 1.75], [h * .4, 2.05], [h * .7, 1.75], [h * .9, 1.1], [h, .3]].map(q => [q[0], q[1] * r]); lathe(c, P, k, prof, on ? { base: '#ffe9ae', shade: '#f2c25c', light: '#fffbe8' } : { base: '#b9ccd2', shade: '#8ba4ac', light: '#e6f0f2' });
    c.strokeStyle = on ? '#fff' : '#4a4038'; c.lineWidth = .22 * k; c.beginPath(); [[-.45, -.3], [-.45, .25], [-.15, .45], [.15, .25], [.45, .45], [.45, -.3]].forEach((q, i) => { const p = P(q[0] * r, q[1] * h, 0); i ? c.lineTo(...p) : c.moveTo(...p); }); c.stroke();
  });
  PROPS.magnifier = thing({ kind: 'upright', r: 1.3, hh: r => r * 7 }, (c, P, k, o) => {
    const r = o.r, h = r * 7; lathe(c, P, k, [[-h, r * .9], [-h * .9, r], [-h * .1, r * .7]], { base: '#6d4629', shade: '#3d2415', light: '#a5764a' }); const R = r * 3.6, y = h * .45, a = Array.from({ length: 36 }, (_, i) => P(Math.cos(i / 36 * TAU) * R, y + Math.sin(i / 36 * TAU) * R, 0)), p = poly(a);
    c.save(); c.globalAlpha *= .42; c.fillStyle = '#cfe6ee'; c.fill(p); c.restore(); c.lineJoin = 'round'; for (const [cl, w] of [[INK, 1.5], ['#c79a4a', .85]]) { c.strokeStyle = cl; c.lineWidth = w * k; c.stroke(p); } c.save(); c.clip(p); c.globalAlpha *= .6; c.strokeStyle = '#fff'; c.lineWidth = .7 * k; const s = P(-R * .5, y + R * .15, 0), e = P(-R * .05, y + R * .62, 0); c.beginPath(); c.moveTo(...s); c.lineTo(...e); c.stroke(); c.restore();
  });
  /* the point is at the lower end, the hand holds it a little above */
  PROPS.quill = thing({ kind: 'thin', r: 11, hh: () => .5 }, (c, P, k, o) => {
    const r = o.r, a = P(0, -r * .42, 0), b = P(0, r * 2.15, 0), from = o.from ? clamp((o.from + r * .42) / (r * 2.57)) : 0, n = [-(b[1] - a[1]), b[0] - a[0]], l = Math.hypot(...n) || 1, u = [n[0] / l, n[1] / l], at = (q, s) => [lerp(a[0], b[0], q) + u[0] * s * k, lerp(a[1], b[1], q) + u[1] * s * k], F = [[.4, 0], [.47, 1.3], [.62, 2], [.8, 2.1], [.93, 1.5], [1, .1], [.9, -1.0], [.7, -1.5], [.5, -1.05]].map(q => at(...q)); inked(c, poly(F), o.color || '#eee8dc', k, .24); c.strokeStyle = '#b9b0a0'; c.lineWidth = .16 * k; for (let q = .48; q < .92; q += .05) { c.beginPath(); c.moveTo(...at(q, 0)); c.lineTo(...at(q + .07, 1.4)); c.moveTo(...at(q, 0)); c.lineTo(...at(q + .06, -.95)); c.stroke(); }
    c.lineCap = 'round'; for (const [cl, w] of [[INK, .8], ['#d9ceb4', .36]]) { c.strokeStyle = cl; c.lineWidth = w * k; c.beginPath(); c.moveTo(...at(from, 0)); c.lineTo(...at(.94, 0)); c.stroke(); } if (from) return; c.strokeStyle = INK; c.lineWidth = .5 * k; c.beginPath(); c.moveTo(...a); c.lineTo(...at(.05, 0)); c.stroke();
  });
  PROPS.chalk = thing({ kind: 'thin', r: 4, hh: () => .5 }, (c, P, k, o) => { // the point is at the lower end
    const a = P(0, -o.r * .55, 0), b = P(0, o.r, 0); c.lineCap = 'round'; for (const [cl, w] of [[INK, 1.35], [o.color || '#f4f1e6', .95]]) { c.strokeStyle = cl; c.lineWidth = w * k; c.beginPath(); c.moveTo(...a); c.lineTo(...b); c.stroke(); }
  });
  PROPS.key = thing({ kind: 'thin', r: 5, hh: () => .5 }, (c, P, k, o) => {
    const r = o.r; c.lineCap = c.lineJoin = 'round'; const bow = Array.from({ length: 24 }, (_, i) => P(Math.cos(i / 24 * TAU) * 1.5, r * .45 + Math.sin(i / 24 * TAU) * 1.5, 0)), L = [[0, r * .1], [0, -r]], T = [[[0, -r * .95], [1.3, -r * .95]], [[0, -r * .7], [1.1, -r * .7]]]; for (const [cl, w] of [[INK, 1.25], [o.color || '#c79a4a', .65]]) { c.strokeStyle = cl; c.lineWidth = w * k; c.stroke(poly(bow)); for (const s of [L, ...T]) { c.beginPath(); s.forEach((q, i) => { const p = P(q[0], q[1], 0); i ? c.lineTo(...p) : c.moveTo(...p); }); c.stroke(); } }
  });
  /* ---- how things sit in a hand: middle of the thing in hand cm [toward the thumb, along the fingers, out of the palm] ---- */
  /* a sponge with a wooden back, for boards */
  PROPS.sponge = Object.assign(() => {}, { solid(c, P, k, it) { const r = it.r, X = r * 1.5, Y = r * .8, box = (z0, z1, col) => { const C = [[-X, -Y], [X, -Y], [X, Y], [-X, Y]], F = [[...C.map(p => [...p, z1])], ...[0, 1, 2, 3].map(i => [[...C[i], z0], [...C[(i + 1) % 4], z0], [...C[(i + 1) % 4], z1], [...C[i], z1]]), [...C.map(p => [...p, z0])]]; for (const f of F.map(f => f.map(p => P(...p))).filter(f => f.reduce((s, p, i) => { const q = f[(i + 1) % 4]; return s + p[0] * q[1] - q[0] * p[1]; }, 0) !== 0)) { c.beginPath(); f.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath(); c.fillStyle = col; c.strokeStyle = '#180c08'; c.lineWidth = .5 * k; c.lineJoin = 'round'; c.fill(); c.stroke(); } }; const near = P(0, 0, 1)[2] > P(0, 0, -1)[2]; for (const [a, b, col] of near ? [[-r * .7, 0, '#b98a4e'], [0, r * .7, '#8c8f86']] : [[0, r * .7, '#8c8f86'], [-r * .7, 0, '#b98a4e']]) box(a, b, col); }, r: 4.2 });
  const kindOf = it => PROPS[it.is]?.kind || 'round', rOf = it => it.r || PROPS[it.is]?.r || 4, halfOf = it => (PROPS[it.is]?.hh || (r => r * .95))(rOf(it));
  const seatOf = it => { const r = rOf(it), K = kindOf(it); return K === 'flat' ? [0, 5.2 + (PROPS[it.is].w?.(r) || r * .7), 1 + halfOf(it)] : K === 'upright' ? [0, 7.2, r * (it.is === 'magnifier' ? .8 : .9) + .9] : K === 'thin' ? E.pinchPoint() : [0, 7.2, r + .9]; };
  /* Palm and finger directions for taking, carrying and giving. m = 1 for the right hand, -1 for the left. */
  const HANDS = { round: null, upright: { pick: m => ({ palm: [m, 0, .1], aim: [0, -.05, 1] }), hold: m => ({ palm: [m, .12, 0], aim: [.12 * m, .1, 1] }), give: m => ({ palm: [m, .1, 0], aim: [0, .05, 1] }) }, flat: { pick: m => ({ palm: [0, 1, .02], aim: [0, 0, 1] }), hold: m => ({ palm: [.12 * m, 1, -.2], aim: [.1 * m, .15, 1] }), give: m => ({ palm: [0, 1, 0], aim: [0, 0, 1] }) }, thin: { pick: m => ({ palm: [.35 * m, -1, -.3], aim: [0, -.6, 1] }), hold: m => ({ palm: [m, -.25, -.1], aim: [.2 * m, .25, 1] }), give: m => ({ palm: [m, -.2, 0], aim: [0, .1, 1] }) } };
  /* Draw a thing. P0(world point) gives a picture point, at = its middle, fr = { yaw, tip: how far a thin thing has turned from lying (0) to upright in the hand (1) } */
  function drawThing(c, it, P0, at, k, fr = {}) {
    const f = PROPS[it.is], r = rOf(it); if (!f.solid) { const w = P0(at); c.save(); c.translate(w[0], w[1]); f(c, r * k); c.restore(); return; }
    let X; const a = (fr.yaw || 0) * Math.PI / 180, Z = [Math.sin(a), 0, Math.cos(a)]; X = [Math.cos(a), 0, -Math.sin(a)]; let ax = X, ay = [0, 1, 0], az = Z; if (f.kind === 'thin') { /* it lies flat, and in the hand it rises from the finger tips over the hand, whatever the hand does */ const s = smooth(fr.tip || 0), up = fr.axis || V.norm(V.add(V.mul(Z, -.5), [0, 1, 0])); ay = V.norm(V.mix(V.add(V.mul(Z, -1), [0, .03, 0]), up, s)); if (Math.abs(V.dot(X, ay)) > .97) X = [0, 0, 1]; az = V.norm(V.cross(X, ay)); ax = V.cross(ay, az); }
    c.save(); f.solid(c, (x, y, z) => P0([at[0] + ax[0] * x + ay[0] * y + az[0] * z, at[1] + ax[1] * x + ay[1] * y + az[1] * z, at[2] + ax[2] * x + ay[2] * y + az[2] * z]), k, { ...it, r, shown: fr.shown, from: fr.from }); c.restore();
  }
  /* how much of the writing on a paper is there at t: somebody may write it during the scene */
  const shownText = (o, t) => o.maths ? { t } : !o.writes ? 1 : o.writes.reduce((m, w) => Math.max(m, clamp((t - w.t0) / (w.t1 - w.t0))), 0);
  /* How a pen lies in a hand, in hand directions [toward the thumb, along the fingers, out of the palm]: it is held by the tips of thumb and index finger,
     rests in the fork between them and rises above the back of the hand. So it is right in every position of the hand. */
  E.PEN = V.norm([.13, -.46, -.88]); E.FORK = 7.6;      // cm from the finger tips to the fork
  E.penAxis = (arm, m) => V.norm(V.add(V.add(V.mul(V.cross(arm.d, arm.n), E.PEN[0] * m), V.mul(arm.d, E.PEN[1])), V.mul(arm.n, E.PEN[2])));      // m = 1 right hand, -1 left hand
  Object.assign(E, { shownText, thing, lathe, kindOf, rOf, halfOf, seatOf, gripHands: (it, use, m) => HANDS[kindOf(it)]?.[use](m), drawThing });
})(window);
