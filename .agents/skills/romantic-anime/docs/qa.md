# Quality Assurance, Continuity & Proof Gates

## 1. Phase-1 Proof Gates (Hard Stops)
Never begin full episode rendering until all four Phase-1 gates pass:
1. **Character Gate:** Adrian and Elena turnaround sheets (6 views) + expression sheets (10 expressions) + viseme specs inspected visually. Verify 1:7.5 proportions, face/hair/outfit consistency, body-to-head style match, 5-finger anatomically correct hands, and completed originality checklist.
2. **Environment Gate:** Rainy Train Station (`TRAIN_STATION_001`) layered plates + layer breakdown inspected. Verify perspective, lighting consistency, and parallax separation.
3. **Voice & Licence Gate:** Local Piper TTS samples generated for `ADRIAN_VOICE_01` and `ELENA_VOICE_01` across emotional directions; all voice/SFX licences verified `CLEARED` in `universe/voices/VOICE_LICENCES.md`.
4. **Pilot Scene Gate:** 30–45 s 1920x1080 MP4 rendered with `render_pilot.py`, continuity-checked, and verified by extracting frames at regular intervals and visually inspecting every extracted frame.

## 2. Automated Continuity Checker (`engine/continuity_checker.py`)
Runs before every render and fails fast on:
- Unknown `character_id`, `location_id`, `voice_id`, or `wardrobe` variant not present in `universe/`.
- Missing originality provenance checklist items in `character.yaml`.
- Unapproved or un-cleared voice/audio licences.
- Missing required visual assets or audio files.
- Screen-direction violations (e.g., character flipping sides across adjacent shots in the same location without a motivated camera move).
- Static shots lacking camera or environment motion.

## 3. Visual Inspection Protocol
After any image or video render:
1. Extract key frames (`ffmpeg -i <video> -vf fps=0.25 qc_frames/frame_%03d.png`) or open generated sheets directly.
2. Inspect every frame with `read_file` at medium/high resolution.
3. Check for: deformed hands, mismatched faces across shots, clipped text/subtitles, hard unblended composite edges, black/frozen frames, or audio/video duration mismatch (`ffprobe`).
4. **Mandatory Close-Up Anatomy & Accessory Checks (Every Scene, 200% Full-Res Crop):**
   - **Finger-Anatomy Close-Up Check:** Inspect every visible hand at 200% crop — verify 5-finger count, natural length ratios & taper, subtle nails, PIP/DIP/MCP knuckle creases, palm/thumb integration, correct left/right chirality, and cloth-pinch or prop-hold contact shadow/deformation.
   - **Elena Barrette Close-Up Check:** Inspect Elena's slim rounded matte-gold barrette at neutral and max head yaw (~32°) — verify capsule/oval silhouette with fully rounded ends (ZERO sharp points/horns), natural head curvature/hair-flow alignment, hair-strand overlap on lower edge, soft highlight + contact shadow, and zero crescent remnants in hair layers.
5. Log any known defects honestly in `production_docs/PHASE1_QA_REPORT.md` — never hide defects or label placeholders as final.
