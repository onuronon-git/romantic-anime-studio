# Voice & Audio Licence Clearance Registry

**Last Verified:** 2026-12-30  
**Policy:** Zero paid APIs, zero cloud TTS, zero non-commercial weights (CC-BY-NC / CPML strictly forbidden). Every voice model and audio asset must be marked `CLEARED` before entering an episode render.

---

## 1. Local TTS Engine & Cast Voice Models

| Voice ID | Character | Engine | Model File | Dataset / Source | Model Weight Licence | Engine Licence Handling | Commercial Verdict |
|---|---|---|---|---|---|---|---|
| `ADRIAN_VOICE_01` | Adrian (`ADRIAN_001`) | Piper (local CLI) | `en_US-joe-medium.onnx` | OHF-Voice / `voice-datasets` (fine-tuned from CC0 `rdh` base) | **CC0** (Public Domain Dedication) | Piper (`piper1-gpl` / `rhasspy/piper`) invoked strictly as an external CLI process; no GPL code copied or embedded in repo. | ✅ **CLEARED** |
| `ELENA_VOICE_01` | Elena (`ELENA_001`) | Piper (local CLI) | `en_US-ljspeech-medium.onnx` | LJ Speech Dataset (`keithito.com/LJ-Speech-Dataset`) | **Public Domain** | Piper invoked strictly as an external CLI process; no GPL code embedded. | ✅ **CLEARED** |

## 2. Ambient & Sound Effects (Pilot Scene)

| Asset | Source | Licence | Commercial Verdict |
|---|---|---|---|
| `episodes/episode_001/audio/ambient_rain_station.wav` | Procedurally synthesized in-house via Python (`numpy` + `scipy` filtered pink/brown noise rain, distant low-pass commuter rail rumble, and soft harmonic rain-on-glass shimmer) | **100% Original / Studio-Owned** | ✅ **CLEARED** |

## 3. Rejected / Future-Upgrade Notes
- **Kokoro-82M (`hexgrad/kokoro`):** Apache-2.0 code AND weights — approved candidate for Phase-2 emotional range upgrade once installed locally (not installed on this host in Phase 1).
- **F5-TTS / XTTS-v2:** ⛔ **REJECTED** (CC-BY-NC / non-commercial weights — forbidden for a monetised YouTube channel).
