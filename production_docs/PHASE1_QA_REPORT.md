# Phase 1 QA & Continuity Report — Romantic Anime Series Studio

**Date:** 2026-12-30  
**Scope:** Phase-1 Deliverables `(a)`–`(g)` per `PRODUCER_BRIEF_PHASE1.md`  
**Automated Continuity Check:** `python3 engine/continuity_checker.py episodes/episode_001/scenes/pilot_station_hook.json` → **PASSED (0 errors, 0 warnings)**

---

## 1. Deliverable Gate Status

| Deliverable | File(s) | Quality / Honest Status | Notes |
|---|---|---|---|
| **(a) Engine Audit** | `ENGINE_AUDIT.md` | ✅ **Complete** | Full read-only audit of `engine-source/` (`engine2d`, `sound`, `studio`), reusability matrix, and `REFERENCES.md` licence notes. `engine-source/` untouched. |
| **(b) Skill & Docs** | `.agents/skills/romantic-anime/SKILL.md` + 5 domain docs | ✅ **Complete** | Covers `character.md`, `environment.md`, `voice.md`, `scene.md`, `qa.md`. |
| **(c) Character Proof Sheets** | `universe/characters/adrian/adrian_turnaround_sheet.png`<br>`universe/characters/elena/elena_turnaround_sheet.png`<br>`universe/characters/elena/elena_expression_viseme_sheet.png`<br>`universe/characters/adrian/adrian_expression_viseme_sheet.png` | ✅ **3/4 Portrait-Grade Illustrated**<br>⚠️ **1/4 Rig-Derived Phase-1 Proof (labelled)** | Adrian turnaround (6 views), Elena turnaround (6 views), and Elena expression+viseme sheet (10 expressions + 7 visemes) are original portrait-grade anime illustrations with verified 1:7.5 proportions, 5-finger hands, and consistent chirality (Adrian left-wrist watch, Elena right-ear crescent hairclip).<br>**Known blocker:** `gemini-nano-banana-3` returned HTTP 503 capacity unavailable during Adrian's expression sheet generation; `adrian_expression_viseme_sheet.png` is honestly labelled as a Phase-1 rig-derived proof built directly over Adrian's approved turnaround head. |
| **(d) Environment Proof (Rainy Station)** | `universe/locations/train_station_layers/01..05*.png`<br>`train_station_rainy_composite.png`<br>`train_station_layer_breakdown.png` | ⚠️ **PyCairo/PIL Phase-1 Procedural Proof** | Clean 5-layer parallax separation (`01_background`, `02_midground`, `03_foreground`, `04_lighting`, `05_atmosphere`) + 6-panel breakdown sheet. Rendered via PyCairo/PIL because `gemini-nano-banana-3` returned HTTP 503 capacity unavailable for the painted station plates. Clearly labelled as Phase-1 PyCairo/PIL proof. |
| **(e) Pilot Scene Proof (30–45s 1080p MP4)** | `episodes/episode_001/output/pilot_station_hook_1080p.mp4` | ✅ **Complete & Visually Verified** | 40.0 s, 1920x1080, 24 fps, H.264 + AAC voiced audio (local Piper TTS + original procedural rain/station ambient bed). 5 shots with multi-layer parallax camera push-in, animated 3-depth rain + puddle splashes, subtle breathing/blinking, viseme lip-sync overlays, and cinema subtitles. |
| **(f) Voice Samples + Licences** | `universe/voices/samples/*.{wav,mp3,visemes.json}`<br>`universe/voices/VOICE_LICENCES.md` | ✅ **Complete & Commercially Cleared** | 10 voice samples (5 emotions × 2 leads) + 5 pilot scene lines via local Piper CLI (`en_US-joe-medium` **CC0**, `en_US-ljspeech-medium` **Public Domain**). Zero paid APIs. |
| **(g) Episode 1 Full Script Draft** | `episodes/episode_001/script/EPISODE_001_SCRIPT.md` | ✅ **Complete** | Full ~7m45s 6-act script with scene/shot/dialogue/emotion/camera directions plus Season 1 arc beats & Episode 2 payoff notes. |

---

## 2. Visual QC Iterations & Fixes Applied
1. **Adrian Expression Sheet Anchor Fix:** Initial automated overlay placement placed brows/mouth too low; inspected `adrian_expression_viseme_sheet.png`, recalibrated face landmark anchors (`by=0.320`, `ey=0.372`, `my=0.482`), and re-verified clean alignment.
2. **Station Breakdown Sheet Label Fix:** Initial 20pt labels clipped across panel borders; reduced to 15pt and softened `04_lighting` radial cones, then re-verified clean layout.
3. **Pilot Video Chroma/Flood-Fill Keying Fix (Initial + Director Correction Round 1):**
   - Eliminated faint horizontal studio guide lines behind Adrian (`dist < 54`).
   - Fixed Elena S04 close-up matte: switched expression portrait keying to a cool-grey studio detector (`B >= R - 2`, `dist < 22`, `sat < 14`) seeded strictly from top/left/right borders (protecting 100% of her warm ivory blouse from bleed), plus a targeted side hair-gap interior pocket pass that removes both trapped cool-grey triangles inside her hair-neck loop cleanly.
4. **Station Composite & Bench Fix (Director Correction Round 1):**
   - Replaced clipped rectangular radial-gradient fills on the wet concrete platform with platform-clipped full-canvas radial gradients, replaced the rectangular mist band with a smooth vertical Gaussian mist array, and removed the bottom-left foreground corner box — eliminating all translucent rectangle seams.
   - Rebuilt the waiting bench in 1-point perspective aligned to the station vanishing point with backrest, seat slats, 4 grounded steel legs, and a floor contact shadow.
   - Re-rendered `pilot_station_hook_1080p.mp4` (40.0 s, 1920x1080, 24 fps) and visually verified all 8 extracted QC frames (`frame_01.png`–`frame_08.png`).

---

## 3. Deviations, Known Defects & Blockers
- **Working defaults used (per Producer Brief §0):** Names *Adrian* & *Elena*, 5 locations, *The Last Train*, English-first.
- **Nano Banana HTTP 503 capacity blocker:** Affected Adrian's illustrated expression sheet and painted station background plates. Resolved honestly via turnaround-derived rig expression overlays (labelled) and PyCairo/PIL 5-layer station art (labelled). Can be upgraded seamlessly by dropping replacement PNGs into the exact same paths once capacity returns.
- **Piper prosody limitation:** Local Piper neural voices (`en_US-joe-medium`, `en_US-ljspeech-medium`) are crisp, fast, and 100% CC0/Public Domain, but have narrower emotional inflection than future local Kokoro-82M (Apache-2.0) upgrades.
- **`engine2d` Chrome/Node environment:** `engine-source/.../engine2d` requires `npm install` + Chrome/Puppeteer (not installed on this Linux build host). Phase-1 Python/PIL/Cairo/FFmpeg renderer bridges this while keeping JSON scene and Rhubarb viseme schemas compatible with `engine2d` for Paran's Windows workstation.
