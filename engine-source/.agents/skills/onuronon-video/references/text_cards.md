# Text cards (`assets/onuronon_titles.js`)

Used in `edit.json` as `"card": {"style": ..., ...}`, over a picture or with `ground` as a whole shot. In a web page: `const go = Titles.card(root, spec); go(t)`. English and Bengali; Bengali is always moved by word.

| style | What it is | Its own fields |
|---|---|---|
| `label` | place and date over archive pictures: big line, colour bar, small line | `text` [1 to 3 lines], `align` |
| `name` | who speaks: name and job at the lower edge | `text` [name, job] |
| `sharpen` | letters come out of the blur: chapter title | `text` [title, small line] |
| `type` | typewriter: files, letters, dates | `text` [..] |
| `big` | one giant word, best `behind` a person | `text`, `wide` 0.92 |
| `key` | two or three short lines on the voice, one is big | `text` ["But look", "!one level", "down"] |
| `strip` | black on a colour strip with thin guide lines | `text` |
| `count` | a number that runs up, with `part` 0 to 1 also a ring | `value`, `from`, `prefix`, `suffix`, `digits`, `text`, `group` false for 1202 |
| `bars` | small bar chart | `bars` [["June", 147], ...], `mark` (index), `suffix` |
| `quote` | said words, *important ones* in colour | `text`, `who` |
| `marker` | sentence with a marker pen over *these words* | `text`, `letters` in a line |
| `point` | a line from a thing to its name | `text`, `point` [x, y], `at` |
| `list` | up to four things, one after another | `items`, `times` |
| `stamp` | a rubber stamp | `text` [word, small] |
| `caption` | made by `"captions"`, not by hand | |

For all: `at` [x, y] (0 to 1), `size`, `accent`, `color`, `font` (sans, wide, tall, poster, slab, type, serif, mono), `ground` (olive, navy, red, black, teal, violet, cream, white), `grid` false, `upper` false, `come` (sharpen, type, rise, blur, pop), `times` for lines that wait for their word (`key` finds them alone).

- `*word*` takes the accent, `!line` in `key` is the big one.
- A card stands 0.5 seconds and 0.2 for each word, or longer; half of it if the words are spoken at the same time.
- Never on a face. Lower left or right third, away from the middle of a talking head.
- One family for a film: history `label`, `type`, `quote`; talking head `big`, `key`, `strip`, `count`; science `point`, `count`, `bars`.
- Colour bar of `label` and gold letters need a dark place behind them.
