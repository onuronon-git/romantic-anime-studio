#!/usr/bin/env python3
"""
Generate Elena's 12.0s voice track using local Kokoro-82M ONNX (Apache-2.0, af_heart/af_bella)
and run Rhubarb Lip Sync v1.13.0 (MIT) to produce phoneme->viseme timing JSON.
"""

import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path("/home/hatch/workspace/romantic-anime/proof-pathb")
KOKORO_MODEL = ROOT / "tools" / "kokoro" / "kokoro-v1.0.onnx"
KOKORO_VOICES = ROOT / "tools" / "kokoro" / "voices-v1.0.bin"
RHUBARB_BIN = ROOT / "tools" / "Rhubarb-Lip-Sync-1.13.0-Linux" / "rhubarb"
AUDIO_DIR = ROOT / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def trim_silence(samples: np.ndarray, thresh: float = 0.008, pad: int = 1200) -> np.ndarray:
    idx = np.where(np.abs(samples) > thresh)[0]
    if len(idx) == 0:
        return samples
    s0 = max(0, int(idx[0]) - pad)
    s1 = min(len(samples), int(idx[-1]) + pad)
    return samples[s0:s1]


def main():
    print("Loading Kokoro-82M ONNX...")
    kokoro = Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))
    voices = list(kokoro.get_voices())
    # Prefer af_heart or af_bella (warm, expressive female English voice)
    voice = "af_heart" if "af_heart" in voices else ("af_bella" if "af_bella" in voices else voices[0])
    print(f"Using Kokoro voice: {voice} (available count: {len(voices)})")

    # Two-part emotional delivery with natural hesitant pause inside 2.5s..7.5s
    # Includes clear M/B/P bilabials ("maybe"), F/V ("If", "never"), AA ("now"), OO ("don't", "will")
    part1_text = "If I don't say it now..."
    part2_text = "maybe I never will."
    full_transcript = "If I don't say it now... maybe I never will."

    s1, sr = kokoro.create(part1_text, voice=voice, speed=0.82, lang="en-us")
    s2, sr2 = kokoro.create(part2_text, voice=voice, speed=0.80, lang="en-us")
    assert sr == sr2

    s1 = trim_silence(s1.astype(np.float32), pad=int(0.06 * sr))
    s2 = trim_silence(s2.astype(np.float32), pad=int(0.08 * sr))

    # Build 12.0s timeline: speech starts at 2.60s, 0.72s emotional pause between clauses
    total_samples = int(12.0 * sr)
    voice_12s = np.zeros(total_samples, dtype=np.float32)

    t1_start = 2.60
    i1 = int(t1_start * sr)
    voice_12s[i1 : i1 + len(s1)] += s1

    pause_sec = 0.72
    t2_start = t1_start + (len(s1) / sr) + pause_sec
    i2 = int(t2_start * sr)
    voice_12s[i2 : i2 + len(s2)] += s2
    t2_end = t2_start + (len(s2) / sr)

    print(f"Part 1: {t1_start:.2f}s .. {t1_start + len(s1)/sr:.2f}s")
    print(f"Part 2: {t2_start:.2f}s .. {t2_end:.2f}s (total speech window: {t2_end - t1_start:.2f}s)")

    # Normalize voice cleanly to -2 dBFS peak
    peak = float(np.max(np.abs(voice_12s)))
    if peak > 1e-5:
        voice_12s = voice_12s * (0.82 / peak)

    dry_wav = AUDIO_DIR / "elena_voice_12s.wav"
    sf.write(str(dry_wav), voice_12s, sr, subtype="PCM_16")

    # Write dialog transcript file for Rhubarb Lip Sync (boosts phoneme alignment accuracy!)
    dialog_txt = AUDIO_DIR / "elena_dialog.txt"
    dialog_txt.write_text(full_transcript + "\n")

    # Run Rhubarb Lip Sync (MIT) on the exact 12s WAV!
    rhubarb_json = AUDIO_DIR / "elena_lipsync_rhubarb.json"
    cmd = [
        str(RHUBARB_BIN),
        "-f", "json",
        "-d", str(dialog_txt),
        "-o", str(rhubarb_json),
        "--extendedShapes", "GHX",
        str(dry_wav),
    ]
    print("Running Rhubarb Lip Sync:", " ".join(cmd))
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    if res.stderr:
        print(res.stderr.strip())

    data = json.loads(rhubarb_json.read_text())
    cues = data.get("mouthCues", [])
    print(f"Rhubarb generated {len(cues)} mouth cues! First 12:")
    for c in cues[:12]:
        print(f"  {c['start']:6.3f}s - {c['end']:6.3f}s : {c['value']}")

    # Also generate a subtle rainy-station ambience mix (voice + soft filtered rain at -30 dB)
    rng = np.random.default_rng(42)
    white = rng.standard_normal(total_samples).astype(np.float32)
    # Soft pink/rain low-pass + gentle high drizzle
    from scipy.signal import butter, filtfilt
    b_lp, a_lp = butter(2, 1800 / (sr / 2), btype="low")
    rain = filtfilt(b_lp, a_lp, white).astype(np.float32)
    rain = rain / (np.max(np.abs(rain)) + 1e-6) * 0.022
    # Fade in/out ambience smoothly
    fade = int(0.4 * sr)
    rain[:fade] *= np.linspace(0, 1, fade)
    rain[-fade:] *= np.linspace(1, 0, fade)

    mix = np.clip(voice_12s + rain, -0.98, 0.98)
    mix_wav = AUDIO_DIR / "elena_mix_12s.wav"
    sf.write(str(mix_wav), mix, sr, subtype="PCM_16")

    # Save metadata
    meta = {
        "tts_engine": "kokoro-onnx (Kokoro-82M, Apache-2.0)",
        "voice": voice,
        "transcript": full_transcript,
        "sample_rate": sr,
        "duration_s": 12.0,
        "speech_start_s": t1_start,
        "clause1_end_s": round(t1_start + len(s1) / sr, 3),
        "clause2_start_s": round(t2_start, 3),
        "speech_end_s": round(t2_end, 3),
        "rhubarb_version": "1.13.0",
        "mouth_cue_count": len(cues),
    }
    (AUDIO_DIR / "voice_metadata.json").write_text(json.dumps(meta, indent=2))
    print("Saved elena_voice_12s.wav, elena_mix_12s.wav, elena_lipsync_rhubarb.json")


if __name__ == "__main__":
    main()
