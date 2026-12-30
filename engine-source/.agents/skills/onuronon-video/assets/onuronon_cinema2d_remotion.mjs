/**
 * Onuronon 2D Cartoon Cinema Engine v3.0 — Pure ES Module Bridge for Remotion & Node.js
 *
 * Supports both Lightweight Mode (`lite` = v2.1) and Heavy Natural Mode (`natural` = v3.0):
 *   import { ENGINE_TIERS, steppedTime, solve2BoneIK, calcOpticalBlurPx, evaluateWalkCycle,
 *            asymmetricBreath, evaluateBlink, evaluateEyeSaccade, textToViseme, deterministicFlicker,
 *            handheldFloat, dampedFollowThrough, sampleWind, sampleAtmosphere, getLightningFlash,
 *            evaluateWindRibbon, VISEME_SVG_PATHS, LENS_PRESETS } from "./onuronon_cinema2d_remotion.mjs";
 */

export const ENGINE_TIERS = {
  lite: { id: "lite", label: "Lightweight Cinema (v2.1)", modules: ["onuronon_cinema2d.js"] },
  natural: { id: "natural", label: "Heavy Natural Cinema (v3.0)", modules: ["onuronon_cinema2d.js", "onuronon_nature_fx.js", "onuronon_mesh_rig.js"] },
};

const RAD2DEG = 180 / Math.PI;

export const LENS_PRESETS = {
  "24mm": { perspective: 720, lensK: 14.0 },
  "28mm": { perspective: 820, lensK: 15.5 },
  "35mm": { perspective: 950, lensK: 17.5 },
  "50mm": { perspective: 1150, lensK: 20.0 },
  "85mm": { perspective: 1550, lensK: 26.0 },
  "135mm": { perspective: 2100, lensK: 32.0 },
};

export const SHOT_PRESETS = {
  EXTREME_WIDE:        { lens: "24mm", camX: 0, camY: -12, camZ: -145, camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 5.6, focusZ: -120, handheld: 0.25 },
  WIDE_ESTABLISHING:   { lens: "24mm", camX: 0, camY: 0,   camZ: -85,  camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 3.5, focusZ: -60,  handheld: 0.40 },
  MEDIUM_STORY:        { lens: "35mm", camX: 0, camY: 0,   camZ: 0,    camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 2.2, focusZ: 0,    handheld: 0.55 },
  MEDIUM_CLOSE:        { lens: "50mm", camX: 0, camY: 0,   camZ: 120,  camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 1.8, focusZ: 0,    handheld: 0.65 },
  CLOSE_UP:            { lens: "85mm", camX: 0, camY: 0,   camZ: 235,  camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 1.5, focusZ: 0,    handheld: 0.72 },
  EXTREME_CLOSE_UP:    { lens: "135mm",camX: 0, camY: 0,   camZ: 345,  camRot: 0, camPitch: 0,   camYaw: 0,   fStop: 1.4, focusZ: 0,    handheld: 0.85 },
  LOW_ANGLE_HERO:      { lens: "28mm", camX: 0, camY: 42,  camZ: 75,   camRot: 0, camPitch: 5.5, camYaw: 0,   fStop: 1.8, focusZ: 0,    handheld: 0.55 },
  HIGH_ANGLE_OVERVIEW: { lens: "35mm", camX: 0, camY: -55, camZ: -70,  camRot: 0, camPitch: -6.5,camYaw: 0,   fStop: 3.2, focusZ: 0,    handheld: 0.45 },
  DUTCH_TENSION:       { lens: "35mm", camX: 0, camY: 0,   camZ: 95,   camRot: -5.5, camPitch: 0, camYaw: 0,  fStop: 1.6, focusZ: 0,    handheld: 0.95 },
  ORBIT_LEFT:          { lens: "50mm", camX: -45, camY: 0, camZ: 60,   camRot: 0, camPitch: 0,   camYaw: -9.5,fStop: 1.8, focusZ: 0,    handheld: 0.55 },
  ORBIT_RIGHT:         { lens: "50mm", camX: 45,  camY: 0, camZ: 60,   camRot: 0, camPitch: 0,   camYaw: 9.5, fStop: 1.8, focusZ: 0,    handheld: 0.55 },
};

export function resolveCameraSpec(specOrName, cameraMap = {}) {
  let raw = typeof specOrName === "string"
    ? (cameraMap[specOrName] || SHOT_PRESETS[specOrName] || {})
    : (specOrName || {});
  if (raw.preset && SHOT_PRESETS[raw.preset]) {
    raw = { ...SHOT_PRESETS[raw.preset], ...raw };
  }
  const out = { ...raw };
  if (out.lens && LENS_PRESETS[out.lens]) {
    out.perspective = LENS_PRESETS[out.lens].perspective;
    out.lensK = LENS_PRESETS[out.lens].lensK;
  }
  delete out.preset;
  delete out.lens;
  return out;
}

export const VISEME_SVG_PATHS = {
  REST: "M -30 0 Q 0 5 30 -1",
  MBP: "M -28 1 Q 0 2 28 1",
  FV: "M -26 0 Q 0 6 26 0 M -16 3 Q 0 8 16 3",
  AI: "M -28 -3 Q 0 -7 28 -3 Q 20 18 0 19 Q -20 18 -28 -3 Z",
  E: "M -34 -2 Q 0 -5 34 -2 Q 24 10 0 11 Q -24 10 -34 -2 Z",
  O: "M -14 -7 Q 0 -13 14 -7 Q 19 8 0 14 Q -19 8 -14 -7 Z",
  SMILE: "M -34 -3 Q 0 14 34 -6",
  FROWN: "M -30 8 Q 0 -6 30 7",
};

export function steppedTime(t, fps = 12) {
  return Math.floor(t * fps + 1e-6) / fps;
}

export function smoothstep(edge0, edge1, x) {
  const u = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0 || 1e-6)));
  return u * u * (3 - 2 * u);
}

export const ANATOMY_LIMITS = {
  shoulder: [-55, 145],
  elbowFlex: [0, 142],
  wrist: [-48, 52],
  neck: [-24, 28],
  spine: [-18, 24],
  hip: [-45, 115],
  kneeFlex: [0, 138],
};

function clampVal(v, lo, hi) {
  return Math.max(lo, Math.min(hi, v));
}

export function solve2BoneIK(rx, ry, tx, ty, L1, L2, bendDir = 1, opts = {}) {
  const dir = bendDir === -1 ? -1 : 1;
  const { restUpperDeg = 0, restLowerDeg = 0, upperRange = [-180, 180], maxFlexDeg = 142 } = opts;
  const dx = tx - rx;
  const dy = ty - ry;
  const rawDist = Math.hypot(dx, dy);
  const minFlexRad = ((180 - maxFlexDeg) * Math.PI) / 180;
  const minDist = Math.max(Math.abs(L1 - L2) + 1.0, Math.sqrt(Math.max(1, L1 * L1 + L2 * L2 - 2 * L1 * L2 * Math.cos(minFlexRad))));
  const maxDist = L1 + L2 - 0.5;
  const d = Math.max(minDist, Math.min(maxDist, rawDist));

  const baseAngle = Math.atan2(dy, dx);
  const cosA = clampVal((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
  const cosB = clampVal((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1);

  const upperDeg = clampVal((baseAngle + dir * Math.acos(cosA)) * RAD2DEG, upperRange[0], upperRange[1]);
  const flexMag = clampVal((Math.PI - Math.acos(cosB)) * RAD2DEG, 0, maxFlexDeg);
  const lowerLocalDeg = -dir * flexMag;
  const lowerWorldDeg = upperDeg + lowerLocalDeg;
  const uRad = (upperDeg * Math.PI) / 180;
  const lwRad = (lowerWorldDeg * Math.PI) / 180;
  const jx = rx + L1 * Math.cos(uRad);
  const jy = ry + L1 * Math.sin(uRad);

  return {
    upperDeg,
    lowerLocalDeg,
    lowerWorldDeg,
    localUpperRot: upperDeg - restUpperDeg,
    localLowerRot: lowerLocalDeg - (restLowerDeg - restUpperDeg),
    flexMagDeg: flexMag,
    jointX: jx,
    jointY: jy,
    endX: jx + L2 * Math.cos(lwRad),
    endY: jy + L2 * Math.sin(lwRad),
    clamped: rawDist > maxDist || rawDist < minDist,
  };
}

export function evaluateWalkCycle(t, opts = {}) {
  const { cycleHz = 0.95, strideX = 78, liftY = 28, bobY = 11, poseFps = 12 } = opts;
  const ph = steppedTime(t, poseFps) * cycleHz * Math.PI * 2;
  return {
    hipBobY: -Math.abs(Math.sin(ph)) * bobY,
    torsoLeanDeg: 4.5 + Math.cos(ph * 2) * 1.4,
    headBobDeg: -Math.cos(ph * 2 - 0.5) * 2.2,
    footL: { x: Math.sin(ph) * strideX, y: -Math.max(0, Math.cos(ph)) * liftY },
    footR: { x: Math.sin(ph + Math.PI) * strideX, y: -Math.max(0, Math.cos(ph + Math.PI)) * liftY },
    armLDeg: -Math.sin(ph) * 26,
    armRDeg: Math.sin(ph) * 26,
    forearmLDeg: -14 - Math.max(0, -Math.sin(ph - 0.35)) * 22,
    forearmRDeg: -14 - Math.max(0, Math.sin(ph - 0.35)) * 22,
    coatTailDeg: -8 - Math.sin(ph * 2 - 0.7) * 7.5,
  };
}

export function dampedFollowThrough(parentAngleFn, t, lagSec = 0.11, dragGain = 0.55, windAmp = 1.6) {
  const vel = (parentAngleFn(t) - parentAngleFn(Math.max(0, t - lagSec))) / Math.max(0.01, lagSec);
  const flutter = windAmp * (0.65 * Math.sin(t * 4.2 + 0.5) + 0.35 * Math.sin(t * 9.1 + 1.7));
  return -vel * 0.045 * dragGain + flutter;
}

export function asymmetricBreath(t, breathsPerMin = 15, phaseOffset = 0) {
  const u = ((t * (breathsPerMin / 60.0) + phaseOffset) % 1 + 1) % 1;
  return u < 0.38
    ? 0.5 - 0.5 * Math.cos((u / 0.38) * Math.PI)
    : 0.5 + 0.5 * Math.cos(((u - 0.38) / 0.62) * Math.PI);
}

export function evaluateBlink(t, blinkTimes = [1.15, 3.85, 6.4]) {
  let closed = 0;
  for (const bt of blinkTimes) {
    const dt = t - bt;
    if (dt >= 0 && dt <= 0.17) {
      if (dt < 0.05) closed = Math.max(closed, dt / 0.05);
      else if (dt < 0.08) closed = 1.0;
      else closed = Math.max(closed, 1.0 - (dt - 0.08) / 0.09);
    }
  }
  return closed;
}

export function evaluateEyeSaccade(t, keyframes) {
  if (!keyframes || keyframes.length === 0) return { x: 0, y: 0 };
  if (t <= keyframes[0].t) return { x: keyframes[0].x, y: keyframes[0].y };
  for (let i = 0; i < keyframes.length - 1; i++) {
    const a = keyframes[i], b = keyframes[i + 1];
    if (t < b.t) {
      const moveStart = b.t - 0.065;
      if (t <= moveStart) return { x: a.x, y: a.y };
      const p = smoothstep(moveStart, b.t, t);
      return { x: a.x + (b.x - a.x) * p, y: a.y + (b.y - a.y) * p };
    }
  }
  const last = keyframes[keyframes.length - 1];
  return { x: last.x, y: last.y };
}

export function textToViseme(text, progress01) {
  if (!text || progress01 <= 0.01 || progress01 >= 0.99) return "REST";
  const clean = text.toLowerCase().replace(/[^a-z ]/g, "");
  if (!clean.length) return "REST";
  const idx = Math.min(clean.length - 1, Math.floor(progress01 * clean.length));
  const ch = clean[idx];
  if (ch === " ") return "REST";
  if ("mbp".includes(ch)) return "MBP";
  if ("fv".includes(ch)) return "FV";
  if ("ouqw".includes(ch)) return "O";
  if ("ei".includes(ch)) return "E";
  if ("a".includes(ch)) return "AI";
  return idx % 2 === 0 ? "E" : "AI";
}

export function calcOpticalBlurPx(planeZ, focusZ, fStop = 1.8, lensK = 20.0) {
  const f = Math.max(1.0, fStop);
  const effectiveDist = Math.max(0.0, Math.abs(planeZ - focusZ) - 25.0);
  const denom = Math.max(260, 680 - focusZ * 0.25);
  return Math.min(13.0, Math.max(0.0, (lensK / f) * (effectiveDist / denom) * 2.1));
}

export function deterministicFlicker(t, depth = 0.16, seed = 1.7) {
  const w =
    0.45 * Math.sin(2 * Math.PI * 2.3 * t + seed) +
    0.30 * Math.sin(2 * Math.PI * 5.7 * t + seed * 2.1) +
    0.16 * Math.sin(2 * Math.PI * 11.3 * t + seed * 3.4) +
    0.09 * Math.sin(2 * Math.PI * 17.9 * t + seed * 0.7);
  return 1.0 + depth * w;
}

export function handheldFloat(t, amount = 1.0) {
  return {
    x: amount * (3.2 * Math.sin(0.85 * t + 0.4) + 1.4 * Math.sin(1.95 * t + 1.8)),
    y: amount * (2.4 * Math.cos(0.72 * t + 1.1) + 1.1 * Math.sin(2.15 * t + 0.2)),
    rot: amount * 0.18 * Math.sin(0.63 * t + 2.2),
  };
}

export const ATMOSPHERE_PRESETS = {
  dawn:   { skyTop: "#131b36", skyMid: "#3c3b5e", skyLow: "#d98962", horizon: "#f5c28b", waterDeep: "#142038", waterLight: "#e09c72" },
  day:    { skyTop: "#173e6b", skyMid: "#3e78a8", skyLow: "#90bed6", horizon: "#d4e6eb", waterDeep: "#0e2f4f", waterLight: "#7cb4cf" },
  golden: { skyTop: "#162442", skyMid: "#5b3b4e", skyLow: "#d97b42", horizon: "#ffca7a", waterDeep: "#131d33", waterLight: "#f0a459" },
  dusk:   { skyTop: "#0a1124", skyMid: "#1e2a4a", skyLow: "#6b4757", horizon: "#c47d64", waterDeep: "#081224", waterLight: "#8a6063" },
  storm:  { skyTop: "#070c17", skyMid: "#131f30", skyLow: "#26384a", horizon: "#3e5566", waterDeep: "#060e1a", waterLight: "#3b566b" },
  night:  { skyTop: "#040812", skyMid: "#0a162b", skyLow: "#132744", horizon: "#233f5e", waterDeep: "#030914", waterLight: "#4c7aa3" },
};

export function sampleWind(x, y, t, opts = {}) {
  const { base = 0.45, gust = 0.55, freq = 1.0 } = opts;
  const spatial = x * 0.0022 + y * 0.0011;
  const w1 = Math.sin(t * 1.15 * freq - spatial);
  const w2 = 0.55 * Math.sin(t * 2.65 * freq - spatial * 1.9 + 1.3);
  const w3 = 0.25 * Math.sin(t * 5.4 * freq - spatial * 3.4 + 2.7);
  const surge = Math.pow(0.5 + 0.5 * Math.sin(t * 0.48 * freq + 0.4), 2.0);
  return base + gust * (0.45 * w1 + 0.35 * w2 + 0.2 * w3 + 0.55 * surge);
}

export function getLightningFlash(t, strikeTimes = [1.85, 4.4]) {
  let peak = 0;
  for (const st of strikeTimes) {
    const dt = t - st;
    if (dt >= 0 && dt <= 0.42) {
      const p1 = Math.exp(-dt * 26) * (dt < 0.14 ? 1.0 : 0.25);
      const dt2 = dt - 0.13;
      const p2 = dt2 >= 0 ? 0.82 * Math.exp(-dt2 * 18) : 0;
      peak = Math.max(peak, clampVal(p1 + p2, 0, 1));
    }
  }
  return peak;
}

export function evaluateWindRibbon(anchorX, anchorY, length, segments, t, opts = {}) {
  const segCount = Math.max(4, segments || 14);
  const {
    baseAngle = Math.PI * 0.62,
    windStrength = 1.0,
    gravity = 0.42,
    waveSpeed = 5.2,
    waveFreq = 2.1,
    startHalfWidth = 28,
    endHalfWidth = 74,
    windDir = -1,
    wind = { base: 0.55, gust: 0.65, freq: 1.0 },
  } = opts;
  const windSample = sampleWind(anchorX, anchorY, t, wind);
  const pts = [];
  let x = anchorX, y = anchorY;
  const stepLen = length / segCount;
  for (let i = 0; i <= segCount; i++) {
    const s = i / segCount;
    const hw = startHalfWidth + (endHalfWidth - startHalfWidth) * Math.pow(s, 0.85);
    pts.push({ x, y, halfWidth: hw, wave: 0 });
    if (i === segCount) break;
    const flex = Math.pow(s, 1.15);
    const ripple =
      Math.sin(s * Math.PI * waveFreq - t * waveSpeed) * 0.24 * flex +
      Math.sin(s * Math.PI * waveFreq * 1.9 - t * waveSpeed * 1.45 + 1.1) * 0.11 * flex;
    const windPush = clampVal(windSample * windStrength, -0.5, 2.2) * flex;
    const dx = Math.cos(baseAngle) * (1 - 0.35 * flex) + windDir * windPush * 0.95;
    const dy = Math.sin(baseAngle) * (1 - 0.25 * flex) + gravity * (1 - 0.35 * windPush) + ripple;
    const norm = Math.hypot(dx, dy) || 1;
    x += (dx / norm) * stepLen;
    y += (dy / norm) * stepLen;
    pts[i].wave = ripple;
  }
  return pts;
}
