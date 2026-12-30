---
name: romantic-anime
description: >-
  Production studio skill for Paran's original 2D anime-inspired romantic drama series.
  Governs original IP character bibles, 5-layer parallax environments, free local TTS voice
  identities with viseme lip-sync, data-driven JSON scenes, subtle cinematic acting, and
  automated continuity/QA gates. Extends the copied Onuronon engine (`engine-source/`).
---

# Romantic Anime Series Studio Skill

This skill governs all creative and technical production for Paran's original 2D anime-inspired romantic drama series (starting with *The Last Train*, Episode 1).

## Core Principles (Non-Negotiable)
1. **Original IP Only:** Every character, outfit, hairstyle, location, script, and audio track must be 100% original. Never trace, copy, or prompt "in the style of [existing anime/character]". Every character bible must pass the originality provenance checklist (`docs/character.md`).
2. **Source-of-Truth Bibles:** Never redefine a character, location, or voice in an ad-hoc prompt. Always read from `universe/characters/`, `universe/locations/`, and `universe/voices/`.
3. **Proof Gates Before Production:** Character turnaround + expression sheets and layered environment proofs MUST be inspected and approved before animating full episodes.
4. **No Paid APIs / Commercial Licence Clearance:** Only free/local tools and commercially cleared assets (MIT/Apache-2.0/BSD/CC0/Public Domain). Record licence provenance for every voice, SFX, and music bed.
5. **Cinema Over Exposition:** Show emotion through silence, gaze, blink, breath, lighting, and framing rather than static talking heads or exposition dumps.
6. **Honest Reporting:** Never label placeholder artwork as final/portrait-grade. Always extract and inspect rendered frames before declaring a render complete.

## Repository Layout
- `engine-source/` — Read-only reference copy of Onuronon `onuronon-video` (`engine2d`, `sound`, `studio`). Never modify.
- `engine/` — Romantic Anime studio extensions:
  - `character_registry.py` — Loads & validates `universe/characters/registry.json` and character YAMLs.
  - `scene_manager.py` — Validates and resolves data-driven JSON scene configs (`episodes/*/scenes/*.json`).
  - `audio_lipsync.py` — Local Piper TTS generator + Rhubarb/envelope viseme cue builder.
  - `continuity_checker.py` — Automated wardrobe, asset, screen-direction, and licence checker.
  - `render_pilot.py` — 1920x1080 multi-layer parallax + subtle acting + lip-sync MP4 renderer.
- `universe/` — Permanent series bibles (`characters/`, `locations/`, `voices/`, `style_guide/`).
- `episodes/episode_NNN/` — Per-episode `script/`, `storyboard/`, `scenes/`, `audio/`, `assets/`, `output/`, `qc_frames/`.
- `templates/` — Starter JSON/YAML templates for new scenes, characters, and locations.
- `production_docs/` — QA reports, continuity logs, and release manifests.

## Workflow & Domain Docs
Read the relevant domain guide before working in that area:
- **Characters & Originality:** [docs/character.md](docs/character.md)
- **Environments & Parallax:** [docs/environment.md](docs/environment.md)
- **Voices, TTS & Lip-Sync:** [docs/voice.md](docs/voice.md)
- **Scenes, Camera & Acting:** [docs/scene.md](docs/scene.md)
- **QA, Continuity & Proof Gates:** [docs/qa.md](docs/qa.md)

## Quick Commands
```bash
# 1. Validate character registry & continuity for a scene
python3 engine/continuity_checker.py episodes/episode_001/scenes/pilot_station_hook.json

# 2. Generate local Piper TTS voice lines + viseme cues
python3 engine/audio_lipsync.py --scene episodes/episode_001/scenes/pilot_station_hook.json

# 3. Render 1920x1080 24fps scene video
~/workspace/ramanujan-1729/venv-manim/bin/python engine/render_pilot.py --scene episodes/episode_001/scenes/pilot_station_hook.json

# 4. Extract QC frames for visual inspection
ffmpeg -i episodes/episode_001/output/pilot_station_hook_1080p.mp4 -vf fps=0.25 episodes/episode_001/qc_frames/frame_%03d.png
```
