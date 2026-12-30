# Archive photos in depth (`assets/onuronon_ae_diorama.js`, `.css`)

Documents and photos lie on layers in real depth; a camera glides over them. Working example: `examples/page/photos_in_depth`. Functions: `studio.py api photos`, code of one: `studio.py show cinemaCut`.

- Build a world with layers `[data-z]` at about -420, -160, 0 and +180, then `AE.createAE3DCamera(world, { maxBlur, dofBand, dofFalloff })`, `camera.bindClock(tl, seconds)`, `camera.moveTo(tl, { x, y, z, rx, ry, focusZ, aperture }, start, seconds, ease)`.
- The table look is `.ae-museum-table`: shadows, brass pins, dust. `AE.createEraPhysicsCanvas` draws dust, candle light, sparks.
- One camera move only inside one real place. Between places a straight cut on a pause of the voice: `AE.cinemaCut(tl, from, to, second, "cut")`; a soft 0.45 second dissolve only for a jump in time. Never a zoom blur that pretends to be one take.
- The thing people should read is sharp; only the other layers are soft.
- Labels are short like a stamp, at least 18 pixels high.
- Take pictures with `scripts/scout_media.py` only: it checks the licence and writes `credits.md`. Look at one picture before you use it.

## Six documentary looks (`assets/onuronon_looks.js`)
Finished scenes from archive photos, used in `edit.json`: `"look": {"style": "navy", "photos": [{"file": "a.jpg"}], "text": ["1969", "Houston", "small line"]}`. Everything except the photos is drawn by code, `seed` gives another variant, `accent` another colour.

| style | What is seen | Photos | Good for |
|---|---|---|---|
| `navy` | torn photo on dark blue, red paper edge, year and place | 1 | history, war, technology |
| `ink` | the photo lives in an ink blot on cream paper, big black word | 1 to 2 | letters, science, a turning point |
| `gold` | photos at different depths on black, gold words | 3 | persons, culture, a chapter |
| `desk` | photos, papers and tape on a table; the camera slides to the next | 2 to 4 | investigation, evidence |
| `parchment` | a scroll unrolls on old paper | 1 | before 1900 |
| `brush` | brush strokes paint the photo in green gray | 1 | nature, places, memory |

- `text`: first line big, second in a bar, third small. A photo can have `x`, `y`, `w` (place), `at` (point to keep in sight) and `cut` true (only the main thing, cut out by a model).
- `travel` up, down, left, right on neighbouring shots of the same look: the camera seems to glide from one to the next. `first`, `last` true at the ends of such a row.
- One look for a chapter, at most two in a film. After 3 to 5 seconds something else.
