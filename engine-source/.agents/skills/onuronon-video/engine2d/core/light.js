/* Engine2D light: lamps that stand somewhere in the scene and light people, ground and landscape together.
   scene.json: "lights": { "ambient": [r,g,b], "list": [{ "kind": "fire|lamp|window|lightning|moon", "at": [x, y, z] in cm, "color": [r,g,b], "power": 1, "reach": 260, "times": [2, 5.2] }] }
   Idea from the older onuronon_studio_lighting.js (strongest lamp gives the lit side, inverse square, repeatable flicker), extended with real 3D places, flat shadow shapes and a light map for the landscape. */
(function (g) {
  const E = g.Engine2D, { clamp, lerp } = E;
  const KIND = { fire: { color: [1, .5, .16], power: 1.5, reach: 260, flicker: .3 }, lamp: { color: [1, .74, .42], power: 1, reach: 220, flicker: .05 }, window: { color: [.75, .86, 1], power: .9, reach: 420, flicker: 0 }, sun: { color: [1, .94, .78], power: .8, reach: 0, flicker: 0 }, moon: { color: [.5, .64, 1], power: .4, reach: 0, flicker: 0 }, lightning: { color: [.82, .9, 1], power: 1.5, reach: 0, flicker: 0 } };
  /* the double flash of a lightning, 0 to 1 */
  const flash = (t, T) => { let f = 0; for (const s of T || []) { const d = t - s; if (d >= 0 && d < .6) f = Math.max(f, d < .07 ? 1 - d * 5 : d < .11 ? .3 : Math.exp(-(d - .11) * 9)); } return f; };
  function rig(cfg) {
    const list = (cfg.list || []).map((l, i) => ({ ...KIND[l.kind], ...l, i })), amb = cfg.ambient || [.3, .34, .46];
    const now = t => list.map(l => ({ ...l, now: l.power * (l.times ? flash(t, l.times) : 1) * (l.flicker ? 1 + l.flicker * (.65 * E.noise(t * 6 + l.i * 9) + .35 * E.noise(t * 15 + l.i * 5)) : 1) }));
    /* Light on a person whose chest is at P, the way painted animation does it: all lamps together tint the whole figure, the strongest one decides which side is darker.
       A flash fills the whole sky, so it lights a person from above and all round, wherever the bolt is. */
    const soft = (c, k) => { const m = .3 * c[0] + .59 * c[1] + .11 * c[2]; return c.map(x => lerp(m, x, k)); };
    function on(P, t) {
      const q = now(t).map(l => { const v = l.times ? [.35 * Math.sign(l.at[0] - P[0] || 1) * 900, 700, 500] : [l.at[0] - P[0], l.at[1] - P[1], l.at[2] - P[2]], d = Math.hypot(...v), s = l.now * (l.reach ? 1 / (1 + (d / l.reach) ** 2) : 1); return { l, s, d, v: v.map(x => x / d), c: (l.times ? [.55, .74, 1] : soft(l.color, .6)).map(x => x * s * (l.times ? .62 : .78)) }; }).filter(x => x.s > .015).sort((a, b) => b.s - a.s), a = soft(amb, .75).map(x => x * 1.15);
      for (const x of q.slice(1)) x.c.forEach((c, i) => a[i] += c * .85); return { amb: a, key: q[0], flash: list.reduce((m, l) => l.times ? Math.max(m, flash(t, l.times)) : m, 0) };
    }
    return { now, on, amb, flash: t => list.reduce((m, l) => l.times ? Math.max(m, flash(t, l.times)) : m, 0) };
  }
  /* Settings for the character filter. Every lamp keeps its place, so the hand near the fire is brighter than the shoulder, and each part of the body is shaded round.
     P = chest in cm, C3 = the same spot in the picture (px, z = 0 at the middle of the body), k = px per cm, vol = Character.debug.volumes */
  function shade(o, k, C3, vol) {
    const x = o.key, v = x ? x.v : [.4, .8, .5], n = Math.hypot(v[0], v[1]) || 1, d = Math.min(x ? x.d : 6000, 6000) * k, reach = x && x.l.reach ? x.l.reach * k : 0, VA = new Float32Array(64), VB = new Float32Array(64), z0 = C3[2] || 0, back = clamp(.55 - v[2] * .6);
    vol.slice(0, 16).forEach((a, i) => { VA.set([a[0], a[1], a[2] - z0, a[3]], 4 * i); VB.set([a[4], a[5], a[6] - z0, a[7]], 4 * i); });
    return { uAmb: o.amb, uKey: x ? x.c : [0, 0, 0], uRim: x ? x.c.map(c => c * (.25 + back)) : [0, 0, 0], uPos: [C3[0] + v[0] * d, C3[1] - v[1] * d, v[2] * d, reach], uPos2: [reach ? (d / reach) ** 2 : 0, 0, 0, 0], uDir: [v[0] / n, -v[1] / n, 0, 0], uCtl: [Math.max(1.5, k * .75), .9 * o.flash, x && x.l.times ? .5 : .7, vol.length], uBox: [0, 0, 1, Math.max(1.5, k * 5)], uVA: VA, uVB: VB };
  }
  /* the picture of light for the landscape: dark where no lamp reaches, coloured and bright around lamps. Drawn small, multiplied over the picture. */
  function map(c, W, H, t, R, scr, horizonY) {
    const L = R.now(t), css = v => `rgb(${v.map(x => Math.round(255 * clamp(x))).join(',')})`, base = R.amb.slice(); for (const l of L) if (!l.reach) l.color.forEach((x, i) => base[i] += x * l.now * .62);
    c.globalCompositeOperation = 'source-over'; c.fillStyle = css(base); c.fillRect(0, 0, W, H); c.globalCompositeOperation = 'lighter';
    for (const l of L) if (l.dir) patch(c, l, scr);
    for (const l of L) if (l.reach) { const spot = (P, rx, ry, a) => { c.save(); c.translate(P[0], P[1]); c.scale(rx, ry); const q = c.createRadialGradient(0, 0, 0, 0, 0, 1), v = f => `rgba(${l.color.map(x => Math.round(255 * clamp(x))).join(',')},${clamp(a * f * l.now)})`; for (const [u, f] of [[0, 1], [.18, .8], [.4, .42], [.7, .12], [1, 0]]) q.addColorStop(u, v(f)); c.fillStyle = q; c.beginPath(); c.arc(0, 0, 1, 0, 7); c.fill(); c.restore(); };
      const G = scr(l.at[0], 0, l.at[2]), far = scr(l.at[0], 0, l.at[2] - l.reach), r = l.reach * 2.1 * G[2]; const soft = l.dir ? .3 : 1; spot(G, r, Math.max(12, (G[1] - far[1]) * 2.6), .52 * soft); const S = scr(...l.at); spot(S, r * .8, r * .8, l.dir ? .12 : .2); }
    c.globalCompositeOperation = 'source-over';
  }
  /* Light that falls through a window: the shape of its panes on the floor, and rays in the dusty air. */
  const hit = (l, x, y) => { const d = l.dir, u = y / -d[1]; return [l.at[0] + x + d[0] * u, 0, l.at[2] + d[2] * u]; };
  const panes = l => { const [w, h] = l.size, [nx, ny] = l.panes || [3, 4], o = []; for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) { const g = 3, x0 = -w / 2 + w * i / nx + g, x1 = -w / 2 + w * (i + 1) / nx - g, y0 = l.at[1] - h / 2 + h * j / ny + g, y1 = y0 + h / ny - 2 * g; o.push([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]); } return o; };
  const shape = (c, P) => { c.beginPath(); P.forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath(); c.fill(); };
  function patch(c, l, scr) { c.save(); c.filter = 'blur(1.2px)'; c.fillStyle = `rgba(${l.color.map(x => Math.round(255 * clamp(x))).join(',')},${clamp(.62 * l.now)})`; for (const q of panes(l)) shape(c, q.map(([x, y]) => scr(...hit(l, x, y)))); c.restore(); }
  function rays(c, W, H, t, R, scr) {
    c.setTransform(.25, 0, 0, .25, 0, 0); c.clearRect(0, 0, W, H); for (const l of R.now(t)) { if (!l.dir || l.rays === 0 || l.now < .02) continue; const [w, h] = l.size, a = (l.rays ?? 1) * l.now, col = l.color.map(x => Math.round(255 * clamp(x))).join(','), nx = (l.panes || [3])[0], y0 = l.at[1] - h / 2, y1 = l.at[1] + h / 2;
      c.save(); c.filter = 'blur(2.5px)'; for (let i = 0; i < nx; i++) { const xa = -w / 2 + w * i / nx + 3, xb = -w / 2 + w * (i + 1) / nx - 3, S = (x, y) => scr(l.at[0] + x, y, l.at[2]), F = (x, y) => scr(...hit(l, x, y)), A = S(xa, y1), B = F(xb, y0), q = c.createLinearGradient(A[0], A[1], B[0], B[1]), f = .11 * a * (1 + .15 * E.noise(t * .3 + i * 4)); q.addColorStop(0, `rgba(${col},${f * 1.3})`); q.addColorStop(.6, `rgba(${col},${f * .7})`); q.addColorStop(1, `rgba(${col},${f * .15})`); c.fillStyle = q; for (const y of [y0, (y0 + y1) / 2]) { const Y = y + h / 2 - 3; shape(c, [S(xa, Y), S(xb, Y), F(xb, Y), F(xb, y), F(xa, y), S(xa, y)]); } }
      c.restore(); for (let i = 0; i < 90; i++) { const u = E.hash(i + 3), v = E.hash(i + 60), k = (E.hash(i + 120) + t * (.012 + .012 * E.hash(i))) % 1, y = y0 + h * v, fl = y / -l.dir[1] * k, p = scr(l.at[0] + (u - .5) * w + l.dir[0] * fl + 5 * E.noise(t * .3 + i), y + l.dir[1] * fl + 4 * E.noise(t * .25 + i * 3), l.at[2] + l.dir[2] * fl); c.fillStyle = `rgba(${col},${clamp(.75 * a * Math.sin(Math.PI * k) * (.5 + .5 * E.noise(t * .8 + i * 2)))})`; c.beginPath(); c.arc(p[0], p[1], (.35 + .4 * E.hash(i + 7)) * p[2], 0, 7); c.fill(); } }
  }
  /* darkens and colours the landscape with the picture of light */
  function filter(P, map) { return P.Filter.from({ gl: { vertex: P.defaultFilterVert, fragment: `in vec2 vTextureCoord; out vec4 finalColor; uniform sampler2D uTexture; uniform sampler2D uMap; uniform highp vec4 uInputSize; void main(){ vec4 c=texture(uTexture,vTextureCoord); finalColor=vec4(c.rgb*texture(uMap,vTextureCoord*uInputSize.xy/vec2(1920.,1080.)).rgb,c.a); }`, name: 'e2d-map' }, resources: { uMap: map.source } }); }
  /* shadow of a standing person on the ground, thrown by each lamp to the right side and with the right length */
  const BODY = [[0, 10], [45, 12], [85, 17], [120, 20], [143, 21], [150, 7], [156, 8], [166, 10], [176, 8], [182, 1]];
  function cast(c, R, t, P, tall, scr, zMax) {
    for (const l of R.now(t)) { const dx = P[0] - l.at[0], dz = P[1] - l.at[2], d = Math.hypot(dx, dz) || 1, s = l.now * (l.reach ? 1 / (1 + (d / l.reach) ** 2) : 1); if (s < .06) continue; const u = [dx / d, dz / d], A = [], B = [];
      for (const [h0, w] of BODY) { const h = h0 * tall / 182, far = Math.min(420, h / Math.max(6, l.at[1] - h) * d); let x = P[0] + u[0] * far, z = P[1] + u[1] * far; if (z > zMax) break; const f = 1 + far / d * .5; A.push(scr(x - u[1] * w * f, 0, z + u[0] * w * f)); B.push(scr(x + u[1] * w * f, 0, z - u[0] * w * f)); if (far >= 420) break; }
      if (A.length < 2) continue; c.fillStyle = `rgba(3,3,8,${Math.min(.72, .75 * s)})`; c.beginPath(); [...A, ...B.reverse()].forEach((p, i) => i ? c.lineTo(p[0], p[1]) : c.moveTo(p[0], p[1])); c.closePath(); c.fill(); }
  }
  /* flames, drawn around the foot of the fire */
  function fire(c, x, y, k, t, size = 60) {
    c.save(); c.translate(x, y); c.scale(k, k); c.lineCap = 'round'; const R = size * 3.2 * (1 + .06 * E.noise(t * 6)), q = c.createRadialGradient(0, -size * .4, 0, 0, -size * .4, R); q.addColorStop(0, 'rgba(255,150,60,.5)'); q.addColorStop(.3, 'rgba(255,110,40,.17)'); q.addColorStop(1, 'rgba(255,90,30,0)'); c.fillStyle = q; c.fillRect(-R, -R - size, 2 * R, 2 * R);
    for (const [a, b, w] of [[-26, 24, 9], [-20, 28, 8], [-29, 12, 7]]) { c.strokeStyle = '#0d0706'; c.lineWidth = w + 2; c.beginPath(); c.moveTo(a, a < -24 ? 0 : -9); c.lineTo(b, a < -24 ? -9 : 0); c.stroke(); c.strokeStyle = '#3a2015'; c.lineWidth = w; c.stroke(); }
    for (const [col, f, n] of [['#c9341a', 1, 7], ['#f47a20', .74, 6], ['#ffc247', .48, 5], ['#fff3bd', .24, 3]]) { c.fillStyle = col; for (let i = 0; i < n; i++) { const u = n > 1 ? i / (n - 1) * 2 - 1 : 0, h = size * f * (1 - .4 * u * u) * (.8 + .62 * E.noise(t * 3.4 + i * 7.3 + f * 20)), w = size * .17 * (.6 + f * .5), X = u * size * .3 * f, s = (E.noise(t * 2.6 + i * 3.1) * .32 - u * .2) * size * f; c.beginPath(); c.moveTo(X - w, -4); c.bezierCurveTo(X - w * 1.3, -h * .45, X - w * .1 + s * .4, -h * .6, X + s, -h - 4); c.bezierCurveTo(X + w * .5 + s * .3, -h * .62, X + w * 1.4, -h * .4, X + w, -4); c.quadraticCurveTo(X, 5, X - w, -4); c.fill(); } }
    for (let i = 0; i < 16; i++) { const u = (t * (.35 + .3 * E.hash(i)) + E.hash(i + 40)) % 1; c.fillStyle = `rgba(255,${170 + 60 * E.hash(i) | 0},90,${1 - u})`; c.beginPath(); c.arc((E.hash(i + 9) - .5) * size * .7 + E.noise(t * 1.4 + i) * 26 * u, -size * .4 - u * size * 2.1, 1.1 * (1 - u * .5), 0, 7); c.fill(); }
    c.restore();
  }
  E.light = { rig, shade, map, rays, filter, cast, fire, flash, KIND };
})(window);
