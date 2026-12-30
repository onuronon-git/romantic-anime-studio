# Cinema engine: mathematics filmed like a film

Manim makes the mathematics, a camera with a real lens films it. Every Manim object works: `MathTex`, `Axes`, `Create`, `Transform`, `ValueTracker`, updaters. Start from `examples/manim/cinema_one_take.py` (short) or `cinema_wheel.py` (95 seconds in one take, uses nearly everything); flat drawings at different depths: `cinema_layers.py`.
**People, vehicles, smoke, fire, water, glass that bends light, SVG details: `cinema_world.md`.**

```python
from onuronon_cinema import *
class Lesson(CinemaScene):
    look = 'night'                       # night, studio, dusk, paper, or a dict: {'base': 'night', 'haze': .01}
    def construct(self):
        self.floor(z=0, grid=2, mirror=.12)
        f = self.stand(MathTex(r'h=R\sin\theta'), (0, 0, 2))    # upright layer
        g = self.lay(Circle(3), (0, 14, 0))                    # lies on the ground
        self.cam.start(f, fill=.6, mm=40)
        self.play(TextIn(f, 'fly'))
        self.cam.go(g, time=4, fill=.8, angle=(20, 10)); self.wait(2); self.play(Create(g))
```

`FILM=.agents/skills/onuronon-video/assets/onuronon_cinema/film.py`

| Command | Use |
|---|---|
| `python FILM SCENE.py --check` | camera path, reading time, cut or hidden formulas, frozen moments: no picture is drawn, 10 to 30 seconds |
| `--still 3.2,8.5 --out a.jpg` | single moments on one sheet: the first look at every shot |
| `--strip 4 6 --fps 8` | a row of pictures, to judge movement |
| `--draft --out d.mp4` | 960x540, 24 pictures a second |
| `--final --fps 24 --out f.mp4 [--sound mix.wav]` | 1920x1080 |
| the same command again, or with `--plan` | **After a correction only the changed parts are drawn.** The film lies in parts of 4 seconds in `f.parts`; a silent run compares every picture. Goes on after a stop, too. `--plan` only says which parts, `--all` draws everything. A new length moves everything behind it: keep the length when repairing |

Order of work: check, stills of every shot, repair, draft, final once. `studio.py check SCENE.py` gives the same faults.

## True and readable (the owner asked for this, checked before rendering)
- **Every formula is proven on the drawing:** `self.prove(formula, lambda: measured, lambda: calculated, tol=.01)`. Measure what is drawn (`line.get_end()`, `curve.points`, `B.back(point)` = coordinates of a board), calculate from the formula by another way. Also for geometry without a formula: `self.prove(car, way, turned_arc, what='rolls without slipping')`. Compared 4 times a second in the silent run. A helper point or line that belongs to a moving body needs its own proof that it sits on that body, and must stay hidden before and after.
- **Every symbol stands in the picture:** `self.tag('h', lambda: point, colour, size=.3)` beside the line, arc or curve it means, in the colour of the symbol in the formula. Draw helper lines for every quantity, not only for the first one.
- **Sharp and without glow by default.** `f` is 16, `glow()` only for one thing with a reason, blur only for one moment. No TextIn 'blur', no dust, no `material='glow'` for pens.
- Every scene must say why it is there: no decorative surface or plot whose axes and colours nobody explains.

## Drawn with care (check `drawn_with_care`)
Draw as a careful person would on a board, not as raw code.
- **Axes:** `ax = Graph(x=(0, 6.9, 1), y=(-.8, .95, .3), size=(6, 3.7), at=(0, 0), names=(r't\,(\mathrm{s})', r'\theta'), colors=(INK, GREEN))`: arrow heads, short ticks, numbers, names at the ends. `ax.c2p`, `p2c`, `plot` as in Manim. Never axes without heads. On a sheet: `B.put(ax.copy())`, and `ax` stays for calculating.
- **Forces, speeds:** `Vec(a, b, colour)`: slim, ends exactly at b, the same head on all, also when it shrinks to nothing. Every force is an arrow, not only one of them. `Vec(a, b, both=True)` for a measured length.
- **Widths** come from `PEN`: body 6.5 (rope, rod) > curve 5.5 > arrow 4 > angle 3 > axis 2.4 > measure 2.2 > helper 1.6. An arrow is always slimmer than the rope it acts on. `helper(a, b)` dashed line, `support(point, width)` ceiling or ground with slanted strokes.
- **Words** have the typeface of the formulas by themselves (Latin Modern, in `fonts/`): no `font=`.
- **On an SVG** set things by the coordinates of the file: `face = clock.at(100, 104)`, never by measured numbers, and prove it.
- Frames: `around(thing)`, `Circumscribe(thing)` stand in the plane of the thing. Manim's `SurroundingRectangle`, `Brace` and the like lie flat: make them on the flat drawing before `put` or `stand`.
- What lies on something else gets `lift=.03`, or it is half hidden. Labels stand off lines, moving things never run over numbers, clock hands fit each other: look at stills of both ends of every movement.

## Coming and going: nothing pops up (check `nothing_pops`)
By default everything draws itself in: lines from their beginning, letters outline first and then colour, bodies grow. It also works for `live` drawings and tags.
- `self.add(thing)` in the middle of a film: draws itself in within .7 s beside the next animation. `self.remove(thing)`: fades. Swapping a thing for one at the same place, or regrouping what is already seen, shows nothing.
- `self.play(Appear(a, b, c, run_time=1))` in a chosen time, one after the other; `Leave(a, b)`. `Create`, `FadeIn`, `FadeOut` on a live drawing become these by themselves. Formulas: `TextIn`.
- `self.only_while(thing, lambda: condition, time=.4)`: comes and goes with a condition. Never switch opacity 0 / 1 by hand in an updater.
- Proofs always measure the whole thing, not the part drawn so far. `at_once=True` in add and remove: Manim's old way, with a reason only.
- Let a value grow on instead of jumping back: an angle beyond a full turn goes on as a spiral.

## Space
x to the right, **y into the depth**, z up. One unit is 5 cm for the lens, so near layers blur like on a table top.
- `stand(mob, at, turn, size, tilt)`: upright in the ZX plane at depth y. `lay(mob, at)`: in the XY plane, seen from above. Layers 8 to 25 units apart in depth give a good flight.
- `board(at, plane='stand' or 'lay', turn, scale)`: a sheet for a flat Manim drawing with its own coordinates. `B.put(mob)` once, `B.live(lambda: ...)` drawn again in every picture (tangents, numbers), `B.p(x, y)` a point of it in space. `lift=.03` keeps lines of one sheet apart.
- `self.live(lambda: Wire(points, color, width))`: a line through any points of space, new in every picture.
- `self.pin(mob)`: fixed to the picture, always sharp, coordinates of normal Manim. Few titles only.
- `face_camera(mob)`: a label that always turns to the lens.

## Camera: `self.cam`
Orders start now and run beside the next animations. A silent first run learns where everything will be, then the whole path is blended and smoothed: no order can cause a jerk by itself.

| Order | Meaning |
|---|---|
| `start(target, ...)` | first picture |
| `go(target, time, ...)` | fly to a thing, a group, a point or `lambda: point` |
| `orbit(yaw, pitch, time)` `push(.3, time)` | turn round it, move closer (below 0: away) |
| `focus(thing, time)` `aperture(f, time)` | pull focus while the camera stays, open or close the lens |
| `zoom(mm, time, dolly=True)` | other lens; dolly: the thing keeps its size, the room behind it stretches |
| `shake(1)` `hand = .3` | a hit; camera on the shoulder |
| `arrive(extra)` | wait until it has landed |
| `cut(target)` | hard cut, not in a one-take film |

Words for `start` and `go`: `fill` (part of the picture, .5 to .85), `angle=(sideways, up)` in degrees, `dist` instead of fill, `mm` (20 wide, 35 normal, 85 portrait), `f` (16 everything sharp, the default; 5.6 soft room; 2 strong blur), `shift=(x, y)` to leave room beside it, `follow=True` for moving things, `focus=` other thing, `face='top'`, `'front'`, `'left'`, `'right'`, `'back'`, `roll`, `drift` (0 = dead still), `at=(x, y, z)` camera place by hand, `via=[points]` to fly through a ring or round a wall, `ahead=.9` looks where it flies, `arc=(sideways, up)` a bend as part of the way, `bank=6` leans into bends.

**Speed: choose it for the scene.** Without a word a long flight is `auto`: it lingers at the thing just shown, runs where nothing is to be seen, brakes early and lands calmly; short moves are `soft`. The speed is true along bends, too.

| `ease=` | For |
|---|---|
| `'auto'`, `'travel'` | from one thing to the next; `travel` = the same shape without looking at what is near |
| `'soft'`, `'glide'`, `'float'`, `'linear'` | quiet moves, from soft to even |
| `'ease_in'`, `'ease_out'` | leaves softly and goes on into the next flight; comes in quickly and rests |
| `'rush'`, `'launch'`, `'whip'` | surprise, start of something, whip pan |
| `'hover'` | slows down half way |
| `'settle'`, `'windup'` | a little too far and back; a little back before it leaves |
| `(.8, .3)` | influence of the two keyframes as in After Effects (leaving, arriving) |
| `[(0, 0), (.3, .2), (.6, 1), (1, 0)]` | own speed graph: (part of the time, speed) |
| `curve(x1, y1, x2, y2)`, any `rate_func` | graph editor, own function |

`ease` also works in `orbit, push, zoom, focus, aperture`. Whole ways to fly: `go(thing, move='crane')` with `direct`, `scenic`, `crane` (up and over), `curve` (wide bend), `pilot` (looks ahead, leans), `dolly` (on rails), `float`, `whip`, `settle`, `windup`; single words beside it win.
See something in passing without a stop: `go(car, via=[Pass(formula, speed=.3, look=.85)])`.
Change the way of flying between stations, but quietly: one strong move (whip, crane) in a minute is enough.

Second camera: `c2 = self.camera_named('top'); c2.start(car, face='top')`, then `Screen(c2, width=4)` stands in space or is pinned as a picture in the picture.

Taste: 3 to 7 seconds for a flight, 6 to 8 for a very long one; wide lens for flights, long lens for faces of formulas; begin the next drawing while the camera still lands. Two things sharp at once need the same distance.

## Flat drawings in deep space: `LayerScene`
Plots, SVG drawings and equations stand upright in the XZ plane, left and right, each one deeper along Y. The camera always looks along Y and only slides; it leans 2 degrees to where it goes (`tilt`, 0 = none, at most 4) and is exactly straight at rest, so every circle is round and every right angle right. `cam.go` refuses to turn; the check `looks_ahead` measures it.
```python
class Lesson(LayerScene):
    def construct(self):
        self.floor(z=0, grid=2, mirror=0)
        A, B = self.layer(), self.layer()                       # left, right, left ..., 15 units deeper each time
        clock = A.put(svg('clock.svg', height=5))               # file or SVG text, colours and line widths stay
        f = B.put(MathTex(r'T = 2\pi\sqrt{L / g}').move_to([2, 1, 0]))
        self.visit(A); self.play(Appear(clock)); self.wait(2)
        self.visit(B, TextIn(f), hold=2)                        # slides there; TextIn begins on the way
```
- A sheet is 10 wide and 5.6 high, (0, 0) in the middle: keep x within 4.7, y within 2.6. One measure in all sheets, so letters (font 28 to 76) and lines look alike. One picture and one formula or plot a sheet.
- `L.put(mob)`, `L.live(lambda: ...)`, `L.tag(tex, lambda: (x, y), colour)`, `L.p`, `L.back` for proofs. `put(headline, back=3)`: lies deeper, looks the same at rest, slides over the rest in flight (never for things that are measured).
- `self.layer(side='left' | 'right' | 'middle' | x, up=.5, step=20)`. `visit(L, *animations, time=3.4, early=.68, hold=1, ease=...)`: passes beside the sheets left behind; one that stands in the way leaves first.

## Solids and light
`Ball, Rod, Ring, Tube(curve), Box, lathe(profile), Extrude(MathTex or shape, depth)`, `Heights(f, x, y)` for z=f(x,y), `Sheet(lambda u, v: (x, y, z), u, v)` for any surface; `sheet.morph(new)` changes it live. `Model('thing.glb', height=2)` loads glb, obj, stl, ply. `Film('clip.mp4', height=4)` is a video layer (also for people from engine2d). `Reveal(solid)` lets it grow.
Materials: `matte, satin, gloss, metal, glass, paint, rubber, glow`. Shadows, darkness in corners and mirror floor come by themselves; `mirrored(curve, False)` keeps a curve out of the mirror.
`Car(color, scale)`: true proportions, 4.3 m. `Drive(car, path, run_time)`: wheels roll exactly the way driven, front wheels steer, body leans. Beside other animations: `turn_animation_into_updater(Drive(...))`. It keeps to the film's clock to the picture; prove a speed you state (`self.prove(car, lambda: car.way, lambda: distance(self.now - start))`). Point of a wheel: `car.wheels[0]`, axle at `wheel.home * scale`.
Light: `grade(time=3, exposure, haze, sun, saturation, contrast, black)` runs beside animations. For views wider than 60 units lower `haze` to .005 first.

## After Effects tools
- Text: `TextIn(formula, style)` with `rise, fall, blur, pop, flip, fly, depth`; `TextOut`. Letters come one after the other.
- `glow(m, 2)`, `Pulse(m)`, `blurred(m, .1)`, `Blur(m, .3, 0)`, `blend(m, 'add' | 'screen' | 'multiply')`, `mask(m, shape, feather, invert)`, `Trim(line, begin, end)`, `Spark(line)`, `repeat(m, n, shift, turn, fade)`.
- `Null()` with `link(child, null)`: move, turn and scale many things by one invisible parent. `wiggle(m, .1)`, `turning(m, 30)`.
- Speed curves for `rate_func`: `swing, arrive, leave, spring(2), overshoot(.1), curve(x1, y1, x2, y2)` (the speed graph of After Effects).

## One take
Write it as one `construct` with `cam.go` between the parts, or as a list of stations:
```python
self.take([Stop(f, TextIn(f), fill=.6, say='First sentence'),
           Stop(car, lambda: Reveal(car), then=[Drive(car, path)], at=12.4, follow=True),    # lands at second 12.4 of the voice
           Stop(g, Create(g), fly=4, face='top', hold=1.5)])
```
Link the parts by one thing that lives on: a point becomes a curve, a circle becomes a wheel, a road becomes a plot. Leave old layers standing: at the end the camera can show the whole room. Narration: `self.sync_wait_to(second)`, `self.play_until_cue(second, animation)`. Sound marks as in Manim: `self.sound('impact', db=-3)`, then `sound.py scan FILE.py Name`.

## What the checks measure
Runs, no cut, soft start and stop of the camera, picture not faster than the eye, every formula once whole, sharp, large and long enough, no formula cut at the edge or hidden, every formula proven, every symbol shown, no text on another one, mostly sharp, at most one glow, camera never inside a solid, something new every 2.5 seconds, nothing appears or vanishes suddenly, no line right at the lens (it would flash over the picture), a LayerScene never turned, axes, arrows, widths and typeface drawn with care. Taste, story and beauty are not measured: look at stills.

## Speed and needs
Python packages `manim moderngl mapbox_earcut trimesh`, LaTeX as for Manim. Works without a graphics card: full HD 1 to 5 seconds a picture (more for strong blur, cars and quick movement; the engine chooses 11 to 32 lens points itself, `samples = 64` fixes the number), draft about half a second. `--workers 2` is right for 4 processor cores. With a graphics card it is many times faster.

## Inside
`scene.py` scene and stations, `camera.py` path and lens, `moves.py` speeds and ways to fly, `appear.py` coming and going, `layers.py` and `svgread.py` flat drawings, `drawing.py` axes, arrows, widths, typeface, `draw.py` painter, `shaders.py` light, lens and colour, `shapes.py` flat things to triangles, `solids.py`, `vehicles.py`, `people.py`, `fluids.py`, `optics.py`, `motion.py`, `check.py`, `film.py`.
