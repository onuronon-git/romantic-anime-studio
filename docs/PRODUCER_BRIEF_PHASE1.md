# PRODUCER BRIEF — PHASE 1: Romantic Anime Series Studio
From: Muse, cinema producer/director, for Paran (owner). Builder: Antigravity (Neon-Medium only).

## 0. Read first, hierarchy
FIRST read fully: `../bundle/conversation_and_handoff.md`; view `../bundle/visual_reference_board_recreated.png` (visual direction only, recreated reference — do not copy it or any existing anime/IP). Then read copied engine materials in `engine-source/` (AGENTS.md, .agents/skills/onuronon-video/SKILL.md, engine2d docs/template).
Hierarchy: Paran's orders > this producer brief (gates, quality, Neon-Medium, no paid APIs/subscriptions ever, stop at token limit and report) > bundle instructions > your own choices. Bundle items marked proposed/not-confirmed (Adrian/Elena names, 5 locations, "The Last Train", English-first/Bengali-later) are WORKING DEFAULTS: build on them, flag every deviation in your report. Original IP only; never copy existing anime characters, designs, music, or dialogue.

## 1. Series identity
Original 2D anime-inspired romantic drama + modern relationship drama. Teens/adults. Realistic proportions (1:7.5 head-to-body), expressive eyes, detailed layered backgrounds, subtle acting, cinematic light. Episodes 6–10 min eventually; Shorts 20–50s. English first. Emotional hook in first 15s; silence and expression over exposition; both leads have goals outside romance; no artificial-stupidity misunderstandings; not every episode happy.

## 2. Character bibles (fixed specs — source of truth, never redefined by a prompt)
ADRIAN_001, 22, 180cm, slim athletic, dark-brown slightly messy hair, deep-brown eyes, defined jaw/soft features; navy jacket, white shirt, charcoal trousers; introverted, thoughtful, reserved; voice warm medium-low.
ELENA_001, 21, 165cm, slim, long chestnut-brown hair, hazel eyes, soft oval face, expressive eyes; cream cardigan, white blouse, blue jeans; warm, confident, perceptive; voice soft clear.
Each character: identity YAML (registry), turnaround front/3-4 L/3-4 R/profile L/profile R/back, expression sheet (neutral, smile, laugh, shy, sad, crying, surprised, angry-controlled, in-love, worried), viseme sheet (closed M/B/P, AA, EE, OO, F/V, L, rest), pose sheet (stand, walk, sit, gesture), wardrobe sheet. SAME face/hair/outfit/proportions in every view — consistency is the product. Hero-face quality bar: illustrated, portrait-grade detail; NO generic procedural faces claimed as final; bodies must match heads in proportion, palette, line, detail. Hands anatomically correct, correct chirality.

## 3. Voice identity (free/local only)
NO paid API keys, no cloud TTS. Local Piper (already used on this machine; check ~/workspace/ramanujan-1729) or other free local TTS; licence-check every voice model, record licence in docs. Fixed voice IDs ADRIAN_VOICE_01 / ELENA_VOICE_01, saved settings, reference sample lines with emotional directions (normal, softer/in-love, firm, quiet heartbreak, hesitant confession) achieved by pacing/pauses, not voice change. Dialogue per character per line as separate files; viseme timing from audio for lip sync.

## 4. Environment bibles (5 locations)
University campus, coffee shop, Adrian's apartment, Elena's apartment, train station. Each: YAML (layout map, palette, lighting variants morning/afternoon/evening/rainy, camera positions establishing/medium/close-up), layered art (background/midground/foreground/lighting/atmosphere) for parallax, spatial continuity rules (screen direction, seating sides never flip without camera move).

## 5. Cinematic grammar
Establishing/medium/close-up/over-shoulder/silhouette; slow push-ins; foreground framing; motivated transitions; never static talking heads — blink, breath, gaze, gesture, hair, environment motion in every shot.

## 6. Story bible + Episode 1
"The Last Train — Ep1: The Girl Who Never Said Goodbye" per bundle: rainy station hook ("hardest part… never got the chance"), campus notebook meet, café chemistry, montage, station promise "don't hate me", one-year-later letter cliffhanger. Deliver FULL Ep1 script draft (6–10 min, scene/shot/dialogue/emotion/camera), improving dialogue, keeping structure; Ep2 must answer meaningfully — note season arc beats.

## 7. Engine/skill architecture — build ON copied engine, do not discard
Audit copied engine first. Then build: (1) character registry, (2) pose/expression/viseme library, (3) data-driven scene manager (JSON scene config: location, characters, pose, expression, camera), (4) audio timeline + lip sync, (5) continuity checker (outfit/asset/position validation). Reuse engine2d rig/sheet/character tools where they fit; extend, don't rewrite blindly.
Repo structure: engine-source/ (copied, reference), .agents/skills/romantic-anime/ (SKILL.md + docs), universe/{characters,locations,voices,style_guide}, episodes/episode_001/{script,storyboard,scenes,audio,assets}, templates/, production_docs/.

## 8. PHASE-1 DELIVERABLES (proof gates — character proof BEFORE episode production)
(a) ENGINE_AUDIT.md: what exists/reusable/gaps in copied engine.
(b) Skill: .agents/skills/romantic-anime/SKILL.md + docs (character, environment, voice, scene, QA).
(c) Character proof images: Adrian + Elena turnaround sheet + expression sheet (rendered PNG/JPG, inspectable).
(d) Environment proof: rainy train station, layered, one cinematic frame + layer breakdown.
(e) Pilot scene proof 30–45s, 1920x1080: station hook (rain, Adrian alone, Elena arrival/promise beat), voiced if voice ready else silent + note; subtle acting, camera push-in.
(f) Voice samples both leads (wav/mp3) + licence notes.
(g) Ep1 full script draft (markdown).
## 9. ORIGINALITY — copyright safety (Paran's standing rule)
NO character may match any existing character online. Adrian/Elena and all future characters: original face structure, hair silhouette/style/colour combination, eye design, outfit, accessories, colour palette. No tracing, no "in the style of [specific anime/character]", no recognisable likeness to existing anime/manga/game/film characters or real people. References (bundle board, GitHub finds in ../REFERENCES.md) are for TECHNIQUE/COMPOSITION only, never character design copying; study REFERENCES.md top picks for rigging/lip-sync/parallax technique, licence-checked, reference-only items never copied.
Pre-approval checklist per character (document in character bible with design decisions/provenance, so originality is provable later): ☐ face shape/features invented, not traced ☐ hair silhouette+colour combo distinct ☐ eye design distinct ☐ outfit/accessories invented ☐ palette distinct ☐ no single reference image copied ☐ resemblance self-check: "could a viewer name an existing character?" must be NO. Flag any risky feature combination in your report instead of shipping it.

Report: files, deviations, defects you know, quota status. Placeholder art must be labelled placeholder — never claim professional/final. If token limit hits: stop immediately, report exactly what is done/undone.
