#!/usr/bin/env python3
"""
Onuronon Automated Pre-Render Rig & Frame QA Guard (`audit_vector_rig.py`) (v1.0)
=================================================================================
Fast pre-flight headless Chromium inspector that scrubs any Onuronon HyperFrames /
SVG vector HTML composition BEFORE burning render time, mathematically checking:
  1. Zero JS/Console runtime errors & zero broken image assets
  2. Joint Connectivity (`neck_torso <-> neck_head`, `shoulder`, `wrist <-> hand`
     Euclidean distance in live screen pixels via `getBoundingClientRect()`)
  3. Strict Anatomical Painter's Z-Order (`near_arm` rendered AFTER `legs_front` & `torso`)
  4. Viewport Safe Framing (head not clipped outside 1920x1080 screen edges)
  5. Caption-Over-Face Collision Guard (visible captions never overlap character heads)

Writes a machine-readable JSON report (`qa_report.json`) + optional annotated PNG
diagnostic frames, and exits non-zero under `--strict` if any violation is found!
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import socketserver
import threading
from pathlib import Path
from typing import Any, Dict, List

from playwright.sync_api import sync_playwright


AUDIT_JS = r"""
() => {
  const W = window.innerWidth || 1920;
  const H = window.innerHeight || 1080;
  const issues = [];
  const metrics = { charactersChecked: 0, captionsChecked: 0, jointChecks: 0, maxJointGapPx: 0 };

  function isVisible(el) {
    if (!el) return false;
    const cs = window.getComputedStyle(el);
    if (cs.display === "none" || cs.visibility === "hidden" || parseFloat(cs.opacity || "1") < 0.05) return false;
    let cur = el.parentElement;
    while (cur && cur !== document.body) {
      const pcs = window.getComputedStyle(cur);
      if (pcs.display === "none" || pcs.visibility === "hidden" || parseFloat(pcs.opacity || "1") < 0.05) return false;
      cur = cur.parentElement;
    }
    const r = el.getBoundingClientRect();
    return r.width > 1 && r.height > 1;
  }

  function centerOf(el) {
    const r = el.getBoundingClientRect();
    return { x: r.left + r.width * 0.5, y: r.top + r.height * 0.5, rect: r };
  }

  // 1. Broken images check
  document.querySelectorAll("img").forEach((img) => {
    if (isVisible(img) && (!img.complete || img.naturalWidth === 0)) {
      issues.push({ code: "BROKEN_IMAGE", severity: "error", detail: img.src });
    }
  });

  // Collect visible captions
  const captionRects = [];
  document.querySelectorAll(".doc-pill-caption, .onuronon-caption, [data-caption]").forEach((cap) => {
    if (isVisible(cap) && (cap.textContent || "").trim().length > 0) {
      captionRects.push({ text: cap.textContent.trim().slice(0, 40), rect: cap.getBoundingClientRect() });
    }
  });
  metrics.captionsChecked = captionRects.length;

  // 2. Inspect every visible Global Character rig!
  const chars = Array.from(document.querySelectorAll(".v2d-global-char"));
  chars.forEach((ch) => {
    if (!isVisible(ch)) return;
    metrics.charactersChecked++;
    const cid = ch.getAttribute("data-char-id") || ch.id || "unnamed_char";

    // A. Z-Order Check: `near_arm` must follow `torso` and `legs_front` in DOM paint order!
    const nearArm = ch.querySelector('[data-rig-part="near_arm"]');
    const torso = ch.querySelector('[data-rig-part="torso"]');
    const legsFront = ch.querySelector('[data-rig-part="legs_front"]');
    if (nearArm && torso && !(torso.compareDocumentPosition(nearArm) & Node.DOCUMENT_POSITION_FOLLOWING)) {
      issues.push({ code: "ZORDER_NEAR_ARM_BEHIND_TORSO", severity: "error", charId: cid });
    }
    if (nearArm && legsFront && !(legsFront.compareDocumentPosition(nearArm) & Node.DOCUMENT_POSITION_FOLLOWING)) {
      issues.push({ code: "ZORDER_NEAR_ARM_BEHIND_LEGS", severity: "error", charId: cid });
    }

    // B. Joint Connectivity Check (screen-space pixel distance between mated joint anchors!)
    const pairs = [
      ["neck_torso", "neck_head", 18.0],
      ["near_shoulder_torso", "right_shoulder_arm", 18.0],
      ["right_wrist_arm", "right_wrist_hand", 12.0],
      ["left_wrist_arm", "left_wrist_hand", 12.0],
    ];
    pairs.forEach(([aName, bName, maxPx]) => {
      const aEl = ch.querySelector(`[data-rig-anchor="${aName}"]`);
      const bEl = ch.querySelector(`[data-rig-anchor="${bName}"]`);
      if (!aEl || !bEl) return;
      // Skip far arm checks if far arm is intentionally hidden
      if (aName.startsWith("left_") && !isVisible(ch.querySelector('[data-rig-part="far_arm"]'))) return;
      const ca = centerOf(aEl);
      const cb = centerOf(bEl);
      const gap = Math.hypot(ca.x - cb.x, ca.y - cb.y);
      metrics.jointChecks++;
      if (gap > metrics.maxJointGapPx) metrics.maxJointGapPx = Math.round(gap * 10) / 10;
      if (gap > maxPx) {
        issues.push({
          code: "JOINT_DETACHED",
          severity: "error",
          charId: cid,
          pair: `${aName}<->${bName}`,
          gapPx: Math.round(gap * 10) / 10,
          limitPx: maxPx,
        });
      }
    });

    // C. Safe Viewport Head Framing Check
    const head = ch.querySelector('[data-rig-part="head"]');
    if (head && isVisible(head)) {
      const hr = head.getBoundingClientRect();
      // Only flag cropping if character is primarily inside the viewport (not walking offscreen intentionally)
      const onStage = hr.right > 80 && hr.left < W - 80;
      if (onStage && (hr.top < -24 || hr.bottom > H + 30)) {
        issues.push({
          code: "HEAD_CROPPED_EDGE",
          severity: "warn",
          charId: cid,
          headRect: { l: Math.round(hr.left), t: Math.round(hr.top), r: Math.round(hr.right), b: Math.round(hr.bottom) },
        });
      }

      // D. Caption-Over-Face Collision Check
      captionRects.forEach((cap) => {
        const cr = cap.rect;
        const ix = Math.max(0, Math.min(hr.right, cr.right) - Math.max(hr.left, cr.left));
        const iy = Math.max(0, Math.min(hr.bottom, cr.bottom) - Math.max(hr.top, cr.top));
        if (ix > 10 && iy > hr.height * 0.12) {
          issues.push({
            code: "CAPTION_OVER_FACE",
            severity: "error",
            charId: cid,
            caption: cap.text,
            overlapPx: Math.round(iy),
          });
        }
      });
    }
  });

  return { issues, metrics };
}
"""


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


def start_local_server(root_dir: Path):
    handler = functools.partial(QuietHandler, directory=str(root_dir))
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def audit_composition(
    html_path: Path,
    duration: float,
    step: float = 0.5,
    save_frames_dir: Path | None = None,
    width: int = 1920,
    height: int = 1080,
) -> Dict[str, Any]:
    root_dir = html_path.parent
    httpd, port = start_local_server(root_dir)
    url = f"http://127.0.0.1:{port}/{html_path.name}"

    console_errors: List[str] = []
    timeline_results: List[Dict[str, Any]] = []
    total_errors = 0
    total_warnings = 0
    global_max_gap = 0.0

    if save_frames_dir:
        save_frames_dir.mkdir(parents=True, exist_ok=True)

    times: List[float] = []
    t = 0.0
    while t <= duration + 1e-4:
        times.append(round(min(t, duration), 3))
        t += step

    try:
        with sync_playwright() as p:
            browser = None
            launch_errs = []
            for kwargs in (
                {"headless": True},
                {"headless": True, "channel": "chrome"},
                {"headless": True, "channel": "msedge"},
            ):
                try:
                    browser = p.chromium.launch(**kwargs)
                    break
                except Exception as exc:
                    launch_errs.append(str(exc))
            if browser is None:
                raise RuntimeError("Could not launch Chromium/Chrome/Edge: " + " | ".join(launch_errs))
            page = browser.new_page(viewport={"width": width, "height": height})
            page.on("pageerror", lambda err: console_errors.append(f"PAGEERROR: {err}"))
            page.on("requestfailed", lambda req: console_errors.append(f"REQ_FAILED: {req.url} ({req.failure})") if not req.url.endswith("/favicon.ico") else None)
            page.on(
                "console",
                lambda msg: console_errors.append(f"CONSOLE_ERR: {msg.text}")
                if (msg.type == "error" and "favicon.ico" not in msg.text and "404 (File not found)" not in msg.text and "net::ERR_" not in msg.text)
                else None,
            )
            page.on(
                "response",
                lambda resp: console_errors.append(f"HTTP_{resp.status}: {resp.url}")
                if (resp.status >= 400 and not resp.url.endswith("/favicon.ico"))
                else None,
            )
            page.goto(url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(250)

            for ts in times:
                # Seek timeline deterministically via HyperFrames / GSAP / custom seek hooks!
                page.evaluate(
                    """(sec) => {
                        if (window.__hfSeek) window.__hfSeek(sec);
                        else if (window.__tl && typeof window.__tl.seek === 'function') window.__tl.seek(sec, false);
                        else if (window.gsap && window.gsap.globalTimeline) window.gsap.globalTimeline.time(sec);
                    }""",
                    ts,
                )
                page.wait_for_timeout(30)
                res = page.evaluate(AUDIT_JS)
                issues = res["issues"]
                m = res["metrics"]
                errs = [x for x in issues if x["severity"] == "error"]
                warns = [x for x in issues if x["severity"] == "warn"]
                total_errors += len(errs)
                total_warnings += len(warns)
                global_max_gap = max(global_max_gap, float(m.get("maxJointGapPx", 0.0)))

                timeline_results.append({"t": ts, "metrics": m, "issues": issues})
                if save_frames_dir and (errs or ts in (times[0], times[len(times)//2], times[-1])):
                    tag = "FAIL" if errs else "OK"
                    page.screenshot(path=str(save_frames_dir / f"qa_{tag}_t{ts:05.2f}s.png"))

            browser.close()
    finally:
        httpd.shutdown()

    total_errors += len(console_errors)
    status = "PASS" if total_errors == 0 else "FAIL"
    return {
        "status": status,
        "html": str(html_path),
        "samplesChecked": len(times),
        "durationSec": duration,
        "stepSec": step,
        "errorCount": total_errors,
        "warningCount": total_warnings,
        "maxJointGapPx": round(global_max_gap, 1),
        "consoleErrors": console_errors,
        "timeline": timeline_results,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Automated Pre-Render Rig & Frame QA Guard for Onuronon Vector Scenes.")
    ap.add_argument("--html", required=True, help="Path to composition index.html")
    ap.add_argument("--duration", type=float, default=12.0, help="Composition duration in seconds")
    ap.add_argument("--step", type=float, default=0.5, help="Audit scrub interval in seconds (default 0.5s)")
    ap.add_argument("--out-json", default="", help="Optional JSON report output path")
    ap.add_argument("--save-frames", default="", help="Optional directory to save QA diagnostic PNGs")
    ap.add_argument("--width", type=int, default=1920, help="Viewport width (default 1920; use 1080 for 9:16 Reels)")
    ap.add_argument("--height", type=int, default=1080, help="Viewport height (default 1080; use 1920 for 9:16 Reels)")
    ap.add_argument("--strict", action="store_true", help="Exit with code 2 if any error-severity issue is found")
    args = ap.parse_args()

    save_dir = Path(args.save_frames) if args.save_frames else None
    report = audit_composition(
        Path(args.html),
        duration=args.duration,
        step=args.step,
        save_frames_dir=save_dir,
        width=args.width,
        height=args.height,
    )

    if args.out_json:
        Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out_json).write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(
        f"[rig-qa] {report['status']} | samples={report['samplesChecked']} | "
        f"errors={report['errorCount']} | warnings={report['warningCount']} | "
        f"maxJointGap={report['maxJointGapPx']}px"
    )
    for cerr in report["consoleErrors"]:
        print(f"  [JS] {cerr}")
    for row in report["timeline"]:
        for iss in row["issues"]:
            print(f"  [t={row['t']:05.2f}s] {iss['severity'].upper()} {iss['code']}: {iss}")

    if args.strict and report["status"] != "PASS":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
