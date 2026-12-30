#!/usr/bin/env python3
"""
Automated Continuity & Proof-Gate Checker for Paran's Romantic Anime Studio.
Validates character IDs, originality checklists, wardrobes, locations, screen-direction,
asset existence, and commercial voice licences before rendering.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from character_registry import REPO_ROOT, load_character_bible, load_registry, validate_originality
from scene_manager import load_location_bible, load_scene, load_voice_bible, scene_total_duration


def check_scene(scene_path: Path, repo_root: Path = REPO_ROOT) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    scene = load_scene(scene_path)
    reg = load_registry(repo_root)

    # 1. Location check
    loc_id = scene.get("location_id")
    try:
        loc = load_location_bible(loc_id, repo_root)
    except KeyError as e:
        errors.append(str(e))
        loc = None

    if loc:
        variant = scene.get("lighting_variant")
        if variant not in loc.get("lighting_variants", {}):
            errors.append(f"Invalid lighting_variant '{variant}' for {loc_id}")
        for layer in loc.get("parallax_layers", []):
            lf = repo_root / layer["file"]
            if not lf.exists():
                warnings.append(f"Parallax layer file not yet present on disk: {layer['file']}")

    # 2. Resolution & duration sanity
    res = scene.get("resolution", [])
    if res != [1920, 1080]:
        errors.append(f"Resolution must be [1920, 1080], got {res}")
    dur = scene_total_duration(scene)
    if dur < 1.0:
        errors.append(f"Scene duration too short: {dur}s")

    # 3. Per-shot checks (character ID, originality, wardrobe, voice licence, motion, screen direction)
    last_side: dict[str, str] = {}
    for shot in scene.get("shots", []):
        sid = shot["shot_id"]
        cam = shot.get("camera", {})
        z0, z1 = cam.get("zoom_start", 1.0), cam.get("zoom_end", 1.0)
        p0, p1 = cam.get("pan_start", [0, 0]), cam.get("pan_end", [0, 0])
        if abs(z1 - z0) < 1e-4 and p0 == p1:
            warnings.append(f"{sid}: static camera (no push/pan); ensure environment/acting motion compensates.")

        for c in shot.get("characters", []):
            cid = c["character_id"]
            if cid not in reg["characters"]:
                errors.append(f"{sid}: unregistered character_id '{cid}'")
                continue
            bible = load_character_bible(cid, repo_root)
            for oe in validate_originality(bible):
                errors.append(f"{sid} / {cid}: {oe}")
            w = c.get("wardrobe", "default")
            if w not in bible.get("wardrobe", {}):
                errors.append(f"{sid} / {cid}: unknown wardrobe '{w}'")
            for sk, sp in bible.get("sheets", {}).items():
                if sk in ("turnaround", "expressions") and not (repo_root / sp).exists():
                    warnings.append(f"{cid}: missing proof sheet '{sp}'")

            # Screen direction continuity (left vs right)
            pos = c.get("position", "")
            side = "left" if "left" in pos else ("right" if "right" in pos else "center")
            if side in ("left", "right") and cid in last_side and last_side[cid] != side:
                if not cam.get("motivated_line_cross", False):
                    warnings.append(
                        f"{sid} / {cid}: screen-direction flip ({last_side[cid]} -> {side}) "
                        f"without motivated_line_cross=true"
                    )
            if side in ("left", "right"):
                last_side[cid] = side

        for d in shot.get("dialogue", []):
            vid = d["voice_id"]
            try:
                vb = load_voice_bible(vid, repo_root)
                if vb["tts_engine"].get("commercial_status") != "CLEARED":
                    errors.append(f"{sid}: voice {vid} is not CLEARED for commercial use")
            except KeyError as e:
                errors.append(f"{sid}: {e}")

    return errors, warnings


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: continuity_checker.py <scene.json>")
        sys.exit(1)
    errs, warns = check_scene(Path(sys.argv[1]))
    for w in warns:
        print(f"[WARN]  {w}")
    for e in errs:
        print(f"[ERROR] {e}")
    if errs:
        print(f"CONTINUITY CHECK FAILED ({len(errs)} errors, {len(warns)} warnings)")
        sys.exit(2)
    print(f"CONTINUITY CHECK PASSED (0 errors, {len(warns)} warnings)")
