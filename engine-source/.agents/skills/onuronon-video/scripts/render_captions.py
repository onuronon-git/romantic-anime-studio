"""
===============================================================================
Onuronon Bilingual HarfBuzz-Accurate Caption Overlay Engine (`render_captions.py`)
===============================================================================
Burns broadcast-grade, word-synced English & Bengali (বাংলা) kinetic captions
onto ANY rendered MP4 (Manim, 2D Cartoon, MoGraph, or Documentary) using
Chromium/Playwright HarfBuzz shaping + offline bundled OFL fonts (`Inter`,
`Space Grotesk`, `Hind Siliguri`, `Noto Serif Bengali`).

Why this architecture beats FFmpeg `drawtext` & `libass`:
  - 100% native HarfBuzz Bengali shaping (zero broken যুক্তাক্ষর or split মাত্রা!).
  - Full CSS styling: frosted dark pills (`doc-pill`), bold outlined word pops
    (`kinetic-pop`), and minimalist editorial scrims (`editorial-bar`) with exact
    word-by-word Gold `#F4B942` active highlight!
  - State-cached compositing: renders ONLY the unique active-word caption PNG
    states (~2-3s per minute of video!) instead of thousands of redundant frames,
    then composites with crisp alpha onto the target MP4 in a single FFmpeg pass.

Usage:
  python .agents/skills/onuronon-video/scripts/render_captions.py \
    --video Export/my_video.mp4 \
    --cues Projects/my-proj/vo.srt \
    --style doc-pill \
    --out Export/my_video_captioned.mp4
===============================================================================
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

SCRIPT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = SCRIPT_DIR.parent / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
sys.path.insert(0, str(SCRIPT_DIR))
from srt_sync import SRTTimeline, WordCue  # noqa: E402

BN_RE = re.compile(r"[\u0980-\u09FF]")


def _probe_video(mp4_path: Path) -> Tuple[int, int, float]:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height:format=duration",
            "-of", "json",
            str(mp4_path),
        ],
        text=True,
    )
    info = json.loads(out)
    st = info["streams"][0]
    dur = float(info["format"]["duration"])
    return int(st["width"]), int(st["height"]), dur


def chunk_words(words: List[WordCue], max_words: int = 6, pause_break: float = 0.45) -> List[List[WordCue]]:
    # Merge Whisper punctuation/hyphen fragments (e.g. "1" + ",500" -> "1,500", "lead" + "-lined" -> "lead-lined")
    cleaned: List[WordCue] = []
    for w in words:
        txt = w.word.strip()
        if cleaned and (txt.startswith(",") or txt.startswith("-") or txt.startswith("'")):
            prev = cleaned[-1]
            merged_word = prev.word + txt
            cleaned[-1] = WordCue(
                word=merged_word,
                clean=prev.clean + w.clean,
                start=prev.start,
                end=w.end,
                segment_index=prev.segment_index,
            )
        else:
            cleaned.append(WordCue(word=txt, clean=w.clean, start=w.start, end=w.end, segment_index=w.segment_index))

    chunks: List[List[WordCue]] = []
    cur: List[WordCue] = []
    for w in cleaned:
        prev = cur[-1] if cur else None
        gap = (w.start - prev.end) if prev else 0.0
        ends_sent = bool(prev and re.search(r"[.!?।,;:—]$", prev.word.strip()))
        if len(cur) >= max_words or (len(cur) >= 2 and (gap > pause_break or ends_sent)):
            chunks.append(cur)
            cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)
    return chunks


def build_caption_states(
    words: List[WordCue],
    style: str = "doc-pill",
    max_words: Optional[int] = None,
    time_offset: float = 0.0,
) -> List[Dict[str, object]]:
    """
    Build non-overlapping timeline states `[{start, end, words, active_idx, is_bn}, ...]`.
    Each state corresponds to ONE exact active spoken word within its caption chunk.
    """
    mw = max_words or (3 if style == "kinetic-pop" else 6)
    chunks = chunk_words(words, max_words=mw)
    states: List[Dict[str, object]] = []

    for c_idx, ch in enumerate(chunks):
        text_all = " ".join(w.word for w in ch)
        is_bn = bool(BN_RE.search(text_all))
        next_chunk_start = (chunks[c_idx + 1][0].start + time_offset) if (c_idx + 1 < len(chunks)) else None

        for w_idx, w in enumerate(ch):
            t0 = max(0.0, w.start + time_offset)
            if w_idx + 1 < len(ch):
                t1 = max(t0 + 0.05, ch[w_idx + 1].start + time_offset)
            else:
                raw_end = w.end + time_offset + 0.14
                t1 = min(raw_end, max(t0 + 0.08, next_chunk_start - 0.03)) if next_chunk_start is not None else raw_end
            states.append({
                "start": round(t0, 3),
                "end": round(t1, 3),
                "words": [x.word for x in ch],
                "active_idx": w_idx,
                "is_bn": is_bn,
            })
    return states


def _launch_chromium(pw):
    """Launch headless Chromium using Playwright cache, system Chrome, or Windows Edge."""
    attempts = [
        {"headless": True},
        {"channel": "chrome", "headless": True},
        {"channel": "msedge", "headless": True},
    ]
    for candidate in (
        Path.home() / ".cache" / "hyperframes",
        Path.home() / "AppData" / "Local" / "ms-playwright",
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ):
        if candidate.is_file():
            attempts.append({"executable_path": str(candidate), "headless": True})
        elif candidate.is_dir():
            for exe in candidate.rglob("chrome*.exe"):
                if "headless" in exe.name.lower() or exe.name.lower() == "chrome.exe":
                    attempts.append({"executable_path": str(exe), "headless": True})
                    break

    last_err = None
    for kw in attempts:
        try:
            return pw.chromium.launch(**kw)
        except Exception as e:
            last_err = e
    raise RuntimeError(f"Could not launch Chromium/Chrome/Edge via Playwright: {last_err}")


def _render_state_pngs_playwright(
    states: List[Dict[str, object]],
    width: int,
    height: int,
    style: str,
    active_color: str,
    out_dir: Path,
) -> List[Tuple[Path, float, float]]:
    from playwright.sync_api import sync_playwright

    is_vertical = height > width
    css_text = (ASSETS_DIR / "onuronon_typography.css").read_text(encoding="utf-8")
    # Rewrite relative ./fonts/ URLs to file:/// absolute URIs so Playwright loads offline TTFs cleanly
    fonts_uri = FONTS_DIR.resolve().as_uri()
    css_text = css_text.replace('url("./fonts/', f'url("{fonts_uri}/')

    html_doc = f"""<!doctype html>
<html><head><meta charset="utf-8">
<style>
  html, body {{ margin:0; padding:0; width:{width}px; height:{height}px; background:transparent; overflow:hidden; }}
  {css_text}
  .ot-cap-line {{ position:relative !important; opacity:1 !important; }}
  .ot-cap-word.active {{ color:{active_color} !important; transform:scale({1.09 if style == 'kinetic-pop' else 1.045}); }}
</style></head>
<body>
  <div id="layer" class="ot-caption-layer {'ot-caption-vertical' if is_vertical else ''}"></div>
</body></html>"""

    page_path = out_dir / "cap_host.html"
    page_path.write_text(html_doc, encoding="utf-8")
    rendered: List[Tuple[Path, float, float]] = []

    with sync_playwright() as pw:
        browser = _launch_chromium(pw)
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        page.goto(page_path.as_uri(), wait_until="load")
        page.evaluate("() => document.fonts.ready")

        for idx, st in enumerate(states):
            bn_cls = "ot-bn" if st["is_bn"] else ""
            spans = []
            for wi, word_txt in enumerate(st["words"]):
                cls = "ot-cap-word active" if wi == st["active_idx"] else "ot-cap-word"
                spans.append(f'<span class="{cls}">{html_lib.escape(word_txt)}</span>')
            inner = f'<div class="ot-cap-line ot-cap-{style} {bn_cls}">' + "".join(spans) + "</div>"
            page.evaluate("(h) => { document.getElementById('layer').innerHTML = h; }", inner)
            png_path = out_dir / f"cap_{idx:04d}.png"
            page.screenshot(path=str(png_path), omit_background=True)
            rendered.append((png_path, float(st["start"]), float(st["end"])))

        browser.close()
    return rendered


def burn_captions(
    video_path: Path,
    cues_path: Path,
    out_path: Path,
    style: str = "doc-pill",
    active_color: str = "#F4B942",
    max_words: Optional[int] = None,
    time_offset: float = 0.0,
) -> Path:
    width, height, total_dur = _probe_video(video_path)
    tl = SRTTimeline.load(cues_path)
    states = build_caption_states(tl.words, style=style, max_words=max_words, time_offset=time_offset)
    if not states:
        raise ValueError(f"No caption words found in {cues_path}")

    with tempfile.TemporaryDirectory(prefix="onuronon_caps_") as tmp:
        td = Path(tmp)
        png_items = _render_state_pngs_playwright(states, width, height, style, active_color, td)

        # Build a transparent blank PNG for silent gaps between caption states, then feed
        # a single FFmpeg concat-demuxer alpha stream into ONE fast `overlay` filter!
        blank_png = td / "blank.png"
        from PIL import Image
        Image.new("RGBA", (width, height), (0, 0, 0, 0)).save(blank_png)

        concat_lines: List[str] = []
        cursor = 0.0

        def _add_seg(img_p: Path, dur: float):
            if dur <= 0.005:
                return
            esc = str(img_p.resolve()).replace("\\", "/").replace("'", "'\\''")
            concat_lines.append(f"file '{esc}'")
            concat_lines.append(f"duration {dur:.4f}")

        for png_p, t0, t1 in png_items:
            if t0 > cursor + 0.005:
                _add_seg(blank_png, t0 - cursor)
                cursor = t0
            seg_end = min(total_dur, t1)
            if seg_end > cursor + 0.005:
                _add_seg(png_p, seg_end - cursor)
                cursor = seg_end

        if total_dur > cursor + 0.005:
            _add_seg(blank_png, total_dur - cursor)
        # FFmpeg concat demuxer requires repeating the final file entry without duration
        esc_last = str(blank_png.resolve()).replace("\\", "/").replace("'", "'\\''")
        concat_lines.append(f"file '{esc_last}'")

        concat_file = td / "overlay_concat.txt"
        concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

        out_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(video_path),
                "-f", "concat", "-safe", "0", "-i", str(concat_file),
                "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[vout]",
                "-map", "[vout]", "-map", "0:a?",
                "-c:v", "libx264", "-crf", "17", "-preset", "medium",
                "-c:a", "copy",
                "-movflags", "+faststart",
                str(out_path),
            ],
            check=True,
        )
    print(f"[CAPTIONS OK] Burned {len(states)} HarfBuzz states ({style}) -> {out_path}")
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser(description="HarfBuzz-accurate English & Bengali word-synced caption renderer.")
    ap.add_argument("--video", required=True, help="Input MP4 video.")
    ap.add_argument("--cues", required=True, help="Input .srt or Whisper .json subtitle file.")
    ap.add_argument("--out", required=True, help="Output captioned MP4.")
    ap.add_argument("--style", default="doc-pill", choices=["doc-pill", "kinetic-pop", "editorial-bar"])
    ap.add_argument("--active-color", default="#F4B942", help="Hex highlight color for active spoken word.")
    ap.add_argument("--max-words", type=int, default=None, help="Max words per caption chunk.")
    ap.add_argument("--offset", type=float, default=0.0, help="Global timestamp offset in seconds.")
    args = ap.parse_args()

    burn_captions(
        video_path=Path(args.video).resolve(),
        cues_path=Path(args.cues).resolve(),
        out_path=Path(args.out).resolve(),
        style=args.style,
        active_color=args.active_color,
        max_words=args.max_words,
        time_offset=args.offset,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
