# Films with a camera that moves through the place

Two players share the same people, clothes, hats and physics:

| Player | Use it for |
|---|---|
| `scene.json` (docs/SCENES.md) | dialogue, acting, hands, close-ups; a calm camera, or with `"space"` one that goes round the people |
| `film.js`, this page | running, crowds, animals, collisions, storms, space, a camera that flies, runs and turns |

Start: `python tools/new_film.py FOLDER --cinema`. The folder then holds the one minute example "Everything moves" (15 shots, 7 worlds). Change `film.js`, then:

- `node tools/cinema_check.js FOLDER OUT` proves in numbers: nobody inside anybody, no sliding feet, hands on every load, held hands together, nothing behind painted in front. It saves two pictures of every shot. `--at 12.4,18.3` saves only these moments.
- `node tools/cinema_events.js FOLDER`, then `python FOLDER/voice.py VOICE_FOLDER` and `python FOLDER/sound.py`: the sound is calculated from what really happens in the physics, plus music and a free voice. Then put `<audio src="sound.wav"></audio>` into `index.html`.
- `node tools/render.js FOLDER film.mp4 --workers 3` renders. In parts with `--from 0 --to 11`, then join with ffmpeg. About 0.5 to 2 seconds a picture on three cores in a street, a few hundredths in the sky and in space.

## Space
Centimetres. x right, y up, z toward the first camera. Yaw 0 looks at the first camera, 90 to the right. A person is 175 high, so keep every distance true: a street is 700 to 1000 wide, a stall 90 deep.

## The film
`window.FILM = { duration, base: 'engine2d', people: ['clerk', ...], worlds: { street: api => ({...}) }, shots: [...], title(c, t) }`. Characters: any from `characters/`.

### A shot
| Field | Meaning |
|---|---|
| `from`, `to`, `world` | seconds in the film, name of the world |
| `cam(t, T, world)` | `{ at, look }` or `{ at, yaw, pitch }`, `mm` lens (24 wide, 35 normal, 85 long), `roll`, `focus` point and `f` aperture |
| `time(t)` | time in the world. Slow motion: advance slower than t. The same event may be seen again from another side |
| `mix`, `dip`, `streak` | dissolve, from black, whip pan |
| `hide` | people who would stand in front of the lens |

`E.cam.moves(t, [[0, [x, y, z]], [2, [...]]])` is a soft path through points. `...E.cam.hand(t, 2)` is a camera on a shoulder. Follow somebody with `world.sim.at('dog', T)` or `world.sim.thing('apple', T).p`.

Blur only where a shot needs it: without `focus` everything is sharp.

### A world
Take a place and add people: `{ ...E.places.street({ sky: { hour: 'day' } }), sim, cast, beasts, act, items, grade }`.

| Field | Meaning |
|---|---|
| `sim` | `new E.Sim({ T, pre, seed, agents, solids: place.solids, things, rolls })`, see below |
| `cast` | `{ id: { who: 'clerk', hat: 'bowler', dye: [r, g, b], held, age: 7, height, coat: 'travel', glasses: 'round', legs: 'short' } }` for every person in `sim` |
| `beasts` | `{ id: { kind: 'horse', coat: 'bay' } }` |
| `carts` | `{ id: {} }` for every `cart` in `sim`: drawn part by part, so a man may stand between wheel and shaft |
| `act(M)` | acting: `M.id.look(t, target)`, `.feel(t, 'surprised')`, `.raise(side, t0, t1, {to})`, `.carry(t0, t1, {w, h, z})`, `.crouch(t, cm, hold)`, `E.mingle(M, T)` for groups and greetings |
| `items(T, v)` | more things to draw: `{ at, draw(c, v, T) }` |
| `sky`, `ground`, `after`, `air` | what lies behind, on the floor, before and over everything |
| `grade(T)` | light of the hour: `mul` colour, `sun` direction, `shadow`, `rim`, `haze`, `flash` |

A long thing in `items` needs its floor space, or it is painted over what stands in front: `foot: [x, z, yaw, half width, half length]`, `y: [from, to]`. The whole content of a scene.json (furniture, boards, dialogue) as a world: `E.sceneWorld(SCENE, 'room')`.

Places: `street, meadow, room, stage` whole worlds; `sky, ridge, plane, grass, treeAt, house, tower, cobbles, lamp, stall, cart, bunting, fountain, rain, splashes, bolt, blown, flock, globe, starry, galaxy` pieces.

## Physics: `E.Sim`
Everybody is a body with radius, weight, strongest push and turning speed. Nobody follows a drawn path: a plan says where a person wants to go, the physics decides how.

`{ id, kind: 'person' | 'runner' | 'dog' | 'horse' | 'cat' | 'cart', at: [x, z], yaw, speed, plan, group, blind, loop }`

| `plan` step | |
|---|---|
| `[t, 'go', [[x, z], ...], speed]` | walk (90 to 150 cm/s) or run (300 to 550) through these points |
| `[t, 'chase', id]`, `[t, 'stop']`, `[t, 'face', id or [x, z]]`, `[t, 'speed', v]` | |

- People step aside in time, because they judge the time until a meeting, not the distance. `blind: [[t0, t1]]` is somebody who does not look where they go: the only way to get a collision.
- A bump shares the speed by weight. Light: a step aside. Hard: arms out, stagger, fall, lie, get up.
- `things`: `{ name, is, at, hold: 'porter', freeOn: { kind: 'bump', who: 'porter' }, kick: [vx, vy, vz] }`; kinds: apple, ball, crate, box, barrel, basket, bucket, table, book, cone.
- `hold: 'porter'` is enough: both hands lie on the lowest box, the pile moves with the chest, the body leans back against the weight, until `freeOn` or `free: seconds` lets go.
- `{ id: 'cart', kind: 'cart', tow: 'horse' }`: the car follows its horse on the curve of a pulled thing, wheels roll.
- `{ id: 'bay', kind: 'horse', led: 'farmer', side: 'L' }` is led on a rope with a halter, a dog on a lead; a person with `led` walks hand in hand beside the other one (`scale` 0.68 for a child of 7).
- `rolls: [{ t, name, to: [x, z] }]` gives a thing exactly the push that lets it roll to a place.
- `sim.events` lists bumps, falls and knocks with time, place and speed: the sound follows it: `python ../sound/sound.py scan FOLDER`, see `references/sound.md` (the small `sound.py` in the example still works).

## Speech
`FILM.voice: [{ who: 'mum', at: 18.2, audio: 'assets/a.mp3', to: 'tom' }]` (or `duration` without a sound): lips, gestures, nods and looks follow the voice, also in slow motion. The mouth file `assets/a.json` comes from `tools/lipsync.mjs`.

## Rules for a film that never stands still
1. A new thing every 3 to 5 seconds, and in every shot one large, one middle and one small movement (runner, crowd, leaves).
2. Change size and angle at every cut: low, crane, bird's-eye, behind, close.
3. Every movement has a cause and an effect that the next shot picks up: dog, sausages, chase, collision, apple, question.
4. After the loudest moment, one quiet shot.
5. Check in numbers first (`cinema_check.js`), then look at pictures, then render once.
