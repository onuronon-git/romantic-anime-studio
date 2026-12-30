"""
===============================================================================
Onuronon Procedural Science SFX & Broadcast Audio Mastering (`mix_episode_audio.py`)
===============================================================================
100% original, commercial-safe procedural audio synthesis + automated broadcast
mixing for Onuronon YouTube & Facebook videos:

  - 8 Subtle Scientific Documentary SFX Presets (48kHz Stereo, NumPy + SciPy):
      1. `whoosh_soft`      — silky stereo filtered-air sweep for camera pans & glides
      2. `ui_glass_tick`    — Apple-style crystalline harmonic click for UI & Liquid Glass
      3. `chalk_stroke`     — gentle band-passed chalk/pencil texture for Manim Write()
      4. `quill_write`      — delicate parchment nib scratch for historical scenes
      5. `impact_sub`       — warm damped discovery bass pulse for breakthroughs/collisions
      6. `gear_tick`        — crisp mechanical escapement tick for gears/odometers
      7. `reveal_shimmer`   — airy harmonic fifth bloom for equation/thermal reveals
      8. `transition_swell` — soft rising breath swell for cross-engine transitions
  - Optional Copyright-Free Scientific Ambient Underscore (`--ambient`)
  - Automatic Voiceover Sidechain Ducking (FFmpeg `sidechaincompress`)
  - Safe Windows Two-Step YouTube/Facebook Mastering (`loudnorm=I=-14:TP=-1.5:LRA=11`)
  - Direct MP4 muxing (`--video input.mp4 --out final_master.mp4`)
===============================================================================
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000


def _db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def _bp_filter(sig: np.ndarray, lo: float, hi: float, sr: int = SR, order: int = 3) -> np.ndarray:
    nyq = 0.5 * sr
    lo_n = max(1e-4, min(0.95, lo / nyq))
    hi_n = max(lo_n + 0.01, min(0.99, hi / nyq))
    sos = butter(order, [lo_n, hi_n], btype="bandpass", output="sos")
    return sosfilt(sos, sig)


def _lp_filter(sig: np.ndarray, cutoff: float, sr: int = SR, order: int = 3) -> np.ndarray:
    nyq = 0.5 * sr
    sos = butter(order, max(1e-4, min(0.98, cutoff / nyq)), btype="lowpass", output="sos")
    return sosfilt(sos, sig)


def _normalize_peak(stereo: np.ndarray, peak: float = 0.88) -> np.ndarray:
    m = float(np.max(np.abs(stereo))) if stereo.size else 0.0
    if m > 1e-7:
        stereo = stereo * (peak / m)
    return stereo


def synth_sfx(name: str, duration: Optional[float] = None, seed: int = 42) -> np.ndarray:
    """Synthesize a clean 48kHz stereo float64 SFX array (shape: [N, 2]) in [-1, 1]."""
    rng = np.random.default_rng(seed)

    if name == "whoosh_soft":
        dur = duration or 0.68
        n = int(dur * SR)
        t = np.linspace(0.0, dur, n, endpoint=False)
        noise = rng.standard_normal(n)
        # Dual-band air sweep: low warm body + gentle airy mid-high swoosh
        low = _bp_filter(noise, 180, 620)
        mid = _bp_filter(noise, 700, 2200)
        env = np.sin(np.pi * t / dur) ** 1.8
        pan = np.linspace(-0.35, 0.35, n)
        mono = (0.72 * low + 0.35 * mid) * env
        L = mono * (0.5 - pan * 0.5)
        R = mono * (0.5 + pan * 0.5)
        return _normalize_peak(np.column_stack([L, R]), 0.72)

    if name == "ui_glass_tick":
        dur = duration or 0.14
        n = int(dur * SR)
        t = np.linspace(0.0, dur, n, endpoint=False)
        env1 = np.exp(-t * 42.0)
        env2 = np.exp(-t * 78.0)
        tone = 0.55 * np.sin(2 * np.pi * 1480.0 * t) * env1 + 0.35 * np.sin(2 * np.pi * 2960.0 * t) * env2
        click = _bp_filter(rng.standard_normal(n), 2800, 6200) * np.exp(-t * 140.0) * 0.18
        sig = tone + click
        return _normalize_peak(np.column_stack([sig, sig]), 0.65)

    if name in ("chalk_stroke", "quill_write"):
        dur = duration or 0.42
        n = int(dur * SR)
        t = np.linspace(0.0, dur, n, endpoint=False)
        noise = rng.standard_normal(n)
        lo, hi = (1600, 4800) if name == "chalk_stroke" else (2400, 6800)
        tex = _bp_filter(noise, lo, hi)
        # Subtle micro-stroke pressure undulation
        mod = (0.55 + 0.45 * np.sin(2 * np.pi * 9.5 * t) ** 2) * np.sin(np.pi * t / dur) ** 0.7
        sig = tex * mod
        return _normalize_peak(np.column_stack([sig * 0.95, sig * 1.0]), 0.48)

    if name == "impact_sub":
        dur = duration or 0.58
        n = int(dur * SR)
        t = np.linspace(0.0, dur, n, endpoint=False)
        # Pitch-dropping warm discovery pulse (115Hz -> 48Hz) + soft transient
        freq = 48.0 + 68.0 * np.exp(-t * 14.0)
        phase = 2.0 * np.pi * np.cumsum(freq) / SR
        sub = np.sin(phase) * np.exp(-t * 6.2) * (1.0 - np.exp(-t * 220.0))
        harm = 0.22 * np.sin(2 * np.pi * 220.0 * t) * np.exp(-t * 18.0)
        sig = sub + harm
        return _normalize_peak(np.column_stack([sig, sig]), 0.85)

    if name == "gear_tick":
        dur = duration or 0.08
        n = int(dur * SR)
        t = np.linspace(0.0, dur, n, endpoint=False)
        tick = (
            0.5 * np.sin(2 * np.pi * 2100.0 * t) * np.exp(-t * 95.0)
            + 0.4 * _bp_filter(rng.standard_normal(n), 1400, 4200) * np.exp(-t * 130.0)
        )
        return _normalize_peak(np.column_stack([tick, tick]), 0.55)

    if name == "reveal_shimmer":
        dur = duration or 0.95
        n = int(dur * SR)
        t = np.linspace(0.0, dur, n, endpoint=False)
        env = (1.0 - np.exp(-t * 14.0)) * np.exp(-t * 3.4)
        # Airy open fifth chord (D5, A5, E6)
        cL = (
            0.45 * np.sin(2 * np.pi * 587.33 * t)
            + 0.35 * np.sin(2 * np.pi * 880.00 * t + 0.3)
            + 0.20 * np.sin(2 * np.pi * 1318.51 * t)
        ) * env
        cR = (
            0.45 * np.sin(2 * np.pi * 588.10 * t)
            + 0.35 * np.sin(2 * np.pi * 879.20 * t + 0.8)
            + 0.20 * np.sin(2 * np.pi * 1319.80 * t)
        ) * env
        return _normalize_peak(np.column_stack([cL, cR]), 0.58)

    if name == "transition_swell":
        dur = duration or 0.85
        n = int(dur * SR)
        t = np.linspace(0.0, dur, n, endpoint=False)
        env = (t / dur) ** 2.0 * np.exp(-np.maximum(0.0, t - dur * 0.78) * 18.0)
        air = _bp_filter(rng.standard_normal(n), 320, 1400) * env
        warm = 0.25 * np.sin(2 * np.pi * 293.66 * t) * env
        sig = air + warm
        return _normalize_peak(np.column_stack([sig, sig * 0.96]), 0.55)

    raise ValueError(f"Unknown SFX preset: {name!r}")


def synth_documentary_score(duration: float, root_hz: float = 146.83) -> np.ndarray:
    """
    Generate an evolving, copyright-free emotional scientific documentary score
    in D minor / Dorian (Dm9 -> Bbmaj7 -> Fmaj9 -> Csus4/Am7):
      - Warm cello/strings-like harmonic swell pad (smoothly crossfaded chords)
      - Delicate felt-piano arpeggio pulse (soft exponential attack/decay harmonics)
      - Subtle deep cinema bass pulse (never muddy, stays strictly musical & warm)
    """
    n = max(SR, int(duration * SR))
    t = np.linspace(0.0, duration, n, endpoint=False)

    # 4-chord progression (each chord lasts 8.0 seconds -> 32s evolving cycle)
    # Frequencies in Hz: [bass, root, fifth/third, upper color]
    chords = [
        (73.42, 146.83, 220.00, 329.63),  # Dm9 (D2, D3, A3, E4) - mystery & curiosity
        (58.27, 116.54, 174.61, 293.66),  # Bbmaj7 (Bb1, Bb2, F3, D4) - determination
        (87.31, 174.61, 220.00, 329.63),  # Fmaj7 (F2, F3, A3, E4) - discovery & wonder
        (65.41, 130.81, 196.00, 293.66),  # Csus2 (C2, C3, G3, D4) - longing & momentum
    ]
    chord_dur = 8.0
    L = np.zeros(n, dtype=np.float64)
    R = np.zeros(n, dtype=np.float64)

    # 1. Warm evolving strings/cello pad with smooth cosine chord crossfades
    n_chords = int(math.ceil(duration / chord_dur)) + 1
    for ci in range(n_chords):
        t0 = ci * chord_dur
        t1 = min(duration, t0 + chord_dur + 1.2)
        i0 = int(max(0.0, t0 - 0.6) * SR)
        i1 = min(n, int(t1 * SR))
        if i1 <= i0:
            continue
        seg_t = t[i0:i1]
        local = seg_t - t0
        # Smooth bell crossfade window so chords glide seamlessly
        fade_in = np.clip((local + 0.6) / 1.4, 0.0, 1.0)
        fade_out = np.clip((chord_dur + 0.8 - local) / 1.4, 0.0, 1.0)
        win = 0.5 * (1.0 - np.cos(np.pi * np.minimum(fade_in, fade_out)))
        swell = 0.78 + 0.22 * np.sin(2 * np.pi * 0.16 * seg_t + ci)

        f_bass, f1, f2, f3 = chords[ci % len(chords)]
        # Rich cello-like odd+even warm harmonics
        pad_l = (
            0.34 * np.sin(2 * np.pi * f_bass * seg_t)
            + 0.12 * np.sin(2 * np.pi * (f_bass * 2.0) * seg_t + 0.3)
            + 0.28 * np.sin(2 * np.pi * f1 * seg_t)
            + 0.22 * np.sin(2 * np.pi * f2 * seg_t + 0.5)
            + 0.15 * np.sin(2 * np.pi * f3 * seg_t + 0.9)
        ) * win * swell
        pad_r = (
            0.34 * np.sin(2 * np.pi * (f_bass * 0.999) * seg_t + 0.2)
            + 0.12 * np.sin(2 * np.pi * (f_bass * 2.001) * seg_t + 0.7)
            + 0.28 * np.sin(2 * np.pi * (f1 * 1.002) * seg_t + 0.4)
            + 0.22 * np.sin(2 * np.pi * (f2 * 0.998) * seg_t + 1.1)
            + 0.15 * np.sin(2 * np.pi * (f3 * 1.003) * seg_t + 0.2)
        ) * win * swell
        L[i0:i1] += pad_l
        R[i0:i1] += pad_r

    # 2. Delicate felt-piano documentary ostinato (gentle 0.5s eighth-note motion)
    note_step = 0.50
    arp_pattern = [1, 2, 3, 2, 1, 3, 2, 3]
    total_notes = int(duration / note_step)
    for ni in range(total_notes):
        nt0 = ni * note_step
        ci = int(nt0 // chord_dur) % len(chords)
        # Skip occasional beats for natural human breathing
        if ni % 8 == 7:
            continue
        f_note = chords[ci][arp_pattern[ni % len(arp_pattern)]] * 2.0
        dur_note = min(1.8, duration - nt0)
        if dur_note <= 0.05:
            continue
        i0 = int(nt0 * SR)
        i1 = min(n, i0 + int(dur_note * SR))
        nt = np.linspace(0.0, (i1 - i0) / SR, i1 - i0, endpoint=False)
        env = (1.0 - np.exp(-nt * 95.0)) * np.exp(-nt * 2.6)
        vel = 0.20 if (ni % 4 == 0) else 0.13
        tone = (0.78 * np.sin(2 * np.pi * f_note * nt) + 0.22 * np.sin(2 * np.pi * f_note * 2.0 * nt)) * env * vel
        pan_l = 0.62 if (ni % 2 == 0) else 0.42
        pan_r = 1.0 - pan_l
        L[i0:i1] += tone * pan_l
        R[i0:i1] += tone * pan_r

    score = np.column_stack([_lp_filter(L, 1450.0), _lp_filter(R, 1450.0)])

    # Smooth 1.0s fade-in and 2.2s emotional fade-out
    fi = min(n // 4, int(1.0 * SR))
    fo = min(n // 3, int(2.2 * SR))
    score[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    score[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
    return _normalize_peak(score, 0.62)


def synth_ambient_pad(duration: float, root_hz: float = 146.83) -> np.ndarray:
    """Backwards-compatible alias that returns the lush evolving documentary score."""
    return synth_documentary_score(duration, root_hz=root_hz)


def write_wav_16bit(path: Path, stereo: np.ndarray, sr: int = SR) -> None:
    clipped = np.clip(stereo, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def render_sfx_stem(cues: Sequence[Dict[str, object]], total_duration: float) -> np.ndarray:
    n_total = max(SR, int(math.ceil(total_duration * SR)))
    buf = np.zeros((n_total, 2), dtype=np.float64)
    for idx, cue in enumerate(cues):
        t = float(cue.get("time", 0.0))
        name = str(cue.get("sfx", "ui_glass_tick"))
        gain_db = float(cue.get("gain_db", -15.0))
        dur = cue.get("duration")
        clip = synth_sfx(name, duration=float(dur) if dur is not None else None, seed=100 + idx)
        clip = clip * _db_to_lin(gain_db)
        start = int(max(0.0, t) * SR)
        end = min(n_total, start + len(clip))
        if end > start:
            buf[start:end] += clip[: end - start]
    return np.clip(buf, -0.98, 0.98)


def _ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def mix_and_master(
    out_path: Path,
    duration: Optional[float] = None,
    voice_path: Optional[Path] = None,
    music_path: Optional[Path] = None,
    ambient: bool = False,
    sfx_cues: Sequence[Dict[str, object]] = (),
    video_path: Optional[Path] = None,
    ambient_gain_db: float = -15.5,
) -> Path:
    """
    Build a broadcast-mastered `-14 LUFS` stereo audio mix (voiceover + sidechain-ducked
    ambient/music + beat-synced procedural SFX) and optionally mux cleanly onto `video_path`.
    Uses safe Windows two-step FFmpeg mastering to prevent filtergraph stalls.
    """
    if duration is None:
        if video_path and video_path.exists():
            duration = _ffprobe_duration(video_path)
        elif voice_path and voice_path.exists():
            duration = _ffprobe_duration(voice_path) + 0.5
        else:
            duration = max([float(c.get("time", 0.0)) + 1.5 for c in sfx_cues] or [10.0])

    with tempfile.TemporaryDirectory(prefix="onuronon_mix_") as tmp:
        td = Path(tmp)
        sfx_wav = td / "sfx_stem.wav"
        write_wav_16bit(sfx_wav, render_sfx_stem(sfx_cues, duration))

        bed_wav: Optional[Path] = None
        if music_path and music_path.exists():
            bed_wav = td / "bed_norm.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1", "-i", str(music_path), "-t", f"{duration:.3f}", "-ar", str(SR), "-ac", "2", str(bed_wav)],
                check=True,
            )
        elif ambient:
            bed_wav = td / "ambient_pad.wav"
            write_wav_16bit(bed_wav, synth_ambient_pad(duration) * _db_to_lin(ambient_gain_db))

        raw_mix = td / "raw_mix.wav"
        if voice_path and voice_path.exists():
            voice_wav = td / "voice_48k.wav"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", str(voice_path), "-af", f"apad=whole_dur={duration:.3f}", "-t", f"{duration:.3f}", "-ar", str(SR), "-ac", "2", str(voice_wav)],
                check=True,
            )
            if bed_wav is not None:
                # Sidechain-duck ambient/music bed gently beneath narration (warm & audible, never distracting!)
                fc = (
                    "[0:a]asplit=2[vo_sc][vo_main];"
                    "[1:a][vo_sc]sidechaincompress=threshold=0.03:ratio=2.8:attack=25:release=380[bed_ducked];"
                    "[vo_main][bed_ducked][2:a]amix=inputs=3:duration=first:dropout_transition=0:normalize=0[out]"
                )
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-i", str(voice_wav), "-i", str(bed_wav), "-i", str(sfx_wav), "-filter_complex", fc, "-map", "[out]", "-ar", str(SR), "-ac", "2", str(raw_mix)],
                    check=True,
                )
            else:
                fc = "[0:a][1:a]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[out]"
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-i", str(voice_wav), "-i", str(sfx_wav), "-filter_complex", fc, "-map", "[out]", "-ar", str(SR), "-ac", "2", str(raw_mix)],
                    check=True,
                )
        else:
            if bed_wav is not None:
                fc = "[0:a][1:a]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[out]"
                subprocess.run(
                    ["ffmpeg", "-y", "-v", "error", "-i", str(bed_wav), "-i", str(sfx_wav), "-filter_complex", fc, "-map", "[out]", "-ar", str(SR), "-ac", "2", str(raw_mix)],
                    check=True,
                )
            else:
                raw_mix = sfx_wav

        # Step 2 (Safe Windows Two-Step Loudnorm): Broadcast -14 LUFS / -1.5 dBTP mastering
        master_wav = td / "master_14lufs.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(raw_mix), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", str(master_wav)],
            check=True,
        )

        out_path.parent.mkdir(parents=True, exist_ok=True)
        if video_path and video_path.exists():
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-i", str(video_path),
                    "-i", str(master_wav),
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k",
                    "-shortest",
                    "-movflags", "+faststart",
                    str(out_path),
                ],
                check=True,
            )
            print(f"[AUDIO MASTER OK] Muxed -14 LUFS audio ({len(sfx_cues)} SFX + {'ambient' if ambient else 'no-bed'}) -> {out_path}")
        else:
            if out_path.suffix.lower() == ".wav":
                out_path.write_bytes(master_wav.read_bytes())
            else:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(master_wav), "-c:a", "aac", "-b:a", "192k", str(out_path)], check=True)
            print(f"[AUDIO MASTER OK] Exported -14 LUFS audio master -> {out_path}")

    return out_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Procedural Science SFX & -14 LUFS Episode Audio Masterer.")
    ap.add_argument("--out", required=True, help="Output .mp4 (if --video set) or .wav/.m4a audio master.")
    ap.add_argument("--video", help="Optional input MP4 video to mux mastered audio onto.")
    ap.add_argument("--voice", help="Optional voiceover audio (.mp3/.wav).")
    ap.add_argument("--music", help="Optional background music track (ducked under voiceover).")
    ap.add_argument("--ambient", action="store_true", help="Synthesize subtle copyright-free scientific ambient pad.")
    ap.add_argument("--ambient-db", type=float, default=-15.5, help="Documentary score bed level in dB (default -15.5 dB).")
    ap.add_argument("--sfx-cues", help="Path to sfx_cues.json list of {time, sfx, gain_db}.")
    ap.add_argument("--sfx", action="append", default=[], help="Inline SFX cue `time:preset[:gain_db]` (repeatable).")
    ap.add_argument("--duration", type=float, default=None, help="Explicit duration in seconds.")
    args = ap.parse_args()

    cues: List[Dict[str, object]] = []
    if args.sfx_cues:
        cues.extend(json.loads(Path(args.sfx_cues).read_text(encoding="utf-8")))
    for spec in args.sfx:
        parts = spec.split(":")
        cues.append({
            "time": float(parts[0]),
            "sfx": parts[1],
            "gain_db": float(parts[2]) if len(parts) > 2 else -15.0,
        })

    mix_and_master(
        out_path=Path(args.out).resolve(),
        duration=args.duration,
        voice_path=Path(args.voice).resolve() if args.voice else None,
        music_path=Path(args.music).resolve() if args.music else None,
        ambient=args.ambient,
        sfx_cues=cues,
        video_path=Path(args.video).resolve() if args.video else None,
        ambient_gain_db=args.ambient_db,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
