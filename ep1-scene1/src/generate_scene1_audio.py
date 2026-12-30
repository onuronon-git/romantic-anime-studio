#!/usr/bin/env python3
"""
Generate the complete 55.0s Scene 1 Cold Open audio track (48kHz / 24kHz) + Rhubarb lipsync JSONs:
- Adrian VO & on-camera dialogue: Kokoro-82M (Apache-2.0, blend 0.70*am_michael + 0.30*am_adam)
- Elena memory-flash dialogue: Kokoro-82M (Apache-2.0, locked blend 0.68*af_heart + 0.32*af_bella, subtle warm memory reverb)
- Rhubarb Lip Sync v1.13.0 (MIT) for all on-camera dialogue (Shot 1.3 Adrian + Shot 1.4 Elena)
- Procedural rain on station canopy + distant rail rumble + distant commuter horn + pneumatic train door hiss (100% original DSP synthesis)
- Original solo piano motif (100% original additive/Karplus-like warm felt piano synthesis, zero copyrighted samples)
"""

import json
import math
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from scipy.signal import butter, filtfilt

ROOT = Path("/home/hatch/workspace/romantic-anime/ep1-scene1")
TOOLS_ROOT = Path("/home/hatch/workspace/romantic-anime/proof-pathb/tools")
KOKORO_MODEL = TOOLS_ROOT / "kokoro" / "kokoro-v1.0.onnx"
KOKORO_VOICES = TOOLS_ROOT / "kokoro" / "voices-v1.0.bin"
RHUBARB_BIN = TOOLS_ROOT / "Rhubarb-Lip-Sync-1.13.0-Linux" / "rhubarb"
AUDIO_DIR = ROOT / "audio" / "scene1"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

DURATION = 55.0


def trim_silence(samples: np.ndarray, thresh: float = 0.008, pad: int = 1000) -> np.ndarray:
    idx = np.where(np.abs(samples) > thresh)[0]
    if len(idx) == 0:
        return samples
    return samples[max(0, int(idx[0]) - pad):min(len(samples), int(idx[-1]) + pad)]


def eq_soft(samples: np.ndarray, sr: int, cutoff: float = 6500.0, mix_wet: float = 0.6) -> np.ndarray:
    b, a = butter(2, cutoff / (sr / 2.0), btype="low")
    soft = filtfilt(b, a, samples).astype(np.float32)
    out = mix_wet * soft + (1.0 - mix_wet) * samples
    fade = min(int(0.025 * sr), len(out) // 4)
    if fade > 0:
        out[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
        out[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)
    peak = float(np.max(np.abs(out)))
    if peak > 1e-5:
        out = out * (0.76 / peak)
    return out


def add_memory_echo(samples: np.ndarray, sr: int) -> np.ndarray:
    """Gentle warm nostalgic memory reverb/echo (short multi-tap delay)."""
    pad = int(0.8 * sr)
    out = np.zeros(len(samples) + pad, dtype=np.float32)
    out[:len(samples)] += samples
    for delay_s, gain in [(0.11, 0.22), (0.24, 0.14), (0.41, 0.08)]:
        d = int(delay_s * sr)
        out[d:d + len(samples)] += samples * gain
    b, a = butter(2, 4200.0 / (sr / 2.0), btype="low")
    wet = filtfilt(b, a, out).astype(np.float32)
    return 0.55 * out + 0.45 * wet


def run_rhubarb(wav_path: Path, transcript: str, out_json: Path):
    txt = out_json.with_suffix(".txt")
    txt.write_text(transcript + "\n")
    subprocess.run([
        str(RHUBARB_BIN), "-f", "json", "-d", str(txt), "-o", str(out_json),
        "--extendedShapes", "GHX", str(wav_path),
    ], capture_output=True, text=True, check=True)
    return len(json.loads(out_json.read_text()).get("mouthCues", []))


def synth_felt_piano_note(freq: float, dur_s: float, sr: int, vel: float = 0.7) -> np.ndarray:
    """Warm, intimate original felt-piano note (harmonic series + soft hammer transient + exponential decay)."""
    n = int(dur_s * sr)
    t = np.arange(n, dtype=np.float32) / sr
    # Inharmonicity-tinted warm piano partials (soft felt attenuates upper harmonics)
    sig = np.zeros(n, dtype=np.float32)
    harmonics = [(1, 1.00, 0.85), (2, 0.46, 1.25), (3, 0.18, 1.80), (4, 0.07, 2.50), (5, 0.025, 3.30)]
    for h_num, amp, decay in harmonics:
        f_h = freq * h_num * (1.0 + 0.00025 * h_num * h_num)
        env = np.exp(-decay * t) * (1.0 - np.exp(-95.0 * t))
        sig += amp * env * np.sin(2.0 * math.pi * f_h * t)
    # Soft felt hammer thump (5ms filtered)
    attack = np.exp(-45.0 * t) * np.sin(2.0 * math.pi * (freq * 0.5) * t) * 0.12
    sig = (sig + attack) * vel
    fade = min(int(0.08 * sr), n // 4)
    sig[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return sig


def place(buf: np.ndarray, clip: np.ndarray, start_s: float, sr: int, gain: float = 1.0):
    i0 = int(start_s * sr)
    i1 = min(len(buf), i0 + len(clip))
    if i1 > i0:
        buf[i0:i1] += clip[:i1 - i0] * gain


def main():
    kokoro = Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))
    v_adrian = 0.70 * kokoro.get_voice_style("am_michael") + 0.30 * kokoro.get_voice_style("am_adam")
    v_elena = 0.68 * kokoro.get_voice_style("af_heart") + 0.32 * kokoro.get_voice_style("af_bella")

    def gen_line(text, style, speed, cutoff=6400.0):
        wav, sr = kokoro.create(text, voice=style, speed=speed, lang="en-us")
        return eq_soft(trim_silence(wav.astype(np.float32), pad=int(0.05 * sr)), sr, cutoff=cutoff), sr

    # 1. Synthesize all Scene 1 lines
    l_vo1, sr = gen_line("People always say that the hardest part of losing someone is saying goodbye.", v_adrian, 0.84)
    l_vo2, _ = gen_line("But what if you never got the chance?", v_adrian, 0.81)
    l_ad_cam1, _ = gen_line("One year...", v_adrian, 0.77)
    l_ad_cam2, _ = gen_line("and I still wait for the six-fifteen.", v_adrian, 0.80)
    l_el_mem1, _ = gen_line("Adrian... promise me something.", v_elena, 0.77, cutoff=6800.0)
    l_ad_mem, _ = gen_line("Anything.", v_adrian, 0.82)
    l_el_mem2, _ = gen_line("If one day I'm not here...", v_elena, 0.76, cutoff=6800.0)
    l_el_mem3, _ = gen_line("please, don't hate me.", v_elena, 0.73, cutoff=6800.0)

    total_n = int(DURATION * sr)
    voice_mix = np.zeros(total_n, dtype=np.float32)

    # Dedicated dry tracks for Rhubarb alignment (Shot 1.3 Adrian & Shot 1.4 Elena)
    adrian_shot13_dry = np.zeros(total_n, dtype=np.float32)
    elena_shot14_dry = np.zeros(total_n, dtype=np.float32)

    # Shot 1.2 VO (8.8s .. 17.5s)
    t_vo1 = 8.70
    place(voice_mix, l_vo1, t_vo1, sr, 0.92)
    t_vo2 = t_vo1 + len(l_vo1) / sr + 0.75
    place(voice_mix, l_vo2, t_vo2, sr, 0.88)

    # Shot 1.3 On-camera Adrian (19.0s .. 24.5s)
    t_ad1 = 19.00
    place(voice_mix, l_ad_cam1, t_ad1, sr, 0.90)
    place(adrian_shot13_dry, l_ad_cam1, t_ad1, sr, 0.95)
    t_ad2 = t_ad1 + len(l_ad_cam1) / sr + 0.55
    place(voice_mix, l_ad_cam2, t_ad2, sr, 0.86)
    place(adrian_shot13_dry, l_ad_cam2, t_ad2, sr, 0.92)

    # Shot 1.4 Memory Flash (27.0s .. 40.0s)
    t_el1 = 27.20
    place(voice_mix, add_memory_echo(l_el_mem1, sr), t_el1, sr, 0.86)
    place(elena_shot14_dry, l_el_mem1, t_el1, sr, 0.95)

    t_am = t_el1 + len(l_el_mem1) / sr + 0.65
    place(voice_mix, add_memory_echo(l_ad_mem, sr), t_am, sr, 0.76)

    t_el2 = t_am + len(l_ad_mem) / sr + 0.65
    place(voice_mix, add_memory_echo(l_el_mem2, sr), t_el2, sr, 0.84)
    place(elena_shot14_dry, l_el_mem2, t_el2, sr, 0.95)

    t_el3 = t_el2 + len(l_el_mem2) / sr + 0.52
    place(voice_mix, add_memory_echo(l_el_mem3, sr), t_el3, sr, 0.80)
    place(elena_shot14_dry, l_el_mem3, t_el3, sr, 0.95)

    # Run Rhubarb on Shot 1.3 (Adrian) & Shot 1.4 (Elena) exact timeline windows!
    ad_wav = AUDIO_DIR / "shot13_adrian_dry.wav"
    sf.write(str(ad_wav), adrian_shot13_dry, sr, subtype="PCM_16")
    cues_ad = run_rhubarb(ad_wav, "One year... and I still wait for the six-fifteen.", AUDIO_DIR / "shot13_adrian_lipsync.json")

    el_wav = AUDIO_DIR / "shot14_elena_dry.wav"
    sf.write(str(el_wav), elena_shot14_dry, sr, subtype="PCM_16")
    cues_el = run_rhubarb(el_wav, "Adrian... promise me something. If one day I'm not here... please, don't hate me.", AUDIO_DIR / "shot14_elena_lipsync.json")
    print(f"Rhubarb cues: Shot 1.3 Adrian={cues_ad}, Shot 1.4 Elena={cues_el}")

    # 2. Procedural Rain Ambience + Distant Rail Rumble + Distant Train Horn + Pneumatic Door Hiss
    rng = np.random.default_rng(2026)
    white = rng.standard_normal(total_n).astype(np.float32)
    b_r1, a_r1 = butter(2, 1650.0 / (sr / 2.0), btype="low")
    rain_bed = filtfilt(b_r1, a_r1, white).astype(np.float32)
    rain_bed = rain_bed / (np.max(np.abs(rain_bed)) + 1e-6) * 0.085

    # High canopy drizzle shimmer
    b_r2, a_r2 = butter(2, [2400.0 / (sr / 2.0), 6200.0 / (sr / 2.0)], btype="band")
    drizzle = filtfilt(b_r2, a_r2, rng.standard_normal(total_n).astype(np.float32)).astype(np.float32)
    drizzle = drizzle / (np.max(np.abs(drizzle)) + 1e-6) * 0.032

    t_arr = np.arange(total_n, dtype=np.float32) / sr
    # Rain envelope: steady 0..49.5s, fades gently out during golden title card (50..53s)
    rain_env = np.ones(total_n, dtype=np.float32)
    rain_env *= np.clip(t_arr / 0.8, 0.0, 1.0)
    rain_env *= np.clip((52.0 - t_arr) / 3.0, 0.0, 1.0)
    # Dip rain slightly during memory flash (26..41s) for dreamy intimacy
    mem_dip = 1.0 - 0.35 * np.exp(-((t_arr - 33.5) / 6.5) ** 2)
    ambience = (rain_bed + drizzle) * rain_env * mem_dip

    # Distant low rail rumble (builds gently 2..22s as 6:15 approaches, slows 22..26s)
    b_rum, a_rum = butter(2, 140.0 / (sr / 2.0), btype="low")
    rumble_raw = filtfilt(b_rum, a_rum, rng.standard_normal(total_n).astype(np.float32)).astype(np.float32)
    rumble_raw /= (np.max(np.abs(rumble_raw)) + 1e-6)
    rumble_env = np.exp(-((t_arr - 18.0) / 8.5) ** 2) * 0.14
    ambience += rumble_raw * rumble_env

    # Distant commuter train horn sigh during VO pause (t=13.5..14.7s, muted minor third)
    horn_dur = 1.35
    th = np.arange(int(horn_dur * sr), dtype=np.float32) / sr
    h_env = np.sin(math.pi * th / horn_dur) ** 1.4
    horn = (0.65 * np.sin(2 * math.pi * 293.66 * th) + 0.35 * np.sin(2 * math.pi * 349.23 * th)) * h_env * 0.038
    place(ambience, horn, 13.45, sr, 1.0)

    # Pneumatic train door hiss at Shot 1.5 (t=41.2..42.4s)
    hiss_n = int(1.25 * sr)
    t_hi = np.arange(hiss_n, dtype=np.float32) / sr
    b_hi, a_hi = butter(2, [1800.0 / (sr / 2.0), 5800.0 / (sr / 2.0)], btype="band")
    hiss = filtfilt(b_hi, a_hi, rng.standard_normal(hiss_n).astype(np.float32)).astype(np.float32)
    hiss /= (np.max(np.abs(hiss)) + 1e-6)
    hiss_env = (1.0 - np.exp(-28.0 * t_hi)) * np.exp(-2.8 * t_hi)
    place(ambience, hiss * hiss_env, 41.25, sr, 0.14)

    # 3. ORIGINAL SOLO PIANO MOTIF (t=44.0..55.0s — poignant F# minor / A major cinematic cue)
    #    100% original composition by Antigravity, synthesized locally via warm felt-piano additive model
    piano = np.zeros(total_n, dtype=np.float32)
    notes = [
        # (start_s, freq_Hz, dur_s, velocity)
        (44.20, 369.99, 3.8, 0.28),  # F#4 — single poignant opening note over empty platform
        (46.80, 329.63, 3.2, 0.23),  # E4
        (48.30, 293.66, 3.4, 0.22),  # D4
        (49.90, 277.18, 4.8, 0.25),  # C#4
        (50.60, 220.00, 4.2, 0.20),  # A3 warm golden bass bloom for "ONE YEAR EARLIER"
        (50.65, 329.63, 4.2, 0.16),  # E4
        (50.70, 440.00, 4.1, 0.15),  # A4
    ]
    for st, fq, dr, vl in notes:
        place(piano, synth_felt_piano_note(fq, dr, sr, vel=vl), st, sr, 1.0)

    # Master mix + gentle limiter
    master = voice_mix + ambience + piano
    peak = float(np.max(np.abs(master)))
    if peak > 0.94:
        master = master * (0.94 / peak)
    # Clean fade-out at very end (54.3..55.0s)
    end_f = int(0.7 * sr)
    master[-end_f:] *= np.linspace(1.0, 0.0, end_f, dtype=np.float32)

    mix_path = AUDIO_DIR / "scene1_master_55s.wav"
    sf.write(str(mix_path), master, sr, subtype="PCM_16")

    timings = {
        "duration_s": DURATION,
        "sample_rate": sr,
        "shot12_vo1": [round(t_vo1, 2), round(t_vo1 + len(l_vo1) / sr, 2)],
        "shot12_vo2": [round(t_vo2, 2), round(t_vo2 + len(l_vo2) / sr, 2)],
        "shot13_ad1": [round(t_ad1, 2), round(t_ad1 + len(l_ad_cam1) / sr, 2)],
        "shot13_ad2": [round(t_ad2, 2), round(t_ad2 + len(l_ad_cam2) / sr, 2)],
        "shot14_el1": [round(t_el1, 2), round(t_el1 + len(l_el_mem1) / sr, 2)],
        "shot14_ad_mem": [round(t_am, 2), round(t_am + len(l_ad_mem) / sr, 2)],
        "shot14_el2": [round(t_el2, 2), round(t_el2 + len(l_el_mem2) / sr, 2)],
        "shot14_el3": [round(t_el3, 2), round(t_el3 + len(l_el_mem3) / sr, 2)],
        "rhubarb_shot13_cues": cues_ad,
        "rhubarb_shot14_cues": cues_el,
        "master_wav": str(mix_path),
    }
    (AUDIO_DIR / "scene1_audio_manifest.json").write_text(json.dumps(timings, indent=2))
    print(f"DONE! Saved {mix_path} (timings: {json.dumps(timings, indent=2)})")


if __name__ == "__main__":
    main()
