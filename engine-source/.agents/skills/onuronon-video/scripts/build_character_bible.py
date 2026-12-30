#!/usr/bin/env python3
"""
Build the Permanent Onuronon Character Bible (`assets/characters/character_bible.js`).
Packages verified, proportion-audited, vtracer-vectorized SVG character parts
along with their pre-calibrated anatomical anchor metadata (blinkEyes, mouthAnchor,
browAnchors, collarAnchor, shoulder, sameSheetScale, palette) for one-line
`V2D.spawnCharacter(svg, "isaac_newton" | "marie_curie", opts)` in any episode!
"""
from __future__ import annotations

import json
import re
from pathlib import Path

SKILL_DIR = Path(r"c:\Users\paran\Desktop\Sceintific_Video_Edit\.agents\skills\onuronon-video")
SVG_SRC = Path(r"c:\Users\paran\Desktop\Sceintific_Video_Edit\Projects\engine-historical-likeness-test\assets\svg_parts")
OUT_JS = SKILL_DIR / "assets" / "characters" / "character_bible.js"


def load_svg_part(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    mw = re.search(r'width="(\d+)"', raw)
    mh = re.search(r'height="(\d+)"', raw)
    mi = re.search(r"<svg[^>]*>(.*)</svg>", raw, flags=re.DOTALL)
    return {
        "w": int(mw.group(1)) if mw else 500,
        "h": int(mh.group(1)) if mh else 500,
        "innerSvg": mi.group(1).strip() if mi else "",
    }


def main() -> None:
    OUT_JS.parent.mkdir(parents=True, exist_ok=True)
    newton_head = load_svg_part(SVG_SRC / "newton_head.svg")
    newton_torso = load_svg_part(SVG_SRC / "newton_torso.svg")
    marie_head = load_svg_part(SVG_SRC / "marie_head.svg")

    bible = {
        "isaac_newton": {
            "name": "Sir Isaac Newton (1665 Cambridge / Woolsthorpe)",
            "presetId": "isaac_newton",
            "archetype": "realistic_male",
            "canonH": 114,
            "sameSheetScale": 0.342,
            "armOverrides": {
                "upperArmLen": 134,
                "forearmLen": 114,
                "upperArmHalfW": 21.5,
                "forearmHalfW": 16.5,
                "handLen": 88,
            },
            "shoulder": {"x": -66, "y": -120},
            "headAnchor": {"x": 10, "y": -162},
            "headMount": {"anchorX": 0.54, "anchorY": 0.90, "offsetX": 0, "offsetY": 14, "rotDeg": 0},
            "defaultRightPose": "compass_cradle",
            "defaultLeftPose": "book_hold",
            "blinkEyes": [
                {"cx": 0.77, "cy": 0.435, "rx": 0.056, "ry": 0.028, "rot": -5, "lidColor": "#df9f5c"},
            ],
            "mouthAnchor": {
                "cx": 0.84, "cy": 0.655, "w": 0.145, "h": 0.062, "rot": -3,
                "skinTone": "#e4a25e", "lipUpper": "#9c5938", "lipLower": "#c87b4a", "ink": "#1a110d",
            },
            "browAnchors": [
                {"cx": 0.78, "cy": 0.382, "w": 0.19, "color": "#26150b"},
            ],
            "palette": {
                "coatLight": "#4c3f35", "coatMid": "#382e27", "coatDark": "#221b17",
                "cuffLight": "#f0e6d4", "cuffShadow": "#bfb19a",
                "skinLight": "#f2ba78", "skinMid": "#dc9756", "skinShadow": "#a96636",
                "ink": "#16110e",
            },
            "legStyle": {
                "style": "scholar_breeches",
                "pantColor": "#2a221d", "pantDark": "#191411",
                "stockingColor": "#453b34", "bootColor": "#1b1411",
                "buckleColor": "#d9ab5b", "coatColor": "#382e27", "coatDark": "#221b17",
            },
            "parts": {
                "head": newton_head,
                "torso": newton_torso,
            },
        },
        "marie_curie": {
            "name": "Marie Curie (1898 Paris Laboratory)",
            "presetId": "marie_curie",
            "archetype": "realistic_female",
            "canonH": 112,
            "skullHeightFrac": 0.80,
            "shoulder": {"x": -60.5, "y": -170},
            "headAnchor": {"x": 6.7, "y": -217},
            "headMount": {"anchorX": 0.48, "anchorY": 0.90, "offsetX": 0, "offsetY": 16, "rotDeg": -3},
            "defaultRightPose": "flask_grip",
            "defaultLeftPose": "open_explain",
            "blinkEyes": [
                {"cx": 0.56, "cy": 0.585, "rx": 0.068, "ry": 0.036, "rot": -4, "lidColor": "#cf9d7f"},
                {"cx": 0.79, "cy": 0.605, "rx": 0.056, "ry": 0.034, "rot": 4, "lidColor": "#c5ded5"},
            ],
            "mouthAnchor": {
                "cx": 0.625, "cy": 0.872, "w": 0.130, "h": 0.056, "rot": 2,
                "skinTone": "#d9ae94", "lipUpper": "#8c514a", "lipLower": "#bd7b70", "ink": "#1b1314",
            },
            "browAnchors": [
                {"cx": 0.56, "cy": 0.512, "w": 0.21, "color": "#2f1e14"},
                {"cx": 0.81, "cy": 0.545, "w": 0.14, "color": "#2f1e14"},
            ],
            "palette": {
                "coatLight": "#384457", "coatMid": "#222938", "coatDark": "#131722",
                "cuffLight": "#dfe5ec", "cuffShadow": "#9aa8ba",
                "skinLight": "#f1ccb0", "skinMid": "#d9a584", "skinShadow": "#a67154",
                "ink": "#141117",
            },
            "legStyle": {
                "style": "victorian_skirt",
                "coatColor": "#1e2432", "coatDark": "#111520",
                "bootColor": "#141216", "buckleColor": "#c2b69e",
            },
            "parts": {
                "head": marie_head,
            },
        },
    }

    js = (
        "// ============================================================================\n"
        "// Onuronon Permanent Character Bible (Auto-generated by build_character_bible.py)\n"
        "// Verified, proportion-audited historical characters for one-line V2D.spawnCharacter()\n"
        "// ============================================================================\n"
        "window.ONURONON_CHARACTER_BIBLE = " + json.dumps(bible, ensure_ascii=False) + ";\n"
    )
    OUT_JS.write_text(js, encoding="utf-8")
    print(f"[bible] Wrote {OUT_JS} ({OUT_JS.stat().st_size // 1024} KB, {len(bible)} characters)")


if __name__ == "__main__":
    main()
