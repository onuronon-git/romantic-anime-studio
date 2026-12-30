/**
 * ============================================================================
 * Onuronon Bilingual Typography & Kinetic Caption Engine v1.0 (English + বাংলা)
 * ============================================================================
 * Commercial-safe, offline-font, HarfBuzz-accurate kinetic typography &
 * word-synced caption engine for HyperFrames / Remotion HTML compositions.
 *
 * Key Bengali Safety Rules Enforced Automatically:
 *  - Auto-detects Bengali Unicode (`[\u0980-\u09FF]`) and applies `.ot-bn`.
 *  - NEVER splits Bengali into individual characters (preserves যুক্তাক্ষর).
 *  - NEVER adds letter-spacing to Bengali (preserves মাত্রা top-bar continuity).
 *  - Supports automatic Bengali digit formatting (`toBengaliDigits`).
 */
(function (global) {
  "use strict";

  const BN_REGEX = /[\u0980-\u09FF]/;
  const BN_DIGITS = ["০", "১", "২", "৩", "৪", "৫", "৬", "৭", "৮", "৯"];

  function isBengali(text) {
    return BN_REGEX.test(String(text || ""));
  }

  function toBengaliDigits(val) {
    return String(val).replace(/[0-9]/g, (d) => BN_DIGITS[parseInt(d, 10)]);
  }

  function applyScriptClass(el, text) {
    if (!el) return false;
    const bn = isBengali(text);
    if (bn) el.classList.add("ot-bn");
    return bn;
  }

  /**
   * Tokenize a full phrase with single-word OR multi-word inline emphasis markers:
   *   `*gold phrase*`  -> Gold accent (`ot-accent-gold`)
   *   `~cyan phrase~`  -> Cyan accent (`ot-accent-cyan`)
   *   `!coral phrase!` -> Coral accent (`ot-accent-coral`)
   * Handles trailing punctuation cleanly (e.g., `~Radioactivity~?` -> `Radioactivity?` in cyan).
   */
  function tokenizePhrase(text) {
    const out = [];
    const re = /(\*[^*]+\*[^\s]*|~[^~]+~[^\s]*|![^!]+![^\s]*)/g;
    const str = String(text || "").trim();
    let last = 0;
    let m;
    while ((m = re.exec(str)) !== null) {
      if (m.index > last) {
        str.slice(last, m.index).trim().split(/\s+/).filter(Boolean).forEach((w) => out.push({ text: w, cls: "" }));
      }
      const raw = m[0];
      const marker = raw[0];
      const closeIdx = raw.indexOf(marker, 1);
      const inner = raw.slice(1, closeIdx);
      const suffix = raw.slice(closeIdx + 1);
      const cls = marker === "*" ? "ot-accent-gold" : marker === "~" ? "ot-accent-cyan" : "ot-accent-coral";
      const words = inner.trim().split(/\s+/).filter(Boolean);
      words.forEach((w, idx) => {
        out.push({ text: idx === words.length - 1 ? w + suffix : w, cls });
      });
      last = m.index + raw.length;
    }
    if (last < str.length) {
      str.slice(last).trim().split(/\s+/).filter(Boolean).forEach((w) => out.push({ text: w, cls: "" }));
    }
    return out;
  }

  /* ==========================================================================
   * 1. MASKED BASELINE REVEAL (`mask-up` — 100% safe for English & Bengali!)
   * ========================================================================== */
  function animateMaskReveal(tl, elOrSel, text, startTime, opts) {
    const el = typeof elOrSel === "string" ? document.querySelector(elOrSel) : elOrSel;
    if (!el) return [];
    const o = Object.assign({ duration: 0.52, stagger: 0.055, ease: "power3.out" }, opts || {});
    applyScriptClass(el, text);
    el.innerHTML = "";

    const inners = [];
    tokenizePhrase(text).forEach((tok) => {
      const mask = document.createElement("span");
      mask.className = "ot-word-mask";
      const inner = document.createElement("span");
      inner.className = `ot-word-inner ${tok.cls}`.trim();
      inner.textContent = tok.text;
      mask.appendChild(inner);
      el.appendChild(mask);
      inners.push(inner);
    });

    tl.set(inners, { yPercent: 122, opacity: 0 }, 0);
    tl.to(
      inners,
      { yPercent: 0, opacity: 1, duration: o.duration, stagger: o.stagger, ease: o.ease },
      startTime
    );
    return inners;
  }

  /* ==========================================================================
   * 2. CINEMATIC TRACKING BLOOM (Auto-safe: scale+bloom for Bengali so মাত্রা never breaks!)
   * ========================================================================== */
  function animateTrackingBloom(tl, elOrSel, text, startTime, opts) {
    const el = typeof elOrSel === "string" ? document.querySelector(elOrSel) : elOrSel;
    if (!el) return;
    const o = Object.assign({ duration: 0.90, fromTracking: "0.24em", toTracking: "0.06em" }, opts || {});
    const bn = applyScriptClass(el, text);
    el.textContent = text;

    if (bn) {
      // Never stretch letter-spacing on Bengali — use silky optical scale + focus bloom instead!
      tl.set(el, { opacity: 0, scale: 0.93, filter: "blur(6px)" }, 0);
      tl.to(el, { opacity: 1, scale: 1.0, filter: "blur(0px)", duration: o.duration, ease: "power3.out" }, startTime);
    } else {
      tl.set(el, { opacity: 0, letterSpacing: o.fromTracking, scale: 0.97 }, 0);
      tl.to(el, { opacity: 1, letterSpacing: o.toTracking, scale: 1.0, duration: o.duration, ease: "power3.out" }, startTime);
    }
  }

  /* ==========================================================================
   * 3. HIGHLIGHTER MARKER SWIPE (Wipes gold/cyan/coral brush behind key phrase)
   * ========================================================================== */
  function wrapMarkerPhrase(phrase, colorName) {
    const cls = colorName === "cyan" ? "ot-marker-cyan" : colorName === "coral" ? "ot-marker-coral" : "ot-marker-gold";
    return `<span class="ot-marker-wrap"><span class="ot-marker-bg ${cls}"></span>${phrase}</span>`;
  }

  function animateMarkerSwipe(tl, containerOrSel, startTime, opts) {
    const root = typeof containerOrSel === "string" ? document.querySelector(containerOrSel) : containerOrSel;
    if (!root) return;
    const o = Object.assign({ duration: 0.65, stagger: 0.14, ease: "power3.inOut" }, opts || {});
    const bars = root.classList.contains("ot-marker-bg")
      ? [root]
      : Array.from(root.querySelectorAll(".ot-marker-bg"));
    if (!bars.length) return;
    tl.set(bars, { scaleX: 0 }, 0);
    tl.to(bars, { scaleX: 1, duration: o.duration, stagger: o.stagger, ease: o.ease }, startTime);
  }

  /* ==========================================================================
   * 4. HIGH-RETENTION KINETIC WORD POP (Spring overshoot — Hooks & Shorts)
   * ========================================================================== */
  function animateWordPop(tl, elOrSel, text, startTime, opts) {
    const el = typeof elOrSel === "string" ? document.querySelector(elOrSel) : elOrSel;
    if (!el) return [];
    const o = Object.assign({ duration: 0.42, stagger: 0.08 }, opts || {});
    applyScriptClass(el, text);
    el.innerHTML = "";
    const spans = [];
    tokenizePhrase(text).forEach((tok) => {
      const sp = document.createElement("span");
      sp.className = `ot-cap-word ${tok.cls}`.trim();
      sp.textContent = tok.text;
      el.appendChild(sp);
      spans.push(sp);
    });
    tl.set(spans, { scale: 0.55, opacity: 0, y: 18 }, 0);
    tl.to(spans, { scale: 1.0, opacity: 1, y: 0, duration: o.duration, stagger: o.stagger, ease: "back.out(1.7)" }, startTime);
    return spans;
  }

  /* ==========================================================================
   * 5. BILINGUAL TABULAR ODOMETER STAT (Supports English `1.750″` & Bengali `১.৭৫০″`!)
   * ========================================================================== */
  function animateOdometerStat(tl, elOrSel, fromVal, toVal, startTime, opts) {
    const el = typeof elOrSel === "string" ? document.querySelector(elOrSel) : elOrSel;
    if (!el) return;
    const o = Object.assign({ duration: 1.15, decimals: 3, prefix: "", suffix: "", bengaliDigits: false, ease: "power2.out" }, opts || {});
    if (o.bengaliDigits) el.classList.add("ot-bn");
    else el.classList.add("ot-mono");

    const proxy = { v: fromVal };
    function render() {
      let s = `${o.prefix}${proxy.v.toFixed(o.decimals)}${o.suffix}`;
      if (o.bengaliDigits) s = toBengaliDigits(s);
      el.textContent = s;
    }
    render();
    tl.to(proxy, { v: toVal, duration: o.duration, ease: o.ease, onUpdate: render }, startTime);
  }

  /* ==========================================================================
   * 6. EDITORIAL QUOTE BLOCK (Playfair Display Italic EN / Noto Serif Bengali BN)
   * ========================================================================== */
  function animateEditorialQuote(tl, containerOrSel, cfg) {
    const box = typeof containerOrSel === "string" ? document.querySelector(containerOrSel) : containerOrSel;
    if (!box) return;
    const c = Object.assign({
      quoteHtml: "",
      author: "",
      startTime: 0,
      markerAt: null,
      fontSize: 34,
      italic: true,
    }, cfg || {});

    const bn = isBengali(c.quoteHtml + " " + c.author);
    box.className = `ot-quote-card ${bn ? "ot-bn" : ""}`.trim();
    box.innerHTML =
      `<div class="ot-quote-bar"></div>` +
      `<div class="ot-serif ${bn ? "ot-bn" : ""}" style="font-size:${c.fontSize}px;font-style:${!bn && c.italic ? "italic" : "normal"};">${c.quoteHtml}</div>` +
      (c.author ? `<div class="ot-kicker ${bn ? "ot-bn" : ""}" style="font-size:${bn ? 20 : 15}px;margin-top:16px;color:#9bb4ce;">— ${c.author}</div>` : "");

    const bar = box.querySelector(".ot-quote-bar");
    tl.set(box, { opacity: 0, y: 22 }, 0);
    tl.set(bar, { scaleY: 0 }, 0);
    tl.to(box, { opacity: 1, y: 0, duration: 0.62, ease: "power3.out" }, c.startTime);
    tl.to(bar, { scaleY: 1, duration: 0.55, ease: "power2.out" }, c.startTime + 0.14);
    if (c.markerAt !== null) {
      animateMarkerSwipe(tl, box, c.markerAt, { duration: 0.68 });
    }
  }

  /* ==========================================================================
   * 7. WORD-SYNCED BROADCAST CAPTION ENGINE (`doc-pill` | `kinetic-pop` | `editorial-bar`)
   *    Chunks `words` (`[{word, start, end}]`) cleanly & lights up each spoken word!
   * ========================================================================== */
  function chunkWordCues(words, maxWords, pauseBreakSec) {
    const chunks = [];
    let cur = [];
    for (let i = 0; i < words.length; i++) {
      const w = words[i];
      const prev = cur.length ? cur[cur.length - 1] : null;
      const gap = prev ? (w.start - prev.end) : 0;
      const prevEndsSentence = prev && /[.!?।,;:—]$/.test(String(prev.word).trim());

      if (cur.length >= maxWords || (cur.length >= 2 && (gap > pauseBreakSec || prevEndsSentence))) {
        chunks.push(cur);
        cur = [];
      }
      cur.push(w);
    }
    if (cur.length) chunks.push(cur);
    return chunks;
  }

  function renderCaptionTrack(tl, mountOrSel, words, opts) {
    const mount = typeof mountOrSel === "string" ? document.querySelector(mountOrSel) : mountOrSel;
    if (!mount || !words || !words.length) return [];
    const o = Object.assign({
      style: "doc-pill",       // "doc-pill" | "kinetic-pop" | "editorial-bar"
      maxWords: null,          // auto: 6 for doc-pill/editorial-bar, 3 for kinetic-pop
      pauseBreakSec: 0.45,
      activeColor: "#F4B942",
      inactiveColor: null,
      vertical916: false,
      timeOffset: 0,
    }, opts || {});

    const maxW = o.maxWords || (o.style === "kinetic-pop" ? 3 : 6);
    const inactiveCol = o.inactiveColor || (o.style === "kinetic-pop" ? "#ffffff" : "rgba(240,247,255,0.74)");
    mount.classList.add("ot-caption-layer");
    if (o.vertical916) mount.classList.add("ot-caption-vertical");

    const chunks = chunkWordCues(words, maxW, o.pauseBreakSec);
    const created = [];

    chunks.forEach((chunk, idx) => {
      const textAll = chunk.map((w) => w.word).join(" ");
      const bn = isBengali(textAll);
      const tStart = Math.max(0, chunk[0].start + o.timeOffset);
      const nextChunkStart = idx + 1 < chunks.length ? (chunks[idx + 1][0].start + o.timeOffset) : null;
      const rawEnd = chunk[chunk.length - 1].end + o.timeOffset + 0.16;
      const tEnd = nextChunkStart !== null ? Math.min(rawEnd, Math.max(tStart + 0.25, nextChunkStart - 0.04)) : rawEnd;

      const lineEl = document.createElement("div");
      lineEl.className = `ot-cap-line ot-cap-${o.style} ${bn ? "ot-bn" : ""}`.trim();

      const wordEls = chunk.map((w) => {
        const sp = document.createElement("span");
        sp.className = "ot-cap-word";
        sp.textContent = w.word;
        lineEl.appendChild(sp);
        return { el: sp, t0: Math.max(0, w.start + o.timeOffset), t1: Math.max(0, w.end + o.timeOffset) };
      });

      mount.appendChild(lineEl);
      created.push(lineEl);

      // Strictly hidden before chunk starts (random-seek safe across parallel HyperFrames workers!)
      tl.set(lineEl, { opacity: 0, y: o.style === "kinetic-pop" ? 18 : 10, scale: o.style === "kinetic-pop" ? 0.90 : 0.98 }, 0);
      tl.to(lineEl, { opacity: 1, y: 0, scale: 1.0, duration: 0.18, ease: o.style === "kinetic-pop" ? "back.out(1.7)" : "power2.out" }, tStart);
      tl.to(lineEl, { opacity: 0, y: -6, duration: 0.14, ease: "power2.in" }, Math.max(tStart + 0.18, tEnd - 0.14));

      // Word-by-word active spoken highlight sweep!
      wordEls.forEach((wObj) => {
        const popScale = o.style === "kinetic-pop" ? 1.11 : 1.045;
        tl.set(wObj.el, { color: inactiveCol, scale: 1.0 }, 0);
        tl.to(wObj.el, { color: o.activeColor, scale: popScale, duration: 0.09, ease: "power2.out" }, wObj.t0);
        tl.to(wObj.el, { color: "#f4f8fc", scale: 1.0, duration: 0.14, ease: "power2.out" }, Math.max(wObj.t0 + 0.10, wObj.t1));
      });
    });

    return created;
  }

  global.OnurononTypography = {
    version: "1.0.0",
    isBengali,
    toBengaliDigits,
    wrapMarkerPhrase,
    animateMaskReveal,
    animateTrackingBloom,
    animateMarkerSwipe,
    animateWordPop,
    animateOdometerStat,
    animateEditorialQuote,
    chunkWordCues,
    renderCaptionTrack,
  };
})(typeof window !== "undefined" ? window : globalThis);
