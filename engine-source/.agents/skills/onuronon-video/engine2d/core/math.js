/* Engine2D core: deterministic helpers. Nothing here reads a clock or a random seed. */
(function (g) {
  const E = g.Engine2D = g.Engine2D || {};
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smooth = t => { t = clamp(t); return t * t * (3 - 2 * t); };
  const lerpP = (p, q, t) => [lerp(p[0], q[0], t), lerp(p[1], q[1], t)];
  const EASE = {
    hold: () => 0, linear: t => t, smooth,
    // minimum-jerk curve: how a relaxed human hand or head really speeds up and slows down
    human: t => t * t * t * (10 + t * (-15 + 6 * t)),
    out: t => 1 - Math.pow(1 - t, 3), in: t => t * t * t,
    settle: t => { const o = 1.4; return 1 + (o + 1) * Math.pow(t - 1, 3) + o * Math.pow(t - 1, 2); }
  };
  /* track([[time, value, ease?], ...]) -> f(t). A value may be a number or an array. */
  function track(keys) {
    const mix = (a, b, k) => Array.isArray(a) ? a.map((v, i) => lerp(v, b[i], k)) : lerp(a, b, k);
    return t => {
      if (t <= keys[0][0]) return keys[0][1];
      for (let i = 1; i < keys.length; i++) if (t < keys[i][0]) {
        const a = keys[i - 1], b = keys[i];
        return mix(a[1], b[1], EASE[b[2] || 'human']((t - a[0]) / (b[0] - a[0])));
      }
      return keys[keys.length - 1][1];
    };
  }
  /* Spring response to a moving signal, computed only from the signal's past, so
     frame 200 is the same picture whether or not frame 199 was drawn first. */
  function follow(f, t, { freq = 1.6, damp = 0.28, span = 1.4, steps = 36 } = {}) {
    let s = 0; const dt = span / steps, w = 2 * Math.PI * freq;
    for (let i = 0; i < steps; i++) {
      const u = (i + .5) * dt, v = (f(t - u + dt / 2) - f(t - u - dt / 2)) / dt;
      s += v * Math.exp(-damp * w * u) * Math.cos(w * Math.sqrt(1 - damp * damp) * u) * dt;
    }
    return s;
  }
  const hash = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  function noise(x) { const i = Math.floor(x), f = smooth(x - i); return lerp(hash(i), hash(i + 1), f) * 2 - 1; }

  /* Thin-plate-spline warp with a pre-solved system: landmarks in, smooth field out. */
  class Warp {
    constructor(src, smoothing = 0) {
      this.src = src; const n = src.length, N = n + 3, S = this.S = 1 / 1000;
      const M = Array.from({ length: N }, () => new Float64Array(2 * N));
      for (let i = 0; i < n; i++) {
        for (let j = 0; j < n; j++) M[i][j] = Warp.U((src[i][0] - src[j][0]) * S, (src[i][1] - src[j][1]) * S);
        M[i][i] += smoothing;
        M[i][n] = M[n][i] = 1; M[i][n + 1] = M[n + 1][i] = src[i][0] * S; M[i][n + 2] = M[n + 2][i] = src[i][1] * S;
      }
      for (let i = 0; i < N; i++) M[i][N + i] = 1;
      for (let c = 0; c < N; c++) {
        let p = c; for (let r = c + 1; r < N; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
        [M[c], M[p]] = [M[p], M[c]]; const d = M[c][c];
        for (let k = 0; k < 2 * N; k++) M[c][k] /= d;
        for (let r = 0; r < N; r++) if (r !== c) { const f = M[r][c]; if (f) for (let k = 0; k < 2 * N; k++) M[r][k] -= f * M[c][k]; }
      }
      this.inv = M.map(r => r.slice(N)); this.n = n;
    }
    static U(x, y) { const r = x * x + y * y; return r < 1e-12 ? 0 : r * Math.log(r); }
    /* Basis for fixed points (mesh vertices): solve once, reuse every frame. */
    basis(pts) {
      const { n, S, src, inv } = this, N = n + 3;
      return pts.map(p => {
        const k = new Float64Array(N), o = new Float32Array(n);
        for (let i = 0; i < n; i++) k[i] = Warp.U((p[0] - src[i][0]) * S, (p[1] - src[i][1]) * S);
        k[n] = 1; k[n + 1] = p[0] * S; k[n + 2] = p[1] * S;
        for (let j = 0; j < n; j++) { let s = 0; for (let i = 0; i < N; i++) s += k[i] * inv[i][j]; o[j] = s; }
        return o;
      });
    }
    static apply(basis, dst) {
      return basis.map(b => { let x = 0, y = 0; for (let j = 0; j < b.length; j++) { x += b[j] * dst[j][0]; y += b[j] * dst[j][1]; } return [x, y]; });
    }
  }
  const V = {
    add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
    mul: (a, k) => [a[0] * k, a[1] * k, a[2] * k], dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
    cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
    len: a => Math.hypot(a[0], a[1], a[2]), norm: a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
    mix: (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)],
    rotY: (a, r) => { const c = Math.cos(r), s = Math.sin(r); return [a[0] * c + a[2] * s, a[1], -a[0] * s + a[2] * c]; },
    rotX: (a, r) => { const c = Math.cos(r), s = Math.sin(r); return [a[0], a[1] * c - a[2] * s, a[1] * s + a[2] * c]; },
    rotZ: (a, r) => { const c = Math.cos(r), s = Math.sin(r); return [a[0] * c - a[1] * s, a[0] * s + a[1] * c, a[2]]; },
    rotAxis(a, k, r) { const c = Math.cos(r), s = Math.sin(r), d = V.dot(a, k) * (1 - c), x = V.cross(k, a); return [a[0] * c + x[0] * s + k[0] * d, a[1] * c + x[1] * s + k[1] * d, a[2] * c + x[2] * s + k[2] * d]; }
  };
  /* Two-bone reach. Bones keep their length exactly; the target is pulled in if too far. */
  function reach(root, target, l1, l2, pole) {
    let d = V.sub(target, root), L = V.len(d); const max = (l1 + l2) * 0.998, min = Math.abs(l1 - l2) * 1.05 + .5;
    const u = V.norm(d); const D = clamp(L, min, max); target = V.add(root, V.mul(u, D));
    let p = V.sub(pole, V.mul(u, V.dot(pole, u))); p = V.norm(p);
    const a = (l1 * l1 - l2 * l2 + D * D) / (2 * D), h = Math.sqrt(Math.max(0, l1 * l1 - a * a));
    return { mid: V.add(V.add(root, V.mul(u, a)), V.mul(p, h)), end: target };
  }
  Object.assign(E, { clamp, lerp, smooth, lerpP, EASE, track, follow, noise, hash, Warp, V, reach });
})(window);
