# `edit`: worlds of layers (After Effects style)

Use a `world` for title sequences, archive photos, explanations and whole documentaries that must look designed. Use plain shots (`references/edit.md`) for long footage and interviews; both can stand in one film. One camera flies through **stations**; every station has 5 to 15 layers at different depths. Lens blur, motion blur, colour split, light leaks, smoke, dust and handheld movement come by themselves.

```json
{"voice": {"file": "voice.wav", "licence": "OWN"}, "vignette": 0, "main": [{"id": "world", "dur": 60, "world": {
  "tone": "mono", "accent": "#d8321f", "leak": "#ff6a2a",
  "stations": [
    {"id": "hero", "ground": "paper", "tone": "cream", "ink": "#1b1917", "layers": [
      {"thing": "notes", "at": [0.12, 0.3], "w": 0.3, "z": 1.2, "opacity": 0.22, "in": "cut"},
      {"thing": "ink", "at": [0.5, 0.5], "w": 0.8, "z": 0.9, "in": "ink", "dur": 1.1},
      {"text": "1969", "at": [0.5, 0.4], "size": 0.6, "font": "wide", "color": "#d8321f", "z": 0.4, "in": "flip", "worn": 0.5},
      {"file": "crew.jpg", "cut": true, "h": 0.92, "at": [0.5, 0.6], "in": "fade"},
      {"text": "20 July", "font": "script", "size": 0.27, "at": [0.2, 0.76], "z": -0.2, "in": "wipe", "on": "july"}]},
    {"on": "in houston", "fly": "right", "spin": 8, "ground": "navy", "layers": ["..."]}],
  "flashes": [{"on": "alarm", "kind": "tint"}], "shakes": ["alarm"]}}]}
```
Times: a station and a layer begin with `on` (a spoken word) or `t` (station: seconds in the shot; layer: seconds after its station). `until` (a word, or seconds after the station) lets a layer leave. Look first: `edit.py show FILM`, `edit.py still FILM 3,9,14`, `edit.py strip FILM 6.8-8.2` for a flight.

## Station
- `fly` how the camera comes: in, out, left, right, up, down, diagonal, dive, far, cut. Change it every time. `spin` degrees in the flight (-15 to 15), `slow` 1.5 for a calmer flight.
- `ground`: paper, white, parchment, dark, black, slate, navy, rust, olive, red. Change light and dark grounds. `light` [x, y, strength .1 to .5, colour]. `ink` colour of text, `accent` colour of drawings, `tone` of the photos.
- `drift` [x, y, z, turn] a second; the camera never stands still. `orbit` [2.4, 0.9]: degrees the camera turns round the flat layers during a station, so that near and far shift; up to 6, or 0. `air` {"dust": 1, "smoke": 1, "leak": 1}, `vignette`.

## Layer
All: `at` [x, y] as it is seen on arrival, `w` or `h` (part of the picture), `z` (0 sharp; + behind up to 2.2; - in front down to -0.6, blurred beyond about 0.3), `rot`, `tilt` [x, y] lies or stands in space, `opacity`, `move` [x, y, z] a second, `blend` add, screen, multiply, `flicker`, `sway`, `blur`.
- **`file`** photo or clip (`from`, `speed`). SVG drawings take `color` for their one-colour parts. `cut`: true cuts the main thing out, of photos and of moving clips (see below). `frame`: none, border, polaroid, torn, brush, ink, feather, circle. `shape` width/height with `focus` [x, y]; `crop`. `tone`: mono, cream, green, sepia, blue, film, faded, color. `tint` colours one thing in a gray scene, `outline` a coloured line around a person, `light` .6 for bright clips, `shadow`.
- **`map`** (`references/maps.md`), **`chart`** (`references/charts.md`): living maps and charts.
- **`page`** a web scene (`motion`, `maps`, `stage` ...) as a layer; `screen` [1920, 1080].
- **`text`** (new line: \n) `size` (height of a line), `font`: bold, wide, light, sans, tall, poster, serif, italic, type, slab, mono, script, hand, bn, bnserif. `color` "gold" is metal. `plate` colour behind each line, `shade` dark place behind it on busy pictures, `worn` printed, `stroke`, `glow`, `align` left (then `at` is the left edge). Too wide text gets smaller by itself; `bleed`: true lets it run out. Bengali moves by word.
- **`count`** [0, 2048] with `prefix`, `suffix`, `digits`, `comma`, `dur`.
- **`draw`** grows: circle, arrow, underline, line, cross, ring, radar, bar (`value`), graph (`values`).
- **`thing`**: filmstrip, paper (`ground`, `shape`), tape, ink, splash, notes (small writing of the film's own words), marks, grid, plate.

`in` for things: fade, focus, pop, slam, drop, swing, zoomout, from-left/right/top/bottom, ink, brush, burn, wipe, light, cut, trace (an SVG draws its own lines, a cut-out its outline; `line` colour, `dur` 1.5). For letters: flip, focus, type, rise, pop, scatter, track, slam, wipe, fade. What must be there when the camera arrives gets `cut`.

## Ready stations
`{"ready": KIND, "on": "word", ...}` is a whole station with layers in depth; `layers` adds more, `ground`, `fly`, `side` (1, -1) change it, every part may be `{"text": .., "on": "word"}`.
title (title, small, text, photo), chapter (number, title, text), portrait (photo, name, years, small, text, back), quote (text, who, photo), collage (photos, title, text), evidence (photo, mark [x, y], mark_on, small, text), number (value, prefix, suffix, text, photo), compare (photos, names, values, title), steps (items, title), map and sheet (map, title: `references/maps.md`), chart (chart: `references/charts.md`), film (clip, title, small). Use them for half of the stations, build the others yourself, or films look alike.

## Depth, one take, screens, beat
- **`"full": true`** on a photo, clip or map: fills the picture, edges never show.
- **Depth of one photo**: `"depth": true` or `{"move": [0.03, 0], "zoom": 0.12, "amount": 1, "focus": [0, 1]}` (`focus`: from 0 far to 1 near); the camera walks into the photo, sharpness wanders from far to near. Best with a clear front and back; not for flat pictures and portraits close up.
- **One take**: `"fly": {"through": "window"}` goes through the layer with that `name` in the station before, until it is the new station; `"fly": {"into": "photo"}` comes out of the layer of this station (the old station becomes the picture in it); `slow` 1.5. `"carry": "coin"` on a layer: the thing of that name travels along from the station before. Three to five such joins in a row are one take.
- **A new picture in a screen**: clip layer with `"screen": {"file": "new.mp4", "at": "green"}`, or four corners `[[x, y], ...]` from top left clockwise as seen at second `t` of the clip; hands in front stay (`front`), `glass` reflections, `light` .94.
- **Beat**: `"beat": {}` in edit.json takes the music of `sound.json` (exact), `{"file": "music.mp3"}` measures one, `{"bpm": 96, "first": 0.4}`. Cuts and stations move to the nearest beat (at most half a beat). A shot may be `"beats": 4` long; `"on_beat": false` stays on its word, `"bar"` takes the first of a bar. World: `"pulse": 0.4`, the camera breathes with it.

## Cut out, follow
- A cut-out person ends at the edge of the photo: let that edge run out of the picture (with subtitles down to y 1.15), or a straight cut shows.
- **Photo**: `"cut": true` looks twice, the second time closer at the outline (about 1 minute, kept for later). It leaves a part away or takes too much? `"cut": {"keep": [[x, y]], "drop": [[x, y]]}`: points on the photo, or boxes [left, top, right, bottom]. Look at every cut-out once in a still. "CAREFUL" means: help with points, or use a `frame`.
- **Clip** (rotoscoping): the same words, and `"t"`: the second of the clip in which the points are meant. Key pictures by the model, between them the mask moves with the picture; hair by the people model; still things are left out when the camera stands still. About 1 minute for 1 second of clip, once. Use only the seconds you show.
- **Follow**: give the clip layer a `name`, then any layer: `"follow": {"layer": "car", "at": [0.34, 0.67], "t": 4.9, "size": 0.06}` (the point as it is seen at second `t` of the clip; `size` of the followed thing; `"turn": true`, `"scale": true` take these over too) or `"at": "top"` (bottom, left, right, middle) of a clip with `cut`. `offset` [x, y] from the thing, `leader`: colour of a thin line with a ring. A label that would leave the picture swings to the other side (`"hold": true`: stays). When the thing leaves the picture the label fades. On a photo the point stands still. A label on plain footage: one station, the clip as layer with `w` 1.12.

## Recipes measured on the reference films (`anatomy`)
- **Rhythm**: a new station every 3 to 5 s, in it something new every 0.3 to 0.8 s on a spoken word; then 1 s calm. Never still: the reference cameras move 88 to 99 % of the time.
- **Flight**: speeds up for half a second, the word lies in the middle, brakes within a second. Blur and light belong to the flight; no extra effect is needed.
- **Hero**: paper, ink blot, one giant word (`wide`, .4 to .8) at z .4, a cut-out person in front of it at z 0, small word and script line at z -.15, film strip at z -.5.
- **Collage**: dimmed photo with `feather` at z 2, two or three photos in different sizes that overlap, year in gold, thin line, small text.
- **Number**: count, line under it, explanation in small letters, the same number lying on the floor (`tilt` [74, 0], opacity .12).
- **Blow**: `slam` with `shakes` and one flash, at most every ten seconds.
- Two type families in a film, one accent colour. Big against small: at least 4 to 1.

## Take a reference film apart
`edit.py anatomy VIDEO [--film FILM]`: cuts, camera speed, things that move by themselves, beats; with `--film` it says where your finished film is slower, emptier or stiffer. Then look at a flight of the reference in small steps and build it from the parts above.
