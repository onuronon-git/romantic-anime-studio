r"""Scaffold a ready-to-render Onuronon 2D Cinema HyperFrames project in either
Lightweight Mode (`lite` = Engine v2.1) or Heavy Natural Mode (`natural` = Engine v3.0).

Usage:
  # Lightweight mode (fast render — portraits, dialogue, boards, explainers):
  python .agents/skills/onuronon-video/scripts/build_rig_scaffold.py ^
    --project "c:\Users\paran\Desktop\Sceintific_Video_Edit\Projects\my-episode\scene01_lite" ^
    --tier lite --duration 8.0 --aspect 16:9

  # Heavy Natural Cinema mode (v3.0 — wind trees, grass, water waves, flocks, fireflies, lightning, 2D organic mesh skinning):
  python .agents/skills/onuronon-video/scripts/build_rig_scaffold.py ^
    --project "c:\Users\paran\Desktop\Sceintific_Video_Edit\Projects\my-episode\scene02_natural" ^
    --tier natural --duration 8.0 --aspect 16:9
"""

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = SKILL_DIR / "assets"

TEMPLATE_LITE_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=__WIDTH__, height=__HEIGHT__" />
    <link rel="stylesheet" href="./onuronon_cinema2d.css" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <script src="./onuronon_cinema2d.js"></script>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="__DURATION__" data-width="__WIDTH__" data-height="__HEIGHT__" data-engine-tier="lite">
      <section id="shot1" class="c2d-viewport __VCLASS__">
        <div class="c2d-camera-rig">
          <div class="c2d-plane" data-z="-260" style="background:radial-gradient(circle at 50% 45%, #122842 0%, #070b12 80%);"></div>
          <div class="c2d-aerial-haze"></div>
          <div class="c2d-plane c2d-plane-exact" data-z="0" id="focal-layer">
            <!-- LIGHTWEIGHT MODE (v2.1): Place hierarchical .c2d-bone painted cutouts & SVG micro-rigs here -->
          </div>
          <div class="c2d-plane" data-z="240" id="fg-occluder"></div>
        </div>
        <canvas id="grain-canvas" class="c2d-film-grain"></canvas>
        <div class="c2d-vignette-48"></div>
      </section>
    </div>
    <script>
      const C2D = window.OnurononCinema2D;
      C2D.injectStudioFilterBank(document.body);
      const tl = gsap.timeline({ paused: true });
      const stage = C2D.createCinemaStage("#shot1", { lens: "35mm", focusZ: 0, fStop: 1.8, handheld: 0.55 });
      stage.defineCameras({
        wide:   { preset: "WIDE_ESTABLISHING", focusZ: 0 },
        medium: { preset: "MEDIUM_CLOSE", focusZ: 0 },
        ecu:    { preset: "CLOSE_UP", focusZ: 0 },
      });
      const grainEl = document.getElementById("grain-canvas");

      C2D.populateDepthParticles(document.querySelector("#shot1"), tl, 0, __DURATION__, { type: "dust", count: 28, seed: 42 });

      // Linear wall-clock `t` + smooth cinematic camera coverage
      tl.to(stage.state, {
        t: __DURATION__,
        duration: __DURATION__,
        ease: "none",
        onUpdate: () => {
          stage.render();
          C2D.updateMicroShaders(stage.state.t);
          C2D.renderFilmGrain(grainEl, stage.state.t, 18);
        },
      }, 0);
      stage.cutTo(tl, "wide", 0);
      stage.moveTo(tl, "medium", 0, __DURATION__, "power1.inOut");

      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""

TEMPLATE_NATURAL_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=__WIDTH__, height=__HEIGHT__" />
    <link rel="stylesheet" href="./onuronon_cinema2d.css" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <script src="./onuronon_cinema2d.js"></script>
    <script src="./onuronon_nature_fx.js"></script>
    <script src="./onuronon_mesh_rig.js"></script>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="__DURATION__" data-width="__WIDTH__" data-height="__HEIGHT__" data-engine-tier="natural">
      <section id="shot1" class="c2d-viewport __VCLASS__">
        <div class="c2d-camera-rig">
          <!-- Z = -280: Sky, drifting clouds, distant flock & dynamic water canvas (36% overscan eliminates CSS 3D border shrink!) -->
          <div class="c2d-plane" data-z="-280" style="inset:-18%;width:136%;height:136%;">
            <canvas id="nature-bg" width="__WIDTH__" height="__HEIGHT__" style="width:100%;height:100%;display:block;"></canvas>
          </div>
          <div class="c2d-aerial-haze"></div>
          <!-- Z = 0: Focal plane — organic 2D mesh-skinned elements + wind trees + character rig -->
          <div class="c2d-plane c2d-plane-exact" data-z="0" id="focal-layer">
            <canvas id="mesh-focal" width="__WIDTH__" height="__HEIGHT__" style="width:100%;height:100%;display:block;position:absolute;inset:0;"></canvas>
            <!-- Add anatomical .c2d-bone character cutouts on top of or behind #mesh-focal -->
          </div>
          <!-- Z = +220: Foreground bokeh foliage, rain splashes & glowing fireflies -->
          <div class="c2d-plane c2d-plane-exact" data-z="220">
            <canvas id="nature-fg" width="__WIDTH__" height="__HEIGHT__" style="width:100%;height:100%;display:block;"></canvas>
          </div>
        </div>
        <canvas id="grain-canvas" class="c2d-film-grain"></canvas>
        <div class="c2d-vignette-48"></div>
      </section>
    </div>
    <script>
      const C2D = window.OnurononCinema2D;
      const NAT = C2D.Nature;
      const MESH = C2D.Mesh;
      C2D.injectStudioFilterBank(document.body);

      const W = __WIDTH__, H = __HEIGHT__;
      const bgCtx = document.getElementById("nature-bg").getContext("2d");
      const focalCtx = document.getElementById("mesh-focal").getContext("2d");
      const fgCtx = document.getElementById("nature-fg").getContext("2d");
      const grainEl = document.getElementById("grain-canvas");
      const cloakTex = MESH.createProceduralClothCanvas(320, 140);

      const tl = gsap.timeline({ paused: true });
      const stage = C2D.createCinemaStage("#shot1", { lens: "50mm", focusZ: 0, fStop: 1.5, handheld: 0.7 });

      function renderNaturalFrame(t) {
        const horizonY = Math.round(H * 0.62);
        const flash = NAT.getLightningFlash(t, [2.2]);

        bgCtx.clearRect(0, 0, W, H);
        NAT.drawSkyBackdrop(bgCtx, W, H, t, { presetA: "night", presetB: "storm", blend: 0.45, horizonY, lightningFlash: flash, celestial: { x: W * 0.74, y: H * 0.22, radius: 40 } });
        NAT.drawCloudBank(bgCtx, W, H, t, { count: 7, speed: 18, lightningFlash: flash });
        NAT.drawLightningBolt(bgCtx, W * 0.32, 0, W * 0.36, horizonY, t, { strikeTimes: [2.2] });
        NAT.drawFlock(bgCtx, W, H, t, { count: 14, bandY: H * 0.26 });
        NAT.drawWaterSurface(bgCtx, W, H, horizonY, t, { glintX: W * 0.74, lightningFlash: flash });

        focalCtx.clearRect(0, 0, W, H);
        NAT.drawWindTree(focalCtx, W * 0.14, H * 0.96, t, { trunkLen: 165, trunkWidth: 22, depth: 5, seed: 101 });
        const ribbon = MESH.evaluateWindRibbon(W * 0.50, H * 0.54, 240, 14, t, { windDir: -1, startHalfWidth: 22, endHalfWidth: 64 });
        MESH.drawSpineMesh(focalCtx, cloakTex, ribbon, { axis: "x" });
        NAT.drawGrassField(focalCtx, 0, W, H * 0.99, t, { count: 140, minHeight: 34, maxHeight: 84 });

        fgCtx.clearRect(0, 0, W, H);
        NAT.drawFireflies(fgCtx, W, H, t, { count: 24, minY: H * 0.48, maxY: H * 0.94 });
        NAT.drawRainSheet(fgCtx, W, H, t, { count: 130, splashY: horizonY + 40, alpha: 0.28 });

        stage.render();
        C2D.updateMicroShaders(t);
        C2D.renderFilmGrain(grainEl, t, 18);
      }

      tl.to(stage.state, {
        t: __DURATION__,
        duration: __DURATION__,
        ease: "none",
        onUpdate: () => renderNaturalFrame(stage.state.t),
      }, 0);
      tl.to(stage.state, {
        camZ: 75,
        duration: __DURATION__,
        ease: "power1.inOut",
      }, 0);

      window.__timelines["main"] = tl;
      tl.seek(0);
      renderNaturalFrame(0);
    </script>
  </body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="Scaffold an Onuronon 2D Cinema HyperFrames project (lite v2.1 or natural v3.0).")
    ap.add_argument("--project", required=True, help="Target HyperFrames project directory")
    ap.add_argument("--tier", choices=["lite", "natural", "mograph"], default="lite",
                    help="Engine tier: 'lite' (v2.1 fast cutout), 'natural' (v3.0 heavy nature + mesh), or 'mograph' (AE motion graphics + UI/UX)")
    ap.add_argument("--with-mograph", action="store_true",
                    help="Also include onuronon_mograph.css/.js in a lite or natural project for hybrid multilayer editing")
    ap.add_argument("--duration", type=float, default=10.0, help="Composition duration in seconds")
    ap.add_argument("--aspect", choices=["16:9", "9:16"], default="16:9")
    args = ap.parse_args()

    proj = Path(args.project)
    env = os.environ.copy()
    env["PATH"] = r"C:\Program Files\nodejs;" + str(Path.home() / r"AppData\Roaming\npm") + ";" + env.get("PATH", "")

    if not (proj / "hyperframes.json").exists():
        subprocess.run(["hyperframes.cmd", "init", str(proj), "--non-interactive", "--skip-skills"], env=env, check=True)

    (proj / "assets").mkdir(parents=True, exist_ok=True)
    copy_files = ["onuronon_cinema2d.css", "onuronon_cinema2d.js", "onuronon_cinema2d_remotion.mjs"]
    if args.tier == "natural":
        copy_files.extend(["onuronon_nature_fx.js", "onuronon_mesh_rig.js"])
    if args.tier == "mograph" or args.with_mograph:
        copy_files.extend(["onuronon_mograph.css", "onuronon_mograph.js", "onuronon_mograph_remotion.mjs"])

    for fname in copy_files:
        src = ASSETS_DIR / fname
        if src.exists():
            shutil.copy2(src, proj / fname)

    w, h = (1920, 1080) if args.aspect == "16:9" else (1080, 1920)
    vclass = "" if args.aspect == "16:9" else "c2d-viewport-vertical"
    tpl = TEMPLATE_NATURAL_HTML if args.tier == "natural" else TEMPLATE_LITE_HTML
    html = (
        tpl
        .replace("__WIDTH__", str(w))
        .replace("__HEIGHT__", str(h))
        .replace("__DURATION__", str(args.duration))
        .replace("__VCLASS__", vclass)
    )
    if args.tier == "mograph" or args.with_mograph:
        html = html.replace(
            '<script src="./onuronon_cinema2d.js"></script>',
            '<link rel="stylesheet" href="./onuronon_mograph.css" />\n    <script src="./onuronon_cinema2d.js"></script>\n    <script src="./onuronon_mograph.js"></script>',
        )
    (proj / "index.html").write_text(html, encoding="utf-8")
    (proj / "engine_tier.json").write_text(
        json.dumps({"tier": args.tier, "with_mograph": bool(args.with_mograph or args.tier == "mograph"), "width": w, "height": h, "duration": args.duration}, indent=2),
        encoding="utf-8",
    )
    labels = {
        "lite": "Lightweight Cinema v2.1",
        "natural": "Heavy Natural Cinema v3.0",
        "mograph": "After-Effects Motion Graphics & UI/UX v1.0",
    }
    print(f"[OK] Scaffolded Onuronon 2D [{labels[args.tier]}] project at: {proj}")


if __name__ == "__main__":
    main()
