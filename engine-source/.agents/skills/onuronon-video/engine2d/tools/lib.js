/* Shared by the tools: a small local file server and a headless Chrome page. */
const http = require('http'), fs = require('fs'), path = require('path');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.wav': 'audio/wav', '.mp3': 'audio/mpeg' };
function serve(root) { return new Promise(ok => { const s = http.createServer((q, r) => { const p = path.normalize(path.join(root, decodeURIComponent(q.url.split('?')[0]))); if (!p.startsWith(path.normalize(root)) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'content-type': TYPES[path.extname(p)] || 'application/octet-stream', 'cache-control': 'no-store' }); fs.createReadStream(p).pipe(r); }); s.listen(0, '127.0.0.1', () => ok({ port: s.address().port, close: () => s.close() })); }); }
function chromePath() { const c = [process.env.CHROME_PATH, '/usr/bin/google-chrome', 'C:/Program Files/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe', 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].filter(Boolean); const f = c.find(p => fs.existsSync(p)); if (!f) throw new Error('Chrome not found. Set CHROME_PATH.'); return f; }
async function open(root, page, { w = 1920, h = 1080 } = {}) {
  const pp = require('puppeteer-core'), S = await serve(root), args = ['--hide-scrollbars', '--allow-file-access-from-files']; if (process.platform === 'linux') args.push('--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader');
  const b = await pp.launch({ executablePath: chromePath(), args, protocolTimeout: 600000 }), g = await b.newPage(); await g.setViewport({ width: w, height: h }); g.errors = [];
  g.on('pageerror', e => { g.errors.push(e.message); console.error('page error:', e.message); }); g.on('console', m => { if (m.type() === 'error') { g.errors.push(m.text()); console.error('console:', m.text()); } });
  await g.goto(`http://127.0.0.1:${S.port}/${page}`); return { page: g, close: async () => { await b.close(); S.close(); } };
}
const savePng = (f, d) => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64')); };
module.exports = { serve, open, savePng };
