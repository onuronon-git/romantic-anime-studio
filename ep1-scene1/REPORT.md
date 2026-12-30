# PRODUCTION REPORT — Permanent Hairclip + Hand Fix, Adrian Rig & Episode 1 Scene 1 Cold Open

**Project:** *The Last Train* — Episode 1 ("The Girl Who Never Said Goodbye")  
**Builder:** Antigravity (Gemini Neon Medium) | **No paid APIs** | **100% Original IP**  
**Fallback Integrity:** `proof-pathb-v2/` left 100% untouched; `video-production-tool` untouched; GitHub NOT pushed.

---

## A. Hairclip Permanent Redesign (Elena v3)
- **Design Decision:** Replaced the sharp floating crescent hairclip permanently with a **slim rounded matte-gold barrette** (capsule/stadium silhouette, fully semicircular rounded ends, **zero points or horns**).
- **Construction (`ep1-scene1/src/build_elena_v3_parts.py`):**
  - Built at 4x supersampling (`ep1-scene1/parts_elena_v3/hairclip.png`), tilted ~24° above/behind Elena's right ear following her head curvature and side-hair flow.
  - Features soft contact shadow onto the chestnut hair, warm antique-bronze lower thickness bevel + subtle rear clasp hinge hint, satin matte-gold gradient with elongated upper highlight ridge, and **2 delicate curved chestnut hair wisps overlapping its lower edge** so it visibly pins her hair.
  - Removed 100% of old crescent remnants from `hair_front.png` and `hair_side_l.png` while preserving the crisp outer dark hair ink silhouette (verified at 250% crop after a correction pass that tightened `clip_mask` inside `fg_inner`).
  - Added dedicated `group == "hairclip"` 2.5D yaw-wrap deformation in `ep1-scene1/src/rig_engine.py` so the barrette hugs her curving temple cleanly up to ±32° yaw without detaching.
- **Bible, Skill Docs & Script Updated Permanently:**
  - `repo/universe/characters/elena/character.yaml` (all crescent mentions replaced with locked barrette design + updated `proportions.hands`)
  - `repo/universe/characters/adrian/character.yaml` (updated `proportions.hands`)
  - `repo/.agents/skills/romantic-anime/docs/character.md` (locked Elena barrette spec + permanent hand-pose library spec)
  - `repo/.agents/skills/romantic-anime/docs/qa.md` (mandatory 200% full-res close-up checks for finger anatomy + Elena barrette every scene)
  - `final-phase1/EPISODE_001_SCRIPT.md` (all 3 crescent mentions updated to `matte-gold barrette`, text only)

---

## B. Permanent Illustrated Hand-Pose Library (v3 — Correction Round 1)
- **Standard (`ep1-scene1/src/build_hand_library.py`):**
  - Rebuilt all 4 poses (`pinch_chest`, `relaxed`, `holding`, `reaching`) for both Elena and Adrian to **natural 1:1 finger-to-palm proportions** (shortened from spidery v2 lengths to middle finger ~0.95x palm length, widened palm & fuller tapered digits).
  - Clearly separated 4 fingers + smooth anatomical thumb (`middle > ring ≈ index > pinky`) with full-length inter-digital cleft outlines & shadow valleys so fingers never merge into a palm mass.
  - Tapered rounded fingertips (`tip_roundness = 0.50`) WITH clearly visible contoured anime fingernails (pale-rose/ivory nail plate, crisp cuticle U-arc, specular gleam) that survive 1x rig scale and 250% crop inspection.
  - Anchored MCP knuckle highlights/valleys, curved PIP/DIP joint creases + soft joint shading, and sculpted dorsal palm planes (central dorsal highlight, thenar mound shading, ulnar shadow plane, wrist cuff shadow) — removed floating back-of-hand crease line.
  - Added aligned split-layer Adrian Polaroid grip assets (`adrian_polaroid_grip_back.png` + `adrian_polaroid_grip_front.png`) sharing a 360x360 canvas so fingers sit behind the card and only the thumb + contact shadow sits in front of the card corner.
- **Deliverables (`ep1-scene1/hand_library/`):**
  - **Elena (female):** `elena_pinch_chest_left.png`, `elena_relaxed_left.png`, `elena_holding_left.png`, `elena_holding_right.png`, `elena_reaching_left.png`
  - **Adrian (male, +10% palm/knuckle breadth):** `adrian_pinch_chest_left.png`, `adrian_relaxed_left.png`, `adrian_holding_left.png`, `adrian_holding_right.png`, `adrian_reaching_left.png`, `adrian_polaroid_grip_back.png`, `adrian_polaroid_grip_front.png`
  - **Manifest & QA:** `ep1-scene1/hand_library/manifest.json` + large-scale neutral/in-scene QA sheet `ep1-scene1/hand_library/hand_library_qa_sheet.jpg`.

---

## C. Elena Proof v3 Gate (PASS — Correction Round 1 Verified at 250%)
- **Deliverables:**
  - `ep1-scene1/elena_proof_v3_12s.mp4` — 1920x1080, 24 fps, 12.00s, H.264 + AAC (`4.41 MB`), 0-frame drift Rhubarb lipsync.
  - `ep1-scene1/closeup_qa_sheet.jpg` — 250% full-res close-up QA sheet:
    1. Barrette at neutral (`t=6.0s`): razor-clean outer hair outline, zero crescent remnants, rounded matte-gold capsule with contact shadow & delicate overlapping hair wisps.
    2. Barrette at max yaw ~32° (`t=0.0s`): wraps cleanly around curved temple, zero sharp points, zero detachment.
    3. Fingers at cloth-pinch moment (`t=6.0s`): raised `arm_fore`/`hand` z-order cleanly in front of `hair_side_l` so fingertips are never clipped; all 4 fingers + thumb read individually with visible contoured nails, anchored PIP/DIP creases, palm planes, clean ribbed wrist cuff transition, and aligned cloth-pinch contact shadow + delicate radiating knit folds (`cardigan_pinch.png`) right beneath her pinching fingertips.
    4. Permanent hand-pose library v3 panel (Elena + Adrian, natural proportions).
  - `ep1-scene1/qa_contact_sheet.jpg` — 4x4 full-timeline contact sheet.

---

## D. Adrian Rig & Local Kokoro Male Voices (PASS)
- **Adrian Rig (`ep1-scene1/parts_adrian/`, 42 rig parts + OTS + Polaroid prop):**
  - Master bust (`ep1-scene1/assets/adrian_bust_master.jpg`, 864x1152) generated to match `repo/universe/characters/adrian/adrian_turnaround_sheet.png` and `elena_bust_master.jpg` 1:1 (dark espresso hair with off-center wave over left brow, deep warm-brown eyes with subtle lower amber crescent, matte deep-navy chore jacket with brass snap & folded cuffs, crisp off-white crewneck shirt, dark leather-strap rectangular wristwatch on left wrist).
  - Full 42-part rigged breakdown (12 male visemes/expressions, tear/blush/furrow overlays, wristwatch-equipped left forearm, `adrian_holding_left` hand from hand library) + dedicated **back-of-head OTS part** (`parts_adrian/adrian_ots_back_head.png`) + segmented Polaroid photo prop (`parts_adrian/prop_polaroid_cutout.png`).
  - Pre-render visual QA caught & fixed neck collar gaps, dark ear-nape triangles, and torso-arm sliver before rendering.
- **Rig Proof Deliverables:**
  - `ep1-scene1/adrian_rig_proof.mp4` — 1920x1080, 24 fps, 10.00s (`3.12 MB`): gaze shift, natural + slow blinks, -26°→+3° head turn, Rhubarb lipsync (18 cues), and gesture arm raising watch + 5-finger hand.
  - `ep1-scene1/adrian_qa_sheet.jpg` — 8-frame contact sheet + 200% close-up row (max yaw, lipsync/eyes, watch/hand).
- **Kokoro-82M (Apache-2.0) Local Male Voice Candidates (same Scene 1 VO line):**
  1. `ep1-scene1/voice_adrian_candidate_1.wav` (**Recommended Default**): `blend(0.70*am_michael + 0.30*am_adam)` — warm, grounded American baritone (8.78s).
  2. `ep1-scene1/voice_adrian_candidate_2.wav`: `blend(0.65*am_fenrir + 0.35*am_echo)` — deeper, slightly raspier introspective tone (8.54s).
  3. `ep1-scene1/voice_adrian_candidate_3.wav`: `blend(0.60*bm_george + 0.40*am_michael)` — softer literary mid-Atlantic warmth (9.72s).
  - Metadata & 13 available local Kokoro male voices logged in `ep1-scene1/audio/adrian_voices_metadata.json`.

---

## E. Episode 1 Scene 1 Cold Open (~55s) — COMPLETE (Correction Round 1)
- **Deliverables:**
  - `ep1-scene1/scene1_cold_open.mp4` — 1920x1080, 24 fps, 55.00s (`19.47 MB`), H.264 + AAC.
  - `ep1-scene1/scene1_qa_sheet.jpg` — 12-panel director QA contact sheet spanning all 6 beats (Shots 1.1–1.6).
- **Shot Coverage (honest staging within 2D rig ceilings, zero fake walks):**
  - **Shot 1.1 [0:00–0:08]:** Painted rainy coastal Platform 2 wide (`bg_station_wide_empty.jpg`), slow push-in, layered rain, approaching twin 6:15 commuter train headlights piercing the indigo mist + rain & distant rail rumble.
  - **Shot 1.2 [0:08–0:18]:** Adrian medium shot (left-of-center) holding creased Polaroid photo with **split-layer grip** (back fingers behind card, Polaroid in middle, front thumb gripping card corner cleanly aligned to his 6:15 wristwatch/cuff), contemplative blinks, VO narration (*"People always say..."* → 0.75s pause + distant train horn → *"But what if you never got the chance?"*).
  - **Shot 1.3 [0:18–0:26]:** Adrian 85mm close-up with decelerating amber commuter train window bokeh behind his shoulder, Polaroid photo foreground close-up with **split-layer grip** (4 fingers behind card edge, ONLY thumb + soft contact shadow in front of bottom-right card corner), Rhubarb-synced on-camera line (*"One year... and I still wait for the six-fifteen."* — 20 cues).
  - **Shot 1.4 [0:26–0:41]:** Dreamlike golden-rain memory flash — Over-The-Shoulder past softly defocused Adrian (`adrian_ots_back_head.png`) onto Elena v3 (new matte-gold barrette + rebuilt v3 5-finger pinch hand with visible nails & cloth-pinch shadow/folds + tearful expression + 39 Rhubarb cues on *"Adrian... promise me something."* / *"Anything."* / *"If one day I'm not here... please, don't hate me."*).
  - **Shot 1.5 [0:41–0:50.5]:** Present-day snap back; pneumatic door hiss + layered animated silver-steel sliding train doors opening on `bg_station_train_doors.jpg` to reveal empty warm-lit vestibule & wet puddles; **original generated solo felt-piano motif** enters at 44.2s.
  - **Shot 1.6 [0:50.5–0:55.0]:** Warm golden sunlight bloom transition + minimal serif end card `ONE YEAR EARLIER` (hairline rule shifted 16px lower, cleanly clear of the `YEAR` baseline) over final piano chord decay.

---

## F. Honest Defects & Known Ceilings (Post-Correction Round 1)
1. **Resolved in Correction Round 1:**
   - **Elena pinch hand & hand library proportions (FIXED):** Rebuilt all 4 poses for Elena & Adrian to natural ~1:1 finger-to-palm proportions with clearly separated fingers, tapered rounded fingertips with visible nails, anchored MCP/PIP/DIP knuckle creases, palm planes, and aligned cloth-pinch contact shadow + fabric folds (verified at 250% crop).
   - **Adrian Polaroid split layering (FIXED):** Split grip into back fingers (behind card) + Polaroid + front thumb with contact shadow (in front of card corner) in both Shot 1.2 (medium) and Shot 1.3 (18–26s CU).
   - **End card hairline spacing (FIXED):** Moved hairline rule 16px lower (`ty + th + 44`), cleanly clear of the `YEAR` baseline.
2. **Remaining Honest Defects & Ceilings:**
   - **Shot 1.2 Wrist-to-Prop Seam at Close Zoom:** Because Shot 1.2 composites the 2D split-layer Polaroid grip over Adrian's FK forearm (`hide_hand=True`), at 200% zoom there is a slight straight wrist-base seam where the 2D hand sprite meets the rigged wristwatch/cuff edge as the camera pushes in.
   - **Shot 1.3 Back-Finger Shading Simplicity:** In the Shot 1.3 foreground Polaroid close-up, the 4 back fingers peeking behind the right card edge use simpler flat occluded shading compared to the sculpted front thumb.
   - **2.5D Head Yaw Ceiling (~30–32°):** Both Elena v3 and Adrian maintain clean 2.5D mesh perspective up to ~28–32° yaw (at Adrian's `-26°` in `adrian_rig_proof.mp4`, the far eye approaches the cheek contour closely). Angles beyond ~35° still require dedicated 3/4-view swap assets.
   - **Hand Library Procedural Aesthetic:** The v3 hand library passes 250% crop inspection cleanly with natural proportions, separated fingers, nails, and anchored creases, though its shading remains slightly cleaner/more vector-crisp than hand-painted feature anime brushwork.
   - **Quota / Resource Status:** Zero quota blocks or errors encountered; all local renders (C mesh rasterizer, PIL, FFmpeg) completed cleanly.

---

## G. Licence Log Summary
Full provenance logged in `ep1-scene1/LICENCE_LOG.md`:
- **Voices:** Local Kokoro-82M ONNX (`Apache-2.0`) — zero paid APIs.
- **Lipsync:** Rhubarb Lip Sync v1.13.0 (`MIT`).
- **Music & SFX:** 100% original local DSP synthesis (rain, rail rumble, distant horn, pneumatic door hiss, original 7-note solo felt-piano motif) — zero copyrighted samples.
- **Visuals:** 100% original studio IP (`ELENA_001`, `ADRIAN_001`, original station plates & Polaroid prop).

---

## H. Key Deliverable Files
- `ep1-scene1/elena_proof_v3_12s.mp4` & `ep1-scene1/closeup_qa_sheet.jpg` & `ep1-scene1/qa_contact_sheet.jpg`
- `ep1-scene1/hand_library/` (10 transparent PNGs + `manifest.json` + `hand_library_qa_sheet.jpg`)
- `ep1-scene1/parts_elena_v3/` (42 parts + `parts_manifest.json`)
- `ep1-scene1/parts_adrian/` (42 parts + `adrian_ots_back_head.png` + `prop_polaroid_cutout.png` + `parts_manifest.json`)
- `ep1-scene1/adrian_rig_proof.mp4` & `ep1-scene1/adrian_qa_sheet.jpg`
- `ep1-scene1/voice_adrian_candidate_1.wav`, `voice_adrian_candidate_2.wav`, `voice_adrian_candidate_3.wav`
- `ep1-scene1/scene1_cold_open.mp4` & `ep1-scene1/scene1_qa_sheet.jpg`
- `ep1-scene1/LICENCE_LOG.md` & `ep1-scene1/REPORT.md`
