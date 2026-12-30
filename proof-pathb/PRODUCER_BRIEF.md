# PRODUCER BRIEF — Path B Proof Test (real 2D rig), Elena 12s

Paran judged Phase 1 pilot 1/10: flat cutouts, ellipse overlays, no expression/lipsync/eyes/body/camera. He chose Path B: real 2D rig tool technique. This proof decides viability. Quality above speed. Honest defects, no hype.

Read first: ~/workspace/romantic-anime/REALITY_CHECK.md, REALITY_ANTIGRAVITY.md, final-phase1/elena_turnaround_sheet.png + elena_expression_viseme_sheet.png (original character design — keep identity: chestnut long hair, gold crescent hairclip, ivory pin-tuck blouse, cream cardigan, hazel eyes).

## Tool reality (verified by producer)
Inochi Creator = GUI/OpenGL editor, no headless automation on this VM; Live2D/Moho not usable free on Linux here. Puppet format is open (JSON+textures). ACCEPTABLE: author rig programmatically and render with faithful mesh deformation of layered parts (triangulated mesh warp per part, parameter-driven, like Inochi2D/Live2D runtime), labelled exactly in report. Also export an Inochi2D-style puppet description (JSON: parts, meshes, parameters, bindings) as rig file if feasible.
FORBIDDEN: flat PIL compositing, whole-image bob/zoom as "animation", ellipse/sticker blink or mouth pasted over painted face, loudness lip-sync. That was the 1/10 failure.

## Deliverable spec — 12.0s, 1920x1080, 24fps, ONE continuous shot
Medium close-up Elena (bust, face large in frame), simple soft background (rainy station bokeh ok, keep focus on character).
Timeline:
- 0.0–2.5s: she looks off-camera left, sad/worried; eyes flick toward camera FIRST, head follows turning ~25° toward viewer, blink mid-turn.
- 2.5–7.5s: spoken line ~5s, e.g. "If I don't say it now… I never will." Expression shifts sad → hesitant hope during line. One arm/hand gesture (hand rises to chest / clutching cardigan) with shoulder movement.
- 7.5–12s: silent emotional hold, slight head tilt, slow blink, breathing, hair sway settle, gaze softens.
- Camera: continuous slow push-in whole shot (scale ~1.0→1.25), no cuts.
Pass criteria: no sticker overlays/ghost features; M/B/P closures + AA/OO visemes within ±1 frame of phonemes; head turn without smearing/seams/tearing; emotion readable muted; one consistent art style/identity; hair/clothes secondary motion.

## Build requirements
1. Layered parts as separate transparent PNGs in proof-pathb/parts/, assembled = exact character: hair_back, neck, torso_blouse, cardigan, arm_upper/fore/hand (gesture arm separate, painted underneath at shoulder), face, ear(s), eye whites, irises+pupils+highlight, upper/lower lids+lashes, brows, nose (if separate), mouth viseme set (closed, AA, EE, OO, FV, rest/sad, smile-hesitant), hair_front/bangs, side hair locks L/R, hairclip. Paint underneath occlusion (face under bangs, torso under hair, etc.). Generate with your image tools at high res, derive/clean programmatically; director will check assembly seams. Parts sheet image showing all parts + assembled neutral.
2. Rig: per-part triangulated mesh; parameters: head_angle_x (turn), head_angle_y, head_tilt, eye_gaze_x/y, eye_blink L/R, brow_raise/angle, mouth_viseme + mouth_open/form, body_lean, shoulder, arm_gesture, hair_sway (spring lag), breath. Deformation must be mesh warp (vertices move, texture follows), parallax between layers on head turn (face features shift vs hair vs head silhouette — fake-3D like Live2D).
3. Voice: Kokoro (Apache-2.0, local pip) preferred female voice; else Piper. No paid APIs. Save wav.
4. Lip-sync: Rhubarb Lip Sync (MIT, download official release) phoneme→viseme timing JSON; mouth driven by that, ±1 frame. Save timing file.
5. Render: proof-pathb/elena_pathb_proof_12s.mp4 (H.264+AAC), QA frames every 0.5s in proof-pathb/qa/, parts_sheet.png, rig.json (parts/meshes/params/bindings), animation curves/timeline in code or JSON, PROOF_REPORT.md (tool labelling exactly, method, pass/fail per criterion self-assessed honestly, defects, effort log).
6. Self-check frames visually before finishing; fix seams/ghosting/smearing. If parts cannot assemble or deformation tears, say so in report with evidence — do not fake.

Work dir: ~/workspace/romantic-anime/proof-pathb/. Neon-Medium only (you), no paid APIs/subscriptions. GitHub: do not push; producer handles. video-production-tool untouched.
