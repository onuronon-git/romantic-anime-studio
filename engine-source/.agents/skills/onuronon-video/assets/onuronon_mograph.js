/**
 * ============================================================================
 * Onuronon Motion Graphics & UI/UX Engine v1.0 (After-Effects Grade Core)
 * ============================================================================
 * Built to layer seamlessly inside `OnurononCinema2D.createCinemaStage` so
 * every chart, callout, kinetic headline, breakdown & interactive UI/UX mockup
 * inherits real 24-135mm lenses, optical DoF blur, multi-camera cuts/whip-pans,
 * depth-sandwiched foreground cutouts, and 35mm film grain.
 *
 * 100% deterministic on forward/backward GSAP timeline seeking (`tl.seek(t)`).
 *
 * Modules exposed on `window.OnurononMoGraph`:
 *   1. Kinetic Typography & Stat Slams  (animateKineticText, animateOdometer, createBrushStat)
 *   2. Animated Data Visualizations     (createLineAreaChart, createDepthBarChart, createRadialGauge, createFlowPipeline)
 *   3. Object Callouts & Comparisons    (createCalloutAnnotation, createComparisonArc, createMagnifyingLoupe)
 *   4. Documentary Grids & Breakdowns   (createTimelineGrid, createIconBreakdown, createSplitPanels)
 *   5. Interactive UI/UX Motion Studio  (createUIWindow, createAnimatedCursor, animateCursorAction, animateTyping, animateScroll, popToast)
 */
(function (global) {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";

  function el(tag, attrs, parent) {
    const node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach((k) => {
        if (k === "style" && typeof attrs[k] === "object") Object.assign(node.style, attrs[k]);
        else if (k === "text") node.textContent = attrs[k];
        else if (k === "html") node.innerHTML = attrs[k];
        else if (k === "class") node.className = attrs[k];
        else node.setAttribute(k, attrs[k]);
      });
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  function svgEl(tag, attrs, parent) {
    const node = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach((k) => {
        if (k === "text") node.textContent = attrs[k];
        else node.setAttribute(k, attrs[k]);
      });
    }
    if (parent) parent.appendChild(node);
    return node;
  }

  function formatNumber(val, opts) {
    const o = opts || {};
    const dec = o.decimals !== undefined ? o.decimals : 0;
    const fixed = Number(val).toFixed(dec);
    const parts = fixed.split(".");
    const sep = o.thousandsSep !== undefined ? o.thousandsSep : ",";
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, sep);
    return (o.prefix || "") + parts.join(".") + (o.suffix || "");
  }

  /* ==========================================================================
   * 0. CRISP STUDIO VECTOR ICON PACK
   * ========================================================================== */

  const ICONS = {
    clock:   `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/></svg>`,
    bolt:    `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"><path d="M13 2L4 14h7l-1 8 9-12h-7l1-8z"/></svg>`,
    atom:    `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="12" r="2.2" fill="currentColor"/><ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(30 12 12)"/><ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(-30 12 12)"/><ellipse cx="12" cy="12" rx="9" ry="3.8" transform="rotate(90 12 12)"/></svg>`,
    chart:   `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M3 20h18"/><path d="M6 16l4-5 4 3 5-7"/><circle cx="19" cy="7" r="1.5" fill="currentColor"/></svg>`,
    globe:   `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4.2" ry="9"/><path d="M3.5 9h17M3.5 15h17"/></svg>`,
    check:   `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M8.5 12.2l2.4 2.5 4.8-5.2"/></svg>`,
    search:  `<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4.2-4.2"/></svg>`,
    eye:     `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.0"><path d="M2 12s3.8-6.5 10-6.5S22 12 22 12s-3.8 6.5-10 6.5S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg>`,
    shield:  `<svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.0" stroke-linejoin="round"><path d="M12 3l7 3v5c0 4.8-3 8.4-7 10-4-1.6-7-5.2-7-10V6l7-3z"/></svg>`,
    spark:   `<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.0" stroke-linejoin="round"><path d="M12 2l2.4 6.6L21 11l-6.6 2.4L12 20l-2.4-6.6L3 11l6.6-2.4L12 2z"/></svg>`,
  };

  /* ==========================================================================
   * 1. KINETIC TYPOGRAPHY, ODOMETER COUNTERS & BRUSH-STROKE STAT SLAMS
   * ========================================================================== */

  /**
   * Split text into masked word spans and animate with snappy After-Effects upward mask reveal.
   */
  function animateKineticText(tl, containerOrSel, text, startTime, opts) {
    const target = typeof containerOrSel === "string" ? document.querySelector(containerOrSel) : containerOrSel;
    const o = opts || {};
    const accentWords = new Set((o.accentWords || []).map((w) => w.toLowerCase()));
    const accentColor = o.accentColor || "#F4B942";
    target.innerHTML = "";

    const words = text.split(/\s+/);
    const inners = words.map((w) => {
      const mask = el("span", { class: "mg-word-mask" }, target);
      const clean = w.replace(/[^a-zA-Z0-9%$€+-]/g, "").toLowerCase();
      const inner = el("span", { class: "mg-word-inner", text: w + "\u00A0" }, mask);
      if (accentWords.has(clean)) inner.style.color = accentColor;
      return inner;
    });

    tl.fromTo(
      inners,
      { yPercent: 110, opacity: 0 },
      {
        yPercent: 0,
        opacity: 1,
        duration: o.wordDur || 0.52,
        stagger: o.stagger || 0.075,
        ease: o.ease || "power3.out",
      },
      startTime
    );
    return inners;
  }

  /** Deterministic tabular odometer rolling counter (safe on parallel worker seeks). */
  function animateOdometer(tl, elOrSel, fromVal, toVal, startTime, duration, fmtOpts) {
    const node = typeof elOrSel === "string" ? document.querySelector(elOrSel) : elOrSel;
    node.classList.add("mg-num");
    const proxy = { v: fromVal };
    const renderNum = () => {
      node.textContent = formatNumber(proxy.v, fmtOpts);
    };
    renderNum();
    tl.fromTo(
      proxy,
      { v: fromVal },
      { v: toVal, duration: duration || 1.1, ease: (fmtOpts && fmtOpts.ease) || "power3.out", onUpdate: renderNum },
      startTime
    );
  }

  /**
   * Build & animate a high-impact painted brush-stroke highlight stat slam
   * (crimson / gold / cyan) with rolling counter + optional camera impact shake.
   */
  function createBrushStat(containerEl, cfg) {
    const c = Object.assign({ color: "crimson", from: 0, to: 42000, prefix: "", suffix: "", decimals: 0, thousandsSep: "," }, cfg || {});
    const wrap = el("div", { class: "mg-brush-wrap" }, containerEl);
    const bg = el("div", { class: `mg-brush-bg mg-brush-${c.color}` }, wrap);
    const txt = el("div", { class: "mg-brush-text mg-num", text: formatNumber(c.from, c) }, wrap);
    if (c.fontSize) txt.style.fontSize = `${c.fontSize}px`;
    return { wrap, bg, txt, cfg: c };
  }

  function animateBrushStat(tl, statObj, startTime, opts) {
    const o = opts || {};
    const c = statObj.cfg;
    tl.fromTo(statObj.bg, { scaleX: 0, opacity: 0.4 }, { scaleX: 1, opacity: 1, duration: o.wipeDur || 0.48, ease: "power3.out" }, startTime);
    tl.fromTo(statObj.txt, { scale: 1.08, opacity: 0 }, { scale: 1.0, opacity: 1, duration: 0.38, ease: "power3.out" }, startTime + 0.10);
    animateOdometer(tl, statObj.txt, c.from, c.to, startTime + 0.12, o.countDur || 1.25, c);
    // Restraint rule: NEVER apply impactShake in motion graphics unless explicitly opted in via `o.shakeAmp > 0`
    if (o.stage && o.shakeAmp > 0) o.stage.impactShake(tl, startTime + 0.12, o.shakeAmp, 0.22);
  }

  /* ==========================================================================
   * 2. AFTER-EFFECTS ANIMATED CHARTS, GAUGES & FLOWCHART PIPELINES
   * ========================================================================== */

  /**
   * Create a 3D-ready glowing spline Line/Area Chart with dark grid, milestone dots & floating peak pill.
   */
  function createLineAreaChart(containerEl, cfg) {
    const c = Object.assign(
      {
        width: 860,
        height: 410,
        color: "#F4B942",
        glowColor: "rgba(244,185,66,0.48)",
        points: [
          { label: "1665", value: 12 },
          { label: "1669", value: 28 },
          { label: "1676", value: 46 },
          { label: "1684", value: 74 },
          { label: "1687", value: 100 },
        ],
        yMax: 110,
        yLabels: ["0", "25k", "50k", "75k", "100k"],
        peakFormat: { suffix: "×", decimals: 0 },
      },
      cfg || {}
    );

    const W = c.width, H = c.height;
    const padL = 78, padR = 52, padT = 56, padB = 56;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const uid = "mgc_" + Math.floor(Math.random() * 99999);

    const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, width: "100%", height: "100%", style: "overflow:visible;display:block;" }, containerEl);
    const defs = svgEl("defs", {}, svg);

    const areaGrad = svgEl("linearGradient", { id: `${uid}_area`, x1: "0", y1: "0", x2: "0", y2: "1" }, defs);
    svgEl("stop", { offset: "0%", "stop-color": c.color, "stop-opacity": "0.42" }, areaGrad);
    svgEl("stop", { offset: "100%", "stop-color": c.color, "stop-opacity": "0.0" }, areaGrad);

    const glowFilter = svgEl("filter", { id: `${uid}_glow`, x: "-20%", y: "-20%", width: "140%", height: "140%" }, defs);
    svgEl("feGaussianBlur", { stdDeviation: "4.5", result: "b" }, glowFilter);
    const merge = svgEl("feMerge", {}, glowFilter);
    svgEl("feMergeNode", { in: "b" }, merge);
    svgEl("feMergeNode", { in: "SourceGraphic" }, merge);

    const clip = svgEl("clipPath", { id: `${uid}_clip` }, defs);
    const clipRect = svgEl("rect", { x: padL - 10, y: 0, width: 0, height: H }, clip);

    // Subtle horizontal grid lines + Y axis labels
    const rows = c.yLabels.length - 1;
    for (let i = 0; i <= rows; i++) {
      const y = padT + plotH - (i / rows) * plotH;
      svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, stroke: "rgba(255,255,255,0.09)", "stroke-width": "1" }, svg);
      svgEl("text", {
        x: padL - 14, y: y + 5, "text-anchor": "end", fill: "rgba(210,228,245,0.68)",
        "font-family": "Segoe UI, sans-serif", "font-size": "15", "font-weight": "600", text: c.yLabels[i],
      }, svg);
    }

    // Compute pixel coordinates
    const pts = c.points.map((p, idx) => ({
      x: padL + (idx / Math.max(1, c.points.length - 1)) * plotW,
      y: padT + plotH - (Math.min(c.yMax, p.value) / c.yMax) * plotH,
      label: p.label,
      value: p.value,
    }));

    // X-axis labels
    pts.forEach((p) => {
      svgEl("line", { x1: p.x, y1: padT, x2: p.x, y2: padT + plotH, stroke: "rgba(255,255,255,0.05)", "stroke-width": "1" }, svg);
      svgEl("text", {
        x: p.x, y: H - 18, "text-anchor": "middle", fill: "rgba(210,228,245,0.72)",
        "font-family": "Segoe UI, sans-serif", "font-size": "16", "font-weight": "700", text: p.label,
      }, svg);
    });

    // Smooth Catmull-Rom-like quadratic path
    let lineD = `M ${pts[0].x.toFixed(1)} ${pts[0].y.toFixed(1)}`;
    for (let i = 0; i < pts.length - 1; i++) {
      const cur = pts[i], nxt = pts[i + 1];
      const cx = (cur.x + nxt.x) * 0.5;
      lineD += ` C ${cx.toFixed(1)} ${cur.y.toFixed(1)}, ${cx.toFixed(1)} ${nxt.y.toFixed(1)}, ${nxt.x.toFixed(1)} ${nxt.y.toFixed(1)}`;
    }
    const areaD = `${lineD} L ${pts[pts.length - 1].x.toFixed(1)} ${(padT + plotH).toFixed(1)} L ${pts[0].x.toFixed(1)} ${(padT + plotH).toFixed(1)} Z`;

    const areaGroup = svgEl("g", { "clip-path": `url(#${uid}_clip)` }, svg);
    svgEl("path", { d: areaD, fill: `url(#${uid}_area)` }, areaGroup);
    svgEl("path", { d: lineD, fill: "none", stroke: c.color, "stroke-width": "4.5", "stroke-linecap": "round", filter: `url(#${uid}_glow)` }, areaGroup);

    // Glowing milestone nodes
    const dots = pts.map((p) => {
      const g = svgEl("g", { opacity: "0" }, svg);
      svgEl("circle", { cx: p.x, cy: p.y, r: "11", fill: c.color, opacity: "0.24" }, g);
      svgEl("circle", { cx: p.x, cy: p.y, r: "5.5", fill: "#ffffff", stroke: c.color, "stroke-width": "3" }, g);
      return g;
    });

    // Floating Peak Badge near final point
    const last = pts[pts.length - 1];
    const badgeG = svgEl("g", { opacity: "0" }, svg);
    const bx = Math.min(W - 180, last.x - 130);
    const by = Math.max(10, last.y - 54);
    svgEl("rect", { x: bx, y: by, width: 168, height: 42, rx: 10, fill: "rgba(10,18,30,0.92)", stroke: c.color, "stroke-width": "2" }, badgeG);
    const badgeTxt = svgEl("text", {
      x: bx + 84, y: by + 28, "text-anchor": "middle", fill: c.color,
      "font-family": "Segoe UI, sans-serif", "font-size": "22", "font-weight": "800", text: formatNumber(0, c.peakFormat),
    }, badgeG);

    return { svg, clipRect, plotW: plotW + 30, dots, badgeG, badgeTxt, peakVal: c.peakDisplayValue || last.value, peakFormat: c.peakFormat };
  }

  function animateLineAreaChart(tl, chart, startTime, duration) {
    const dur = duration || 1.35;
    tl.fromTo(chart.clipRect, { attr: { width: 0 } }, { attr: { width: chart.plotW }, duration: dur, ease: "power2.inOut" }, startTime);
    tl.to(chart.dots, { opacity: 1, duration: 0.22, stagger: dur / Math.max(1, chart.dots.length), ease: "power2.out" }, startTime + 0.08);
    tl.fromTo(chart.badgeG, { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.35, ease: "back.out(1.6)" }, startTime + dur * 0.62);
    animateOdometer(tl, chart.badgeTxt, 0, chart.peakVal, startTime + dur * 0.55, dur * 0.55, chart.peakFormat);
  }

  /**
   * Create a Depth-Layered Glowing Bar Chart (ideal for sandwiching BEHIND foreground subject cutouts!).
   */
  function createDepthBarChart(containerEl, cfg) {
    const c = Object.assign({ color: "gold", items: [] }, cfg || {});
    const wrap = el("div", { class: "mg-bar-chart" }, containerEl);
    const rows = c.items.map((it) => {
      const row = el("div", { class: "mg-bar-row" }, wrap);
      el("div", { class: "mg-bar-label", text: it.label }, row);
      const track = el("div", { class: "mg-bar-track" }, row);
      const fill = el("div", { class: `mg-bar-fill mg-bar-fill-${it.color || c.color}` }, track);
      const valNode = el("span", { class: "mg-num", text: formatNumber(0, it.format || c.format) }, fill);
      return { row, fill, valNode, pct: it.pct, value: it.value, format: it.format || c.format };
    });
    return { wrap, rows };
  }

  function animateDepthBarChart(tl, chart, startTime, duration) {
    const dur = duration || 1.1;
    chart.rows.forEach((r, idx) => {
      const t0 = startTime + idx * 0.14;
      tl.fromTo(r.row, { opacity: 0, x: -24 }, { opacity: 1, x: 0, duration: 0.3, ease: "power3.out" }, t0);
      tl.fromTo(r.fill, { width: "0%" }, { width: `${r.pct}%`, duration: dur * 0.72, ease: "power3.out" }, t0 + 0.06);
      animateOdometer(tl, r.valNode, 0, r.value, t0 + 0.06, dur * 0.72, r.format);
    });
  }

  /** Create a sleek glassmorphic Flowchart Pill Pipeline (`Node A -> Node B -> Node C`). */
  function createFlowPipeline(containerEl, cfg) {
    const c = Object.assign({ nodes: [], accentColor: "#F4B942" }, cfg || {});
    const row = el("div", { class: "mg-flow-row" }, containerEl);
    const items = [];
    c.nodes.forEach((n, idx) => {
      const card = el("div", { class: "mg-flow-node", style: { opacity: "0" } }, row);
      if (n.icon && ICONS[n.icon]) {
        const ic = el("div", { html: ICONS[n.icon], style: { color: n.color || c.accentColor, display: "flex" } }, card);
        ic.setAttribute("aria-hidden", "true");
      }
      const txtBox = el("div", {}, card);
      el("div", { class: "mg-flow-node-title", text: n.title }, txtBox);
      if (n.sub) el("div", { class: "mg-flow-node-sub", text: n.sub }, txtBox);
      items.push({ type: "node", el: card });

      if (idx < c.nodes.length - 1) {
        const svg = svgEl("svg", { class: "mg-flow-arrow", viewBox: "0 0 48 24" }, row);
        const line = svgEl("path", {
          d: "M 2 12 L 40 12 M 33 6 L 42 12 L 33 18",
          fill: "none", stroke: c.accentColor, "stroke-width": "2.4", "stroke-linecap": "round", "stroke-linejoin": "round",
          "stroke-dasharray": "64", "stroke-dashoffset": "64",
        }, svg);
        items.push({ type: "arrow", el: line });
      }
    });
    return { row, items };
  }

  function animateFlowPipeline(tl, pipe, startTime) {
    let cursorT = startTime;
    pipe.items.forEach((it) => {
      if (it.type === "node") {
        tl.fromTo(it.el, { opacity: 0, y: 16, scale: 0.92 }, { opacity: 1, y: 0, scale: 1, duration: 0.34, ease: "back.out(1.4)" }, cursorT);
        cursorT += 0.16;
      } else {
        tl.to(it.el, { attr: { "stroke-dashoffset": 0 }, duration: 0.24, ease: "power2.out" }, cursorT);
        cursorT += 0.12;
      }
    });
  }

  /* ==========================================================================
   * 3. OBJECT CALLOUT ANNOTATIONS, PARABOLIC COMPARISON ARCS & LOUPE
   * ========================================================================== */

  /**
   * Create a clean After-Effects elbow callout annotation inside a 1920x1080 SVG overlay.
   */
  function createCalloutAnnotation(svgElRoot, cfg) {
    const c = Object.assign(
      { targetX: 600, targetY: 500, elbowX: 700, elbowY: 410, endX: 930, color: "#00E5FF", kicker: "TARGET", title: "Annotated Object", align: "left" },
      cfg || {}
    );
    const g = svgEl("g", {}, svgElRoot);
    const pulse = svgEl("circle", { cx: c.targetX, cy: c.targetY, r: "18", fill: "none", stroke: c.color, "stroke-width": "2.4", opacity: "0" }, g);
    const dot = svgEl("circle", { cx: c.targetX, cy: c.targetY, r: "6", fill: c.color, opacity: "0" }, g);

    const d = `M ${c.targetX} ${c.targetY} L ${c.elbowX} ${c.elbowY} L ${c.endX} ${c.elbowY}`;
    const len = Math.hypot(c.elbowX - c.targetX, c.elbowY - c.targetY) + Math.abs(c.endX - c.elbowX) + 10;
    const line = svgEl("path", {
      d, fill: "none", stroke: c.color, "stroke-width": "2.6", "stroke-linecap": "round", "stroke-linejoin": "round",
      "stroke-dasharray": len.toFixed(1), "stroke-dashoffset": len.toFixed(1),
    }, g);

    const textX = c.align === "right" ? c.endX : c.elbowX + 10;
    const anchor = c.align === "right" ? "end" : "start";
    const lblG = svgEl("g", { opacity: "0" }, g);
    svgEl("text", {
      x: textX, y: c.elbowY - 34, "text-anchor": anchor, fill: c.color,
      "font-family": "Segoe UI, sans-serif", "font-size": "14", "font-weight": "800", "letter-spacing": "2", text: c.kicker.toUpperCase(),
    }, lblG);
    svgEl("text", {
      x: textX, y: c.elbowY - 10, "text-anchor": anchor, fill: "#ffffff",
      "font-family": "Segoe UI, sans-serif", "font-size": "24", "font-weight": "800", text: c.title,
    }, lblG);

    return { g, pulse, dot, line, lblG, len };
  }

  function animateCallout(tl, co, startTime) {
    tl.to(co.dot, { opacity: 1, duration: 0.16 }, startTime);
    tl.fromTo(co.pulse, { opacity: 0.9, attr: { r: 6 } }, { opacity: 0, attr: { r: 28 }, duration: 0.55, ease: "power2.out" }, startTime);
    tl.to(co.line, { attr: { "stroke-dashoffset": 0 }, duration: 0.42, ease: "power3.out" }, startTime + 0.08);
    tl.fromTo(co.lblG, { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.34, ease: "power3.out" }, startTime + 0.28);
  }

  /**
   * Create a glowing curved parabolic comparison arc between two points (`10€ -> 50€` style).
   */
  function createComparisonArc(svgElRoot, cfg) {
    const c = Object.assign({ x1: 360, y1: 600, x2: 1120, y2: 600, peakY: 360, color: "#F4B942", labelA: "10€", labelB: "50€" }, cfg || {});
    const mx = (c.x1 + c.x2) * 0.5;
    const d = `M ${c.x1} ${c.y1} Q ${mx} ${c.peakY} ${c.x2} ${c.y2}`;
    const approxLen = Math.hypot(c.x2 - c.x1, c.y2 - c.y1) * 1.35;

    const g = svgEl("g", {}, svgElRoot);
    const arc = svgEl("path", {
      d, fill: "none", stroke: c.color, "stroke-width": "3.2", "stroke-linecap": "round",
      "stroke-dasharray": approxLen.toFixed(1), "stroke-dashoffset": approxLen.toFixed(1),
    }, g);

    const makeCard = (x, y, txt) => {
      const cg = svgEl("g", { opacity: "0" }, g);
      svgEl("rect", { x: x - 64, y: y - 30, width: 128, height: 60, rx: 14, fill: "rgba(10,16,28,0.92)", stroke: c.color, "stroke-width": "2" }, cg);
      svgEl("text", {
        x, y: y + 10, "text-anchor": "middle", fill: "#ffffff",
        "font-family": "Segoe UI, sans-serif", "font-size": "28", "font-weight": "800", text: txt,
      }, cg);
      return cg;
    };

    const cardA = makeCard(c.x1, c.y1, c.labelA);
    const cardB = makeCard(c.x2, c.y2, c.labelB);
    return { g, arc, cardA, cardB };
  }

  function animateComparisonArc(tl, arcObj, startTime, duration) {
    const dur = duration || 0.9;
    tl.fromTo(arcObj.cardA, { opacity: 0, scale: 0.85 }, { opacity: 1, scale: 1, duration: 0.3, ease: "back.out(1.6)", transformOrigin: "50% 50%" }, startTime);
    tl.to(arcObj.arc, { attr: { "stroke-dashoffset": 0 }, duration: dur * 0.72, ease: "power2.inOut" }, startTime + 0.14);
    tl.fromTo(arcObj.cardB, { opacity: 0, scale: 0.85 }, { opacity: 1, scale: 1, duration: 0.34, ease: "back.out(1.6)", transformOrigin: "50% 50%" }, startTime + dur * 0.68);
  }

  /* ==========================================================================
   * 4. 3D TIMELINE GRIDS, ICON BREAKDOWNS & SPLIT-SCREEN PANELS
   * ========================================================================== */

  function createTimelineGrid(containerEl, cfg) {
    const c = Object.assign({ cols: 5, cells: [], highlightIndices: [5, 6, 7] }, cfg || {});
    const grid = el("div", { class: "mg-cal-grid", style: { gridTemplateColumns: `repeat(${c.cols}, 1fr)` } }, containerEl);
    const cellNodes = c.cells.map((cell, i) => {
      const box = el("div", { class: "mg-cal-cell" }, grid);
      const glow = el("div", { class: "mg-cal-cell-glow" }, box);
      const num = el("div", { class: "mg-cal-cell-num", text: cell.num || String(i + 1) }, box);
      const tag = el("div", { class: "mg-cal-cell-tag", text: cell.tag || "" }, box);
      return { box, glow, num, tag, highlight: c.highlightIndices.includes(i) };
    });
    return { grid, cellNodes };
  }

  function animateTimelineGrid(tl, gObj, startTime) {
    let idx = 0;
    gObj.cellNodes.forEach((cell) => {
      if (!cell.highlight) return;
      const t0 = startTime + idx * 0.16;
      tl.to(cell.glow, { opacity: 1, duration: 0.32, ease: "power2.out" }, t0);
      tl.to(cell.num, { color: "#0b111c", duration: 0.25 }, t0);
      tl.to(cell.tag, { color: "#0b111c", duration: 0.25 }, t0);
      idx++;
    });
  }

  function createIconBreakdown(containerEl, cfg) {
    const c = Object.assign({ items: [] }, cfg || {});
    const list = el("div", { class: "mg-icon-list" }, containerEl);
    const rows = c.items.map((it) => {
      const item = el("div", { class: "mg-icon-item", style: { opacity: "0" } }, list);
      const isGold = it.color === "gold";
      const badge = el("div", {
        class: `mg-icon-badge ${isGold ? "mg-icon-badge-gold" : ""}`,
        html: ICONS[it.icon || "check"] || ICONS.check,
        style: { color: isGold ? "#F4B942" : "#00E5FF" },
      }, item);
      const txt = el("div", {}, item);
      el("div", { class: "mg-icon-title", text: it.title }, txt);
      if (it.sub) el("div", { class: "mg-icon-sub", text: it.sub, style: { color: isGold ? "#F4B942" : "#00E5FF" } }, txt);
      return { item, badge };
    });
    return { list, rows };
  }

  function animateIconBreakdown(tl, bd, startTime) {
    bd.rows.forEach((r, idx) => {
      const t0 = startTime + idx * 0.20;
      tl.fromTo(r.item, { opacity: 0, x: -28 }, { opacity: 1, x: 0, duration: 0.38, ease: "power3.out" }, t0);
      tl.fromTo(r.badge, { scale: 0.6 }, { scale: 1.0, duration: 0.34, ease: "back.out(1.8)" }, t0);
    });
  }

  function createSplitPanels(containerEl, cfg) {
    const c = Object.assign({ panels: [], height: 340 }, cfg || {});
    const row = el("div", { class: "mg-split-row" }, containerEl);
    const built = c.panels.map((p) => {
      const wrap = el("div", { style: { position: "relative", flex: "1", opacity: "0" } }, row);
      const frame = el("div", { class: "mg-split-panel", style: { height: `${c.height}px` } }, wrap);
      if (p.html) frame.innerHTML = p.html;
      el("div", { class: "mg-floor-reflect" }, wrap);
      return { wrap, frame };
    });
    return { row, panels: built };
  }

  function animateSplitPanels(tl, sp, startTime) {
    sp.panels.forEach((p, idx) => {
      tl.fromTo(p.wrap, { opacity: 0, y: 36, scale: 0.94 }, { opacity: 1, y: 0, scale: 1, duration: 0.45, ease: "power3.out" }, startTime + idx * 0.16);
    });
  }

  /* ==========================================================================
   * 5. INTERACTIVE UI/UX MOTION STUDIO (Dashboard, Search, Cards, Feed, Cursor, Toast)
   * ========================================================================== */

  /**
   * Build a high-craft dark/glassmorphic Application / Web / Scientific Dashboard UI
   * with live search bar, metric cards, scrollable feed rows, toggle switch, toast & floor reflection.
   */
  function createUIWindow(containerEl, cfg) {
    const c = Object.assign(
      {
        width: 980,
        url: "onuronon.science/lab/orbital-mechanics",
        searchPlaceholder: "Search scientific archive...",
        metrics: [
          { k: "ORBITAL VELOCITY", v: "29.78 km/s", d: "+0.00% Kepler Sync" },
          { k: "SOLAR GRAVITY", v: "5.93 mm/s²", d: "Inverse-Square Verified" },
          { k: "SIMULATION", v: "1,024×", d: "Real-Time Physics" },
        ],
        feed: [
          { title: "Principia Mathematica — Book I (1687)", badge: "ARCHIVE", toggle: true },
          { title: "Law of Universal Gravitation — F = G·m₁m₂/r²", badge: "DERIVED", toggle: false },
          { title: "Elliptical Keplerian Orbit Verification", badge: "SOLVED", toggle: false },
          { title: "Fluxions & Instantaneous Rate of Change", badge: "CALCULUS", toggle: false },
          { title: "Prism Optical Dispersion Spectrum (1666)", badge: "OPTICS", toggle: false },
        ],
        toastText: "Gravitation Model Locked — 99.98% Match",
      },
      cfg || {}
    );

    const outer = el("div", { style: { position: "relative", width: `${c.width}px` } }, containerEl);
    const shell = el("div", { class: "mg-ui-shell" }, outer);

    // Chrome Bar
    const chrome = el("div", { class: "mg-ui-chrome" }, shell);
    el("span", { class: "mg-ui-dot mg-ui-dot-r" }, chrome);
    el("span", { class: "mg-ui-dot mg-ui-dot-y" }, chrome);
    el("span", { class: "mg-ui-dot mg-ui-dot-g" }, chrome);
    el("div", { class: "mg-ui-urlbar", text: c.url }, chrome);

    // Body
    const body = el("div", { class: "mg-ui-body" }, shell);

    // Interactive Search Bar
    const searchBox = el("div", { class: "mg-ui-search" }, body);
    el("div", { html: ICONS.search, style: { color: "#00E5FF", display: "flex" } }, searchBox);
    const searchText = el("span", { text: c.searchPlaceholder, style: { color: "rgba(180,205,230,0.48)" } }, searchBox);
    const caret = el("span", { class: "mg-ui-caret", style: { opacity: "0" } }, searchBox);

    // Metric Cards Row
    const metricsRow = el("div", { class: "mg-ui-metrics" }, body);
    const cards = c.metrics.map((m) => {
      const card = el("div", { class: "mg-ui-card" }, metricsRow);
      el("div", { class: "mg-ui-card-k", text: m.k }, card);
      const valEl = el("div", { class: "mg-ui-card-v mg-num", text: m.v }, card);
      el("div", { class: "mg-ui-card-d", text: m.d }, card);
      return { card, valEl };
    });

    // Scrollable Feed Viewport
    const feedViewport = el("div", { class: "mg-ui-feed-viewport" }, body);
    const feedTrack = el("div", { class: "mg-ui-feed-track" }, feedViewport);
    const feedRows = c.feed.map((f) => {
      const r = el("div", { class: "mg-ui-feed-row" }, feedTrack);
      el("div", { text: f.title, style: { fontSize: "17px", fontWeight: "700", color: "#edf5ff" } }, r);
      const right = el("div", { style: { display: "flex", alignItems: "center", gap: "12px" } }, r);
      el("span", { class: "mg-ui-pill", text: f.badge }, right);
      const toggle = el("div", { class: "mg-ui-toggle" }, right);
      const knob = el("div", { class: "mg-ui-toggle-knob" }, toggle);
      return { row: r, toggle, knob };
    });

    // Toast + Glass Glare + Floor Reflection
    const toast = el("div", { class: "mg-ui-toast" }, shell);
    el("span", { html: ICONS.check, style: { color: "#F4B942", display: "flex" } }, toast);
    el("span", { text: c.toastText }, toast);
    el("div", { class: "mg-ui-screen-glare" }, shell);
    el("div", { class: "mg-floor-reflect" }, outer);

    return { outer, shell, searchBox, searchText, caret, cards, feedTrack, feedRows, toast };
  }

  /** Create a sleek After-Effects vector cursor + click-ripple ring inside a UI container. */
  function createAnimatedCursor(containerEl) {
    const ripple = el("div", { class: "mg-click-ripple" }, containerEl);
    const cursor = el("div", {
      class: "mg-cursor",
      html: `<svg width="34" height="34" viewBox="0 0 32 32"><path d="M5 3 L26 15.5 L16.2 18.2 L12.2 28 L5 3 Z" fill="#ffffff" stroke="#08101c" stroke-width="2.4" stroke-linejoin="round"/></svg>`,
    }, containerEl);
    return { cursor, ripple };
  }

  /** Smoothly glide cursor to (x, y) and optionally perform a crisp click press + cyan ripple ring. */
  function animateCursorMove(tl, cursorObj, x, y, startTime, duration, opts) {
    const o = opts || {};
    tl.to(cursorObj.cursor, { x, y, duration: duration || 0.55, ease: o.ease || "power2.inOut" }, startTime);
    if (o.click) {
      const ct = startTime + (duration || 0.55);
      tl.to(cursorObj.cursor, { scale: 0.82, duration: 0.08, ease: "power2.in" }, ct);
      tl.to(cursorObj.cursor, { scale: 1.0, duration: 0.14, ease: "back.out(2)" }, ct + 0.08);
      tl.fromTo(
        cursorObj.ripple,
        { x: x + 4, y: y + 4, scale: 0.25, opacity: 0.95 },
        { x: x + 4, y: y + 4, scale: 1.45, opacity: 0, duration: 0.42, ease: "power2.out" },
        ct + 0.02
      );
    }
  }

  /** Deterministic character-by-character typing animation inside a UI input element. */
  function animateTyping(tl, textEl, caretEl, fullText, startTime, duration, searchBoxEl) {
    const proxy = { n: 0 };
    const dur = duration || 0.9;
    tl.set(caretEl, { opacity: 1 }, startTime);
    if (searchBoxEl) tl.to(searchBoxEl, { borderColor: "#00E5FF", boxShadow: "0 0 22px rgba(0,229,255,0.32)", duration: 0.18 }, startTime);
    tl.fromTo(
      proxy,
      { n: 0 },
      {
        n: fullText.length,
        duration: dur,
        ease: "none",
        onUpdate: () => {
          const count = Math.round(proxy.n);
          if (count <= 0) {
            textEl.textContent = "Search scientific archive...";
            textEl.style.color = "rgba(180,205,230,0.48)";
          } else {
            textEl.textContent = fullText.slice(0, count);
            textEl.style.color = "#ffffff";
          }
        },
      },
      startTime
    );
    tl.set(caretEl, { opacity: 0 }, startTime + dur + 0.15);
  }

  /** Smoothly highlight a UI card or toggle switch deterministically on click. */
  function animateUIToggle(tl, toggleObj, startTime) {
    tl.to(toggleObj.toggle, { backgroundColor: "#14c98e", boxShadow: "0 0 18px rgba(20,201,142,0.55)", duration: 0.22 }, startTime);
    tl.to(toggleObj.knob, { x: 22, duration: 0.22, ease: "power2.out" }, startTime);
    if (toggleObj.row) {
      tl.to(toggleObj.row, { backgroundColor: "rgba(244,185,66,0.16)", borderColor: "rgba(244,185,66,0.75)", duration: 0.22 }, startTime);
    }
  }

  /** Smoothly scroll a UI feed track & pop a confirmation toast notification. */
  function animateUIScroll(tl, feedTrackEl, targetY, startTime, duration) {
    tl.to(feedTrackEl, { y: targetY, duration: duration || 0.85, ease: "power2.inOut" }, startTime);
  }

  function popToast(tl, toastEl, startTime) {
    tl.fromTo(toastEl, { opacity: 0, y: 26, scale: 0.92 }, { opacity: 1, y: 0, scale: 1, duration: 0.38, ease: "back.out(1.6)" }, startTime);
  }

  /* ==========================================================================
   * 6. TWO NATURAL TRANSITION STYLES:
   *    (A) Single-Page Infinite Canvas World (Google Keynote / AE Camera Glide)
   *    (B) Smooth Scene-Change Transitions (Crossfade, Dip-Dark, Slide, Zoom-Portal)
   * ========================================================================== */

  /**
   * Style A: Create a Continuous Single-Page Infinite World Camera.
   * Place multiple 1920x1080 `.mg-world-board` panels at spatial `(x, y)` coordinates on
   * ONE shared page and glide smoothly Left, Right, Up, Down, Zoom-In, or Zoom-Out between them!
   *
   * @param {string|HTMLElement} canvasElOrSel - The `.mg-world-canvas` wrapper inside `.mg-world-viewport`
   * @param {Object} [opts] - { viewportW: 1920, viewportH: 1080 }
   */
  function createInfiniteWorld(canvasElOrSel, opts) {
    const canvasEl = typeof canvasElOrSel === "string" ? document.querySelector(canvasElOrSel) : canvasElOrSel;
    const o = Object.assign({ viewportW: 1920, viewportH: 1080 }, opts || {});
    const boards = {};
    // Camera looks at world coordinate (camX, camY) with zoom `scale`
    const cam = { x: o.viewportW * 0.5, y: o.viewportH * 0.5, scale: 1.0 };

    function render() {
      const tx = o.viewportW * 0.5 - cam.x * cam.scale;
      const ty = o.viewportH * 0.5 - cam.y * cam.scale;
      canvasEl.style.transform = `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0px) scale(${cam.scale.toFixed(5)})`;
    }

    /** Register a spatial board at top-left world coordinates (x, y) with optional default zoom scale. */
    function registerBoard(id, elOrSel, x, y, defaultScale) {
      const node = typeof elOrSel === "string" ? document.querySelector(elOrSel) : elOrSel;
      if (node) {
        node.style.left = `${x}px`;
        node.style.top = `${y}px`;
      }
      boards[id] = {
        id,
        el: node,
        x,
        y,
        cx: x + o.viewportW * 0.5,
        cy: y + o.viewportH * 0.5,
        scale: defaultScale !== undefined ? defaultScale : 1.0,
      };
      return boards[id];
    }

    /** Instantly frame a board (typically at t = 0). */
    function focusBoard(tl, id, atTime, scaleOverride) {
      const b = boards[id];
      if (!b) return;
      const sc = scaleOverride !== undefined ? scaleOverride : b.scale;
      tl.set(cam, { x: b.cx, y: b.cy, scale: sc, onComplete: render }, atTime);
      tl.call(render, null, atTime + 1e-4);
    }

    /**
     * Smooth After-Effects / Keynote camera glide across the single shared canvas
     * (Left, Right, Up, Down, Diagonal, Zoom-In, or Zoom-Out) with optional subtle lift-out arc!
     */
    function glideTo(tl, targetIdOrCoords, startTime, duration, glideOpts) {
      const go = glideOpts || {};
      const dur = duration || 0.90;
      const ease = go.ease || "power3.inOut";
      const target =
        typeof targetIdOrCoords === "string"
          ? boards[targetIdOrCoords]
          : { cx: targetIdOrCoords.x, cy: targetIdOrCoords.y, scale: targetIdOrCoords.scale || 1.0 };
      if (!target) return;

      const endScale = go.scale !== undefined ? go.scale : target.scale;
      const targetX = target.cx + (go.offsetX || 0);
      const targetY = target.cy + (go.offsetY || 0);

      // Smooth spatial X/Y glide
      tl.to(cam, { x: targetX, y: targetY, duration: dur, ease, onUpdate: render }, startTime);

      // Optional subtle Keynote "camera lift" zoom-out mid-travel (e.g. liftScale: 0.93) before settling smoothly in
      if (go.liftScale && Math.abs(go.liftScale - endScale) > 0.01) {
        tl.to(cam, { scale: go.liftScale, duration: dur * 0.45, ease: "power2.out", onUpdate: render }, startTime);
        tl.to(cam, { scale: endScale, duration: dur * 0.55, ease: "power2.inOut", onUpdate: render }, startTime + dur * 0.45);
      } else {
        tl.to(cam, { scale: endScale, duration: dur, ease, onUpdate: render }, startTime);
      }
    }

    /** Subtle calm dolly-zoom or pan INSIDE the currently framed board (zero jitter!). */
    function gentleDrift(tl, id, startTime, duration, driftOpts) {
      const b = boards[id];
      if (!b) return;
      const d = driftOpts || {};
      tl.to(
        cam,
        {
          x: b.cx + (d.dx || 0),
          y: b.cy + (d.dy || 0),
          scale: d.toScale !== undefined ? d.toScale : b.scale,
          duration: duration || 3.5,
          ease: d.ease || "sine.inOut",
          onUpdate: render,
        },
        startTime
      );
    }

    render();
    return { cam, boards, render, registerBoard, focusBoard, glideTo, gentleDrift };
  }

  /**
   * Style B: Smooth Scene-Change Transitions (for switching distinct worlds or tools,
   * replacing abrupt hard cuts with natural crossfade, dip-dark, directional push, or zoom-portal).
   */
  function transitionScene(tl, fromElOrSel, toElOrSel, atTime, opts) {
    const fromEl = typeof fromElOrSel === "string" ? document.querySelector(fromElOrSel) : fromElOrSel;
    const toEl = typeof toElOrSel === "string" ? document.querySelector(toElOrSel) : toElOrSel;
    const o = Object.assign({ style: "crossfade", duration: 0.55, ease: "power3.inOut" }, opts || {});
    const dur = o.duration;

    tl.set(toEl, { display: "block", pointerEvents: "auto" }, atTime);

    if (o.style === "crossfade") {
      tl.fromTo(toEl, { opacity: 0 }, { opacity: 1, duration: dur, ease: "power2.inOut" }, atTime);
      tl.to(fromEl, { opacity: 0, duration: dur, ease: "power2.inOut" }, atTime);
    } else if (o.style === "dip-dark") {
      const half = dur * 0.5;
      tl.to(fromEl, { opacity: 0, duration: half, ease: "power2.in" }, atTime);
      tl.fromTo(toEl, { opacity: 0 }, { opacity: 1, duration: half, ease: "power2.out" }, atTime + half);
    } else if (o.style === "slide-left" || o.style === "slide-right" || o.style === "slide-up" || o.style === "slide-down") {
      const map = {
        "slide-left":  { fx: -1920, fy: 0,     tx: 1920,  ty: 0 },
        "slide-right": { fx: 1920,  fy: 0,     tx: -1920, ty: 0 },
        "slide-up":    { fx: 0,     fy: -1080, tx: 0,     ty: 1080 },
        "slide-down":  { fx: 0,     fy: 1080,  tx: 0,     ty: -1080 },
      }[o.style];
      tl.to(fromEl, { x: map.fx, y: map.fy, opacity: 0.35, duration: dur, ease: o.ease }, atTime);
      tl.fromTo(toEl, { x: map.tx, y: map.ty, opacity: 1 }, { x: 0, y: 0, opacity: 1, duration: dur, ease: o.ease }, atTime);
    } else if (o.style === "zoom-in" || o.style === "zoom-out") {
      const isIn = o.style === "zoom-in";
      tl.to(fromEl, { scale: isIn ? 1.18 : 0.86, opacity: 0, duration: dur, ease: o.ease }, atTime);
      tl.fromTo(toEl, { scale: isIn ? 0.86 : 1.18, opacity: 0 }, { scale: 1.0, opacity: 1, duration: dur, ease: o.ease }, atTime);
    }

    tl.set(fromEl, { display: "none" }, atTime + dur + 0.02);
  }

  /* ==========================================================================
   * 7. PER-ELEMENT INDEPENDENT ENTER / EXIT CHOREOGRAPHY (12 STUDIO PRESETS)
   *    Mix freely on a steady stage, inside 3D Cinema Cameras, or Infinite Worlds!
   * ========================================================================== */

  const ELEMENT_STYLES = [
    "fade",
    "slide-left",
    "slide-right",
    "slide-up",
    "slide-down",
    "mask-up",
    "mask-left",
    "mask-right",
    "pop-scale",
    "zoom-drop",
    "blur-focus",
    "flip-3d",
    "iris-circle",
  ];

  function getElementTransitionProps(style, mode, distance) {
    const d = distance !== undefined ? distance : 72;
    const isEnter = mode !== "exit";
    switch (style) {
      case "slide-left":
        return isEnter ? { from: { x: d, opacity: 0 }, to: { x: 0, opacity: 1 } } : { to: { x: -d, opacity: 0 } };
      case "slide-right":
        return isEnter ? { from: { x: -d, opacity: 0 }, to: { x: 0, opacity: 1 } } : { to: { x: d, opacity: 0 } };
      case "slide-up":
        return isEnter ? { from: { y: d, opacity: 0 }, to: { y: 0, opacity: 1 } } : { to: { y: -d, opacity: 0 } };
      case "slide-down":
        return isEnter ? { from: { y: -d, opacity: 0 }, to: { y: 0, opacity: 1 } } : { to: { y: d, opacity: 0 } };
      case "mask-up":
        return isEnter
          ? { from: { clipPath: "inset(100% 0% 0% 0%)", y: 24, opacity: 0.4 }, to: { clipPath: "inset(0% 0% 0% 0%)", y: 0, opacity: 1 } }
          : { to: { clipPath: "inset(0% 0% 100% 0%)", y: -20, opacity: 0 } };
      case "mask-left":
        return isEnter
          ? { from: { clipPath: "inset(0% 100% 0% 0%)", x: -18, opacity: 0.5 }, to: { clipPath: "inset(0% 0% 0% 0%)", x: 0, opacity: 1 } }
          : { to: { clipPath: "inset(0% 0% 0% 100%)", x: -18, opacity: 0 } };
      case "mask-right":
        return isEnter
          ? { from: { clipPath: "inset(0% 0% 0% 100%)", x: 18, opacity: 0.5 }, to: { clipPath: "inset(0% 0% 0% 0%)", x: 0, opacity: 1 } }
          : { to: { clipPath: "inset(0% 100% 0% 0%)", x: 18, opacity: 0 } };
      case "pop-scale":
        return isEnter
          ? { from: { scale: 0.80, opacity: 0 }, to: { scale: 1.0, opacity: 1 }, defaultEase: "back.out(1.6)" }
          : { to: { scale: 0.82, opacity: 0 }, defaultEase: "power2.in" };
      case "zoom-drop":
        return isEnter
          ? { from: { scale: 1.18, opacity: 0 }, to: { scale: 1.0, opacity: 1 }, defaultEase: "power3.out" }
          : { to: { scale: 1.15, opacity: 0 }, defaultEase: "power2.in" };
      case "blur-focus":
        return isEnter
          ? { from: { filter: "blur(14px)", scale: 1.03, opacity: 0 }, to: { filter: "blur(0px)", scale: 1.0, opacity: 1 }, defaultEase: "power2.out" }
          : { to: { filter: "blur(14px)", scale: 0.97, opacity: 0 }, defaultEase: "power2.in" };
      case "flip-3d":
        return isEnter
          ? { from: { rotationY: -28, transformPerspective: 1000, opacity: 0 }, to: { rotationY: 0, transformPerspective: 1000, opacity: 1 }, defaultEase: "power3.out" }
          : { to: { rotationY: 28, transformPerspective: 1000, opacity: 0 }, defaultEase: "power2.in" };
      case "iris-circle":
        return isEnter
          ? { from: { clipPath: "circle(0% at 50% 50%)", opacity: 0.5 }, to: { clipPath: "circle(125% at 50% 50%)", opacity: 1 }, defaultEase: "power3.out" }
          : { to: { clipPath: "circle(0% at 50% 50%)", opacity: 0 }, defaultEase: "power2.in" };
      case "fade":
      default:
        return isEnter ? { from: { opacity: 0 }, to: { opacity: 1 } } : { to: { opacity: 0 } };
    }
  }

  /**
   * Animate an individual element (or NodeList/selector) INTO frame with any of the 13 ELEMENT_STYLES.
   */
  function enterElement(tl, target, startTime, opts) {
    const o = Object.assign({ style: "slide-up", duration: 0.58, distance: 68, stagger: 0 }, opts || {});
    const spec = getElementTransitionProps(o.style, "enter", o.distance);
    const toVars = Object.assign({}, spec.to, {
      duration: o.duration,
      stagger: o.stagger,
      ease: o.ease || spec.defaultEase || "power3.out",
    });
    tl.fromTo(target, spec.from, toVars, startTime);
  }

  /**
   * Animate an individual element OUT of frame independently with its own style & timing.
   */
  function exitElement(tl, target, startTime, opts) {
    const o = Object.assign({ style: "fade", duration: 0.48, distance: 68, stagger: 0 }, opts || {});
    const spec = getElementTransitionProps(o.style, "exit", o.distance);
    const toVars = Object.assign({}, spec.to, {
      duration: o.duration,
      stagger: o.stagger,
      ease: o.ease || spec.defaultEase || "power2.inOut",
    });
    tl.to(target, toVars, startTime);
  }

  /**
   * High-level After-Effects per-element choreography helper:
   *   MG.choreographStage(tl, [
   *     { target: "#title", enterAt: 0.2, enterStyle: "mask-left", exitAt: 3.4, exitStyle: "slide-up" },
   *     { target: "#card1", enterAt: 0.5, enterStyle: "pop-scale", exitAt: 3.6, exitStyle: "blur-focus" },
   *   ]);
   */
  function choreographStage(tl, entries) {
    (entries || []).forEach((item) => {
      if (item.enterAt !== undefined) {
        enterElement(tl, item.target, item.enterAt, {
          style: item.enterStyle || "slide-up",
          duration: item.enterDur || item.duration || 0.58,
          distance: item.distance,
          stagger: item.stagger || 0,
          ease: item.enterEase,
        });
      }
      if (item.exitAt !== undefined) {
        exitElement(tl, item.target, item.exitAt, {
          style: item.exitStyle || "fade",
          duration: item.exitDur || item.duration || 0.48,
          distance: item.distance,
          stagger: item.stagger || 0,
          ease: item.exitEase,
        });
      }
    });
  }

  /* ==========================================================================
   * 8. APPLE iOS 26 "LIQUID GLASS" UI & OPTICAL REFRACTION SYSTEM (v2.0)
   * ========================================================================== */

  /** Inject SVG refractive displacement & liquid-goo merge filter bank into the DOM. */
  function injectLiquidGlassFilters(rootEl) {
    if (document.getElementById("mg-liquid-svg-defs")) return;
    const svg = svgEl("svg", { id: "mg-liquid-svg-defs", width: "0", height: "0", style: "position:absolute;pointer-events:none;" }, rootEl || document.body);
    const defs = svgEl("defs", {}, svg);

    // Subtle organic glass edge refraction filter
    const refr = svgEl("filter", { id: "mg-liquid-refract", x: "-10%", y: "-10%", width: "120%", height: "120%" }, defs);
    svgEl("feTurbulence", { type: "fractalNoise", baseFrequency: "0.012 0.018", numOctaves: "2", seed: "7", result: "noise" }, refr);
    svgEl("feDisplacementMap", { in: "SourceGraphic", in2: "noise", scale: "6", xChannelSelector: "R", yChannelSelector: "G" }, refr);

    // Liquid mercury / droplet goo-merge filter for morphing pills & droplets
    const goo = svgEl("filter", { id: "mg-liquid-goo" }, defs);
    svgEl("feGaussianBlur", { in: "SourceGraphic", stdDeviation: "10", result: "blur" }, goo);
    svgEl("feColorMatrix", { in: "blur", mode: "matrix", values: "1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 22 -9", result: "goo" }, goo);
    svgEl("feComposite", { in: "SourceGraphic", in2: "goo", operator: "atop" }, goo);
  }

  /** Build a Liquid Glass card with Fresnel lens rim & animatable caustic specular sheen sweep. */
  function createLiquidGlassCard(containerEl, cfg) {
    const c = Object.assign({ warm: false, padding: "26px 30px", radius: 30, html: "" }, cfg || {});
    const card = el("div", {
      class: `mg-liquid-glass ${c.warm ? "mg-liquid-glass-warm" : ""}`,
      style: { padding: c.padding, borderRadius: `${c.radius}px`, boxSizing: "border-box" },
    }, containerEl);
    el("div", { class: "mg-liquid-lens-rim" }, card);
    const sheen = el("div", { class: "mg-liquid-sheen" }, card);
    const body = el("div", { style: { position: "relative", zIndex: "2" }, html: c.html }, card);
    return { card, sheen, body };
  }

  /** Animate a curved light-caustic specular sheen sweeping cleanly across any Liquid Glass surface. */
  function animateLiquidSheen(tl, sheenEl, startTime, duration) {
    tl.fromTo(sheenEl, { xPercent: -70, opacity: 0.9 }, { xPercent: 85, opacity: 0.15, duration: duration || 1.15, ease: "power2.inOut" }, startTime);
  }

  /** Build an iOS-style floating Liquid Glass Control Dock with a fluid sliding refractive lens thumb. */
  function createLiquidGlassDock(containerEl, labels) {
    const dock = el("div", { class: "mg-liquid-glass mg-liquid-dock" }, containerEl);
    el("div", { class: "mg-liquid-lens-rim" }, dock);
    const thumb = el("div", { class: "mg-liquid-dock-thumb" }, dock);
    const btns = (labels || ["Overview", "Telemetry", "Equations"]).map((lbl, i) =>
      el("div", { class: `mg-liquid-dock-btn ${i === 0 ? "active" : ""}`, text: lbl }, dock)
    );
    return { dock, thumb, btns };
  }

  /** Fluidly slide the refractive glass lens thumb to tab `index` with liquid squash-stretch inertia. */
  function moveLiquidDockThumb(tl, dockObj, index, startTime, duration) {
    const btn = dockObj.btns[index];
    if (!btn) return;
    const targetX = btn.offsetLeft - 8;
    const targetW = btn.offsetWidth;
    const dur = duration || 0.52;
    tl.to(dockObj.thumb, { x: targetX, width: targetW, duration: dur, ease: "expo.inOut" }, startTime);
    // Subtle liquid stretch mid-flight
    tl.to(dockObj.thumb, { scaleX: 1.12, scaleY: 0.93, duration: dur * 0.42, ease: "power2.out" }, startTime);
    tl.to(dockObj.thumb, { scaleX: 1.0, scaleY: 1.0, duration: dur * 0.58, ease: "back.out(1.7)" }, startTime + dur * 0.42);
    dockObj.btns.forEach((b, i) => {
      tl.to(b, { color: i === index ? "#ffffff" : "rgba(255,255,255,0.68)", duration: 0.22 }, startTime + dur * 0.35);
    });
  }

  /* ==========================================================================
   * 9. TRUE CONTINUOUS "ONE-TAKE" CARRY & MORPHING ENGINE (Inspired by onetake)
   *    Zero slideshow cuts: every beat physically grows out of the previous one!
   * ========================================================================== */

  /**
   * One-Take Parallax Camera Operator (`OM.camera` style):
   * Moves multi-depth `[data-depth]` layers (`0.35` lattice, `0.7` ambient orbs, `1.0` world, `1.2` fg)
   * around focal world coordinates `(x, y)` with smooth continuous zoom & optional organic hand drift.
   */
  function createOneTakeCamera(viewportOrSel, opts) {
    const root = typeof viewportOrSel === "string" ? document.querySelector(viewportOrSel) : viewportOrSel;
    const o = Object.assign({ viewportW: 1920, viewportH: 1080 }, opts || {});
    const layers = Array.from(root.querySelectorAll("[data-depth]")).map((node) => ({
      el: node,
      depth: parseFloat(node.getAttribute("data-depth") || "1"),
    }));
    const cam = { x: o.viewportW * 0.5, y: o.viewportH * 0.5, zoom: 1.0, rot: 0, t: 0, handAmp: 0 };

    function render() {
      const hx = cam.handAmp > 0 ? cam.handAmp * (3.0 * Math.sin(cam.t * 0.85) + 1.2 * Math.sin(cam.t * 1.9)) : 0;
      const hy = cam.handAmp > 0 ? cam.handAmp * (2.2 * Math.cos(cam.t * 0.72) + 1.0 * Math.sin(cam.t * 2.1)) : 0;
      const dx = cam.x - o.viewportW * 0.5;
      const dy = cam.y - o.viewportH * 0.5;
      for (let i = 0; i < layers.length; i++) {
        const L = layers[i];
        const effZoom = 1 + (cam.zoom - 1) * L.depth;
        const tx = (-dx * L.depth + hx * L.depth) * effZoom;
        const ty = (-dy * L.depth + hy * L.depth) * effZoom;
        L.el.style.transform = `translate3d(${tx.toFixed(2)}px, ${ty.toFixed(2)}px, 0px) scale(${effZoom.toFixed(5)}) rotate(${(cam.rot * L.depth).toFixed(3)}deg)`;
      }
    }

    /** Smoothly fly the One-Take camera to look at `(x, y)` with `zoom` (zero cut!). */
    function moveTo(tl, target, startTime, duration, ease) {
      const vars = { duration: duration || 0.95, ease: ease || "expo.inOut", onUpdate: render };
      ["x", "y", "zoom", "rot", "handAmp"].forEach((k) => {
        if (target[k] !== undefined) vars[k] = target[k];
      });
      tl.to(cam, vars, startTime);
    }

    /**
     * `zoomThrough` Carry: smoothly dive the continuous camera STRAIGHT INTO a target card/element
     * inside the current layout until that card fills the viewport and becomes the next scene!
     */
    function zoomThrough(tl, targetCenterX, targetCenterY, targetZoom, startTime, duration, ease) {
      moveTo(tl, { x: targetCenterX, y: targetCenterY, zoom: targetZoom }, startTime, duration || 1.05, ease || "expo.inOut");
    }

    render();
    return { cam, layers, render, moveTo, zoomThrough };
  }

  /**
   * `morphContainer` Carry (inspired by `OM.morphRect`):
   * One persistent hero container (e.g., a Liquid Glass pill/button) physically morphs its
   * position, width, height, and border-radius into the next full dashboard/chart container
   * while crossfading interior content — ZERO slideshow replacement and ZERO overlapping text!
   */
  function morphContainer(tl, containerOrSel, toBox, startTime, duration, opts) {
    const node = typeof containerOrSel === "string" ? document.querySelector(containerOrSel) : containerOrSel;
    const o = Object.assign({ ease: "power3.inOut" }, opts || {});
    const dur = duration || 0.85;
    if (node) node.style.boxSizing = "border-box";
    const vars = { duration: dur, ease: o.ease };
    if (toBox.left !== undefined) vars.left = toBox.left;
    if (toBox.top !== undefined) vars.top = toBox.top;
    if (toBox.width !== undefined) vars.width = toBox.width;
    if (toBox.height !== undefined) vars.height = toBox.height;
    if (toBox.borderRadius !== undefined) vars.borderRadius = toBox.borderRadius;
    tl.to(node, vars, startTime);

    if (o.fadeOutContent) {
      tl.to(o.fadeOutContent, { opacity: 0, scale: 0.94, duration: dur * 0.34, ease: "power2.in" }, startTime);
    }
    if (o.fadeInContent) {
      tl.set(o.fadeInContent, { opacity: 0, scale: 0.96, y: 12 }, 0);
      tl.to(o.fadeInContent, { opacity: 1, scale: 1, y: 0, duration: dur * 0.52, ease: "power3.out" }, startTime + dur * 0.46);
    }
  }

  /**
   * `irisStage` Carry (inspired by `OM.iris`):
   * Bloom an entire next stage seamlessly out of a specific focal point `(cxPct, cyPct)` on screen!
   */
  function irisStage(tl, layerOrSel, cxPct, cyPct, startTime, duration, ease) {
    const cx = cxPct !== undefined ? cxPct : 50;
    const cy = cyPct !== undefined ? cyPct : 50;
    tl.fromTo(
      layerOrSel,
      { clipPath: `circle(0% at ${cx}% ${cy}%)`, opacity: 1 },
      { clipPath: `circle(150% at ${cx}% ${cy}%)`, opacity: 1, duration: duration || 0.90, ease: ease || "expo.inOut" },
      startTime
    );
  }

  /* ==========================================================================
   * 10. MOGRAPH v2.1 STUDIO UPGRADES (Clean-Room Commercial-Safe Engineering):
   *     A. Logarithmic Scale-Dive Camera (1x -> 300x -> 1x) + Zoom-LOD + Adaptive Blur
   *     B. Single-Carrier Focus Halo & Transforming Photon Dot
   *     C. Physical Cause-and-Effect Collision & Concentric Ripple Triggers
   *     D. Material-Ordered Photo/Diagram Reveals (Thermal Cooling, Threshold, Interference)
   * ========================================================================== */

  /** Inject SVG adaptive velocity motion-blur & material-ordered reveal filter bank. */
  function injectMaterialFilters(rootEl) {
    if (document.getElementById("mg-material-svg-defs")) return;
    const svg = svgEl("svg", { id: "mg-material-svg-defs", width: "0", height: "0", style: "position:absolute;pointer-events:none;" }, rootEl || document.body);
    const defs = svgEl("defs", {}, svg);

    // 1. Adaptive directional velocity motion-blur filter (0,0 on reading holds; smears fast moves!)
    const vb = svgEl("filter", { id: "mg-vel-blur", x: "-10%", y: "-10%", width: "120%", height: "120%" }, defs);
    svgEl("feGaussianBlur", { id: "mg-vel-blur-node", in: "SourceGraphic", stdDeviation: "0,0" }, vb);

    // 2. Thermal / Infrared false-color cooling filter (indigo -> magenta -> amber -> white-hot)
    const th = svgEl("filter", { id: "mg-thermal-filter", "color-interpolation-filters": "sRGB" }, defs);
    svgEl("feColorMatrix", { type: "saturate", values: "0", result: "gray" }, th);
    const ct = svgEl("feComponentTransfer", { in: "gray", result: "heat" }, th);
    svgEl("feFuncR", { type: "table", tableValues: "0.04 0.38 0.92 1.00 1.00" }, ct);
    svgEl("feFuncG", { type: "table", tableValues: "0.04 0.08 0.36 0.82 0.98" }, ct);
    svgEl("feFuncB", { type: "table", tableValues: "0.22 0.56 0.14 0.12 0.85" }, ct);
  }

  /**
   * Smooth cubic/sine easing resolver for stateless deterministic log-scale camera segments.
   * NOTE: Because zoom is ALREADY logarithmic (`Math.exp`), using gentle cubic/sine easing
   * prevents double-exponential violent snaps while delivering silky cinema acceleration!
   */
  function evalEase(name, t) {
    const u = Math.max(0, Math.min(1, t));
    switch (name) {
      case "linear":
      case "none":
        return u;
      case "sine.inOut":
        return 0.5 * (1 - Math.cos(Math.PI * u));
      case "power3.inOut":
        return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
      case "power2.out":
        return 1 - (1 - u) * (1 - u);
      case "power2.in":
        return u * u;
      case "power2.inOut":
      default:
        return u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
    }
  }

  /**
   * Exact Screen-Space Hyperbolic Zoom-Pan Interpolator (v2.2 Engine Fix):
   * Solves the classic linear-x + exponential-zoom off-screen flyaway bug!
   *  - Zooming IN (z1 > z0): target `(x1, y1)` travels in a 100% straight, monotonic screen-space
   *    line straight into screen center `(sx1, sy1)` — NEVER whips off-screen!
   *  - Zooming OUT (z1 < z0): origin `(x0, y0)` shrinks along the exact reverse straight screen-space
   *    line back into its exact resting pixel on the macro map!
   *  - Pure Pan (z1 === z0): exact smooth linear camera pan.
   */
  function evalHyperbolicZoomPan(seg, rawProgress) {
    const u = evalEase(seg.ease || "power2.inOut", rawProgress);
    const logZ0 = Math.log(Math.max(1e-4, seg.z0));
    const logZ1 = Math.log(Math.max(1e-4, seg.z1));
    const logZ = logZ0 + (logZ1 - logZ0) * u;
    const zoom = Math.exp(logZ);

    const screenX = seg.sx0 + (seg.sx1 - seg.sx0) * u;
    const screenY = seg.sy0 + (seg.sy1 - seg.sy0) * u;

    let x, y;
    const dz = Math.abs(logZ1 - logZ0);
    if (dz < 1e-4) {
      // Pure pan at constant zoom
      x = seg.x0 + (seg.x1 - seg.x0) * u;
      y = seg.y0 + (seg.y1 - seg.y0) * u;
    } else if (seg.z1 > seg.z0) {
      // Zooming IN: keep target (x1, y1) gliding linearly in screen space toward (screenX, screenY)
      const factor = (1 - u) * (seg.z0 / zoom);
      x = seg.x1 - (seg.x1 - seg.x0) * factor;
      y = seg.y1 - (seg.y1 - seg.y0) * factor;
    } else {
      // Zooming OUT: keep origin (x0, y0) shrinking linearly in screen space back to its macro pixel
      const factor = u * (seg.z1 / zoom);
      x = seg.x0 + (seg.x1 - seg.x0) * factor;
      y = seg.y0 + (seg.y1 - seg.y0) * factor;
    }

    // Optional ultra-subtle peak-velocity blur bell (0 at u=0 and u=1; defaults to 0 for crisp optical look!)
    const blurPeak = seg.blurPeak || 0;
    const blur = blurPeak > 0.05 ? blurPeak * Math.sin(Math.PI * u) * Math.sin(Math.PI * u) : 0;

    return { x, y, logZoom: logZ, zoom, screenX, screenY, velBlur: blur };
  }

  /**
   * A. Stateless Deterministic Logarithmic Scale-Dive Camera v2.2 (1x -> 300x -> 1x):
   *    - 100% deterministic under random-access `tl.seek(t)` across parallel HyperFrames workers!
   *    - Hyperbolic screen-space lock: target NEVER flies off-screen mid-dive or mid-pullback!
   *    - Smoothstep Zoom-LOD crossfading (`data-zoom-min`, `data-zoom-max`, or explicit `data-zoom-in-start/end`,
   *      `data-zoom-out-start/end`) with zero overlapping text artifacts!
   *    - Crisp optics by default (`blurPeak: 0`, opt-in subtle blur only when needed).
   */
  function createLogScaleCamera(worldElOrSel, opts) {
    const worldEl = typeof worldElOrSel === "string" ? document.querySelector(worldElOrSel) : worldElOrSel;
    const o = Object.assign({ viewportW: 1920, viewportH: 1080, enableVelocityBlur: false }, opts || {});
    if (o.enableVelocityBlur) injectMaterialFilters(document.body);
    const blurNode = document.getElementById("mg-vel-blur-node");

    // Ensure worldEl always uses exact top-left origin so screen-pinning math is pixel-exact
    if (worldEl) {
      worldEl.style.transformOrigin = "0 0";
      worldEl.style.left = "0px";
      worldEl.style.top = "0px";
    }

    function smoothstep(edge0, edge1, x) {
      if (edge1 <= edge0) return x >= edge1 ? 1 : 0;
      const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
      return t * t * (3 - 2 * t);
    }

    // Cache LOD elements supporting both explicit logarithmic ramp ranges & legacy min/max attributes
    const lodNodes = worldEl
      ? Array.from(worldEl.querySelectorAll("[data-zoom-min],[data-zoom-max],[data-zoom-in-start],[data-zoom-out-start]")).map((node) => {
          const zMin = parseFloat(node.getAttribute("data-zoom-min") || "0");
          const zMax = parseFloat(node.getAttribute("data-zoom-max") || "1e9");
          const fadeSpan = parseFloat(node.getAttribute("data-zoom-fade") || "0.35");
          const inStart = node.hasAttribute("data-zoom-in-start") ? parseFloat(node.getAttribute("data-zoom-in-start")) : zMin > 0 ? zMin * (1 - fadeSpan) : 0;
          const inEnd = node.hasAttribute("data-zoom-in-end") ? parseFloat(node.getAttribute("data-zoom-in-end")) : zMin;
          const outStart = node.hasAttribute("data-zoom-out-start") ? parseFloat(node.getAttribute("data-zoom-out-start")) : zMax;
          const outEnd = node.hasAttribute("data-zoom-out-end") ? parseFloat(node.getAttribute("data-zoom-out-end")) : zMax < 1e8 ? zMax * (1 + fadeSpan) : 1e9;
          return { el: node, inStart, inEnd, outStart, outEnd };
        })
      : [];

    const state = { x: o.viewportW * 0.5, y: o.viewportH * 0.5, logZoom: 0, zoom: 1.0, screenX: o.viewportW * 0.5, screenY: o.viewportH * 0.5, velBlur: 0 };
    const keyframes = []; // Ordered list of { t0, t1, x0, y0, z0, sx0, sy0, x1, y1, z1, sx1, sy1, ease, blurPeak }
    let anchor = { x: o.viewportW * 0.5, y: o.viewportH * 0.5, z: 1.0, sx: o.viewportW * 0.5, sy: o.viewportH * 0.5 };
    let boundTimeline = null;

    function updateLOD(zoom) {
      const lz = Math.log(Math.max(1e-4, zoom));
      for (let i = 0; i < lodNodes.length; i++) {
        const L = lodNodes[i];
        let op = 1.0;
        if (L.inEnd > 0) {
          const lo = Math.log(Math.max(1e-4, L.inStart));
          const hi = Math.log(Math.max(1e-4, L.inEnd));
          op = Math.min(op, smoothstep(lo, hi, lz));
        }
        if (L.outStart < 1e8) {
          const lo = Math.log(Math.max(1e-4, L.outStart));
          const hi = Math.log(Math.max(1e-4, L.outEnd));
          op = Math.min(op, 1 - smoothstep(lo, hi, lz));
        }
        L.el.style.opacity = op.toFixed(4);
        L.el.style.visibility = op < 0.005 ? "hidden" : "visible";
      }
    }

    function applyState(s) {
      state.x = s.x;
      state.y = s.y;
      state.logZoom = s.logZoom;
      state.zoom = s.zoom;
      state.screenX = s.screenX;
      state.screenY = s.screenY;
      state.velBlur = s.velBlur;

      if (!worldEl) return;
      const tx = s.screenX - s.x * s.zoom;
      const ty = s.screenY - s.y * s.zoom;
      worldEl.style.transform = `translate3d(${tx.toFixed(3)}px, ${ty.toFixed(3)}px, 0px) scale(${s.zoom.toFixed(6)})`;
      updateLOD(s.zoom);

      if (o.enableVelocityBlur && blurNode) {
        if (s.velBlur > 0.15) {
          blurNode.setAttribute("stdDeviation", `${s.velBlur.toFixed(2)},${s.velBlur.toFixed(2)}`);
          worldEl.style.filter = "url(#mg-vel-blur)";
        } else {
          blurNode.setAttribute("stdDeviation", "0,0");
          worldEl.style.filter = "none";
        }
      } else {
        worldEl.style.filter = "none";
      }
    }

    /** Stateless deterministic camera evaluation at ANY timestamp `t` (safe for parallel random-seek!). */
    function evaluateAt(t) {
      if (keyframes.length === 0) {
        applyState({ x: anchor.x, y: anchor.y, logZoom: Math.log(anchor.z), zoom: anchor.z, screenX: anchor.sx, screenY: anchor.sy, velBlur: 0 });
        return state;
      }
      // Find active or most-recent completed segment
      let active = null;
      let lastCompleted = null;
      for (let i = 0; i < keyframes.length; i++) {
        const seg = keyframes[i];
        if (t >= seg.t0 && t <= seg.t1) {
          active = seg;
          break;
        }
        if (t > seg.t1) lastCompleted = seg;
      }
      if (active) {
        const rawU = active.t1 > active.t0 ? (t - active.t0) / (active.t1 - active.t0) : 1;
        applyState(evalHyperbolicZoomPan(active, rawU));
      } else if (lastCompleted) {
        applyState(evalHyperbolicZoomPan(lastCompleted, 1));
      } else {
        applyState(evalHyperbolicZoomPan(keyframes[0], 0));
      }
      return state;
    }

    function ensureBound(tl) {
      if (!tl || boundTimeline === tl) return;
      boundTimeline = tl;
      const prevUpdate = tl.eventCallback("onUpdate");
      tl.eventCallback("onUpdate", function () {
        evaluateAt(tl.time());
        if (typeof prevUpdate === "function") prevUpdate.apply(this, arguments);
      });
    }

    /** Set initial world anchor `(x, y, zoom)` at time `atTime` (typically `t = 0`). */
    function setAt(tl, x, y, zoom, atTime, screenX, screenY) {
      ensureBound(tl);
      const z = Math.max(0.01, zoom || 1);
      const sx = screenX !== undefined ? screenX : o.viewportW * 0.5;
      const sy = screenY !== undefined ? screenY : o.viewportH * 0.5;
      anchor = { x, y, z, sx, sy };
      const t = atTime || 0;
      if (keyframes.length === 0) {
        keyframes.push({ t0: t, t1: t, x0: x, y0: y, z0: z, sx0: sx, sy0: sy, x1: x, y1: y, z1: z, sx1: sx, sy1: sy, ease: "linear", blurPeak: 0 });
      }
      evaluateAt(t);
    }

    /**
     * Smooth Hyperbolic Logarithmic Scale-Dive (e.g. 1x -> 16x -> 1x):
     * Uses exact screen-space pinning so the target glides straight to center without ever
     * whipping off-screen, and uses gentle `power2.inOut` easing over log-zoom so motion is silky!
     */
    function logDiveTo(tl, x, y, targetZoom, startTime, duration, diveOpts) {
      ensureBound(tl);
      const d = Object.assign({ ease: "power2.inOut", blurPeak: 0 }, diveOpts || {});
      const dur = Math.max(0.01, duration || 1.65);
      const z1 = Math.max(0.01, targetZoom);
      const prev = keyframes.length > 0 ? keyframes[keyframes.length - 1] : null;
      const x0 = prev ? prev.x1 : anchor.x;
      const y0 = prev ? prev.y1 : anchor.y;
      const z0 = prev ? prev.z1 : anchor.z;
      const sx0 = prev ? prev.sx1 : anchor.sx;
      const sy0 = prev ? prev.sy1 : anchor.sy;
      const sx1 = d.screenX !== undefined ? d.screenX : sx0;
      const sy1 = d.screenY !== undefined ? d.screenY : sy0;

      keyframes.push({
        t0: startTime,
        t1: startTime + dur,
        x0, y0, z0, sx0, sy0,
        x1: x, y1: y, z1, sx1, sy1,
        ease: d.ease,
        blurPeak: o.enableVelocityBlur ? d.blurPeak : 0,
      });

      // Keep timeline duration extended to cover this segment even if no other tweens follow
      tl.to({}, { duration: dur }, startTime);
    }

    evaluateAt(0);
    return { state, keyframes, evaluateAt, render: () => evaluateAt(boundTimeline ? boundTimeline.time() : 0), setAt, logDiveTo };
  }

  /** B1. Single-Carrier Luminous Focus Halo that hugs and leads every active element on screen. */
  function createCarrierHalo(containerEl, cfg) {
    const c = Object.assign({ left: 100, top: 100, width: 320, height: 140, radius: 28 }, cfg || {});
    const node = el("div", {
      class: "mg-carrier-halo",
      style: { left: `${c.left}px`, top: `${c.top}px`, width: `${c.width}px`, height: `${c.height}px`, borderRadius: `${c.radius}px`, boxSizing: "border-box" },
    }, containerEl);
    return node;
  }

  function moveCarrierHalo(tl, haloEl, box, startTime, duration, ease) {
    const vars = { duration: duration || 0.78, ease: ease || "power3.inOut" };
    if (box.left !== undefined) vars.left = box.left;
    if (box.top !== undefined) vars.top = box.top;
    if (box.width !== undefined) vars.width = box.width;
    if (box.height !== undefined) vars.height = box.height;
    if (box.radius !== undefined) vars.borderRadius = box.radius;
    if (box.opacity !== undefined) vars.opacity = box.opacity;
    tl.to(haloEl, vars, startTime);
  }

  /** B2. Single-Carrier Glowing Photon Dot that travels & triggers beats physically. */
  function createCarrierDot(containerEl, x, y) {
    const dot = el("div", { class: "mg-carrier-dot" }, containerEl);
    if (typeof gsap !== "undefined") gsap.set(dot, { x: x || 0, y: y || 0 });
    return dot;
  }

  function moveCarrierDot(tl, dotEl, x, y, startTime, duration, opts) {
    const o = Object.assign({ ease: "power3.inOut", scale: 1.0 }, opts || {});
    tl.to(dotEl, { x, y, scale: o.scale, duration: duration || 0.65, ease: o.ease }, startTime);
  }

  /** C. Physical Cause-and-Effect Collision: Actor strikes target -> elastic recoil + expanding energy ripple! */
  function spawnImpactRipple(tl, containerEl, x, y, atTime, opts) {
    const o = Object.assign({ color: "#00E5FF", maxScale: 3.4, duration: 0.75 }, opts || {});
    const ring = el("div", { class: "mg-impact-ripple", style: { borderColor: o.color, opacity: "0" } }, containerEl);
    tl.set(ring, { x, y, scale: 0.15, opacity: 0 }, 0);
    tl.fromTo(
      ring,
      { x, y, scale: 0.15, opacity: 0.95 },
      { x, y, scale: o.maxScale, opacity: 0, duration: o.duration, ease: "power2.out", immediateRender: false },
      atTime
    );
    return ring;
  }

  function triggerCollisionBeat(tl, actorEl, targetEl, containerEl, cfg) {
    const c = Object.assign({ hitX: 960, hitY: 540, startTime: 0, travelDur: 0.45, recoilX: 16, recoilY: 0, rippleColor: "#00E5FF" }, cfg || {});
    const hitT = c.startTime + c.travelDur;
    // Actor accelerates smoothly into collision point
    tl.to(actorEl, { x: c.hitX, y: c.hitY, scale: 1.32, duration: c.travelDur, ease: "power3.in" }, c.startTime);
    tl.to(actorEl, { scale: 0.85, duration: 0.18, ease: "power2.out" }, hitT);
    // Target recoils physically with crisp spring recovery (absolute x/y only — never clobbers target's base CSS scale!)
    tl.to(targetEl, { x: c.recoilX, y: c.recoilY, duration: 0.10, ease: "power2.out" }, hitT);
    tl.to(targetEl, { x: 0, y: 0, duration: 0.48, ease: "elastic.out(1, 0.50)" }, hitT + 0.10);
    // Expanding physical shockwave ripple at contact point
    spawnImpactRipple(tl, containerEl, c.hitX, c.hitY, hitT, { color: c.rippleColor, maxScale: 3.0, duration: 0.72 });
    return hitT;
  }

  /**
   * D1. Material-Ordered Thermal Cooling Reveal (v2.2 Engine Fix — zero pre-reveal artifacts):
   *     Image starts cleanly hidden until `startTime`, blooms as a glowing infrared false-color heat field,
   *     then cools smoothly into crisp archival clarity!
   */
  function animateThermalReveal(tl, containerEl, imgSrc, startTime, duration, opts) {
    injectMaterialFilters(document.body);
    const o = Object.assign({ radius: 18 }, opts || {});
    const dur = duration || 1.5;
    containerEl.style.position = containerEl.style.position || "relative";
    containerEl.style.overflow = "hidden";
    containerEl.style.borderRadius = `${o.radius}px`;

    const realImg = el("img", { src: imgSrc, style: { width: "100%", height: "100%", objectFit: "cover", display: "block", opacity: "0" } }, containerEl);
    const heatImg = el("img", {
      src: imgSrc,
      style: { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover", filter: "url(#mg-thermal-filter) blur(6px) brightness(1.18)", opacity: "0" },
    }, containerEl);

    // Strictly invisible prior to startTime (random-seek safe!)
    tl.set([realImg, heatImg], { opacity: 0 }, 0);
    // Phase 1: Thermal heat signature blooms in via luminance/blur sharpen
    tl.fromTo(
      heatImg,
      { opacity: 0, scale: 1.05, filter: "url(#mg-thermal-filter) blur(10px) brightness(1.25)" },
      { opacity: 1, scale: 1.015, filter: "url(#mg-thermal-filter) blur(1.5px) brightness(1.10)", duration: dur * 0.42, ease: "power2.out", immediateRender: false },
      startTime
    );
    // Phase 2: Heat cools smoothly into crisp true-tone archival photograph
    tl.fromTo(
      realImg,
      { opacity: 0, scale: 1.015 },
      { opacity: 1, scale: 1.0, duration: dur * 0.56, ease: "power2.inOut", immediateRender: false },
      startTime + dur * 0.36
    );
    tl.to(heatImg, { opacity: 0, scale: 1.0, duration: dur * 0.52, ease: "power2.inOut" }, startTime + dur * 0.42);
    return { realImg, heatImg };
  }

  /**
   * D2. Dual-Layer Optical Interference Register Reveal (v2.2 Engine Fix — ZERO pre-reveal ghosting!):
   *     Starts strictly hidden (`opacity: 0`) before `startTime`, then slides two tight optical passes
   *     (default `14px` max — never muddy multi-line overlap!) cleanly into 0px razor-sharp optical lock!
   */
  function animateInterferenceRegister(tl, containerEl, startTime, duration, offsetPx) {
    const dur = duration || 0.72;
    const off = Math.min(22, offsetPx || 14);
    const clone = containerEl.cloneNode(true);
    clone.removeAttribute("id");
    clone.style.position = "absolute";
    clone.style.inset = "0";
    clone.style.pointerEvents = "none";
    clone.style.mixBlendMode = "screen";
    clone.style.filter = "hue-rotate(155deg)";
    clone.style.opacity = "0";
    clone.style.visibility = "hidden";
    containerEl.parentNode.appendChild(clone);

    // Strictly hidden before `startTime` so nothing sits doubled/overlapping during camera arrival!
    tl.set(containerEl, { opacity: 0, x: -off }, 0);
    tl.set(clone, { opacity: 0, x: off, visibility: "hidden" }, 0);

    tl.fromTo(
      containerEl,
      { x: -off, opacity: 0 },
      { x: 0, opacity: 1, duration: dur, ease: "power3.out", immediateRender: false },
      startTime
    );
    tl.fromTo(
      clone,
      { x: off, opacity: 0.62, visibility: "visible" },
      { x: 0, opacity: 0, visibility: "hidden", duration: dur * 0.78, ease: "power3.out", immediateRender: false },
      startTime
    );
    return clone;
  }

  global.OnurononMoGraph = {
    version: "2.2.0",
    ICONS,
    ELEMENT_STYLES,
    formatNumber,
    animateKineticText,
    animateOdometer,
    createBrushStat,
    animateBrushStat,
    createLineAreaChart,
    animateLineAreaChart,
    createDepthBarChart,
    animateDepthBarChart,
    createFlowPipeline,
    animateFlowPipeline,
    createCalloutAnnotation,
    animateCallout,
    createComparisonArc,
    animateComparisonArc,
    createTimelineGrid,
    animateTimelineGrid,
    createIconBreakdown,
    animateIconBreakdown,
    createSplitPanels,
    animateSplitPanels,
    createUIWindow,
    createAnimatedCursor,
    animateCursorMove,
    animateTyping,
    animateUIToggle,
    animateUIScroll,
    popToast,
    createInfiniteWorld,
    transitionScene,
    enterElement,
    exitElement,
    choreographStage,
    // v2.0 Liquid Glass + One-Take Carry APIs
    injectLiquidGlassFilters,
    createLiquidGlassCard,
    animateLiquidSheen,
    createLiquidGlassDock,
    moveLiquidDockThumb,
    createOneTakeCamera,
    morphContainer,
    irisStage,
    // v2.1–2.2 Breakdown-Engineered Upgrades (Stateless Hyperbolic Zoom-Pan + Clean Material Reveals)
    injectMaterialFilters,
    evalHyperbolicZoomPan,
    createLogScaleCamera,
    createCarrierHalo,
    moveCarrierHalo,
    createCarrierDot,
    moveCarrierDot,
    spawnImpactRipple,
    triggerCollisionBeat,
    animateThermalReveal,
    animateInterferenceRegister,
  };
})(typeof window !== "undefined" ? window : globalThis);
