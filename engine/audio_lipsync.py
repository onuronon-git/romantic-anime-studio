#!/usr/bin/env python3
"""
Local Piper TTS generator + Rhubarb-compatible viseme cue builder.
Zero paid APIs. Invokes local Piper CLI externally (GPL-3.0 code never embedded).
"""
import argparse
import json
import math
import subprocess
import sys
import wave
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene_manager import REPO_ROOT, load_scene, load_voice_bible


def synthesize_piper_line(
    voice_bible: dict,
    text: str,
    emotion: str,
    out_wav: Path,
    out_mp3: Path | None = None,
) -> dict:
    tts = voice_bible["tts_engine"]
    if tts.get("commercial_status") != "CLEARED":
        raise RuntimeError(f"Voice {voice_bible['voice_id']} is NOT licence-cleared!")

    presets = voice_bible.get("emotion_presets", {})
    preset = presets.get(emotion, presets.get("normal", {}))
    defaults = voice_bible.get("default_inference", {})

    length_scale = str(preset.get("length_scale", defaults.get("length_scale", 1.0)))
    noise_scale = str(preset.get("noise_scale", defaults.get("noise_scale", 0.55)))
    noise_w = str(defaults.get("noise_w", 0.333))
    sentence_silence = str(preset.get("sentence_silence", defaults.get("sentence_silence", 0.30)))
    gain_db = float(preset.get("gain_db", 0.0))

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_wav = out_wav.with_suffix(".raw.wav")

    cmd = [
        tts["binary"],
        "--model", tts["model_path"],
        "--config", tts["config_path"],
        "--output_file", str(raw_wav),
        "--length_scale", length_scale,
        "--noise_scale", noise_scale,
        "--noise_w", noise_w,
        "--sentence_silence", sentence_silence,
    ]
    subprocess.run(cmd, input=text.encode("utf-8"), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Normalize & shape warmth gently via ffmpeg (44.1kHz stereo/mono clean WAV)
    afilter = f"volume={gain_db}dB,highpass=f=75,lowpass=f=9500"
    if emotion in ("softer_in_love", "quiet_heartbreak", "hesitant_confession"):
        afilter += ",lowpass=f=7200"

    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(raw_wav), "-af", afilter, "-ar", "44100", "-ac", "1", str(out_wav)],
        check=True,
    )
    raw_wav.unlink(missing_ok=True)

    if out_mp3 is not None:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(out_wav), "-b:a", "192k", str(out_mp3)],
            check=True,
        )

    visemes = extract_visemes_from_wav(out_wav, text)
    vis_path = out_wav.with_suffix(".visemes.json")
    with open(vis_path, "w", encoding="utf-8") as f:
        json.dump(visemes, f, indent=2)
    return visemes


def extract_visemes_from_wav(wav_path: Path, text: str = "") -> dict:
    """
    Deterministic Python acoustic-envelope + spectral-centroid viseme extractor.
    Outputs the exact Rhubarb-compatible schema used by engine2d/tools/lipsync.mjs:
    { duration, cues: [{ start, value, anime_viseme }], envRate, env }
    Mapping: X=REST, A=MBP, B/C=EE, D=AA, E/F=OO, G=FV, H=L
    """
    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        nframes = wf.getnframes()
        raw = wf.readframes(nframes)
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0

    duration = len(samples) / float(sr)
    env_rate = 50  # 20ms hops, matching engine2d/tools/lipsync.mjs
    hop = max(1, int(sr / env_rate))
    env = []
    centroids = []
    for i in range(0, len(samples) - hop + 1, hop):
        chunk = samples[i : i + hop]
        rms = float(np.sqrt(np.mean(chunk * chunk) + 1e-12))
        env.append(rms)
        spec = np.abs(np.fft.rfft(chunk * np.hanning(len(chunk))))
        freqs = np.fft.rfftfreq(len(chunk), d=1.0 / sr)
        centroid = float(np.sum(freqs * spec) / (np.sum(spec) + 1e-9))
        centroids.append(centroid)

    max_e = max(env) if env else 1.0
    norm_env = [round(e / (max_e + 1e-9), 3) for e in env]

    # Map every 60ms window (3 hops) into Rhubarb + anime viseme cues
    rhubarb_to_anime = {
        "X": "REST", "A": "MBP", "B": "EE", "C": "EE",
        "D": "AA", "E": "OO", "F": "OO", "G": "FV", "H": "L",
    }
    cues = []
    last_val = None
    step = 3
    for idx in range(0, len(norm_env), step):
        t = round(idx / float(env_rate), 3)
        e = float(np.mean(norm_env[idx : idx + step]))
        c = float(np.mean(centroids[idx : idx + step]))
        if e < 0.08:
            val = "X"
        elif e < 0.16:
            val = "A" if c < 1500 else "G"
        elif e > 0.52 and c < 1800:
            val = "D"  # wide AA
        elif c < 1150:
            val = "F"  # rounded OO
        elif c > 2600:
            val = "B"  # crisp EE / sibilant
        elif e > 0.30:
            val = "C"
        else:
            val = "H"
        if val != last_val:
            cues.append({"start": t, "value": val, "anime_viseme": rhubarb_to_anime[val]})
            last_val = val

    if not cues or cues[-1]["value"] != "X":
        cues.append({"start": round(duration, 3), "value": "X", "anime_viseme": "REST"})

    return {
        "duration": round(duration, 3),
        "text": text,
        "cues": cues,
        "envRate": env_rate,
        "env": norm_env,
    }


def generate_voice_samples(repo_root: Path = REPO_ROOT):
    samples_dir = repo_root / "universe" / "voices" / "samples"
    samples_dir.mkdir(parents=True, exist_ok=True)

    sample_script = {
        "ADRIAN_VOICE_01": [
            ("normal", "I always take the six-fifteen train. It's quieter near the back."),
            ("softer_in_love", "Only when the question comes from someone interesting."),
            ("firm", "Don't walk away without telling me the truth, Elena."),
            ("quiet_heartbreak", "People always say that the hardest part of losing someone is saying goodbye. But what if you never got the chance?"),
            ("hesitant_confession", "I kept thinking... if I stayed a little longer, maybe you wouldn't have to leave."),
        ],
        "ELENA_VOICE_01": [
            ("normal", "Excuse me! I think you dropped this notebook."),
            ("softer_in_love", "Do you always think this much before answering a simple question?"),
            ("firm", "You don't get to blame yourself for something you couldn't see coming."),
            ("quiet_heartbreak", "If one day I'm not here... please, don't hate me."),
            ("hesitant_confession", "Adrian... promise me something before the doors open."),
        ],
    }

    for voice_id, lines in sample_script.items():
        vb = load_voice_bible(voice_id, repo_root)
        for emotion, text in lines:
            wav_p = samples_dir / f"{voice_id.lower()}_{emotion}.wav"
            mp3_p = samples_dir / f"{voice_id.lower()}_{emotion}.mp3"
            info = synthesize_piper_line(vb, text, emotion, wav_p, mp3_p)
            print(f"[VOICE SAMPLE] {wav_p.name} ({info['duration']}s, {len(info['cues'])} visemes)")


def generate_scene_dialogue(scene_path: Path, repo_root: Path = REPO_ROOT):
    scene = load_scene(scene_path)
    audio_dir = scene_path.parent.parent / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    for shot in scene.get("shots", []):
        sid = shot["shot_id"]
        for line in shot.get("dialogue", []):
            vb = load_voice_bible(line["voice_id"], repo_root)
            fname = f"{sid}_{line['line_id']}_{line['character_id'].lower()}.wav"
            wav_p = audio_dir / fname
            info = synthesize_piper_line(vb, line["text"], line.get("emotion", "normal"), wav_p)
            print(f"[SCENE DIALOGUE] {fname} ({info['duration']}s, {len(info['cues'])} visemes)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", action="store_true", help="Generate voice bible sample lines for both leads")
    ap.add_argument("--scene", type=str, help="Generate per-line dialogue WAVs & viseme JSONs for a scene")
    args = ap.parse_args()
    if args.samples:
        generate_voice_samples()
    if args.scene:
        generate_scene_dialogue(Path(args.scene))
    if not args.samples and not args.scene:
        ap.print_help()
