/* Engine2D close-up from above: a camera that looks down on a table. Used by shots with "angle" (degrees down, 90 = straight from above).
   It draws the table top, the things on it with their shadows, and the arms that reach in, as real solid shapes seen from there. */
(function (g) {
  const E = g.Engine2D, { V, clamp, smooth } = E, RAD = Math.PI / 180, DIST = 150;
  /* o: { W, H, at, cm, angle, turn, time, things: [[name, thing]], tables, actors, lights(point) -> colour, hold(ctx, item, actor, moment, scr, k) } */
  function closeup(c, t, o) {
    const { W, H, at: P, cm } = o, a = o.angle * RAD, b = (o.turn || 0) * RAD, k = H / cm, X = [Math.cos(b), 0, -Math.sin(b)], Z = [Math.sin(b) * Math.cos(a), Math.sin(a), Math.cos(b) * Math.cos(a)], Y = [-Math.sin(b) * Math.sin(a), Math.cos(a), -Math.cos(b) * Math.sin(a)];
    const see = p => { const v = V.sub(p, P), f = DIST / Math.max(20, DIST - V.dot(v, Z)); return [W / 2 + V.dot(v, X) * k * f, H / 2 - V.dot(v, Y) * k * f, f * k]; };
    const path = L => { c.beginPath(); L.forEach((q, i) => { const s = see(q); i ? c.lineTo(s[0], s[1]) : c.moveTo(s[0], s[1]); }); c.closePath(); };
    c.setTransform(1, 0, 0, 1, 0, 0); c.fillStyle = o.floor || '#241610'; c.fillRect(0, 0, W, H);
    /* the table: wood with grain and joints, its edge, and the shadow it throws on the floor */
    for (const T of o.tables) { const r = T.r || 28, h = T.height, ring = (y, q, n = 72) => Array.from({ length: n }, (_, i) => [T.at[0] + q * Math.cos(i / n * 2 * Math.PI), y, T.at[1] + q * Math.sin(i / n * 2 * Math.PI)]); c.lineJoin = 'round';
      path(ring(h - 9, r * 1.12)); c.fillStyle = 'rgba(6,3,3,.55)'; c.fill(); path(ring(h - 4, r)); c.fillStyle = '#331c10'; c.fill(); c.strokeStyle = '#120806'; c.lineWidth = .9 * k; c.stroke(); path(ring(h, r)); c.fillStyle = T.top || '#7a5032'; c.fill(); c.save(); c.clip();
      for (let i = -Math.ceil(r / 13); i <= r / 13; i++) { const z = i * 13, s = E.hash(i * 3.7 + 9); path([[T.at[0] - r, h, T.at[1] + z], [T.at[0] + r, h, T.at[1] + z], [T.at[0] + r, h, T.at[1] + z + 13], [T.at[0] - r, h, T.at[1] + z + 13]]); c.fillStyle = s > .5 ? `rgba(30,12,4,${.05 + .14 * s})` : `rgba(255,190,120,${.03 + .1 * s})`; c.fill(); c.strokeStyle = 'rgba(28,12,5,.75)'; c.lineWidth = .22 * k; c.stroke();
        c.lineWidth = .12 * k; c.strokeStyle = 'rgba(40,18,8,.42)'; for (let j = 0; j < 4; j++) { const z0 = T.at[1] + z + 2 + j * 3 + E.hash(i * 9 + j) * 1.5; c.beginPath(); for (let x = -r; x <= r; x += 3) { const q = see([T.at[0] + x, h, z0 + Math.sin(x * .09 + i * 2 + j) * .9 + Math.sin(x * .031 + j * 3) * 1.1]); x === -r ? c.moveTo(q[0], q[1]) : c.lineTo(q[0], q[1]); } c.stroke(); } }
      c.restore(); path(ring(h, r)); c.lineWidth = .6 * k; c.strokeStyle = '#120806'; c.stroke(); }
    const S = o.shadow || [.5, -.35], top = o.tables[0]?.height ?? P[1] - 1, lay = q => see([q[0] + S[0] * (q[1] - top), top + .05, q[2] + S[1] * (q[1] - top)]);
    const list = o.things.map(([n, q, at, yaw, shown]) => ({ n, q, at, yaw, shown, d: V.dot(V.sub(at, P), Z) + (E.kindOf(q) === 'flat' ? -40 : 0) })).sort((p, q) => p.d - q.d);
    for (const { q, at, yaw, shown } of list) { // shadow: the outline of the thing laid down on the table
      const r = E.rOf(q), hh = E.halfOf(q), K = E.kindOf(q), w = K === 'flat' ? E.PROPS[q.is].w(r) : 0, y = yaw * RAD, L = []; if (K === 'flat') for (const e of [-1, 1]) for (const [x, z] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) L.push(lay([at[0] + x * r * Math.cos(y) + z * w * Math.sin(y), at[1] + e * hh, at[2] - x * r * Math.sin(y) + z * w * Math.cos(y)])); else if (K !== 'thin') for (const e of [-1, 0, 1]) for (let i = 0; i < 16; i++) L.push(lay([at[0] + Math.cos(i / 8 * Math.PI) * r, at[1] + e * hh, at[2] + Math.sin(i / 8 * Math.PI) * r]));
      if (L.length) { const B = E.hull(L.map(q => [q[0], q[1]])); c.beginPath(); B.forEach((q, i) => i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])); c.closePath(); c.fillStyle = 'rgba(14,5,3,.42)'; c.fill(); } }
    for (const { q, at, yaw, shown } of list) E.drawThing(c, q, see, at, k, { yaw, shown });
    /* arms: the same arm as in every other picture, seen from this camera */
    for (const { a: act, m } of o.actors) { const arms = act.char.debug.arms, y = m.state.yaw * RAD, world = p => [m.X + p[0] * Math.cos(y) + p[2] * Math.sin(y), p[1], m.Z - p[0] * Math.sin(y) + p[2] * Math.cos(y)], scr = p => see(world(p)); scr.depthDir = [Z[0] * Math.cos(y) - Z[2] * Math.sin(y), Z[1], Z[0] * Math.sin(y) + Z[2] * Math.cos(y)];
      for (const s of ['R', 'L']) { const A = arms[s], hand = world(V.add(A.wrist, V.mul(A.d, 8))); if (Math.hypot(hand[0] - P[0], hand[2] - P[2]) > 60 || Math.abs(hand[1] - P[1]) > 45) continue;
        const L = [A.elbow, V.mix(A.elbow, A.wrist, .5), A.wrist, V.add(A.wrist, V.mul(A.d, 9)), V.add(A.wrist, V.mul(A.d, 15))].map(q => lay(world(q))); c.save(); c.lineCap = c.lineJoin = 'round'; c.strokeStyle = 'rgba(14,5,3,.36)'; c.lineWidth = 7.5 * k; c.beginPath(); L.forEach((q, i) => i ? c.lineTo(q[0], q[1]) : c.moveTo(q[0], q[1])); c.stroke(); c.restore();
        const f = see(hand)[2], it = act.items.find(i => i.side === s && t >= i.grab && (!i.drop || t < i.drop)); const z = act.size || 1, own = z === 1 ? A : { ...A, sh: V.mul(A.sh, 1 / z), elbow: V.mul(A.elbow, 1 / z), wrist: V.mul(A.wrist, 1 / z) }, so = z === 1 ? scr : Object.assign(p => scr(V.mul(p, z)), { depthDir: scr.depthDir }); act.char.arm(c, { ...own }, so, f * z, [-.6, -.7], { held: it ? [{ hand: s, item: z === 1 ? it : { ...it, r: E.rOf(it) / z }, draw: (ctx, at, kk, from) => o.hold(ctx, it, act, m, scr, f, from) }] : [] }, false); } }
    /* the light of the place: one tint for everything, darker toward the edges */
    const L = o.light || [1, 1, 1], G = c.createRadialGradient(W * .46, H * .42, H * .1, W / 2, H / 2, H * 1.05), q = m => `rgb(${L.map(v => Math.round(255 * clamp(v * m))).join(',')})`; G.addColorStop(0, q(1.12)); G.addColorStop(.6, q(.86)); G.addColorStop(1, q(.42)); c.save(); c.globalCompositeOperation = 'multiply'; c.fillStyle = G; c.fillRect(0, 0, W, H); c.restore();
    for (const { q, at } of list) if (q.is === 'candle' || (q.is === 'bulb' && q.on !== false)) { const s = see(at), R = 34 * k, G = c.createRadialGradient(s[0], s[1], 0, s[0], s[1], R); G.addColorStop(0, 'rgba(255,170,80,.34)'); G.addColorStop(1, 'rgba(255,140,40,0)'); c.save(); c.globalCompositeOperation = 'lighter'; c.fillStyle = G; c.fillRect(s[0] - R, s[1] - R, 2 * R, 2 * R); c.restore(); }
  }
  E.closeup = closeup;
})(window);
