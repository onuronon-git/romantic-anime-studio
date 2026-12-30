/**
 * Onuronon Motion Graphics & UI/UX Engine v1.0 — Pure ES Module Bridge for Remotion & Node.js
 *
 * Pure deterministic helpers driven by `const t = frame / fps`:
 *   import { MGRAPH_THEMES, formatOdometer, evaluateProgress, evaluateTypingText,
 *            evaluateCursorPath, evaluateStrokeOffset } from "./onuronon_mograph_remotion.mjs";
 */

export const MGRAPH_THEMES = {
  dark:      { bg: "#090d14", accent: "#F4B942", accent2: "#00E5FF", text: "#f3f7fc" },
  navy:      { bg: "#001f3d", accent: "#F4B942", accent2: "#ACEAD7", text: "#f3f7fc" },
  editorial: { bg: "#f4f5f7", accent: "#d92638", accent2: "#0b6f94", text: "#101824" },
};

export function clamp01(u) {
  return Math.max(0, Math.min(1, u));
}

export function easeOutCubic(u) {
  const x = clamp01(u);
  return 1 - Math.pow(1 - x, 3);
}

export function easeInOutCubic(u) {
  const x = clamp01(u);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
}

export function evaluateProgress(t, startTime, duration, easeFn = easeOutCubic) {
  if (duration <= 0) return t >= startTime ? 1 : 0;
  return easeFn(clamp01((t - startTime) / duration));
}

export function formatOdometer(fromVal, toVal, progress01, opts = {}) {
  const { decimals = 0, prefix = "", suffix = "", thousandsSep = "," } = opts;
  const v = fromVal + (toVal - fromVal) * clamp01(progress01);
  const parts = v.toFixed(decimals).split(".");
  parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, thousandsSep);
  return `${prefix}${parts.join(".")}${suffix}`;
}

export function evaluateStrokeOffset(totalLength, progress01) {
  return totalLength * (1 - clamp01(progress01));
}

export function evaluateTypingText(fullText, t, startTime, duration, placeholder = "") {
  if (t < startTime) return { text: placeholder, isPlaceholder: true, caretVisible: false };
  const u = clamp01((t - startTime) / Math.max(0.01, duration));
  const count = Math.round(u * fullText.length);
  const caretVisible = t <= startTime + duration + 0.25 && Math.floor((t - startTime) * 3) % 2 === 0;
  if (count <= 0) return { text: placeholder, isPlaceholder: true, caretVisible };
  return { text: fullText.slice(0, count), isPlaceholder: false, caretVisible };
}

/**
 * Evaluate smooth eased cursor position & click ripple radius along timed waypoints:
 *   waypoints = [{ t: 0, x: 100, y: 200 }, { t: 0.7, x: 420, y: 180, click: true }, ...]
 */
export function evaluateCursorPath(t, waypoints) {
  if (!waypoints || !waypoints.length) return { x: 0, y: 0, scale: 1, ripple: 0 };
  if (t <= waypoints[0].t) return { x: waypoints[0].x, y: waypoints[0].y, scale: 1, ripple: 0 };
  let x = waypoints[waypoints.length - 1].x;
  let y = waypoints[waypoints.length - 1].y;
  for (let i = 0; i < waypoints.length - 1; i++) {
    const a = waypoints[i], b = waypoints[i + 1];
    if (t >= a.t && t <= b.t) {
      const p = easeInOutCubic((t - a.t) / Math.max(1e-4, b.t - a.t));
      x = a.x + (b.x - a.x) * p;
      y = a.y + (b.y - a.y) * p;
      break;
    }
  }
  let scale = 1, ripple = 0;
  for (const wp of waypoints) {
    if (!wp.click) continue;
    const dt = t - wp.t;
    if (dt >= 0 && dt <= 0.42) {
      if (dt < 0.08) scale = 1 - 0.18 * (dt / 0.08);
      else if (dt < 0.20) scale = 0.82 + 0.18 * ((dt - 0.08) / 0.12);
      ripple = clamp01(dt / 0.42);
    }
  }
  return { x, y, scale, ripple };
}

/**
 * Evaluate a continuous single-page Infinite World camera transform (`translate3d(...) scale(...)`)
 * across timed board stops: [{ tStart, tEnd, cx, cy, scale, liftScale? }, ...]
 */
export function evaluateWorldCamera(t, stops, viewportW = 1920, viewportH = 1080) {
  if (!stops || !stops.length) return { x: viewportW * 0.5, y: viewportH * 0.5, scale: 1, transform: "translate3d(0px, 0px, 0px) scale(1)" };
  let x = stops[0].cx, y = stops[0].cy, scale = stops[0].scale || 1;
  for (let i = 0; i < stops.length; i++) {
    const cur = stops[i];
    if (t <= cur.tEnd) {
      x = cur.cx; y = cur.cy; scale = cur.scale || 1;
      break;
    }
    const nxt = stops[i + 1];
    if (!nxt) {
      x = cur.cx; y = cur.cy; scale = cur.scale || 1;
      break;
    }
    if (t < nxt.tStart) {
      const u = clamp01((t - cur.tEnd) / Math.max(1e-4, nxt.tStart - cur.tEnd));
      const e = easeInOutCubic(u);
      x = cur.cx + (nxt.cx - cur.cx) * e;
      y = cur.cy + (nxt.cy - cur.cy) * e;
      const baseScale = (cur.scale || 1) + ((nxt.scale || 1) - (cur.scale || 1)) * e;
      const lift = nxt.liftScale ? (nxt.liftScale - baseScale) * Math.sin(Math.PI * u) : 0;
      scale = baseScale + lift;
      break;
    }
  }
  const tx = viewportW * 0.5 - x * scale;
  const ty = viewportH * 0.5 - y * scale;
  return { x, y, scale, transform: `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0px) scale(${scale.toFixed(5)})` };
}

export const ELEMENT_STYLES = [
  "fade", "slide-left", "slide-right", "slide-up", "slide-down",
  "mask-up", "mask-left", "mask-right", "pop-scale", "zoom-drop",
  "blur-focus", "flip-3d", "iris-circle",
];

/**
 * Evaluate independent per-element enter & exit CSS style for Remotion React components.
 */
export function evaluateElementStyle(t, cfg = {}) {
  const {
    enterAt = 0, enterDur = 0.55, enterStyle = "slide-up",
    exitAt = Infinity, exitDur = 0.45, exitStyle = "fade",
    distance = 68,
  } = cfg;

  const mapState = (style, u, isExit) => {
    const inv = isExit ? u : (1 - u);
    const s = { opacity: isExit ? 1 - u : u, transform: "none", filter: "none", clipPath: "none" };
    if (style === "slide-left")  s.transform = `translateX(${(isExit ? -distance * inv : distance * inv).toFixed(1)}px)`;
    if (style === "slide-right") s.transform = `translateX(${(isExit ? distance * inv : -distance * inv).toFixed(1)}px)`;
    if (style === "slide-up")    s.transform = `translateY(${(isExit ? -distance * inv : distance * inv).toFixed(1)}px)`;
    if (style === "slide-down")  s.transform = `translateY(${(isExit ? distance * inv : -distance * inv).toFixed(1)}px)`;
    if (style === "pop-scale")   s.transform = `scale(${(1 - 0.18 * inv).toFixed(4)})`;
    if (style === "zoom-drop")   s.transform = `scale(${(1 + 0.16 * inv).toFixed(4)})`;
    if (style === "blur-focus")  { s.filter = `blur(${(14 * inv).toFixed(2)}px)`; s.transform = `scale(${(1 + (isExit ? -0.03 : 0.03) * inv).toFixed(4)})`; }
    if (style === "flip-3d")     s.transform = `perspective(1000px) rotateY(${((isExit ? 28 : -28) * inv).toFixed(2)}deg)`;
    if (style === "mask-up")     s.clipPath = isExit ? `inset(0% 0% ${(inv * 100).toFixed(1)}% 0%)` : `inset(${(inv * 100).toFixed(1)}% 0% 0% 0%)`;
    if (style === "mask-left")   s.clipPath = isExit ? `inset(0% 0% 0% ${(inv * 100).toFixed(1)}%)` : `inset(0% ${(inv * 100).toFixed(1)}% 0% 0%)`;
    if (style === "mask-right")  s.clipPath = isExit ? `inset(0% ${(inv * 100).toFixed(1)}% 0% 0%)` : `inset(0% 0% 0% ${(inv * 100).toFixed(1)}%)`;
    if (style === "iris-circle") s.clipPath = `circle(${((1 - inv) * 125).toFixed(1)}% at 50% 50%)`;
    return s;
  };

  if (t < enterAt) return mapState(enterStyle, 0, false);
  if (t < enterAt + enterDur) return mapState(enterStyle, easeOutCubic((t - enterAt) / Math.max(0.01, enterDur)), false);
  if (t >= exitAt) return mapState(exitStyle, easeInOutCubic((t - exitAt) / Math.max(0.01, exitDur)), true);
  return { opacity: 1, transform: "none", filter: "none", clipPath: "none" };
}

export const LIQUID_GLASS_STYLES = {
  cool: {
    backdropFilter: "blur(24px) saturate(190%) brightness(1.10)",
    border: "1.5px solid rgba(255,255,255,0.36)",
    background: "linear-gradient(142deg, rgba(255,255,255,0.24) 0%, rgba(215,238,255,0.10) 45%, rgba(255,255,255,0.16) 100%)",
  },
  warm: {
    backdropFilter: "blur(24px) saturate(190%) brightness(1.08)",
    border: "1.5px solid rgba(255,232,182,0.42)",
    background: "linear-gradient(142deg, rgba(255,244,220,0.22) 0%, rgba(244,185,66,0.10) 48%, rgba(255,255,255,0.14) 100%)",
  },
};

/** Deterministic One-Take container morph (`morphRect`) interpolating {left, top, width, height, borderRadius}. */
export function evaluateMorphBox(t, startTime, duration, fromBox, toBox) {
  const u = evaluateProgress(t, startTime, duration, easeInOutCubic);
  const lerp = (a, b) => a + (b - a) * u;
  return {
    left: lerp(fromBox.left, toBox.left),
    top: lerp(fromBox.top, toBox.top),
    width: lerp(fromBox.width, toBox.width),
    height: lerp(fromBox.height, toBox.height),
    borderRadius: lerp(fromBox.borderRadius ?? 28, toBox.borderRadius ?? 28),
  };
}

/**
 * Deterministic Hyperbolic Logarithmic Scale-Dive Camera v2.2 (1x -> 300x -> 1x):
 * Interpolates log(zoom) linearly AND keeps the dive target/origin pinned on a straight
 * monotonic screen-space trajectory (ZERO off-screen whip/flyaway during zoom-in or zoom-out!).
 */
export function evaluateLogScaleDive(t, startTime, duration, fromState, toState, viewportW = 1920, viewportH = 1080) {
  const u = evaluateProgress(t, startTime, duration, easeInOutCubic);
  const lerp = (a, b) => a + (b - a) * u;
  const z0 = Math.max(0.01, fromState.zoom || 1);
  const z1 = Math.max(0.01, toState.zoom || 1);
  const logZ = lerp(Math.log(z0), Math.log(z1));
  const zoom = Math.exp(logZ);
  let x, y;
  if (Math.abs(Math.log(z1) - Math.log(z0)) < 1e-4) {
    x = lerp(fromState.x, toState.x);
    y = lerp(fromState.y, toState.y);
  } else if (z1 > z0) {
    const f = (1 - u) * (z0 / zoom);
    x = toState.x - (toState.x - fromState.x) * f;
    y = toState.y - (toState.y - fromState.y) * f;
  } else {
    const f = u * (z1 / zoom);
    x = fromState.x + (toState.x - fromState.x) * f;
    y = fromState.y + (toState.y - fromState.y) * f;
  }
  const sx = lerp(fromState.screenX ?? viewportW * 0.5, toState.screenX ?? viewportW * 0.5);
  const sy = lerp(fromState.screenY ?? viewportH * 0.5, toState.screenY ?? viewportH * 0.5);
  const tx = sx - x * zoom;
  const ty = sy - y * zoom;
  return { x, y, zoom, transform: `translate3d(${tx.toFixed(3)}px, ${ty.toFixed(3)}px, 0px) scale(${zoom.toFixed(6)})` };
}
