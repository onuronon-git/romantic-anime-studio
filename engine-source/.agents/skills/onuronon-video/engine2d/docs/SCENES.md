# Scene files

A film is one file, `scene.json`. No engine code is written for a new film.
1. Start: `python tools/new_film.py ../../../../Projects/MY_FILM --people clerk,lady --place room --time night --weather storm` (drawn by code; `--background room.jpg` uses a picture). With two people it is already a playing scene: they talk and hand over an object.
2. Edit `scene.json` only, and put the voice files in `assets/`.
3. `python tools/film.py MY_FILM --pictures`: names every mistake, makes the mouth movement, places and mixes the voices, sets the length, runs all checks, and saves one picture of every shot (`renders/shots.jpg`).
4. `python tools/film.py SCENE1 SCENE2 --video movie.mp4`: renders the scenes and joins them. Slow, and not on the owner's computer unless they ask.

A mistake is said in plain words ("clerk has no action "wlak". Did you mean "walk"?"). A note is only information, for example when an action had to wait because the body was still busy. Moments: `node tools/shots.js PROJECT out.jpg 1,4,8`.

Places are in centimetres: x to the right, z toward the camera, height up. x 0 is the middle of the picture, z 0 is the floor line `set.floor`.

| Part | Fields |
|---|---|
| `set` | `image`, `width` (its width in px), `ground` (two objects of known size, see PIPELINE.md) or one object plus `horizon`, `floor` (picture y of the line z = 0), optional `centre`, `x0`, `brightness`, `depth` (cm to the back wall), `dust` 0 |
| `light` | `candle`, `day`, `night`, `studio`, or an object with your own values (see `LIGHTS` in core/film.js) |
| `things` | `is`: `chair` (at [x, z], yaw, height), `table` (at [x, z], height, r), or a thing a hand can take: `apple`, `ball`, `book`, `paper`, `cup`, `candle`, `flask`, `bulb`, `magnifier`, `quill`, `key` (at [x, height of its middle, z]). `r` is only needed for another size than usual. Extras: `yaw`, `color`, `text` (paper, book; `\n` = new line), `open` (book), `fill` (colour in a cup or flask), `on` (bulb) |
| `actors` | name: `character` (folder name), `at` [x, z], `yaw` (0 looks at the camera, 90 to the right, -90 to the left), `do` (list below) |
|  | `hat`: `tophat`, `bowler`, `fedora`, `straw`, `sunhat`, `tricorn`, `wide`, `cap`, or with colours `{ "is": "bowler", "color": "#3a2a1e", "ribbon": "#7a2020" }` |
|  | `height` 80 to 215 cm, `age` 2 to 110 (below 16 a child, with a child's proportions, steps and reach), `legs`: `short`, `long` trousers |
|  | `coat`: `lab`, `long`, `travel`, `rain`; `glasses`: `round`, `gold`, `horn`, `half`, `pincenez`, `monocle`, `sun`; both also as `{ "is": "lab", "color": "#f4f2ea" }` |
| `crowd` | people in the background, see "Crowds" |
| `voice` | `who`, `at` (a second, or `after+0.6` = after the line before), `audio`, optional `to` (whom it is said to), `text` (better mouth). Without a sound yet: `duration` in seconds instead of `audio`. `film.py` makes the mouth and mixes the sound |
| `duration` | a number, or `"auto"`: ends shortly after the last word and movement |
| `auto` | `true`: people act by themselves, see "Two people" |
| `shots` | `"auto"`, or a list with `from`, `on` (one actor, a thing, `a+b`, or a place [x, h, z]), `size` (`wide`, `full`, `medium`, `bust`, `close`, `tight`, `insert` = a hand and a thing, or cm of picture height), `f` (aperture: 1.2 very soft background, 8 all sharp), `shift` and `shiftTo` (share of the picture width, height), `push` (0.9 moves closer), `follow` (camera goes along), `focus` ([[second, actor], ...] moves the focus), `steady`, `angle` (15 to 90: the camera looks down on a table, see below), `turn` (degrees round the table) |

`do` is a list of `[second, action, ...]`. `"after"` starts when the last action of this actor has ended, `"after+0.5"` half a second later. `"line 2+0.4"` is 0.4 s after the start of the second spoken line, `"end 2-0.3"` just before it ends. So the acting stays right when a voice changes.

| Action | Example |
|---|---|
| walk, turn | `[2, "walk", [90, 40]]`, `["after", "turn", -60]`, or to a person or thing: `[2, "walk", "guest"]` |
| sit, stand | `[8, "sit", "chair"]`, `[14, "stand"]` |
| pick | `[0.5, "pick", "apple"]` (walks into reach, takes it with the free hand, holds it) |
| give | `["end 1+0.2", "give", "guest", "apple"]`: walks there (to the front of a chair), holds it out, the other one takes it. Without a name: what is in the hand |
| put | `["after", "put", "stand"]`: lays it on a table or at `[x, height, z]`; it stays there and can be taken again |
| inspect | `["after", "inspect", 2]`: lifts what the hand holds before the eyes, looks at it for 2 seconds |
| write | `["after", "write", "note", 4]`: writes the `text` of a paper that lies on a table, with a quill in the hand; also a lesson of Manim on paper or, with chalk, on a board (`docs/MATHS.md`). The words appear under the point of the pen |
| hold | `[2, "hold", "mum", 1.5, [140, 30]]`: takes the hand of somebody; with a place both walk there in step, then hold on for 1.5 s. Without a place they stand hand in hand |
| touch | `[4, "touch", "guest", 1.6]`: a hand on the shoulder; a child reaches the arm of a grown person |
| wipe | `["after", "wipe", "board"]`: with a sponge in the hand, see `docs/MATHS.md` |
| look | `[3, "look", "camera"]`, an actor, a thing or a turn in degrees; a fourth value looks back ahead after so many seconds |
| gesture | `[9, "gesture", "explain", 1.4]`: explain, both, point, finger, think, fist, hold, chest, stop, wave, shrug; `{ "side": "L" }` for the other hand |
| feel, nod | `[6, "feel", "surprised"]`, `[13, "nod", 2]` |
| point | `[4, "point", "apple", 1.5]`: a thing, a person, a place or a term on a board, see `docs/MATHS.md` |
| bang | `[5, "bang"]`: wind-up, the fist strikes, the picture shakes a little |

## The camera goes round the people

`"space": "room"` (or `street`, `meadow`, `stage` = empty; `{ "place": "room", "time": "night" }`) instead of `set` gives the same scene real depth. Everything else stays: people, voices, hands, boards. A shot then also knows:

| Field | Meaning |
|---|---|
| `round` | from which side, degrees: 0 from the front, 90 from the right; `[-40, 60]` travels round them during the shot. Left out: the engine finds a side where nobody stands in the way |
| `high` | height of the lens in cm, also `[from, to]` |
| `mm` | lens, 24 wide to 85 long |
| `over` | a person whose shoulder is in front, for conversations |

No `crowd` there (use film.js), no `"angle"`. `film.py` checks movement and saves pictures of every shot.

## Two people

`"auto": true` fills in what nobody wrote. What you write always wins.
- The listener turns to the speaker, looks, leans in a little, and nods in the pauses of the voice, not at a fixed beat.
- People move as people do: eyes, head, body, then feet. They turn the short way, on the first and last steps of a walk (`walk` then `after turn` becomes one movement), and step aside for less than about 80 cm. So give the goal only, never extra turns. A thing in the hand hangs loose until it is used, a pen rises over the hand. Who writes looks at the point of the pen or chalk; the face concentrates and is content afterwards.
- The speaker looks at the partner, glances away now and then, and makes gestures on longer sentences with a free hand.
- People who face each other stand half open to the camera, so both faces are seen.

`"shots": "auto"` makes the pictures: a wide one first, then the speaker, the listener in long lines, and everybody when an object changes hands. For full control write your own list of shots.

After changes in `core/`, run `node tools/stress.js PROJECT --scenes 100 --drawn 4 --seed 5`: random scenes with random people, and scenes broken on purpose. It says which rule broke and in which scene.

## Close-ups of hands and things

`{ "from": 6, "on": "apple", "size": "insert", "follow": true }` follows the apple, also from hand to hand.
`{ "from": 9, "on": "note", "size": 34, "angle": 60 }` looks down on the table: wood, things with shadows, and the arms that reach in, all as solid shapes. Use it for writing, maps, tools, experiments. For writing leave `yaw` of the paper away: it then lies toward the writer, and `"shots": "auto"` looks over the writer's shoulder.
With `"shots": "auto"` these pictures are made for give, inspect, write and the first pick.

New thing: `Engine2D.PROPS.name = Engine2D.thing({ kind, r, hh }, (ctx, P, k, o) => ...)`. `kind` says how a hand takes it: `round`, `upright` (round the middle), `flat` (thumb on top), `thin` (between thumb and finger). `P(x, y, z)` gives the picture point of a place in cm on the thing; `Engine2D.lathe` draws turned shapes. The fingers fit themselves to `r`.

## Crowds
`"crowd": { "n": 14, "people": ["clerk", "lady", "worker", "maid"], "area": [-420, 420, -300, -90], "walk": 0.5, "hats": 0.4 }` fills the street behind the leading people. `python tools/new_film.py FOLDER --people NAME --crowd clerk,lady,worker,maid` writes it for you; run it again after adding names by hand, it copies the characters the scene names.

| Field | Meaning |
|---|---|
| `n` | how many people, 0 to 120. 10 to 20 fill a street |
| `people` | which characters; any character works, the background people are made for it |
| `area` | left x, right x, far z, near z in cm. Keep the near z below -60, or they hide the leading people |
| `walk` | share who walk by, 0 to 1. The others stand alone or talk in twos and threes |
| `hats`, `hat` | share with a hat; `hat` names one or several, otherwise they fit the person |
| `face` | `"camera"`, `"away"`, degrees, or a place `[x, z]`: then the standing ones do not talk, they watch. For an audience: `"walk": 0, "face": [0, 0]` |
| `seed` | another number, another crowd |

Nobody walks through anybody. The people see each other, the actors and the furniture, step aside and return to their way. In a group one talks and the others look and nod; people who meet look up, some greet. An actor who has to `walk` goes round furniture and round the other actors by himself. `film.py` measures it (`own_place`).

A list `[{ ... }, { ... }]` makes several groups, for example walkers far away and an audience near.

## From behind
Everybody can be seen from every side. `["after", "turn", 180]` shows the back, `"walk"` to a far z walks away from the camera, and a person near the camera with `"yaw": 150` looks over the shoulder at somebody farther back.

## Places drawn by code

`"set": { "draw": "room", "time": "night", "weather": "storm" }` is enough. No picture is needed; everything is vector shapes in real cm and moves.

| Field | Values |
|---|---|
| `draw` | `room` (study with window, shelves, desk, lamp), `street` (houses, gas lamps, wet stones), `country` (hills, farm, road, trees, grass), `sea` (pier, waves, boat, lighthouse) |
| `time` | `day`, `golden`, `dusk`, `night` |
| `weather` | `clear`, `windy`, `rain`, `storm`, `snow` |
| `wind` | own values `{ "base": 0.7, "gust": 0.6, "dir": 1 }`; trees, grass, smoke, rain, hair and coats use the same wind |
| `strikes` | seconds of the lightning, for example `[2.9, 8.1]` |

People stand at x -200 to 200 and z -60 to 60. One place per scene file: a film with several places is several scene files joined together. New place: a new entry in `E.SETS` (core/sets.js), with `sky`, `far`, `near`, `glow`, `over` and helpers in `E.setTools`.

## Mathematics on a board, on paper, in the air

`"board": { "is": "board", "at": [14, -46], "width": 190, "height": 88, "maths": "lesson.py" }`: Manim 2D lines, written by hand, wiped, pointed at, full screen. Everything about it: `docs/MATHS.md`.

## Light

Place, time and weather bring their own lamps. More lamps: `"lights": { "list": [{ "kind": "fire", "at": [60, 34, 24] }] }`. `"replace": true` removes the ones of the place, `"ambient": [r, g, b]` sets the light that is everywhere.
Kinds: `fire` (drawn as well), `lamp`, `window` (needs `size` [w, h] and `dir`; throws its panes on the floor and rays through dusty air), `sun`, `moon`, `lightning` (`times`). Fields: `at` [x, height, z] in cm, `color`, `power`, `reach` in cm, `flicker`.
Each lamp lights people, ground and landscape and throws the shadow. A person keeps the flat drawn colours and takes one tint from all lamps together, with a calm darker side and a thin bright edge toward the lamp, as in the Cosmos films. No airbrushed light on the body. Lightning fills the sky and lights the whole figure cold and bright.

## Acting

`"style": { "drawings": 15 }` holds each drawing of a person for two pictures at 30 per second, like hand-made animation; camera, light and weather stay smooth. 0 or nothing: every picture new. People who walk or turn are always drawn new for every picture. Motion blur of fast hands is off; `"blur": 1` switches it on. The walk follows measured human walking (`KNEE`, `THIGH`, `SOLE` in core/motion.js) with the feet nailed to the floor. Eyes look first, then the head, then the body.

Blur has to have a reason. Without `f` in a shot the lens follows the shot size: wide pictures are sharp, medium ones have a calm background, only close ones are soft. Give `f` (small = soft) only when the story needs it.

Wind-up, soft landing, held poses and eye jumps are always on; the amounts are in `Engine2D.ACT`.

New furniture: a function in `Engine2D.FURNITURE`.
