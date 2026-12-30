# Find and download (`media/media.py`)

Photos, videos, music and sounds that may be in a film that earns money, with the proof beside them. `media.py` means `python .agents/skills/onuronon-video/media/media.py`.

- `find "WORDS" --film FILM --kind video` (photo, video, music, sound; `--from nasa,pixabay`; `--long`) searches all sources and writes `FILM/media/found.jpg`, a numbered sheet. **Look at the sheet**: titles are often wrong.
- `take 3,5 --film FILM --as launch` downloads these numbers, tests them and writes the credits. `--part 60-90` takes only these seconds, `--big` allows more than 600 MB.
- `look FILE [--part 60-90]` one picture with times, cuts, black edges and movement: choose `from` and `to` with it.
- `find "rocket" --kind graphic --film FILM [--look line|solid|color] [--ground dark|paper|"#223344"] [--own MINE.svg]` SVG icons (ten free collections), transparent PNG (Pixabay), SVG (Wikimedia) **beside our own drawings** on the ground of the film, with points for words, style and ground. The points do not see beauty: look at `found.jpg`, compare, take the better one, one style for a whole film. Nothing good? Draw an SVG yourself, compare it with `--own`, put a good one on the shelf for all films: `keep MINE.svg --as rocket --words "rocket,launch"`.
- `add FILE --film FILM --licence "OWN"` for the owner's files. With a foreign licence also `--credit`, `--url`, `--proof`.
- `link URL --film FILM --proof "..."` takes one video or its sound (`--sound`) from a website with yt-dlp. **Only with a reason**: the owner's own video, a written permission, or a free licence shown on that page. "Everybody uses it" and "short parts are fair use" are no reasons: tell the owner and look for a free one.
- `rights --film FILM` must say CLEARED. `media/media_credits.txt` belongs under the published film.

| Source | Good for | Rule |
|---|---|---|
| nasa | space, engineering, history | free; no logo, nobody famous as advertising |
| pixabay | modern B-roll, nature, city, music | free, key needed |
| wikimedia, openverse | history, science, persons | read the licence: BY needs a credit; NC and ND are refused, SA only when the owner agrees |
| archive | old films, newsreels | only when marked as free; check who made it |
| pexels | B-roll | only with a key; new keys were paused in December 2026 |

- Keys: one line each in `keys.env` in the project folder (`PIXABAY_API_KEY=...`). Never in a film, a message or GitHub.
- Search two or three plain English nouns ("computer 1969", "ocean wave"), not sentences. Nothing found: the wider word, then the place, then the time.
- Sounds: the library of `sound` comes first (895 files), then `media.py find --kind sound`. Music: `sound` can also compose.
- People: no real person in a false light. Persons who are seen in stock films are no witnesses, patients or criminals.
