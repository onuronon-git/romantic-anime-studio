r"""Automated Onuronon Motion Quality, Rhythm, Stillness & Carry Oracle.

Measures quantitative motion-design health on any rendered MP4 BEFORE human review,
calibrated from studio documentary & one-take motion benchmarks:
  1. Reading-Hold Stillness Ratio (%)   -- ensures calm reading holds (not non-stop frantic, not frozen)
  2. Rhythm Burstiness (p95 / p50)      -- detects monotonous uniform "PPT" cadence vs. dynamic contrast
  3. Continuous Carry vs. Hard Cuts     -- flags sudden full-frame snaps in one-take / motion-graphics shots
  4. High-Velocity Strobe Safety        -- detects extreme unblurred motion deltas

Usage:
  python .agents/skills/onuronon-video/scripts/audit_motion_quality.py --video Export/my_scene.mp4
  python .agents/skills/onuronon-video/scripts/audit_motion_quality.py --video Export/my_scene.mp4 --mode onetake
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
import numpy as np


def analyze_video(mp4_path: Path, mode: str = "mograph") -> dict:
    if not mp4_path.exists():
        raise FileNotFoundError(f"Video not found: {mp4_path}")

    # Probe metadata
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_streams", "-show_format", str(mp4_path),
    ], text=True))
    vstream = next((s for s in probe.get("streams", []) if s.get("codec_type") == "video"), {})
    dur = float(probe.get("format", {}).get("duration", 0.0))

    # Sample 15fps 160x90 grayscale luma frames for fast, deterministic energy profile
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-i", str(mp4_path),
        "-vf", "fps=15,scale=160:90,format=gray",
        "-f", "rawvideo", "-",
    ])
    frame_bytes = 160 * 90
    n = len(raw) // frame_bytes
    if n < 3:
        return {"status": "FAIL", "reason": "Video too short (< 3 sampled frames)"}

    frames = np.frombuffer(raw[: n * frame_bytes], dtype=np.uint8).reshape((n, 90, 160)).astype(np.float32)
    diffs = np.mean(np.abs(frames[1:] - frames[:-1]), axis=(1, 2))

    still_pct = float(np.mean(diffs < 0.85) * 100.0)
    active_pct = float(np.mean(diffs >= 1.5) * 100.0)
    high_motion_pct = float(np.mean(diffs > 6.0) * 100.0)
    p50 = float(np.percentile(diffs, 50))
    p90 = float(np.percentile(diffs, 90))
    p95 = float(np.percentile(diffs, 95))
    p99 = float(np.percentile(diffs, 99))
    max_delta = float(np.max(diffs))
    burst_ratio = float(p95 / max(p50, 0.15))

    # Count sharp full-frame discontinuities (abrupt cuts)
    hard_cut_indices = [int(i) for i in np.where(diffs > 28.0)[0]]
    hard_cuts = len(hard_cut_indices)
    # Count distinct motion bursts (contiguous stretches above 2.0)
    above = diffs > 2.0
    bursts = int(np.sum(np.diff(above.astype(int)) == 1)) + (1 if above[0] else 0)
    carry_score = round(max(0.0, 1.0 - (hard_cuts / max(1, bursts + hard_cuts))), 2)

    warnings = []
    if still_pct < 16.0:
        warnings.append(f"Too little rest/reading hold ({still_pct:.1f}% still < 16%) -- audience may struggle to read data.")
    elif still_pct > 84.0:
        warnings.append(f"Overly static ({still_pct:.1f}% still > 84%) -- add dynamic camera or micro-motion.")
    if burst_ratio < 2.2 and high_motion_pct < 2.0:
        warnings.append(f"Flat uniform cadence (burst_ratio={burst_ratio:.2f}) -- vary hold lengths and transition bursts.")
    if mode == "onetake" and hard_cuts > 1:
        warnings.append(f"One-Take mode detected {hard_cuts} abrupt full-frame snaps (carry_score={carry_score}).")
    if max_delta > 45.0 and hard_cuts == 0:
        warnings.append(f"High peak frame delta ({max_delta:.1f}) -- verify adaptive velocity blur is enabled on fast dives.")

    status = "PASS" if not warnings else "WARN"
    return {
        "video": str(mp4_path),
        "mode": mode,
        "status": status,
        "resolution": f"{vstream.get('width', '?')}x{vstream.get('height', '?')}",
        "duration_s": round(dur, 2),
        "still_reading_hold_pct": round(still_pct, 1),
        "active_motion_pct": round(active_pct, 1),
        "high_motion_pct": round(high_motion_pct, 1),
        "burst_ratio_p95_p50": round(burst_ratio, 2),
        "motion_bursts": bursts,
        "hard_cuts": hard_cuts,
        "carry_score": carry_score,
        "peak_delta": round(max_delta, 2),
        "warnings": warnings,
    }


def main():
    ap = argparse.ArgumentParser(description="Onuronon Automated Motion Quality, Rhythm & Carry Oracle.")
    ap.add_argument("--video", required=True, help="Path to rendered MP4 file")
    ap.add_argument("--mode", choices=["mograph", "onetake", "cartoon"], default="mograph")
    ap.add_argument("--json", action="store_true", help="Output pure JSON")
    args = ap.parse_args()

    res = analyze_video(Path(args.video), args.mode)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"[MOTION ORACLE: {res['status']}] {Path(res['video']).name} ({res['resolution']}, {res['duration_s']}s, mode={res['mode']})")
        print(f"  Reading Holds (still): {res['still_reading_hold_pct']}% | Active Motion: {res['active_motion_pct']}% | Burst Contrast (p95/p50): {res['burst_ratio_p95_p50']}x")
        print(f"  Motion Bursts: {res['motion_bursts']} | Hard Cuts: {res['hard_cuts']} | Carry Score: {res['carry_score']} | Peak Delta: {res['peak_delta']}")
        for w in res["warnings"]:
            print(f"  [!] {w}")
    sys.exit(0 if res["status"] in ("PASS", "WARN") else 1)


if __name__ == "__main__":
    main()
