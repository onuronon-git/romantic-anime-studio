/* Used by learn.py: keeps the scene open and measures it for each set of settings. */
const { open } = require('./lib.js'), rl = require('readline');
(async () => { const [,, proj, group] = process.argv, o = await open(proj, 'index.html'); await o.page.evaluate(() => __ready);
  for await (const line of rl.createInterface({ input: process.stdin })) { const { params, half } = JSON.parse(line);
    const r = await o.page.evaluate((p, group, half) => {
      if (group === 'speech') { Object.assign(Engine2D.SPEECH, p); const m = Engine2D.lipsync(__speech.cues), D = __speech.duration, env = __speech.env, R = __speech.envRate, N = 6, out = []; // six slices of the voice: odd ones to search, even ones to judge
        for (let s = half; s < N; s += 2) { const open = [], voice = []; for (let t = D * s / N; t < D * (s + 1) / N; t += 1 / 24) { let v = 0; for (let i = -3; i <= 3; i++) v += env[Math.max(0, Math.min(env.length - 1, Math.round((t + i * .04) * R)))]; v /= 7; open.push(m(t, v).open); voice.push(v); } const shut = __speech.cues.filter((c, i) => c.value === 'A' && c.start >= D * s / N && c.start < D * (s + 1) / N).map(c => m(c.start + .03, .3).open); if (Math.max(...voice) > .15) out.push({ open, voice, shut }); } return out; }
      __setLook(p); const T = __shots.flatMap(s => [.12, .3, .5, .7, .9].map(f => s.from + (s.to - s.from) * f)).filter((_, i) => i % 2 === half).slice(0, 6), c = document.createElement('canvas'); c.width = 480; c.height = 270; return T.map(t => { __renderAt(t); c.getContext('2d').drawImage(__app.canvas, 0, 0, 480, 270); return c.toDataURL('image/png').split(',')[1]; });
    }, params, group, half); process.stdout.write(JSON.stringify(r) + '\n'); }
  await o.close(); })();
