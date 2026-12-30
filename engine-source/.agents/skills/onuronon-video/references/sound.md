# Sound for every film

`python .agents/skills/onuronon-video/sound/sound.py` (called `sound.py` here). One list, `sound.json`, makes voice, music, effects and places, mixes them and checks the licences. It works for every engine and any length. Example: `examples/sound/sound.json`.

## Way of working
1. **Scenes:** `sound.py scan SCENE` finds the moments that need a sound and writes `events.json`: a folder of a web scene or engine2d film, or a Manim file (`scan FILE.py SceneName`).
2. **List:** `sound.py new Projects/FILM --video FILM.mp4 --voice VOICE.mp3 --licence "OWN"` writes a first `sound.json`. Then choose moods, places and sounds after the story. Film of many scenes: each scene may have its own `sound.json`; `sound.py join episode_manifest.json` puts them at their right times.
3. **Mix:** `sound.py Projects/FILM/sound.json --video FILM.mp4`. In `episode_manifest.json` write `"audio": {"sound": "Projects/FILM/sound.json"}` and `render_episode_batch.py --assemble` does it.
4. **Check:** `studio.py check Projects/FILM/sound.json`, read `rights.md`, then listen once from beginning to end. A computer cannot judge taste.

`sound.py list [WORD]` names every sound. `sound.py try KIND OUT.wav` lets the owner hear both ways of one sound.

## Way A or way B
A, `recorded`, is the standard (owner, 2026-12-24): real instruments and real sounds, all CC0. B, `calculated`, is the choice: only formulas. What one way does not have comes from the other or is left out, and the report says so.
- Whole film: `"mode": "calculated"` or `--mode calculated`.
- One kind: `"ways": {"rain": "calculated", "music": "recorded"}`. One sound, place or music part: `"mode": "calculated"` in its line.

## Words of sound.json
Times in seconds, loudness `db` relative to the normal level of the sound.

| Part | Fields |
|---|---|
| Film | `length`, `mode`, `publish` (`["youtube","facebook"]`), `space` (echo of the place in seconds, 0.3 room, 0.9 street, 2.5 church), `levels` (`{"music": -2}`), `fade`, `seed`, `key` (62 = D), `lufs` (-14) |
| `voice` | `file`, `t`, `licence`, `credit`, `url`, `proof`; for all lines at once `voice_licence`, `voice_credit`, `voice_proof`. Long recordings are measured sentence by sentence |
| `sounds` | `kind`, `t`, `m` (metres away), `pan` (-1 to 1), `db`, `dur`, `until` |
| `places` | `from`, `to`, `in`, `out`, `sounds`: `{"rain": -32, "clock": -38}`. -30 is present, -40 is felt more than heard |
| `music` | `from`, `to`, `mood`, `db`, `rise` (0 to 1), `swell`, `stop` (sudden silence), `end`: `close` or `open`; or your own `file` with `licence` |
| `clips` | Own sound of an archive film or interview: `file`, `t`, `start`, `dur`, `licence`, `credit`, `url`, `bus`: `effects`, `place` or `voice` |
| `event_files` | `file`, `at`, `from`, `to`, `ground` (`stone`, `wood`, `grass`, `gravel`, `snow`, `soft`), `only`, `without`, `map` (`{"pop": "tick"}`), `gap`, `db`, `mode`, `place: false` |
| `scenes` | `file` (another sound.json), `at`, `length`, `without` |

Moods: calm, wonder, light, mystery, tension, chase, storm, sad, triumph.

## Marks inside a scene
- **Web scenes** (maps, motion, text, photos, stage, simple): `data-sound="paper"` on an element sounds when it appears. `data-sound-at`, `data-sound-db`, `data-sound-dur`, `data-sound-m`; `data-sound="none"` keeps it silent. Anything else: `window.ONURONON_SOUNDS = [{ kind: 'camera', t: 4.2 }]`.
- **Manim:** `self.sound("impact", db=-3)`; `self.sound()` before an animation keeps it silent.
- **engine2d:** steps, hits and things put down come from the movement; weather, place and voice lines from `scene.json`.
- Without marks `scan` only proposes a few quiet sounds. `"by": "proposal"` may be thrown out with `without`.

## Taste
- A sound has a visible cause. No whoosh on a cut, a title or a camera move.
- Place first (it makes a picture real), then a few clear sounds, then music. In 3 minutes 6 to 10 sounds that people notice are enough.
- The music changes with the story, and it rests. Before the strongest moment: `"stop": true`, two seconds of quiet.
- Under the voice everything steps back by itself. Hard sentences get more room.

## Licences
All rules, sources and authors: `sound/SOUND_LICENCES.md`. The words for `licence`: `OWN`, `Public domain`, `CC0`, `CC BY 4.0` (with `credit` and `url`), `LICENSED` (with `proof`), `MINIMAX PAID` (with `proof`), `YOUTUBE AUDIO LIBRARY` (not for Facebook).
- Not cleared: the engine stops before the export. `--draft` makes a test, marked as draft. Never change a licence word to get past the stop: ask the owner.
- NC, ND and SA licences, `edge-tts` and the Piper voices alan, joe, lessac, ryan are refused.
- Beside every mix: `rights.md` (proof, keep it), `credits.txt` (for the description), `report.json`.

## A sound that the library lacks
Fixed rule of the owner (2026-12-24): **library, then free CC0 recordings, then a calculated sound**; every new sound is stored with its licence and reported to the owner.
- The mix follows it by itself: for an unknown `kind` (or one that is only calculated so far) it searches 19,873 CC0 recordings, lets a recogniser test the best, and stores up to three only when they are clearly this sound. It needs internet once; `sherpa-onnx` makes the test better.
- Not sure? It stops and names the next step. Look at `sound.py find KIND --words "sword clash,sword hit" --look` (commas separate choices; `--place` for a background). Then `--take ID,ID` if title and "hears" fit. Names with two meanings (crane, bat) always need words.
- Nothing fits: `sound.py recipe KIND '{"length":1.4,"layers":[...]}'`. A layer is noise (`"band":[600,2500]`) or a tone (`"hz":320`, `"to":410`, `"parts":[1,2.3]`, `"wobble"`, `"rate"`), with `gain`, `start`, `length`, `attack`, `decay`, `repeat`: [shortest, longest pause]. `--place` for a background, `--db` for its loudness.
- **Always tell the owner** what is in `new_sounds.md` beside the mix (sound, way, author, licence, link) and give a sample: `sound.py try KIND OUT.wav`.
- Search is for effects and places. Music is composed; own music needs its licence.
- New sounds are in `library/added.json`. Never overwrite this file in an upgrade.

## Add a recording to the shipped library
`sound/tools`: `choose.py` (finds CC0 clips and lets a recogniser test them), a line in `picks.txt`, `build_library.py SOURCES --only NAME`, then `python sound/rights.py` writes the licence page again.
The older `scripts/mix_episode_audio.py` and the `sound.py` inside flying camera films still work; its eight sounds have the same names here.
