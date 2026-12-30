# How to upgrade an engine

The same seven steps for every engine, small repair or large one.

1. **Understand.** Read `PROJECT.md`. Write down in one sentence what the owner wants to see. A new direction, a paid tool, merging or removing engines: show a short plan first and wait for the yes.
2. **Start.** `studio.py start ENGINE` makes a backup and prints files, limits, ideas, last changes and rules.
3. **See the fault in numbers.** `studio.py check` on a scene that shows it. If no check sees it, write one first: one function in `studio/checks.py` (engine2d: `engine2d/tools/checks.py`).
4. **Change the engine, not the film.** `studio.py api ENGINE WORD` and `show NAME` find the place. **Upgrade means: add features and correct mistakes, never take a feature away** (`finish` compares all names). Keep old function names working. Nothing may depend on one film, topic or character.
5. **Prove it.** Check the scene again, look at a few pictures (for movement 8 pictures a second in a row, single stills hide the faults), and for engine2d run `node engine2d/tools/stress.js FILM --scenes 60 --drawn 4` (random scenes).
6. **Teach it.** `studio.py learn ID ENGINE CHECK BAD GOOD "rule"`, then `builtin ID "how"` if the engine now prevents it.
7. **Finish.** `studio.py finish ENGINE "what changed"` runs all tests, writes the lists in `SKILL.md` and the change log. Correct `limits` and `ideas` in `engines.json`. New wishes or decisions of the owner go into `PROJECT.md`, in one line. If people can now do something new with the engine, add it to `Project_Guide/PROJECT_GUIDE.md` (also limits and next upgrades, chapter 11) and run `node studio/guide.js` (PDF).

## A new engine
1. Put `onuronon_NAME.js` or `.py` into `assets/` (or its own skill folder beside this one).
2. A web engine draws every moment from the time alone: a paused GSAP timeline in `window.__timelines.main`, and `data-duration`, `data-width`, `data-height` on the page. Then all page checks work at once.
3. Add it to `studio/engines.json` with a small example in `examples/`.
4. `studio.py finish NAME "new engine"`. It now appears in `SKILL.md` by itself.

## Where things are
| Place | Content |
|---|---|
| `studio/` | the tool, checks, lessons, this page, the owner's decisions, change log |
| `engine2d/` | characters, places, physics, both film players; `pattern/` is the measure for new people, never delete it |
| `assets/` | all other engines, fonts, maps |
| `sound/` | the sound engine, its library, licence rules (`rights.json`) and page |
| `scripts/` | voice timing, media search, captions, joining scenes, the older mixer |
| `examples/` | one working scene for each engine |
| `references/` | one page for each engine, read only when it is used; `archive/` holds the old long guides |

## Keep it small
`studio.py size` shows how many tokens an AI reads. Limits: `AGENTS.md` 625, `SKILL.md` 1,750, every other page 4,000. A page over its limit is shortened or split. `studio.py clean` lists renders, caches and old engine backups; show the list to the owner before `clean --yes`.
