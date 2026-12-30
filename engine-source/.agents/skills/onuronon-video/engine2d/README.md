# engine2d: character engine

Works beside the older engines and changes none of them. PixiJS 8 (MIT) is in `vendor/`. Rhubarb Lip Sync (MIT) comes with `npm install`.

Set up once, in this folder: `npm install` and `pip install numpy opencv-python mediapipe`. Chrome or Edge must be installed.

| Need | Command |
|---|---|
| Clean plates from a character's drawings | `python tools/build_character.py characters/NAME` |
| Full character sheet from the live rig | `node tools/sheet.js NAME sheets` |
| Mouth timing from a voice file | `node tools/lipsync.mjs voice.mp3 speech.json "spoken text"` |
| Look at chosen moments of a scene | `node tools/shots.js PROJECT out.jpg 0.5,2,4` |
| Quick test video | `node tools/render.js PROJECT out.mp4` |
| **Make a film: mistakes, mouth, sound, length, checks** | `python tools/film.py FOLDER --pictures`, a video of one or more scenes: `python tools/film.py SCENE1 SCENE2 --video movie.mp4` |
| **List what the engine can do, and tell the skill** | `python tools/capabilities.py` (film.py runs it too), result in `docs/CAPABILITIES.md` |
| Test the engine itself after a change | `node tools/stress.js PROJECT --scenes 100 --drawn 4 --seed 5` |
| **Check a film** (movement and pictures, one line of result) | `python tools/learn.py film PROJECT` |
| The few rules to read before work | `python tools/learn.py brief engine2d` |
| New character from photos | `python tools/person.py find|scan|draw|rig NAME`, see `docs/CHARACTER_SHEETS.md` |
| **New film from a template** | `python tools/new_film.py FOLDER --people clerk,lady --place room --time night --weather storm` (drawn by code) or `--background room.jpg` (a picture), see `docs/SCENES.md` |
| **Manim 2D mathematics in the scene**: on a board, on paper, in the air, full screen; people write it themselves | `"is": "board", "maths": "lesson.py"` in `scene.json`, see `docs/MATHS.md` and `template/lesson/`. Needs `pip install manim`. By hand: `python tools/maths.py FOLDER` |
| Dress any character by code, in seconds | `python tools/clothes.py NAME suit --color "#3a3430" --tie "#25405e"` |
| Dress a woman | `python tools/clothes.py NAME dress --color "#5d3140" --vest "#c9a86a" --figure woman` |
| Make a person for the background, no photo, about two minutes | `python tools/extra.py waiter --hair short --color "#3a2a1e" -- suit --color "#222"`, or `--hair updo --woman -- dress` |
| Back view of a character made before it existed | `python tools/back_view.py NAME` (new characters get it by themselves) |
| Body ratios of a character | `python tools/proportions.py NAME` |
| Free drawing model on this computer | `python tools/draw_model.py status|install|remove` |
| Film with a flying camera, animals, crashes | `python tools/new_film.py FOLDER --cinema`, then `node tools/cinema_check.js FOLDER OUT` |
| Prove the lessons still work | `python tools/learn.py test` |

Read `docs/PIPELINE.md` before a scene and `docs/CHARACTER_SHEETS.md` before a new character.

## How it draws
- Head and torso are drawings from several angles. Named landmarks bend one drawing toward the next while turning.
- Eyes, brows and mouth are removed from the drawings and drawn live, so blink, gaze, expression and speech always work.
- Arms, hands, legs and shoes are drawn by code from a skeleton in centimetres. A sleeve is one shape from shoulder to cuff.
- `core/motion.js` plans walking, sitting, picking up and gestures from the footsteps, so a standing foot cannot slide. `core/film.js` plays a `scene.json`.
- `tools/back_view.py` makes the back from the drawings that exist: from exactly the other side an outline is the same, mirrored. The hair is combed by code in the person's own colours, the coat gets a back seam.
- `core/wear.js` draws hats and skirts from every angle; a skirt follows the hips, knees and feet. `core/crowd.js` plans who stands and walks where; the physics moves them.
- `core/physics.js` is the real world: every person, animal and object has weight and size. People see a meeting come and step aside (the power law measured on real crowds), a hard bump makes a person stagger or fall, things fly, bounce, roll and tip over (cannon-es, MIT licence, in `vendor/`). `core/gait.js` turns such a path into footsteps, walking or running, bracing, falling and getting up.
- `core/beasts.js` draws and moves dog, horse, sheep and birds, with the footfalls of a real walk, trot and gallop.
- `core/cinema.js` with `core/places.js` is the second player: a camera that really stands in the place and flies, runs, turns and tilts through it. Read `docs/CINEMA.md`.
- `tools/maths.py` writes down every line of a Manim 2D scene for every moment; `core/maths.js` draws them through the camera of the scene. `maths/onuronon_maths.py` is what a lesson imports.
- `core/props.js` draws the things people hold; `core/closeup.js` is the camera from above.
- `core/scene.js` checks the scene file, puts everybody's actions in one order, and fills in reactions, gestures and shots when the scene asks for it.
- Every frame depends only on its time. `renderAt(12.3)` gives the same picture in any order.

## Limits today
- Head tilt is good to about 12 degrees up and 20 down without extra drawings.
- Clothing code covers a long coat with breeches (17th and 18th century), a suit with waistcoat, tie and long trousers, and a long dress. A new garment is one function in `GARMENTS` of `tools/clothes.py`, a new hat one line in `HATS` of `core/wear.js`. No glasses, coat or children yet.
- Background people share one line drawing with other hair, jaw and colours. They are for the background; a leading part needs a face of its own.
- Animals are dog, horse, sheep, pigeons and far birds. They are drawn by code, without fur in detail. A new animal is one entry in `core/beasts.js`.
- In the cinema player people do not speak with moving lips yet. Use a `scene.json` for dialogue.
- Hands do not hold on to people or animals.
- Places drawn by code (room, street, country, sea) have several planes, but the camera cannot walk round people.
- One place per scene file. `film.py` joins scenes with a cut.
- Handing over is made for things one hand can hold. A close-up from above shows arms, not heads.
