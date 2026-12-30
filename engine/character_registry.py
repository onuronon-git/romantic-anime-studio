#!/usr/bin/env python3
"""Character Registry loader and validator for Paran's Romantic Anime Studio."""
import json
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_registry(repo_root: Path = REPO_ROOT) -> dict:
    reg_path = repo_root / "universe" / "characters" / "registry.json"
    with open(reg_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_character_bible(character_id: str, repo_root: Path = REPO_ROOT) -> dict:
    reg = load_registry(repo_root)
    if character_id not in reg["characters"]:
        raise KeyError(f"Unknown character_id: {character_id}")
    entry = reg["characters"][character_id]
    yaml_path = repo_root / entry["bible_yaml"]
    with open(yaml_path, "r", encoding="utf-8") as f:
        bible = yaml.safe_load(f)
    return bible


def validate_originality(bible: dict) -> list[str]:
    errors = []
    prov = bible.get("originality_provenance", {})
    checklist = prov.get("checklist", {})
    required_true = [
        "face_shape_invented_not_traced",
        "hair_silhouette_and_color_distinct",
        "eye_design_distinct",
        "outfit_and_accessories_invented",
        "palette_distinct",
        "no_single_reference_image_copied",
    ]
    for key in required_true:
        if checklist.get(key) is not True:
            errors.append(f"Originality checklist failed: {key} != true")
    if str(checklist.get("resemblance_self_check_viewer_names_existing_character", "")).upper() != "NO":
        errors.append("Originality checklist failed: resemblance_self_check must be 'NO'")
    return errors


if __name__ == "__main__":
    reg = load_registry()
    for cid in reg["characters"]:
        bible = load_character_bible(cid)
        errs = validate_originality(bible)
        status = "OK" if not errs else f"ERRORS: {errs}"
        print(f"{cid} ({bible['name']}, {bible['identity']['height_cm']}cm): {status}")
