# From idea to finished film

Stop at the three gates for the owner's yes, unless they ask for a complete run. `S` stands for `python .agents/skills/onuronon-video`.

## 1. Topic
Search the web for stories with a strong picture and a strong idea (mathematics, physics, engineering, history of science, mysteries). Offer 3 to 5: a hook of five seconds, the scientific core, format, which engines show it.
**Gate 1:** topic, format (16:9 or 9:16), language, voice (their own recording, their cloned voice ([voice.md](voice.md)) or a computer voice), length.

## 2. Script and list of shots
`Projects/NAME/script.md` and `beats.md`. Check every fact with a source. A sentence of 10 to 12 seconds gets 3 or 4 different pictures of 2.5 to 4.5 seconds. Choose for each picture:

| The sentence is about | Engine |
|---|---|
| a person, a discovery, a place, a storm, a crowd | `engine2d` |
| a formula, a curve, geometry, a mechanism, waves | `manim`, or `cinema` when the camera shall fly through the lesson |
| a journey, a country, an expedition | `maps`, 4 to 6 seconds, then the scene at the place |
| numbers, a comparison, an interface, parts of an object | `motion` |
| a letter, a photo, a newspaper of the time | `photos` or `board` |

Change size and angle at every cut: wide, medium, close, from below, over the shoulder, from above. A new thing every 3 to 5 seconds, and after the loudest moment a quiet shot.
**Gate 2:** facts, rhythm, engines of the shots. Show a few still pictures, not a render.

## 3. Voice and timing
Read [audio-media-pipeline.md](audio-media-pipeline.md). The voice comes first, pictures follow it. `S/scripts/srt_sync.py` turns voice or `.srt` into `beat_cues.json` (Manim: `play_until_cue`) and `beat_cues.js` (web scenes: `ONURONON_CUES.at("word")`). engine2d takes the voice file directly and moves the lips.

## 4. Pictures and films from archives
`S/scripts/scout_media.py --query "..." --kind image|svg|video --out-dir Projects/NAME/media --credits Projects/NAME/credits.md`. Only free licences pass. Look at one frame of every film clip: some start with titles.

## 5. Scenes
- engine2d: `new_film.py`, edit `scene.json`, then `film.py FOLDER --pictures`.
- Manim: subclass `OnurononMathScene`, start from `examples/manim`.
- Web scenes: copy the example of the engine, keep the clock (`window.__timelines.main`). `S/scripts/build_rig_scaffold.py --tier mograph` makes an empty one. Render with `hyperframes render`.
- `studio.py check` on every scene before rendering. It takes seconds, a render takes minutes.
- Long films: one folder a scene, listed in `episode_manifest.json`. `S/scripts/render_episode_batch.py --manifest ... --render --qa`, one scene again with `--only ID`.

**Gate 3, look yourself:** pictures of at least 960 pixels at start, middle and strongest moment of every scene, and four pictures a second across every change of scene. Left and right hands, thumbs, elbows, necks. Sharp where the eye should be. Formula and fact right. Likeness.

## 6. Sound and export
- `render_episode_batch.py --manifest ... --assemble` joins the scenes with straight cuts or short soft changes.
- Sound: `python .agents/skills/onuronon-video/sound/sound.py` ([sound.md](sound.md)): `scan` every scene, `join` the lists, write moods and places, mix. Real recordings are the standard, `--mode calculated` is the choice. 6 to 10 clear sounds for 3 minutes, never on every cut.
- **Licence stop:** `sound.py rights SOUND.json` must say CLEARED. With `"audio": {"sound": "..."}` in the manifest `--assemble` mixes by itself and puts rights and credits beside the film.
- Captions: `S/scripts/render_captions.py --style doc-pill|kinetic-pop|editorial-bar`. Bengali never with FFmpeg `drawtext`.
- `studio.py check Export/FILM.mp4`, then hand over the film, `.srt`, picture credits `credits.md`, `credits.txt` for the sound and `rights.md`.

## After the film
Every remark of the owner becomes a lesson (`studio.py learn`). `studio.py clean` lists what can go.
