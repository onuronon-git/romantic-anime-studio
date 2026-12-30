#!/usr/bin/env python3
"""
Path B v2 2D Rig & Triangulated Mesh Deformation Engine (Inochi2D / Live2D-style runtime).
Upgrades for v2 Director Flaw-Fix:
- Defect 1: Axial forearm foreshortening (cuff stays perpendicular), full-scale illustrated hand
            with natural wrist angle, cardigan cloth-pinch overlay fading in on contact.
- Defect 3: 3 blink styles ('natural' downward arc, 'sad_slow' heavy-lidded, 'happy' joyful arc).
- Defect 6: Extended 2.5D head yaw up to +-35 deg with stronger parallax, far-eye compression,
            far-ear occlusion/scale, nose 2.5D profile shift, cohesive temple roots.
- Defect 7: Full expression parameters (eye_wide, brow_shape, blush_amount, tearful_amount,
            furrow_amount, lip_tremble) + 12 illustrated mouths.
- Defect 8: Denser hair meshes with independent side-lock phase, bangs bounce, and strand-tip
            separation wave (no rigid sheet look).
- Defect 12: Upper & lower eyelids track eye_gaze_y smoothly.
"""

import ctypes
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

ROOT = Path("/home/hatch/workspace/romantic-anime/ep1-scene1")
PARTS_MANIFEST = ROOT / "parts_elena_v3" / "parts_manifest.json"
LIBMESH_PATH = ROOT / "src" / "libmesh.so"


def load_libmesh():
    lib = ctypes.CDLL(str(LIBMESH_PATH))
    lib.rasterize_mesh_part.argtypes = [
        ctypes.POINTER(ctypes.c_uint8), ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.c_int,
        ctypes.POINTER(ctypes.c_int32), ctypes.c_int,
        ctypes.POINTER(ctypes.c_float), ctypes.POINTER(ctypes.c_float), ctypes.c_int, ctypes.c_int,
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_float, ctypes.c_int, ctypes.c_int,
    ]
    lib.rasterize_mesh_part.restype = None
    return lib


def build_grid_mesh(ox: float, oy: float, w: float, h: float, nx: int, ny: int):
    xs = np.linspace(ox, ox + w, nx + 1, dtype=np.float32)
    ys = np.linspace(oy, oy + h, ny + 1, dtype=np.float32)
    us = np.linspace(0.0, max(1.0, w - 1.0), nx + 1, dtype=np.float32)
    vs = np.linspace(0.0, max(1.0, h - 1.0), ny + 1, dtype=np.float32)

    verts, uvs, uv_norm = [], [], []
    for j in range(ny + 1):
        vn = j / ny
        for i in range(nx + 1):
            un = i / nx
            verts.append([float(xs[i]), float(ys[j])])
            uvs.append([float(us[i]), float(vs[j])])
            uv_norm.append([float(un), float(vn)])

    tris = []
    stride = nx + 1
    for j in range(ny):
        for i in range(nx):
            v00 = j * stride + i
            v10 = v00 + 1
            v01 = (j + 1) * stride + i
            v11 = v01 + 1
            tris.append([v00, v10, v11])
            tris.append([v00, v11, v01])

    return (
        np.array(verts, dtype=np.float32),
        np.array(uvs, dtype=np.float32),
        np.array(uv_norm, dtype=np.float32),
        np.array(tris, dtype=np.int32),
    )


# Part rig configuration: (z_sort, parent, group, depth_z, grid_nx, grid_ny, extra)
PART_RIG_SPECS = [
    ("hair_back",            10, "head",  "hair_back",  -0.30, 12, 14, {}),
    ("neck",                 20, "torso", "neck",       -0.20,  6,  6, {}),
    ("torso_blouse",         30, "torso", "torso",       0.00,  8, 10, {}),
    ("cardigan",             40, "torso", "torso",       0.05, 10, 12, {}),
    ("cardigan_pinch",       44, "torso", "pinch",       0.08,  6,  6, {"opacity_param": "pinch_opacity"}),
    ("arm_upper",            45, "arm_u", "arm_upper",   0.10,  6,  8, {}),
    ("arm_fore",             94, "arm_f", "arm_fore",    0.15,  6, 10, {}),
    ("hand",                 96, "hand",  "hand",        0.20,  8,  8, {}),
    ("ear_l",                50, "head",  "ear_l",      -0.38,  4,  6, {}),
    ("ear_r",                51, "head",  "ear_r",      -0.38,  4,  6, {}),
    ("face",                 60, "head",  "face",        0.00, 14, 16, {}),
    ("blush_embarrassed",    64, "head",  "blush",       0.32,  8,  6, {"opacity_param": "blush_amount"}),
    ("eye_white_l",          70, "head",  "eye_w_l",     0.54,  8,  5, {"write_mask": "sclera_l"}),
    ("eye_white_r",          71, "head",  "eye_w_r",     0.54,  8,  5, {"write_mask": "sclera_r"}),
    ("eye_iris_l",           72, "head",  "eye_i_l",     0.57,  6,  6, {"use_mask": "sclera_l"}),
    ("eye_iris_r",           73, "head",  "eye_i_r",     0.57,  6,  6, {"use_mask": "sclera_r"}),
    ("eyelid_lower_l",       74, "head",  "lid_lo_l",    0.58,  8,  4, {}),
    ("eyelid_lower_r",       75, "head",  "lid_lo_r",    0.58,  8,  4, {}),
    ("tears_l",              75, "head",  "tears_l",     0.59,  6,  4, {"opacity_param": "tearful_amount"}),
    ("tears_r",              75, "head",  "tears_r",     0.59,  6,  4, {"opacity_param": "tearful_amount"}),
    ("eyelid_upper_l",       76, "head",  "lid_up_l",    0.59,  8,  6, {}),
    ("eyelid_upper_r",       77, "head",  "lid_up_r",    0.59,  8,  6, {}),
    ("brow_furrow",          79, "head",  "furrow",      0.60,  4,  4, {"opacity_param": "furrow_amount"}),
    ("brow_l",               80, "head",  "brow_l",      0.60, 10,  3, {}),
    ("brow_r",               81, "head",  "brow_r",      0.60, 10,  3, {}),
    ("nose",                 82, "head",  "nose",        0.96,  4,  4, {}),
    ("mouth_closed",         85, "head",  "mouth",       0.74,  8,  6, {"viseme": "closed"}),
    ("mouth_rest_sad",       85, "head",  "mouth",       0.74,  8,  6, {"viseme": "rest_sad"}),
    ("mouth_smile_hesitant", 85, "head",  "mouth",       0.74,  8,  6, {"viseme": "smile_hesitant"}),
    ("mouth_AA",             85, "head",  "mouth",       0.74,  8,  6, {"viseme": "AA"}),
    ("mouth_EE",             85, "head",  "mouth",       0.74,  8,  6, {"viseme": "EE"}),
    ("mouth_OO",             85, "head",  "mouth",       0.74,  8,  6, {"viseme": "OO"}),
    ("mouth_FV",             85, "head",  "mouth",       0.74,  8,  6, {"viseme": "FV"}),
    ("mouth_L",              85, "head",  "mouth",       0.74,  8,  6, {"viseme": "L"}),
    ("mouth_surprised",      85, "head",  "mouth",       0.74,  8,  6, {"viseme": "surprised"}),
    ("mouth_angry",          85, "head",  "mouth",       0.74,  8,  6, {"viseme": "angry"}),
    ("mouth_embarrassed",    85, "head",  "mouth",       0.74,  8,  6, {"viseme": "embarrassed"}),
    ("mouth_tearful",        85, "head",  "mouth",       0.74,  8,  6, {"viseme": "tearful"}),
    ("hair_side_l",          90, "head",  "hair_side_l", 0.22,  8, 16, {}),
    ("hair_side_r",          91, "head",  "hair_side_r", 0.22,  8, 16, {}),
    ("hair_front",           95, "head",  "hair_front",  0.38, 12, 10, {}),
    ("hairclip",             98, "head",  "hairclip",    0.46,  4,  4, {}),
]

RIG_PARAMETERS_SPEC = {
    "head_angle_x":      {"min": -35.0, "max": 35.0, "default": 0.0, "unit": "deg", "desc": "2.5D head yaw turn with enhanced parallax, far-eye compression & ear occlusion"},
    "head_angle_y":      {"min": -20.0, "max": 20.0, "default": 0.0, "unit": "deg", "desc": "2.5D head pitch (+down, -up)"},
    "head_tilt":         {"min": -15.0, "max": 15.0, "default": 0.0, "unit": "deg", "desc": "Head Z-roll around neck pivot"},
    "eye_gaze_x":        {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Horizontal iris gaze inside clipped sclera"},
    "eye_gaze_y":        {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Vertical iris gaze + eyelid tracking"},
    "eye_blink_l":       {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Viewer-left eyelid mesh blink closure"},
    "eye_blink_r":       {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Viewer-right eyelid mesh blink closure"},
    "blink_style":       {"type": "enum", "values": ["natural", "sad_slow", "happy"], "default": "natural", "desc": "Blink lash curve shape variant"},
    "eye_wide":          {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Eye opening width (-1 narrowed/angry, +1 wide/surprised)"},
    "brow_raise":        {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Eyebrow vertical raise/lower"},
    "brow_angle":        {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Eyebrow inner-outer tilt (-1 sad/worried, +1 angry/firm)"},
    "brow_shape":        {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Eyebrow mid-arch curvature (+1 surprised arch, -1 angry furrow)"},
    "blush_amount":      {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Embarrassed cheek blush & anime hatch opacity"},
    "tearful_amount":    {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Glossy wet lower-eye sheen + tear bead opacity"},
    "furrow_amount":     {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Brow-knit crease opacity for angry/tense expressions"},
    "lip_tremble":       {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Micro lip quiver for tearful expression"},
    "mouth_viseme":      {"type": "enum", "values": ["closed", "rest_sad", "smile_hesitant", "AA", "EE", "OO", "FV", "L", "surprised", "angry", "embarrassed", "tearful"], "default": "rest_sad"},
    "mouth_open":        {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Mouth vertical mesh stretch + chin jaw drop"},
    "mouth_form":        {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Mouth corner bend (-1 sad, +1 warm smile)"},
    "body_lean":         {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Upper torso bend around waist pivot"},
    "shoulder":          {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Gesture-side shoulder elevation"},
    "arm_gesture":       {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "FK arm raise (hand gently clutches cardigan)"},
    "hair_sway":         {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Primary spring-physics hair sway"},
    "hair_sway_l":       {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Independent viewer-left side lock phase sway"},
    "hair_sway_r":       {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Independent viewer-right side lock phase sway"},
    "hair_sway_back":    {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Independent back hair phase sway"},
    "hair_bangs_bounce": {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Subtle vertical bounce on bangs"},
    "breath":            {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Irregular natural ribcage expansion & subtle head float"},
}


def rot2d(pts: np.ndarray, pivot: Tuple[float, float], angle_rad: float) -> np.ndarray:
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    dx = pts[:, 0] - pivot[0]
    dy = pts[:, 1] - pivot[1]
    out = np.empty_like(pts)
    out[:, 0] = pivot[0] + dx * c - dy * s
    out[:, 1] = pivot[1] + dx * s + dy * c
    return out


class ElenaRig:
    def __init__(self, manifest_path: Path = PARTS_MANIFEST):
        self.manifest = json.loads(manifest_path.read_text())
        self.canvas_w = self.manifest["canvas_w"]
        self.canvas_h = self.manifest["canvas_h"]
        self.lib = load_libmesh()

        self.parts = {}
        self.ordered_names = []
        for name, z_sort, parent, group, depth_z, nx, ny, extra in sorted(PART_RIG_SPECS, key=lambda x: x[1]):
            meta = self.manifest["parts"][name]
            im = Image.open(ROOT / meta["file"]).convert("RGBA")
            tex = np.ascontiguousarray(np.array(im, dtype=np.uint8))
            verts, uvs, uv_norm, tris = build_grid_mesh(
                meta["ox"], meta["oy"], meta["w"], meta["h"], nx, ny
            )
            self.parts[name] = {
                "name": name,
                "file": meta["file"],
                "z_sort": z_sort,
                "parent": parent,
                "group": group,
                "depth_z": depth_z,
                "grid": [nx, ny],
                "ox": meta["ox"],
                "oy": meta["oy"],
                "w": meta["w"],
                "h": meta["h"],
                "extra": extra,
                "tex": tex,
                "verts": verts,
                "uvs": uvs,
                "uv_norm": uv_norm,
                "tris": tris,
            }
            self.ordered_names.append(name)

        default_pivots = {
            "waist": (432.0, 980.0),
            "neck_base": (432.0, 478.0),
            "head": (432.0, 422.0),
            "face_center": (432.0, 295.0),
            "eye_l": (374.0, 290.0),
            "eye_r": (490.0, 290.0),
            "shoulder_r": (622.0, 560.0),
            "elbow_r": (671.0, 810.0),
            "wrist_r": (682.0, 1106.0),
        }
        m_piv = self.manifest.get("pivots", {})
        self.pivots = {k: tuple(m_piv[k]) if k in m_piv else v for k, v in default_pivots.items()}

    def export_rig_json(self, out_path: Path):
        nodes = []
        total_verts = 0
        total_tris = 0
        for name in self.ordered_names:
            p = self.parts[name]
            total_verts += len(p["verts"])
            total_tris += len(p["tris"])
            nodes.append({
                "id": name,
                "type": "Part",
                "parent": p["parent"],
                "z_sort": p["z_sort"],
                "depth_z": p["depth_z"],
                "texture": p["file"],
                "bounds": {"ox": p["ox"], "oy": p["oy"], "w": p["w"], "h": p["h"]},
                "mask": p["extra"],
                "mesh": {
                    "grid": p["grid"],
                    "vertex_count": len(p["verts"]),
                    "triangle_count": len(p["tris"]),
                    "vertices": np.round(p["verts"], 2).tolist(),
                    "uvs": np.round(p["uvs"], 2).tolist(),
                    "triangles": p["tris"].tolist(),
                },
            })

        bindings = [
            {"param": "head_angle_x", "targets": ["hair_*", "ear_*", "face", "eye_*", "eyelid_*", "brow_*", "nose", "mouth_*", "blush_*", "tears_*", "hairclip"], "type": "mesh_2.5d_parallax_35deg_far_eye_compress_ear_occlude"},
            {"param": "head_angle_y", "targets": ["hair_*", "ear_*", "face", "eye_*", "eyelid_*", "brow_*", "nose", "mouth_*"], "type": "mesh_pitch_parallax"},
            {"param": "head_tilt", "targets": ["head_hierarchy"], "type": "pivot_rotate_z", "pivot": list(self.pivots["head"])},
            {"param": "eye_gaze_x", "targets": ["eye_iris_l", "eye_iris_r"], "type": "mesh_translate_x_clipped_to_sclera"},
            {"param": "eye_gaze_y", "targets": ["eye_iris_l", "eye_iris_r", "eyelid_upper_*", "eyelid_lower_*"], "type": "mesh_translate_y_and_lid_follow"},
            {"param": "eye_blink_l", "targets": ["eyelid_upper_l", "eyelid_lower_l", "eye_white_l"], "type": "mesh_lid_closure_variant_arc"},
            {"param": "eye_blink_r", "targets": ["eyelid_upper_r", "eyelid_lower_r", "eye_white_r"], "type": "mesh_lid_closure_variant_arc"},
            {"param": "blink_style", "targets": ["eyelid_upper_*", "eyelid_lower_*"], "type": "enum_natural_sadslow_happy_curve"},
            {"param": "eye_wide", "targets": ["eyelid_upper_*", "eyelid_lower_*", "eye_white_*", "eye_iris_*"], "type": "mesh_expression_eye_openness"},
            {"param": "brow_raise", "targets": ["brow_l", "brow_r"], "type": "mesh_translate_y"},
            {"param": "brow_angle", "targets": ["brow_l", "brow_r"], "type": "mesh_inner_outer_bend"},
            {"param": "brow_shape", "targets": ["brow_l", "brow_r"], "type": "mesh_parabolic_arch_furrow_deform"},
            {"param": "blush_amount", "targets": ["blush_embarrassed"], "type": "opacity_fade"},
            {"param": "tearful_amount", "targets": ["tears_l", "tears_r"], "type": "opacity_fade"},
            {"param": "furrow_amount", "targets": ["brow_furrow"], "type": "opacity_fade"},
            {"param": "mouth_viseme", "targets": ["mouth_*"], "type": "rhubarb_viseme_and_expression_crossfade"},
            {"param": "mouth_open", "targets": ["mouth_*", "face"], "type": "mesh_mouth_stretch_and_chin_jaw_drop"},
            {"param": "mouth_form", "targets": ["mouth_*", "eyelid_lower_*"], "type": "mesh_corner_bend_and_cheek_lift"},
            {"param": "body_lean", "targets": ["torso_blouse", "cardigan", "cardigan_pinch", "neck", "head_hierarchy", "arm_hierarchy"], "type": "quadratic_spine_bend"},
            {"param": "shoulder", "targets": ["cardigan", "arm_upper", "arm_fore", "hand"], "type": "mesh_shoulder_elevation"},
            {"param": "arm_gesture", "targets": ["arm_upper", "arm_fore", "hand", "cardigan_pinch"], "type": "fk_chain_axial_foreshorten_and_cloth_pinch"},
            {"param": "hair_sway", "targets": ["hair_back", "hair_side_l", "hair_side_r", "hair_front"], "type": "multi_phase_spring_pendulum_and_tip_separation"},
            {"param": "breath", "targets": ["torso_blouse", "cardigan", "neck", "head_hierarchy"], "type": "mesh_ribcage_expansion"},
        ]

        rig_doc = {
            "format": "Inochi2D-compatible-puppet-json/v2",
            "runtime": "custom_python_c_mesh_rasterizer (libmesh.so)",
            "character": "Elena",
            "canvas": {"width": self.canvas_w, "height": self.canvas_h},
            "stats": {"part_count": len(nodes), "total_vertices": total_verts, "total_triangles": total_tris},
            "pivots": {k: list(v) for k, v in self.pivots.items()},
            "parameters": RIG_PARAMETERS_SPEC,
            "nodes": nodes,
            "bindings": bindings,
        }
        out_path.write_text(json.dumps(rig_doc, indent=2))
        print(f"Exported rig.json v2: {len(nodes)} parts, {total_verts} vertices, {total_tris} triangles")

    def _torso_offset_at(self, x: np.ndarray, y: np.ndarray, params: dict) -> Tuple[np.ndarray, np.ndarray]:
        lean = float(params.get("body_lean", 0.0))
        breath = float(params.get("breath", 0.0))
        sh = float(params.get("shoulder", 0.0))

        wy = self.pivots["waist"][1]
        t = np.clip((wy - y) / 480.0, 0.0, 1.35)
        dx = lean * 22.0 * (t ** 1.6)
        dy = -abs(lean) * 3.0 * (t ** 1.6)

        chest_w = np.exp(-((y - 610.0) / 170.0) ** 2)
        dx = dx + breath * 3.2 * chest_w * np.clip((x - 432.0) / 180.0, -1.2, 1.2)
        dy = dy - breath * 4.5 * np.clip((wy - y) / 420.0, 0.0, 1.1)

        sh_w = np.clip((x - 500.0) / 130.0, 0.0, 1.0) * np.exp(-((y - 545.0) / 130.0) ** 2)
        dy = dy - sh * 15.0 * sh_w
        dx = dx - sh * 5.5 * sh_w
        return dx, dy

    def deform_part(self, name: str, params: dict) -> np.ndarray:
        p = self.parts[name]
        v = p["verts"].copy()
        uvn = p["uv_norm"]
        group = p["group"]
        depth_z = p["depth_z"]

        # Head yaw normalized to 35 deg (Defect 6: extended 2.5D head turn quality)
        hx = float(params.get("head_angle_x", 0.0)) / 35.0  # -1..+1 at +-35 deg
        hy = float(params.get("head_angle_y", 0.0)) / 20.0
        tilt_rad = math.radians(float(params.get("head_tilt", 0.0)))
        gaze_x = float(params.get("eye_gaze_x", 0.0))
        gaze_y = float(params.get("eye_gaze_y", 0.0))
        blink_l = float(params.get("eye_blink_l", 0.0))
        blink_r = float(params.get("eye_blink_r", 0.0))
        blink_style = str(params.get("blink_style", "natural"))
        eye_wide = float(params.get("eye_wide", 0.0))
        brow_raise = float(params.get("brow_raise", 0.0))
        brow_angle = float(params.get("brow_angle", 0.0))
        brow_shape = float(params.get("brow_shape", 0.0))
        mouth_open = float(params.get("mouth_open", 0.0))
        mouth_form = float(params.get("mouth_form", 0.0))
        lip_tremble = float(params.get("lip_tremble", 0.0))
        hair_sway = float(params.get("hair_sway", 0.0))
        hair_sway_l = float(params.get("hair_sway_l", hair_sway))
        hair_sway_r = float(params.get("hair_sway_r", hair_sway))
        hair_sway_back = float(params.get("hair_sway_back", hair_sway))
        bangs_bounce = float(params.get("hair_bangs_bounce", 0.0))
        arm_g = float(params.get("arm_gesture", 0.0))
        breath = float(params.get("breath", 0.0))

        # --- TORSO, NECK & CARDIGAN PINCH ---
        if group in ("torso", "neck", "pinch"):
            dx, dy = self._torso_offset_at(v[:, 0], v[:, 1], params)
            v[:, 0] += dx
            v[:, 1] += dy
            if group == "neck":
                top_w = np.clip((485.0 - v[:, 1]) / 88.0, 0.0, 1.0)
                v[:, 0] += hx * 6.5 * top_w
            elif group == "pinch":
                # Subtle cloth pull toward fingertips as hand clutches cardigan
                pull = max(0.0, (arm_g - 0.55) / 0.45)
                v[:, 0] -= pull * 3.5 * (uvn[:, 0] - 0.5)
                v[:, 1] -= pull * 4.0 * (uvn[:, 1] - 0.3)
            return v

        # --- GESTURE ARM FK HIERARCHY (Defect 1 fix: NO diagonal cuff shear, full-size hand!) ---
        if group in ("arm_upper", "arm_fore", "hand"):
            p_sh = np.array(self.pivots["shoulder_r"], dtype=np.float32)
            p_el = np.array(self.pivots["elbow_r"], dtype=np.float32)
            p_wr = np.array(self.pivots["wrist_r"], dtype=np.float32)

            sh_dx, sh_dy = self._torso_offset_at(np.array([p_sh[0]]), np.array([p_sh[1]]), params)
            p_sh_m = np.array([p_sh[0] + sh_dx[0], p_sh[1] + sh_dy[0]], dtype=np.float32)

            # Natural graceful arm pose bringing fingertips right onto the cardigan lapel/chest!
            a_upper = math.radians(arm_g * 14.0)
            a_fore = math.radians(arm_g * 136.0)
            a_hand = math.radians(arm_g * -14.0)
            # Gentle axial foreshortening along forearm bone ONLY (keeps cuff 100% perpendicular!)
            fore_axial = 1.0 - 0.22 * arm_g

            v[:, 0] += sh_dx[0]
            v[:, 1] += sh_dy[0]
            p_el_m = p_el + np.array([sh_dx[0], sh_dy[0]], dtype=np.float32)
            p_wr_m = p_wr + np.array([sh_dx[0], sh_dy[0]], dtype=np.float32)

            if group == "arm_upper":
                rot_v = rot2d(v, (float(p_sh_m[0]), float(p_sh_m[1])), a_upper)
                w_rot = np.clip((uvn[:, 1] - 0.05) / 0.25, 0.0, 1.0)[:, None]
                v = v * (1.0 - w_rot) + rot_v * w_rot
                return v

            p_el_rot = rot2d(p_el_m[None, :], (float(p_sh_m[0]), float(p_sh_m[1])), a_upper)[0]
            # Forearm unit axis from elbow to wrist after upper-arm rotation
            p_wr_up = rot2d(p_wr_m[None, :], (float(p_sh_m[0]), float(p_sh_m[1])), a_upper)[0]
            bone_vec = p_wr_up - p_el_rot
            bone_len = float(np.linalg.norm(bone_vec)) + 1e-6
            u_ax = bone_vec / bone_len
            u_perp = np.array([-u_ax[1], u_ax[0]], dtype=np.float32)

            if group == "arm_fore":
                v = rot2d(v, (float(p_sh_m[0]), float(p_sh_m[1])), a_upper)
                dv = v - p_el_rot[None, :]
                # Project onto forearm axis & perpendicular so cuff stays strictly perpendicular!
                proj_ax = dv[:, 0] * u_ax[0] + dv[:, 1] * u_ax[1]
                proj_pe = dv[:, 0] * u_perp[0] + dv[:, 1] * u_perp[1]
                v = p_el_rot[None, :] + (proj_ax * fore_axial)[:, None] * u_ax[None, :] + proj_pe[:, None] * u_perp[None, :]
                v = rot2d(v, (float(p_el_rot[0]), float(p_el_rot[1])), a_fore)
                return v

            if group == "hand":
                # Hand moves rigidly to the foreshortened wrist pivot WITHOUT shrinking or shearing!
                # 1. Compute exact final wrist position after forearm axial foreshorten + rotation
                p_wr_fore = p_el_rot + bone_vec * fore_axial
                p_wr_final = rot2d(p_wr_fore[None, :], (float(p_el_rot[0]), float(p_el_rot[1])), a_fore)[0]
                # 2. Local hand offsets relative to rest wrist p_wr_m
                dv_h = v - p_wr_m[None, :]
                # Gentle organic finger-curl subtly activates as hand clutches cardigan cloth (minimal shear to keep nails/fingers crisp)
                curl_w = np.clip((uvn[:, 1] - 0.35) / 0.65, 0.0, 1.0)
                dv_h[:, 0] -= arm_g * 2.2 * (curl_w ** 1.5)
                dv_h[:, 1] -= arm_g * 1.4 * (curl_w ** 1.8)
                # 3. Rotate hand cleanly by total FK angle (a_upper + a_fore + a_hand) around wrist!
                v = p_wr_final[None, :] + dv_h
                v = rot2d(v, (float(p_wr_final[0]), float(p_wr_final[1])), a_upper + a_fore + a_hand)
                return v

        # --- HEAD HIERARCHY: Local facial/hair deformations FIRST ---

        # 1. Eye iris gaze + expression eye_wide pupil/iris scale (Defect 7 & 12)
        if group in ("eye_i_l", "eye_i_r"):
            ecx, ecy = self.pivots["eye_l"] if group == "eye_i_l" else self.pivots["eye_r"]
            # Slightly contract iris when surprised (eye_wide > 0) for startled anime look
            if eye_wide > 0.05:
                sc = 1.0 - 0.13 * eye_wide
                v[:, 0] = ecx + (v[:, 0] - ecx) * sc
                v[:, 1] = ecy + (v[:, 1] - ecy) * sc
            v[:, 0] += gaze_x * 13.0
            v[:, 1] += gaze_y * 7.8

        # 2. Eye white blink compression & expression openness
        elif group in ("eye_w_l", "eye_w_r"):
            bl = blink_l if group == "eye_w_l" else blink_r
            top_w = np.clip(1.0 - uvn[:, 1], 0.0, 1.0)
            bot_w = np.clip(uvn[:, 1] - 0.5, 0.0, 0.5) * 2.0
            if eye_wide > 0.0:
                v[:, 1] -= eye_wide * 6.5 * top_w
                v[:, 1] += eye_wide * 3.5 * bot_w
            elif eye_wide < 0.0:
                v[:, 1] += (-eye_wide) * 7.5 * top_w
                v[:, 1] -= (-eye_wide) * 2.5 * bot_w
            if bl > 1e-4:
                if blink_style == "happy":
                    # Collapse sclera cleanly behind upward-arched happy lid (Round 2 #5)
                    v[:, 1] += bl * 22.0 * (top_w ** 1.1)
                    v[:, 1] -= bl * 20.0 * (bot_w ** 1.1)
                else:
                    v[:, 1] += bl * 26.0 * (top_w ** 1.15)
                    v[:, 1] -= bl * 5.5 * bot_w

        # 3. Upper eyelid TRUE MESH BLINK with 3 variants (Defect 3) + eye_wide + gaze-Y tracking (Defect 12)
        elif group in ("lid_up_l", "lid_up_r"):
            bl = blink_l if group == "lid_up_l" else blink_r
            arch_center = 1.0 - ((uvn[:, 0] - 0.5) * 2.0) ** 2  # 1 at center, 0 at corners
            lash_w = np.clip((uvn[:, 1] - 0.10) / 0.90, 0.0, 1.0)
            outer_u = (1.0 - uvn[:, 0]) if group == "lid_up_l" else uvn[:, 0]
            inner_u = 1.0 - outer_u

            # Gaze Y eyelid follow (Defect 12)
            gaze_drop = max(0.0, gaze_y) * 5.2 + min(0.0, gaze_y) * 3.2

            # Expression eye openness (surprised raises lid, angry narrows & slants inner lid down)
            wide_shift = 0.0
            if eye_wide > 0.0:
                wide_shift = -eye_wide * (5.5 + 3.0 * arch_center)
            elif eye_wide < 0.0:
                # Angry/intense: inner upper lid presses down sharply
                wide_shift = (-eye_wide) * (5.5 + 6.5 * inner_u)

            # 3 Blink curve styles (Defect 3!)
            if blink_style == "happy":
                # Joyful upward-curving arc ∩ (ONLY for smile in expressions clip!)
                drop = bl * (21.0 + 3.5 * (1.0 - arch_center))
            elif blink_style == "sad_slow":
                # Heavy sad slow blink: deep downward curve with outer corner droop
                drop = bl * (20.0 + 18.5 * arch_center + 4.5 * outer_u)
            else:
                # 'natural' blink: clean downward-curving closed lash arc ◡
                drop = bl * (18.5 + 17.0 * arch_center)

            v[:, 1] += (drop + gaze_drop * (1.0 - 0.7 * bl) + wide_shift * (1.0 - bl)) * (lash_w ** 1.1)

            # Subtle outer droop when sad (brow_angle < 0)
            sad_w = max(0.0, -brow_angle)
            v[:, 1] += sad_w * 3.2 * outer_u * lash_w * (1.0 - 0.5 * bl)

        # 4. Lower eyelid blink + gaze-Y follow + smile cheek lift + eye_wide
        elif group in ("lid_lo_l", "lid_lo_r"):
            bl = blink_l if group == "lid_lo_l" else blink_r
            smile_w = max(0.0, mouth_form)
            top_w = np.clip(1.0 - uvn[:, 1], 0.0, 1.0)
            arch_center = 1.0 - ((uvn[:, 0] - 0.5) * 2.0) ** 2
            # Blink lower-lid lift varies by style (Round 2 #5: happy lift closes fully under upward lash!)
            if blink_style == "happy":
                bl_lift = bl * (16.5 + 14.0 * arch_center)
            elif blink_style == "sad_slow":
                bl_lift = bl * (5.5 + 3.5 * arch_center)
            else:
                bl_lift = bl * (3.2 + 2.0 * arch_center)
            # Gaze Y subtle follow + expression eye_wide
            gaze_lo = gaze_y * 2.5
            wide_lo = eye_wide * 3.2
            v[:, 1] += (gaze_lo + wide_lo - bl_lift - smile_w * 4.2 * (0.5 + 0.5 * arch_center)) * top_w

        # 5. Eyebrow raise, angle & parabolic shape curvature (Defect 7: brow shapes per expression!)
        elif group in ("brow_l", "brow_r"):
            inner_u = uvn[:, 0] if group == "brow_l" else (1.0 - uvn[:, 0])
            mid_arch = 1.0 - ((uvn[:, 0] - 0.5) * 2.0) ** 2  # 1 in middle, 0 at ends
            # Vertical raise/lower
            v[:, 1] -= brow_raise * 12.5
            # Inner-outer tilt (-1 sad inner-up, +1 angry inner-down)
            v[:, 1] += brow_angle * (inner_u - 0.45) * 21.0
            # Mid-arch curvature (+1 high surprised arch, -1 furrowed angry press)
            v[:, 1] -= brow_shape * 9.0 * mid_arch
            # Inward brow knit when worried or angry
            knit = (max(0.0, -brow_angle) * 3.5 + max(0.0, brow_angle) * 5.5) * inner_u
            v[:, 0] += knit if group == "brow_l" else -knit

        # 6. Tears follow lower lid gently
        elif group in ("tears_l", "tears_r"):
            bl = blink_l if group == "tears_l" else blink_r
            v[:, 1] -= bl * 3.5

        # 7. Mouth open/form warp + tearful lip tremble (Defect 4 & 7)
        elif group == "mouth":
            cy = 374.0
            v[:, 1] = cy + (v[:, 1] - cy) * (0.88 + 0.28 * mouth_open)
            corner_w = np.abs(uvn[:, 0] - 0.5) * 2.0
            v[:, 1] -= mouth_form * 5.8 * (corner_w ** 1.55)
            v[:, 0] = 432.0 + (v[:, 0] - 432.0) * (1.0 + 0.08 * mouth_form)
            # Micro lip tremble for tearful expression
            if abs(lip_tremble) > 1e-4:
                v[:, 1] += lip_tremble * 1.6 * np.sin(uvn[:, 0] * math.pi * 2.0)
                v[:, 0] += lip_tremble * 0.9

        # 8. Face jaw/chin follow-through when mouth opens
        elif group == "face":
            chin_w = np.clip((v[:, 1] - 352.0) / 74.0, 0.0, 1.0)
            v[:, 1] += mouth_open * 4.5 * chin_w

        # 9. Hair physics: independent side-lock phase, bangs bounce, strand-tip separation (Defect 8!)
        if group in ("hair_side_l", "hair_side_r", "hair_back", "hair_front"):
            if group == "hair_side_l":
                sw = hair_sway_l
                amp = 24.0
                tip_phase = 0.0
            elif group == "hair_side_r":
                sw = hair_sway_r
                amp = 24.0
                tip_phase = 1.7
            elif group == "hair_back":
                sw = hair_sway_back
                amp = 16.0
                tip_phase = 3.1
            else:
                sw = hair_sway
                amp = 8.5
                tip_phase = 0.8

            sway_w = uvn[:, 1] ** 1.85
            v[:, 0] += sw * amp * sway_w
            v[:, 1] -= abs(sw) * (amp * 0.14) * sway_w

            # Strand-tip separation wave (lower 45% of lock fans/separates subtly so it never looks like a rigid sheet!)
            tip_w = np.clip((uvn[:, 1] - 0.50) / 0.50, 0.0, 1.0) ** 1.5
            strand_wave = np.sin(uvn[:, 0] * math.pi * 3.0 + tip_phase + sw * 2.4)
            v[:, 0] += strand_wave * (2.6 + 5.5 * abs(sw)) * tip_w
            v[:, 1] += np.cos(uvn[:, 0] * math.pi * 2.5 + tip_phase) * (1.2 + 2.2 * abs(sw)) * tip_w

            if group == "hair_front":
                # Subtle vertical bangs bounce
                bang_tip = np.clip((uvn[:, 1] - 0.35) / 0.65, 0.0, 1.0) ** 1.4
                v[:, 1] += bangs_bounce * 5.0 * bang_tip

        # --- 2.5D HEAD TURN PARALLAX & PERSPECTIVE (Defect 6: upgraded to ~35 deg quality!) ---
        cx, cy = self.pivots["face_center"]
        dx_c = v[:, 0] - cx
        dy_c = v[:, 1] - cy

        par_x = hx * 44.0 * depth_z
        par_y = hy * 24.0 * depth_z

        if group == "face":
            # Spherical cheek/jaw perspective warp for clean 35 deg turn
            persp = 1.0 - 0.18 * hx * np.clip(dx_c / 112.0, -1.25, 1.25)
            # Subtle far-cheek tuck & near-cheek fullness
            v[:, 0] = cx + dx_c * persp + hx * 8.0
            v[:, 1] = cy + dy_c * (1.0 - 0.035 * hy * np.clip(dy_c / 130.0, -1.0, 1.0)) + hy * 6.5
        elif group == "hair_back":
            # Crown stays cohesive with skull; lower back hair shifts strongly opposite yaw for 3D volume!
            crown_blend = np.clip((uvn[:, 1] - 0.16) / 0.44, 0.0, 1.0)
            local_par_x = hx * (5.0 * (1.0 - crown_blend) + (-30.0) * crown_blend)
            v[:, 0] += local_par_x
            v[:, 1] += hy * (-9.0 * crown_blend)
        elif group == "hair_front":
            # Crown stays glued to skull; bangs glide smoothly across forehead with 2.5D depth
            bang_w = np.clip((uvn[:, 1] - 0.14) / 0.62, 0.0, 1.0)
            v[:, 0] += hx * (7.5 + 19.0 * bang_w)
            v[:, 1] += hy * (8.5 + 6.5 * bang_w)
        elif group in ("hair_side_l", "hair_side_r"):
            # Temple root (uvn_y < 0.22) tracks skull cohesively so ZERO temple gap appears at 35 deg!
            root_w = np.clip(uvn[:, 1] / 0.28, 0.0, 1.0)
            is_far = (group == "hair_side_l" and hx < 0) or (group == "hair_side_r" and hx > 0)
            persp_x = 1.0 - 0.15 * hx * np.clip(dx_c / 120.0, -1.25, 1.25)
            # Far side lock compresses slightly toward cheek; near side lock opens slightly
            x_root = cx + dx_c * (1.0 - 0.12 * hx * np.clip(dx_c / 120.0, -1.2, 1.2)) + hx * 7.5
            x_drape = cx + dx_c * persp_x + par_x + (hx * (-6.0 if is_far else 4.0))
            v[:, 0] = x_root * (1.0 - root_w) + x_drape * root_w
            v[:, 1] = cy + dy_c * (1.0 - 0.04 * abs(hy)) + par_y
        elif group in ("ear_l", "ear_r"):
            # Defect 10: far ear scales down strongly and tucks behind cheek/hair; near ear stays tucked naturally
            is_far = (group == "ear_l" and hx < 0) or (group == "ear_r" and hx > 0)
            scale_x = (1.0 - 0.56 * abs(hx)) if is_far else (1.0 + 0.05 * abs(hx))
            ex_c = float(np.mean(v[:, 0]))
            tuck_in = (10.0 * abs(hx) * (1.0 if group == "ear_l" else -1.0)) if is_far else 0.0
            v[:, 0] = ex_c + (v[:, 0] - ex_c) * scale_x + par_x + tuck_in
            v[:, 1] += par_y
        elif group == "hairclip":
            # Locked matte-gold barrette: hugs Elena's right-temple hair curvature cleanly at +-32 deg yaw!
            is_far = hx < 0
            persp_x = 1.0 - 0.16 * hx * np.clip(dx_c / 118.0, -1.25, 1.25)
            # Compress horizontally as head turns away (left) so barrette wraps around curved temple naturally
            bc_x = float(np.mean(v[:, 0]))
            wrap_scale = (1.0 - 0.28 * abs(hx)) if is_far else (1.0 + 0.04 * abs(hx))
            v[:, 0] = bc_x + (v[:, 0] - bc_x) * wrap_scale
            dx_c = v[:, 0] - cx
            v[:, 0] = cx + dx_c * persp_x + hx * (10.5 if not is_far else 6.5)
            v[:, 1] = cy + dy_c * (1.0 - 0.04 * abs(hy)) + par_y
        elif group == "nose":
            # High-parallax nose shift + subtle 2.5D tip slant toward turn direction
            tip_w = uvn[:, 1]
            v[:, 0] = cx + dx_c * (1.0 - 0.08 * abs(hx)) + par_x + hx * 3.5 * tip_w
            v[:, 1] = cy + dy_c + par_y
        else:
            # Facial features (eyes, lids, brows, mouth, blush, tears, furrow, hairclip):
            # Apply far-eye horizontal compression (Defect 6!) + smooth 2.5D parallax
            if group in ("eye_w_l", "eye_i_l", "lid_up_l", "lid_lo_l", "brow_l", "tears_l"):
                is_far = hx < 0
                f_cx = self.pivots["eye_l"][0]
                f_scale = (1.0 - 0.24 * abs(hx)) if is_far else (1.0 + 0.04 * abs(hx))
                v[:, 0] = f_cx + (v[:, 0] - f_cx) * f_scale
                dx_c = v[:, 0] - cx
            elif group in ("eye_w_r", "eye_i_r", "lid_up_r", "lid_lo_r", "brow_r", "tears_r"):
                is_far = hx > 0
                f_cx = self.pivots["eye_r"][0]
                f_scale = (1.0 - 0.24 * abs(hx)) if is_far else (1.0 + 0.04 * abs(hx))
                v[:, 0] = f_cx + (v[:, 0] - f_cx) * f_scale
                dx_c = v[:, 0] - cx
            elif group == "mouth":
                # Subtle horizontal foreshortening of mouth at high yaw
                v[:, 0] = 432.0 + (v[:, 0] - 432.0) * (1.0 - 0.14 * abs(hx))
                dx_c = v[:, 0] - cx

            persp_x = 1.0 - 0.14 * hx * np.clip(dx_c / 118.0, -1.25, 1.25)
            v[:, 0] = cx + dx_c * persp_x + par_x
            v[:, 1] = cy + dy_c * (1.0 - 0.04 * abs(hy)) + par_y

        # Head Z-tilt around neck pivot
        p_head = self.pivots["head"]
        if abs(tilt_rad) > 1e-5:
            v = rot2d(v, p_head, tilt_rad)

        # Head follows torso spine lean & gentle breath float
        h_dx, h_dy = self._torso_offset_at(np.array([p_head[0]]), np.array([p_head[1]]), params)
        v[:, 0] += h_dx[0]
        v[:, 1] += h_dy[0] - breath * 1.4

        return v

    def render_character(
        self,
        params: dict,
        out_w: int,
        out_h: int,
        cam_cx: float,
        cam_cy: float,
        cam_scale: float,
        mouth_weights: Optional[Dict[str, float]] = None,
    ) -> np.ndarray:
        dst = np.zeros((out_h, out_w, 4), dtype=np.float32)
        scratch = np.zeros((out_h, out_w, 4), dtype=np.float32)
        masks = {
            "sclera_l": np.zeros((out_h, out_w), dtype=np.float32),
            "sclera_r": np.zeros((out_h, out_w), dtype=np.float32),
        }

        if mouth_weights is None:
            active_v = params.get("mouth_viseme", "rest_sad")
            mouth_weights = {active_v: 1.0}

        hx = float(params.get("head_angle_x", 0.0)) / 35.0
        arm_g = float(params.get("arm_gesture", 0.0))
        bl_l = float(params.get("eye_blink_l", 0.0))
        bl_r = float(params.get("eye_blink_r", 0.0))
        # Derived cloth-pinch opacity as hand reaches cardigan
        pinch_u = max(0.0, min(1.0, (arm_g - 0.52) / 0.36))
        pinch_op = pinch_u * pinch_u * (3.0 - 2.0 * pinch_u)

        half_w = out_w * 0.5
        half_h = out_h * 0.5

        for name in self.ordered_names:
            if name == "hand" and params.get("hide_hand", False):
                continue
            p = self.parts[name]
            extra = p["extra"]

            opacity = 1.0
            if "viseme" in extra:
                opacity = float(mouth_weights.get(extra["viseme"], 0.0))
            elif "opacity_param" in extra:
                op_key = extra["opacity_param"]
                if op_key == "pinch_opacity":
                    opacity = pinch_op
                else:
                    opacity = float(params.get(op_key, 0.0))

            # Round 2 #5: Smoothly zero out sclera & iris as blink reaches full closure (zero sclera sliver!)
            if name in ("eye_white_l", "eye_iris_l") and bl_l > 0.72:
                u = min(1.0, (bl_l - 0.72) / 0.22)
                opacity *= 1.0 - (u * u * (3.0 - 2.0 * u))
            elif name in ("eye_white_r", "eye_iris_r") and bl_r > 0.72:
                u = min(1.0, (bl_r - 0.72) / 0.22)
                opacity *= 1.0 - (u * u * (3.0 - 2.0 * u))

            # Far-ear smooth occlusion fade at high head yaw (>22 deg -> occluded cleanly behind head)
            if name == "ear_l" and hx < -0.58:
                opacity *= max(0.0, 1.0 - ((-hx) - 0.58) / 0.32)
            elif name == "ear_r" and hx > 0.58:
                opacity *= max(0.0, 1.0 - (hx - 0.58) / 0.32)

            if opacity <= 1e-3:
                continue

            verts_can = self.deform_part(name, params)
            verts_scr = np.empty_like(verts_can, dtype=np.float32)
            verts_scr[:, 0] = (verts_can[:, 0] - cam_cx) * cam_scale + half_w
            verts_scr[:, 1] = (verts_can[:, 1] - cam_cy) * cam_scale + half_h
            verts_scr = np.ascontiguousarray(verts_scr, dtype=np.float32)

            write_mask = 0
            use_mask = 0
            mask_ptr = ctypes.POINTER(ctypes.c_float)()
            if "write_mask" in extra:
                write_mask = 1
                mask_ptr = masks[extra["write_mask"]].ctypes.data_as(ctypes.POINTER(ctypes.c_float))
            elif "use_mask" in extra:
                use_mask = 1
                mask_ptr = masks[extra["use_mask"]].ctypes.data_as(ctypes.POINTER(ctypes.c_float))

            tex = p["tex"]
            uvs = p["uvs"]
            tris = p["tris"]
            self.lib.rasterize_mesh_part(
                tex.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
                int(tex.shape[1]), int(tex.shape[0]),
                verts_scr.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                uvs.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                int(len(verts_scr)),
                tris.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)),
                int(len(tris)),
                dst.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                scratch.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
                int(out_w), int(out_h),
                mask_ptr,
                ctypes.c_float(opacity),
                int(write_mask),
                int(use_mask),
            )

        return dst


if __name__ == "__main__":
    rig = ElenaRig()
    rig.export_rig_json(ROOT / "rig.json")
