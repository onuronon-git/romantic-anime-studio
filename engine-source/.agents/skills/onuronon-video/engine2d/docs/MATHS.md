# Mathematics in a scene, made by Manim

`"board": { "is": "board", "at": [14, -46], "width": 190, "height": 88, "maths": "lesson.py", "start": 0.7 }` puts a blackboard into the scene. `lesson.py` is a normal Manim 2D scene in the film folder; `start` is the second at which it begins. `"is": "maths"` without a board lets the same lines stand free in the air. `film.py` plays the lesson itself when it has changed; only lines are handed over, never a video, so they stay sharp in a close-up. Example: `template/board/`.

| Field | Meaning |
|---|---|
| `at`, `yaw`, `width`, `height` | foot of the board [x, z], its turn, width of the writing field (16:9), height of its lower edge, all in cm |
| `class` | which scene, when the file holds several |
| `look` | `"clean"` = without the grain of chalk |

In the lesson: `from onuronon_maths import *` gives Manim, `Graph`, `Vec`, `helper` and five chalk colours. Everything stored as `self.NAME` can be named in the scene as `"board:NAME"`, also a part of a formula (`self.mass = self.law[2]`). `cue(self, "grow")` names a moment.
- `["board:mass+0.3", "point", "board:mass", 1.4]`: 0.3 s after it begins to appear, the person points at it for 1.4 s. The finger and the eyes follow a point that moves. `point` also takes a thing, a person or `[x, height, z]`.
- `[3, "look", "board:curve"]`, and in a shot `"on": "board:mass"` or `"from": "board:grow-0.5"`.

Stand the person about 45 cm beside the board's edge and in front of it (z about 10, board z about -46), turned half toward it (`yaw` 40 on the left side, -40 on the right). `film.py` checks that the writing is large enough, that nobody covers it, that the finger meets its target and that nothing is suddenly there. Photos and 3D scenes of Manim are no lines and do not come through.

Everything below is shown together in `template/lesson/` (52 s): paper, chalk, full screen, a formula that changes, a glide, formulas in the air.

- **On paper:** `"note": { "is": "paper", "at": [...], "r": 14, "maths": "lesson.py", "class": "Paper" }`. Light colours turn into ink by themselves. `write` with a quill follows the lines; without `start` the lesson begins when the pen touches the paper. Look at it with `"angle": 60, "turn": 90` (turn it until the writing stands upright).
- **Written by hand on the board:** `"chalk": { "is": "chalk", "at": "board" }` lies on the tray; then `[1, "pick", "chalk"], ["after", "write", "board"]`. No `start`. The person goes there alone and writes the line until its pause of 1.2 s; what no hand writes draws itself, so give the person a `self.wait(1.6)` and a `walk` out of the way. The person steps along with the line: up to 150 cm of writing with the right hand, 54 with the left, not higher than 165 cm.
- **Several lines:** every `["after", "write", "board"]` writes the next line of the lesson (a line ends at a pause of 1.2 s); `"board:end"` writes the line that begins with this name. While the person fetches chalk or walks, the lesson waits.
- **Wiping:** `wipe(self)` or `wipe(self, self.speed)` in the lesson. In the scene `"sponge": { "is": "sponge", "at": "board" }` and `["after", "pick", "sponge"], ["after", "wipe", "board"], ["after", "put", "board"]`: the sponge takes away exactly what it passes. Without a hand the board wipes itself.
- **Full screen without a cut:** `"full": [["board:grow-0.9", "board:law+2.4"]]` on a board, a paper or lines in the air: they lift off, fill the picture while the scene turns dark (`"dim": 0.88`), and go back. `"is": "screen"` is always full, from `start` to `end`.
- **The camera glides:** `"glide": 2.5` in a shot travels from the shot before instead of cutting. `"on": "board", "size": "board"` fills the picture with the board. Not from or to a picture from above.
- **In the air:** `"is": "maths", "at": [x, z], "width": 66, "height": 132`; stand it beside a person. A soft dark edge keeps it readable (`"edge"`: 0 to 1).
- **`start` may wait for another lesson:** `"start": "board:law+9.6"`.
- **Formulas that change into each other:** `ReplacementTransform`, `TransformMatchingTex`, `TransformFromCopy`; give letters that pass each other a `path_arc`.
- **Finger along a term:** `["board:law+4", "point", "board:law", 2.4, { "move": "under" }]`, or `"round"` for a circle. The person steps beside the term when the arm is too short; about 40 cm from its near end and 25 cm in front of the board no step is needed.
- `"board:pen"` is the point that is just being written; `look`, `on` and `point` accept it. With `"auto": true` everybody who has nothing else to do watches it and then looks back.
- A child writes shorter lines (the reach shrinks with the height); the check says how many cm are possible.
- **In a film.js film:** `worlds: { room: () => E.sceneWorld(SCENE, 'room') }`, where SCENE is the content of a scene.json with a number as `duration`. Run `python tools/maths.py FOLDER` after changing the lesson.
