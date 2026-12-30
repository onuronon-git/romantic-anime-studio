# FLAW-FIX BRIEF v2 — Elena rig (director defect list, Paran: "way better but lots of flaws, solve each")

Work dir: ~/workspace/romantic-anime/proof-pathb-v2/ (copy of v1 src/assets/audio; v1 at ../proof-pathb/ for reference, do not modify v1).
Same 12s spec/timeline/line as v1. PLUS second clip expressions test (below).
Forbidden unchanged: no flat compositing, no ellipse/sticker overlays, no loudness lipsync. Identity unchanged.

## Defects to fix (director frame inspection v1)
1. HAND (worst): tiny claw-like, fingers too thin/short, palm blob, wrist bent wrong, sleeve cuff band cuts diagonally, forearm too thick vs hand. Fix: illustrated-proportioned hand (fingers ~palm length, tapered, knuckle shading, nails subtle), natural wrist, fingers gently clutching cardigan with cloth pinch shadow/fold deformation under fingertips, cuff follows forearm.
2. Tear-line streaks under eyes / rain streaks crossing face: remove rain overlay over character entirely (bg rain only, masked), clean eyelid cover seams.
3. Blink: only happy-arc. Add blink variants: natural (downward arc), sad/slow (heavy lids, lower lid up), happy (arc). Use natural mid-turn, sad-slow in hold; happy only in expression clip smile.
4. OO mouth too small/red-circle; all visemes redraw illustrated consistent: closed, AA (teeth+tongue+cavity shaded, not white block), EE, OO (larger sculpted), FV (teeth on lip), L, rest-sad, smile. Smooth crossfade/scale transitions, mouth corner movement with expression.
5. Temple edge at max yaw + left shoulder indentation: clean hair_front/side roots, shoulder inpaint.
6. Head turn ceiling 25° parallax: push to ~35° quality using stronger feature parallax + ear occlusion/scale, nose shift, far-eye compression, hair silhouette shift; no tearing. Report honest max clean angle.
7. Expression range: add parameters/variants — sad, surprised (brows up, eyes wide, small open mouth), angry (brows down-in, tight mouth), embarrassed (blush layer + gaze down + wavy small mouth), tearful (glossy eyes, tear bead, trembling lip), smile. Brow shapes per expression, not just translate.
8. Hair physics: strands separation at tips, lag+overshoot settle, side locks independent phase, bangs slight bounce; no rigid sheet look.
9. Neck/shoulder: chin shadow on neck, neck shorter/natural, collar sits on neck with shadow, shoulder seams hidden under hair, cardigan buttons consistent, blouse lower transparency/shading band fixed (opaque, soft fold shading).
10. Ears: too prominent/flat at front; tuck under hair more, inner shading, scale with yaw (far ear occluded).
11. Chin/jaw: overly pointy triangle; soften jaw curve slightly keeping identity.
12. Gaze: add saccades (quick flick + settle), micro gaze drift in hold, iris highlight stable, eyelid follows gaze Y.
13. Timing/easing: ease-in-out head turn with overshoot settle, gesture anticipation+follow-through, breathing irregular subtle (not metronome), camera push-in smooth ease (slow start/end), no linear robotic motion.
14. BG integration: warm rim light on hair/shoulder from station lights, cool ambient grade on character, soft contact shadow/vignette, bg slightly less blurred OR character depth-of-field match, color grade unified.
15. Voice emotion: Kokoro re-direct line with pause/softness (speed/pitch via generation params or SSML-like punctuation), keep Rhubarb sync ±1 frame re-verified.

## Deliverables in proof-pathb-v2/
- elena_pathb_proof_v2_12s.mp4 (1920x1080 24fps 12s)
- elena_expressions_test.mp4 (~10s: neutral→sad→surprised→angry→embarrassed/blush→tearful→smile+happy blink, each held, labels NOT burned; list timings in report)
- qa/ frames every 0.5s both clips, qa_contact_sheet.jpg, expressions_contact_sheet.jpg, parts_sheet.png (updated parts)
- rig.json updated, animation_timeline.json
- FIX_NOTES.md: per defect above: what changed in code/parts, honest status fixed/partial/ceiling
Self-check frames visually at full res; iterate internally until clean. Neon-Medium only, no paid APIs. Do not push GitHub.
