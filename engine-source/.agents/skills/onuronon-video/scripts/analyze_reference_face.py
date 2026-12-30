#!/usr/bin/env python3
"""
Onuronon Real-Photo 468-Point 3D Face-Mesh Sculptor & Turnaround Analyzer (v2.0)
================================================================================
Takes ANY real photograph (historical archival photo downloaded via `scout_media.py`
or user-provided portrait photo) and runs:
  1. MediaPipe Face Landmarker (478 exact 3D facial landmarks: 468 face mesh + 10 iris)
     to extract true biometric facial geometry (`dna.faceGeometry`):
     - `skullWidthScale`, `jawWidthScale`, `chinLengthScale`
     - `eyeSpacingScale`, `eyeAspectScale`
     - `browArchScale`, `browHeightOffset`
     - `noseLengthScale`, `noseProtrusionScale`
     - `mouthWidthScale`, `lipFullnessScale`
     - Exact normalized 17-point jawline contour for archival provenance!
  2. Automatic OpenCV fallback for stylized paintings/low-res sketches.
  3. Sepia/B&W-aware cel-shaded 2D graphic-novel palette + hair/facial-hair/glasses
     classification + Standardized 5-Angle Turnaround Data Sheet (`<id>_turnaround.js`).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, Optional, Tuple

import cv2
import numpy as np

MODEL_PATH = Path(__file__).resolve().parent.parent / "assets" / "models" / "face_landmarker.task"


def rgb_to_hex(rgb: Tuple[float, float, float]) -> str:
    r, g, b = [int(np.clip(round(v), 0, 255)) for v in rgb]
    return f"#{r:02x}{g:02x}{b:02x}"


def scale_rgb(rgb: Tuple[float, float, float], factor: float) -> Tuple[float, float, float]:
    return tuple(float(np.clip(v * factor, 0, 255)) for v in rgb)


def is_monochrome_image(bgr: np.ndarray) -> bool:
    """Detect B&W or sepia/warm-tinted historical archival photographs accurately."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    mean_sat = float(np.mean(hsv[:, :, 1]))
    lit = hsv[:, :, 2] > 35
    std_hue = float(np.std(hsv[:, :, 0][lit])) if np.any(lit) else 0.0
    return mean_sat < 42.0 or std_hue < 15.0


def extract_mediapipe_468_geometry(rgb_u8: np.ndarray) -> Optional[Dict]:
    """Run MediaPipe Face Landmarker (478 3D landmarks) to extract exact facial sculpture ratios."""
    if not MODEL_PATH.exists():
        return None
    try:
        import mediapipe as mp
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision
    except Exception:
        return None

    h, w = rgb_u8.shape[:2]
    base_opts = mp_python.BaseOptions(model_asset_path=str(MODEL_PATH))
    opts = vision.FaceLandmarkerOptions(
        base_options=base_opts,
        running_mode=vision.RunningMode.IMAGE,
        num_faces=1,
        min_face_detection_confidence=0.35,
        min_face_presence_confidence=0.35,
    )
    with vision.FaceLandmarker.create_from_options(opts) as detector:
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb_u8))
        res = detector.detect(mp_img)

    if not res.face_landmarks:
        return None

    lms = res.face_landmarks[0]

    def pt(idx: int) -> np.ndarray:
        lm = lms[idx]
        return np.array([lm.x * w, lm.y * h, lm.z * w], dtype=np.float32)

    def dist2(i: int, j: int) -> float:
        return float(np.linalg.norm(pt(i)[:2] - pt(j)[:2]))

    # Canonical MediaPipe FaceMesh biometric landmarks
    forehead = pt(10)
    chin = pt(152)
    cheek_l, cheek_r = pt(234), pt(454)
    jaw_l, jaw_r = pt(172), pt(397)

    face_h = max(10.0, float(np.linalg.norm(chin[:2] - forehead[:2])))
    cheek_w = max(10.0, float(np.linalg.norm(cheek_r[:2] - cheek_l[:2])))
    jaw_w = max(10.0, float(np.linalg.norm(jaw_r[:2] - jaw_l[:2])))

    # Eyes (left: 33..133, 159..145; right: 362..263, 386..374)
    eye_l_c = 0.5 * (pt(33) + pt(133))
    eye_r_c = 0.5 * (pt(362) + pt(263))
    inter_ocular = float(np.linalg.norm(eye_r_c[:2] - eye_l_c[:2]))
    eye_w_avg = 0.5 * (dist2(33, 133) + dist2(362, 263))
    eye_h_avg = 0.5 * (dist2(159, 145) + dist2(386, 374))
    eye_aspect = eye_h_avg / max(1.0, eye_w_avg)

    # Brows (105 left arch apex, 334 right arch apex vs eye tops 159, 386)
    brow_gap = 0.5 * ((pt(159)[1] - pt(105)[1]) + (pt(386)[1] - pt(334)[1]))
    brow_arch_l = (0.5 * (pt(70)[1] + pt(107)[1])) - pt(105)[1]
    brow_arch_r = (0.5 * (pt(300)[1] + pt(336)[1])) - pt(334)[1]
    brow_arch_norm = 0.5 * (brow_arch_l + brow_arch_r) / max(1.0, eye_w_avg)

    # Nose (168 bridge between eyes, 1 nose tip, 2 subnasale)
    nose_len = float(pt(1)[1] - pt(168)[1])
    nose_z_protrude = float(pt(168)[2] - pt(1)[2])  # positive when tip projects toward camera

    # Mouth (61..291 corners, 0 upper vermilion, 17 lower vermilion)
    mouth_w = dist2(61, 291)
    lip_h = dist2(0, 17)

    # Bounding box from all 468 landmarks for downstream hair/skin/mustache sampling
    xs = [lm.x * w for lm in lms]
    ys = [lm.y * h for lm in lms]
    fx = int(max(0, min(xs)))
    fy = int(max(0, min(ys)))
    fw = int(min(w - fx, max(xs) - min(xs)))
    fh = int(min(h - fy, max(ys) - min(ys)))

    # Exact landmark-anchored philtrum (between nose base 2 and upper lip 0) & cheek patches
    p_x0 = int(np.clip(min(pt(61)[0], pt(291)[0]), 0, w - 2))
    p_x1 = int(np.clip(max(pt(61)[0], pt(291)[0]), p_x0 + 2, w))
    p_y0 = int(np.clip(pt(2)[1], 0, h - 2))
    p_y1 = int(np.clip(pt(0)[1] + 0.03 * face_h, p_y0 + 2, h))
    philtrum_box = (p_x0, p_y0, p_x1, p_y1)

    # Jawline 17-point normalized silhouette contour
    jaw_indices = [234, 93, 132, 58, 172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397, 288, 361, 323, 454]
    cx_m = 0.5 * (cheek_l[0] + cheek_r[0])
    cy_m = forehead[1]
    jaw_contour = [
        [round(float((pt(idx)[0] - cx_m) / max(1.0, cheek_w)), 3),
         round(float((pt(idx)[1] - cy_m) / max(1.0, face_h)), 3)]
        for idx in jaw_indices
    ]

    # Map measured biometric ratios relative to Loomis average human canon into safe [0.80..1.25] sculpture scalars!
    skull_scale = float(np.clip((cheek_w / face_h) / 0.78, 0.85, 1.18))
    jaw_scale = float(np.clip((jaw_w / cheek_w) / 0.78, 0.80, 1.22))
    chin_len_scale = float(np.clip(((chin[1] - pt(17)[1]) / face_h) / 0.16, 0.84, 1.20))
    eye_spacing_scale = float(np.clip((inter_ocular / cheek_w) / 0.45, 0.84, 1.20))
    eye_aspect_scale = float(np.clip(eye_aspect / 0.30, 0.78, 1.26))
    brow_height_offset = float(np.clip(-((brow_gap / face_h) - 0.085) * 0.65, -0.055, 0.055))
    brow_arch_scale = float(np.clip(1.0 + (brow_arch_norm - 0.12) * 2.2, 0.72, 1.42))
    nose_len_scale = float(np.clip((nose_len / face_h) / 0.33, 0.84, 1.20))
    nose_pro_scale = float(np.clip((nose_z_protrude / cheek_w) / 0.16, 0.80, 1.30))
    mouth_w_scale = float(np.clip((mouth_w / cheek_w) / 0.38, 0.82, 1.22))
    lip_full_scale = float(np.clip((lip_h / max(1.0, mouth_w)) / 0.28, 0.76, 1.34))

    return {
        "bbox": (fx, fy, fw, fh),
        "philtrumBox": philtrum_box,
        "landmarkCount": len(lms),
        "mouthAnchorFrac": [
            round(float((0.5 * (pt(61)[0] + pt(291)[0])) / max(1.0, w)), 4),
            round(float((0.5 * (pt(13)[1] + pt(14)[1])) / max(1.0, h)), 4),
        ],
        "eyeCenterFrac": [
            round(float((0.5 * (eye_l_c[0] + eye_r_c[0])) / max(1.0, w)), 4),
            round(float((0.5 * (eye_l_c[1] + eye_r_c[1])) / max(1.0, h)), 4),
        ],
        "faceGeometry": {
            "source": "mediapipe_468_3d_landmarker",
            "skullWidthScale": round(skull_scale, 3),
            "jawWidthScale": round(jaw_scale, 3),
            "chinLengthScale": round(chin_len_scale, 3),
            "eyeSpacingScale": round(eye_spacing_scale, 3),
            "eyeAspectScale": round(eye_aspect_scale, 3),
            "browHeightOffset": round(brow_height_offset, 4),
            "browArchScale": round(brow_arch_scale, 3),
            "noseLengthScale": round(nose_len_scale, 3),
            "noseProtrusionScale": round(nose_pro_scale, 3),
            "mouthWidthScale": round(mouth_w_scale, 3),
            "lipFullnessScale": round(lip_full_scale, 3),
            "jawContourNormalized": jaw_contour,
        },
    }


def analyze_portrait(img_path: Path, char_id: str, gender: str = "auto", outfit: str = "auto") -> Dict:
    bgr = cv2.imread(str(img_path))
    if bgr is None:
        raise FileNotFoundError(f"Could not read image: {img_path}")
    h, w = bgr.shape[:2]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    rgb_u8 = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    rgb = rgb_u8.astype(np.float32)
    mono = is_monochrome_image(bgr)

    # 1. Primary: MediaPipe 478-Point 3D Face Landmarker (Exact Biometric Sculptor!)
    mp_res = extract_mediapipe_468_geometry(rgb_u8)
    detected = False
    face_geometry = None
    eye_spacing_scale = 1.0

    if mp_res is not None:
        fx, fy, fw, fh = mp_res["bbox"]
        face_geometry = mp_res["faceGeometry"]
        eye_spacing_scale = face_geometry["eyeSpacingScale"]
        detected = True
    else:
        # Fallback: OpenCV Cascade or Portrait Luminance Detector
        if hasattr(cv2, "CascadeClassifier"):
            face_cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
            faces = face_cas.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(int(w * 0.14), int(h * 0.14)))
            if len(faces) > 0:
                fx, fy, fw, fh = sorted(faces, key=lambda b: b[2] * b[3], reverse=True)[0]
                detected = True
        if not detected:
            blur = cv2.GaussianBlur(gray.astype(np.float32), (0, 0), sigmaX=max(5.0, w * 0.03))
            roi_y0, roi_y1 = int(h * 0.10), int(h * 0.68)
            roi_x0, roi_x1 = int(w * 0.18), int(w * 0.82)
            sub = blur[roi_y0:roi_y1, roi_x0:roi_x1]
            py, px = np.unravel_index(int(np.argmax(sub)), sub.shape)
            cx_f, cy_f = roi_x0 + px, roi_y0 + py
            fw = int(min(w * 0.52, h * 0.44))
            fh = int(fw * 1.16)
            fx = int(np.clip(cx_f - fw * 0.5, 0, max(0, w - fw)))
            fy = int(np.clip(cy_f - fh * 0.44, 0, max(0, h - fh)))
            detected = True

    face_gray = gray[fy:fy + fh, fx:fx + fw]
    face_rgb = rgb[fy:fy + fh, fx:fx + fw]

    # 2. Glasses detection (Canny ring density across eye band vs cheek band)
    edges = cv2.Canny(face_gray, 70, 170)
    eye_band = edges[int(fh * 0.28):int(fh * 0.50), int(fw * 0.14):int(fw * 0.86)]
    cheek_band = edges[int(fh * 0.55):int(fh * 0.72), int(fw * 0.22):int(fw * 0.78)]
    eye_edge_density = float(np.mean(eye_band > 0)) if eye_band.size else 0.0
    cheek_edge_density = float(np.mean(cheek_band > 0)) if cheek_band.size else 0.01
    has_glasses = (eye_edge_density > 0.24) and (eye_edge_density > cheek_edge_density * 2.8)

    # 3. Facial Hair (Mustache / Beard) texture analysis (exact MediaPipe philtrum box when available!)
    if mp_res is not None and "philtrumBox" in mp_res:
        px0, py0, px1, py1 = mp_res["philtrumBox"]
        philtrum_patch = gray[py0:py1, px0:px1]
    else:
        philtrum_patch = face_gray[int(fh * 0.64):int(fh * 0.78), int(fw * 0.30):int(fw * 0.70)]
    cheek_patch_g = face_gray[int(fh * 0.44):int(fh * 0.60), int(fw * 0.18):int(fw * 0.40)]
    chin_patch = face_gray[int(fh * 0.84):int(fh * 0.98), int(fw * 0.32):int(fw * 0.68)]
    philtrum_grad = float(np.std(philtrum_patch)) if philtrum_patch.size else 0.0
    philtrum_mean = float(np.mean(philtrum_patch)) if philtrum_patch.size else 128.0
    cheek_grad = float(np.std(cheek_patch_g)) if cheek_patch_g.size else 10.0
    cheek_mean = float(np.mean(cheek_patch_g)) if cheek_patch_g.size else 128.0
    chin_grad = float(np.std(chin_patch)) if chin_patch.size else 0.0
    facial_hair = "none"
    if (philtrum_grad > cheek_grad * 1.18 and philtrum_grad > 18.0) or (cheek_mean - philtrum_mean > 18.0 and philtrum_grad > 16.0):
        facial_hair = "mustache"
        if chin_grad > cheek_grad * 1.45 and chin_grad > 28.0:
            facial_hair = "beard"
    if facial_hair == "beard" and chin_grad < philtrum_grad * 1.25:
        facial_hair = "mustache"

    # 4. Hair Luminance, Color & Volume Analysis (excluding dark backdrop < 48!)
    hair_top = rgb[max(0, fy - int(fh * 0.34)):max(1, fy + int(fh * 0.04)), max(0, fx - int(fw * 0.18)):min(w, fx + int(fw * 1.18))]
    hair_sides = rgb[fy:min(h, fy + int(fh * 0.72)), max(0, fx - int(fw * 0.32)):max(1, fx)]
    ht_lum = np.mean(hair_top, axis=-1) if hair_top.size else np.array([90.0])
    fg_hair = ht_lum[ht_lum > 48.0]
    hair_lum = float(np.percentile(fg_hair, 72)) if fg_hair.size > 30 else float(np.mean(ht_lum))
    side_hair_variance = float(np.std(hair_sides)) if hair_sides.size else 15.0

    if hair_lum > 142.0 and side_hair_variance > 26.0:
        hair_style = "einstein_wild"
    elif side_hair_variance > 32.0 and gender == "female":
        hair_style = "victorian_bun"
    elif side_hair_variance > 28.0:
        hair_style = "scholar_locks"
    else:
        hair_style = "sleek_bob" if gender == "female" else "modern_short"

    # 5. Extract Cel-Shaded 2D Palette (sepia/B&W aware!)
    cheek_rgb = face_rgb[int(fh * 0.48):int(fh * 0.65), int(fw * 0.24):int(fw * 0.46)]
    if mono or cheek_rgb.size == 0:
        skin_light, skin_mid, skin_shadow = (241, 199, 166), (215, 160, 125), (165, 111, 81)
        if hair_lum > 145.0:
            hair_light, hair_mid, hair_dark = (228, 230, 234), (184, 190, 200), (126, 133, 146)
        elif hair_lum > 95.0:
            hair_light, hair_mid, hair_dark = (142, 102, 66), (94, 63, 38), (48, 30, 18)
        else:
            hair_light, hair_mid, hair_dark = (88, 62, 46), (52, 35, 25), (24, 16, 12)
        coat_light, coat_mid, coat_dark = (85, 80, 74), (60, 56, 52), (35, 32, 30)
    else:
        med_skin = tuple(np.median(cheek_rgb.reshape(-1, 3), axis=0).tolist())
        skin_light = scale_rgb(med_skin, 1.08)
        skin_mid = scale_rgb(med_skin, 0.92)
        skin_shadow = scale_rgb(med_skin, 0.72)
        med_hair = tuple(np.median(hair_top.reshape(-1, 3), axis=0).tolist()) if hair_top.size else (70, 48, 34)
        hair_light = scale_rgb(med_hair, 1.28)
        hair_mid = med_hair
        hair_dark = scale_rgb(med_hair, 0.58)
        torso_roi = rgb[min(h - 1, fy + fh):min(h, fy + int(fh * 1.65)), max(0, fx):min(w, fx + fw)]
        med_coat = tuple(np.median(torso_roi.reshape(-1, 3), axis=0).tolist()) if torso_roi.size else (58, 52, 48)
        coat_light = scale_rgb(med_coat, 1.24)
        coat_mid = med_coat
        coat_dark = scale_rgb(med_coat, 0.62)

    final_gender = "male" if (gender == "auto" and facial_hair != "none") else ("male" if gender == "auto" else gender)
    final_outfit = outfit if outfit != "auto" else ("victorian_blouse" if final_gender == "female" else "modern_blazer")
    skull_width_scale = (
        face_geometry["skullWidthScale"] if face_geometry
        else float(np.clip((fw / max(1.0, float(fh))) / 0.96, 0.90, 1.12))
    )

    dna = {
        "id": char_id,
        "name": char_id.replace("_", " ").title(),
        "sourcePhoto": str(img_path),
        "faceDetectedByCV": detected,
        "mediapipe468Active": face_geometry is not None,
        "landmarkCount": mp_res["landmarkCount"] if mp_res else 0,
        "sourceIsMonochrome": mono,
        "gender": final_gender,
        "hairStyle": hair_style,
        "facialHair": facial_hair,
        "glasses": "round" if has_glasses else False,
        "outfit": final_outfit,
        "noseProfile": "aquiline" if (face_geometry and face_geometry["noseProtrusionScale"] > 1.03) or final_gender == "male" else "refined",
        "faceGeometry": face_geometry or {
            "source": "opencv_bbox_fallback",
            "skullWidthScale": round(skull_width_scale, 3),
            "jawWidthScale": 1.0,
            "chinLengthScale": 1.0,
            "eyeSpacingScale": round(eye_spacing_scale, 3),
            "eyeAspectScale": 1.0,
            "browHeightOffset": 0.0,
            "browArchScale": 1.0,
            "noseLengthScale": 1.0,
            "noseProtrusionScale": 1.0,
            "mouthWidthScale": 1.0,
            "lipFullnessScale": 1.0,
        },
        "faceMetrics": {
            "skullWidthScale": round(skull_width_scale, 3),
            "eyeSpacingScale": round(eye_spacing_scale, 3),
            "hairLuminance": round(hair_lum, 1),
            "eyeEdgeDensity": round(eye_edge_density, 3),
            "philtrumTexture": round(philtrum_grad, 1),
        },
        "palette": {
            "skinLight": rgb_to_hex(skin_light),
            "skinMid": rgb_to_hex(skin_mid),
            "skinShadow": rgb_to_hex(skin_shadow),
            "hairLight": rgb_to_hex(hair_light),
            "hairMid": rgb_to_hex(hair_mid),
            "hairDark": rgb_to_hex(hair_dark),
            "coatLight": rgb_to_hex(coat_light),
            "coatMid": rgb_to_hex(coat_mid),
            "coatDark": rgb_to_hex(coat_dark),
            "vestColor": rgb_to_hex(scale_rgb(coat_mid, 0.85)),
            "shirtColor": "#f0ece4",
            "cuffShadow": "#bdb7ad",
            "pantColor": rgb_to_hex(scale_rgb(coat_mid, 0.80)),
            "stockingColor": "#46403c",
            "bootColor": "#1b1715",
            "accentColor": "#8c4238" if final_gender == "male" else "#d9ccb4",
            "lipUpper": "#9c5c50",
            "lipLower": "#c58174",
            "irisColor": "#453a32",
            "ink": "#171312",
        },
    }

    return {
        "id": char_id,
        "dna": dna,
        "angles": {
            "side_left":           {"yaw": -1.00, "label": "Left Profile (-90°)"},
            "three_quarter_left":  {"yaw": -0.52, "label": "Left 3/4 (-45°)"},
            "front":               {"yaw":  0.00, "label": "Front View (0°)"},
            "three_quarter_right": {"yaw":  0.52, "label": "Right 3/4 (+45°)"},
            "side_right":          {"yaw":  1.00, "label": "Right Profile (+90°)"},
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Analyze a real portrait photo via MediaPipe 468-pt 3D FaceMesh into 2D Character DNA + 5-Angle Turnaround Sheet.")
    ap.add_argument("--photo", required=True, help="Path to real reference photograph (JPG/PNG)")
    ap.add_argument("--id", required=True, help="Character ID (e.g. albert_einstein_1921)")
    ap.add_argument("--gender", default="auto", choices=["auto", "male", "female"])
    ap.add_argument("--outfit", default="auto", choices=["auto", "scholar_coat", "victorian_blouse", "lab_coat", "modern_blazer"])
    ap.add_argument("--out-dir", required=True, help="Output directory for <id>_dna.json and <id>_turnaround.js")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet = analyze_portrait(Path(args.photo), args.id, gender=args.gender, outfit=args.outfit)

    json_path = out_dir / f"{args.id}_dna.json"
    js_path = out_dir / f"{args.id}_turnaround.js"
    json_path.write_text(json.dumps(sheet, indent=2), encoding="utf-8")
    js_path.write_text(
        f"// Auto-generated 468-Point Biometric 5-Angle Character Turnaround Data Sheet\n"
        f"window.ONURONON_TURNAROUND_SHEETS = window.ONURONON_TURNAROUND_SHEETS || {{}};\n"
        f"window.ONURONON_TURNAROUND_SHEETS[{json.dumps(args.id)}] = {json.dumps(sheet)};\n",
        encoding="utf-8",
    )
    d = sheet["dna"]
    fg = d["faceGeometry"]
    print(f"[face-468] {args.id}: mp468={d['mediapipe468Active']} ({d['landmarkCount']} pts) mono={d['sourceIsMonochrome']} "
          f"hair={d['hairStyle']} facialHair={d['facialHair']} glasses={d['glasses']}")
    print(f"[face-468] Geometry: skull={fg['skullWidthScale']} jaw={fg['jawWidthScale']} eyeSp={fg['eyeSpacingScale']} "
          f"browArch={fg['browArchScale']} nosePro={fg['noseProtrusionScale']} mouthW={fg['mouthWidthScale']}")
    print(f"[face-468] Wrote {json_path} & {js_path}")


if __name__ == "__main__":
    main()
