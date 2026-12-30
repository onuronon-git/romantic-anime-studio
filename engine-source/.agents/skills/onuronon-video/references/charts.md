# `edit`: living charts and diagrams (`chart` layer of a world, `edit/graph.py`)

A chart is a layer like a photo: `{"chart": {...}, "at": [0.5, 0.5], "w": 0.84, "name": "c"}`, or the ready station `{"ready": "chart", "chart": {...}}`. Every part comes on its word: write `on` (spoken word) or `t` (seconds after the layer) beside it. Interface mockups and glass cards: `references/motion.md`.

All kinds: `look` dark, red, paper, archive, white (`card`: true puts it on a card), `title`, `sub`, `source` (write it whenever numbers come from somewhere), `unit` (after the number), `before` (in front of it), `digits`, `hot` (name of the one thing in the accent colour), `letters` 1.2 (larger), `dur`, `stops` [{"on": word}] (the chart waits there).

| `kind` | For | Data |
|---|---|---|
| `line` | change over time | `series` [{"name": "Europe", "points": [[1300, 75], [1350, 55]], "on": ..}], `marks` [{"x": 1347, "text": "The plague arrives", "on": ..}] |
| `bars` | compare amounts (`up`: true for columns) | `items` [{"name": "Paris", "value": 50, "hot": true, "on": ..}] |
| `race` | places change over years | `frames` [{"x": 1300, "values": {"Venice": 80, "Genoa": 90}}, ...] |
| `timeline` | what came when | `items` [{"at": 1347, "text": "Ships reach Messina"}] |
| `flow` | cause and effect, a cycle | `nodes` [{"id": "r", "text": "Rat", "at": [0.1, 0.3]}], `links` [{"from": "r", "to": "f", "text": "blood", "bend": -0.35}] |
| `people` | a part of a crowd | `total` 60, `cols` 20, `parts` [{"n": 30, "text": "died", "on": ..}] |
| `ring` | one share | `value` 50, `unit` "%", `text` |
| `share` | parts of a whole | `parts` [{"name": "Villages", "value": 72}] |

- A label or arrow can hold on to a part: `"follow": {"layer": "c", "at": "Paris"}`.
- Taste: one message for each chart, said in the `title`. At most five series, seven bars. One thing is `hot`, the rest stays calm. A number the narrator says appears on the word, not before. Leave the finished chart alone for one second.
- Never invent numbers. An estimate is called an estimate in `sub` or `source`.
