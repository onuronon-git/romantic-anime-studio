# Romantic Anime Series — GitHub References (licence-checked)

Researched 2026-12-30 via GitHub read-only search (`search_repositories`,
`search_code`, `get_file_contents` for README/LICENSE) + web licence checks.
No code was downloaded or run. Stars / last-push are as returned that day.

**Project constraints applied:** original IP only (no character may match any
existing online character — references are for *technique*, never art to copy),
English-first, builds on Paran's Onuronon 2D cartoon engine, Antigravity
Neon-Medium builder, no paid APIs, quality above speed, monetisable channel.

**Licence rule used throughout:**
- ✅ **Permissive** (MIT / Apache-2.0 / BSD / MPL-2.0) — code may be reused
  commercially with notices kept.
- ⚠️ **Copyleft / custom** (GPL, GSAP standard licence) — use as an external
  *tool*, or study the design; do **not** copy/embed the code into our repo
  without a deliberate licence decision.
- ⛔ **Reference-only** (noncommercial weights, proprietary SDK, unclear
  licence, sample art/voices) — never copy code, art, voices or weights into
  the repo or into published episodes.

---

## Shortlist table

| # | Project | Topic | Stars / last push | Licence | Verdict | Integration cost |
|---|---------|-------|-------------------|---------|---------|------------------|
| 1 | [denerFernandes/animeStudio](https://github.com/denerFernandes/animeStudio) | Code-driven cartoon engine + agent skills | 59 / 2026-12-28 | MIT (example voices/sounds have own terms) | ✅ Study first | Low–Med: JSON scene format maps to our engine |
| 2 | [jaisurya-dev-art/rigby2d](https://github.com/jaisurya-dev-art/rigby2d) | Skeletal rigging, meshes, IK, film scenes, parallax, viseme lip-sync | 831 / 2026-12-30 | MIT OR Apache-2.0 code; demo art/branding ⛔ (proprietary trademarks, DragonBones demos CC BY-NC-SA) | ✅ Code/design; ⛔ its art | Med: big system; borrow concepts/format ideas |
| 3 | [tsunehimatoi/psd2live](https://github.com/tsunehimatoi/psd2live) | Live2D-style deformation, 9-axis head turn, facial params, hair/cloth physics | 1,511 / 2026-12-30 | Editor GPL-3.0 ⚠️; `p2l-runtime`/RigIR MIT ✅ | ⚠️ Reference + MIT runtime only | High: Kotlin/Rust stack, Cubism interop |
| 4 | [opentoonz/opentoonz](https://github.com/opentoonz/opentoonz) | Professional 2D animation (exposure sheets, levels, camera) | 8,679 / 2026-12-27 | Modified BSD outside `thirdparty/` (check sub-licences) | ✅ As tool/reference | High to embed; Low as external tool |
| 5 | [synfig/synfig](https://github.com/synfig/synfig) | Vector tweening, bone rigging | 2,591 / 2026-12-27 | GPL-3.0 | ⚠️ Tool/reference only | High |
| 6 | [pencil2d/pencil](https://github.com/pencil2d/pencil) | Hand-drawn timing, onion skin | 2,005 / 2026-12-28 | GPL-2.0 | ⚠️ Tool/reference only | High |
| 7 | [DragonBones/DragonBonesJS](https://github.com/DragonBones/DragonBonesJS) | JS/TS skeletal runtime (Pixi/Phaser/Cocos) | 870 / 2026-12-12 | MIT | ✅ | Med: needs DragonBones-format assets |
| 8 | [greensock/GSAP](https://github.com/greensock/GSAP) | SVG/canvas tweening, easing, MorphSVG, motion paths | 33,424 / 2026-11-04 | GreenSock standard "no charge" licence (not MIT/OSS) | ⚠️ Use per its licence; don't vendor source blindly | Low: drop-in JS library |
| 9 | [DanielSWolf/rhubarb-lip-sync](https://github.com/DanielSWolf/rhubarb-lip-sync) | Audio → 2D mouth-shape cues (Hanna-Barbera-style shapes) | 2,980 / 2026-12-29 | MIT (per its LICENSE.md; output data is yours) | ✅ | Low: CLI in pipeline, map cues to our mouths |
| 10 | [OpenFaceFX/OpenFaceFX](https://github.com/OpenFaceFX/OpenFaceFX) | Audio+transcript → viseme curves; exports Rhubarb TSV, Moho/OpenToonz, Live2D motion3 | 32 / 2026-09-05 | MIT | ✅ (small/new — verify quality) | Low: numpy-only Python |
| 11 | [Amoner/lipsync-engine](https://github.com/Amoner/lipsync-engine) | Browser real-time viseme via AudioWorklet/Web Audio | 69 / 2026-02-07 | MIT | ✅ (small/new) | Low–Med: real-time, we render offline |
| 12 | [hexgrad/kokoro](https://github.com/hexgrad/kokoro) | Local TTS, 82M params, fixed voice pack | 11,253 / 2025-08-06 | Apache-2.0 **including weights** (per README) | ✅ | Med: Python/PyTorch or ONNX; fixed voices = consistency |
| 13 | [resemble-ai/chatterbox](https://github.com/resemble-ai/chatterbox) | Expressive local TTS / voice cloning, paralinguistic tags | 29,412 / 2026-12-26 | MIT code; README says repo is now an archive, no support | ✅ with caution | Med–High: GPU-class model, cloning needs consent/rights |
| 14 | [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl) (+ archived [rhasspy/piper](https://github.com/rhasspy/piper), 11,362★, MIT, archived) | Fast local neural TTS, many voices | 6,827 / 2026-12-28 | GPL-3.0 code ⚠️; **each voice has its own licence** | ⚠️ External tool; check voice licence per character | Low as CLI tool |
| 15 | [SWivid/F5-TTS](https://github.com/SWivid/F5-TTS) | Zero-shot voice cloning TTS | 15,845 / 2026-12-29 | Code MIT, **pretrained models CC-BY-NC** | ⛔ Reference-only for a monetised channel | — do not integrate weights |
| 16 | [OpenWebGAL/WebGAL](https://github.com/OpenWebGAL/WebGAL) | Web visual-novel engine + visual editor | 4,090 / 2026-12-30 | MPL-2.0 | ✅ | Med: TS engine; borrow scene/script grammar |
| 17 | [renpy/renpy](https://github.com/renpy/renpy) | Visual-novel engine (dialogue, staging, ATL transforms) | 7,208 / 2026-12-29 | Mostly MIT, some LGPL portions; generated project files CC0 | ✅ | Med–High: Python engine, not our renderer |
| 18 | [Monogatari/Monogatari](https://github.com/Monogatari/Monogatari) | Simple web visual-novel engine | 906 / 2026-12-13 | MIT | ✅ | Low–Med |
| 19 | [avgjs/pixi-live2d](https://github.com/avgjs/pixi-live2d) | Live2D model as Pixi sprite | 681 / 2017-04-12, archived | NOASSERTION + Live2D Cubism Core is proprietary (Publication Licence; small-scale exemption, expandable apps excluded) | ⛔ Reference-only | — do not build on Live2D SDK |
| 20 | [Prinzhorn/skrollr](https://github.com/Prinzhorn/skrollr) | Parallax scrolling | 18,374 / 2018-01-23, archived | MIT | ⚠️ Idea only; unmaintained | Low, but don't depend on it |

Also seen and rejected as primary references: `storytold/anicraft`
(767★, Apache-2.0, Rust 2D editor — promising but a whole editor to adopt),
`tahoma2d/tahoma2d` (758★, licence NOASSERTION — unclear, reference-only),
scroll-parallax libraries generally (web-scroll problem, not camera parallax).

---

## Per-topic findings

### 1. Anime character rigging / turnaround consistency
- **animeStudio (#1)** is the closest match to our exact workflow: characters
  from a description, same person drawn front/side/back, 24 haircuts drawn
  lock-by-lock holding from every angle, JSON/TypeScript scenes → SVG → MP4,
  deterministic, and it ships **agent skills** (`animestudio`,
  `animestudio-characters` incl. turnarounds, `animestudio-sets`,
  `animestudio-script`, `animestudio-animation`). Study its skill structure
  and character/scene JSON schema design for our own skill — write our own,
  don't copy its example characters/voices.
- **Rigby2D (#2)**: AutoRig from layered PSD/SVG, weighted meshes, IK/physics/
  slider constraints, skins, "poses and faces" system, film workspace with
  camera + parallax painted layers + viseme lip-sync. Best permissive source
  for rig data-model ideas (bones/slots/skins/events/clipping).
- **psd2live (#3)**: the Live2D-style parameter model done openly — warp/
  rotation deformers, multi-axis parameters, blend shapes, 9-axis head turns,
  facial-expression parameters, pendulum hair/cloth physics, neutral `RigIR`.
  This is how anime faces stay consistent while turning/expressing. Editor is
  GPL (study, don't copy); runtime/RigIR are MIT.
- **No good permissive turnaround/expression-sheet art dataset exists on
  GitHub** — searches returned 0–1★ prompt/art repos. That's fine and safer:
  we design Adrian/Elena original turnarounds ourselves (front, 3/4, side,
  back + expression sheet) as engine assets, using the parameter systems
  above. Never trace or copy an existing character sheet (copyright + the
  original-IP rule).

### 2. 2D animation engines (SVG/canvas)
- Our engine stays the core. Borrow: animeStudio's compile→evaluate→frame
  pipeline and validation; Rigby2D's pose evaluation/constraints; GSAP (#8)
  easing/morph ideas (or the library itself under its licence) for camera,
  hair/cloth follow-through and UI-like motion; DragonBonesJS (#7) if we ever
  want a proven skeletal runtime format instead of inventing one.
- OpenToonz (#4) / Synfig (#5) / Pencil2D (#6): professional concepts —
  exposure-sheet timing (ones/twos, holds), levels/layers, onion skin,
  camera stand — as *reference and optional external tools*, not code to embed
  (C++ size; GPL for Synfig/Pencil2D).

### 3. Lip-sync / viseme
- **Rhubarb (#9)** is the proven choice: audio in, timed mouth-shape cues out,
  MIT, output belongs to us. Design our mouth set around its shape set
  (plus anime-specific small/open/round variants) and map cues in-engine.
- **OpenFaceFX (#10)**: transcript-aware viseme *curves* (smoother than
  discrete shapes) and multi-format export; small project, test before trusting.
- **Amoner lipsync-engine (#11)**: real-time browser visemes — useful only if
  we later do interactive previews; offline rendering doesn't need it.
- Pipeline shape: TTS wav + script text → Rhubarb/OpenFaceFX cues → mouth
  parameter track, with manual override per line for close-ups.

### 4. Expression sheets
- No reusable permissive asset found (see §1). Build our own system:
  expression = named parameter preset (brows, eyelids, pupils, mouth base,
  blush, sweat/vein marks as toggle layers) over the psd2live-style parameter
  model, with an approved expression sheet per character (neutral, smile,
  laugh, shy/blush, sad, tearful, angry, surprised, jealous, determined…)
  rendered from the rig itself so sheet and animation can never drift apart.

### 5. Visual-novel / anime scene composition
- **WebGAL (#16)**, **Ren'Py (#17)**, **Monogatari (#18)**: decades of solved
  staging grammar — background / character sprite positions / dialogue box,
  enter-exit transitions, expression swaps mid-line, camera pans/zooms
  (Ren'Py ATL), scene script as readable text. We render video, not a game,
  but our episode script format should steal this grammar: `scene bg`,
  `show elena at right expression=shy`, `camera push-in`, dialogue lines.
  WebGAL (MPL-2.0, web-native, visual editor) is the closest fit to study.

### 6. Free/local TTS voice consistency
- **Kokoro (#12)** — first choice to test: Apache-2.0 weights (commercial-safe),
  small/fast, *fixed* voice pack = same Adrian/Elena voice every episode,
  no cloning-rights problem. Risk: emotional range for romantic drama.
- **Chatterbox (#13)** — most expressive + paralinguistic tags (`[laugh]`,
  `[chuckle]`) and cloning, MIT; but README now frames it as an unsupported
  archive, heavier compute, and cloning requires a reference voice we have
  rights to (e.g. Paran's own or a consented actor — never a celebrity/anime VA).
- **Piper (#14)** — fastest/lightest, great for drafts and timing; GPL code
  (run as external CLI, don't embed) and **per-voice licences vary** — verify
  the exact voice's licence before it becomes a character's permanent voice.
- ⛔ **F5-TTS (#15)** weights are CC-BY-NC: do not use for a monetised channel,
  however good the cloning sounds. Same caution applies to XTTS-v2-style
  models generally — always check *weights*, not just code licence.
- Consistency rule regardless of engine: lock voice + seed/settings per
  character in the series bible; re-rendering a line must not change identity.

### 7. Layered background / parallax
- Rigby2D's scene composition (painted layers with parallax + animatable
  camera, depth of field) and animeStudio's sets (layers, props, lighting,
  camera) are the relevant models: background split into sky/far/mid/near/
  foreground-occluder layers, each with a depth factor; camera move drives
  differential offset + slight scale/blur. Web scroll-parallax libs
  (skrollr #20, archived) solve a different problem — idea only.
- Backgrounds must be original art (our own layered SVG/painted sets);
  no traced anime backgrounds.

---

## Top 5 to study first

1. **animeStudio** — nearest neighbour to our whole pipeline (description →
   rigged character → JSON scene → SVG/MP4, agent skills included). Study:
   character/scene schema, turnaround approach, skill file structure.
   MIT; ignore its example art/voices.
2. **Rigby2D** — best permissive rig/scene data model (bones, meshes, IK,
   skins, faces, parallax scenes, viseme lip-sync, film render). Study design;
   its demo art/branding are not ours to use.
3. **psd2live** — the anime face-consistency model (deformers, parameters,
   9-axis head, expression params, hair/cloth physics). Reference-only for the
   GPL editor; MIT runtime/RigIR if ever needed. Do not pull in Live2D Cubism
   formats/SDK — proprietary publication licence.
4. **Rhubarb Lip Sync** — drop-in, MIT, proven mouth cues; defines our mouth
   shape set and the audio→animation track format. (OpenFaceFX as the
   curve-based upgrade path to evaluate.)
5. **Kokoro** — commercial-safe local TTS with fixed voices for cast
   consistency; test emotional range early, with Chatterbox as the expressive
   fallback and Piper for drafts.

Close sixth: **WebGAL** for episode script/staging grammar.

## Licence warnings (read before copying anything)

- **Weights ≠ code.** F5-TTS: MIT code, CC-BY-NC weights → ⛔ for monetised use.
  Always verify TTS model *and* voice licences separately (Piper voices too).
- **Sample art/voices are not covered** by a repo's code licence: Rigby2D demo
  art (proprietary/CC BY-NC-SA), animeStudio example voices/sounds, DragonBones
  demo characters. Never ship them.
- **GPL tools** (psd2live editor, Synfig, Pencil2D, piper1-gpl): fine to run as
  external tools and study; copying code into our repo would impose GPL on it.
- **GSAP** is free under GreenSock's own licence, not open source — read it
  before bundling; don't assume MIT rights.
- **Live2D Cubism** Core/SDK is proprietary with a Publication Licence
  (small-scale exemption exists, expandable applications excluded) — building
  the series on it creates a licensing dependency; psd2live's MIT runtime is
  the open alternative if that model is ever adopted.
- **Original IP:** no existing anime character, background, voice or music may
  be copied/traced/cloned. References teach technique only.
- Small/new repos (animeStudio 59★, OpenFaceFX 32★, Amoner 69★) are
  idea sources, not dependencies to bet the series on without testing.
