# EPISODE 1 PRODUCTION PLAN — "The Girl Who Never Said Goodbye" (~7m45s)

Basis: final-phase1/EPISODE_001_SCRIPT.md (24 shots, 6 scenes), Elena v2 rig proof (~7/10 close-up), Adrian not yet rigged.
Rule: quality gates per scene; Paran judges each scene before next. Neon-Medium only, no paid APIs.

## Shot capability map (current rig technique)
| Shot type | Shots in Ep1 | Can do now? | Notes |
|---|---|---|---|
| Close-up dialogue (bust) | 1.3, 3.3, 5.2, 5.3, 6.4 (~5) | YES proven | Elena rig; Adrian same pipeline |
| Medium single / two-shot bust | 1.2, 2.3, 2.4, 3.2, 3.4, 5.1, 6.2 (~7) | YES with work | Two rigs composited in scene space; OTS = foreground shoulder/head-back part needed |
| Establishing wide / interior wide | 1.1, 2.1, 3.1 (~3) | YES (bg art) | Layered painted bg + parallax + rain/light animation; no characters or small silhouettes |
| Insert close-up hands/objects | 2.3 fingers, 6.3 envelope, 6.5 letter (~3) | PARTIAL | Illustrated insert art + slight motion; hand quality is weak point — keep inserts short, stylized |
| Walking / tracking / full-body | 2.2, 2.5, 4.1 (~3) | NO (ceiling) | No walk cycle/full-body rig. Restage: medium tracking bust with moving bg parallax + bob, or silhouette wide. Honest restage, not fake walk |
| Silhouette/memory/wide action | 1.4, 1.5, 5.4, 5.5 (~4) | PARTIAL | Silhouette figures + train/doors as layered bg animation; Elena turn-away = back-view part set needed |
| Montage vignettes | 4.2 umbrella, 4.3 train interior, 4.4 apartment (~3) | PARTIAL | Bust two-shot seated (train) yes; umbrella share = medium + umbrella prop part; apartment = Elena bust + boxes bg |

Restaging principle: rewrite shot grammar to close/medium emotional coverage (romantic drama suits it); wides only as bg/silhouette. No walking close-ups promised.

## Assets to build
1. **Adrian rig** (same pipeline as Elena v2): master bust, 40+ parts, expressions, visemes, gesture arms (holding photo, pencil, envelope), back-of-head OTS part. Est. 1 directed session + 1 correction.
2. **Elena additions**: back-view/turn-away set, seated pose, umbrella-hold arm, tote/sketchbook props, tearful (have), letter-writing insert hands.
3. **Backgrounds (5 locations, layered)**: station rainy evening + train arrival/doors variant; campus afternoon; café evening interior; train interior night; Adrian apartment rainy night; Elena apartment (montage). Each: painted plate + fg/mg/bg layers + light variant. Generated art, director-checked, consistent palette.
4. **Props/inserts**: Polaroid photo, sketchbook + station drawing, blueprint tube, pencil, mugs, envelope + hairclip insert, letter page.
5. **Voices**: Kokoro Adrian (male voice blend, test 2-3 candidates for Paran), Elena locked (af_heart/bella blend v2). Rhubarb per line. VO narration Adrian.
6. **Music/SFX free-licence**: rain/train/café ambience generated or CC0 (verify licence per file, log in credits); piano/guitar: generate simple original motif locally (e.g. rendered MIDI piano, original composition by Antigravity) to avoid licence risk; no copyrighted tracks.

## Schedule (directed sessions, estimates)
- S1: Adrian rig + voice test → Paran gate
- S2: Backgrounds pack (station+café+campus) → gate
- S3: Scene 1 cold open (0:00–0:55) full — FIRST PRODUCTION CHUNK → Paran gate
- S4: Scenes 2–3 (campus+café dialogue)
- S5: Scene 4 montage + backgrounds train/apartments
- S6: Scene 5 promise (emotional peak, most correction rounds)
- S7: Scene 6 cliffhanger + assembly, mix, captions, thumbnail/title/description
Each scene: render → director frame check → correction round → Paran gate. Quota: stop at Neon-Medium limit, resume after reset.

## Quality gates
Per scene pass = expressions readable muted, lipsync ±1 frame, no seams/streaks, hand/prop inserts not crude, bg/character light matched, camera eased. Fail = correction round before proceeding; two failed rounds on a shot = restage shot.

## Risks/ceilings (honest)
Walking/full-body, profile >35°, hand-object interaction, two-character physical contact (wrist touch 5.4 — restage as insert/silhouette), train mechanical motion. Episode quality expectation: close-up drama ~7/10, wides stylized. If Paran wants full-body acting, Path A/human Live2D still the alternative.

## Recommended next chunk
Adrian rig + voice candidates + Scene 1 cold open (55s) as one gate package: proves two-character world, station bg, VO, memory flash — before committing to full episode.
