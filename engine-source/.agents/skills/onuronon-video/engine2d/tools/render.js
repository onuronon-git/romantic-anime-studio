#!/usr/bin/env node
/* node render.js <project> <out.mp4> [--fps 24] [--workers 3] [--from 0 --to 15.5]
   Quick render without HyperFrames, for tests. Also proves the engine is repeatable:
   a few frames are drawn again in random order and must be identical to the pixel. */
const { open } = require('./lib.js'), fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process'), H = d => require('crypto').createHash('md5').update(d).digest('hex');
const arg = (n, d) => { const i = process.argv.indexOf('--' + n); return i < 0 ? d : process.argv[i + 1]; };
(async () => {
  const [,, proj, out] = process.argv, fps = +arg('fps', 24), W = +arg('workers', Math.max(1, Math.min(4, os.cpus().length - 1))), dir = fs.mkdtempSync(path.join(os.tmpdir(), 'e2d-')), t0 = Date.now(); let dur, audio;
  const run = async w => { const o = await open(proj, 'index.html'), g = o.page; await g.evaluate(() => __ready); const m = await g.evaluate(() => { const r = document.querySelector('[data-composition-id]'), a = document.querySelector('audio'); return [+r.dataset.duration, a && a.getAttribute('src')]; }); dur = +arg('to', m[0]); audio = m[1]; const from = Math.round(+arg('from', 0) * fps), N = Math.round(dur * fps), shot = i => g.evaluate(t => { __renderAt(t); return __app.canvas.toDataURL('image/jpeg', .96); }, i / fps), keep = {};
    await shot(from + w);      // the browser changes its way of drawing lines after the first picture of a page
    for (let i = from + w; i < N; i += W) { const d = await shot(i); if ((i - w - from) % (W * 31) === 0) keep[i] = H(d); fs.writeFileSync(path.join(dir, `${String(i - from).padStart(5, '0')}.jpg`), Buffer.from(d.split(',')[1], 'base64')); }
    let bad = 0; for (const i of Object.keys(keep).reverse()) if (H(await shot(+i)) !== keep[i]) bad++; const errs = g.errors.filter(e => !/404/.test(e)); await o.close(); return [Object.keys(keep).length, bad, errs]; };
  const r = await Promise.all(Array.from({ length: W }, (_, w) => run(w))), again = r.reduce((s, q) => s + q[0], 0), bad = r.reduce((s, q) => s + q[1], 0), errs = r.flatMap(q => q[2]);
  const a = audio && fs.existsSync(path.join(proj, audio)) ? [      // a film without speech has no sound file
    '-ss', arg('from', '0'), '-i', path.join(proj, audio)] : []; execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(fps), '-i', path.join(dir, '%05d.jpg'), ...a, '-c:v', 'libx264', '-crf', '16', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out]);
  const n = fs.readdirSync(dir).length; fs.rmSync(dir, { recursive: true }); console.log(`${n} frames in ${((Date.now() - t0) / 1000).toFixed(0)} s. Repeatability: ${again - bad} of ${again} redrawn frames identical.` + (errs.length ? ' ERRORS: ' + errs.join('; ') : '')); if (bad || errs.length) process.exit(1);
})();
