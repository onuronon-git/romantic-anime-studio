# Production pipeline

Each step has a gate. Do not start the next step before the gate is passed, because a fault gets more expensive to fix with every step.

| Step | What is made | Gate |
|---|---|---|
| 1. Script and voice | Final text, voice file | Facts checked, voice approved |
| 2. Cue list | `speech.json` (mouth shapes, loudness) and key words with their times | Key words match the voice within 0.05 s |
| 3. Storyboard | One rough frame per shot: size, angle, who looks where, what moves | Story is clear without sound; shot sizes change between cuts |
| 4. Character sheet | Drawings, `character.json`, six sheets from the live rig | Every cell of the sheets looks right |
| 5. Set | Background in layers (far, middle, near) and where the light comes from | Person and set share one light direction and one floor line |
| 6. Blocking | Only the main poses, held, at the right times | Each pose reads as a black silhouette |
| 7. Animation | Moves between poses: eyes first, then head, then body, then hand; arcs; settle | `learn.py film PROJECT` passes; look at one strip of the fastest hand move |
| 8. Face and speech | Mouth, blinks on thoughts and head turns, gaze, brows on stressed words | Close shots watched at full size with sound |
| 9. Camera, focus, light | Camera moves, depth blur, warm and cool light, shadows, dust | `learn.py film PROJECT` passes |
| 10. Sound | Voice, room tone, movement sounds, music | Voice clear on a phone speaker |
| 11. Review | Test video, then your remarks | Every remark becomes a lesson (below) |
| 12. Final render | HyperFrames render | Full watch from start to end |

## Natural size and ratios
Every body part must fit the others, and every person or creature must fit the place.
- `python tools/proportions.py NAME` measures 18 body ratios (face, neck, shoulders, arms, hands, legs, feet, standing height). `person.py rig` runs it for every new character. A creature needs its own `kind`, `heightCm` and `ratios` from a real reference; children too.
- In a scene, name at least two objects of known size that stand on the floor at different depths, then take the size from them:
  `GROUND = [{ what: 'table', y: 725, px: 220, cm: 76 }, { what: 'bookcase', y: 602, px: 412, cm: 205 }]`, `pxPerCm = Engine2D.floorScale(GROUND)(feetY)`. `y` is where the object touches the floor, `px` its drawn height. With one object, give the eye level as second argument. Someone who walks away gets a new size from the new `feetY`.
- Publish `window.__ground = GROUND` and `window.__people = [{ dir, floor, pxPerCm }]` (one entry per character; `floor` is feetY). With one object also `window.__horizon`. `__ground = null` only when no floor or known object exists. `learn.py film` then checks both rules and fails a film that leaves them out.

## Rules of movement used in the engine
- Hands and heads speed up and slow down like real ones (`human` curve). Straight constant moves only for the camera.
- Body parts never start together. Eyes lead the head by about 0.1 s, the head leads the body by 0.1 to 0.3 s, the hand arrives last.
- A held pose still lives: breath, small eye darts, slight weight shift, hair settling after a turn.
- Hands: write only the held shapes in `character.handTrack(side, keys, body, { cuts })`. The engine turns the wrist inside human limits and moves the fingers straight from one shape to the next. Leave at least 0.4 s between two shapes; letting go of something may be faster.
- What a hand holds must be able to leave it: palm down or sideways to drop, palm up to carry.
- Falling, thrown and swinging things follow real physics (`Engine2D.fall` uses 9.81 m/s2).

## How the engine learns, and what it costs
The aim is that a lesson costs nothing after it is learned. There are three levels, and a lesson should climb to the highest one it can reach.

1. **Built in.** The engine is changed so the fault can no longer happen (example: `handTrack`). `learn.py builtin ID "how"` takes the rule out of the reading list.
2. **Checked by the computer.** `learn.py film PROJECT` is the only routine command. It reads the movement of the whole film as numbers in a few seconds, then makes a few pictures and measures them itself. The AI reads one line of result. An unchanged film is not checked again.
3. **Read before work.** Only rules that no program can check. `learn.py brief TOPIC` prints them, one line each.

When the owner corrects something:
1. Find the cause and fix it. Then capture the wrong and the right version: `node tools/film_check.js PROJECT DIR` (add `--motion-only` for movement).
2. `learn.py add ...` stores both. It refuses the lesson when the check cannot tell them apart. Movement is stored as numbers, pictures as one or a few small files.
3. Try to build it into the engine.

Settings improve by measurement: `tune-speech` and `tune-look` keep a new value only if it also scores better on moments that were not used in the search. Wishes of the owner are stored with `prefer`. `learning/history.jsonl` records the number of faults found at the first check of every film; that number should go down over time, and it is the honest measure of learning.

This does not train a drawing model.
