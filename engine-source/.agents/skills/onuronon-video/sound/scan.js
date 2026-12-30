/* node scan.js FOLDER_OR_PAGE [OUT.json] [--all]
   Finds the moments of a drawn scene that need a sound and writes events.json beside it (sound.py reads it).
   Works for every web scene (maps, motion graphics, text, photos in depth, stage, simple figures) and for engine2d (scene.json and film.js).
   1. What the author says wins:   data-sound="paper"  on an element: sounds when the element appears (data-sound-at="3.2" gives the second itself)
                                    data-sound-db, data-sound-dur, data-sound-m (metres away); data-sound="none": this element stays silent
                                    window.ONURONON_SOUNDS = [{ kind: 'camera', t: 4.2, db: -3 }]   for everything else
   2. engine2d: steps, hits and things put down come from the movement itself, wherever the camera sees them.
   3. Everything else is a proposal from the animation: numbers that count, lines that draw themselves, cards that land. Few and quiet; --all keeps all of them. No whoosh for a camera move or a cut. */
const fs = require('fs'), path = require('path'), http = require('http'), SKILL = path.resolve(__dirname, '..'), E2 = path.join(SKILL, 'engine2d');
const a = process.argv.slice(2), all = a.includes('--all'), pos = a.filter(x => !x.startsWith('--')); let file = path.resolve(pos[0]); if (fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
const root = path.dirname(file), out = pos[1] || path.join(root, 'events.json'), has = f => fs.existsSync(path.join(root, f)), kind = has('film.js') ? 'film' : has('scene.json') ? 'scene' : 'page';
const T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp4': 'video/mp4', '.ttf': 'font/ttf', '.woff2': 'font/woff2', '.wav': 'audio/wav', '.mp3': 'audio/mpeg' };
const find = (dir, name, deep = 2) => { for (const f of fs.readdirSync(dir, { withFileTypes: true })) { const p = path.join(dir, f.name); if (f.isFile() && f.name === name) return p; if (f.isDirectory() && deep) { const q = find(p, name, deep - 1); if (q) return q; } } return null; };

/* ---- runs in the page: web scenes */
function readPage(all) {
  const L = Object.values(window.__timelines || {}).filter(l => l && l.getChildren), O = [], says = [], W = innerWidth, H = innerHeight, D = +(document.querySelector('[data-duration]')?.dataset.duration || Math.max(0, ...L.map(l => l.duration())));
  const abs = (w, root) => { let t = w.startTime(), p = w.parent; while (p && p !== root) { t = p.startTime() + t / (p.timeScale() || 1); p = p.parent; } return t; };
  const first = new Map(), tweens = []; for (const l of L) for (const w of l.getChildren(true, true, false)) { const t = abs(w, l), G = (w.targets ? w.targets() : []); tweens.push({ w, t, G }); for (const g of G) if (g instanceof Element && w.duration() > 0) first.set(g, Math.min(first.get(g) ?? 1e9, t)); }
  const go = t => { for (const l of L) { l.pause(); l.seek(t, false); } }, box = (g, t) => { go(Math.min(D - .01, t)); const r = g.getBoundingClientRect(); return { x: (r.left + r.right) / 2 / W * 2 - 1, w: r.width / W, h: r.height / H, seen: r.width > 1 && r.right > 0 && r.left < W && r.bottom > 0 && r.top < H }; };
  const starts = g => { for (let q = g; q && q !== document.body; q = q.parentElement) if (first.has(q)) return first.get(q); let m = 1e9; for (const [q, t] of first) if (g.contains(q)) m = Math.min(m, t); return m < 1e9 ? m : 0; };
  for (const g of document.querySelectorAll('[data-sound]')) { const d = g.dataset; if (d.sound === 'none') continue; const t = d.soundAt !== undefined ? +d.soundAt : starts(g); says.push({ kind: d.sound, t, pan: +(box(g, t + .4).x * .6).toFixed(2), ...(d.soundDb ? { db: +d.soundDb } : {}), ...(d.soundDur ? { dur: +d.soundDur } : {}), ...(d.soundM ? { m: +d.soundM } : {}), by: 'author' }); }
  for (const e of window.ONURONON_SOUNDS || []) says.push({ ...e, by: 'author' });
  const quiet = g => g instanceof Element && (g.closest('[data-sound="none"]') || g.closest('[data-sound]') || /grain|vignette|fog|dust|glow|bg|back|lattice|shadow|caption|kicker/i.test((g.id || '') + ' ' + (g.getAttribute('class') || '')));
  for (const { w, t, G } of tweens) { const v = w.vars || {}, d = w.duration(), g = G[0]; if (!g || d <= 0 || t >= D) continue;
    if (!(g instanceof Element)) { if (['v', 'val', 'value', 'n', 'num', 'count'].some(k => typeof v[k] === 'number') && !('t' in v) && d > .3 && d < 4) O.push({ kind: 'count', t, dur: +Math.min(d, 1.6).toFixed(2), db: -3, size: 2 }); continue; }
    if (/ripple/i.test(g.getAttribute('class') || '')) { O.push({ kind: 'switch', t, db: -4, pan: +(box(g, t + .05).x * .5).toFixed(2), size: 3 }); continue; }
    if (quiet(g)) continue; const sc = v.scale, dash = 'strokeDashoffset' in v || 'drawSVG' in v;
    if (dash) { const b = box(g, t + d); if (b.seen && d > .3) O.push({ kind: 'route', t, dur: +Math.min(d, 3).toFixed(2), db: -2, pan: +(b.x * .5).toFixed(2), size: 1 + b.w }); continue; }
    if (d <= 1.3 && (v.opacity === 1 || v.autoAlpha === 1 || v.clipPath || sc === 1 || 'rotationX' in v || 'rotationY' in v) && !v.repeat) { const b = box(g, t + d); if (b.seen && b.w * b.h > .035 && b.w * b.h < .7) O.push({ kind: b.w * b.h > .12 ? 'soft_hit' : 'pop', t: +(t + d * .55).toFixed(3), pan: +(b.x * .5).toFixed(2), size: b.w * b.h }); } }
  // the most important moments first, then what fits between them
  const keep = []; for (const e of O.sort((p, q) => q.size - p.size)) if (!says.some(k => Math.abs(k.t - e.t) < .5) && !keep.some(k => Math.abs(k.t - e.t) < (all ? .05 : 1.1))) keep.push(e);
  return { duration: D, sounds: [...says, ...keep.map(({ size, ...e }) => ({ ...e, by: 'proposal' }))] };
}
/* ---- runs in the page: engine2d, scene.json player */
function readScene() {
  const A = window.__actors, S = window.__shots, P = window.__plan, O = [], end = +document.querySelector('[data-composition-id]').dataset.duration, shot = t => S.find(s => t < s.to) || S[S.length - 1];
  const far = s => { const z = typeof s.size === 'number' ? s.size : ({ wide: 260, full: 210, medium: 120, bust: 75, close: 50, tight: 32, insert: 30, table: 80 }[s.size] || 150); return Math.max(90, z * 1.6); };
  for (const id in A) { const m = A[id], at = t => { const p = m.where(t); return Math.max(-1, Math.min(1, p[0] / 220)); };
    for (const q of ['R', 'L']) for (const n of m.steps[q]) if (n.on > 0 && n.on < end) { let v = 90; try { const p = m.where(n.on - .1), r = m.where(n.on + .1); v = Math.hypot(p[0] - r[0], p[1] - r[1]) / .2; } catch (e) { } O.push({ kind: 'step', t: n.on, v, d: far(shot(n.on)), pan: at(n.on), by: 'movement' }); }
    for (const i of m.items || []) { const soft = /paper|letter|quill/.test(i.is || i.name || ''), book = /book/.test(i.is || i.name || ''); if (i.drop > 0 && i.drop < end && i.put) O.push({ kind: soft ? 'paper' : book ? 'soft_hit' : 'switch', t: i.drop, d: far(shot(i.drop)), pan: at(i.drop), db: -4, by: 'movement', ...(soft ? { dur: .7 } : {}) });
      for (const w of i.pen || []) O.push({ kind: 'writing', t: w.t0, dur: +(w.t1 - w.t0).toFixed(2), d: far(shot(w.t0)), pan: at(w.t0), by: 'movement' }); }
    for (const h of m.hits || []) if (h > 0 && h < end) O.push({ kind: 'knock', v: 300, t: h, d: far(shot(h)), pan: at(h), by: 'movement' }); }
  return { duration: end, sounds: O, lines: P.lines.map(l => [l.i, l.t0]) };
}
(async () => {
  let R;
  if (kind === 'film') { require('child_process').execFileSync(process.execPath, [path.join(E2, 'tools', 'cinema_events.js'), root], { stdio: 'ignore' }); const E = JSON.parse(fs.readFileSync(path.join(root, 'events.json'), 'utf8')); R = { duration: 0, sounds: Array.isArray(E) ? E : E.sounds }; }
  else {
    const missing = [], srv = http.createServer((q, r) => { const rel = decodeURIComponent(q.url.split('?')[0]).replace(/^\/+/, ''); let p = path.normalize(path.join(root, rel)); if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) p = rel ? find(path.join(SKILL, 'assets'), path.basename(rel)) : null; if (!p) { missing.push(rel); r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); });
    await new Promise(k => srv.listen(0, '127.0.0.1', k)); const chrome = [process.env.CHROME_PATH, '/usr/bin/google-chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean).find(p => fs.existsSync(p)); if (!chrome) throw new Error('Chrome not found. Set CHROME_PATH.');
    const b = await require(require.resolve('puppeteer-core', { paths: [E2] })).launch({ executablePath: chrome, args: ['--hide-scrollbars', ...(process.platform === 'linux' ? ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : [])], protocolTimeout: 120000 });
    try {
      const html = fs.readFileSync(file, 'utf8'), num = (k, d) => +(html.match(new RegExp(`data-${k}="([\\d.]+)"`)) || [])[1] || d, g = await b.newPage(); await g.setViewport({ width: num('width', 1920), height: num('height', 1080), deviceScaleFactor: .25 });
      await g.evaluateOnNewDocument(() => { window.__timelines = window.__timelines || {}; }); await g.setRequestInterception(true); g.on('request', q => { const u = q.url(); if (/gsap[^/]*\/dist\/gsap|gsap\.min\.js/.test(u)) return q.respond({ contentType: 'text/javascript', body: fs.readFileSync(path.join(E2, 'vendor', 'gsap.min.js')) }); return /^(http:\/\/127\.0\.0\.1|data:|blob:)/.test(u) ? q.continue() : q.abort(); });
      await g.goto(`http://127.0.0.1:${srv.address().port}/${encodeURIComponent(path.basename(file))}`, { waitUntil: 'load', timeout: 60000 }); await g.evaluate(() => document.fonts.ready.then(() => 1));
      if (kind === 'scene') await g.evaluate(() => __ready);
      R = await g.evaluate(kind === 'scene' ? readScene : readPage, all);
    } finally { await b.close(); srv.close(); }
  }
  R.sounds.forEach(e => { e.t = +(+e.t).toFixed(3); for (const k of ['v', 'd', 'pan']) if (k in e) e[k] = +(+e[k]).toFixed(2); }); R.sounds.sort((p, q) => p.t - q.t);
  if (kind === 'scene') { const J = JSON.parse(fs.readFileSync(path.join(root, 'scene.json'), 'utf8')), S = J.set || {}; R.voice = R.lines.filter(([i]) => J.voice?.[i]?.audio).map(([i, t]) => ({ file: J.voice[i].audio, t: +t.toFixed(3) })); delete R.lines; const w = S.weather, P = {}, d = S.draw; if (w === 'rain') P.rain = -33; if (w === 'storm') { P.rain = -30; P.storm_wind = -34; } if (w === 'windy') P.wind = -34; if (w === 'snow') P.snow_wind = -36; if (d === 'sea') P.sea = -30; if (d === 'street') P.crowd = -36; if (d === 'country') P[S.time === 'night' ? 'crickets' : 'birds'] = -36; if (d === 'room' || !d) P.room = -42; R.place = P; R.ground = d === 'country' ? 'grass' : d === 'sea' ? 'soft' : d === 'room' || !d ? 'wood' : 'stone'; for (const e of R.sounds) if (e.kind === 'step') e.ground = R.ground; }
  fs.writeFileSync(out, JSON.stringify({ made_by: 'scan.js', film: path.basename(root), ...R }, null, 1)); const c = {}; R.sounds.forEach(e => { const k = `${e.kind}${e.is ? ' ' + e.is : ''} (${e.by || 'physics'})`; c[k] = (c[k] || 0) + 1; });
  console.log(`${out}: ${R.sounds.length} sounds`, c, R.place ? 'place: ' + JSON.stringify(R.place) : ''); if (!R.sounds.length) console.log('Nothing found. Say it in the scene: data-sound="paper" on an element, or window.ONURONON_SOUNDS.');
})().catch(e => { console.error(e.message); process.exit(1); });
