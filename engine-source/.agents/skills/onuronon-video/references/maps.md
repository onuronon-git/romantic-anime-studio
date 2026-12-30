# Maps

Two engines. **`map` layer** (`edit/atlas.py`): globe, terrain, rivers, borders of a year, routes, spreading fronts, in documentary looks; use it in every film made with `edit`. **Web maps** (`assets/onuronon_maps.js`): sharp vector map for page scenes and Bengali pins; second part of this page.

## 1. The `map` layer of a world
```json
{"ready": "map", "on": "in october", "map": {"style": "dark", "at": [15, 46], "span": 44, "year": 1347,
  "borders": 1300, "moves": [{"on": "london", "at": "London", "span": 9, "dur": 2.5, "tilt": 0}],
  "routes": [{"name": "ship", "through": ["Caffa", "Istanbul", "Messina"], "sea": true, "on": "sailed", "dur": 5, "line": "dash"}],
  "places": [{"at": "Messina", "text": "Messina", "sub": "October 1347", "on": "messina", "pulse": true}],
  "areas": [{"lands": ["land"], "from": [{"at": "Messina", "reach": 650, "on": "crept inland", "dur": 5}]}],
  "clock": {"from": 1346, "to": 1353, "on": "seven years", "dur": 8, "at": [0.8, 0.2]}}}
```
Working example without any media: `examples/edit_maps`. As a layer: `{"map": {...}, "full": true, "name": "map"}`, or on the table `{"map": {...}, "w": 0.92, "frame": "torn", "tilt": [14, 0]}`. Ready stations `map` and `sheet` do it for you. Times: `on` (word) or `t` (seconds after the layer) in every entry; `until` lets it leave.

- **Camera**: `at` (a town, a land or [longitude, latitude]), `span` = height of the picture in degrees: 140 the globe in space, 60 a continent, 20 a land, 5 a town. `moves` fly there; from 140 to 9 is the dive from space. `"flat": 1` with `span` 185 is the whole world as a flat map; a move from 0 to 1 unrolls the globe. `turn` degrees, `spin` degrees a second (globe), `creep` slow approach, `"ride": "ship"` follows a route.
- **`style`**: paper, archive, relief (light); dark, red, space (real Earth from above), night (city lights).
- **`borders`**: "now", a year (1300, 1914), "none", or a list `[{"of": 1300}, {"of": 1914, "on": ".."}]`; `fill` colours the lands. `rivers`, `grid` true or false.
- **`routes`**: `through` two or more places; `sea` goes round the land (`canals` true: Suez and Panama are open), `arc` 0.1 lifts it (flights), `line` solid, dash, dots; `head` arrow, dot, none.
- **`areas`**: `lands` names (`year` for old ones), "land" or "all"; `from` places with `reach` in km: a front spreads. Put all places of one spread into ONE area, or the colours lie on each other.
- **`places`**: `side` right, left, top, bottom (found by itself), `sub`, `pulse`, `size` .046 (on a small sheet .065 or more). `names`: wide letters over seas and lands `{"text": "BLACK SEA", "at": [34, 43], "wide": 9}`.
- **Something that travels**: `{"file": "ship.svg", "h": 0.1, "follow": {"layer": "map", "at": {"route": "ship"}}, "offset": [0, -0.05]}`. A label or photo on a town: `"at": "Venice"`.
- Old names: Caffa, Constantinople and similar are found; else give [longitude, latitude].
- **Rights**: `edit.py render` writes `FILM/map_credits.txt`. Terrain needs the credit line; old borders are GPL-3.0 data and approximate: say "about" for exact frontiers.
- The first map of a region loads its data (needs the internet once, kept in the models folder).

Taste: a place is named when it is said. Three to six names at a time. After a dive the map rests for a second. Change style between maps: paper sheet for the old story, dark full picture for the spread.

## 2. Web maps (`assets/onuronon_maps.js`, `.css`)

Working example: `examples/page/maps_routes`. Functions: `studio.py api maps`.

- **Animated Historical Map & Route Engine v2.0 (`onuronon_maps.css` + `onuronon_maps.js` + offline Public Domain `assets/geo/world_50m.js`)**: 242 high-detail Natural Earth `50m` countries & islands (100% offline, Public Domain, `fill-rule: evenodd`) with 3 documentary themes (`navy-cosmos`, `archival-parchment`, `dark-telemetry`), **After-Effects Stateless 3D Keyframe Camera Rig** (`addCameraKeyframe`, `flyTo` with automatic Van-Wijk parabolic `arcZoom`, `holdDrift`, `flyToBounds`, `bindCameraClock` — always zoom closely `5×–14×` with `20°–30°` 3D perspective tilt whenever focusing on small cities/islands, then pull out smoothly!), **Continuous Vector Rasterization via native SVG `viewBox` zoom** (4K-crisp coastlines even at `13×+` zoom, zero GPU bitmap upscaling blur), exact analytical 3D→2D screen-space bilingual pins, inverse-zoom user-space Catmull-Rom routes & geometric sub-path dashed arcs (zero SVG `<mask>` or `non-scaling-stroke` dasharray glitches, exact geographic endpoints), inline-styled highlights + tiny-island locating halos (`STP`, `SGP`, `MDV`), concentric `addAreaPulse` shockwaves, live Date + Lat/Lon/Zoom HUD, and framed `.omap-broll-pip` cards for synced NASA/Wikimedia HD B-roll overlays!

Rules from corrections:
- A map stays 4 to 6 seconds, then the film goes on to the scene at the place. Zoom close (5 to 14 times, tilt 20 to 30 degrees) for towns and small islands.
- Move the camera only with its key frames: `addCameraKeyframe`, `flyTo`, `holdDrift`, `flyToBounds`, `bindCameraClock`.
- Load `assets/geo/world_50m.js`. Never read that file into the AI's context: 1.6 MB of coordinates.
- Highlight colours go into `element.style`. Frame countries with `moveToBounds`, so no border is cut.
- Look up true coordinates of start and end. Routes and pulses are invisible until their time.
