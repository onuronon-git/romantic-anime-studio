r"""Multi-Scene Production Batch Orchestrator for 5-10 Minute Onuronon Episodes.

Renders modular scenes independently (preventing Chromium/RAM exhaustion on long
episodes), mixes `lite` (v2.1), `natural` (v3.0), `manim`, and pre-rendered clips
seamlessly, auto-extracts high-resolution (>=960px) verification stills per scene
for the Mandatory 7-Point Verification Gate, and optionally stitches + masters
the verified episode via FFmpeg.

Manifest Schema (`episode_manifest.json`):
{
  "title": "episode_slug",
  "width": 1920,
  "height": 1080,
  "fps": 30,
  "output": "Export/episode_master.mp4",
  "audio": {
    "voiceover": "Projects/ep/audio/vo.mp3",
    "music": "Projects/ep/audio/score.mp3",
    "music_volume": 0.14
  },
  // better: "audio": { "sound": "Projects/ep/sound.json" }  (sound engine: python .agents/skills/onuronon-video/sound/sound.py join MANIFEST writes it)
  "scenes": [
    {
      "id": "s01_hook_storm",
      "type": "hyperframes",
      "tier": "natural",
      "project_dir": "Projects/ep/s01_hook_storm",
      "workers": 2
    },
    {
      "id": "s02_portrait_dialogue",
      "type": "hyperframes",
      "tier": "lite",
      "project_dir": "Projects/ep/s02_portrait_dialogue",
      "workers": 4
    },
    {
      "id": "s03_math_derivation",
      "type": "manim",
      "script": "Projects/ep/math_scenes.py",
      "scene_class": "DerivativeProof",
      "quality": "h"
    },
    {
      "id": "s04_existing_clip",
      "type": "clip",
      "path": "Projects/ep/clips/archival_cut.mp4"
    }
  ]
}

Usage:
  # 1. Render all scenes + extract >=960px QA stills (Gate 3 inspection):
  python .agents/skills/onuronon-video/scripts/render_episode_batch.py --manifest Projects/ep/episode_manifest.json --render --qa

  # 2. Render only a specific scene after fixing an audit defect:
  python .agents/skills/onuronon-video/scripts/render_episode_batch.py --manifest Projects/ep/episode_manifest.json --only s01_hook_storm --render --qa

  # 3. After ALL scenes pass 7-Point Verification Gate, stitch + master final MP4:
  python .agents/skills/onuronon-video/scripts/render_episode_batch.py --manifest Projects/ep/episode_manifest.json --assemble
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def build_env():
    env = os.environ.copy()
    node_paths = [r"C:\Program Files\nodejs", str(Path.home() / r"AppData\Roaming\npm")]
    env["PATH"] = ";".join(node_paths) + ";" + env.get("PATH", "")
    return env


def run_cmd(cmd, cwd=None, env=None):
    print(f"[RUN] {' '.join(str(c) for c in cmd)}")
    res = subprocess.run(cmd, cwd=cwd, env=env)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed (exit {res.returncode}): {cmd}")


def probe_duration(mp4_path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(mp4_path),
    ], text=True).strip()
    return float(out)


def render_scene(scene: dict, work_dir: Path, fps: int, env: dict) -> Path:
    sid = scene["id"]
    stype = scene["type"]
    renders_dir = work_dir / "renders"
    renders_dir.mkdir(parents=True, exist_ok=True)
    out_mp4 = renders_dir / f"{sid}.mp4"

    if stype == "hyperframes":
        proj_dir = Path(scene["project_dir"]).resolve()
        tier = scene.get("tier", "lite")
        # Default to lighter worker concurrency on heavy natural Canvas scenes to protect RAM
        default_workers = 2 if tier == "natural" else 4
        workers = int(scene.get("workers", default_workers))
        cmd = [
            "hyperframes.cmd", "render", str(proj_dir),
            "--output", str(out_mp4),
            "--fps", str(fps),
            "--workers", str(workers),
        ]
        run_cmd(cmd, env=env)
        return out_mp4

    if stype == "manim":
        script = Path(scene["script"]).resolve()
        scene_cls = scene["scene_class"]
        q = scene.get("quality", "h")
        media_dir = work_dir / "manim_media"
        cmd = [
            sys.executable, "-m", "manim",
            f"-q{q}", "--fps", str(fps),
            "--media_dir", str(media_dir),
            str(script), scene_cls,
        ]
        run_cmd(cmd, env=env)
        # Locate rendered mp4
        matches = sorted(media_dir.rglob(f"{scene_cls}.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not matches:
            raise FileNotFoundError(f"Manim output not found for {scene_cls} in {media_dir}")
        return matches[0]

    if stype == "clip":
        p = Path(scene["path"]).resolve()
        if not p.exists():
            raise FileNotFoundError(f"Clip missing: {p}")
        return p

    raise ValueError(f"Unsupported scene type: {stype}")


def extract_qa_frames(mp4_path: Path, qa_dir: Path, sid: str, audit_width: int = 1280):
    qa_dir.mkdir(parents=True, exist_ok=True)
    dur = probe_duration(mp4_path)
    stamps = [
        ("start", min(0.35, dur * 0.12)),
        ("mid", dur * 0.50),
        ("peak", max(0.0, dur - min(0.45, dur * 0.15))),
    ]
    extracted = []
    for label, ts in stamps:
        out_png = qa_dir / f"{sid}_{label}_{ts:.2f}s.png"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{ts:.3f}", "-i", str(mp4_path),
            "-vframes", "1",
            "-vf", f"scale={audit_width}:-2:flags=lanczos",
            str(out_png),
        ], check=True)
        extracted.append(out_png)
    return extracted


def normalize_and_assemble(manifest: dict, scene_clips: list, work_dir: Path):
    w = int(manifest.get("width", 1920))
    h = int(manifest.get("height", 1080))
    fps = int(manifest.get("fps", 30))
    norm_dir = work_dir / "normalized"
    norm_dir.mkdir(parents=True, exist_ok=True)
    scene_meta = {s["id"]: s for s in manifest.get("scenes", [])}
    auto_cross = manifest.get("default_cross_engine_transition", True)

    norm_entries = []
    for sid, clip_path in scene_clips:
        norm_mp4 = norm_dir / f"{sid}_norm.mp4"
        vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,fps={fps},format=yuv420p"
        run_cmd([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(clip_path),
            "-vf", vf,
            "-c:v", "libx264", "-crf", "18", "-preset", "medium",
            "-video_track_timescale", "30000",
            "-an",
            str(norm_mp4),
        ])
        meta = scene_meta.get(sid, {})
        engine_tag = f"{meta.get('type', 'clip')}:{meta.get('tier', '')}"
        norm_entries.append({
            "id": sid,
            "path": norm_mp4,
            "dur": probe_duration(norm_mp4),
            "engine": engine_tag,
            "transition_in": meta.get("transition_in"),
        })

    # Determine if any smooth cross-engine / scene transition is needed
    transitions = []
    use_xfade = False
    for i in range(1, len(norm_entries)):
        prev_e = norm_entries[i - 1]
        cur_e = norm_entries[i]
        tr = cur_e["transition_in"]
        if tr is None and auto_cross and prev_e["engine"] != cur_e["engine"]:
            tr = {"type": "fade", "duration": 0.45}
        if tr and tr.get("type", "none") != "none" and float(tr.get("duration", 0)) > 0.01:
            use_xfade = True
            transitions.append((tr["type"], float(tr.get("duration", 0.45))))
        else:
            transitions.append(("fade", 0.04))

    stitched_video = work_dir / "stitched_video_only.mp4"
    if len(norm_entries) == 1 or not use_xfade:
        concat_lines = []
        for entry in norm_entries:
            escaped = str(entry["path"].resolve()).replace("\\", "/").replace("'", "'\\''")
            concat_lines.append(f"file '{escaped}'")
        concat_txt = work_dir / "concat_list.txt"
        concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
        run_cmd([
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-c", "copy", str(stitched_video),
        ])
    else:
        # Smooth FFmpeg xfade chain across normalized clips (cross-engine / chapter transitions)
        inputs = []
        for entry in norm_entries:
            inputs.extend(["-i", str(entry["path"])])
        filters = []
        cum_dur = norm_entries[0]["dur"]
        prev_label = "[0:v]"
        for i in range(1, len(norm_entries)):
            t_type, t_dur = transitions[i - 1]
            t_dur = min(t_dur, max(0.04, min(cum_dur, norm_entries[i]["dur"]) * 0.4))
            offset = max(0.0, cum_dur - t_dur)
            out_label = f"[vx{i}]" if i < len(norm_entries) - 1 else "[vout]"
            filters.append(f"{prev_label}[{i}:v]xfade=transition={t_type}:duration={t_dur:.3f}:offset={offset:.3f}{out_label}")
            prev_label = out_label
            cum_dur = offset + norm_entries[i]["dur"]
        run_cmd([
            "ffmpeg", "-y", "-v", "error",
            *inputs,
            "-filter_complex", ";".join(filters),
            "-map", "[vout]",
            "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p",
            str(stitched_video),
        ])

    out_path = Path(manifest["output"]).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    audio = manifest.get("audio") or {}
    if audio.get("sound"):
        # The sound engine: voice, music, effects and places from sound.json, licence check, credits. Stops when a licence is missing.
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sound"))
        import sound as sound_engine
        made = sound_engine.make(str(Path(audio["sound"]).resolve()), video=str(stitched_video), draft=bool(audio.get("draft")))
        shutil.copyfile(made, out_path)
        shutil.copyfile(Path(made).parent / "rights.md", out_path.with_name(out_path.stem + "_sound_rights.md"))
        shutil.copyfile(Path(made).parent / "credits.txt", out_path.with_name(out_path.stem + "_credits.txt"))
        print(f"[OK] Master episode assembled -> {out_path} ({probe_duration(out_path):.2f}s)")
        return out_path
    vo = audio.get("voiceover")
    music = audio.get("music")
    music_vol = float(audio.get("music_volume", 0.14))

    if vo and music and Path(vo).exists() and Path(music).exists():
        # Clean asplit sidechain ducking + broadcast loudness mastering
        fc = (
            "[1:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit=2[vo_sc][vo_mix];"
            f"[2:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={music_vol:.3f}[bg];"
            "[bg][vo_sc]sidechaincompress=threshold=0.03:ratio=6:attack=25:release=320[bg_duck];"
            "[vo_mix][bg_duck]amix=inputs=2:duration=first:dropout_transition=2,"
            "loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
        )
        run_cmd([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(stitched_video),
            "-i", str(Path(vo).resolve()),
            "-stream_loop", "-1", "-i", str(Path(music).resolve()),
            "-filter_complex", fc,
            "-map", "0:v:0", "-map", "[aout]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart",
            str(out_path),
        ])
    elif vo and Path(vo).exists():
        run_cmd([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(stitched_video),
            "-i", str(Path(vo).resolve()),
            "-map", "0:v:0", "-map", "1:a:0",
            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart",
            str(out_path),
        ])
    else:
        run_cmd([
            "ffmpeg", "-y", "-v", "error",
            "-i", str(stitched_video),
            "-c", "copy", "-movflags", "+faststart",
            str(out_path),
        ])

    print(f"[OK] Master episode assembled -> {out_path} ({probe_duration(out_path):.2f}s)")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Onuronon Multi-Scene Production Batch Orchestrator (default 16:9; native 9:16 only on explicit command).")
    ap.add_argument("--manifest", required=True, help="Path to episode_manifest.json")
    ap.add_argument("--only", help="Comma-separated scene IDs to process (optional)")
    ap.add_argument("--render", action="store_true", help="Render selected scenes")
    ap.add_argument("--qa", action="store_true", help="Extract >=960px high-res Gate-3 verification frames")
    ap.add_argument("--qa-width", type=int, default=1280, help="Audit PNG width (must be >= 960)")
    ap.add_argument("--assemble", action="store_true", help="Normalize, stitch, and master final episode MP4")
    ap.add_argument(
        "--format",
        default="16:9",
        choices=["16:9", "9:16"],
        help="Native output aspect ratio (default 16:9 = 1920x1080; 9:16 = 1080x1920 ONLY for natively composed vertical scenes).",
    )
    args = ap.parse_args()

    if args.qa_width < 960:
        raise ValueError("--qa-width must be >= 960px per Mandatory 7-Point Verification Gate.")

    manifest_path = Path(args.manifest).resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if args.format == "9:16":
        manifest.setdefault("width", 1080)
        manifest.setdefault("height", 1920)
    else:
        manifest.setdefault("width", 1920)
        manifest.setdefault("height", 1080)
    work_dir = manifest_path.parent / "_batch_build"
    qa_dir = work_dir / "qa_frames"
    fps = int(manifest.get("fps", 30))
    env = build_env()

    only_set = set(s.strip() for s in args.only.split(",")) if args.only else None
    scenes = manifest.get("scenes", [])
    resolved_clips = []

    for sc in scenes:
        sid = sc["id"]
        selected = only_set is None or sid in only_set
        expected_render = work_dir / "renders" / f"{sid}.mp4"

        if selected and args.render:
            clip_path = render_scene(sc, work_dir, fps, env)
        elif sc["type"] == "clip":
            clip_path = Path(sc["path"]).resolve()
        elif expected_render.exists():
            clip_path = expected_render
        else:
            clip_path = None

        if selected and args.qa and clip_path and clip_path.exists():
            frames = extract_qa_frames(clip_path, qa_dir, sid, args.qa_width)
            print(f"[QA] {sid} ({sc.get('tier', sc['type'])}) -> {len(frames)} high-res frames in {qa_dir}")
            oracle = Path(__file__).resolve().parent / "audit_motion_quality.py"
            if oracle.exists():
                subprocess.run([sys.executable, str(oracle), "--video", str(clip_path), "--mode", sc.get("oracle_mode", "mograph")], check=False)

        if clip_path and clip_path.exists():
            resolved_clips.append((sid, clip_path))

    if args.assemble:
        if len(resolved_clips) != len(scenes):
            missing = [s["id"] for s in scenes if s["id"] not in {c[0] for c in resolved_clips}]
            raise RuntimeError(f"Cannot assemble — missing rendered clips for scenes: {missing}")
        normalize_and_assemble(manifest, resolved_clips, work_dir)


if __name__ == "__main__":
    main()
