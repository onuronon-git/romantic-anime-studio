# Voice Identity, Local TTS & Lip-Sync Specification

## 1. Free/Local-Only & Commercial Licence Policy
- **NO paid APIs or cloud TTS** (no ElevenLabs, OpenAI TTS, Azure, etc.).
- Every local TTS engine and individual voice weight MUST be licence-checked and logged in `universe/voices/VOICE_LICENCES.md` before use.
- **Never use non-commercial weights** (e.g., F5-TTS CC-BY-NC, XTTS-v2 CPML).

## 2. Phase-1 Locked Cast Voices (Local Piper CLI)
Piper (`~/workspace/ramanujan-1729/venv/bin/piper`, invoked as an external CLI process — GPL-3.0 code is never embedded in our repo):

| Voice ID | Character | Piper Model | Dataset Licence | Commercial Status |
|---|---|---|---|---|
| `ADRIAN_VOICE_01` | Adrian (`ADRIAN_001`) | `en_US-joe-medium.onnx` | **CC0** (OHF-Voice/voice-datasets) | ✅ CLEARED |
| `ELENA_VOICE_01` | Elena (`ELENA_001`) | `en_US-ljspeech-medium.onnx` | **Public Domain** (LJ Speech) | ✅ CLEARED |

**Phase-2 Upgrade Path:** Evaluate **Kokoro-82M** (Apache-2.0 code + weights) locally once installed for richer romantic-drama prosody, preserving permanent voice-ID lock.

## 3. Emotional Direction via Pacing & Prosody (Never Swap Voices)
Keep the same voice model for every episode. Achieve emotional nuance via Piper's `--length_scale` (pacing), `--sentence_silence` (pauses), subtle `--noise_scale` variation, and FFmpeg warm/soft EQ/gain shaping:

| Emotion | `length_scale` | `sentence_silence` (s) | `noise_scale` | Delivery Note |
|---|---:|---:|---:|---|
| `normal` | `1.00` | `0.30` | `0.55` | Natural, calm conversational cadence |
| `softer_in_love` | `1.08` | `0.40` | `0.50` | Slightly slower, gentler volume (-2 dB), warm low-pass |
| `firm` | `0.94` | `0.22` | `0.62` | Controlled, crisp articulation (never yelling) |
| `quiet_heartbreak` | `1.16` | `0.55` | `0.48` | Slower, quieter (-3 dB), lingering pauses |
| `hesitant_confession` | `1.14` | `0.50` | `0.58` | Deliberate ellipsis pauses, vulnerable phrasing |

## 4. Per-Line Dialogue & Viseme Lip-Sync Pipeline
1. Generate each dialogue line as its own WAV file: `episodes/episode_NNN/audio/<shot_id>_<char>_<line_id>.wav`.
2. Extract timed mouth-shape cues (`*.visemes.json`) matching `engine2d/tools/lipsync.mjs` schema (`{ duration, cues: [{ start, value }], envRate, env }`):
   - Primary: `rhubarb-lip-sync-wasm` (MIT, via `engine2d/tools/lipsync.mjs`) when Node deps are installed.
   - Local Python fallback (`engine/audio_lipsync.py`): acoustic RMS + spectral-centroid band classifier + transcript alignment producing deterministic Rhubarb-compatible cues (`X, A, B, C, D, E, F, G, H`) mapped to our 7 anime visemes.
3. Close-ups override automatic cues manually if a key emotional syllable needs hold/emphasis.
