/* ==========================================================================
 * Onuronon Animated Historical Map & Route Engine v2.0 (After-Effects Grade)
 * Commercial-Safe · Offline Natural Earth 50m (242 Countries & Islands, PD)
 *
 * v2.0 Upgrades:
 *  - True Stateless After-Effects Keyframe Camera Rig (`addCameraKeyframe`,
 *    `flyTo`, `focusFeature`, `holdDrift`, `bindCameraClock`) — 100% deterministic
 *    across parallel random-seek Chromium workers!
 *  - Parabolic Van-Wijk Zoom-Arcs (`arcZoom`) for cinematic long-distance flights
 *    (pull up smoothly across oceans -> descend tightly into 8x-14x island close-ups!)
 *  - Exact 3D CSS Perspective (`pitch`, `bearing`) with matching analytical 3D->2D
 *    screen-space projection so pins, bilingual labels & tracers stay sub-pixel locked!
 *  - Native SVG `getTotalLength()` + `getPointAtLength()` exact route endpoint sync
 *    + dual-masked crisp dashed glow (zero overshoot, zero stray start/end caps!)
 * ========================================================================== */
(function (global) {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const PERSPECTIVE_D = 1600;
  const BN_REGEX = /[\u0980-\u09FF]/;
  const BN_DIGITS = ["০", "১", "২", "৩", "৪", "৫", "৬", "৭", "৮", "৯"];
  const EN_MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
  const BN_MONTHS = ["জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"];

  function isBengali(str) {
    return BN_REGEX.test(String(str || ""));
  }

  function toBengaliDigits(str) {
    return String(str).replace(/[0-9]/g, (d) => BN_DIGITS[Number(d)]);
  }

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function el(tag, attrs, parent) {
    const node = document.createElement(tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "text") node.textContent = v;
        else if (k === "html") node.innerHTML = v;
        else if (k === "style" && typeof v === "object") Object.assign(node.style, v);
        else node.setAttribute(k, String(v));
      }
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  function svgEl(tag, attrs, parent) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "text") node.textContent = v;
        else node.setAttribute(k, String(v));
      }
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  /* --- After-Effects Cinematic Easing Curves --- */
  function evalEase(t, mode) {
    const u = clamp(t, 0, 1);
    switch (mode || "ae-smooth") {
      case "linear":
        return u;
      case "ae-out":
      case "power3.out":
        return 1 - Math.pow(1 - u, 3);
      case "ae-in":
      case "power3.in":
        return u * u * u;
      case "ae-quint":
        return u < 0.5 ? 16 * u * u * u * u * u : 1 - Math.pow(-2 * u + 2, 5) / 2;
      case "sine.inOut":
        return -(Math.cos(Math.PI * u) - 1) / 2;
      case "ae-smooth":
      case "power3.inOut":
      default:
        return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
    }
  }

  /**
   * Exact hyperbolic screen-space zoom-pan OR parabolic Van-Wijk fly-arc.
   * Guarantees monotonic straight screen-space tracking with ZERO fly-away!
   */
  function evalCameraSegment(a, b, rawU) {
    const u = evalEase(rawU, b.ease || "ae-smooth");
    const pitch = a.pitch + (b.pitch - a.pitch) * u;
    const bearing = a.bearing + (b.bearing - a.bearing) * u;

    // Case 1: Parabolic Zoom-Arc flight (`arcZoom` dips out mid-flight then dives back in!)
    if (b.arcZoom && b.arcZoom > 0) {
      const l0 = Math.log(a.z);
      const l1 = Math.log(b.z);
      const lMid = Math.log(b.arcZoom);
      // Solve quadratic Bézier control point so logZ(0.5) === lMid
      const lCtrl = 2 * lMid - 0.5 * (l0 + l1);
      const omt = 1 - u;
      const logZ = omt * omt * l0 + 2 * omt * u * lCtrl + u * u * l1;
      const z = Math.exp(logZ);

      // Weight spatial travel toward the zoomed-out mid-flight phase so high-zoom start/end feel silky!
      // Approximate cumulative integral of (1 / z(s)) via 16-step Simpson/trapezoid sample
      const N = 24;
      let totalW = 0;
      let curW = 0;
      for (let i = 0; i < N; i++) {
        const s0 = i / N;
        const s1 = (i + 1) / N;
        const sm = 0.5 * (s0 + s1);
        const om = 1 - sm;
        const zm = Math.exp(om * om * l0 + 2 * om * sm * lCtrl + sm * sm * l1);
        const w = 1 / zm;
        totalW += w;
        if (s1 <= u) {
          curW += w;
        } else if (s0 < u) {
          curW += w * ((u - s0) / (s1 - s0));
        }
      }
      const posFrac = totalW > 0 ? curW / totalW : u;
      return {
        x: a.x + (b.x - a.x) * posFrac,
        y: a.y + (b.y - a.y) * posFrac,
        z,
        pitch,
        bearing,
      };
    }

    // Case 2: Direct Hyperbolic Zoom-Pan (monotone zoom in/out or pure pan)
    if (Math.abs(b.z - a.z) < 1e-4) {
      return { x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u, z: a.z, pitch, bearing };
    }
    const z = a.z * Math.pow(b.z / a.z, u);
    let x, y;
    if (b.z > a.z) {
      const f = (1 - u) * (a.z / z);
      x = b.x - (b.x - a.x) * f;
      y = b.y - (b.y - a.y) * f;
    } else {
      const f = u * (b.z / z);
      x = a.x + (b.x - a.x) * f;
      y = a.y + (b.y - a.y) * f;
    }
    return { x, y, z, pitch, bearing };
  }

  function mercatorY(latDeg) {
    const rad = clamp(latDeg, -82, 82) * (Math.PI / 180);
    return Math.log(Math.tan(Math.PI / 4 + rad / 2));
  }

  function inverseMercatorLat(my) {
    return (2 * Math.atan(Math.exp(my)) - Math.PI / 2) * (180 / Math.PI);
  }

  function formatCoord(lon, lat) {
    const ns = lat >= 0 ? "N" : "S";
    const ew = lon >= 0 ? "E" : "W";
    return `${Math.abs(lat).toFixed(2)}° ${ns}  ·  ${Math.abs(lon).toFixed(2)}° ${ew}`;
  }

  const TRACER_ICONS = {
    dot: `<svg viewBox="0 0 28 28" width="20" height="20"><circle cx="14" cy="14" r="6" fill="currentColor"/><circle cx="14" cy="14" r="10" fill="none" stroke="currentColor" stroke-width="2" opacity="0.55"/></svg>`,
    chevron: `<svg viewBox="0 0 28 28" width="24" height="24"><path d="M5 6 L23 14 L5 22 L10 14 Z" fill="currentColor" stroke="#fff" stroke-width="1.3"/></svg>`,
    ship: `<svg viewBox="0 0 28 28" width="26" height="26"><path d="M4 17 L24 17 L20 22 L8 22 Z" fill="currentColor"/><path d="M13 5 L21 15 L13 15 Z" fill="#FFFFFF" opacity="0.95"/><path d="M12 7 L6 15 L12 15 Z" fill="currentColor" opacity="0.82"/></svg>`,
    plane: `<svg viewBox="0 0 28 28" width="26" height="26"><path d="M24 14 L15 11.5 L11 4 L8.5 4 L10.5 11.5 L5.5 12.2 L3.5 9.5 L2 9.5 L3.2 14 L2 18.5 L3.5 18.5 L5.5 15.8 L10.5 16.5 L8.5 24 L11 24 L15 16.5 Z" fill="currentColor"/></svg>`,
  };

  const COMPASS_SVG = `
    <svg viewBox="0 0 100 100" width="92" height="92" fill="none" stroke="currentColor">
      <circle cx="50" cy="50" r="42" stroke-width="1.2" stroke-dasharray="3 3" opacity="0.65"/>
      <circle cx="50" cy="50" r="34" stroke-width="1"/>
      <polygon points="50,8 55,44 50,50 45,44" fill="currentColor" stroke="none"/>
      <polygon points="50,92 55,56 50,50 45,56" fill="currentColor" opacity="0.35" stroke="none"/>
      <polygon points="92,50 56,55 50,50 56,45" fill="currentColor" opacity="0.45" stroke="none"/>
      <polygon points="8,50 44,55 50,50 44,45" fill="currentColor" opacity="0.45" stroke="none"/>
      <circle cx="50" cy="50" r="3.5" fill="#F4B942" stroke="none"/>
      <text x="50" y="23" text-anchor="middle" fill="currentColor" stroke="none" font-family="Space Grotesk, sans-serif" font-size="9" font-weight="700">N</text>
    </svg>`;

  function createGeoMap(containerOrSel, opts) {
    const root = typeof containerOrSel === "string" ? document.querySelector(containerOrSel) : containerOrSel;
    if (!root) throw new Error("OnurononMaps.createGeoMap: container not found");

    const cfg = Object.assign(
      {
        width: 1920,
        height: 1080,
        theme: "navy-cosmos",
        projection: "mercator",
        latMax: 76,
        latMin: -58,
        showAntarctica: false,
        showGraticule: true,
        showCompass: true,
        geoData: global.ONURONON_WORLD_50M || global.ONURONON_WORLD_110M,
      },
      opts || {}
    );

    if (!cfg.geoData || !cfg.geoData.countries) {
      throw new Error("OnurononMaps: Missing world_50m.js / world_110m.js. Include <script src='./geo/world_50m.js'></script> first.");
    }

    const W = cfg.width;
    const H = cfg.height;
    const yTopM = mercatorY(cfg.latMax);
    const yBotM = mercatorY(cfg.latMin);

    function lonLatToXY(lon, lat) {
      const x = ((lon + 180) / 360) * W;
      let y;
      if (cfg.projection === "equirectangular") {
        y = ((cfg.latMax - lat) / (cfg.latMax - cfg.latMin)) * H;
      } else {
        const my = mercatorY(clamp(lat, cfg.latMin - 15, cfg.latMax + 10));
        y = ((yTopM - my) / (yTopM - yBotM)) * H;
      }
      return { x, y };
    }

    function xyToLonLat(x, y) {
      const lon = (x / W) * 360 - 180;
      let lat;
      if (cfg.projection === "equirectangular") {
        lat = cfg.latMax - (y / H) * (cfg.latMax - cfg.latMin);
      } else {
        const my = yTopM - (y / H) * (yTopM - yBotM);
        lat = inverseMercatorLat(my);
      }
      return { lon, lat };
    }

    // Stage DOM hierarchy with true 3D Perspective Viewport
    root.innerHTML = "";
    const stage = el("div", { class: `omap-stage omap-theme-${cfg.theme}` }, root);
    el("div", { class: "omap-ocean" }, stage);
    const camViewport = el("div", { class: "omap-camera-viewport" }, stage);
    const camLayer = el("div", { class: "omap-camera-layer" }, camViewport);
    const svg = svgEl("svg", { class: "omap-svg", viewBox: `0 0 ${W} ${H}` }, camLayer);

    const defs = svgEl("defs", {}, svg);
    const gGrid = svgEl("g", { class: "omap-g-grid" }, svg);
    const gLand = svgEl("g", { class: "omap-g-land" }, svg);
    const gHighlight = svgEl("g", { class: "omap-g-highlight" }, svg);
    const gPulses = svgEl("g", { class: "omap-g-pulses" }, svg);
    const gRoutes = svgEl("g", { class: "omap-g-routes" }, svg);

    const overlayLayer = el("div", { class: "omap-overlay-layer" }, stage);
    el("div", { class: "omap-vignette" }, stage);
    let compassEl = null;
    if (cfg.showCompass) {
      compassEl = el("div", { class: "omap-compass", html: COMPASS_SVG }, stage);
    }

    // Graticule lines
    if (cfg.showGraticule) {
      for (let lon = -150; lon <= 180; lon += 30) {
        const p1 = lonLatToXY(lon, cfg.latMax);
        const p2 = lonLatToXY(lon, cfg.latMin);
        svgEl("line", { class: "omap-graticule", x1: p1.x.toFixed(1), y1: p1.y.toFixed(1), x2: p2.x.toFixed(1), y2: p2.y.toFixed(1) }, gGrid);
      }
      for (let lat = -40; lat <= 60; lat += 20) {
        const p1 = lonLatToXY(-180, lat);
        const p2 = lonLatToXY(180, lat);
        const cls = lat === 0 ? "omap-equator" : "omap-graticule";
        svgEl("line", { class: cls, x1: p1.x.toFixed(1), y1: p1.y.toFixed(1), x2: p2.x.toFixed(1), y2: p2.y.toFixed(1) }, gGrid);
      }
    }

    // Build Natural Earth 50m Countries + exact bounding boxes
    const countryMeta = {};
    const countryHighlightPaths = {};
    const COUNTRY_ALIASES = {
      uk: "GBR",
      britain: "GBR",
      england: "GBR",
      usa: "USA",
      us: "USA",
      principe: "STP",
      "sao tome": "STP",
      "sao tome and principe": "STP",
      "são tomé and principe": "STP",
      bangladesh: "BGD",
    };

    function polysToPathAndBounds(polys) {
      const parts = [];
      let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
      for (const poly of polys) {
        for (const ring of poly) {
          if (!ring || ring.length < 3) continue;
          let seg = "";
          let prevLon = null;
          for (let i = 0; i < ring.length; i++) {
            const lon = ring[i][0];
            const lat = ring[i][1];
            const pt = lonLatToXY(lon, lat);
            if (pt.x < minX) minX = pt.x;
            if (pt.x > maxX) maxX = pt.x;
            if (pt.y < minY) minY = pt.y;
            if (pt.y > maxY) maxY = pt.y;
            const cmd = i === 0 || (prevLon !== null && Math.abs(lon - prevLon) > 180) ? "M" : "L";
            seg += `${cmd}${pt.x.toFixed(2)},${pt.y.toFixed(2)}`;
            prevLon = lon;
          }
          parts.push(seg + "Z");
        }
      }
      return {
        d: parts.join(" "),
        bounds: { minX, maxX, minY, maxY, cx: (minX + maxX) * 0.5, cy: (minY + maxY) * 0.5, w: maxX - minX, h: maxY - minY },
      };
    }

    for (const c of cfg.geoData.countries) {
      if (!cfg.showAntarctica && c.id === "ATA") continue;
      const res = polysToPathAndBounds(c.polys);
      if (!res.d) continue;
      const p = svgEl("path", { class: "omap-country", d: res.d, "data-iso": c.id, "data-name": c.name }, gLand);
      const entry = { path: p, id: c.id, name: c.name, bounds: res.bounds };
      countryMeta[c.id] = entry;
      countryMeta[c.name.toLowerCase()] = entry;
    }

    function resolveCountryMeta(isoOrName) {
      if (!isoOrName) return null;
      if (countryMeta[isoOrName]) return countryMeta[isoOrName];
      const low = String(isoOrName).trim().toLowerCase();
      if (countryMeta[low]) return countryMeta[low];
      const aliased = COUNTRY_ALIASES[low];
      if (aliased && countryMeta[aliased]) return countryMeta[aliased];
      for (const k of Object.keys(countryMeta)) {
        if (k.length > 3 && k.includes(low)) return countryMeta[k];
      }
      return null;
    }

    // Active Camera State & After-Effects Keyframe Track
    const cam = { x: W * 0.5, y: H * 0.5, z: 1.0, pitch: 0, bearing: 0 };
    const keyframes = [];
    const pins = {};
    const routes = {};
    const pulses = {};
    let coordReadoutEl = null;

    /**
     * Exact analytical 3D->2D projection matching CSS:
     *   perspective(1600px) -> rotateX(pitch) rotateZ(bearing) scale(z) translate3d(W/2 - camX, H/2 - camY, 0)
     */
    function worldToScreen(wx, wy) {
      const x1 = (wx - cam.x) * cam.z;
      const y1 = (wy - cam.y) * cam.z;
      const bRad = (cam.bearing * Math.PI) / 180;
      const cosB = Math.cos(bRad);
      const sinB = Math.sin(bRad);
      const x2 = x1 * cosB - y1 * sinB;
      const y2 = x1 * sinB + y1 * cosB;

      const pRad = (cam.pitch * Math.PI) / 180;
      const cosP = Math.cos(pRad);
      const sinP = Math.sin(pRad);
      const y3 = y2 * cosP;
      const z3 = y2 * sinP;

      const k = PERSPECTIVE_D / Math.max(180, PERSPECTIVE_D - z3);
      return {
        sx: W * 0.5 + x2 * k,
        sy: H * 0.5 + y3 * k,
        depthScale: k,
      };
    }

    function renderCamera() {
      // TRUE After-Effects "Continuously Rasterize" Vector Zoom via native SVG viewBox!
      // Eliminates Chromium GPU bitmap upscaling blur even at 12x-30x island close-ups!
      const vbW = W / cam.z;
      const vbH = H / cam.z;
      const vbX = cam.x - vbW * 0.5;
      const vbY = cam.y - vbH * 0.5;
      svg.setAttribute("viewBox", `${vbX.toFixed(4)} ${vbY.toFixed(4)} ${vbW.toFixed(4)} ${vbH.toFixed(4)}`);

      // Apply 3D camera pitch & bearing at crisp 1:1 native screen resolution (zero blur!)
      camLayer.style.transform = `rotateX(${cam.pitch.toFixed(3)}deg) rotateZ(${cam.bearing.toFixed(3)}deg)`;

      if (compassEl) {
        compassEl.style.transform = `rotate(${cam.bearing.toFixed(2)}deg)`;
      }

      for (const pin of Object.values(pins)) {
        const sp = worldToScreen(pin.wx, pin.wy);
        pin.el.style.left = `${sp.sx.toFixed(2)}px`;
        pin.el.style.top = `${sp.sy.toFixed(2)}px`;
      }

      for (const rt of Object.values(routes)) {
        // Scale route stroke widths & dash patterns inversely by cam.z in SVG user-space
        // so routes stay 100% intact and razor-sharp at ANY viewBox zoom (1x -> 50x)!
        const invZ = 1 / Math.max(0.25, cam.z);
        rt.core.style.strokeWidth = `${(2.8 * invZ).toFixed(4)}`;
        rt.glow.style.strokeWidth = `${(8.0 * invZ).toFixed(4)}`;
        if (rt.dashed && rt.dashPair) {
          const da = `${(rt.dashPair[0] * invZ).toFixed(4)} ${(rt.dashPair[1] * invZ).toFixed(4)}`;
          rt.core.setAttribute("stroke-dasharray", da);
          rt.glow.setAttribute("stroke-dasharray", da);
        }
        if (rt.startDot) rt.startDot.setAttribute("r", (4.5 * invZ).toFixed(4));
        if (rt.endDot) rt.endDot.setAttribute("r", (4.5 * invZ).toFixed(4));

        if (!rt.tracerEl) continue;
        const sp = worldToScreen(rt.headX, rt.headY);
        rt.tracerEl.style.left = `${sp.sx.toFixed(2)}px`;
        rt.tracerEl.style.top = `${sp.sy.toFixed(2)}px`;
        rt.tracerEl.style.transform = `rotate(${(rt.headAngle + cam.bearing).toFixed(1)}deg)`;
      }

      if (coordReadoutEl) {
        const ll = xyToLonLat(cam.x, cam.y);
        coordReadoutEl.textContent = `${formatCoord(ll.lon, ll.lat)}  ·  ${cam.z.toFixed(1)}×`;
      }
    }

    /* ======================================================================
     * AFTER-EFFECTS STATELESS KEYFRAME CAMERA RIG (100% Random-Seek Safe!)
     * ====================================================================== */

    function setCameraLonLat(lon, lat, zoom, pitch, bearing) {
      const pt = lonLatToXY(lon, lat);
      cam.x = pt.x;
      cam.y = pt.y;
      cam.z = zoom || 1.0;
      cam.pitch = pitch || 0;
      cam.bearing = bearing || 0;
      if (keyframes.length === 0) {
        keyframes.push({ time: 0, x: pt.x, y: pt.y, z: cam.z, pitch: cam.pitch, bearing: cam.bearing, ease: "ae-smooth", arcZoom: null });
      } else if (keyframes[0].time === 0) {
        Object.assign(keyframes[0], { x: pt.x, y: pt.y, z: cam.z, pitch: cam.pitch, bearing: cam.bearing });
      }
      renderCamera();
    }

    /**
     * Add an After-Effects Camera Keyframe at exact timestamp `time` (seconds).
     *   opts: { lon, lat, zoom, pitch=0, bearing=0, ease="ae-smooth", arcZoom=null }
     * If `arcZoom` is set (e.g. 2.2), camera performs a silky Van-Wijk parabolic pull-up
     * to `arcZoom` mid-flight before descending smoothly into the target close-up!
     */
    function addCameraKeyframe(time, kfOpts) {
      const prev = keyframes.length ? keyframes[keyframes.length - 1] : { x: cam.x, y: cam.y, z: cam.z, pitch: cam.pitch, bearing: cam.bearing };
      const pt = kfOpts.lon !== undefined && kfOpts.lat !== undefined ? lonLatToXY(kfOpts.lon, kfOpts.lat) : { x: prev.x, y: prev.y };
      const kf = {
        time: Number(time),
        x: pt.x,
        y: pt.y,
        z: kfOpts.zoom !== undefined ? kfOpts.zoom : prev.z,
        pitch: kfOpts.pitch !== undefined ? kfOpts.pitch : prev.pitch,
        bearing: kfOpts.bearing !== undefined ? kfOpts.bearing : prev.bearing,
        ease: kfOpts.ease || "ae-smooth",
        arcZoom: kfOpts.arcZoom !== undefined ? kfOpts.arcZoom : null,
      };
      // Replace if same timestamp exists, otherwise insert sorted
      const existIdx = keyframes.findIndex((k) => Math.abs(k.time - kf.time) < 1e-4);
      if (existIdx >= 0) keyframes[existIdx] = kf;
      else {
        keyframes.push(kf);
        keyframes.sort((a, b) => a.time - b.time);
      }
      return kf;
    }

    /**
     * Convenience: Hold previous pose cleanly until `startTime`, then fly smoothly to target at `startTime + duration`.
     * Automatically computes a graceful parabolic `arcZoom` when flying far while zoomed in (unless `arcZoom: false`)!
     */
    function flyTo(startTime, duration, targetOpts) {
      const prev = keyframes.length ? keyframes[keyframes.length - 1] : { time: 0, x: cam.x, y: cam.y, z: cam.z, pitch: cam.pitch, bearing: cam.bearing };
      if (startTime > prev.time + 0.01) {
        addCameraKeyframe(startTime, {
          lon: xyToLonLat(prev.x, prev.y).lon,
          lat: xyToLonLat(prev.x, prev.y).lat,
          zoom: prev.z,
          pitch: prev.pitch,
          bearing: prev.bearing,
          ease: "linear",
          arcZoom: null,
        });
      }
      const destPt = lonLatToXY(targetOpts.lon, targetOpts.lat);
      const destZ = targetOpts.zoom !== undefined ? targetOpts.zoom : prev.z;
      let arcZ = targetOpts.arcZoom;
      if (arcZ === undefined) {
        // Auto-detect long flight at high zoom -> compute natural Van-Wijk pull-out apex!
        const distWorld = Math.hypot(destPt.x - prev.x, destPt.y - prev.y);
        const minEndZ = Math.min(prev.z, destZ);
        if (distWorld > 110 && minEndZ >= 3.2) {
          arcZ = clamp(Math.min(minEndZ * 0.62, W / (distWorld * 1.45)), 1.65, minEndZ * 0.82);
        } else {
          arcZ = null;
        }
      }
      return addCameraKeyframe(startTime + duration, Object.assign({}, targetOpts, { arcZoom: arcZ === false ? null : arcZ }));
    }

    /**
     * Slow continuous After-Effects breathing drift (gentle zoom/pan/pitch during a reading hold).
     */
    function holdDrift(endTime, deltaOpts) {
      const prev = keyframes.length ? keyframes[keyframes.length - 1] : { time: 0, x: cam.x, y: cam.y, z: cam.z, pitch: cam.pitch, bearing: cam.bearing };
      const ll = xyToLonLat(prev.x, prev.y);
      const d = deltaOpts || {};
      return addCameraKeyframe(endTime, {
        lon: ll.lon + (d.dLon || 0),
        lat: ll.lat + (d.dLat || 0),
        zoom: prev.z + (d.dZoom || 0),
        pitch: prev.pitch + (d.dPitch || 0),
        bearing: prev.bearing + (d.dBearing || 0),
        ease: "linear",
        arcZoom: null,
      });
    }

    function computeBoundsPose(lonLatList, opts) {
      const o = Object.assign({ padLeft: 0.10, padRight: 0.10, padTop: 0.14, padBottom: 0.16, maxZoom: 14.0, minZoom: 1.0 }, opts || {});
      let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
      for (const [lon, lat] of lonLatList) {
        const pt = lonLatToXY(lon, lat);
        if (pt.x < minX) minX = pt.x;
        if (pt.x > maxX) maxX = pt.x;
        if (pt.y < minY) minY = pt.y;
        if (pt.y > maxY) maxY = pt.y;
      }
      const spanX = Math.max(24, maxX - minX);
      const spanY = Math.max(24, maxY - minY);
      const availW = W * (1 - o.padLeft - o.padRight);
      const availH = H * (1 - o.padTop - o.padBottom);
      const zoom = clamp(Math.min(availW / spanX, availH / spanY), o.minZoom, o.maxZoom);
      const cxWorld = (minX + maxX) * 0.5 - ((o.padLeft - o.padRight) * W) / (2 * zoom);
      const cyWorld = (minY + maxY) * 0.5 - ((o.padTop - o.padBottom) * H) / (2 * zoom);
      const ll = xyToLonLat(cxWorld, cyWorld);
      return { lon: ll.lon, lat: ll.lat, zoom };
    }

    function flyToBounds(startTime, duration, lonLatList, opts) {
      const pose = computeBoundsPose(lonLatList, opts);
      return flyTo(startTime, duration, Object.assign({}, opts, { lon: pose.lon, lat: pose.lat, zoom: pose.zoom }));
    }

    /**
     * Deterministically evaluate the entire After-Effects keyframe camera track at exact time `t`.
     */
    function evaluateCameraAt(t) {
      if (!keyframes.length) return;
      if (t <= keyframes[0].time) {
        const k = keyframes[0];
        cam.x = k.x; cam.y = k.y; cam.z = k.z; cam.pitch = k.pitch; cam.bearing = k.bearing;
        renderCamera();
        return;
      }
      const last = keyframes[keyframes.length - 1];
      if (t >= last.time) {
        cam.x = last.x; cam.y = last.y; cam.z = last.z; cam.pitch = last.pitch; cam.bearing = last.bearing;
        renderCamera();
        return;
      }
      let idx = 0;
      while (idx < keyframes.length - 2 && keyframes[idx + 1].time <= t) idx++;
      const a = keyframes[idx];
      const b = keyframes[idx + 1];
      const span = Math.max(1e-5, b.time - a.time);
      const st = evalCameraSegment(a, b, (t - a.time) / span);
      cam.x = st.x; cam.y = st.y; cam.z = st.z; cam.pitch = st.pitch; cam.bearing = st.bearing;
      renderCamera();
    }

    /** Bind stateless After-Effects camera track to the master GSAP timeline (0 -> totalDuration). */
    function bindCameraClock(tl, totalDuration) {
      const clk = { t: 0 };
      tl.fromTo(
        clk,
        { t: 0 },
        {
          t: totalDuration,
          duration: totalDuration,
          ease: "none",
          onUpdate: () => evaluateCameraAt(clk.t),
        },
        0
      );
      evaluateCameraAt(0);
    }

    // Backwards-compatible wrappers mapped directly onto the stateless AE keyframe rig!
    function moveToLonLat(tl, lon, lat, zoom, startTime, duration, moveOpts) {
      const mo = moveOpts || {};
      flyTo(startTime, duration || 1.4, { lon, lat, zoom, pitch: mo.pitch, bearing: mo.bearing, ease: mo.ease || "ae-smooth", arcZoom: mo.arcZoom });
    }
    function moveToBounds(tl, lonLatList, startTime, duration, opts) {
      flyToBounds(startTime, duration || 1.4, lonLatList, opts);
    }

    /* ======================================================================
     * COUNTRY HIGHLIGHTS (Inline Specificity + Automatic Tiny-Island Halo)
     * ====================================================================== */
    function addRegionHighlight(isoOrName, opts) {
      const o = Object.assign({ fill: null, stroke: null, strokeWidth: null, islandHalo: true }, opts || {});
      const meta = resolveCountryMeta(isoOrName);
      if (!meta) {
        console.warn(`[OnurononMaps] Country not found: ${isoOrName}`);
        return null;
      }
      const g = svgEl("g", { "data-hl-iso": meta.id }, gHighlight);
      const hl = svgEl("path", { class: "omap-country-hl", d: meta.path.getAttribute("d") }, g);
      if (o.fill) hl.style.fill = o.fill;
      if (o.stroke) hl.style.stroke = o.stroke;
      if (o.strokeWidth) hl.style.strokeWidth = String(o.strokeWidth);

      const els = [hl];
      if (o.islandHalo && Math.max(meta.bounds.w, meta.bounds.h) < 20) {
        const ring = svgEl(
          "circle",
          {
            class: "omap-island-halo",
            cx: meta.bounds.cx.toFixed(2),
            cy: meta.bounds.cy.toFixed(2),
            r: Math.max(8, Math.max(meta.bounds.w, meta.bounds.h) * 0.95).toFixed(2),
          },
          g
        );
        ring.style.stroke = o.stroke || "#F4B942";
        els.push(ring);
      }

      countryHighlightPaths[isoOrName] = els;
      countryHighlightPaths[meta.id] = els;
      return els;
    }

    function animateRegionHighlight(tl, isoOrName, startTime, duration) {
      let els = countryHighlightPaths[isoOrName];
      if (!els) els = addRegionHighlight(isoOrName);
      if (!els) return;
      tl.set(els, { opacity: 0 }, 0);
      tl.fromTo(els, { opacity: 0 }, { opacity: 1, duration: duration || 0.7, ease: "power2.out", immediateRender: false }, startTime);
    }

    /* ======================================================================
     * SCREEN-SPACE RAZOR-SHARP BILINGUAL LOCATION PINS
     * ====================================================================== */
    function addLocationPin(id, cfgPin) {
      const p = Object.assign(
        { lon: 0, lat: 0, label: id, sublabel: "", color: "#F4B942", pos: "top-right" },
        cfgPin || {}
      );
      const pt = lonLatToXY(p.lon, p.lat);
      const wrap = el("div", { class: "omap-pin", style: { "--pin-color": p.color } }, overlayLayer);
      const halo = el("div", { class: "omap-pin-halo" }, wrap);
      el("div", { class: "omap-pin-dot" }, wrap);

      const card = el("div", { class: `omap-pin-card pos-${p.pos}` }, wrap);
      el("div", { class: isBengali(p.label) ? "omap-pin-title ot-bn" : "omap-pin-title", text: p.label }, card);
      if (p.sublabel) {
        el("div", { class: isBengali(p.sublabel) ? "omap-pin-sub ot-bn" : "omap-pin-sub", text: p.sublabel }, card);
      }

      pins[id] = { id, wx: pt.x, wy: pt.y, lon: p.lon, lat: p.lat, el: wrap, halo, card };
      renderCamera();
      return pins[id];
    }

    function animatePinDrop(tl, id, startTime, opts) {
      const pin = pins[id];
      if (!pin) return;
      const o = Object.assign({ duration: 0.52 }, opts || {});
      tl.set(pin.el, { opacity: 0, scale: 0.65 }, 0);
      tl.fromTo(
        pin.el,
        { opacity: 0, scale: 0.65 },
        { opacity: 1, scale: 1.0, duration: o.duration, ease: "back.out(1.7)", immediateRender: false },
        startTime
      );
      tl.fromTo(
        pin.halo,
        { scale: 0.4, opacity: 0.95 },
        { scale: 2.1, opacity: 0, duration: 1.15, ease: "power2.out", immediateRender: false },
        startTime + 0.08
      );
    }

    function animatePinFade(tl, id, startTime, opacityTo, duration) {
      const pin = pins[id];
      if (!pin) return;
      tl.to(pin.el, { opacity: opacityTo, duration: duration || 0.45, ease: "power2.inOut" }, startTime);
    }

    /* ======================================================================
     * EXACT-ENDPOINT CATMULL-ROM EXPEDITION ROUTES (Native SVG getTotalLength)
     * ====================================================================== */
    function sampleRoutePoints(waypointsLonLat, curveLift) {
      const pts = waypointsLonLat.map(([lon, lat]) => lonLatToXY(lon, lat));
      if (pts.length < 2) return pts;
      const dense = [];
      const lift = curveLift !== undefined ? curveLift : 0.14;

      if (pts.length === 2) {
        const a = pts[0], b = pts[1];
        const dx = b.x - a.x, dy = b.y - a.y;
        const dist = Math.hypot(dx, dy) || 1;
        const mx = (a.x + b.x) * 0.5, my = (a.y + b.y) * 0.5;
        const nx = -dy / dist, ny = dx / dist;
        const dir = ny > 0 ? -1 : 1;
        const cx = mx + nx * dist * lift * dir;
        const cy = my + ny * dist * lift * dir;
        const steps = 64;
        for (let s = 0; s <= steps; s++) {
          const t = s / steps, omt = 1 - t;
          dense.push({
            x: omt * omt * a.x + 2 * omt * t * cx + t * t * b.x,
            y: omt * omt * a.y + 2 * omt * t * cy + t * t * b.y,
          });
        }
        return dense;
      }

      // Centripetal-like smooth Catmull-Rom spline hitting EVERY waypoint exactly!
      const segSteps = 36;
      for (let i = 0; i < pts.length - 1; i++) {
        const p0 = pts[Math.max(0, i - 1)];
        const p1 = pts[i];
        const p2 = pts[i + 1];
        const p3 = pts[Math.min(pts.length - 1, i + 2)];
        for (let s = 0; s <= segSteps; s++) {
          if (i > 0 && s === 0) continue;
          const t = s / segSteps, t2 = t * t, t3 = t2 * t;
          const x = 0.5 * ((2 * p1.x) + (-p0.x + p2.x) * t + (2 * p0.x - 5 * p1.x + 4 * p2.x - p3.x) * t2 + (-p0.x + 3 * p1.x - 3 * p2.x + p3.x) * t3);
          const y = 0.5 * ((2 * p1.y) + (-p0.y + p2.y) * t + (2 * p0.y - 5 * p1.y + 4 * p2.y - p3.y) * t2 + (-p0.y + 3 * p1.y - 3 * p2.y + p3.y) * t3);
          dense.push({ x, y });
        }
      }
      return dense;
    }

    function addExpeditionRoute(id, cfgRt) {
      const r = Object.assign(
        {
          waypoints: [],
          color: "#F4B942",
          curveLift: 0.14,
          dashed: false,
          dashArray: "9 7",
          tracer: "chevron",
          endCaps: false, // subtle glowing anchor dots at exact start & end
        },
        cfgRt || {}
      );
      const pts = sampleRoutePoints(r.waypoints, r.curveLift);
      if (pts.length < 2) throw new Error(`Route '${id}' requires at least 2 waypoints`);

      const d = pts.map((p, idx) => `${idx === 0 ? "M" : "L"}${p.x.toFixed(2)},${p.y.toFixed(2)}`).join(" ");
      const routeG = svgEl("g", { "data-route-id": id }, gRoutes);
      const glow = svgEl("path", { class: "omap-route-glow", d, stroke: r.color }, routeG);
      const coreAttrs = { class: "omap-route-core", d, stroke: r.color };
      if (r.dashed) {
        coreAttrs["stroke-dasharray"] = r.dashArray;
        glow.setAttribute("stroke-dasharray", r.dashArray);
      }
      const core = svgEl("path", coreAttrs, routeG);

      const cumLen = [0];
      let euclidLen = 0;
      for (let i = 1; i < pts.length; i++) {
        euclidLen += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
        cumLen.push(euclidLen);
      }
      const totalLen = typeof core.getTotalLength === "function" ? core.getTotalLength() : euclidLen;

      glow.style.opacity = "0";
      core.style.opacity = "0";

      const dashPair = r.dashed
        ? String(r.dashArray || "10 7").trim().split(/[\s,]+/).map(Number).filter((n) => !Number.isNaN(n) && n > 0)
        : null;

      if (!r.dashed) {
        glow.style.strokeDasharray = `${totalLen.toFixed(2)}`;
        glow.style.strokeDashoffset = `${totalLen.toFixed(2)}`;
        core.style.strokeDasharray = `${totalLen.toFixed(2)}`;
        core.style.strokeDashoffset = `${totalLen.toFixed(2)}`;
      } else {
        // Dashed routes grow via exact geometric sub-path truncation (ZERO SVG mask bugs at any viewBox zoom!)
        core.setAttribute("d", `M${pts[0].x.toFixed(2)},${pts[0].y.toFixed(2)}`);
        glow.setAttribute("d", `M${pts[0].x.toFixed(2)},${pts[0].y.toFixed(2)}`);
      }

      let startDot = null, endDot = null;
      if (r.endCaps) {
        const pS = pts[0], pE = pts[pts.length - 1];
        startDot = svgEl("circle", { cx: pS.x.toFixed(2), cy: pS.y.toFixed(2), r: "4.5", fill: r.color, opacity: "0" }, gRoutes);
        endDot = svgEl("circle", { cx: pE.x.toFixed(2), cy: pE.y.toFixed(2), r: "4.5", fill: r.color, opacity: "0" }, gRoutes);
      }

      let tracerEl = null;
      if (r.tracer && TRACER_ICONS[r.tracer]) {
        tracerEl = el(
          "div",
          { class: "omap-tracer", style: { color: r.color, "--tracer-color": r.color }, html: TRACER_ICONS[r.tracer] },
          overlayLayer
        );
      }

      routes[id] = {
        id,
        pts,
        cumLen,
        euclidLen,
        totalLen,
        glow,
        core,
        dashed: r.dashed,
        dashPair: dashPair && dashPair.length >= 2 ? dashPair : [10, 7],
        startDot,
        endDot,
        tracerEl,
        headX: pts[0].x,
        headY: pts[0].y,
        headAngle: 0,
      };
      renderCamera();
      return routes[id];
    }

    function buildSubPathAndHead(rt, u) {
      const targetDist = clamp(u, 0, 1) * rt.euclidLen;
      if (targetDist <= 1e-4) {
        const p0 = rt.pts[0], p1 = rt.pts[1] || p0;
        return {
          d: `M${p0.x.toFixed(2)},${p0.y.toFixed(2)}`,
          x: p0.x,
          y: p0.y,
          angle: (Math.atan2(p1.y - p0.y, p1.x - p0.x) * 180) / Math.PI,
        };
      }
      const parts = [`M${rt.pts[0].x.toFixed(2)},${rt.pts[0].y.toFixed(2)}`];
      let idx = 1;
      while (idx < rt.cumLen.length - 1 && rt.cumLen[idx] < targetDist) {
        parts.push(`L${rt.pts[idx].x.toFixed(2)},${rt.pts[idx].y.toFixed(2)}`);
        idx++;
      }
      const d0 = rt.cumLen[idx - 1];
      const d1 = rt.cumLen[idx];
      const segU = d1 > d0 ? clamp((targetDist - d0) / (d1 - d0), 0, 1) : 1;
      const p0 = rt.pts[idx - 1];
      const p1 = rt.pts[idx];
      const hx = p0.x + (p1.x - p0.x) * segU;
      const hy = p0.y + (p1.y - p0.y) * segU;
      parts.push(`L${hx.toFixed(2)},${hy.toFixed(2)}`);
      return {
        d: parts.join(" "),
        x: hx,
        y: hy,
        angle: (Math.atan2(p1.y - p0.y, p1.x - p0.x) * 180) / Math.PI,
      };
    }

    function animateRouteDraw(tl, id, startTime, duration, opts) {
      const rt = routes[id];
      if (!rt) return;
      const o = Object.assign({ ease: "power1.inOut", fadeTracerAtEnd: false }, opts || {});
      const dur = duration || 2.2;
      const prog = { u: 0 };

      tl.fromTo(
        prog,
        { u: 0 },
        {
          u: 1,
          duration: dur,
          ease: o.ease,
          onUpdate: () => {
            const u = clamp(prog.u, 0, 1);
            const vis = u > 0.002;
            const rem = rt.totalLen * (1 - u);
            rt.glow.style.opacity = vis ? "0.28" : "0";
            rt.core.style.opacity = vis ? "1" : "0";

            const sub = buildSubPathAndHead(rt, u);
            if (!rt.dashed) {
              rt.glow.style.strokeDashoffset = rem.toFixed(2);
              rt.core.style.strokeDashoffset = rem.toFixed(2);
            } else {
              rt.core.setAttribute("d", sub.d);
              rt.glow.setAttribute("d", sub.d);
            }

            if (rt.startDot) rt.startDot.setAttribute("opacity", vis ? "0.95" : "0");
            if (rt.endDot) rt.endDot.setAttribute("opacity", u > 0.985 ? "0.95" : "0");

            rt.headX = sub.x;
            rt.headY = sub.y;
            rt.headAngle = sub.angle;

            if (rt.tracerEl) {
              let op = u > 0.01 ? 1 : 0;
              if (o.fadeTracerAtEnd && u > 0.92) op = Math.max(0, (1 - u) / 0.08);
              rt.tracerEl.style.opacity = op.toFixed(3);
            }
            renderCamera();
          },
        },
        startTime
      );
    }

    /* ======================================================================
     * AREA PULSES & HISTORICAL DATE / COORDINATE HUD
     * ====================================================================== */
    function addAreaPulse(id, cfgPulse) {
      const p = Object.assign({ lon: 0, lat: 0, maxRadiusPx: 65, color: "#00E5FF" }, cfgPulse || {});
      const pt = lonLatToXY(p.lon, p.lat);
      const ring1 = svgEl("circle", { class: "omap-pulse-ring", cx: pt.x.toFixed(2), cy: pt.y.toFixed(2), r: "2", stroke: p.color }, gPulses);
      const ring2 = svgEl("circle", { class: "omap-pulse-ring", cx: pt.x.toFixed(2), cy: pt.y.toFixed(2), r: "2", stroke: p.color }, gPulses);
      pulses[id] = { ring1, ring2, maxR: p.maxRadiusPx };
      return pulses[id];
    }

    function animateAreaPulse(tl, id, startTime, duration) {
      const p = pulses[id];
      if (!p) return;
      const dur = duration || 1.4;
      tl.set([p.ring1, p.ring2], { opacity: 0 }, 0);
      tl.fromTo(p.ring1, { attr: { r: 2 }, opacity: 0.95 }, { attr: { r: p.maxR }, opacity: 0, duration: dur, ease: "power2.out", immediateRender: false }, startTime);
      tl.fromTo(p.ring2, { attr: { r: 2 }, opacity: 0.75 }, { attr: { r: p.maxR * 0.72 }, opacity: 0, duration: dur * 0.9, ease: "power2.out", immediateRender: false }, startTime + 0.24);
    }

    function createDateHud(opts) {
      const o = Object.assign({ kicker: "HISTORICAL ARCHIVE", initialDate: "1919", showCoords: true }, opts || {});
      const hud = el("div", { class: "omap-date-hud" }, stage);
      el("div", { class: isBengali(o.kicker) ? "omap-hud-kicker ot-bn" : "omap-hud-kicker", text: o.kicker }, hud);
      const dateEl = el("div", { class: isBengali(o.initialDate) ? "omap-hud-date ot-bn" : "omap-hud-date", text: o.initialDate }, hud);
      let coordsEl = null;
      if (o.showCoords) {
        coordsEl = el("div", { class: "omap-hud-coords", text: formatCoord(0, 20) }, hud);
        coordReadoutEl = coordsEl;
      }
      renderCamera();
      return { hud, dateEl, coordsEl };
    }

    function animateDateCounter(tl, hudObj, startYear, endYear, startTime, duration, opts) {
      const o = Object.assign({ bengali: false, monthStart: null, monthEnd: null, ease: "power1.inOut" }, opts || {});
      const state = { v: 0 };
      if (o.bengali) hudObj.dateEl.classList.add("ot-bn");
      tl.fromTo(
        state,
        { v: 0 },
        {
          v: 1,
          duration: duration || 2.0,
          ease: o.ease,
          onUpdate: () => {
            const yr = Math.round(startYear + (endYear - startYear) * state.v);
            let txt = String(yr);
            if (o.monthStart !== null && o.monthEnd !== null) {
              const mIdx = clamp(Math.round(o.monthStart + (o.monthEnd - o.monthStart) * state.v), 0, 11);
              txt = `${o.bengali ? BN_MONTHS[mIdx] : EN_MONTHS[mIdx]} ${yr}`;
            }
            hudObj.dateEl.textContent = o.bengali ? toBengaliDigits(txt) : txt;
          },
        },
        startTime
      );
    }

    renderCamera();

    return {
      stage,
      svg,
      overlayLayer,
      cam,
      keyframes,
      lonLatToXY,
      xyToLonLat,
      worldToScreen,
      renderCamera,
      setCameraLonLat,
      addCameraKeyframe,
      flyTo,
      flyToBounds,
      holdDrift,
      evaluateCameraAt,
      bindCameraClock,
      computeBoundsPose,
      moveToLonLat,
      moveToBounds,
      addRegionHighlight,
      animateRegionHighlight,
      addLocationPin,
      animatePinDrop,
      animatePinFade,
      addExpeditionRoute,
      animateRouteDraw,
      addAreaPulse,
      animateAreaPulse,
      createDateHud,
      animateDateCounter,
    };
  }

  global.OnurononMaps = {
    version: "2.0.0",
    createGeoMap,
    evalCameraSegment,
    evalEase,
    toBengaliDigits,
    isBengali,
  };
})(window);
