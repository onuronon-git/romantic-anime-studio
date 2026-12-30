#!/usr/bin/env node
/* node shots.js <project> <out.jpg> t1,t2,...  [cols] [cellWidth]   contact sheet of chosen moments */
const { open } = require('./lib.js'), fs = require('fs');
(async () => { const [,, proj, out, ts, cols = 3, cw = 640] = process.argv, o = await open(proj, 'index.html'), T = ts.split(',').map(Number); await o.page.evaluate(() => __ready);
  const d = await o.page.evaluate((T, cols, cw) => { const ch = Math.round(cw * 9 / 16), c = document.createElement('canvas'); c.width = cols * cw; c.height = Math.ceil(T.length / cols) * ch; const x = c.getContext('2d'); x.font = '20px sans-serif'; x.fillStyle = '#fff'; T.forEach((t, i) => { __renderAt(t); x.drawImage(__app.canvas, i % cols * cw, Math.floor(i / cols) * ch, cw, ch); x.fillText(t.toFixed(2), i % cols * cw + 8, Math.floor(i / cols) * ch + 24); }); return c.toDataURL('image/jpeg', .92); }, T, +cols, +cw);
  fs.writeFileSync(out, Buffer.from(d.split(',')[1], 'base64')); await o.close(); })();
