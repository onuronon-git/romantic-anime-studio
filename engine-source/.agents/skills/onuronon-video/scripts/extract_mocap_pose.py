#!/usr/bin/env python3
"""
Onuronon Video-to-2D Motion Capture Retargeter (`MediaPipe Pose` -> GlobalCharacter) (v1.0)
===========================================================================================
Extracts real human motion from ANY reference video clip (MP4/MOV/WEBM recorded on a
phone, webcam, or stock lecture footage) using MediaPipe 33-point 3D Pose Landmarker,
smooths joint trajectories with a zero-phase Savitzky-Golay filter, and retargets
every frame directly into `OnurononGlobalCharacter` Loomis `H = 100` rig channels:
  - `yaw` (-1..+1 continuous body/head turn from 3D shoulder depth & nose azimuth)
  - `pitch` & `headRot` (natural head tilt and nod cadence)
  - `torsoLean` (real spine lean from hip midpoint to shoulder midpoint)
  - `rHand: {x, y}` & `lHand: {x, y}` (real wrist trajectories relative to shoulder)
  - `hipDx`, `hipDy`, `rFoot`, `lFoot` (optional full-body stride & weight shifts)

Outputs `<name>_mocap.json` and `<name>_mocap.js` (`window.ONURONON_MOCAP["<name>"]`).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

import cv2
import numpy as np
from scipy.signal import savgol_filter

MODEL_PATH = Path(__file__).resolve().parent.parent / "assets" / "models" / "pose_landmarker_lite.task"


def smooth_series(vals: List[float], win: int = 7, poly: int = 2) -> List[float]:
    arr = np.array(vals, dtype=np.float32)
    n = len(arr)
    if n < 5:
        return [float(x) for x in arr]
    w = min(win, n if n % 2 == 1 else n - 1)
    if w < 3:
        return [float(x) for x in arr]
    p = min(poly, w - 1)
    return [float(x) for x in savgol_filter(arr, w, p)]


def extract_pose_from_video(video_path: Path, target_fps: float = 24.0, max_seconds: float = 20.0) -> Dict:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Pose model missing at {MODEL_PATH}")

    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise FileNotFoundError(f"Could not open video: {video_path}")

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    step = max(1, int(round(src_fps / max(1.0, target_fps))))

    base_opts = mp_python.BaseOptions(model_asset_path=str(MODEL_PATH))
    opts = vision.PoseLandmarkerOptions(
        base_options=base_opts,
        running_mode=vision.RunningMode.IMAGE,
        num_poses=1,
        min_pose_detection_confidence=0.35,
        min_pose_presence_confidence=0.35,
    )

    raw_frames: List[Dict] = []
    frame_idx = 0
    last_valid = None

    with vision.PoseLandmarker.create_from_options(opts) as detector:
        while True:
            ok, bgr = cap.read()
            if not ok:
                break
            t_sec = frame_idx / src_fps
            if t_sec > max_seconds:
                break
            if frame_idx % step != 0:
                frame_idx += 1
                continue
            frame_idx += 1

            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
            res = detector.detect(mp_img)

            if not res.pose_landmarks:
                if last_valid is not None:
                    c = dict(last_valid)
                    c["t"] = round(t_sec, 4)
                    raw_frames.append(c)
                continue

            lms = res.pose_landmarks[0]
            # Scale factor converting normalized image units into Loomis H=100 space:
            # Anatomical human torso height (shoulder midpoint -> hip midpoint) = ~2.02 H = 202px!
            sh_l = np.array([lms[11].x, lms[11].y, lms[11].z])
            sh_r = np.array([lms[12].x, lms[12].y, lms[12].z])
            hip_l = np.array([lms[23].x, lms[23].y, lms[23].z])
            hip_r = np.array([lms[24].x, lms[24].y, lms[24].z])
            wr_l = np.array([lms[15].x, lms[15].y, lms[15].z])
            wr_r = np.array([lms[16].x, lms[16].y, lms[16].z])
            nose = np.array([lms[0].x, lms[0].y, lms[0].z])
            ear_l = np.array([lms[7].x, lms[7].y, lms[7].z])
            ear_r = np.array([lms[8].x, lms[8].y, lms[8].z])

            sh_mid = 0.5 * (sh_l + sh_r)
            hip_mid = 0.5 * (hip_l + hip_r)
            ear_mid = 0.5 * (ear_l + ear_r)
            torso_px = max(0.06, float(np.linalg.norm(hip_mid[:2] - sh_mid[:2])))
            scale_to_H100 = 202.0 / torso_px

            # Yaw (-1 left .. 0 front .. +1 right) from nose X offset relative to ears/shoulders + shoulder 3D twist
            sh_span = max(0.04, abs(float(sh_r[0] - sh_l[0])))
            nose_az = float(np.clip((nose[0] - ear_mid[0]) / max(0.03, sh_span * 0.42), -1.0, 1.0))
            sh_twist = float(np.clip((sh_l[2] - sh_r[2]) * 2.2, -1.0, 1.0))
            yaw = float(np.clip(0.65 * nose_az + 0.35 * sh_twist, -0.96, 0.96))
            sign = -1.0 if yaw < -0.02 else 1.0

            # Spine lean (degrees) and head pitch/tilt
            lean_rad = np.arctan2((sh_mid[0] - hip_mid[0]) * sign, max(0.05, hip_mid[1] - sh_mid[1]))
            torso_lean = float(np.clip(np.degrees(lean_rad), -18.0, 22.0))
            head_rot = float(np.clip((nose[1] - ear_mid[1]) * scale_to_H100 * 0.28, -16.0, 18.0))
            pitch = float(np.clip((nose[1] - ear_mid[1]) / max(0.05, torso_px * 0.35), -0.65, 0.65))

            # Wrist targets relative to each shoulder in Loomis H=100 space (flipped into facing +X!)
            rh_x = float(np.clip((wr_r[0] - sh_r[0]) * scale_to_H100 * sign, -120.0, 235.0))
            rh_y = float(np.clip((wr_r[1] - sh_r[1]) * scale_to_H100, -140.0, 235.0))
            lh_x = float(np.clip((wr_l[0] - sh_l[0]) * scale_to_H100 * sign, -120.0, 235.0))
            lh_y = float(np.clip((wr_l[1] - sh_l[1]) * scale_to_H100, -140.0, 235.0))

            frame_rec = {
                "t": round(t_sec, 4),
                "yaw": yaw,
                "pitch": pitch,
                "torsoLean": torso_lean,
                "headRot": head_rot,
                "rHandX": rh_x,
                "rHandY": rh_y,
                "lHandX": lh_x,
                "lHandY": lh_y,
            }
            raw_frames.append(frame_rec)
            last_valid = frame_rec

    cap.release()
    if not raw_frames:
        raise RuntimeError(f"MediaPipe Pose detected 0 frames with a human pose in {video_path}")

    # Zero-phase Savitzky-Golay smoothing across all extracted channels!
    keys = ["yaw", "pitch", "torsoLean", "headRot", "rHandX", "rHandY", "lHandX", "lHandY"]
    smoothed = {k: smooth_series([f[k] for f in raw_frames], win=7, poly=2) for k in keys}

    frames_out = []
    for i, f in enumerate(raw_frames):
        frames_out.append({
            "t": f["t"],
            "yaw": round(smoothed["yaw"][i], 3),
            "pitch": round(smoothed["pitch"][i], 3),
            "torsoLean": round(smoothed["torsoLean"][i], 2),
            "headRot": round(smoothed["headRot"][i], 2),
            "rHand": {"x": round(smoothed["rHandX"][i], 1), "y": round(smoothed["rHandY"][i], 1)},
            "lHand": {"x": round(smoothed["lHandX"][i], 1), "y": round(smoothed["lHandY"][i], 1)},
        })

    return {
        "sourceVideo": str(video_path),
        "extractor": "mediapipe_pose_landmarker_33pt_savgol",
        "fps": round(target_fps, 2),
        "frameCount": len(frames_out),
        "duration": round(frames_out[-1]["t"], 3),
        "frames": frames_out,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Extract MediaPipe 33-point Pose Motion Capture into an Onuronon 2D Rig Track.")
    ap.add_argument("--video", required=True, help="Input reference human video (MP4/MOV/WEBM)")
    ap.add_argument("--name", required=True, help="Track ID (e.g. lecture_gesture_01)")
    ap.add_argument("--out-dir", required=True, help="Output directory for <name>_mocap.json and <name>_mocap.js")
    ap.add_argument("--fps", type=float, default=24.0, help="Target mocap sample rate (default 24fps)")
    ap.add_argument("--max-sec", type=float, default=20.0, help="Max clip duration to process (default 20s)")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    track = extract_pose_from_video(Path(args.video), target_fps=args.fps, max_seconds=args.max_sec)

    json_path = out_dir / f"{args.name}_mocap.json"
    js_path = out_dir / f"{args.name}_mocap.js"
    json_path.write_text(json.dumps(track, indent=2), encoding="utf-8")
    js_path.write_text(
        f"// Auto-generated by Onuronon extract_mocap_pose.py (MediaPipe 33-pt Pose)\n"
        f"window.ONURONON_MOCAP = window.ONURONON_MOCAP || {{}};\n"
        f"window.ONURONON_MOCAP[{json.dumps(args.name)}] = {json.dumps(track)};\n",
        encoding="utf-8",
    )
    print(f"[mocap-pose] Extracted {track['frameCount']} smoothed frames ({track['duration']}s @ {track['fps']}fps)")
    print(f"[mocap-pose] Wrote {json_path} & {js_path}")


if __name__ == "__main__":
    main()
