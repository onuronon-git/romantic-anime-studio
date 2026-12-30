# Character sheets

A character is one folder: `characters/NAME/` with `character.json`, `art/raw/` (the drawings) and `art/` (clean plates made by the tool).
The engine measures every new person against `pattern/` (drawings and points placed by hand). It is a tool, not a character: never delete it. Everything in `characters/` may go.

## The automatic way
```
python tools/person.py find NAME "Full Name portrait"     free-to-use photos, or: scan NAME FOLDER for your own
python tools/person.py draw NAME --parts head,torso --clothes "dark wool suit jacket, white shirt, tie"
python tools/person.py rig NAME
node tools/sheet.js NAME sheets
```

How `draw --with local` works: first the photo is redrawn in the film's style with the same pose (this keeps the likeness), then that drawing is turned to front, three-quarter and profile. About 3.5 minutes per picture on a laptop without a graphics card. Never give a drawing of another character as style example: his face leaks in.
Best result: one real photo per angle (front, half turned, exact side), same age and hair, calm face, face about 600 px high or more; or a video with a slow head turn. Each view is then drawn from its own photo instead of being guessed.
Say in `--note` what the model tends to add or lose, for example: "He has only a dark moustache, his cheeks and chin are smoothly shaved." Do not ask for a bare neck or other clothes when drawing from a photo: that costs likeness. `rig` removes suits and collars, paints a hidden jaw, and matches skin and hair colour between the views.
`rig` needs no hand work: it places the points, measures the turn of each drawing, cuts out moustache and brows, builds the neck and leaves out points that would tear the far side of the face. Clothes need no drawing: `clothes.py NAME suit` dresses the character by code. Only the head comes from pictures. A finished head sheet from any image tool works too: save the three heads as `drawings/head_front.png`, `head_three_quarter.png`, `head_profile.png` on plain light grey and run `rig` (under a minute).
- **find / scan** finds the face in every photo, chooses the best photo for each angle and measures ten proportions of the face.
- **draw** makes the drawings. Two ways, choose by the owner's instruction:
  - `--with local` (default): the free model on this computer. Makes several tries of each view and keeps the best by angle, likeness and framing. Slow without a graphics card. Install, look at or remove it with `python tools/draw_model.py install | status | remove`.
  - `--with antigravity`: writes `ORDERS.md` with the exact words and reference pictures for Antigravity's image tool. Save its pictures under the names given there.
- **rig** cuts the figure out, places about 60 points per view, measures brows and colours, keeps a moustache as a layer over the moving mouth, and writes `character.json`. Tested on drawings with points placed by hand: half of all points were within 8 pixels of the points placed by hand in every view.
- At the end `rig` prints the body ratios. Correct everything marked WRONG before animating. Neck and head size can be set in `person.json`: `neckWidthCm` (default 11.2) and `neckCm` (chin above the neck joint, default 0.6).
- The join of head and neck is made by `build_character.py` (`drawn_neck`) for every character: the neck is narrower than the jaw and starts inside the hairline, the jaw line fades out toward the near ear, cheek and neck share one skin colour there, the shadow starts under the chin and runs out at the ear. It needs only `jaw` (points from the far side to the near ear) and `neckEdge` in each view.
- Always look at the six sheets before animating.

Use only photos that are free to use, and keep `credits.md`. Living people: only with the owner's clear yes.

## Drawings needed
Head with bare neck and torso without arms: front, three-quarter, profile, same size and light, neutral face, mouth closed. Not needed: expressions, mouths, blinks, hands, arms, legs; the engine makes them for every angle.

### Words for drawing by hand or with another tool
> Character model sheet, clean graphic novel style, flat cel shading with three tones, bold dark brown ink line. [NAME], [AGE], [HAIR], [FACE from the reference photo], [CLOTHES and year]. Head and bare neck only, no clothes. Neutral expression, mouth closed, eyes open and looking straight ahead. Views in a row at exactly the same scale and eye height: front, three-quarter facing right, profile facing right. Soft light from the right side of the picture. Plain light grey background. No text, no shadow on the background.

Extra views, using the first sheet as the reference picture:
> Same person, same style, same scale and eye height as the reference sheet: three-quarter back facing right, full back, three-quarter looking up 25 degrees, three-quarter looking down 25 degrees.

Torso:
> Same style. The [GARMENT] of [NAME] without arms and without a head, on no body, armholes visible. Views: front, three-quarter facing right, profile facing right, same scale. Plain light grey background.

Check before going on: same nose, jaw and hair volume in all views; light from the same side; no cut hair.

## Look at the six sheets
`node tools/sheet.js NAME sheets` draws turnaround (12 angles), head tilts (15), expressions (8, two angles each), mouths and blinks, hands (8 poses, three sides) and body poses (12). Add body poses in `characters/poses.json`; every character can use them.

New views such as `up` or `back` are stored in the same way. `rig` makes the back views (135 and 180 degrees) by itself with `tools/back_view.py`; a back drawn by hand can replace them in `art/`. Views from above and below do not exist yet.
