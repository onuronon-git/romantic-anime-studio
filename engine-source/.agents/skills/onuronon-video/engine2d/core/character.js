/* Engine2D character: one skeleton in centimetres, drawn from any angle.
   Order: far arm + legs (ink) > torso drawing > neck > collar > head drawing > live face + near arm (ink). */
(function (g) {
  const E = g.Engine2D, { V, lerp, clamp, smooth } = E, RAD = Math.PI / 180, TILT = 7 * RAD;
    const loadImg = src => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => no(new Error('cannot load ' + src)); i.src = src; });
  /* Natural standing pose. Positions are in body space: x = character's left, y = up, z = forward. */
  const REST = {
    x: 0, y: 0, yaw: 0, headYaw: null, headPitch: 0, headRoll: 0, lean: 0, bend: 0, shrugR: 0, shrugL: 0, scale: 1,
    armR: { to: [-22.5, 78, 6], pole: [-.55, -.2, -1], hand: 'relaxed', palm: [.9, 0, -.3], aim: null },
    armL: { to: [22.5, 78, 6], pole: [.55, -.2, -1], hand: 'relaxed', palm: [-.9, 0, -.3], aim: null },
    footR: { at: [-9.5, 0, -1], turn: -14, lift: 0, pitch: 0 }, footL: { at: [9.5, 0, 2], turn: 16, lift: 0, pitch: 0 }, hip: [0, 0, 0],
    expr: 'neutral', gaze: [0, 0], blink: 0, mouth: { ...E.MOUTH.X }, hair: [0, 0], light: [-.6, -.8], held: null
  };
  /* years, height in cm (WHO, middle of boys and girls), body heights per head height, length of the legs for the trunk */
  const GROWTH = [[2, 87, 4.8, .8], [3, 95, 5, .83], [4, 103, 5.3, .86], [5, 110, 5.6, .88], [6, 116, 5.8, .9], [7, 122, 6, .92], [8, 128, 6.2, .94], [10, 138, 6.5, .97], [12, 149, 6.8, 1], [14, 160, 7.1, 1], [16, 168, 7.4, 1]];
  const arm = (a, b) => ({ ...a, ...(b || {}) });
  class Character {
    static async load(dir, P) {
      const file = await fetch(dir + '/character.json'); if (!file.ok) throw Error(`the character "${dir.split('/').pop()}" is not in this film. Add it with: python tools/new_film.py THIS_FILM --people ${dir.split('/').pop()}`); const spec = await file.json(), c = new Character(); c.spec = spec; c.dir = dir; c.P = P; c.img = {};
      const jobs = []; const parts = c.parts = Object.values(spec.head.views).every(v => v.over || v.back) ? ['head', 'neck', 'over'] : ['head', 'neck']; for (const v in spec.head.views) for (const p of parts) if (p !== 'over' || spec.head.views[v].over) jobs.push([p, v]); for (const v in spec.torso.views) for (const p of ['torso', 'torsofront']) jobs.push([p, v]);
      await Promise.all(jobs.map(async ([p, v]) => { c.img[p + '_' + v] = await loadImg(`${dir}/art/${p}_${v}.png`); }));
      c.build(); return c;
    }
    /* a second copy with its own canvas size; pictures and textures are shared */
    twin(w, h) { const c = this.copy(); c.build(); c.resize(w, h); return c; }
    copy() { const c = new Character(); c.spec = JSON.parse(JSON.stringify(this.spec)); if (this.own) c.spec.cloth = JSON.parse(JSON.stringify(this.own)); Object.assign(c, { dir: this.dir, P: this.P, img: this.img, parts: this.parts, z: this.z, K0: this.K0, kid: this.kid, headK: this.headK, eyeUp: this.eyeUp, wears: this.wears, look: this.look }); return c; }
    /* The same person with another body: { height: cm, age: years, coat, glasses, legs: 'short' }. An adult of another height is the same body, larger or smaller.
       A child is not a small adult: the younger, the larger the head for its height, the shorter the legs, the lower the eyes in the face, the smaller nose and jaw (growth tables, share of the head from 1/5 at three years to 1/7.5 at sixteen). */
    made(o = {}, plan) { /* plan: only to move and measure, nothing is painted */
      const a = o.age ?? (o.height && o.height < 142 ? E.track(GROWTH.map(q => [q[1], q[0]]))(o.height) : 99), G = i => E.track(GROWTH.map(q => [q[0], q[i]]))(a), young = a < 16, w = { glasses: o.glasses || null, coat: o.coat ? E.coatOf(o.coat) : null }; if (!young && !o.height && !w.glasses && !w.coat && !o.legs) return this;
      const c = plan ? Object.assign(Object.create(this), { spec: JSON.parse(JSON.stringify(this.spec)) }) : this.copy(), K0 = c.K0 = JSON.parse(JSON.stringify(c.spec.skeleton)), leg = young ? G(3) : 1, body = K0.neck[1] - (1 - leg) * (K0.thigh + K0.shin) + 2.4, HEAD = 22.5, share = 1 / G(2); c.headK = young ? body * share / (HEAD * (1 - share)) : 1; c.kid = young ? clamp((16 - a) / 9) : 0; K0.thigh *= leg; K0.shin *= leg;
      const own = young ? body + HEAD * c.headK : c.spec.heightCm, H = o.height || (young ? G(1) : c.spec.heightCm), z = c.z = H / own; c.spec.heightCm = H; c.eyeUp = (K0.neck[1] - K0.hip[1] + 12.8 * c.headK) * z; for (const [k, v] of Object.entries(K0)) c.spec.skeleton[k] = Array.isArray(v) ? v.map(q => q * z) : v * z; c.wears = w;
      if (o.legs === 'short' && c.spec.cloth.trousers) { const t = c.spec.cloth.trousers; Object.assign(c.spec.cloth.breeches, { base: t.base, shade: t.shade, light: t.light }); delete c.spec.cloth.trousers; }
      if (plan) return c; const img = { ...c.img }, paint = (n, f) => { const im = img[n], cv = document.createElement('canvas'), x = cv.getContext('2d', { willReadFrequently: true }); cv.width = cv.naturalWidth = im.naturalWidth; cv.height = cv.naturalHeight = im.naturalHeight; x.drawImage(im, 0, 0); const D = x.getImageData(0, 0, cv.width, cv.height); f(D.data); x.putImageData(D, 0, 0); img[n] = cv; }, rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
      if (c.kid) { const C = c.spec.head.colors, S = rgb(C.skin), D = [rgb(C.skinShade), rgb(C.skinDark)], m = .72 * c.kid; for (const n of Object.keys(img)) if (n.startsWith('head_')) paint(n, d => { for (let i = 0; i < d.length; i += 4) { if (!d[i + 3]) continue; let e = 1e9; for (const q of D) e = Math.min(e, Math.abs(d[i] - q[0]) + Math.abs(d[i + 1] - q[1]) + Math.abs(d[i + 2] - q[2])); const u = m * clamp((95 - e) / 45); if (u > 0) for (let j = 0; j < 3; j++) d[i + j] += (S[j] - d[i + j]) * u; } }); }      // full cheeks: the hollow shades of an old face go
      if (w.coat) { const SL = c.spec.cloth.sleeve, b = rgb(SL.base), t = rgb(w.coat.color), lum = q => q[0] * .3 + q[1] * .59 + q[2] * .11, lb = lum(b), hue = q => { const l = Math.max(1, lum(q)); return q.map(v => v / l); }, hb = hue(b), put = q => { const v = lum(q) / lb; return t.map(x => clamp(v < 1 ? x * (.25 + .75 * v) : x + (255 - x) * Math.min(1, (v - 1) * .5), 0, 255)); };
        for (const n of Object.keys(img)) if (n.startsWith('torso')) paint(n, d => { for (let i = 0; i < d.length; i += 4) { if (!d[i + 3]) continue; const q = [d[i], d[i + 1], d[i + 2]], l = lum(q); if (l < lb * .5 || l > lb * 1.75) continue; const h = hue(q), e = Math.abs(h[0] - hb[0]) + Math.abs(h[1] - hb[1]) + Math.abs(h[2] - hb[2]), u = clamp((.3 - e) / .1); if (u <= 0) continue; const p = put(q); for (let j = 0; j < 3; j++) d[i + j] += (p[j] - d[i + j]) * u; } });
        const hex = q => '#' + q.map(v => Math.round(v).toString(16).padStart(2, '0')).join(''); for (const k of ['base', 'shade', 'light', 'fold']) if (SL[k]) SL[k] = hex(put(rgb(SL[k]))); if (c.spec.cloth.cuff && w.coat.cuff !== false) c.spec.cloth.cuff.len = Math.min(c.spec.cloth.cuff.len, 1.6); }
      c.img = img; c.look = JSON.stringify([H, a, w, o.legs]); c.build(); return c;
    }
    /* the state of a person of another size in the 172 cm body that all drawings are made for */
    shrinkBy(st, z) {
      const m = q => q && q.map(v => v / z), o = { ...st }; for (const s of ['R', 'L']) { if (o['arm' + s]?.to) o['arm' + s] = { ...o['arm' + s], to: m(o['arm' + s].to) }; const f = o['foot' + s]; if (f) o['foot' + s] = { ...f, ...(f.at ? { at: m(f.at) } : {}), ...(f.lift ? { lift: f.lift / z } : {}) }; if (o['shrug' + s]) o['shrug' + s] /= z; }
      if (o.hip) o.hip = m(o.hip); if (o.breathe) o.breathe /= z; if (o.smear) o.smear = Object.fromEntries(Object.entries(o.smear).map(([s, L]) => [s, L.map(a => ({ ...a, to: m(a.to) }))])); if (o.held) o.held = [].concat(o.held).map(h => h.item ? { ...h, item: { ...h.item, r: E.rOf(h.item) / z } } : h); return o;
    }
    build() {
      const P = this.P, s = this.spec, size = p => n => [this.img[p + '_' + n].naturalWidth, this.img[p + '_' + n].naturalHeight];
      this.sets = { head: new E.ViewSet(s.head.views, .3, size('head')), neck: new E.ViewSet(s.head.views, .3, size('neck')), torso: new E.ViewSet(s.torso.views, .85, size('torso')) }; this.sets.torsofront = this.sets.torso; if (this.parts.includes('over')) this.sets.over = this.sets.head;
      this.fit = this.hatFit(); this.hat = s.hat || null; this.root = new P.Container(); this.mesh = {}; this.neckE = {}; for (const n of this.sets.head.names) this.neckE[n] = this.scanNeck(n);
      this.cvB = document.createElement('canvas'); this.cvF = document.createElement('canvas'); this.ctxB = this.cvB.getContext('2d'); this.ctxF = this.cvF.getContext('2d'); this.cvB.width = this.cvF.width = 1920; this.cvB.height = this.cvF.height = 1080;
      this.spB = new P.Sprite(P.Texture.from(this.cvB)); this.spF = new P.Sprite(P.Texture.from(this.cvF));
      this.root.addChild(this.spB); const over = !!this.sets.over;
      // a moustache needs the live face under it and the hands over it, so the face gets its own canvas then
      this.cvM = this.cvF; this.ctxM = this.ctxF; if (over) { this.cvM = document.createElement('canvas'); this.ctxM = this.cvM.getContext('2d'); this.cvM.width = 1920; this.cvM.height = 1080; this.spM = new P.Sprite(P.Texture.from(this.cvM)); }
      this.under = new P.Graphics();
      for (const p of ['torso', 'neck', 'torsofront', 'head'].concat(over ? ['over'] : [])) for (const v of this.sets[p].names) {
        if (p === 'neck' && v === this.sets.neck.names[0]) this.root.addChild(this.under);
        if (p === 'over' && v === this.sets.over.names[0]) this.root.addChild(this.spM);
        if (!this.img[p + '_' + v]) continue;      // no moustache on the back of a head
        const G = this.sets[p].g[v], geo = new P.MeshGeometry({ positions: new Float32Array(G.uv.length), uvs: G.uv, indices: G.idx }), tex = P.Texture.from(this.img[p + '_' + v]); tex.source.autoGenerateMipmaps = true; tex.source.scaleMode = 'linear';
        const m = new P.Mesh({ geometry: geo, texture: tex }); this.mesh[p + '_' + v] = m; this.root.addChild(m);
      }
      this.root.addChild(this.spF);
    }
    /* other clothes for a passer-by: every cloth colour times [r, g, b]. The skin, the hair and the white cuffs keep theirs. */
    dye(d) { if (String(d) === String(this.dyed || [1, 1, 1])) return; const own = this.own = this.own || JSON.parse(JSON.stringify(this.spec.cloth)), mix = q => typeof q === 'string' && /^#[0-9a-f]{6}$/i.test(q) ? '#' + [1, 3, 5].map((i, j) => Math.round(parseInt(q.slice(i, i + 2), 16) * d[j]).toString(16).padStart(2, '0')).join('') : q; this.dyed = d;
      for (const k of ['sleeve', 'breeches', 'trousers', 'skirt']) if (own[k]) for (const [a, v] of Object.entries(own[k])) if (a !== 'ink' && !(k === 'trousers' && own.skirt)) this.spec.cloth[k][a] = mix(v); const key = String(d), T = this.dyes = this.dyes || {}; for (const [m, tex] of T.own = T.own || Object.entries(this.mesh).filter(([k]) => k.startsWith('torso')).map(([k, m]) => [k, m.texture])) this.mesh[m].texture = key === '1,1,1' ? tex : (T[key + m] = T[key + m] || this.P.Texture.from(this.dyedArt(m, d))); }
    /* a coat in another colour, small, for people far away; the shirt and the collar stay white */
    dyedArt(k, d) { const im = this.img[k], q = Math.min(1, 420 / im.naturalHeight), cv = document.createElement('canvas'), c = cv.getContext('2d', { willReadFrequently: true }); cv.width = Math.round(im.naturalWidth * q); cv.height = Math.round(im.naturalHeight * q); c.imageSmoothingQuality = 'high'; c.drawImage(im, 0, 0, cv.width, cv.height); const D = c.getImageData(0, 0, cv.width, cv.height), a = D.data; for (let i = 0; i < a.length; i += 4) { const hi = Math.max(a[i], a[i + 1], a[i + 2]), lo = Math.min(a[i], a[i + 1], a[i + 2]), white = clamp((lo - 120) / 40) * clamp((70 - (hi - lo)) / 25); for (let j = 0; j < 3; j++) a[i + j] *= lerp(d[j], 1, white); } c.putImageData(D, 0, 0); return cv; }
    resize(w, h) { if (this.cvB.width === w && this.cvB.height === h) return; for (const s of this.spM ? ['B', 'F', 'M'] : ['B', 'F']) { this['cv' + s].width = w; this['cv' + s].height = h; const old = this['sp' + s].texture; this['sp' + s].texture = new this.P.Texture({ source: new this.P.CanvasSource({ resource: this['cv' + s] }) }); old.destroy(true); } }
    /* The head at the line where a hat sits, three fingers above the brows: half width, half depth, middle (forward) and height in cm. Measured on the drawings, thick hair counts only a little. */
    hatFit() {
      const V = this.spec.head.views, hk = 1 / this.spec.head.pxPerCm, F = V.front, S = V.profile || V[this.sets.head.names.find(n => V[n].yaw === 90)] || F, y = Math.round(F.lm.eyeL[1] - 4.1 / hk), row = n => { const im = this.img['head_' + n], cv = document.createElement('canvas'), c = cv.getContext('2d', { willReadFrequently: true }); cv.width = im.naturalWidth; cv.height = 1; c.drawImage(im, 0, -y); const d = c.getImageData(0, 0, cv.width, 1).data; let l = -1, r = 0; for (let x = 0; x < cv.width; x++) if (d[4 * x + 3] > 128) { if (l < 0) l = x; r = x; } return [(l - V[n].anchor[0]) * hk, (r - V[n].anchor[0]) * hk]; };
      const f = row('front'), p = row(S === F ? 'front' : 'profile'); return { a: clamp((f[1] - f[0]) / 2 - .3, 7.6, 9), b: clamp((p[1] - p[0]) / 2 - .3, 9.4, 10.8), z: (p[0] + p[1]) / 2, h: (F.anchor[1] - y) * hk };
    }
    /* the eyes in the head, cm from the pit of the neck: [half distance, height, forward], and where the ears are (forward) */
    eyes() { const V = this.spec.head.views, k = 1 / this.spec.head.pxPerCm, F = V.front, S = V.profile || F, x = Math.abs(F.lm.eyeR[0] - F.lm.eyeL[0]) / 2 * k, z = (S.lm.eyeL[0] - S.anchor[0]) * k; return { x, y: (F.anchor[1] - (F.lm.eyeL[1] + F.lm.eyeR[1]) / 2) * k, z: S === F ? 8 : z, ear: S === F ? 0 : (S.lm.earL[0] - S.anchor[0]) * k, wide: this.fit.a }; }
    /* Left and right side of the drawn neck, every 20 px from 300 above to 320 below the pit of the neck. `raw` ends where the drawing ends, `run` goes on in the same direction. */
    scanNeck(n) {
      const im = this.img['neck_' + n], cv = document.createElement('canvas'), c = cv.getContext('2d', { willReadFrequently: true }), [ax, ay] = this.spec.head.views[n].anchor, W = cv.width = im.naturalWidth; cv.height = im.naturalHeight; c.drawImage(im, 0, 0); const row = y => { if (y < 0 || y >= cv.height) return null; const d = c.getImageData(0, y, W, 1).data; let l = -1, r = -1; for (let x = 0; x < W; x++) if (d[4 * x + 3] > 128) { if (l < 0) l = x; r = x; } return l < 0 ? null : [l - ax, r - ax]; };
      const Y = Array.from({ length: 32 }, (_, i) => -300 + 20 * i), raw = Y.map(y => row(ay + y)), run = [], i0 = 15; run[i0] = raw[i0]; for (const d of [1, -1]) for (let i = i0 + d; i >= 0 && i < 32; i += d) run[i] = [0, 1].map(s => { const p = run[i - d][s], q = raw[i] && raw[i][s]; return q != null && Math.abs(q - p) < 34 && (d > 0 || Math.abs(q - run[i0][s]) < 40) ? q : p + (d > 0 ? (s ? 5 : -5) : 0); });
      const q = c.getImageData(Math.round(ax + (run[i0][0] + run[i0][1]) / 2) - 40, ay + 60, 80, 60).data, px = []; for (let i = 0; i < q.length; i += 4) if (q[i + 3] > 250) px.push([q[i] + q[i + 1] + q[i + 2], (q[i] << 16) | (q[i + 1] << 8) | q[i + 2]]); px.sort((a, b) => a[0] - b[0]);
      return { skin: px.length ? px[px.length >> 1][1] : 0, run, raw: raw.map((r, i) => i <= i0 ? run[i] : r ? [Math.max(r[0], run[i][0]), Math.min(r[1], run[i][1])] : null).map((r, i, a) => r || [run[i][0] * .5, run[i][1] * .5 - 40]) };
    }
    /* The two sides of the neck at height y (px, down) for a head or chest that looks at `yaw`. A neck is an oval column: measured from the front and from the side,
       every angle between follows from those two. Seen from the front it stands in the middle, also when the front drawing is a little off, or it would jump when the head passes the front. The drawings are fitted to it, so a neck never swells or jumps in a turn. */
    neckSides(yaw, y, kind) {
      const N = this.sets.head.names, up = Math.abs(yaw), a = up * RAD, sn = Math.sin(a), cs = Math.cos(a), F = this.neckRow(N[0], y, kind), S = this.neckRow(N.find(n => this.sets.head.v[n].yaw === 90) || N[N.length - 1], y, kind);
      const c = lerp((F[0] + F[1]) / 2 * smooth(Math.min(up, 180 - up) / 30) * Math.sign(cs || 1), (S[0] + S[1]) / 2, sn), w = Math.hypot((F[1] - F[0]) / 2 * cs, (S[1] - S[0]) / 2 * sn); return yaw < 0 ? [-c - w, w - c] : [c - w, c + w];
    }
    /* The foot of the neck inside the collar. Only on a chest seen from the side it must end where the drawing ends, or skin would stand out in front of the chest. */
    neckFoot(yaw, y) { const A = this.neckSides(yaw, y, 'run'), B = this.neckSides(yaw, y, 'raw'), w = smooth((Math.abs(yaw) - 60) / 25) * smooth((125 - Math.abs(yaw)) / 25); return [lerp(A[0], B[0], w), lerp(A[1], B[1], w)]; }
    neckRow(n, y, kind) { const u = clamp((y + 300) / 20, 0, 30.999), i = Math.floor(u), f = u - i, T = this.neckE[n][kind]; return [lerp(T[i][0], T[i + 1][0], f), lerp(T[i][1], T[i + 1][1], f)]; }
    /* Where the drawn neck really is: left and right side of every visible neck drawing, in cm from the pit of the neck. For the automatic check. */
    drawnNeck(state, up = 110) {
      const st = { ...REST, ...state }, o = this.debug.scr(this.spineOf(st)(this.spec.skeleton.neck)), k = this.debug.pxPerCm || 1, out = [];
      for (const n of this.sets.neck.names) {
        const m = this.mesh['neck_' + n]; if (!m.visible || m.alpha < .3) continue; const im = this.img['neck_' + n], [ax, ay] = this.spec.head.views[n].anchor, P = m.geometry.getBuffer('aPosition').data, i0 = Math.round((300 - up) / 20), e = this.neckE[n].run[i0], GX = 20, GY = 26;
        const at = x => { const u = clamp((ax + x) / im.naturalWidth, 0, .9999) * GX, v = clamp((ay - up) / im.naturalHeight, 0, .9999) * GY, i = Math.floor(u), j = Math.floor(v), f = u - i, h = v - j, q = (a, b) => P[2 * (b * (GX + 1) + a)]; return (lerp(lerp(q(i, j), q(i + 1, j), f), lerp(q(i, j + 1), q(i + 1, j + 1), f), h) - o[0]) / k; };
        out.push([at(e[0]), at(e[1])].sort((a, b) => a - b));
      }
      return out;
    }
    /* Everything above the hips follows the spine. */
    spineOf(st) {
      const z = this.z || 1, hipY = 88 * z, lean = st.lean * RAD, cy = Math.cos(st.yaw * RAD);
      return p => { let q = [p[0], p[1] - hipY, p[2]]; const w = clamp(q[1] / 45 / z); q = V.rotX(q, st.bend * RAD * w); q = V.rotZ(q, -lean * w * Math.sign(cy || 1)); return V.add([q[0], q[1] + hipY + (st.breathe || 0) * w, q[2]], st.hip); };
    }
    /* Bones of one arm in body space, without drawing. Used for drawing and for planning hand movement. */
    solveArm(state, side) {
      const st = { ...REST, ...state }, K = this.spec.skeleton, sg = side === 'R' ? -1 : 1, spine = this.spineOf(st), R0 = REST['arm' + side], a = arm(this.z && this.z !== 1 ? { ...R0, to: V.mul(R0.to, this.z) } : R0, st['arm' + side]);
      const sh = spine([sg * K.shoulder[0], K.shoulder[1] + (st['shrug' + side] || 0), K.shoulder[2] - sg * K.shoulder[0] * Math.sin((st.twist || 0) * RAD)]), r = E.reach(sh, a.free ? a.to : spine(a.to), K.upperArm, K.foreArm, a.pole);
      const F = E.forearmFrame(V.norm(V.sub(r.end, sh)), a.pole, V.norm(V.sub(r.end, r.mid)), side); return { side, a, sh, elbow: r.mid, wrist: r.end, frame: F };
    }
    /* The far arm belongs behind the legs when its hand is farther from the camera than the far thigh. A hand resting on the lap stays on top. */
    behindLegs(hand, thigh, drop, turned) { return turned && hand < thigh && drop > 25; }
    /* Numbers of one moment without drawing: what the motion check reads. Hundreds of times faster than a picture. */
    probe(state) {
      const st = { ...REST, ...state }, K = this.spec.skeleton, o = { arms: {}, mix: {} };
      for (const s of ['R', 'L']) { const A = this.solveArm(st, s), a = A.a, j = a.wrist || E.solveWrist(A.frame, a.palm, a.aim), W = E.wristPose(A.frame, j), p = E.getHandPose(a.hand), want = a.free ? a.to : this.spineOf(st)(a.to);
        o.arms[s] = { wrist: A.wrist, elbow: A.elbow, d: W.d, n: W.n, j, fingers: p.f.map(f => f[0] + f[1]), miss: V.len(V.sub(want, A.wrist)) }; }
      for (const [n, y] of [['head', Math.abs(st.headYaw ?? st.yaw)], ['torso', Math.abs(st.yaw)]]) { const L = this.sets[n].locate(y), f = this.sets[n].fade(L.t, .5, L.half); o.mix[n] = L.a === L.b ? 0 : Math.min(f.a, f.b) > .05 ? 1 : 0; }
      { const side = st.yaw >= 0 ? 'L' : 'R', sg = side === 'R' ? -1 : 1, a = st.yaw * RAD, z = p => p[2] * Math.cos(a) - p[0] * Math.sin(a), hip = V.add([sg * K.hip[0], K.hip[1], 0], st.hip || [0, 0, 0]), f = arm(REST['foot' + side], st['foot' + side]), kn = E.reach(hip, [f.at[0], f.at[1] + K.ankleH + f.lift, f.at[2]], K.thigh, K.shin, [sg * .22, 0, 1]).mid, hand = z(o.arms[side].wrist), thigh = z(V.mix(hip, kn, .5)), turned = Math.abs(st.yaw) > 12; o.farArm = { hand, thigh, drop: hip[1] - kn[1], yaw: Math.abs(st.yaw), behind: this.behindLegs(hand, thigh, hip[1] - kn[1], turned) }; }
      o.head = [st.headYaw ?? st.yaw, st.headPitch, st.headRoll]; o.body = st.yaw; o.whole = this.sets.head.names.some(n => this.sets.head.v[n].back); o.bend = st.bend; o.leg = K.hip[1]; o.blink = st.blink; o.open = st.mouth.open; o.feet = ['footR', 'footL'].map(f => arm(REST[f], st[f]).at); o.gap = Math.abs(o.feet[0][2] - o.feet[1][2]); return o;
    }
    /* Plan the hand for a whole scene. keys: [[time, { pose, palm, aim? }], ...] where palm and aim are directions in body space.
       Each key becomes wrist angles for the arm as it stands at that moment; between keys the angles move, never the directions.
       A pose changes straight from one key to the next, finger after finger. state(t) must return the body and arm (hand not needed).
       cuts: times of camera cuts; nothing swings across a cut. */
    handTrack(side, keys, state, { cuts = [], drag = .16 } = {}) {
      const K = keys.map(([t, h]) => { const A = this.solveArm(state(t), side); return { t, pose: h.pose, j: h.wrist || E.solveWrist(A.frame, h.palm, h.aim) }; });
      const wristAt = t => this.solveArm(state(t), side);
      return t => {
        let i = K.length - 1; while (i > 0 && t < K[i].t) i--; const a = K[i], b = K[Math.min(i + 1, K.length - 1)], u = b === a ? 1 : clamp((t - a.t) / (b.t - a.t)), e = E.EASE.human(u);
        const j = { tw: lerp(a.j.tw, b.j.tw, e), fx: lerp(a.j.fx, b.j.fx, e), dv: lerp(a.j.dv, b.j.dv, e) };
        // a loose wrist trails a little behind the arm
        const from = Math.max(0, ...cuts.filter(c => c <= t)), t1 = Math.max(from, t - .02), t0 = Math.max(from, t - .14);
        if (drag && t1 - t0 > .01) { const p = wristAt(t1), q = wristAt(t0), v = V.mul(V.sub(p.wrist, q.wrist), smooth((t - from) / .3) / (t1 - t0)), n = E.wristPose(p.frame, j).n; j.fx += 11 * Math.tanh(-V.dot(v, n) * drag / 11); }
        for (const k in j) j[k] = clamp(j[k], E.WRIST[k][0], E.WRIST[k][1]);
        return { hand: [a.pose, b.pose, u], wrist: j };
      };
    }
    /* cam.tilt = how far the lens looks down on this person, in radians (default 7 degrees; the moving camera of cinema.js sets it). */
    /* cam: {x, y, k} = screen position of the body-space origin on the floor, and pixels per cm */
    draw(state, cam) {
      if (this.z && this.z !== 1) { /* drawn in the 172 cm body, larger or smaller; what the others read afterwards is in real cm again */
        const z = this.z, K = this.spec.skeleton, s = q => p => q(V.mul(p, 1 / z)); this.z = 1; this.spec.skeleton = this.K0; this.zNow = z; try { this.draw(this.shrinkBy(state, z), { ...cam, k: cam.k * z }); } finally { this.z = z; this.spec.skeleton = K; this.zNow = 1; }
        const d = this.debug, scr = s(d.scr), arms = {}; scr.depthDir = d.scr.depthDir; for (const [n, A] of Object.entries(d.arms)) arms[n] = { ...A, sh: V.mul(A.sh, z), elbow: V.mul(A.elbow, z), wrist: V.mul(A.wrist, z) }; return this.debug = { ...d, scr, arms, pxPerCm: d.pxPerCm / z };
      }
      const s = this.spec, K = s.skeleton, st = { ...REST, ...state }, round = a => ((a + 180) % 360 + 360) % 360 - 180; st.headYaw = round(st.headYaw ?? st.yaw); st.yaw = round(st.yaw); const yaw = st.yaw * RAD, hy = st.headYaw, away = Math.abs(st.yaw) > 152, k = cam.k * st.scale; const light = st.light;
      const debug = this.debug = { joints: {} };
      const hipY = 88, lean = st.lean * RAD, hipO = st.hip, cT = Math.cos(cam.tilt ?? TILT), sT = Math.sin(cam.tilt ?? TILT);
      // body space -> view space -> screen
      const view = p => { const v = V.rotY(p, yaw); return [v[0] + st.x, v[1] * 1 - v[2] * sT + st.y, v[2] * cT]; };
      const scr = p => { const v = view(p); return [cam.x + v[0] * k, cam.y - v[1] * k, v[2] * k]; }; scr.depthDir = V.rotY([0, sT, cT], -yaw);
        const spine = this.spineOf(st);
      const B = this.ctxB, F = this.ctxF; for (const c of this.spM ? [B, F, this.ctxM] : [B, F]) { c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, c.canvas.width, c.canvas.height); c.lineJoin = 'round'; }
      const near = st.yaw >= 0 ? 'R' : 'L', far = near === 'R' ? 'L' : 'R', sg = side => side === 'R' ? -1 : 1;
      // ---- legs
      const legs = ['R', 'L'].map(side => {
        const f = arm(REST['foot' + side], st['foot' + side]), A = [f.at[0], f.at[1] + K.ankleH + f.lift, f.at[2]], H = V.add([sg(side) * K.hip[0], K.hip[1], 0], hipO);
        const kn = E.reach(H, A, K.thigh, K.shin, [sg(side) * .22, 0, 1]); return { side, f, H, knee: kn.mid, A: kn.end, z: view(V.mix(kn.mid, kn.end, .5))[2] };
      }).sort((a, b) => a.z - b.z);
      // ---- arms
      const arms = {}; for (const side of ['R', 'L']) {
        const A = this.solveArm(st, side), { a, sh } = A, r = { mid: A.elbow, end: A.wrist }, j = a.wrist || E.solveWrist(A.frame, a.palm, a.aim), W = E.wristPose(A.frame, j);
        arms[side] = { ...A, side, j, d: W.d, n: W.n, wz: view(r.end)[2], ez: view(r.mid)[2] }; debug.joints[side] = { sh: scr(sh), el: scr(r.mid), wr: scr(r.end), upper: V.len(V.sub(r.mid, sh)), fore: V.len(V.sub(r.end, r.mid)) };
      }
      debug.arms = arms; debug.scr = scr; debug.pxPerCm = k;      // a held object is drawn with the arm, also when that is the far one
      const turned = Math.abs(st.yaw) > 12 && !away, chest = 9, inFront = side => away ? arms[side].wz > -13 && arms[side].ez > -14 : (arms[side].wz > chest || arms[side].ez > chest) || side === near || !turned;
      // the far arm grows out of the far shoulder: its upper half always stays behind the chest, only the forearm may cross in front
      const split = turned && inFront(far), far_ = legs.find(l => l.side === far), under = !split && this.behindLegs(arms[far].wz, view(V.mix(far_.H, far_.knee, .5))[2], far_.H[1] - far_.knee[1], turned);
      if (this.wears?.coat) { const G = Object.fromEntries(legs.map(l => [l.side, l])); E.drawSkirt(B, { ...this.wears.coat, inside: true }, { hip: [G.R.H, G.L.H], knee: [G.R.knee, G.L.knee], ankle: [G.R.A, G.L.A], up: K.ankleH, waist: spine([0, 101, .3]) }, scr, k, st.yaw, st.cloth ? st.cloth[0] * (Math.sign(st.yaw) || 1) * -1.2 : 0); }
      if (under && st.part !== 'front') this.arm(B, arms[far], scr, k, light, st); for (const L of legs) this.leg(B, L, scr, k, light); // an arm on the far side hangs behind both legs
      for (const side of [far, near]) if (!(under && side === far) && !st.part) if (!inFront(side) || (side === far && split)) this.arm(B, arms[side], scr, k, light, st);
      // ---- torso
      const T = s.torso, tk = 1 / T.pxPerCm, tm = Math.sign(st.yaw) || 1, Lt = this.sets.torso.locate(Math.abs(st.yaw)), tl = this.sets.torso.landmarks(Lt), fT = this.sets.torso.fade(Lt.t, .5, Lt.half);
      if (st.cloth) for (const [n, q] of Object.entries(tl)) { const w = clamp((q[1] / T.pxPerCm - 26) / 30); if (w > 0) tl[n] = [q[0] + st.cloth[0] * tm * w * w * T.pxPerCm, q[1]]; }      // the coat swings after the body
      const cs = Math.cos(lean), sn = Math.sin(lean), hipS = view(hipO);
      const torsoScr = p => { const x = p[0] * tk * tm * (1 + (st.breathe || 0) * .012), y = T.topCm - p[1] * tk - hipY, w = clamp(y / 45), a = -lean * w, bx = Math.sin(yaw) * Math.sin(st.bend * RAD) * Math.max(0, y) * .9; const xx = x * Math.cos(a) - y * Math.sin(a) + bx, yy = x * Math.sin(a) + y * Math.cos(a) * lerp(1, Math.cos(st.bend * RAD), clamp(y / 45)); return [cam.x + (hipS[0] + xx) * k, cam.y - (hipS[1] + yy + hipY + (st.breathe || 0) * w) * k]; };
      this.place('torso', Lt, tl, fT, torsoScr); this.place('torsofront', Lt, tl, fT, torsoScr);
      // ---- head and neck
      const Hd = s.head, hk = 1 / Hd.pxPerCm, hK = hk * (this.headK || 1), kid = this.kid || 0, hm = hy < 0 ? -1 : 1, Lh = this.sets.head.locate(Math.abs(hy)), hl = this.sets.head.landmarks(Lh), fH = this.sets.head.fade(Lh.t, .5, Lh.half);
      const nb = view(spine(K.neck)), sy = Math.sin(Math.abs(hy) * RAD), pf = st.headPitch * RAD * Math.cos(hy * RAD), roll = (st.headRoll * hm * (Math.abs(hy) > 90 ? 1 - 2 * smooth((Math.abs(hy) - 90) / 90) : 1) + st.headPitch * sy * 1.0) * RAD + lean * .55 * hm, jaw = st.mouth.open * 72;
      const depth = (x, y) => { const cy = -640, cx = lerp(0, 60, sy), q = 1 - Math.pow((x - cx) / 560, 2) - Math.pow((y - cy) / 700, 2); let z = 430 * Math.sqrt(Math.max(0, q)); const n = hl.noseTip; z += 95 * Math.exp(-(Math.pow((x - n[0]) / 70, 2) + Math.pow((y - n[1]) / 110, 2))) * (1 - sy * .8) * clamp(1 + Math.cos(hy * RAD) * 3); return z; };
      /* a child's face on the drawing of a grown person: larger eyes, a smaller nose, the eyes lower in the head, a short round jaw */
      const EY = ['eyeL', 'eyeR'].map(n => hl[n]), young = p => { let [x, y] = p; for (const e of EY) if (e) { const dx = x - e[0], dy = y - e[1], g = Math.exp(-(((dx / 118) ** 2 + (dy / 84) ** 2) ** 2)); x += dx * .24 * kid * g; y += dy * .3 * kid * g; } { const n = hl.noseTip, dx = x - n[0] + 85 * sy, dy = y - n[1] + 20, g = Math.exp(-(((dx / (95 + 55 * sy)) ** 2 + (dy / 90) ** 2) ** 2)); x -= dx * .4 * kid * g; y -= dy * .26 * kid * g; }
        const c = hl.chin[1], e = (EY[0] || EY[1])[1], t = hl.crown[1], u = y > c ? 0 : y > e ? (c - y) / (c - e) : (y - t) / (e - t); y += 116 * kid * (.5 - .5 * Math.cos(Math.PI * clamp(u))); const q = clamp((c - p[1]) / (c - e)); return [x * (1 + kid * (.11 * Math.sin(Math.PI * Math.min(.5, q)) - .03 * smooth(q))), y]; };
      const headLoc = (p, w = 1, deep, wide = hK) => { if (kid) p = young(p); let x = p[0], y = p[1]; const cy = -640, z = deep ?? depth(x, y); y = y + ((cy + (y - cy) * Math.cos(pf) + z * Math.sin(pf)) - y) * w; const px = -40 * sy, py = -170, a = roll * w, dx = x - px, dy = y - py; x = px + dx * Math.cos(a) - dy * Math.sin(a); y = py + dx * Math.sin(a) + dy * Math.cos(a); return [cam.x + (nb[0] + x * wide * hm) * k, cam.y - (nb[1] - y * hK) * k]; };
      const h = st.hair.map(v => v * (Hd.sway ?? 1)), add = (n, x, y) => { hl[n] = [hl[n][0] + x, hl[n][1] + y]; };
      if (st.hat ?? this.hat) E.pressHair(hl, this.fit, Math.abs(hy), hk); const hx = h[0] * hm;
      add('hairLB', hx, h[1]); add('hairRB', hx, h[1]); add('hairL2', hx * .75, h[1] * .6); add('hairR2', hx * .75, h[1] * .6); add('hairL', hx * .25, 0); add('hairR', hx * .25, 0);
      add('chin', 0, jaw * .86); add('chinL', 0, jaw * .72); add('chinR', 0, jaw * .72); add('lipShadow', 0, jaw * .84); add('jawL', 0, jaw * .22); add('jawR', 0, jaw * .22);
      const ex = E.mixExpr(st.expr, st.expr2 || st.expr, st.exprMix || 0); { /* a face at rest is friendly and awake (core/head.js sets its brows straight) */ ex.rest = clamp(1 - 1.3 * (Math.abs(ex.sad) + Math.abs(ex.furrow) + Math.abs(ex.browIn))); ex.smile += .22 * ex.rest * clamp(1 - ex.smile); } if (kid) { ex.furrow *= 1 - .7 * kid; ex.browL += .3 * kid; ex.browR += .3 * kid; ex.browIn += .32 * kid; ex.smile += .12 * kid; } add('cheekL', -4 * ex.smile, -10 * ex.smile); add('cheekR', 4 * ex.smile, -10 * ex.smile);
      // the lower neck belongs to the chest and bends with it, the upper neck to the head
      const nA = -lean, nc = Math.cos(nA), ns = Math.sin(nA), nq = Math.sin(st.bend * RAD) * Math.sin(yaw) * .9, nf = Math.cos(st.bend * RAD), neckBase = (px, py) => { const y0 = -py * hk, x = px * hk + y0 * nq, y = y0 * nf; return [cam.x + (nb[0] + x * nc - y * ns) * k, cam.y - (nb[1] + x * ns + y * nc) * k]; },
        neckLoc = (p, n) => { const y = p[1], w = smooth((-y + 70) / (Hd.neckBlend || 330) / 1.25), O = this.neckRow(n, y, 'run'), H = this.neckSides(hy, y, 'run'), B = this.neckFoot(st.yaw, y), u = (p[0] - O[0]) / Math.max(1, O[1] - O[0]), uh = hm < 0 ? 1 - u : u, a = headLoc([lerp(H[0], H[1], uh) * hm, y], 1, undefined, hk * lerp(1, this.headK || 1, .45)), b = neckBase(lerp(B[0], B[1], uh), y); return [lerp(b[0], a[0], w), lerp(b[1], a[1], w)]; };      // a joint at both ends: the foot of the neck sits in the collar of the chest, its top turns with the head
      { const U = this.under, P = [], Q = []; for (let y = 0; y <= 460; y += 20) { const s = this.neckFoot(st.yaw, Math.min(y, 300)); if (s[1] - s[0] < 60) break; P.push(neckBase(s[0] + 12, y)); Q.unshift(neckBase(s[1] - 12, y)); } U.clear(); U.poly([...P, ...Q].flat()).fill(this.neckE[Lh.t < .5 ? Lh.a : Lh.b].skin || '#e8c49c'); }
      this.place('neck', Lh, null, fH, neckLoc); this.place('head', Lh, hl, fH, p => headLoc(p, 1)); if (this.sets.over) this.place('over', Lh, hl, this.sets.head.v[Lh.b].back ? { a: 1 - fH.b, b: 0 } : fH, p => headLoc(p, 1));
      const hs = k * hK, C = Hd.colors, gz = [st.gaze[0] * hm, st.gaze[1]];
      const VA = this.sets.head.v[Lh.a], VB = this.sets.head.v[Lh.b];
      if (!VB.back) E.drawFace(this.ctxM, this.sets.head, Lh, { ...st, expr: ex, gaze: gz }, C, p => headLoc(p, 1), hs);
      else if (!VA.back && fH.b < .98) {      // turning away: the face of the side view moves with the drawing and goes with it
        const pin = ['eyeL', 'mouthC', 'noseTip', 'earL'].map(n => { const q = [VA.lm[n][0] - VA.anchor[0], VA.lm[n][1] - VA.anchor[1]]; return [q, [hl[n][0] - q[0], hl[n][1] - q[1]]]; }), slide = p => { let x = 0, y = 0, w = 0; for (const [q, d] of pin) { const u = 1 / (400 + (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2); x += d[0] * u; y += d[1] * u; w += u; } return [p[0] + x / w, p[1] + y / w]; }, c = this.ctxM; c.save(); c.globalAlpha = 1 - fH.b; E.drawFace(c, this.sets.head, { a: Lh.a, b: Lh.a, t: 0 }, { ...st, expr: ex, gaze: gz }, C, p => headLoc(slide(p), 1), hs); c.restore();
      }
      if (st.hat ?? this.hat) { const c = Math.cos(hy * RAD), q = Math.sin(hy * RAD); E.drawHat(this.ctxM, st.hat ?? this.hat, this.fit, p => { const z = p[2] * c - p[0] * q, o = headLoc([(p[0] * c + p[2] * q) / hk * hm, -p[1] / hk], 1, z / hk); return [o[0], o[1], z * k]; }, k); }
      if (this.wears?.glasses && Math.abs(hy) < 112) { const c = Math.cos(hy * RAD), q = Math.sin(hy * RAD); E.drawGlasses(this.ctxM, this.wears.glasses, this.eyes(), hl, hy, p => { const z = p[2] * c - p[0] * q, o = headLoc([(p[0] * c + p[2] * q) / hk * hm, -p[1] / hk], 1, z / hk); return [o[0], o[1], z * k]; }, p => headLoc(p, 1), k * (this.headK || 1), hm); }
      const LG = Object.fromEntries(legs.map(l => [l.side, l])), hangs = { hip: [LG.R.H, LG.L.H], knee: [LG.R.knee, LG.L.knee], ankle: [LG.R.A, LG.L.A], up: K.ankleH, waist: spine([0, 102.5, .5]) };
      if (this.wears?.coat) E.drawSkirt(this.ctxM, { ...this.wears.coat, open: true }, { ...hangs, waist: spine([0, 101, .3]) }, scr, k, st.yaw, st.cloth ? st.cloth[0] * tm * -1.2 : 0);
      if (s.cloth.skirt) { const G = Object.fromEntries(legs.map(l => [l.side, l])); E.drawSkirt(this.ctxM, s.cloth.skirt, { hip: [G.R.H, G.L.H], knee: [G.R.knee, G.L.knee], ankle: [G.R.A, G.L.A], up: K.ankleH, waist: spine([0, 102.5, .5]) }, scr, k, st.yaw, st.cloth ? st.cloth[0] * tm * -1 : 0); }
      debug.head = { chin: headLoc(hl.chin), crown: headLoc(hl.crown), eyeL: headLoc(hl.eyeL), eyeR: headLoc(hl.eyeR), mouth: headLoc(hl.mouthC), nose: headLoc(hl.noseTip) }; debug.scr = scr; debug.arms = arms; debug.fade = { head: fH, torso: fT };
      /* somebody who carries a box is drawn in two parts: 'back' = everything but the near arm, then the box, then 'front' = the near arm alone */
      if (st.part === 'front') { for (const c of this.spM ? [B, F, this.ctxM] : [B, F]) { c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, c.canvas.width, c.canvas.height); } for (const m of Object.values(this.mesh)) m.visible = false; this.under.clear(); }
      for (const side of [far, near]) if (st.part ? (side === near) === (st.part === 'front') : inFront(side)) {
        const S = st.smear && st.smear[side], half = side === far && (split || (!!st.part && turned)); if (!S) { this.arm(F, arms[side], scr, k, light, st, half); continue; }
        const T = this.cvT = this.cvT || document.createElement('canvas'), c = T.getContext('2d'); if (T.width !== F.canvas.width) { T.width = F.canvas.width; T.height = F.canvas.height; } c.lineJoin = 'round'; const Q = this.cvQ = this.cvQ || document.createElement('canvas'); if (Q.width !== T.width) { Q.width = T.width; Q.height = T.height; } const q = Q.getContext('2d'); q.clearRect(0, 0, Q.width, Q.height); q.globalCompositeOperation = 'lighter'; q.globalAlpha = 1 / S.length; // average of all moments
        for (const a of S) { const s2 = { ...st, ['arm' + side]: a }, A = this.solveArm(s2, side), W = E.wristPose(A.frame, A.a.wrist || E.solveWrist(A.frame, A.a.palm, A.a.aim)); c.clearRect(0, 0, T.width, T.height); this.arm(c, { ...A, d: W.d, n: W.n }, scr, k, light, s2, half); q.drawImage(T, 0, 0); } F.drawImage(Q, 0, 0); F.save(); F.globalAlpha = 1; c.clearRect(0, 0, T.width, T.height); this.arm(c, arms[side], scr, k, light, st, half); F.globalAlpha = .62; F.drawImage(T, 0, 0); F.restore(); }
      debug.volumes = this.volumes(st, scr, spine, arms, legs, debug.head, hy, k);
      this.spB.texture.source.update(); this.spF.texture.source.update(); if (this.spM) this.spM.texture.source.update();
      return debug;
    }
    /* The body as simple round volumes in the picture: [x, y, z, r, x2, y2, z2, r2] in px, z toward the camera. The light uses them to know which way each spot of the body faces. */
    volumes(st, scr, spine, arms, legs, hd, hy, k) {
      const K = this.spec.skeleton, o = [], put = (a, ra, b, rb) => o.push([a[0], a[1], a[2], ra * k, b[0], b[1], b[2], rb * k]), P = p => scr(spine(p)), n = P(K.neck), a = hy * RAD, mix = E.V.mix, H3 = p => [p[0], p[1], n[2]];
      const crown = H3(hd.crown), chin = H3(hd.chin), up = mix(chin, crown, .66), low = mix(chin, crown, .3); up[2] += 1.5 * k * Math.cos(a); low[2] += 3 * k * Math.cos(a); up[0] = lerp(crown[0], up[0], .5); low[0] = lerp(low[0], n[0], .35);
      put(up, 9.6, low, 7.2); const ns = H3(hd.nose), br = mix(H3(hd.eyeL), H3(hd.eyeR), .5); { const c = Math.cos(a), q = Math.sin(a); ns[2] += 9.4 * k * c - 3 * k * Math.abs(q); br[2] += 8 * k * c - 3 * k * Math.abs(q); ns[0] -= 3.6 * k * q; br[0] -= 2.4 * k * q; } put(ns, 1.9, mix(ns, br, .75), 1.2);
      put(P([K.neck[0], K.neck[1] + 2, K.neck[2] - 3]), 5.6, low, 5.4);
      for (const s of [-1, 1]) put(P([s * 7, 84, -1]), 15, P([s * 6.5, K.shoulder[1] - 8, -1]), 14.5);           // two soft halves of the chest
      for (const s of ['R', 'L']) { const A = arms[s], h = scr(E.V.add(A.wrist, E.V.mul(A.d, 9))); put(scr(E.V.mix(A.sh, A.elbow, .16)), 7, scr(A.elbow), 6.2); put(scr(A.elbow), 6.2, scr(A.wrist), 4.4); put(scr(A.wrist), 4, h, 4.4); }
      for (const l of legs) { put(scr(E.V.mix(l.H, l.knee, .22)), 9, scr(l.knee), 7.6); put(scr(l.knee), 7.6, scr(l.A), 5.6); }
      return o;
    }
    place(part, L, lm, f, map) {
      const S = this.sets[part]; for (const n of S.names) { const m = this.mesh[part + '_' + n]; if (!m) continue; const a = n === L.a ? (L.a === L.b ? 1 : f.a) : n === L.b ? f.b : 0; m.visible = a > .003; m.alpha = a; if (!m.visible) continue;
        const v = lm ? S.mesh(n, lm) : S.own(n), buf = m.geometry.getBuffer('aPosition'), d = new Float32Array(v.length * 2); v.forEach((p, i) => { const q = map(p, n); d[2 * i] = q[0]; d[2 * i + 1] = q[1]; }); buf.data = d; buf.update(); }
      if (L.a !== L.b && this.mesh[part + '_' + L.a] && this.mesh[part + '_' + L.b]) { const a = this.root.getChildIndex(this.mesh[part + '_' + L.a]), b = this.root.getChildIndex(this.mesh[part + '_' + L.b]); if (a > b) this.root.swapChildren(this.mesh[part + '_' + L.a], this.mesh[part + '_' + L.b]); }
    }
    arm(ctx, A, scr, k, light, st, half) {
      const C = this.spec.cloth, S = C.sleeve, fd = V.norm(V.sub(A.wrist, A.elbow)), ud = V.norm(V.sub(A.elbow, A.sh)), bend = Math.acos(clamp(V.dot(ud, fd), -1, 1));
      const sh = V.sub(A.sh, V.mul(ud, .5)), end = V.sub(A.wrist, V.mul(fd, 3.0));
      const T = E.tube([sh, A.elbow, end], S.radii, scr, k, { corner: .36, n: 54, flat: [1, .16] }), e = scr(A.elbow), a = scr(A.sh), w = scr(A.wrist), cr = (e[0] - a[0]) * (w[1] - e[1]) - (e[1] - a[1]) * (w[0] - e[0]), side = cr > 0 ? 1 : -1, flat = clamp(Math.abs(cr) / (28 * 25 * k * k) * 1.4);
      const cuff = E.tube([V.sub(A.wrist, V.mul(fd, C.cuff.len)), V.add(A.wrist, V.mul(fd, .8))], [[0, C.cuff.r * .93], [1, C.cuff.r]], scr, k, { n: 14, flat: [1, .22] });
      const hd = [].concat(st.held || []).find(h => h.hand === A.side), aim = A.d, hand = () => E.drawHand(ctx, V.add(A.wrist, V.mul(aim, .9)), aim, A.n, A.side, A.a.hand, scr, k, this.spec.head.colors, { light, item: hd?.item, held: hd ? (at, kk) => hd.draw(ctx, scr(at(0, 7.2, 4.3)), kk) : null });
      // the sleeve grows out of the coat: outline only on the side away from the chest
      const c0 = scr([0, A.sh[1] - 9, 0]), cl = Math.hypot(a[0] - c0[0], a[1] - c0[1]) || 1, capDir = [(a[0] - c0[0]) / cl, (a[1] - c0[1]) / cl];
      const toCam = V.dot(aim, scr.depthDir);
      if (toCam < .45) hand();
      E.paintTube(ctx, cuff, C.cuff, k, { light, hl: [0, 1] });
      // slit of the cuff
      const m = cuff[cuff.length - 1]; E.brush(ctx, [m.x + m.nx * m.r * .3, m.y + m.ny * m.r * .3], [m.x + m.nx * m.r * .25 - fd[0] * k, m.y + m.ny * m.r * .25 + fd[1] * k], [m.x + m.nx * m.r * .3 - fd[0] * 3 * k, m.y + m.ny * m.r * .3 + fd[1] * 3 * k], .35 * k, C.cuff.shade);
      E.paintTube(ctx, T, { ...S, fold: S.fold || '#23160f' }, k, { light, inkFrom: half ? .56 : .17, from: half ? .47 : 0, cap: half ? null : capDir, folds: S.folds.filter(f => !half || f[0] > .52).concat(bend < 1 ? E.bendFolds(T, .52, bend * flat, side) : []), hl: half ? null : [.05, .36], hl2: [.62, .82] });
      if (bend >= 1) E.creases(ctx, a, e, w, T[27].r, clamp((bend - .8) * flat * 1.6), k, S.fold || '#1c110c');
      if (toCam >= .45) hand();
      if (hd?.item && E.kindOf(hd.item) === 'thin' && E.rOf(hd.item) > 6) { /* a long pen rises over the hand: where it is nearer to the eye than the arm, it lies over the sleeve */
        const m = A.side === 'R' ? 1 : -1, x = V.mul(V.cross(aim, A.n), m), eye = scr.depthDir, loc = p => { const v = V.sub(p, V.add(A.wrist, V.mul(aim, .9))); return [V.dot(v, x), V.dot(v, aim), V.dot(v, A.n)]; }; if (!E.before(hd.item, loc(V.sub(A.wrist, V.mul(fd, 5))), [V.dot(x, eye), V.dot(aim, eye), V.dot(A.n, eye)])) hd.draw(ctx, null, k, E.FORK); }
      A.tube = T; A.tip = scr(V.add(A.wrist, V.mul(aim, 16)));
    }
    leg(ctx, L, scr, k, light) {
      const C = this.spec.cloth, sd = V.norm(V.sub(L.A, L.knee));
      this.shoe(ctx, L, scr, k, light);
      if (C.trousers) { // long trousers: one tube from the hip to the shoe, with a small break over the instep
        const bend = Math.acos(clamp(V.dot(V.norm(V.sub(L.knee, L.H)), sd), -1, 1)), T = E.tube([V.add(L.H, [0, -2, 0]), L.knee, V.add(L.A, V.mul(sd, 5))], C.trousers.radii, scr, k, { corner: .3, n: 60, flat: [1, 1] }), h = scr(L.H), n = scr(L.knee), f = scr(L.A), cr = (n[0] - h[0]) * (f[1] - n[1]) - (n[1] - h[1]) * (f[0] - n[0]), flat = clamp(Math.abs(cr) / (42 * 41 * k * k) * 1.4);
        const hem = scr(V.add(L.A, V.mul(sd, 3.6))), up = scr(V.sub(L.A, V.mul(sd, 9))), ql = Math.hypot(hem[0] - up[0], hem[1] - up[1]) || 1, ux = (hem[0] - up[0]) / ql, uy = (hem[1] - up[1]) / ql, B = 90 * k, w = 8.2 * k, dip = 1.3 * k; // the hem is cut straight across, a little rounded
        const cut = m => { ctx.moveTo(hem[0] + uy * m, hem[1] - ux * m); ctx.quadraticCurveTo(hem[0] + ux * dip * 2, hem[1] + uy * dip * 2, hem[0] - uy * m, hem[1] + ux * m); };
        ctx.save(); ctx.beginPath(); cut(w); ctx.lineTo(hem[0] - uy * B, hem[1] + ux * B); ctx.lineTo(hem[0] - uy * B - ux * 2 * B, hem[1] + ux * B - uy * 2 * B); ctx.lineTo(hem[0] + uy * B - ux * 2 * B, hem[1] - ux * B - uy * 2 * B); ctx.lineTo(hem[0] + uy * B, hem[1] - ux * B); ctx.closePath(); ctx.clip();
        E.paintTube(ctx, T, C.trousers, k, { light, folds: C.trousers.folds.concat(bend < 1.2 ? E.bendFolds(T, .5, bend * flat, cr > 0 ? 1 : -1) : []), hl: [.12, .44], hl2: [.6, .85] });
        ctx.clip(E.discs(T, .4 * k)); ctx.beginPath(); cut(w); ctx.strokeStyle = C.trousers.ink; ctx.lineWidth = 1.3 * k; ctx.stroke(); return ctx.restore();
      }
      const br0 = !C.skirt, st = E.tube([V.sub(L.knee, V.mul(sd, 2)), V.add(L.knee, V.mul(sd, 18)), L.A], C.stocking.radii, scr, k, { n: 30 });
      E.paintTube(ctx, st, C.stocking, k, { light, hl: [.2, .7] });
      if (!br0) return;      // the skirt hides the thighs
      const br = E.tube([V.add(L.H, [0, -2, 0]), L.knee, V.add(L.knee, V.mul(sd, 8))], C.breeches.radii, scr, k, { corner: .3, n: 44, flat: [1, .2] });
      E.paintTube(ctx, br, { ...C.breeches, fold: '#21150d' }, k, { light, folds: C.breeches.folds, hl: [.2, .55] });
      const b = V.add(L.knee, V.mul(sd, 7.4)), band = E.tube([b, V.add(b, V.mul(sd, 1.8))], [[0, 7], [1, 6.6]], scr, k, { n: 6, flat: [.16, .16] }); E.paintTube(ctx, band, { ...C.breeches, base: '#33241a' }, k, { light, highlight: false });
    }
    shoe(ctx, L, scr, k, light) {
      const C = this.spec.cloth.shoe, a = L.f.turn * RAD, p = L.f.pitch * RAD, f = [Math.sin(a) * Math.cos(p), Math.sin(p), Math.cos(a) * Math.cos(p)], up = [-Math.sin(a) * Math.sin(p), Math.cos(p), -Math.cos(a) * Math.sin(p)], h = this.spec.skeleton.ankleH, at = (z, y) => V.add(L.A, V.add(V.mul(f, z), V.mul(up, y - h)));
      const T = E.tube([at(-3.6, 3.9), at(3, 4.3), at(10, 3.5), at(16.5, 2.7)], [[0, 3.7], [.3, 4.3], [.7, 3.9], [1, 2.9]], scr, k, { corner: .4, n: 30 });
      const q0 = scr(at(-9, 0)), q1 = scr(at(22, 0)), mid = scr(at(6, 0)); let ux = q1[0] - q0[0], uy = q1[1] - q0[1]; const l = Math.hypot(ux, uy); if (l < 14 * k) { const bl = l / (14 * k); ux = lerp(1, ux / (l || 1), bl * bl); uy = lerp(0, uy / (l || 1), bl * bl); } else { ux /= l; uy /= l; }
      const s = ux < 0 ? -1 : 1, nx = uy * s, ny = -ux * s, W = 60 * k, low = scr(at(12, 0)), base = l < 14 * k && low[1] > mid[1] ? low : mid;
      ctx.save(); ctx.beginPath(); ctx.moveTo(base[0] - ux * W, base[1] - uy * W); ctx.lineTo(base[0] + ux * W, base[1] + uy * W); ctx.lineTo(base[0] + ux * W + nx * W, base[1] + uy * W + ny * W); ctx.lineTo(base[0] - ux * W + nx * W, base[1] - uy * W + ny * W); ctx.closePath(); ctx.clip();
      E.paintTube(ctx, T, C, k, { light, hl: [.45, .95] });
      ctx.clip(E.discs(T, .4 * k)); ctx.strokeStyle = C.sole; ctx.lineWidth = 1.5 * k; ctx.beginPath(); ctx.moveTo(base[0] - ux * W, base[1] - uy * W); ctx.lineTo(base[0] + ux * W, base[1] + uy * W); ctx.stroke();
      ctx.restore(); if (!C.buckle) return; const b = scr(at(5.5, 7.6)); ctx.save(); ctx.translate(b[0], b[1]); ctx.lineWidth = .7 * k; ctx.strokeStyle = C.ink; ctx.strokeRect(-1.9 * k, -1.4 * k, 3.8 * k, 2.8 * k); ctx.lineWidth = .45 * k; ctx.strokeStyle = C.buckle; ctx.strokeRect(-1.9 * k, -1.4 * k, 3.8 * k, 2.8 * k); ctx.restore();
    }
  }
  Object.assign(E, { Character, REST, loadImg });
})(window);
