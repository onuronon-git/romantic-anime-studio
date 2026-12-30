# The project in one page

Read this instead of old conversations. One line for each fact; keep it under 1,750 tokens.

## Goal
A system that makes full length science films of any topic for the channel Onuronon (YouTube 16:9, Facebook reels 9:16), in English and Bengali: 2D animated stories, mathematics, maps, motion graphics, edited footage and talking heads, sound. Quality of theatre and advertising films. Reusable for every new film, and better after every film.

## What the owner likes
- The two Cosmos clips in `Style_References/2D_Cartoon_References` are the model: bold ink lines, flat colours, one tint of light on the whole figure with a calm darker side and a thin bright edge, dark dramatic pictures.
- Places drawn by code as layers, like After Effects, always in motion: wind, rain, storm, light. Not still pictures from an image generator.
- Natural movement: calm short steps, eyes then head then body, right hand grips, heads that turn without a jump. Lightning lights the people too.
- Real physics everywhere: nobody walks through anybody, bumps have effects, things have weight.
- Many camera angles and moves, something new in every picture, blur only with a reason.
- Every engine learns from corrections, measurably and cheaply. Automatic, free, reusable tools.
- Short answers, no waste of tokens. Speed of drawing matters less than quality, but waiting without knowing why is annoying: say what runs and how long.

## What the owner rejected
- Airbrushed or hard light on bodies, too much blur, long steps, upper body leaning back, a neck that swells or looks cut off, fingers that look cut, text slides instead of story, whoosh sounds on every cut, fake one-takes made of zoom blur, parked maps, vertical films made by shrinking 16:9.
- Work that serves only one test character. Newton, Einstein and Tesla are only examples.
- Drawing or rendering on their computer without being asked. Rendering again and again where a check or a still is enough.

## Decisions
| Date | Decision |
|---|---|
| 2026-12-20 | No logo until the owner gives its style. 16:9 is the standard, 9:16 only on request |
| 2026-12-22 | engine2d becomes the new character engine. Photos plus a drawing model only for the likeness of the head; body, clothes, hands and movement by code |
| 2026-12-22 | Both ways of drawing a head stay available: the free local model and Antigravity's image tool. The owner chooses |
| 2026-12-23 | The older engines (`global_character`, `vector_v5`, `mesh_rig`, `vector_hands`, `cosmos_cinema`, `dialogue_director`, `vector2d`) stay a full part of the project as engine `simple`, for plain animation without acting hands. Never delete them |
| 2026-12-23 | Light, walk, head turn, neck, and the film with physics, animals and flying camera accepted ("okay for now") |
| 2026-12-23 | Folder cleaned: only engines, skills, references and four finished films. Test projects are not kept |
| 2026-12-24 | Sound engine for every film. Way A, real CC0 recordings, is the standard ("works better"); way B, only calculated, stays as a choice. Old mixers stay |
| 2026-12-24 | Every film shows licences, credits, sources and restrictions of its sound, and nothing uncleared is exported |
| 2026-12-24 | The project guide describes limits and next upgrades of every engine in detail; keep it up to date with each upgrade |
| 2026-12-24 | Narrator: the free tool Maya 2 Native on the owner's Google Colab, with the owner's own voice ("more or less correct, let's accept it for now"). Paid voices only after a yes |
| 2026-12-24 | Narrator is trained rigorously on uploaded recordings, never recorded live in the page. Delivery to aim for: like the channel Veritasium, in the owner's own voice (never a copy of that person's voice) |
| 2026-12-24 | A sound the library lacks: first free CC0 recordings, then a calculated sound. Every new sound is stored with its licence and reported to the owner |
| 2026-12-25 | Manim gets a cinema engine (`cinema`): layers in real depth, a professional lens, After Effects style, 1 to 2 minutes in one take without a slide change |
| 2026-12-25 | Films with mathematics: no glow and little blur by default, a helper line for every quantity, every symbol of a formula shown in the plot, mathematics and geometry proven on the drawing before rendering, no scene whose sense is not explained. After a correction only changed parts are drawn again; a full HD render comes after the owner has seen a small preview |
| 2026-12-25 | Nothing appears suddenly: everything draws itself in and leaves softly by default, as in 3Blue1Brown films. The camera is slow beside things and fast on the empty way |
| 2026-12-25 | Flat drawings in deep space (`LayerScene`): plots, SVG and equations stand left and right at different depths, the camera always looks along the depth and only slides, with a very small tilt. Example: `examples/manim/cinema_layers.py` |
| 2026-12-25 | Drawings with a human sense for beauty and accuracy: axes with arrow heads, words in the typeface of the formulas, every force an arrow and slimmer than the rope, fixed line widths, parts exactly in their centre |
| 2026-12-25 | **"Update" or "upgrade" means adding features and correcting mistakes, never deleting a feature.** The old vector figures (train, human, gears, spring) stay. The `cinema` engine gets people, vehicles, smoke, fire, water, glass that bends light, full SVG: `examples/manim/cinema_world.py` |
| 2026-12-25 | Manim's 2D mathematics lives inside `engine2d` (no separate engine, no Manim 3D there): people write, point at and watch formulas. Example: `engine2d/template/lesson/` |
| 2026-12-25 | Focus now: **editing**. Engines `edit` and `media`: documentary films and talking heads in After Effects style from footage, B-roll, photos; downloads of videos, music, sounds. Examples: `Style_References/Docuemntary_and_After_effects_Style` |
| 2026-12-25 | Rhythm and complexity like the examples: narrated films are a `world` (`references/world.md`) |
| 2026-12-25 | People turn the short way inside their steps, head first; idle arms hang, pens rise over the hand (`E.natural`) |

## Always ask first
Paid tools. Deleting anything. Merging or removing engines. Publishing. A new direction of the design.

## The computer
Windows, 13th generation i7, 16 GB, no graphics card. MiKTeX, Manim, FFmpeg, Node, Chrome, HyperFrames and Remotion are installed. `python .agents/skills/onuronon-video/scripts/check_onuronon_env.py` tests it. The free drawing model lies in `D:\Onuronon_Models` (about 3.5 minutes a picture).
Not more than two film checks or four render pages at a time: memory runs out.

## Next ideas, not ordered yet
More foreground objects and stronger light and dark in drawn scenes. Lips that move in the flying camera player. Glasses, coats, children. More animals. Bigger default text in the motion graphics engine. First real training of the owner's voice. All of them: `Project_Guide/PROJECT_GUIDE.md`, chapter 11.
