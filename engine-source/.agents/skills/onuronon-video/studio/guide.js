/* node guide.js   makes PROJECT_GUIDE.pdf and SOUND_LICENCES.pdf in Project_Guide from the .md files beside them. Knows headings, tables, lists, pictures, quotes, bold, code. */
const fs = require('fs'), path = require('path'), E2 = path.resolve(__dirname, '../engine2d'), D = path.resolve(process.argv[2] || path.join(__dirname, '../../../../Project_Guide'));
const pp = require(require.resolve('puppeteer-core', { paths: [E2] }));
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;'), line = s => esc(s).split(/(`[^`]+`)/).map(p => p[0] === '`' ? `<code>${p.slice(1, -1)}</code>` : p.replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')).join('');
const read = name => { const L = fs.readFileSync(path.join(D, name + '.md'), 'utf8').split(/\r?\n/), O = []; let m;
for (let i = 0; i < L.length; i++) {
  const l = L[i]; if (!l.trim()) continue;
  if ((m = l.match(/^(#+) (.*)/))) O.push(`<h${m[1].length}>${line(m[2])}</h${m[1].length}>`);
  else if ((m = l.match(/^!\[(.*)\]\((.*)\)/))) O.push(`<figure><img src="data:image/jpeg;base64,${fs.readFileSync(path.join(D, m[2])).toString('base64')}"><figcaption>${line(m[1])}</figcaption></figure>`);
  else if (l[0] === '|') { const R = []; while (L[i]?.[0] === '|') R.push(L[i++].slice(1, -1).split('|').map(c => line(c.trim()))); i--; O.push(`<table><thead><tr>${R[0].map(c => `<th>${c}</th>`).join('')}</tr></thead>${R.slice(2).map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</table>`); }
  else if (l[0] === '>') O.push(`<blockquote>${line(l.slice(2))}</blockquote>`);
  else if (/^(- |\d+\. )/.test(l)) { const t = l[0] === '-' ? 'ul' : 'ol', R = []; while (/^(- |\d+\. )/.test(L[i] || '')) R.push(`<li>${line(L[i++].replace(/^(- |\d+\. )/, ''))}</li>`); i--; O.push(`<${t}>${R.join('')}</${t}>`); }
  else O.push(`<p>${line(l)}</p>`);
} return O; };
const css = `body{font:10.5pt/1.5 "Segoe UI",Inter,Arial,sans-serif;color:#1b2430}h1{font-size:25pt;line-height:1.15;margin:0 0 10pt;color:#0b2545}h2{font-size:16pt;margin:22pt 0 6pt;color:#0b2545;border-bottom:1.5pt solid #d9a441;padding-bottom:3pt}h3{font-size:12.5pt;margin:16pt 0 4pt;color:#134074}h1,h2,h3{break-after:avoid}p{margin:5pt 0}table{border-collapse:collapse;width:100%;margin:7pt 0;font-size:9.3pt}th{background:#0b2545;color:#fff;text-align:left}th,td{padding:4pt 6pt;border:.6pt solid #c9d3df;vertical-align:top}tr{break-inside:avoid}thead{display:table-header-group}thead,thead tr{break-after:avoid}tbody tr:first-child{break-before:avoid}tr:nth-child(odd) td{background:#f5f8fb}code{font:8.8pt Consolas,"JetBrains Mono",monospace;background:#eef2f6;padding:0 2pt;border-radius:2pt;overflow-wrap:anywhere}td:first-child code{white-space:nowrap}figure{display:inline-block;width:100%;margin:8pt 0;break-inside:avoid;break-after:avoid}img{width:62%;border-radius:4pt;display:block}figcaption{font-size:8.8pt;color:#55657a;margin-top:2pt}blockquote{margin:8pt 0;padding:5pt 10pt;background:#fdf6e6;border-left:3pt solid #d9a441}li{margin:2pt 0}`;
(async () => {
  const exe = [process.env.CHROME_PATH, '/usr/bin/google-chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean).find(p => fs.existsSync(p)); if (!exe) throw new Error('Chrome not found. Set CHROME_PATH.');
  const b = await pp.launch({ executablePath: exe, args: process.platform === 'linux' ? ['--no-sandbox'] : [] }), g = await b.newPage();
  for (const name of ['PROJECT_GUIDE', 'SOUND_LICENCES'].filter(n => fs.existsSync(path.join(D, n + '.md')))) {
  await g.setContent(`<!doctype html><html lang="en"><meta charset="utf-8"><title>Onuronon Video Studio: ${name.toLowerCase().replace('_', ' ')}</title><style>${css}</style>${read(name).join('\n')}`);
    await g.pdf({ path: path.join(D, name + '.pdf'), format: 'A4', printBackground: true, displayHeaderFooter: true, headerTemplate: '<span></span>', footerTemplate: '<div style="font-size:8px;width:100%;text-align:center;color:#778"><span class="pageNumber"></span> / <span class="totalPages"></span></div>', margin: { top: '16mm', bottom: '16mm', left: '16mm', right: '16mm' } }); console.log('written:', path.join(D, name + '.pdf')); }
  await b.close();
})();
