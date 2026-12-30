---
name: onuronon-video
description: >-
  Makes and improves science videos of any topic for the "Onuronon" YouTube channel and Facebook page:
  topic research, script, voice, 2D animated characters and drawn places, Manim mathematics, maps, motion
  graphics, archive photos, captions, sound and final export. Edits footage, B-roll and talking heads as
  documentary or After Effects films, downloads free videos, photos, music, sounds. Use it for any film, edit,
  scene, reel or animation, and for every change, upgrade, fix or lesson of the engines.
---

# Onuronon video studio

One tool, from the project folder:
`python .agents/skills/onuronon-video/studio/studio.py` (below `studio.py`; alone it lists its commands).

## Which engine
<!-- engines:start -->
| Engine | Use it for | Not for | Start from | Read |
|---|---|---|---|---|
| `engine2d` | Characters and drawn scenes: people of any age who act, speak, explain formulas; places, weather, crowds, animals, a free camera | maps, maths alone | `python engine2d/tools/new_film.py Projects/FILM --people clerk,lady --place room` | engine2d/README.md, it names the page for dialogue, free camera, maths, new persons |
| `manim` | Mathematics and physics: equations, graphs, geometry, 3D surfaces, neural networks, waves, mechanics | people, places | `examples/manim/manim_expert_2d.py` | references/manim-standards.md |
| `cinema` | Mathematics as cinema: Manim filmed in 3D: lens, depth, plots, SVG, people, vehicles, smoke, fire, water, glass; one take of 2 minutes, proven formulas | a plain flat explanation: `manim` | `examples/manim/cinema_one_take.py` | references/cinema.md |
| `motion` | Motion graphics: charts, callouts, interface mockups, glass cards, one-take transitions | telling a story with people | `examples/page/motion_elements` | references/motion.md, charts.md |
| `maps` | Maps and routes: globe, terrain, old borders, routes (`map` in `edit`); web maps | stays longer than 4 to 6 seconds | `examples/page/maps_routes` | references/maps.md |
| `text` | Text and captions: English and Bengali titles, cards over clips, quotes, numbers, captions | long text slides | `examples/page/text_two_languages` | references/text_cards.md; brand-and-style.md (web) |
| `photos` | Archive photos in depth: photos on layers with camera and focus; six documentary looks (navy, ink, gold, desk, parchment, brush) | moving characters | `examples/page/photos_in_depth` | references/photos.md |
| `stage` | Camera stage, nature, SVG places: lens, cuts, wind, rain and light over pictures and cutouts; SVG props | new characters: engine2d | `examples/page/vector_places` | references/stage.md |
| `simple` | Simple figures and paper effects: a person who stands, blinks and speaks, flags and cloth, light rays, dark objects in front | acting hands, likeness: engine2d | `examples/page/simple_figures` | references/simple.md |
| `edit` | Editing: After Effects style: flying camera, maps, charts, beat cuts, one take, cut-outs, B-roll, subtitles | drawing | `examples/edit/edit.json` | references/edit.md, references/world.md |
| `media` | Find and download: photos, videos, music, sounds, SVG, icons, PNG: free sources or own drawings, with licence proof | small effects: `sound` |  | references/media.md |
| `sound` | Sound for every film: effects, places, music, mix, licences; stop before export | speaking a text: `voice` | `examples/sound/sound.json` | references/sound.md |
| `voice` | The narrator: speech in the owner's cloned voice, Bengali or English | voices without consent | `examples/voice/narration.txt` | references/voice.md |
| `video` | Older tools: voice timing, joining and mixing scenes | new films: `edit`, `media`, `sound` |  | references/audio-media-pipeline.md |
| `board` | Evidence boards: boards with archive photos, one long camera |  | `examples/film/cinematic_film_scene.py` | ../cinematic-film/SKILL.md |
| `onetake` | One-take promos: 10 to 30 second promos without a cut |  |  | ../onetake/SKILL.md |
| `shorts` | Automatic shorts: quick shorts from stock films |  |  | ../moneyprinterturbo-video/SKILL.md |

Written from `studio/engines.json`.
<!-- engines:end -->

<!-- engine2d:start -->
**`engine2d` can do now:** actions walk, turn, sit, stand, pick, put, give, hold, touch, look, point, gesture, feel, nod, bang, inspect, wipe, write; hold apple, ball, book, paper, cup, candle, flask, bulb, magnifier, quill, chalk, key, sponge; places room, street, country, sea, any weather and hour; shots wide, full, medium, bust, close, tight, insert, board, table from above; people einstein, newton, tesla, clerk, lady, maid, worker, any age and height; clothes suit, dress, doublet, coats, glasses; hats tophat, bowler, fedora, straw, sunhat, tricorn, wide, cap; crowds up to 120; physics (bumps, falls, loose apple, ball, crate, box, barrel, basket, bucket, table, book, cone); animals dog, horse, sheep, birds; flying camera (`--cinema`) over street, meadow, sky, ridge, treeAt, house, tower, stall, cart, fountain, rain, bolt, flock, globe, starry, galaxy. More: `engine2d/docs/CAPABILITIES.md`.
<!-- engine2d:end -->

## Make a film
1. Read [references/film-workflow.md](references/film-workflow.md): stages, the three points where the owner says yes, commands.
2. For each engine you use: `studio.py brief ENGINE`, then only the page named in the table.
3. New films go into `Projects/NAME`, finished ones into `Export`. Films need no engine code. `edit` joins all.
4. Sound: [references/sound.md](references/sound.md). The licence checks of sound and pictures must say CLEARED.
5. `studio.py check PATH` after every scene and on the final video. Repair every fault, or tell the owner why it stays. Then look at a few pictures yourself.

## Improve or repair an engine
Read `studio/PROJECT.md` (the owner's wishes) and `studio/UPGRADE.md`. Then `studio.py start ENGINE`.

## When the owner corrects something
Repair the cause, then teach it: `studio.py learn ...` with a wrong and a right example (engine2d: `engine2d/tools/learn.py add`). Then build it into the engine.

## Rules that always hold
- No engine or default may depend on one film or one character.
- True body ratios, natural sizes, real physics.
- Places are drawn by code and move (wind, rain, light). Picture generators only when the owner asks.
- A story is shown, not written: little text, a new picture every 2.5 to 4.5 seconds, no parked map or photo.
- 16:9 at 1920x1080. 9:16 only when the owner asks, and then composed for the tall picture.
- No logo, watermark or outro. No Blender. No paid tool and no deleting without the owner's yes.
- No long rendering on the owner's computer unless they ask.

## Save tokens
- Never open: `sound/library`, `node_modules`, `vendor`, `assets/geo`, `assets/fonts`, `characters`, `learning/examples`, `references/archive`, media files.
- Not whole engine files: `studio.py api ENGINE [WORD]` lists functions, `studio.py show NAME` prints one. Start from the example in the table.
