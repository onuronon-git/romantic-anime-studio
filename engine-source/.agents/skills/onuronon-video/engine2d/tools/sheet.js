#!/usr/bin/env node
/* node sheet.js <character> <outdir>
   Draws the full character sheet from the live rig: turnaround, tilts, expressions, mouths, hands, body poses.
   Look at these before animating. If something is wrong here it will be wrong in the film. */
const { open, savePng } = require('./lib.js'), path = require('path'), fs = require('fs');
(async () => {
  const [,, name = 'clerk', out = 'sheets'] = process.argv, eng = path.resolve(__dirname, '..'), o = await open(eng, 'sheet.html'), g = o.page; await g.evaluate(n => boot(n), name);
  const poses = JSON.parse(fs.readFileSync(path.join(eng, 'characters/poses.json'), 'utf8')), S = (f, cells, cols, w, h) => g.evaluate((c, a, b, d) => sheet(c, a, b, d), cells, cols, w, h).then(d => { savePng(path.join(out, f), d); console.log(path.join(out, f)); });
  const body = { x: 230, y: 830, k: 4.55 }, head = { x: 230, y: 2660, k: 16 };
  await S('1_turnaround.png', [-90, -75, -45, -30, 0, 12, 30, 45, 58, 72, 80, 90].map(y => ({ label: `turn ${y}`, state: { yaw: y }, cam: body })), 6, 460, 860);
  await S('2_head_angles.png', [-18, 0, 20].flatMap(p => [0, 15, 32, 48, 90].map(y => ({ label: `turn ${y}  tilt ${p}`, state: { yaw: y, headPitch: p }, cam: head }))), 5, 460, 540);
  const ex = await g.evaluate(() => Object.keys(Engine2D.EXPRESSIONS)); await S('3_expressions.png', ex.flatMap(e => [0, 40].map(y => ({ label: `${e} ${y}`, state: { yaw: y, expr: e }, cam: head }))), 4, 460, 540);
  const mo = await g.evaluate(() => Engine2D.MOUTH); await S('4_mouths.png', Object.keys(mo).flatMap(m => [0, 38].map(y => ({ label: `mouth ${m}  ${y}`, state: { yaw: y, mouth: mo[m] }, cam: { x: 230, y: 4540, k: 28 } }))).concat([0, .5, 1].map(b => ({ label: `blink ${b}`, state: { blink: b }, cam: head }))), 6, 460, 540);
  savePng(path.join(out, '5_hands.png'), await g.evaluate(() => handSheet(6, 420, 420, 17)));
  await S('6_body_poses.png', Object.entries(poses).map(([k, v]) => ({ label: k, state: v, cam: { x: 270, y: 860, k: 4.6 } })), 6, 540, 890);
  await o.close();
})();
