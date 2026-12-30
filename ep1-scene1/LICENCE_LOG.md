# LICENCE LOG — Episode 1 Scene 1 Cold Open & Rig Proofs

**Project:** *The Last Train* — Episode 1 ("The Girl Who Never Said Goodbye")  
**Directory:** `ep1-scene1/`  
**Policy:** 100% original IP, local open-source synthesis / permissive licences only. Zero paid APIs, zero copyrighted music/SFX/images, zero third-party character designs.

---

## 1. Voices & Lip Sync
| Asset / Tool | Source / Model | Licence | Status | Notes |
|---|---|---|---|---|
| **Elena Voice** (`ELENA_VOICE_01`) | Local Kokoro-82M ONNX v1.0 (`blend(0.68*af_heart + 0.32*af_bella)`) | **Apache-2.0** | CLEARED | Local inference via `kokoro-onnx` on CPU; no external API calls. |
| **Adrian Voice Candidate 1 (Default)** (`voice_adrian_candidate_1.wav`) | Local Kokoro-82M ONNX v1.0 (`blend(0.70*am_michael + 0.30*am_adam)`) | **Apache-2.0** | CLEARED | Warm, grounded American baritone (`ADRIAN_VOICE_01` default). |
| **Adrian Voice Candidate 2** (`voice_adrian_candidate_2.wav`) | Local Kokoro-82M ONNX v1.0 (`blend(0.65*am_fenrir + 0.35*am_echo)`) | **Apache-2.0** | CLEARED | Deeper, slightly raspier introspective alternative. |
| **Adrian Voice Candidate 3** (`voice_adrian_candidate_3.wav`) | Local Kokoro-82M ONNX v1.0 (`blend(0.60*bm_george + 0.40*am_michael)`) | **Apache-2.0** | CLEARED | Softer mid-Atlantic literary alternative. |
| **Lip Sync Timing** (`*.json`) | Rhubarb Lip Sync v1.13.0 (Linux binary) | **MIT** | CLEARED | Local phoneme-to-viseme alignment (`--extendedShapes GHX`). |

## 2. Music & Sound Effects (100% Original Local DSP Synthesis)
| Asset | Generation Method | Licence | Status | Notes |
|---|---|---|---|---|
| **Rain on Station Canopy & Drizzle** | Procedural filtered white-noise DSP (`scipy.signal.butter` + `filtfilt`, deterministic RNG seed) in `src/generate_scene1_audio.py` | **Original / CC0-equivalent (Studio Owned)** | CLEARED | No external audio samples used. |
| **Distant Rail Rumble** | Procedural low-pass noise envelope (<140 Hz) in `src/generate_scene1_audio.py` | **Original / CC0-equivalent (Studio Owned)** | CLEARED | No external audio samples used. |
| **Distant Commuter Train Horn** | Procedural dual-sine minor-third synthesis (D4 + F4, 293.66 Hz & 349.23 Hz) in `src/generate_scene1_audio.py` | **Original / CC0-equivalent (Studio Owned)** | CLEARED | No external audio samples used. |
| **Pneumatic Train Door Hiss** | Procedural band-pass noise transient (1.8–5.8 kHz) in `src/generate_scene1_audio.py` | **Original / CC0-equivalent (Studio Owned)** | CLEARED | No external audio samples used. |
| **Solo Piano Motif (t=44.2–55.0s)** | Original 7-note felt-piano composition (F#4 → E4 → D4 → C#4 → A3/E4/A4 chord) synthesized locally via inharmonic additive partials + hammer transient in `src/generate_scene1_audio.py` | **Original Composition (Studio Owned)** | CLEARED | Zero copyrighted melodies or sample packs. |

## 3. Visual Assets & Character Rigs
| Asset | Source / Provenance | Licence | Status | Notes |
|---|---|---|---|---|
| **Elena v3 Rig & Barrette** (`parts_elena_v3/`, `elena_bust_master.jpg`) | 100% original character (`ELENA_001`) per `repo/universe/characters/elena/character.yaml`; barrette & hand library built procedurally in Python/PIL | **Original Studio IP** | CLEARED | Passes all 7 originality provenance checks. |
| **Adrian Rig & OTS Part** (`parts_adrian/`, `assets/adrian_bust_master.jpg`) | 100% original character (`ADRIAN_001`) generated to match `repo/universe/characters/adrian/adrian_turnaround_sheet.png` | **Original Studio IP** | CLEARED | Passes all 7 originality provenance checks. |
| **Hand-Pose Library** (`hand_library/*.png`) | 4x supersampled Bezier skeletal vector artwork generated in `src/build_hand_library.py` | **Original Studio IP** | CLEARED | Reusable transparent PNGs for Elena & Adrian. |
| **Station Backgrounds & Polaroid Prop** (`assets/bg_*.jpg`, `assets/prop_polaroid_photo.jpg`) | Original generated anime background plates & prop art (no logos, no real people, no franchise characters) | **Original Studio IP** | CLEARED | Consistent coastal rainy evening palette. |

## 4. Software & Fonts
- **Python 3 / NumPy / SciPy / Pillow / SoundFile / FFmpeg (libx264, aac)**: Standard open-source permissive/LGPL/GPL CLI toolchain.
- **DejaVu Serif / DejaVu Sans** (`/usr/share/fonts/truetype/dejavu/`): Free Bitstream Vera / DejaVu Fonts Licence (CLEARED for commercial video embedding).
