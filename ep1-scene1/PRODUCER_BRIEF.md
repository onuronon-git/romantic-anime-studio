# PRODUCER BRIEF — Permanent hairclip+hand fix, then Ep1 Scene 1
Director: Muse for Paran. Builder: Antigravity Neon-Medium only. No paid APIs. Original characters only.
Context: proof-pathb-v2 Elena rig (~7.1/10). Paran: gold crescent hairclip reads tiny/sharp/unnatural (crop sent); fingers still not perfect. Fix PERMANENTLY, then Episode 1 chunk per ../proof-pathb-v2/EP1_PRODUCTION_PLAN.md.

## A. Hairclip permanent redesign
Replace crescent entirely. New locked design: slim rounded matte-gold barrette (capsule/oval, fully rounded ends, NO points/horns), worn above/behind her right ear pinning side hair, following head curvature/hair flow, correct layering (a few hair strands over its lower edge, barrette over main hair mass), soft highlight + contact shadow, believable thickness/clasp hint. Must look natural at full-res close-up and at max head yaw (~32deg), in expressions clip and turnaround identity. Repair/regenerate parts/hairclip.png and any hair parts with crescent baked in; check master bust/sheets references. Update bible: ../repo/universe/characters/elena/character.yaml (replace all crescent mentions) + skill docs ../repo/.agents/skills/romantic-anime/docs/character.md and qa.md (locked design + close-up check). Note: script mentions crescent in later scenes — update ../final-phase1/EPISODE_001_SCRIPT.md mentions to barrette for consistency (text only).

## B. Hands permanent standard + library
Rebuild gesture hand(s) illustrated standard: 5 fingers correct count/length ratios/taper, knuckle creases, nails, palm/thumb anatomy, correct chirality, cloth pinch with fabric deformation/shadow. Build permanent hand-pose library parts: pinch_chest, relaxed, holding (photo/envelope), reaching — reusable transparent PNG parts in ep1-scene1/hand_library/ with manifest + QA close-up sheet at large scale on neutral + in-scene. Lock standard in character.yaml proportions.hands + docs/qa.md: finger-anatomy close-up check mandatory every scene (count, lengths, nails, knuckles, chirality, pinch contact).

## C. Proof v3 gate (must pass before Scene 1)
Re-render same 12s proof as ep1-scene1/elena_proof_v3_12s.mp4 (1920x1080 24fps) with new barrette+hands. QA: ep1-scene1/closeup_qa_sheet.jpg with full-res crops: barrette neutral, barrette max yaw, fingers at pinch moment, hand library poses. Inspect your own crops critically; fix until no sharp object, no finger defects visible at 200% crop.

## D. Adrian rig + voices
Same pipeline/standards (hands library male variants): master bust from ../repo/universe/characters/adrian/ turnaround identity (navy chore jacket, white shirt, rectangular leather watch), 40+ parts, expressions, 8 visemes, gesture arms incl holding photo, back-of-head OTS part. Deliver ep1-scene1/adrian_rig_proof.mp4 (~10s: gaze/blink/head turn/line lipsync/gesture) + adrian_qa_sheet.jpg. Kokoro local male voice candidates 2-3 (licence-clean, log voices+licence), samples ep1-scene1/voice_adrian_candidate_*.wav same line, Rhubarb lipsync for chosen/default.

## E. Scene 1 cold open ~55s
Per script Act I shots 1.1-1.5 (../final-phase1/EPISODE_001_SCRIPT.md): rainy station establishing, Adrian medium VO, close-up photo, Elena memory flash dialogue, train doors empty platform + piano note, end card ONE YEAR EARLIER. Elena v3 + Adrian rigs, layered station bg + rain, train headlights/doors as layered animation, photo prop (blurred silhouettes, original), Kokoro voices + Rhubarb, rain ambience + original generated piano motif (licence log ep1-scene1/LICENCE_LOG.md; generated/CC0 only, verify). Restage honestly within rig ceilings (no walk). Director-check frames; correction round. Deliver ep1-scene1/scene1_cold_open.mp4 1920x1080 24fps ~55s + scene1_qa_sheet.jpg.
If quota/time prevents E finishing well, finish A-D excellently and state exactly what remains; do not rush scene quality.

## F. Report
ep1-scene1/REPORT.md: barrette design decision, hand library, QA evidence, Adrian, voices, Scene1 status, honest defects/ceilings, licence log summary, files. Do NOT push GitHub (director does), do not touch video-production-tool. Work dirs: copy/adapt proof-pathb-v2 src into ep1-scene1/src as needed; keep v2 intact as fallback (copy parts to ep1-scene1/parts_elena_v3 etc).
