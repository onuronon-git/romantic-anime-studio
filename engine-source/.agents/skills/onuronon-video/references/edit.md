# Editing (`edit/edit.py`): a film from clips, photos, talking heads, cards and scenes of all engines

The film is one list, `FILM/edit.json`. Everything is timed by **spoken words**, so a new voice moves all pictures with it. Only changed parts are drawn again. Example: `examples/edit`. Below, `edit.py` means `python .agents/skills/onuronon-video/edit/edit.py`.

## The way of working
1. **Voice first.** Narrator: `edit.py new FILM --voice voice.wav` writes one shot for every sentence. Talking head: `edit.py rough talk.mp4 --film FILM` takes out silence, um and repeats, and changes the picture size at each cut. Listen to every "said again" that it names.
2. **Plan the pictures.** For every sentence write what is SEEN, not what is said. Find it with `media/media.py` (`references/media.md`), look at clips with `media.py look`.
3. Fill `edit.json`, then `edit.py show FILM` (table), `edit.py still FILM 1.5,4,9` (finished pictures of moments), `strip` for transitions.
4. `studio.py check FILM` and repair every fault.
5. `edit.py render FILM --draft`, look, then without `--draft`. Then `edit.py sound FILM` writes `sound.json`; add places, music and a few sounds (`references/sound.md`), mix with `sound.py FILM/sound.json --video FILM/FILM.mp4`.

## The list
```json
{"size": [1920, 1080], "fps": 30, "grade": "film", "grain": 0.35, "vignette": 0.22, "fade": [0.5, 1],
 "voice": {"file": "voice.wav", "licence": "OWN"}, "captions": false, "style": {"accent": "#D8AE4E"},
 "main": [
  {"id": "moon", "look": {"style": "navy", "photos": [{"file": "a.jpg"}], "text": ["1969", "Houston"]}, "until": "Its memory"},
  {"id": "launch", "file": "saturn.mp4", "from": 12.4, "until": "And then", "speed": 0.5, "join": "ink"},
  {"id": "talk", "file": "me.mp4", "from": 3, "to": 9.2, "voice": true, "person": {"dim": 0.4}}],
 "over": [
  {"on": "four kilobytes", "until": "And then", "card": {"style": "count", "value": 4, "suffix": " KB"}},
  {"on": "target", "dur": 2, "behind": true, "card": {"style": "big", "text": "Target"}}]}
```
Files are looked for in FILM, `media`, `clips`, `scenes`. Colours: words of a look, or numbers.

**A `world` (`references/world.md`) is the documentary and After Effects way: one camera that flies from place to place, layers in depth, letters and pictures that come on words. Use it for every narrated film without a speaker in the picture.**

**A shot (`main`)** has one of `file`, `look` (photos in a documentary look, `references/photos.md`), `card` (with `ground`), `page` (any web scene of `motion`, `maps`, `stage`, `text`... as a folder); films of `manim`, `cinema`, `engine2d` as `file`.
- Length: `until` a spoken word (the shot ends just before it; "moon#2" is the second time), or `dur`, or `from` and `to`.
- Picture: `zoom` 1.2 or [1, 1.1]; `at` [x, y] the point that stays in the middle; `crop` [left, top, right, bottom] parts cut away, for black edges [0.02, 0, 0.02, 0]; `fit` cover, soft (the whole clip on its own blurred ground, for tall clips) or plain (on one colour); `shake` 0.3 (hand camera); `speed` 0.5, or [[0, 1], [0.4, 3], [1, 0.4]] for a speed ramp (slow pictures are calculated between the real ones); `still` true for no movement of a photo.
- Colour: every clip is levelled first, then `grade`: none, film, warm, cold, mono, archive, noir, bleach, olive, navy, tealorange, or {"look": "film", "light": 0.2, "con": 1.1, "sat": 0.9, "warmth": 0.3}.
- `join` to the shot before: dissolve, dip, flash, whip, push, zoom, tilt, ink, brush, burn, paper, leak, glitch, wipe; or {"kind": "push", "to": "up", "dur": 0.6}. **Most cuts are plain cuts.** A special one marks a new chapter, place or time.
- `beats` 4: length in beats of the music (`"beat"`, `references/world.md`).
- `sound`: true lets the clip be heard; {"early": 0.8, "late": 0.5} lets its sound begin before or stay after the picture (J and L cut); a word such as "whoosh" puts one sound of the library there.

**A person (`voice`: true shots or any clip with somebody)**: `person` {"dim": 0.4, "blur": 6, "behind": "mono" or [b, g, r], "file": "ground.mp4", "outline": [6, [0, 223, 215]], "shadow": 0.5}. The person is cut out by a model once and kept.

**A layer (`over`)** starts `on` a word, at `t`, or with a `shot` and ends `until`, after `dur`, or with the shot.
- `card`: `references/text_cards.md`. Text on a picture gets a soft dark place by itself (`shade` 0 to 1).
- `file` with `box`: left half, right half, left third, right third, top half, bottom half, small right, small left, window, or [x, y, w, h] from 0 to 1. Then `in`, `out` (fade, pop, slide-left, drop, wipe), `radius`, `border`, `tilt`, `shadow`. Without a box it covers the picture while the voice goes on: that is B-roll.
- `behind` true: between the person and the room. `blend` screen, add, multiply for dust, light, paper.

**Captions**: true, or {"style": "plain" (or voice: the spoken word in colour; box; one: word by word), "words": 5, "letters": 30, "size": 1.3 (for phones), "read": {"nineteen sixty nine": "1969"} (how words are written), "extra": [[17.5, 20, "words of an original voice"]] (only in the file), "keys": ["alarm"], "without": [[3, 6]]}. Phrases stand complete and are cut evenly ("whole": false: word by word). `render` also writes FILM.srt for YouTube and Facebook. In a `world` the camera leaves a strip for them ("room": 0.12), so they cover nothing. Not at the same time as key words.

## The style of a reference film
`edit.py like VIDEO --film FILM` measures shot length, soft or hard changes, colours and accent and writes `style.json`; `"like": "style.json"` uses its colours. It copies numbers only: choose the matching `look` and cards yourself.

## Taste, not measurable
- Three kinds of pictures in turn: wide, person, detail. After a loud minute a quiet one.
- B-roll shows the noun at the moment it is said, not a second later. No picture is there "for decoration".
- One accent colour and two fonts in a film. A card says at most five words; it does not repeat the whole sentence.
- Real archive pictures stay honest: never show another event as if it were this one; say it on a small label if it is a picture of something similar.
- Talking head: new size or B-roll every 3 to 5 seconds, giant word behind the person at most twice a minute.
