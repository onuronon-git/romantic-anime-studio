/* Engine2D crowd: passers-by, groups that talk, an audience. The same people, clothes, hats and walk as the actors, moved by the physics: they see each other, the actors
   and the furniture in time, step aside, go round and come back to their way. In a group one talks, the others look and nod; people who meet look up, some greet.
   Same scene, same crowd: everything comes from "seed".
   scene.json: "crowd": { "n": 12, "people": ["clerk", "lady"], "area": [x0, x1, z0, z1], "walk": 0.5, "hats": 0.4, "face": "camera" }      or a list of such groups */
(function (g) {
  const E = g.Engine2D, { lerp, clamp } = E, RAD = Math.PI / 180, LOOP = 5.2;
  const MENS = ['bowler', 'fedora', 'tophat', 'cap'], LADY = ['straw', 'sunhat'], DYES = [[1, 1, 1], [.7, .82, 1], [1, .8, .66], [.78, .95, .74], [.66, .64, .68]];
  /* who stands or walks where. info: name -> { woman } ; busy = [x, z] of actors and furniture that must stay free */
  function plan(C, info, busy = [], span = [-420, 420]) {
    const out = [], worn = {}, groups = [].concat(C); groups.forEach((G, gi) => {
      let k = 0; const R = () => E.hash((G.seed ?? 1) * 61.7 + gi * 977 + (k++) * 3.917), pick = a => a[Math.floor(R() * a.length) % a.length], A = G.area || [span[0], span[1], -260, -90], n = G.n ?? 10, names = G.people?.length ? G.people : Object.keys(info), last = []; let left = n - Math.round(n * (G.walk ?? .5));
      const colour = w => { const r = Math.floor(R() * DYES.length); let b = r; for (let i = 0; i < DYES.length; i++) { const d = (r + i) % DYES.length; if ((worn[w + d] || 0) < (worn[w + b] || 0)) b = d; } worn[w + b] = (worn[w + b] || 0) + 1; return b; };      // nobody meets a double while another colour is free
      const who = () => { let w = pick(names); if (names.length > 1 && w === last.at(-1)) w = names[(names.indexOf(w) + 1) % names.length]; last.push(w); const hat = R() < (G.hats ?? .4) ? pick(G.hat ? [].concat(G.hat) : info[w]?.woman ? LADY : MENS) : null, wide = info[w]?.woman ? .935 : 1; return { who: w, hat, dye: colour(w), tone: .86 + .14 * R(), size: wide * (.96 + .08 * R()) }; };
      const spots = [...busy], clear = (x, z, d) => spots.every(p => Math.hypot(p[0] - x, (p[1] - z) * 1.6) > d), place = d => { let b = null; for (let i = 0; i < 40; i++) { const p = [lerp(A[0], A[1], R()), lerp(A[2], A[3], R())]; b = b || p; if (clear(p[0], p[1], d * (1 - i / 55))) { b = p; break; } } spots.push(b); return b; };
      const face = (x, z) => { const f = G.face; if (f === 'camera') return 0; if (f === 'away') return 180; if (typeof f === 'number') return f; return Array.isArray(f) ? Math.atan2(f[0] - x, f[1] - z) / RAD : null; };
      while (left > 0) { // people who stand: alone, or two and three together
        const set = face(0, 0) !== null, m = set ? 1 : Math.min(left, pick([1, 2, 2, 3])), [x, z] = place(m > 1 ? 150 : 62), turn = m > 1 ? 90 + (R() - .5) * 70 : 0; for (let i = 0; i < m; i++) { const a = turn + i * 360 / m, r = m > 2 ? 52 : m > 1 ? 44 : 0, px = x + Math.sin(a * RAD) * r, pz = z + Math.cos(a * RAD) * r, f = set ? face(px, pz) + (R() - .5) * 26 : m > 1 ? Math.atan2(x - px, z - pz) / RAD : (R() - .5) * 150; out.push({ ...who(), x: px, z: pz, yaw: f, mode: 'idle', talk: m > 1 ? 'g' + gi + '_' + left : null, off: R() * LOOP * 2, group: gi }); }
        left -= m; }
      for (let i = Math.round(n * (G.walk ?? .5)); i > 0; i--) { const deep = A[3] - A[2] > 220 && R() < .25, dir = R() < .5 ? -1 : 1, z = lerp(A[2], A[3], (i - .5 + (R() - .5) * .6) / Math.max(1, Math.round(n * (G.walk ?? .5)))), v = 86 + 30 * R(); out.push(deep ? { ...who(), x: lerp(A[0], A[1], R()), z0: A[2], z1: A[3], yaw: dir > 0 ? 0 : 180, mode: 'walk', dir, v, off: R(), group: gi } : { ...who(), x0: A[0] - 40, x1: A[1] + 40, z, yaw: 90 * dir, mode: 'walk', dir, v, off: R(), group: gi }); }
    });
    return out;
  }
  const PERSON = 23;
  /* The crowd as people of the physics (core/physics.js): they see each other, the actors and the furniture, step aside, go round and take their place again. */
  function agents(list, { actors = [], solids = [], T = 10, seed = 1 } = {}) {
    const A = list.map((p, i) => { const o = { id: 'c' + i, yaw: p.yaw, body: { r: PERSON * p.size } }; if (p.mode === 'walk') return { ...o, at: p.x0 === undefined ? [p.x, lerp(p.z0, p.z1, p.off)] : [lerp(p.x0, p.x1, p.off), p.z], speed: p.v, loop: p.x0 === undefined ? { axis: 'z', a: p.z0, b: p.z1, dir: p.dir, lane: p.x, turn: true } : { axis: 'x', a: p.x0, b: p.x1, dir: p.dir, lane: p.z } }; return { ...o, at: [p.x, p.z], group: p.talk }; });
    for (const a of actors) { const w = a.where(0); A.push({ id: 'actor ' + a.name, at: w, yaw: a.yaw(0), kin: t => { const q = a.where(t); return [q[0], q[1], a.yaw(t)]; } }); }
    return new E.Sim({ T, pre: 3, seed, agents: A, solids });
  }

  class Crowd {
    static async make(S, base, PIXI, app, { busy, span, actors = [], solids = [], T = 10 } = {}) {
      const c = new Crowd(), names = [...new Set([].concat(S).flatMap(G => G.people || []))]; Object.assign(c, { PIXI, app, char: {}, live: {} });
      for (const n of names) c.char[n] = await E.Character.load(`${base}/characters/${n}`, PIXI);
      c.list = plan(S, Object.fromEntries(names.map(n => [n, { woman: !!c.char[n].spec.cloth.skirt || c.char[n].spec.clothes?.figure === 'woman' }])), busy, span); c.sim = agents(c.list, { actors, solids, T }).run(); const M = c.people = {};
      c.list.forEach((p, i) => { p.m = M['c' + i] = E.mover(c.char[p.who], c.sim, 'c' + i, { seed: 7 + i * 3 }); }); if (c.list.length) E.mingle(M, T, { seed: ([].concat(S)[0].seed ?? 1) + 2, greet: .35 });
      // whoever stands alone looks at what happens; people who watch keep their eyes on it
      c.list.forEach((p, i) => { if (p.mode === 'walk' || p.talk) return; const F = [].concat(S)[p.group].face, m = p.m; if (Array.isArray(F)) m.look(-1, [F[0], 150, F[1]]); else if (F === undefined && actors.length) for (let t = 1 + 3 * E.hash(i); t < T; t += 5 + 4 * E.hash(i + t)) m.look(t, actors[i % actors.length], 2.2); }); return c;
    }
    /* each size of drawing has its own copy of a person's canvas; far people need only a small one */
    tool(n, k) { const [w, h, kk] = k > 2.4 ? [840, 1110, 4.6] : k > 1.15 ? [440, 580, 2.4] : [220, 290, 1.15], key = n + w; return [this.live[key] = this.live[key] || this.char[n].twin(w, h), w, h, kk]; }
    /* put everybody in the picture. scr(x, y, z) -> [x, y, px per cm]; light(x, z) -> [r, g, b]; blur(z) -> px; shadow = 2D canvas */
    draw(t, { ppl, scr, light, blur, shadow, W }) {
      const P = this.PIXI; for (const p of this.list) { const [x, z] = p.m.where(t), q = scr(x, 0, z), k = q[2] * p.size; if (!p.sprite) { p.sprite = new P.Sprite(); p.blur = new P.BlurFilter({ strength: 0, quality: 2 }); ppl.addChild(p.sprite); }
        const s = p.sprite; s.visible = z < 2000 && q[0] > -110 * k && q[0] < W + 110 * k; if (!s.visible) continue; const [c, w, h, top] = this.tool(p.who, k), kk = Math.min(top, Math.max(k, .5)); if (!p.rt || p.rt.width !== w) { p.rt?.destroy(true); p.rt = P.RenderTexture.create({ width: w, height: h }); s.texture = p.rt; } const key = 'big' + w, big = this[key] = this[key] || P.RenderTexture.create({ width: w, height: h, antialias: true }), copy = this['copy' + w] = this['copy' + w] || new P.Sprite(big);
        c.hat = p.hat; c.dye(DYES[p.dye]); const o = p.m.at(t); c.draw(o.state, { x: w / 2, y: h * .885, k: kk }); for (const [container, target] of [[c.root, big], [copy, p.rt]]) this.app.renderer.render({ container, target, clear: true, clearColor: [0, 0, 0, 0] });
        s.anchor.set(.5, .885); s.position.set(q[0], q[1]); s.scale.set(k / kk); s.zIndex = z; const l = light(x, z), cl = l.map(v => Math.round(clamp(v * p.tone) * 255)); s.tint = (cl[0] << 16) | (cl[1] << 8) | cl[2]; const b = blur(z); p.blur.strength = b; const f = b > .7 ? 1 : 0; if (p.soft !== f) { p.soft = f; s.filters = f ? [p.blur] : []; }
        if (shadow) { shadow.fillStyle = 'rgba(4,3,6,.5)'; shadow.beginPath(); shadow.ellipse(q[0], q[1], 27 * k, 4.6 * k, 0, 0, 7); shadow.fill(); } }
    }
  }
  /* proof that everybody has a place of their own: the deepest that two bodies, or a walking body and a thing, stand in each other, in cm */
  E.space = (A, crowd, solids, T) => { let w = { into: 0 }; const L = [...Object.values(A).map(a => ({ n: a.name, r: 20 * a.size, at: t => a.where(t), lead: 1, sits: E.track(a.sitK) })), ...(crowd ? crowd.list : []).map((p, i) => ({ n: 'crowd ' + i, r: PERSON * p.size, at: t => p.m.where(t) }))]; if (L.length + solids.length < 2) return null;
    for (let t = 0; t < T; t += 1 / 8) { const P = L.map(q => q.at(t)), Q = L.map(q => q.at(t + .05)); for (let i = 0; i < L.length; i++) { for (let j = i + 1; j < L.length; j++) { if (L[i].lead && L[j].lead) continue; const o = L[i].r + L[j].r - Math.hypot(P[i][0] - P[j][0], P[i][1] - P[j][1]); if (o > w.into) w = { into: o, a: L[i].n, b: L[j].n, t }; }
        if (Math.hypot(Q[i][0] - P[i][0], Q[i][1] - P[i][1]) > 2 && !(L[i].sits?.(t + .1) > .3)) for (const s of solids) { const o = s.r * .8 - Math.hypot(P[i][0] - s.at[0], P[i][1] - s.at[1]); if (o > w.into) w = { into: o, a: L[i].n, b: s.id, t }; } } } return w; };
  Object.assign(E, { Crowd, crowdPlan: plan, crowdAgents: agents });
})(window);
