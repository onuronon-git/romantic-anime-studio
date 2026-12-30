# Simple figures and paper effects (the older engines)

For quick, plain animation: a person who only stands, breathes, blinks, looks and speaks, a figure in the distance, a flag, a light ray, a dark object in front. No drawing of a new person is needed, a scene starts at once. For acting, hands that hold things, close walking, crowds or a likeness use `engine2d`.

Working example with all of them: `examples/page/simple_figures`. Copy it, change people, words and places. Functions: `studio.py api simple`. Load the scripts in the order of the example.

## Looks best
- Cut people at the chest, so the hands stay outside the picture (`scale: 3.1`, `y: 1170`), or keep `rightHandTarget` and `leftHandTarget` low and still.
- Show whole walking figures only small, in a wide shot. The knees and hands are plain, close up they look like a puppet.
- One style in a scene. Do not put these figures next to people of `engine2d`.

## `onuronon_global_character.js`: a person from settings
`const p = OnurononGlobalCharacter.createGlobalCharacter(svg, { id, preset, x, y, scale, initialYaw, mode, palette })`, then for every moment `p.update(t, {...})`.

| Setting | Values |
|---|---|
| `preset` | `modern_scientist`, `isaac_newton`, `marie_curie`, `albert_einstein`, `cosmos_faraday`; each is only a start, every value can be changed |
| `mode` | `waist_up`, `full_body` |
| `hairStyle` | `sleek_bob`, `scholar_locks`, `victorian_bun`, `einstein_wild` |
| `outfit` | a buttoned coat in any colours; `victorian_blouse` gives a long dress in `full_body`, the other names look the same |
| `facialHair`, `glasses`, `gender`, `noseProfile` | `mustache` or `none`; `round` or `false`; `male` or `female`; `aquiline` or `refined` |
| `palette` | `skinLight`, `skinMid`, `skinShadow`, `hairLight`, `hairMid`, `hairDark`, `coatLight`, `coatMid`, `coatDark`, `accentColor` and more |
| `update`: head | `yaw` -1 to 1, `pitch`, `headRot`, `gaze: {x, y}`, `mood` (`neutral`, `curious`, `focused`, `surprised`, `somber`), `blinkTimes` |
| `update`: speech | `whisperWords: [{ word, start, end }]` moves the lips |
| `update`: body | `x`, `y`, `scale`, `torsoLean`, `gaitMode: 'walk'`, `walkSpeed`, `rightPose`, `leftPose`, `rightHandTarget`, `showLeftArm: false` |

## The others
| File | Use |
|---|---|
| `onuronon_vector_v5.js` with `character_bible.js` (in `assets/characters`) and `onuronon_vector2d.js` | `OnurononVector2D.spawnCharacter(svg, 'marie_curie' or 'isaac_newton', { x, y, scale, mode, viewAngle })`: two finished portraits with blinking, brows, speech, side view (`turn`). `evaluateSpringLag` lets anything swing after a movement |
| `onuronon_dialogue_director.js` | `createDialogueDirector({ camera })`, `registerActor`, `addDialogueBeat({ speakerId, targetId, start, end, words, mood, shot })`, `lockGaze`, `scheduleHandoff`: two to four people of `global_character` look at each other, listen and nod |
| `onuronon_vector_hands.js` | `mountAnatomicalHand(group, socket, { side, pose, handLen })`: one large hand for a diagram. Poses: `open_explain`, `relaxed_walk`, `point_board`, `quill_write`, `flask_grip`, `compass_cradle`, `book_hold`, `desk_rest`, `fist_resolve` |
| `onuronon_mesh_rig.js` | `OnurononCinema2D.Mesh`: `evaluateWindRibbon` with `drawPaintedClothRibbon` for flags, scarves, curtains, ropes; `drawSpineMesh` bends any picture along a line (fish, snake, plant); `drawSkinnedLimb` bends a painted arm |
| `onuronon_cosmos_cinema.js` | `addForegroundOccluder(svg, 'apothecary_bottles', 'audience_shoulders' or 'desk_books', { side })`, `createVolumetricShaft` (light ray with dust, call `update(t)`), `mountFilmFinish` (dark edges, warm tone, grain), `cosmosDissolve` |

Tools that make parts from drawings or video: `build_turnaround_puppet.py`, `build_body_rig_puppet.py`, `vectorize_character_parts.py`, `extract_mocap_pose.py` (movement from a video, `mocapTrack`), `analyze_reference_face.py`, `audit_vector_rig.py`. Start each with `-h`.
