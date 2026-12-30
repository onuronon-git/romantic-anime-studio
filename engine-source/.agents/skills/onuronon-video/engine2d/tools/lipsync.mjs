#!/usr/bin/env node
/* node lipsync.mjs voice.mp3 out.json "the spoken text"
   Rhubarb finds the mouth shapes, ffmpeg gives the loudness curve used for small head accents. */
import { Rhubarb } from 'rhubarb-lip-sync-wasm'; import { execFileSync } from 'child_process'; import fs from 'fs';
const [,, voice, out, text = ''] = process.argv, raw = execFileSync('ffmpeg', ['-v', 'error', '-i', voice, '-ar', '16000', '-ac', '1', '-f', 's16le', '-'], { maxBuffer: 1 << 29 });
const log = console.log; console.log = () => {}; const r = await Rhubarb.getLipSync(raw, { dialogText: text }); console.log = log;
const s = new Int16Array(raw.buffer, raw.byteOffset, raw.length >> 1), hop = 16000 / 50, env = []; for (let i = 0; i + hop <= s.length; i += hop) { let e = 0; for (let j = 0; j < hop; j++) e += s[i + j] ** 2; env.push(Math.sqrt(e / hop) / 32768); }
const m = Math.max(...env) || 1; fs.writeFileSync(out, JSON.stringify({ duration: s.length / 16000, cues: r.mouthCues.map(c => ({ start: c.start, value: c.value })), envRate: 50, env: env.map(v => +(v / m).toFixed(3)) })); console.log('mouth shapes:', r.mouthCues.length); process.exit(0);
