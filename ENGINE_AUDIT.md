# ENGINE AUDIT — Onuronon 2D Cartoon Engine (`engine-source/`)

**Audited:** 2026-12-30  
**Scope:** Read-only audit of `/home/hatch/workspace/romantic-anime/repo/engine-source/` (copied Onuronon video studio) against Phase-1 requirements for Paran's Romantic Anime Series Studio.  
**Rule:** `engine-source/` is kept untouched as reference; all new studio code, skills, and assets live in `repo/` outside `engine-source/`.

---

## 1. Executive Summary

The copied Onuronon repository is a mature, multi-engine video production studio (`onuronon-video`) built primarily for science/documentary films. Its newest character engine — **`engine2d`** (PixiJS 8 + GSAP + cannon-es + Rhubarb Lip Sync WASM + Puppeteer/Chrome headless frame capture + Python/FFmpeg assembly) — already solves a substantial portion of 2D animated production: deterministic time-based rendering (`renderAt(t)`), multi-angle head interpolation, live eyes/brows/mouths, procedural limbs/hands, walking/sitting/gesture motion planning, camera shots with push-in and depth-of-field rack focus, audio-driven Rhubarb viseme cues, and automated film QA (`learn.py`).

However, `engine2d` was designed for **historical science-explainer caricatures/likenesses** (Einstein, Newton, Tesla, clerk, lady) in flat graphic-novel/Cosmos ink style, rather than **original 1:7.5-proportion cinematic anime romantic drama**. Below is the detailed inventory of what exists, what is directly reusable, what must be extended, and what is missing.

---

## 2. Inventory of Existing Systems (`engine-source/`)

### 2.1 Top-Level Skill & Orchestration
- **`.agents/skills/onuronon-video/SKILL.md`** & **`studio/`** (`studio.py`, `engines.json`, `checks.py`, `measure.py`, `learn.py`, `PROJECT.md`, `UPGRADE.md`):
  - Multi-engine router (`engine2d`, `manim`, `cinema`, `motion`, `maps`, `text`, `photos`, `stage`, `simple`, `edit`, `media`, `sound`, `voice`).
  - Built-in self-learning QA loop (`learn.py`) that records defects as numeric/image checks so regressions are caught automatically.

### 2.2 `engine2d` (Core Character & Scene Engine)
- **Runtime (`engine2d/core/`, 22 JS modules):**
  - `character.js`, `head.js`, `hand.js`, `wear.js`: Multi-angle drawn head/torso plates (`front`, `three_quarter`, `profile`, generated `back`) with landmark-based warping during head turns; eyes, brows, and mouth erased from plates and rendered live; skeletal arms, hands (with `handTrack` wrist/finger interpolation), legs, shoes, skirts, and hats in centimetres.
  - `motion.js`, `gait.js`, `physics.js`, `crowd.js`, `beasts.js`: Footstep-locked walking (`gait.js`), sitting, picking up, gestures, eye-then-head-then-body lead timing, real-world gravity/collision (`cannon-es`), and crowd avoidance.
  - `film.js`, `scene.js`, `stage.js`, `space.js`, `closeup.js`, `light.js`, `ink.js`, `props.js`: Plays declarative `scene.json` files with floor-plane perspective calibration (`GROUND` + `floorScale`), shot list (`wide`, `full`, `medium`, `bust`, `close`, `tight`, `insert`), `push`, `shiftTo`, aperture `f` depth-of-field, focus rack (`focus`), and lighting presets.
  - `cinema.js`, `places.js`, `sets.js`: Code-drawn multi-plane places (`room`, `street`, `country`, `sea`) with weather (`storm`, `rain`, `bolt`), time of day, and flying camera (`--cinema`).
- **Tools (`engine2d/tools/`, 24 Python/Node scripts):**
  - `build_character.py`, `person.py`, `back_view.py`, `proportions.py`, `clothes.py`, `extra.py`, `sheet.js`: Automated character plate cleaning, 60-point facial landmarking, 18-ratio body proportion verification, procedural garment dressing, and 6-sheet live rig proof generator (`sheet.js`).
  - `lipsync.mjs`: Uses `rhubarb-lip-sync-wasm` (MIT) + `ffmpeg` to turn any voice audio + transcript into timed mouth-shape cues (`A`–`H`, `X`) and a 50 Hz loudness envelope (`env`) for subtle head accents.
  - `new_film.py`, `film.py`, `render.js`, `shots.js`, `film_check.js`, `learn.py`, `stress.js`: Deterministic headless Chrome/Puppeteer frame capture, contact-sheet inspection (`shots.js`), and automated motion/visual regression checks.
- **Vendor Dependencies (`engine2d/vendor/` & `package.json`):**
  - PixiJS 8 (MIT), `cannon-es` (MIT), `rhubarb-lip-sync-wasm` (MIT), `puppeteer-core` (Apache-2.0), `gsap.min.js` (GreenSock standard licence — keep licence notice, do not mislabel as MIT), `nature_fx.js`.
  - **Environment note on this Linux host:** `engine2d/node_modules/` is not installed, and neither Chromium/Chrome nor `opencv-python`/`mediapipe` is installed on this host. Therefore `engine2d`'s Puppeteer/Chrome renderer cannot execute natively here without installing Chrome + npm dependencies; our Phase-1 Python/PIL/Cairo/FFmpeg pipeline bridges this cleanly while preserving 100% schema compatibility with `engine2d` for Paran's Windows workstation (where Chrome/Node/Remotion are installed).

### 2.3 Sound, Voice, & Editing Modules
- **`sound/`** (`sound.py`, `composer.py`, `rights.py`, `rights.json`, `SOUND_LICENCES.md`):
  - Enforces a strict **licence-clearance gate** before export (`CLEARED` status required for all audio/media). Strongly aligned with Paran's commercial/original-IP rule.
- **`scripts/`** (`mix_episode_audio.py`, `render_captions.py`, `audit_motion_quality.py`, `audit_vector_rig.py`, `build_character_bible.py`):
  - Useful reference scripts for audio mixing, captions, and rig auditing.
- **`assets/`**: Legacy `simple` engine modules (`onuronon_global_character.js`, `onuronon_vector_v5.js`, `onuronon_dialogue_director.js`, `onuronon_nature_fx.js`, etc.) — explicitly preserved as legacy in `studio/PROJECT.md`, not suitable for hero anime acting.

---

## 3. Reusability Matrix for Romantic Anime Studio

| Capability Needed | Existing in `engine-source/` | Verdict | Action for Romantic Anime Studio |
|---|---|---|---|
| **Declarative JSON scene format** | `engine2d/template/scene.json` (`set`, `light`, `actors`, `voice`, `shots`) | ✅ **Reuse & Extend** | Extend schema with `location_id`, `lighting_variant`, `parallax_layers`, `character_id` registry refs, `expression` presets, and `subtitle`/`audio_timeline` tracks. |
| **Audio → Viseme lip sync** | `engine2d/tools/lipsync.mjs` (`rhubarb-lip-sync-wasm`, MIT) + 50 Hz loudness envelope | ✅ **Reuse** | Adopt exact Rhubarb cue set (`X, A, B, C, D, E, F, G, H`) mapped to our 7 anime visemes (`REST, MBP, AA, EE, OO, FV, L`). Provide a zero-dependency Python fallback envelope/phoneme-to-viseme generator when Node WASM is unavailable. |
| **Character proportion & QA checks** | `engine2d/tools/proportions.py`, `learn.py`, `shots.js` | ✅ **Reuse pattern** | Enforce 1:7.5 anime head-to-body ratio, chirality/hand checks, and automated frame extraction + continuity verification. |
| **Licence-gate sound pipeline** | `sound/rights.py`, `SOUND_LICENCES.md` | ✅ **Reuse rule** | Mandate `CLEARED` licence provenance for every voice model, ambient bed, and SFX in `universe/voices/VOICE_LICENCES.md`. |
| **Multi-layer parallax & camera** | `engine2d/core/film.js` (push, shiftTo, DoF, rack focus) + `cinema.js` (multi-plane) | ⚠️ **Extend** | `engine2d` scenes default to 1 flat background image (`set.image`) or procedural Cosmos sets (`room/street/country/sea`). Romantic anime requires **5 painted/illustrated parallax layers** (`background`, `midground`, `foreground`, `lighting`, `atmosphere`) per location with depth-weighted camera parallax. |
| **Hero anime character rendering** | `engine2d/core/character.js` + `head.js` (drawn head + procedural limbs) | ⚠️ **Major Upgrade Needed** | `engine2d`'s procedural arms/clothes (`suit`, `dress`, `doublet`) and bold-ink science-caricature style do not meet portrait-grade 2D anime romantic drama quality. Need anime-proportioned illustrated plates/rigs (matching head & body linework/shading), modern wardrobe (navy jacket, cream cardigan, jeans), and anime expression presets (10 emotions including `shy`, `in-love`, `crying`, `angry-controlled`). |
| **Character Registry & Continuity Checker** | None (characters are ad-hoc folders in `characters/NAME`) | ❌ **Gap — Build New** | Build `universe/characters/registry.json` + `engine/character_registry.py` + `engine/continuity_checker.py` to validate character IDs, fixed wardrobes, screen-direction seating rules, and asset completeness before render. |
| **Multi-character local TTS voice bible** | `voice` engine uses single narrator cloned voice (Colab Maya 2) | ❌ **Gap — Build New** | Build local multi-character TTS pipeline using locally installed **Piper** (`en_US-joe-medium` CC0 for `ADRIAN_VOICE_01`, `en_US-ljspeech-medium` Public Domain for `ELENA_VOICE_01`), with per-emotion pacing/pause profiles and Kokoro Apache-2.0 as documented Phase-2 upgrade path. |
| **Environment Bibles (5 recurring sets)** | Only generic `room`, `street`, `country`, `sea` | ❌ **Gap — Build New** | Create YAML environment bibles + spatial continuity maps + 4 lighting variants (`morning`, `afternoon`, `evening`, `rainy`) for University Campus, Coffee Shop, Adrian's Apartment, Elena's Apartment, and Train Station. |
| **Subtle anime acting & hair/cloth physics** | `head.js` blinks/gaze; no secondary hair/cardigan physics | ❌ **Gap — Build New** | Add subtle breathing, natural blink cadence (every 3–5 s + on head turns), gaze shifts, hair/jacket wind sway, and rain-on-clothing rim lighting. |

---

## 4. Technical Gaps & Phase-1 Bridge Strategy

1. **No headless Chrome / `node_modules` on current Linux build host:**
   - `engine2d/tools/render.js` requires `puppeteer-core` + Chrome. Rather than modifying `engine-source/` or stalling Phase 1, we build our Phase-1 Python rendering & validation engine in `repo/engine/` (using `PIL`, `numpy`, `scipy`, `cairo`, `ffmpeg`, and local `piper`) that reads the **same data-driven JSON scene schema** (`episodes/episode_001/scenes/pilot_station_hook.json`) and exports 1920x1080 24fps MP4s.
   - When Paran runs on his Windows machine (which has Chrome, Node, Remotion, and HyperFrames), the exact same character sheets, layered location plates, viseme JSONs, and scene configs drop straight into `engine2d`/Remotion.
2. **Technique references from `REFERENCES.md` (licence-checked, zero code copied):**
   - **animeStudio (MIT):** Inspired our modular skill structure (`SKILL.md` + per-domain docs) and declarative JSON scene schema.
   - **Rigby2D (MIT/Apache-2.0 design):** Informed our 5-layer parallax scene model (`background`, `midground`, `foreground`, `lighting`, `atmosphere`) and depth-weighted camera offset.
   - **psd2live (GPL editor — reference only; RigIR MIT):** Informed our named parameter-preset expression architecture (brows, eyelids, pupils, mouth, blush, tears) so expression sheets and live animation never drift.
   - **Rhubarb Lip Sync (MIT):** Directly matches `engine2d/tools/lipsync.mjs` mouth-cue taxonomy (`X, A, B, C, D, E, F, G, H`).
   - **Kokoro (Apache-2.0) & Piper (external CLI, per-voice licences):** Piper is available locally right now with CC0/Public Domain voices; Kokoro is documented as the Phase-2 emotional-range upgrade.

---

## 5. Recommended Upgrade Roadmap

- **Phase 1 (Current):** Establish original IP character/environment/voice bibles, `romantic-anime` skill, character & environment proof sheets, data-driven JSON scene manager + continuity checker, local Piper voice samples + viseme tracks, Episode 1 full script, and a 30–45 s 1920x1080 rainy station pilot proof MP4.
- **Phase 2:** Install `engine2d` Node dependencies (`npm install`) on Windows workstation, add modern anime garment templates (`navy_jacket`, `knit_cardigan`, `jeans`) to a forked `engine2d` extension, integrate Kokoro-82M (Apache-2.0) for richer emotional TTS, and adopt full 9-axis head deformation / hair pendulum physics.
