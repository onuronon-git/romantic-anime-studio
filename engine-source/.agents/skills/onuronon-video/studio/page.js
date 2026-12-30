/* node page.js PAGE.html OUT.json [--step 0.5] [--pictures DIR]
   Plays an HTML scene (maps, motion graphics, text, photos in depth, SVG) by its clock and writes down what is on the screen:
   every text with its box, size and visible part, how much the picture changes, errors, and whether a jump in time gives the same picture. */
const fs = require('fs'), path = require('path'), http = require('http'), SKILL = path.resolve(__dirname, '..'), E2 = path.join(SKILL, 'engine2d');
const need = m => require(require.resolve(m, { paths: [E2] })), T = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp4': 'video/mp4', '.ttf': 'font/ttf', '.woff2': 'font/woff2' };
const find = (dir, name, deep = 2) => { for (const f of fs.readdirSync(dir, { withFileTypes: true })) { const p = path.join(dir, f.name); if (f.isFile() && f.name === name) return p; if (f.isDirectory() && deep) { const q = find(p, name, deep - 1); if (q) return q; } } return null; };

(async () => {
  const a = process.argv.slice(2), file = path.resolve(a[0]), out = a[1], opt = k => { const i = a.indexOf('--' + k); return i < 0 ? null : a[i + 1]; }, root = path.dirname(file);
  // a file the project does not have (an engine, a font, a map) comes from the skill, so examples need no copies
  const missing = new Set(), srv = http.createServer((q, r) => { const rel = decodeURIComponent(q.url.split('?')[0]).replace(/^\/+/, ''); let p = path.normalize(path.join(root, rel)); if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) p = rel ? find(path.join(SKILL, 'assets'), path.basename(rel)) : null; if (!p) { if (!/favicon/.test(rel)) missing.add(rel); r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': T[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(r); });
  await new Promise(k => srv.listen(0, '127.0.0.1', k));
  const chrome = [process.env.CHROME_PATH, '/usr/bin/google-chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean).find(p => fs.existsSync(p)); if (!chrome) throw new Error('Chrome not found. Set CHROME_PATH.');
  const html = fs.readFileSync(file, 'utf8'), num = (k, d) => +(html.match(new RegExp(`data-${k}="([\\d.]+)"`)) || [])[1] || d, W = num('width', 1920), H = num('height', 1080);
  const b = await need('puppeteer-core').launch({ executablePath: chrome, args: ['--hide-scrollbars', ...(process.platform === 'linux' ? ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : [])], protocolTimeout: 120000 });
  try {
    const g = await b.newPage(), errors = []; await g.setViewport({ width: W, height: H, deviceScaleFactor: .5 }); g.on('pageerror', e => errors.push(String(e.message).slice(0, 200)));
    await g.evaluateOnNewDocument(() => { window.__timelines = window.__timelines || {}; }); await g.setRequestInterception(true); g.on('request', q => { const u = q.url(); if (/gsap[^/]*\/dist\/gsap|gsap\.min\.js/.test(u)) return q.respond({ contentType: 'text/javascript', body: fs.readFileSync(path.join(E2, 'vendor', 'gsap.min.js')) }); return u.startsWith('http://127.0.0.1') || u.startsWith('data:') || u.startsWith('blob:') ? q.continue() : q.abort(); });
    await g.goto(`http://127.0.0.1:${srv.address().port}/${encodeURIComponent(path.basename(file))}`, { waitUntil: 'load', timeout: 60000 }); await g.evaluate(() => document.fonts.ready.then(() => 1));
    const dur = await g.evaluate(d => { const L = Object.values(window.__timelines || {}); window.__go = t => { if (window.__hfSeek) { window.__hfSeek(Math.max(0, t - .01)); window.__hfSeek(t); } else if (L.length) { for (const l of L) { l.pause(); if (t < l.time()) l.seek(Math.max(0, t - .01), false); l.seek(t, false); } } else if (window.renderAt) window.renderAt(t); }; return d || Math.max(0, ...L.map(l => l.duration())); }, num('duration', 0));
    if (!dur) throw new Error('This page has no clock: it needs window.__timelines, window.__hfSeek or window.renderAt, and data-duration.');
    const read = () => g.evaluate((W, H) => {
      const O = [], seen = new Map(), w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
      while ((n = w.nextNode())) { const s = n.nodeValue.replace(/\s+/g, ' ').trim(), e = n.parentElement; if (!s || !e || /^(SCRIPT|STYLE|TITLE|DESC|NOSCRIPT)$/i.test(e.tagName)) continue;
        // words that belong to one line of text are one text
        let q = e; const thin = p => { const c = getComputedStyle(p); return /^inline/.test(c.display) && !/absolute|fixed/.test(c.position) && (c.display === 'inline' || (c.backgroundImage === 'none' && /, 0\)$|transparent/.test(c.backgroundColor) && c.borderTopWidth === '0px')) || p.tagName.toLowerCase() === 'tspan'; }; while (q.parentElement && thin(q)) q = q.parentElement;
        const c0 = getComputedStyle(e), el = e.getBoundingClientRect(), sc = e.ownerSVGElement ? (e.getScreenCTM ? Math.hypot(e.getScreenCTM().a, e.getScreenCTM().b) : 1) : e.offsetHeight ? el.height / e.offsetHeight : 1, fs = parseFloat(c0.fontSize) * Math.min(3, Math.max(.2, sc));
        if (!seen.has(q)) seen.set(q, { s: [], R: [], e, fs, all: 0, vis: 0 }); const v = seen.get(q); v.s.push(s); const r = document.createRange(); r.selectNodeContents(n);
        // what boxes round this word cut off
        let fx0 = 0, fy0 = 0, fx1 = W, fy1 = H; for (let p = e; p && p !== document.body; p = p.parentElement) { const c = getComputedStyle(p); if (c.overflow !== 'visible' && c.display !== 'inline') { const r = p.getBoundingClientRect(); fx0 = Math.max(fx0, r.left); fy0 = Math.max(fy0, r.top); fx1 = Math.min(fx1, r.right); fy1 = Math.min(fy1, r.bottom); } }
        for (const o of r.getClientRects()) { if (o.width < .5 || o.height < .5) continue; const m = (o.top + o.bottom) / 2, k = Math.min(o.height, fs * .8) / 2, b = [o.left, m - k, o.right, m + k], A = (b[2] - b[0]) * (b[3] - b[1]), V = Math.max(0, Math.min(b[2], fx1) - Math.max(b[0], fx0)) * Math.max(0, Math.min(b[3], fy1) - Math.max(b[1], fy0)); v.R.push(b); v.all += A; v.vis += V; }
        if (/[\u0980-\u09ff]/.test(s)) { v.bn = 1; if (parseFloat(c0.letterSpacing) > .01) v.gap = 1; if (/^[\u0980-\u09ff\u200d]$/.test(s)) v.one = (v.one || 0) + 1; } }
      const solid = p => { const c = getComputedStyle(p), m = c.backgroundColor.match(/rgba?\(([^)]+)\)/), al = m ? (m[1].split(/[ ,/]+/)[3] ?? 1) : 0; let op = 1; for (let k = p; k; k = k.parentElement) op *= +getComputedStyle(k).opacity; return op > .6 && (+al > .5 || /^(IMG|VIDEO)$/.test(p.tagName) || (c.backdropFilter && c.backdropFilter !== 'none') || /url|gradient/.test(c.backgroundImage) && p.innerText?.trim()); };
      for (const [q, v] of seen) { if (!v.R.length || v.vis <= 0) continue; let op = 1, blur = 0, hid = 0; const x0 = Math.min(...v.R.map(r => r[0])), y0 = Math.min(...v.R.map(r => r[1])), x1 = Math.max(...v.R.map(r => r[2])), y1 = Math.max(...v.R.map(r => r[3]));
        for (let p = v.e; p && p !== document.documentElement; p = p.parentElement) { const c = getComputedStyle(p); op *= +c.opacity; if ((c.visibility === 'hidden' && p === v.e) || c.display === 'none') hid = 1; const m = c.filter.match(/blur\(([\d.]+)px/); if (m) blur = Math.max(blur, +m[1]); }
        if (hid || op < .03) continue; const c = getComputedStyle(v.e);
        // a plate in front hides this text
        const st = document.elementsFromPoint((v.R[0][0] + v.R[0][2]) / 2, (v.R[0][1] + v.R[0][3]) / 2), i = st.findIndex(p => p === v.e || p.contains(v.e)); if (i > 0 && st.slice(0, i).some(p => !v.e.contains(p) && solid(p))) continue;
        let id = q.id; for (let p = q; !id && p; p = p.parentElement) id = p.id ? p.id + '>' : ''; const s = v.s.join(' ');
        O.push({ s: s.slice(0, 90), n: s.split(' ').length, id, b: [x0, y0, x1, y1].map(Math.round), fs: +v.fs.toFixed(1), op: +op.toFixed(2), blur, cut: +(1 - v.vis / v.all).toFixed(3), ...(v.bn ? { bn: 1 } : {}), ...(v.gap || v.one > 2 ? { broken: 1 } : {}), hide: q.getAttribute('aria-hidden') === 'true' ? 1 : undefined }); }
      return O; }, W, H);
    const step = +(+opt('step') || Math.max(.4, dur / 45)).toFixed(3), pics = opt('pictures'), F = [], shots = []; if (pics) fs.mkdirSync(pics, { recursive: true });
    const shot = async () => Buffer.from(await g.screenshot({ type: 'jpeg', quality: 80 }));
    const go = t => g.evaluate(t => { window.__go(t); return new Promise(k => requestAnimationFrame(() => requestAnimationFrame(k))); }, t);
    for (let t = 0; t < dur - .02; t += step) { await go(t); const texts = await read(), im = await shot(); F.push({ t: +t.toFixed(2), texts }); shots.push(im); if (pics) fs.writeFileSync(path.join(pics, String(F.length - 1).padStart(3, '0') + '.jpg'), im); }
    const again = []; for (const i of [Math.floor(F.length * .7), Math.floor(F.length * .25), Math.floor(F.length * .5)]) { await go(F[i].t); again.push([i, await shot()]); }
    const tmp = pics || fs.mkdtempSync(path.join(require('os').tmpdir(), 'page_')); if (!pics) shots.forEach((im, i) => fs.writeFileSync(path.join(tmp, String(i).padStart(3, '0') + '.jpg'), im)); again.forEach(([i, im]) => fs.writeFileSync(path.join(tmp, `again_${String(i).padStart(3, '0')}.jpg`), im));
    fs.writeFileSync(out, JSON.stringify({ kind: 'page', name: path.basename(root), W, H, duration: dur, step, errors: [...new Set(errors)], missing: [...missing], frames: F, shots: tmp }));
  } finally { await b.close(); srv.close(); }
})().catch(e => { console.error(e.message); process.exit(1); });
