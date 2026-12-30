# FLAW FIX REPORT — Elena rig v2 (director-checked)

Clips: elena_pathb_proof_v2_12s.mp4 (12.0s 1920x1080 24fps), elena_expressions_test.mp4 (10.5s).
Rounds: Antigravity Neon-Medium build round + director correction round 2 (6 items). No paid APIs.
Detail per code change: FIX_NOTES.md. Evidence: qa/ frames, qa_contact_sheet.jpg, expressions_contact_sheet.jpg.

| # | Flaw (v1) | Status | Evidence |
|---|---|---|---|
|1|Crude tiny claw hand, no cloth pinch|FIXED (partial ceiling)|qa/frame_06.0s: illustrated hand, fingers/palm proportion, knuckle shading, pinch shadow; still simpler than artist hand|
|2|Tear streaks / rain over face|FIXED|frame_00/06 clean face, rain behind character only|
|3|Happy-arc blink only|FIXED|natural+sad_slow+happy variants; happy sliver closed in round 2 (expr_10.0)|
|4|OO small, visemes crude, white-block teeth|FIXED|8 visemes redrawn shaded; lipsync 26 cues 0-frame drift|
|5|Temple edge, shoulder indentation|FIXED|frame_00 max yaw clean|
|6|Head turn 25° ceiling|PARTIAL/CEILING|~32° clean, 35° max usable; >35 needs 3/4 swap asset|
|7|Expression range limited|FIXED|expressions clip: neutral/sad/surprised/angry/embarrassed-blush/tearful/smile readable|
|8|Hair rigid sheet|FIXED|3 springs, tip separation, bangs bounce|
|9|Neck/shoulder seams, blouse transparency band|FIXED|chin shadow, collar shadow, opaque blouse (frame_06)|
|10|Ears prominent/flat|FIXED|tucked, shaded, yaw occlusion; tiny dark loop by right ear remains minor|
|11|Pointy chin|FIXED|softened jaw|
|12|Gaze robotic|FIXED|saccades, micro-drift, lid gaze-Y|
|13|Linear timing/camera|FIXED|eased turn+overshoot, gesture anticipation, irregular breath, smootherstep push-in|
|14|BG lighting mismatch|FIXED|warm rim light hair/shoulder, unified grade, crisper bokeh|
|15|Voice emotion flat|FIXED|Kokoro blend softer cadence + pause, Rhubarb re-verified|

Director score: ~7.0–7.3/10 emotional close-up (v1 6–6.5). Not claimed 7.5: hand still procedural-simpler, hair strands limited, profile ceiling, single bg. Plateau note: further rounds on same assets = diminishing; next quality jump needs Adrian rig + scene variety, not more Elena micro-polish.
