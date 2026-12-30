#!/usr/bin/env python3
"""
Path B 2D Rig & Triangulated Mesh Deformation Engine (Inochi2D / Live2D-style runtime).
- Builds and exports an Inochi2D-compatible rig description (rig.json):
  parts, triangulated meshes (vertices, uvs, triangles), hierarchy, parameters, bindings.
- Evaluates parameter-driven mesh vertex deformations per frame (2.5D head turn with layer
  parallax & perspective, mesh-deformed eyelid blink, clipped sclera eye gaze, brow bend,
  Rhubarb phoneme viseme switching + jaw follow-through, hierarchical FK gesture arm,
  ribcage breathing, and 2nd-order spring-physics hair sway).
- Rasterizes every triangulated mesh part via compiled C library libmesh.so (exact barycentric
  rasterization + bilinear premultiplied texture sampling + clipping masks).
"""

import ctypes
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

ROOT = Path("/home/hatch/workspace/romantic-anime/proof-pathb")
PARTS_MANIFEST = ROOT / "parts" / "parts_manifest.json"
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
    """Build a triangulated (nx x ny) quad grid mesh in canonical space + pixel UVs."""
    xs = np.linspace(ox, ox + w, nx + 1, dtype=np.float32)
    ys = np.linspace(oy, oy + h, ny + 1, dtype=np.float32)
    us = np.linspace(0.0, max(1.0, w - 1.0), nx + 1, dtype=np.float32)
    vs = np.linspace(0.0, max(1.0, h - 1.0), ny + 1, dtype=np.float32)

    verts = []
    uvs = []
    uv_norm = []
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
    ("hair_back",            10, "head",  "hair_back",  -0.25, 10, 12, {}),
    ("neck",                 20, "torso", "neck",       -0.20,  6,  6, {}),
    ("torso_blouse",         30, "torso", "torso",       0.00,  8, 10, {}),
    ("cardigan",             40, "torso", "torso",       0.05, 10, 12, {}),
    ("arm_upper",            45, "arm_u", "arm_upper",   0.10,  6,  8, {}),
    ("arm_fore",             47, "arm_f", "arm_fore",    0.15,  6,  8, {}),
    ("hand",                 49, "hand",  "hand",        0.20,  6,  6, {}),
    ("ear_l",                50, "head",  "ear_l",      -0.32,  4,  6, {}),
    ("ear_r",                51, "head",  "ear_r",      -0.32,  4,  6, {}),
    ("face",                 60, "head",  "face",        0.00, 12, 14, {}),
    ("eye_white_l",          70, "head",  "eye_w_l",     0.58,  8,  4, {"write_mask": "sclera_l"}),
    ("eye_white_r",          71, "head",  "eye_w_r",     0.58,  8,  4, {"write_mask": "sclera_r"}),
    ("eye_iris_l",           72, "head",  "eye_i_l",     0.62,  6,  6, {"use_mask": "sclera_l"}),
    ("eye_iris_r",           73, "head",  "eye_i_r",     0.62,  6,  6, {"use_mask": "sclera_r"}),
    ("eyelid_lower_l",       74, "head",  "lid_lo_l",    0.63,  8,  4, {}),
    ("eyelid_lower_r",       75, "head",  "lid_lo_r",    0.63,  8,  4, {}),
    ("eyelid_upper_l",       76, "head",  "lid_up_l",    0.64,  8,  6, {}),
    ("eyelid_upper_r",       77, "head",  "lid_up_r",    0.64,  8,  6, {}),
    ("brow_l",               80, "head",  "brow_l",      0.66,  8,  3, {}),
    ("brow_r",               81, "head",  "brow_r",      0.66,  8,  3, {}),
    ("nose",                 82, "head",  "nose",        0.92,  4,  4, {}),
    ("mouth_closed",         85, "head",  "mouth",       0.65,  8,  6, {"viseme": "closed"}),
    ("mouth_rest_sad",       85, "head",  "mouth",       0.65,  8,  6, {"viseme": "rest_sad"}),
    ("mouth_smile_hesitant", 85, "head",  "mouth",       0.65,  8,  6, {"viseme": "smile_hesitant"}),
    ("mouth_AA",             85, "head",  "mouth",       0.65,  8,  6, {"viseme": "AA"}),
    ("mouth_EE",             85, "head",  "mouth",       0.65,  8,  6, {"viseme": "EE"}),
    ("mouth_OO",             85, "head",  "mouth",       0.65,  8,  6, {"viseme": "OO"}),
    ("mouth_FV",             85, "head",  "mouth",       0.65,  8,  6, {"viseme": "FV"}),
    ("mouth_L",              85, "head",  "mouth",       0.65,  8,  6, {"viseme": "L"}),
    ("hair_side_l",          90, "head",  "hair_side_l", 0.24,  6, 12, {}),
    ("hair_side_r",          91, "head",  "hair_side_r", 0.24,  6, 12, {}),
    ("hair_front",           95, "head",  "hair_front",  0.34, 10,  8, {}),
    ("hairclip",             98, "head",  "hairclip",    0.42,  4,  4, {}),
]

RIG_PARAMETERS_SPEC = {
    "head_angle_x":   {"min": -30.0, "max": 30.0, "default": 0.0, "unit": "deg", "desc": "2.5D head yaw turn with layer parallax & perspective"},
    "head_angle_y":   {"min": -20.0, "max": 20.0, "default": 0.0, "unit": "deg", "desc": "2.5D head pitch (+down, -up)"},
    "head_tilt":      {"min": -15.0, "max": 15.0, "default": 0.0, "unit": "deg", "desc": "Head Z-roll around neck pivot"},
    "eye_gaze_x":     {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Horizontal iris gaze inside clipped sclera"},
    "eye_gaze_y":     {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Vertical iris gaze inside clipped sclera"},
    "eye_blink_l":    {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Viewer-left eyelid mesh blink closure"},
    "eye_blink_r":    {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Viewer-right eyelid mesh blink closure"},
    "brow_raise":     {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Eyebrow vertical raise/lower"},
    "brow_angle":     {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Eyebrow inner-outer bend (-1 sad/worried, +1 firm)"},
    "mouth_viseme":   {"type": "enum", "values": ["closed", "rest_sad", "smile_hesitant", "AA", "EE", "OO", "FV", "L"], "default": "rest_sad"},
    "mouth_open":     {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Mouth vertical mesh stretch + chin jaw drop"},
    "mouth_form":     {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Mouth corner bend (-1 sad, +1 hesitant smile)"},
    "body_lean":      {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Upper torso bend around waist pivot"},
    "shoulder":       {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Gesture-side shoulder elevation"},
    "arm_gesture":    {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "FK arm raise (hand rises to chest/cardigan)"},
    "hair_sway":      {"min": -1.0,  "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "2nd-order damped spring physics hair sway"},
    "breath":         {"min": 0.0,   "max": 1.0,  "default": 0.0, "unit": "norm", "desc": "Ribcage/clavicle mesh expansion & subtle head float"},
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

        # Canonical skeletal pivots
        self.pivots = {
            "waist": (432.0, 980.0),
            "neck_base": (432.0, 485.0),
            "head": (432.0, 425.0),
            "face_center": (432.0, 295.0),
            "shoulder_r": (622.0, 560.0),
            "elbow_r": (668.0, 815.0),
            "wrist_r": (682.0, 1126.0),
        }

    def export_rig_json(self, out_path: Path):
        """Export an Inochi2D-style puppet/rig description JSON (parts, meshes, parameters, bindings)."""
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
            {"param": "head_angle_x", "targets": ["hair_back", "ear_l", "ear_r", "face", "eye_*", "eyelid_*", "brow_*", "nose", "mouth_*", "hair_side_*", "hair_front", "hairclip"], "type": "mesh_2.5d_parallax_perspective"},
            {"param": "head_angle_y", "targets": ["hair_back", "ear_*", "face", "eye_*", "eyelid_*", "brow_*", "nose", "mouth_*", "hair_*"], "type": "mesh_pitch_parallax"},
            {"param": "head_tilt", "targets": ["head_hierarchy"], "type": "pivot_rotate_z", "pivot": list(self.pivots["head"])},
            {"param": "eye_gaze_x", "targets": ["eye_iris_l", "eye_iris_r"], "type": "mesh_translate_x_clipped_to_sclera"},
            {"param": "eye_gaze_y", "targets": ["eye_iris_l", "eye_iris_r"], "type": "mesh_translate_y_clipped_to_sclera"},
            {"param": "eye_blink_l", "targets": ["eyelid_upper_l", "eyelid_lower_l", "eye_white_l"], "type": "mesh_lid_closure_arc"},
            {"param": "eye_blink_r", "targets": ["eyelid_upper_r", "eyelid_lower_r", "eye_white_r"], "type": "mesh_lid_closure_arc"},
            {"param": "brow_raise", "targets": ["brow_l", "brow_r"], "type": "mesh_translate_y"},
            {"param": "brow_angle", "targets": ["brow_l", "brow_r"], "type": "mesh_inner_outer_bend"},
            {"param": "mouth_viseme", "targets": ["mouth_*"], "type": "rhubarb_viseme_crossfade"},
            {"param": "mouth_open", "targets": ["mouth_*", "face"], "type": "mesh_mouth_stretch_and_chin_jaw_drop"},
            {"param": "mouth_form", "targets": ["mouth_*", "eyelid_lower_l", "eyelid_lower_r"], "type": "mesh_corner_bend_and_cheek_lift"},
            {"param": "body_lean", "targets": ["torso_blouse", "cardigan", "neck", "head_hierarchy", "arm_hierarchy"], "type": "quadratic_spine_bend"},
            {"param": "shoulder", "targets": ["cardigan", "arm_upper", "arm_fore", "hand"], "type": "mesh_shoulder_elevation"},
            {"param": "arm_gesture", "targets": ["arm_upper", "arm_fore", "hand"], "type": "fk_chain_rotate_and_foreshorten"},
            {"param": "hair_sway", "targets": ["hair_back", "hair_side_l", "hair_side_r", "hair_front"], "type": "quadratic_spring_pendulum_bend"},
            {"param": "breath", "targets": ["torso_blouse", "cardigan", "neck", "head_hierarchy"], "type": "mesh_ribcage_expansion"},
        ]

        rig_doc = {
            "format": "Inochi2D-compatible-puppet-json/v1",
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
        print(f"Exported rig.json: {len(nodes)} parts, {total_verts} vertices, {total_tris} triangles")

    def _torso_offset_at(self, x: np.ndarray, y: np.ndarray, params: dict) -> Tuple[np.ndarray, np.ndarray]:
        """Compute smooth torso/spine deformation (body_lean + ribcage breath + shoulder lift)."""
        lean = float(params.get("body_lean", 0.0))
        breath = float(params.get("breath", 0.0))
        sh = float(params.get("shoulder", 0.0))

        wy = self.pivots["waist"][1]
        t = np.clip((wy - y) / 480.0, 0.0, 1.35)
        # Quadratic spine lean around waist
        dx = lean * 22.0 * (t ** 1.6)
        dy = -abs(lean) * 3.0 * (t ** 1.6)

        # Ribcage breathing expansion (chest expands outward & clavicle lifts slightly; waist fixed!)
        chest_w = np.exp(-((y - 610.0) / 170.0) ** 2)
        dx = dx + breath * 3.5 * chest_w * np.clip((x - 432.0) / 180.0, -1.2, 1.2)
        dy = dy - breath * 5.0 * np.clip((wy - y) / 420.0, 0.0, 1.1)

        # Viewer's right shoulder elevation when gesture arm lifts
        sh_w = np.clip((x - 500.0) / 130.0, 0.0, 1.0) * np.exp(-((y - 545.0) / 130.0) ** 2)
        dy = dy - sh * 16.0 * sh_w
        dx = dx - sh * 6.0 * sh_w
        return dx, dy

    def deform_part(self, name: str, params: dict) -> np.ndarray:
        """Compute deformed canonical-space vertices (N, 2) float32 for a part."""
        p = self.parts[name]
        v = p["verts"].copy()
        uvn = p["uv_norm"]
        group = p["group"]
        depth_z = p["depth_z"]

        hx = float(params.get("head_angle_x", 0.0)) / 30.0  # -1..+1
        hy = float(params.get("head_angle_y", 0.0)) / 20.0  # -1..+1
        tilt_rad = math.radians(float(params.get("head_tilt", 0.0)))
        gaze_x = float(params.get("eye_gaze_x", 0.0))
        gaze_y = float(params.get("eye_gaze_y", 0.0))
        blink_l = float(params.get("eye_blink_l", 0.0))
        blink_r = float(params.get("eye_blink_r", 0.0))
        brow_raise = float(params.get("brow_raise", 0.0))
        brow_angle = float(params.get("brow_angle", 0.0))
        mouth_open = float(params.get("mouth_open", 0.0))
        mouth_form = float(params.get("mouth_form", 0.0))
        hair_sway = float(params.get("hair_sway", 0.0))
        arm_g = float(params.get("arm_gesture", 0.0))
        breath = float(params.get("breath", 0.0))

        # --- TORSO & NECK ---
        if group in ("torso", "neck"):
            dx, dy = self._torso_offset_at(v[:, 0], v[:, 1], params)
            v[:, 0] += dx
            v[:, 1] += dy
            if group == "neck":
                # Upper neck follows head base slightly
                top_w = np.clip((490.0 - v[:, 1]) / 90.0, 0.0, 1.0)
                v[:, 0] += hx * 5.0 * top_w
            return v

        # --- GESTURE ARM FK HIERARCHY (arm_upper -> arm_fore -> hand) ---
        if group in ("arm_upper", "arm_fore", "hand"):
            p_sh = np.array(self.pivots["shoulder_r"], dtype=np.float32)
            p_el = np.array(self.pivots["elbow_r"], dtype=np.float32)
            p_wr = np.array(self.pivots["wrist_r"], dtype=np.float32)

            # Shoulder root moves with torso lean/breath/shoulder lift
            sh_dx, sh_dy = self._torso_offset_at(np.array([p_sh[0]]), np.array([p_sh[1]]), params)
            p_sh_m = np.array([p_sh[0] + sh_dx[0], p_sh[1] + sh_dy[0]], dtype=np.float32)

            # Smooth FK angles as arm_gesture goes 0 -> 1 (hand rises to chest cardigan lapel)
            a_upper = math.radians(arm_g * 15.0)
            a_fore = math.radians(arm_g * 128.0)
            a_hand = math.radians(arm_g * -10.0)
            # Natural 3D foreshortening of forearm as it folds toward chest
            fore_scale = 1.0 - 0.28 * arm_g

            # Translate whole arm with shoulder motion first
            v[:, 0] += sh_dx[0]
            v[:, 1] += sh_dy[0]
            p_el_m = p_el + np.array([sh_dx[0], sh_dy[0]], dtype=np.float32)
            p_wr_m = p_wr + np.array([sh_dx[0], sh_dy[0]], dtype=np.float32)

            if group == "arm_upper":
                # Smoothly blend shoulder-cap vertices (v_norm < 0.25) so shoulder seam never tears
                rot_v = rot2d(v, (float(p_sh_m[0]), float(p_sh_m[1])), a_upper)
                w_rot = np.clip((uvn[:, 1] - 0.05) / 0.25, 0.0, 1.0)[:, None]
                v = v * (1.0 - w_rot) + rot_v * w_rot
                return v

            # Elbow position after upper-arm rotation
            p_el_rot = rot2d(p_el_m[None, :], (float(p_sh_m[0]), float(p_sh_m[1])), a_upper)[0]

            if group == "arm_fore":
                # First apply upper-arm rotation, then forearm fold + foreshortening around p_el_rot
                v = rot2d(v, (float(p_sh_m[0]), float(p_sh_m[1])), a_upper)
                # Foreshorten along forearm length from elbow
                dv = v - p_el_rot[None, :]
                v = p_el_rot[None, :] + dv * np.array([1.0 - 0.05 * arm_g, fore_scale], dtype=np.float32)
                v = rot2d(v, (float(p_el_rot[0]), float(p_el_rot[1])), a_fore)
                return v

            if group == "hand":
                # Apply upper-arm rotation, then forearm fold + foreshortening, then gentle wrist curl
                v = rot2d(v, (float(p_sh_m[0]), float(p_sh_m[1])), a_upper)
                dv = v - p_el_rot[None, :]
                v = p_el_rot[None, :] + dv * np.array([1.0 - 0.05 * arm_g, fore_scale], dtype=np.float32)
                v = rot2d(v, (float(p_el_rot[0]), float(p_el_rot[1])), a_fore)
                # Wrist pivot after forearm transform
                p_wr_rot = rot2d(p_wr_m[None, :], (float(p_sh_m[0]), float(p_sh_m[1])), a_upper)[0]
                p_wr_rot = p_el_rot + (p_wr_rot - p_el_rot) * np.array([1.0 - 0.05 * arm_g, fore_scale], dtype=np.float32)
                p_wr_rot = rot2d(p_wr_rot[None, :], (float(p_el_rot[0]), float(p_el_rot[1])), a_fore)[0]
                v = rot2d(v, (float(p_wr_rot[0]), float(p_wr_rot[1])), a_hand)
                return v

        # --- HEAD HIERARCHY: Local facial/hair deformations FIRST, then 2.5D head turn + tilt + spine follow ---

        # 1. Eye iris gaze translation (clipped to deformed eye_white during rasterization!)
        if group in ("eye_i_l", "eye_i_r"):
            v[:, 0] += gaze_x * 13.0
            v[:, 1] += gaze_y * 8.5

        # 2. Eye white blink compression (top of sclera lowers with upper lid so white never pokes out)
        elif group in ("eye_w_l", "eye_w_r"):
            bl = blink_l if group == "eye_w_l" else blink_r
            if bl > 1e-4:
                top_w = np.clip(1.0 - uvn[:, 1], 0.0, 1.0)
                v[:, 1] += bl * 24.0 * (top_w ** 1.2)
                bot_w = np.clip(uvn[:, 1] - 0.5, 0.0, 0.5) * 2.0
                v[:, 1] -= bl * 4.5 * bot_w

        # 3. Upper eyelid TRUE MESH BLINK (lash band drops & curves into soft anime closed arc; top skin stays anchored!)
        elif group in ("lid_up_l", "lid_up_r"):
            bl = blink_l if group == "lid_up_l" else blink_r
            # Subtle gaze-y lid tracking (looking down lowers upper lid slightly!)
            gaze_drop = max(0.0, gaze_y) * 4.0 + min(0.0, gaze_y) * 2.0
            # Lower half of eyelid mesh (lash band) drops with blink; center drops extra to invert arch ∩ -> ∪
            arch_center = 1.0 - ((uvn[:, 0] - 0.5) * 2.0) ** 2  # 1 at center, 0 at corners
            lash_w = np.clip((uvn[:, 1] - 0.12) / 0.88, 0.0, 1.0)
            drop = bl * (16.0 + 13.5 * arch_center) + gaze_drop * 0.65
            v[:, 1] += drop * (lash_w ** 1.15)
            # Slight downward droop on outer corners when sad (brow_angle < 0)
            sad_w = max(0.0, -brow_angle)
            outer_u = (1.0 - uvn[:, 0]) if group == "lid_up_l" else uvn[:, 0]
            v[:, 1] += sad_w * 3.5 * outer_u * lash_w

        # 4. Lower eyelid blink + Duchenne smile cheek raise
        elif group in ("lid_lo_l", "lid_lo_r"):
            bl = blink_l if group == "lid_lo_l" else blink_r
            smile_w = max(0.0, mouth_form)
            top_w = np.clip(1.0 - uvn[:, 1], 0.0, 1.0)
            arch_center = 1.0 - ((uvn[:, 0] - 0.5) * 2.0) ** 2
            v[:, 1] -= (bl * 5.0 + smile_w * 4.0) * (0.5 + 0.5 * arch_center) * top_w

        # 5. Eyebrow raise & emotional bend (sad/worried inner-up vs firm inner-down)
        elif group in ("brow_l", "brow_r"):
            v[:, 1] -= brow_raise * 11.0
            # Inner end: u_norm=1 for brow_l, u_norm=0 for brow_r
            inner_u = uvn[:, 0] if group == "brow_l" else (1.0 - uvn[:, 0])
            # At brow_angle = -1 (sad/worried): inner rises (-y), outer drops (+y)
            v[:, 1] += brow_angle * (inner_u - 0.45) * 19.0
            # Slight inward knit when worried
            knit = max(0.0, -brow_angle) * 3.5 * inner_u
            v[:, 0] += knit if group == "brow_l" else -knit

        # 6. Mouth mesh open/form warp (corners bend for sad vs hesitant smile; vertical stretch on open)
        elif group == "mouth":
            cy = 375.0
            # Vertical open stretch around mouth center
            v[:, 1] = cy + (v[:, 1] - cy) * (0.86 + 0.28 * mouth_open)
            # Corner bend (-1 sad downturned, +1 hesitant warm smile)
            corner_w = np.abs(uvn[:, 0] - 0.5) * 2.0
            v[:, 1] -= mouth_form * 5.5 * (corner_w ** 1.6)
            # Slight horizontal width modulation
            v[:, 0] = 432.0 + (v[:, 0] - 432.0) * (1.0 + 0.07 * mouth_form)

        # 7. Face jaw/chin follow-through when mouth opens
        elif group == "face":
            chin_w = np.clip((v[:, 1] - 355.0) / 72.0, 0.0, 1.0)
            v[:, 1] += mouth_open * 4.5 * chin_w

        # 8. Hair secondary motion (quadratic spring-physics sway from scalp root to tips!)
        if group in ("hair_side_l", "hair_side_r", "hair_back", "hair_front"):
            amp = 22.0 if group in ("hair_side_l", "hair_side_r") else (15.0 if group == "hair_back" else 7.5)
            # Quadratic bend: anchored at root (v_norm=0), full sway at tip (v_norm=1)
            sway_w = uvn[:, 1] ** 1.85
            v[:, 0] += hair_sway * amp * sway_w
            # Slight vertical lift as hair swings out (pendulum arc conservation)
            v[:, 1] -= abs(hair_sway) * (amp * 0.14) * sway_w

        # --- 2.5D HEAD TURN PARALLAX & PERSPECTIVE (Live2D / Inochi2D style!) ---
        cx, cy = self.pivots["face_center"]
        dx_c = v[:, 0] - cx
        dy_c = v[:, 1] - cy

        # Parallax translation proportional to depth_z
        par_x = hx * 34.0 * depth_z
        par_y = hy * 22.0 * depth_z

        # Perspective horizontal foreshortening: far side compresses, near side subtly expands
        if group == "face":
            # Smooth spherical cheek/jaw perspective warp for face silhouette
            persp = 1.0 - 0.14 * hx * np.clip(dx_c / 115.0, -1.2, 1.2)
            v[:, 0] = cx + dx_c * persp + hx * 6.0
            v[:, 1] = cy + dy_c * (1.0 - 0.03 * hy * np.clip(dy_c / 130.0, -1.0, 1.0)) + hy * 6.0
        elif group == "hair_back":
            # Keep crown top anchored cohesively with hair_front; lower back hair shifts opposite with depth parallax!
            crown_blend = np.clip((uvn[:, 1] - 0.18) / 0.45, 0.0, 1.0)
            local_par_x = hx * (4.0 * (1.0 - crown_blend) + (-22.0) * crown_blend)
            v[:, 0] += local_par_x
            v[:, 1] += hy * (-8.0 * crown_blend)
        elif group == "hair_front":
            # Crown top stays cohesive with skull; lower bang tips glide across forehead with 2.5D parallax!
            bang_w = np.clip((uvn[:, 1] - 0.15) / 0.65, 0.0, 1.0)
            v[:, 0] += hx * (6.0 + 14.0 * bang_w)
            v[:, 1] += hy * (8.0 + 6.0 * bang_w)
        elif group in ("ear_l", "ear_r"):
            # Far ear tucks inward and compresses; near ear opens slightly
            is_far = (group == "ear_l" and hx < 0) or (group == "ear_r" and hx > 0)
            scale_x = (1.0 - 0.30 * abs(hx)) if is_far else (1.0 + 0.06 * abs(hx))
            ex_c = float(np.mean(v[:, 0]))
            v[:, 0] = ex_c + (v[:, 0] - ex_c) * scale_x + par_x
            v[:, 1] += par_y
        else:
            # All facial features & side hair layers: perspective scale + parallax!
            persp_x = 1.0 - 0.11 * hx * np.clip(dx_c / 120.0, -1.2, 1.2)
            v[:, 0] = cx + dx_c * persp_x + par_x
            v[:, 1] = cy + dy_c * (1.0 - 0.04 * abs(hy)) + par_y

        # Head Z-tilt around neck pivot
        p_head = self.pivots["head"]
        if abs(tilt_rad) > 1e-5:
            v = rot2d(v, p_head, tilt_rad)

        # Head follows torso spine lean & gentle breath float
        h_dx, h_dy = self._torso_offset_at(np.array([p_head[0]]), np.array([p_head[1]]), params)
        v[:, 0] += h_dx[0]
        v[:, 1] += h_dy[0] - breath * 1.5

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
        """
        Render all deformed triangulated meshes onto an (out_h, out_w, 4) float32 premultiplied buffer.
        cam_cx, cam_cy: canonical character point placed at center of output frame.
        cam_scale: pixels in output frame per canonical character pixel.
        """
        dst = np.zeros((out_h, out_w, 4), dtype=np.float32)
        scratch = np.zeros((out_h, out_w, 4), dtype=np.float32)
        masks = {
            "sclera_l": np.zeros((out_h, out_w), dtype=np.float32),
            "sclera_r": np.zeros((out_h, out_w), dtype=np.float32),
        }

        if mouth_weights is None:
            active_v = params.get("mouth_viseme", "rest_sad")
            mouth_weights = {active_v: 1.0}

        half_w = out_w * 0.5
        half_h = out_h * 0.5

        for name in self.ordered_names:
            p = self.parts[name]
            extra = p["extra"]

            opacity = 1.0
            if "viseme" in extra:
                opacity = float(mouth_weights.get(extra["viseme"], 0.0))
                if opacity <= 1e-3:
                    continue

            # Deform mesh in canonical space, then project to camera screen space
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
