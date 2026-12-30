"""
Fast Pre-Render Geometry & Overlap Dry-Run CLI (`audit_manim_scene.py`)
=======================================================================
Executes a Manim CE scene with `--dry_run` (zero video encoding!) to trigger every
`self.audit_checkpoint(...)` Geometry Oracle assertion in seconds BEFORE committing
to a full 1080p render.

Usage:
  python .agents/skills/onuronon-video/scripts/audit_manim_scene.py \
    --file Projects/my-scene/scene.py --scene MyMathScene
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path


def run_dry_audit(scene_file: Path, scene_name: str, media_dir: Path | None = None) -> int:
    env = os.environ.copy()
    miktex = r"C:\Users\paran\AppData\Local\Programs\MiKTeX\miktex\bin\x64"
    if os.path.isdir(miktex) and miktex not in env.get("PATH", ""):
        env["PATH"] = miktex + os.pathsep + env.get("PATH", "")

    cmd = ["manim", "--dry_run", "-ql"]
    if media_dir is not None:
        cmd.extend(["--media_dir", str(media_dir)])
    cmd.extend([str(scene_file), scene_name])

    t0 = time.time()
    proc = subprocess.run(
        cmd,
        cwd=str(scene_file.parent),
        env=env,
        capture_output=True,
        text=True,
    )
    elapsed = time.time() - t0
    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")

    oracle_lines = re.findall(r"\[MANIM GEOMETRY ORACLE:\s*(PASS|FAIL)\]\s*\(([^)]+)\)\s*cutoffs=(\d+)\s*overlaps=(\d+)", combined)
    detail_lines = [l.strip() for l in combined.splitlines() if "[CUTOFF]" in l or "[OVERLAP]" in l]

    if proc.returncode != 0:
        print(f"[DRY-RUN AUDIT: ERROR] Manim exited with code {proc.returncode} in {elapsed:.1f}s")
        print(combined[-1800:])
        return 1

    if not oracle_lines:
        print(f"[DRY-RUN AUDIT: WARN] Scene executed cleanly in {elapsed:.1f}s, but no `audit_checkpoint(...)` calls were detected.")
        return 0

    total_cutoffs = sum(int(c) for _, _, c, _ in oracle_lines)
    total_overlaps = sum(int(o) for _, _, _, o in oracle_lines)
    all_pass = all(st == "PASS" for st, _, _, _ in oracle_lines)

    verdict = "PASS" if all_pass else "FAIL"
    print(f"[DRY-RUN AUDIT: {verdict}] {scene_file.name}::{scene_name} ({len(oracle_lines)} checkpoints in {elapsed:.1f}s)")
    for st, tag, c, o in oracle_lines:
        print(f"  - {tag:30s} : {st} (cutoffs={c}, overlaps={o})")
    for d in detail_lines:
        print(f"    {d}")

    return 0 if (all_pass and total_cutoffs == 0 and total_overlaps == 0) else 2


def main() -> int:
    ap = argparse.ArgumentParser(description="Fast pre-render geometry & overlap dry-run audit for Manim CE scenes.")
    ap.add_argument("--file", required=True, help="Path to Manim Python file.")
    ap.add_argument("--scene", required=True, help="Scene class name to audit.")
    ap.add_argument("--media-dir", default=None, help="Optional media cache directory.")
    args = ap.parse_args()

    sf = Path(args.file).resolve()
    if not sf.exists():
        print(f"[ERROR] File not found: {sf}")
        return 1
    md = Path(args.media_dir).resolve() if args.media_dir else (sf.parent / "media")
    return run_dry_audit(sf, args.scene, md)


if __name__ == "__main__":
    sys.exit(main())
