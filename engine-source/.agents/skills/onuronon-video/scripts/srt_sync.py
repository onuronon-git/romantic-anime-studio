"""
===============================================================================
Onuronon Word-Level Voiceover & SRT Auto-Sync Engine (`srt_sync.py`)
===============================================================================
Locks every Manim equation step, HyperFrames MoGraph beat, 2D Cartoon cut, and
procedural SFX hit to the exact spoken word in either:
  - A Whisper word-timestamp JSON (`whisper --word_timestamps True -f json`)
  - Any standard `.srt` subtitle file (user-supplied or Edge TTS) — automatically
    interpolates per-word timestamps proportionally by character length when
    word-level JSON is not present.

Can also invoke local `whisper` directly via `--transcribe <audio.mp3|wav>`!

Exports:
  - `beat_cues.json` (structured cue sheet for Python / Manim / `mix_episode_audio.py`)
  - `beat_cues.js`   (`window.ONURONON_CUES` helper for HyperFrames / Remotion HTML scenes!)
===============================================================================
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple


@dataclass
class WordCue:
    word: str
    clean: str
    start: float
    end: float
    segment_index: int


def _clean_word(w: str) -> str:
    # Full Unicode support (preserves English, Bengali \u0980-\u09FF, digits & scripts — strips only punctuation!)
    return re.sub(r"[^\w'\u0980-\u09FF]+", "", w.lower(), flags=re.UNICODE).strip("'")


def _parse_srt_time(ts: str) -> float:
    ts = ts.strip().replace(",", ".")
    parts = ts.split(":")
    h, m, s = int(parts[0]), int(parts[1]), float(parts[2])
    return h * 3600.0 + m * 60.0 + s


class SRTTimeline:
    """
    Query exact spoken-word timestamps and phrase spans from an `.srt` or Whisper `.json`.

    Example (Python / Manim):
        tl = SRTTimeline.load("voiceover.json")
        t_hit = tl.time_of("gravity")
        t0, t1, dur = tl.span_of("general relativity")
    """

    def __init__(self, words: Sequence[WordCue], segments: Sequence[Dict[str, object]], source: str = ""):
        self.words: List[WordCue] = list(words)
        self.segments: List[Dict[str, object]] = list(segments)
        self.source = source

    @property
    def duration(self) -> float:
        if self.words:
            return max(w.end for w in self.words)
        if self.segments:
            return max(float(s["end"]) for s in self.segments)
        return 0.0

    @classmethod
    def from_whisper_json(cls, path: str | os.PathLike) -> "SRTTimeline":
        p = Path(path)
        data = json.loads(p.read_text(encoding="utf-8"))
        words: List[WordCue] = []
        segments: List[Dict[str, object]] = []
        for idx, seg in enumerate(data.get("segments", [])):
            s0 = float(seg.get("start", 0.0))
            s1 = float(seg.get("end", s0))
            txt = str(seg.get("text", "")).strip()
            segments.append({"index": idx, "start": s0, "end": s1, "text": txt})
            raw_words = seg.get("words") or []
            if raw_words:
                for w in raw_words:
                    wt = str(w.get("word", "")).strip()
                    cw = _clean_word(wt)
                    if cw:
                        words.append(WordCue(wt, cw, float(w.get("start", s0)), float(w.get("end", s1)), idx))
            else:
                words.extend(cls._interpolate_segment_words(txt, s0, s1, idx))
        return cls(words, segments, source=str(p))

    @classmethod
    def from_srt(cls, path: str | os.PathLike) -> "SRTTimeline":
        p = Path(path)
        raw = p.read_text(encoding="utf-8-sig")
        blocks = re.split(r"\r?\n\r?\n+", raw.strip())
        words: List[WordCue] = []
        segments: List[Dict[str, object]] = []
        for idx, blk in enumerate(blocks):
            lines = [l.strip() for l in blk.splitlines() if l.strip()]
            if len(lines) < 2:
                continue
            time_line_idx = 1 if "-->" in lines[1] else 0
            if "-->" not in lines[time_line_idx]:
                continue
            t_parts = lines[time_line_idx].split("-->")
            s0 = _parse_srt_time(t_parts[0])
            s1 = _parse_srt_time(t_parts[1].split()[0])
            txt = " ".join(lines[time_line_idx + 1 :])
            txt = re.sub(r"<[^>]+>", "", txt).strip()
            segments.append({"index": idx, "start": s0, "end": s1, "text": txt})
            words.extend(cls._interpolate_segment_words(txt, s0, s1, idx))
        return cls(words, segments, source=str(p))

    @classmethod
    def load(cls, path: str | os.PathLike) -> "SRTTimeline":
        p = Path(path)
        if p.suffix.lower() == ".json":
            return cls.from_whisper_json(p)
        return cls.from_srt(p)

    @staticmethod
    def _interpolate_segment_words(text: str, s0: float, s1: float, seg_idx: int) -> List[WordCue]:
        tokens = [t for t in text.split() if _clean_word(t)]
        if not tokens:
            return []
        dur = max(0.05, s1 - s0)
        weights = [max(2, len(_clean_word(t))) for t in tokens]
        total_w = float(sum(weights))
        out: List[WordCue] = []
        cursor = s0
        for tok, wt in zip(tokens, weights):
            w_dur = dur * (wt / total_w)
            out.append(WordCue(tok, _clean_word(tok), round(cursor, 3), round(cursor + w_dur, 3), seg_idx))
            cursor += w_dur
        return out

    def span_of(self, phrase: str, occurrence: int = 1, fallback: Optional[Tuple[float, float]] = None) -> Tuple[float, float, float]:
        """Find `(start, end, duration)` of a single word or multi-word phrase (case-insensitive)."""
        q_tokens = [_clean_word(t) for t in phrase.split() if _clean_word(t)]
        if not q_tokens:
            if fallback:
                return (fallback[0], fallback[1], max(0.05, fallback[1] - fallback[0]))
            raise ValueError(f"Empty search phrase: {phrase!r}")

        hits = 0
        n = len(q_tokens)
        for i in range(len(self.words) - n + 1):
            window = self.words[i : i + n]
            match = all(
                window[k].clean == q_tokens[k] or window[k].clean.startswith(q_tokens[k])
                for k in range(n)
            )
            if match:
                hits += 1
                if hits == occurrence:
                    t0 = window[0].start
                    t1 = window[-1].end
                    return (round(t0, 3), round(t1, 3), round(max(0.05, t1 - t0), 3))

        if fallback is not None:
            return (fallback[0], fallback[1], round(max(0.05, fallback[1] - fallback[0]), 3))
        raise KeyError(f"Phrase {phrase!r} (occurrence={occurrence}) not found in {self.source}")

    def time_of(self, phrase: str, occurrence: int = 1, offset: float = 0.0, fallback: Optional[float] = None) -> float:
        """Return exact start time of `phrase` (+ optional offset in seconds)."""
        fb = (fallback, fallback + 0.5) if fallback is not None else None
        t0, _, _ = self.span_of(phrase, occurrence=occurrence, fallback=fb)
        return round(max(0.0, t0 + offset), 3)

    def build_named_cues(self, cue_map: Dict[str, str]) -> Dict[str, Dict[str, float]]:
        """Map logical beat names -> exact `{start, end, duration}` from spoken phrases."""
        resolved: Dict[str, Dict[str, float]] = {}
        for name, phrase in cue_map.items():
            t0, t1, dur = self.span_of(phrase)
            resolved[name] = {"phrase": phrase, "start": t0, "end": t1, "duration": dur}
        return resolved

    def export_json(self, out_path: str | os.PathLike, cue_map: Optional[Dict[str, str]] = None) -> Path:
        p = Path(out_path)
        payload = {
            "source": self.source,
            "duration": round(self.duration, 3),
            "word_count": len(self.words),
            "cues": self.build_named_cues(cue_map) if cue_map else {},
            "segments": self.segments,
            "words": [
                {"word": w.word, "clean": w.clean, "start": round(w.start, 3), "end": round(w.end, 3), "seg": w.segment_index}
                for w in self.words
            ],
        }
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return p

    def export_js(self, out_path: str | os.PathLike, cue_map: Optional[Dict[str, str]] = None) -> Path:
        """
        Emit `beat_cues.js` exposing `window.ONURONON_CUES` for HyperFrames / Remotion scenes:
          `const t = window.ONURONON_CUES.at("eclipse", 3.5);`
        """
        p = Path(out_path)
        payload = {
            "duration": round(self.duration, 3),
            "cues": self.build_named_cues(cue_map) if cue_map else {},
            "words": [{"w": w.clean, "t": round(w.start, 3), "e": round(w.end, 3)} for w in self.words],
        }
        js = (
            "(function(g){\n"
            f"  const DATA = {json.dumps(payload)};\n"
            "  function at(keyOrWord, fallback) {\n"
            "    if (DATA.cues && DATA.cues[keyOrWord]) return DATA.cues[keyOrWord].start;\n"
            "    const q = String(keyOrWord).toLowerCase().replace(/[^\\p{L}\\p{N}\\p{M}']/gu, '');\n"
            "    const hit = DATA.words.find(x => x.w === q || x.w.startsWith(q));\n"
            "    return hit ? hit.t : (fallback !== undefined ? fallback : 0);\n"
            "  }\n"
            "  function span(keyOrWord, fbDur) {\n"
            "    if (DATA.cues && DATA.cues[keyOrWord]) return DATA.cues[keyOrWord];\n"
            "    const t = at(keyOrWord, 0);\n"
            "    return { start: t, end: t + (fbDur || 0.8), duration: fbDur || 0.8 };\n"
            "  }\n"
            "  g.ONURONON_CUES = { data: DATA, words: DATA.words, duration: DATA.duration, at, span };\n"
            "})(typeof window !== 'undefined' ? window : globalThis);\n"
        )
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(js, encoding="utf-8")
        return p


def transcribe_with_whisper(audio_path: Path, out_dir: Path, model: str = "base") -> Path:
    """Run local OpenAI Whisper CLI with `--word_timestamps True` to produce `.json` + `.srt`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "whisper",
        str(audio_path),
        "--model", model,
        "--word_timestamps", "True",
        "--output_format", "all",
        "--output_dir", str(out_dir),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Whisper transcription failed:\n{proc.stderr[-1000:]}")
    json_out = out_dir / f"{audio_path.stem}.json"
    if not json_out.exists():
        raise FileNotFoundError(f"Expected Whisper JSON at {json_out}")
    return json_out


def main() -> int:
    ap = argparse.ArgumentParser(description="Word-level voiceover/SRT sync cue generator for Manim & HyperFrames.")
    ap.add_argument("--input", help="Existing .srt or Whisper .json file.")
    ap.add_argument("--transcribe", help="Audio file (.mp3/.wav) to transcribe with local Whisper first.")
    ap.add_argument("--model", default="base", help="Whisper model size (tiny/base/small).")
    ap.add_argument("--out-json", help="Output beat_cues.json path.")
    ap.add_argument("--out-js", help="Output beat_cues.js path for HyperFrames HTML scenes.")
    ap.add_argument("--cue", action="append", default=[], help="Named cue mapping `name=phrase` (repeatable).")
    args = ap.parse_args()

    src_path: Optional[Path] = None
    if args.transcribe:
        aud = Path(args.transcribe).resolve()
        src_path = transcribe_with_whisper(aud, aud.parent, model=args.model)
        print(f"[WHISPER OK] Transcribed -> {src_path}")
    elif args.input:
        src_path = Path(args.input).resolve()
    else:
        ap.error("Provide either --input <.srt|.json> or --transcribe <audio>.")

    tl = SRTTimeline.load(src_path)
    cue_map: Dict[str, str] = {}
    for item in args.cue:
        if "=" in item:
            k, v = item.split("=", 1)
            cue_map[k.strip()] = v.strip()

    print(f"[SRT SYNC OK] {src_path.name} | duration={tl.duration:.2f}s | words={len(tl.words)} | segments={len(tl.segments)}")
    if cue_map:
        resolved = tl.build_named_cues(cue_map)
        for k, info in resolved.items():
            print(f"  - {k:20s} @ {info['start']:6.2f}s -> {info['end']:6.2f}s  ('{info['phrase']}')")

    if args.out_json:
        out_j = tl.export_json(args.out_json, cue_map=cue_map)
        print(f"[WROTE] {out_j}")
    if args.out_js:
        out_js = tl.export_js(args.out_js, cue_map=cue_map)
        print(f"[WROTE] {out_js}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
