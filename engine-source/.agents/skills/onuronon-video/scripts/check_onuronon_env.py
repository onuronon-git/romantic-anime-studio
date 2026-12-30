"""Preflight environment checker for the Onuronon scientific video skill."""

import importlib.util
import os
import shutil
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
WORKSPACE = SKILL_DIR.parents[2]


def check_cmd(names):
    for name in names:
        path = shutil.which(name)
        if path:
            return path
    return None


def check_py_pkg(module_name):
    return importlib.util.find_spec(module_name) is not None


def main():
    extra_paths = [
        r"C:\Program Files\nodejs",
        str(Path.home() / r"AppData\Roaming\npm"),
        str(Path.home() / r"AppData\Local\Programs\MiKTeX\miktex\bin\x64"),
    ]
    os.environ["PATH"] = ";".join(extra_paths) + ";" + os.environ.get("PATH", "")

    print("=== Onuronon Video Production Environment Check ===")
    checks = [
        ("Python 3.12+", sys.version.split()[0], True),
        ("FFmpeg", check_cmd(["ffmpeg", "ffmpeg.exe"]), None),
        ("FFprobe", check_cmd(["ffprobe", "ffprobe.exe"]), None),
        ("MiKTeX (latex)", check_cmd(["latex", "latex.exe"]), None),
        ("dvisvgm (Manim LaTeX SVG)", check_cmd(["dvisvgm", "dvisvgm.exe"]), None),
        ("Node.js", check_cmd(["node", "node.exe"]), None),
        ("HyperFrames CLI", check_cmd(["hyperframes.cmd", "hyperframes"]), None),
        ("Remotion CLI", check_cmd(["remotion.cmd", "remotion"]), None),
        ("uv (for MoneyPrinterTurbo)", check_cmd(["uv", "uv.exe"]), None),
    ]

    py_pkgs = [
        ("Manim CE", "manim"),
        ("Whisper", "whisper"),
        ("Demucs", "demucs"),
        ("Edge TTS", "edge_tts"),
        ("Skia (cinematic-film)", "skia"),
        ("NumPy", "numpy"),
        ("SciPy (sound engine)", "scipy"),
        ("Pillow", "PIL"),
        ("ModernGL (cinema engine)", "moderngl"),
        ("mapbox-earcut (cinema engine)", "mapbox_earcut"),
        ("trimesh (3D models in the cinema engine)", "trimesh"),
        ("OpenCV (edit engine)", "cv2"),
        ("onnxruntime (cutting out people)", "onnxruntime"),
        ("sherpa-onnx (spoken words)", "sherpa_onnx"),
        ("pymatting (clean edges of cut-outs)", "pymatting"),
        ("resvg-py (SVG drawings)", "resvg_py"),
        ("svgelements (drawings that draw themselves)", "svgelements"),
        ("yt-dlp (videos from links)", "yt_dlp"),
    ]

    all_ok = True
    for label, val, ok in checks:
        passed = ok if ok is not None else bool(val)
        status = "[OK]" if passed else "[MISSING]"
        if not passed:
            all_ok = False
        print(f"  {status:9} {label:28} {val or 'Not found'}")

    for label, mod in py_pkgs:
        passed = check_py_pkg(mod)
        status = "[OK]" if passed else "[MISSING]"
        if not passed:
            all_ok = False
        print(f"  {status:9} {label:28} {'installed' if passed else 'missing'}")

    ledger = SKILL_DIR / "studio" / "learning" / "lessons.json"
    print("\n=== Self-Learning Memory & Workspace Folders ===")
    print(f"  {'[OK]' if ledger.exists() else '[MISSING]':9} Lessons of all engines       {ledger}")
    for folder in ["Projects", "Export", "Style_References"]:
        p = WORKSPACE / folder
        status = "[OK]" if p.exists() else "[MISSING]"
        print(f"  {status:9} {p}")

    print("\nStatus:", "READY" if all_ok else "SOME TOOLS MISSING")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
