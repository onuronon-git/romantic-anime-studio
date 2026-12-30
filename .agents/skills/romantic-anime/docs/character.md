# Character Bible & Consistency Specification

## 1. Visual Standard
- **Proportions:** Realistic anime-drama 1:7.5 head-to-body ratio. Never chibi or exaggerated cartoon ratios.
- **Consistency Rule:** Face structure, eye shape/colour, hair silhouette, outfit details, and palette MUST remain locked across all turnaround angles, expressions, poses, and shots.
- **Body-to-Head Match:** Limbs, neck, hands, and clothing must match the head's ink weight, cel-shading tone count, and colour temperature.
- **Hand Anatomy:** Five fingers per hand with illustrated proportions (natural length ratios: middle longest, index/ring balanced, pinky shorter, thumb integrated with thenar pad), organic taper, PIP/DIP/MCP knuckle creases, subtle nails, verified left/right chirality, and contact shadow/fabric deformation when touching cloth or props. Reusable transparent hand-pose library parts (`pinch_chest`, `relaxed`, `holding`, `reaching`) must pass 200% close-up QA on neutral and in-scene backgrounds.
- **Signature Accessories (Elena Locked Design):** Elena wears a **slim rounded matte-gold barrette** (capsule/oval shape, fully rounded ends, NO points/horns/crescent) above/behind her right ear following head curvature and hair flow, layered over the main hair mass with a few hair strands overlapping its lower edge, soft highlight, contact shadow, and subtle thickness/clasp hint.
- **Placeholder Policy:** Any procedural or rough stand-in art MUST be explicitly labelled `PLACEHOLDER` in filename, metadata, and reports.

## 2. Required Character Assets
Every principal character folder (`universe/characters/<name>/`) must contain:
1. `character.yaml` — Canonical identity, proportions, palette hex codes, default wardrobe, voice ID, and originality provenance checklist.
2. **Turnaround sheet:** Front, 3/4 Left, 3/4 Right, Profile Left, Profile Right, Back — identical height and scale on neutral light-grey background (`#EAECEF`).
3. **Expression sheet (10 required expressions):** `neutral`, `smile`, `laugh`, `shy`, `sad`, `crying`, `surprised`, `angry-controlled`, `in-love`, `worried`.
4. **Viseme sheet (7 required shapes, Rhubarb-mapped):**
   - `REST` (Rhubarb `X`) — relaxed closed lips
   - `MBP` (Rhubarb `A`) — pressed closed lips (M, B, P)
   - `AA` (Rhubarb `D`) — wide open vowel (AA, AH)
   - `EE` (Rhubarb `B`, `C`) — stretched horizontal smile-open (EE, IH, S, T)
   - `OO` (Rhubarb `E`, `F`) — rounded pursed lips (OO, OH, W)
   - `FV` (Rhubarb `G`) — upper teeth lightly on lower lip (F, V)
   - `L` (Rhubarb `H`) — narrow open with tongue tip behind upper teeth (L, TH, R)
5. **Pose & Wardrobe specs:** `stand`, `walk`, `sit`, `gesture` + default and weather/season outfits.

## 3. Originality & Copyright Provenance Checklist (Mandatory)
Every `character.yaml` must document and pass ALL 7 items before approval:
- [ ] Face shape and facial features invented from scratch, not traced.
- [ ] Hair silhouette + colour combination is distinct.
- [ ] Eye design (iris gradient, highlight placement, lash/lid shape) is distinct.
- [ ] Outfit and signature accessories are invented (no copied uniforms or iconic anime props).
- [ ] Colour palette is distinct and documented in hex.
- [ ] No single reference image was copied (including `visual_reference_board_recreated.png`).
- [ ] **Resemblance self-check:** "Could a viewer immediately name an existing anime/manga/game/film character or real person?" → Answer MUST be **NO**.
