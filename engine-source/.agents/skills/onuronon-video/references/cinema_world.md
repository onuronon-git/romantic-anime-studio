# Cinema engine: people, vehicles, smoke, fire, water, glass, SVG

Second page of `cinema.md`, for scenes that need these things. All of it obeys the same rules: true scale (1 unit = 1 metre here), film clock, proofs, nothing pops up. Example with everything in one take: `examples/manim/cinema_world.py`. Looks for outside: `'day'`, `'dusk'`, or a dict.

## People: `Person`
`Person('man' | 'woman' | 'child', height, skin='light', shirt='#..', trousers='#..', hair='#..', style='short' | 'long' | 'bun', glasses, dress='#..', coat='#..', scale)`, then `.place((x, y, 0), yaw)`: yaw 0 looks along x, in radians.
- `Walk(she, path or point, speed=1.35, run_time=, face=yaw)`: steps follow the way and the length of the legs, the standing foot does not slide, soft start and stop. Above about 2.1 m/s the person runs.
- `PointAt(she, place or lambda, hand='left')`, `LookAt(she, place)`, `Wave(she, 'right')`, `Relax(she)`: also beside a walk of another person.
- They explain, show and give the scale. Speaking, acting, crowds, drawn style: `engine2d`, put in as `Film('clip.mp4')`.
- Fingers are simple and faces do not move: no close-up of a face.

## Vehicles
| Thing | Words |
|---|---|
| `Car(color)`, `Bus(color)`, `Truck(color, load='box' or 'tank')` | `Drive(it, path, run_time)`; wheels roll exactly, front wheels steer, the trailer follows the truck like a real one |
| `Bicycle(color).sit(Person(...))` | `Drive`; the chain drives the wheel, the rider pedals and holds the grips, both lean into bends |
| `Train(wagons, 'steam' or 'fast')` | `track = Track(path, before=, after=)`, `self.add(track.mob, train.start(track.path))`, `Drive(train, track.path)`. Rods and pistons move as the wheels turn. `eng = train.engine`, `eng.at(x, y, z)` a point on it, `eng.chimney`, `eng.bar` shows the angle of the wheels |
| `Plane('jet' or 'propeller')`, `Rocket()` | `Fly(it, path, run_time)` leans into bends; `rocket.aim(place, direction)`, `rocket.at(*rocket.nozzle)` for its `Jet` |
| `Boat('sail', 'motor' or 'cargo')` | `Sail(boat, path, water, run_time)`: floats, pitches and rolls on the waves that are really under it |

For a long ride beside other animations: `turn_animation_into_updater(Drive(...))`. Speeds are true: `prove` them. Other bodies: `Model('thing.glb')`.
A formula that rides with a vehicle: `f.add_updater(lambda m: m.set_x(eng.at(8)[0]))`, and `cam.go(Group(eng, f), follow=True)`.

## Smoke, fire, water
Add them with `self.add`; `.stop()` lets them run out softly. A source may be a point or `lambda: point` (chimney of a moving train).
- `Smoke(source, width, speed, wind=(x, y), color, thick, life)`, light = steam, dark = soot. `Fire(source, width, height)` and `Jet(source, direction, width, length)` (rocket) also light the things around them.
- `Stream(source, head=h, direction, radius, ground)`: water from a hole with v = sqrt(2 g h), or `velocity=(x, y, z)`; `.lands` is where it meets the ground, `.at(t)` a point of it. `Spray(source, velocity, spread, drop, rate)`: fountain, splash.
- `Water(size, at, wind=6)`: sea; every wave has the speed that its length demands. `waves=[(height, length, degrees)]` for a lesson. `calm=True, bottom=1.2` a clear pond, `.drop(x, y, size, after=)` rings. `.height(x, y)` for boats and proofs.
- From 40 units on the sea runs to the horizon and covers the floor. A smaller one needs a rim (Boxes, see the example).
- This is film water: it does not flow round things or fill a glass. A flow with obstacles comes from a simulation as `Film` or `Model`.

## Glass that bends light
- `material='clear'` (window glass 1.52), `'prism'` (heavy, splits colours), `'diamond'`, `'water'` on `Ball, Box, Extrude, lathe` and `Lens(radius, front, back)`. The picture behind it is bent by the law of Snell at front and back: a ball turns it upside down. The old `glass` (dark windows of cars) stays.
- What stands outside the picture cannot be seen through the glass, and glass behind glass is simple.
- **Rays for lessons:** `Ray(start, direction, [(thing, 'BK7')], length, nm=589)`: refraction and total reflection at a solid or a flat outline. `ray.path` corners, `ray.bends` = (point, angle in, angle out, n1, n2), `None` = total reflection. `rays([starts], direction, bodies)`, `spectrum(start, direction, bodies, colors=27)`, `index('SF10', 450)`, `light(450)` the colour. Glasses: BK7, SF10, quartz, water, or a number. `lens.focal(1.52)`.
- In a lesson: `Extrude(outline, .8, material='prism')`, rays drawn on a `board` just before its front, `Create(ray, rate_func=linear)`. Angles in the drawing and the bent picture then agree.

## SVG
`svg('file.svg' or text, height=)` keeps colour runs (linear, radial, along lines and letters), typed letters (`<text>`, `<tspan>`, anchor, size, bold, italic), CSS, `use`, symbols, transforms. A new colour tints the run. Left out, and named in the terminal: masks, clip paths, filters, patterns, pictures inside the SVG. Check once against a browser when the file is not your own.

## Old drawings
Flat vector figures of the older engines (train, human, gears, spring, cloth) work in deep space: `examples/manim/cinema_figures.py`. Nothing old was removed.

## Cost
Silent check of a full scene 30 to 60 seconds. Heavy things for the picture: large `Water`, glass that fills the picture, several `Smoke` with `rate` above 40.
