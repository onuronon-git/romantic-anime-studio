# What engine2d can do

Written by `tools/capabilities.py` from the engine itself. Do not edit by hand; run it after every change in the engine.

| Part | Available now |
|---|---|
| Actions in `do` | walk, turn, sit, stand, pick, put, give, hold, touch, look, point, gesture, feel, nod, bang, inspect, wipe, write |
| Gestures | explain, both, point, finger, think, fist, hold, carry, chest, stop, wave, shrug |
| Feelings | neutral, curious, thinking, surprised, happy, worried, determined, sad |
| Objects a hand can hold | round: apple, ball, sponge; flat: book, paper; upright: cup, candle, flask, bulb, magnifier; thin: quill, chalk, key |
| Furniture | chair, table, board, screen, maths |
| Places drawn by code | room, street, country, sea, each by day, golden hour, dusk, night and in clear, windy, rain, storm, snow |
| Shot sizes | wide, full, medium, bust, close, tight, insert, board, or cm of picture height; `angle` looks down on a table |
| Lights for a picture background | candle, day, night, studio |
| Characters | einstein, newton, tesla (more with `person.py`) |
| People for the background | clerk, lady, maid, worker (more with `extra.py`, about two minutes each) |
| Can be seen from every side, also from behind | clerk, einstein, lady, maid, newton, tesla, worker; new characters automatically |
| Clothes by code | suit, dress, doublet |
| Hats, `"hat"` of an actor | tophat, bowler, fedora, straw, sunhat, tricorn, wide, cap; each in any colour |
| Ages, coats, glasses | `"age"` 2 to 110, `"height"` 80 to 215, `"coat"` lab, long, travel, rain, `"glasses"` round, gold, horn, half, pincenez, monocle, sun |
| Camera round the people, `"space"` | shots with `round`, `high`, `mm`, `over`; place room, street, meadow, stage |
| Crowds, `"crowd"` | 0 to 120 people who walk, stand, talk or watch, with other clothes colours and hats; same scene, same crowd; they step aside for each other, for actors and furniture, talk, look and greet |
| Physics | people and animals with weight who avoid each other, bump, stagger, fall and get up; loose things that fly, bounce, roll and tip: apple, ball, crate, box, barrel, basket, bucket, table, book, cone |
| Animals by code | dog, horse, sheep (walk, trot, gallop, rear), pigeons, butterflies, flocks of birds |
| Film with a moving camera, `new_film.py --cinema` | true 3D camera: flight, crane, handheld, chase, bird's-eye, roll, slow motion, focus and aperture, dissolves; pieces: street, meadow, sky, ridge, treeAt, house, tower, stall, cart, fountain, rain, bolt, flock, globe, starry, galaxy. See [CINEMA.md](CINEMA.md) |
| Lessons with an automatic check | 34 |

How to write them: [SCENES.md](SCENES.md).
