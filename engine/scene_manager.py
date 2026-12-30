#!/usr/bin/env python3
"""Data-driven Scene Manager for Paran's Romantic Anime Studio."""
import json
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent


def load_scene(scene_path: Path) -> dict:
    with open(scene_path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_location_bible(location_id: str, repo_root: Path = REPO_ROOT) -> dict:
    loc_dir = repo_root / "universe" / "locations"
    for p in loc_dir.glob("*.yaml"):
        with open(p, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        if data and data.get("environment_id") == location_id:
            return data
    raise KeyError(f"Unknown location_id: {location_id}")


def load_voice_bible(voice_id: str, repo_root: Path = REPO_ROOT) -> dict:
    p = repo_root / "universe" / "voices" / f"{voice_id}.yaml"
    if not p.exists():
        raise KeyError(f"Unknown voice_id: {voice_id}")
    with open(p, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def scene_total_duration(scene: dict) -> float:
    end = 0.0
    for shot in scene.get("shots", []):
        end = max(end, float(shot["start"]) + float(shot["duration"]))
    return end


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: scene_manager.py <scene.json>")
        sys.exit(1)
    s = load_scene(Path(sys.argv[1]))
    loc = load_location_bible(s["location_id"])
    print(f"Scene: {s['scene_id']} | Location: {loc['name']} ({s['lighting_variant']}) | "
          f"Shots: {len(s['shots'])} | Duration: {scene_total_duration(s):.2f}s")
