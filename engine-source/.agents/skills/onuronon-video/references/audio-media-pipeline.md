# Royalty-Free Media, Word-Level Sync, Procedural SFX & Broadcast Mastering Pipeline

---

## 1. Automated Commercial-Safe Media & Video B-Roll Scout (`scripts/scout_media.py` v2.0)

Run one command to search **NASA Image & Video Library**, **Wikimedia Commons**, and *(optional, if `PEXELS_API_KEY` or `PIXABAY_API_KEY` is set)* **Pexels / Pixabay**, enforcing a strict commercial-safe license whitelist (Public Domain, CC0, NASA PD, CC-BY, CC-BY-SA, Pexels/Pixabay License — auto-rejects `NC` / copyrighted files) and auto-updating `Projects/<slug>/credits.md` with source URLs, resolution/duration, and licenses:

```powershell
# Archival stills or SVGs (`--kind image` or `--kind svg`)
python .agents/skills/onuronon-video/scripts/scout_media.py `
  --query "1919 solar eclipse Eddington" `
  --out-dir Projects/<slug>/media `
  --credits Projects/<slug>/credits.md `
  --limit 6 --sources wikimedia,nasa --kind image

# Commercial-safe HD Video B-Roll (`--kind video` or `--kind all`) auto-normalized to silent 1080p 30fps MP4
python .agents/skills/onuronon-video/scripts/scout_media.py `
  --query "solar eclipse sun corona" `
  --out-dir Projects/<slug>/broll `
  --credits Projects/<slug>/credits.md `
  --limit 3 --sources nasa,wikimedia --kind video `
  --normalize-video --max-clip-sec 10 --trim-start 3
```
*(Always extract and visually inspect a midpoint preview frame of scouted video B-roll before embedding to avoid broadcast promo/title slates and select pure footage!)*

---

## 2. Voiceover, Demucs Cleanup & Word-Level Auto-Sync (`scripts/srt_sync.py`)

### Generate or Clean Voiceover
- **User Voiceover**: Check `Voice_Sub_titles/`. Clean noisy audio with `demucs --two-stems=vocals`.
- **Licence first**: which voice may be in a film that earns money is in `sound/SOUND_LICENCES.md`. Own voice: always. MiniMax: only a paid plan. Cloned own voice, Bengali and English: [voice.md](voice.md). English computer voice: Piper `en_US-ljspeech`.
- **Edge TTS** only for timing a draft (`en-US-AndrewNeural`, `en-US-BrianNeural`, `en-GB-RyanNeural`, `bn-BD-PradeepNeural`, `bn-BD-NabanitaNeural`): commercial use without an Azure account may break the terms of Microsoft. Replace it before publishing.

### Word-Level Timing Lock (Manim + HyperFrames + SFX)
```powershell
python .agents/skills/onuronon-video/scripts/srt_sync.py `
  --input Projects/<slug>/vo.srt `
  --out-json Projects/<slug>/beat_cues.json `
  --out-js Projects/<slug>/beat_cues.js `
  --cue impact=Principe --cue gravity=gravity
```
*(Or pass `--transcribe vo.mp3 --model base` to invoke local Whisper `--word_timestamps True` automatically!)*
- **In Manim**: `tl = SRTTimeline.load("beat_cues.json")` + `self.play_until_cue(tl.time_of("gravity"), Write(eq))`.
- **In HyperFrames / Remotion**: Include `<script src="./beat_cues.js"></script>` and read `window.ONURONON_CUES.at("gravity")`.

---

## 3. Sound: use the sound engine ([sound.md](sound.md))

Effects, places, music, licences and mastering for every film are made by `sound/sound.py`. The older small mixer below still works for a quick clip:

Synthesize copyright-free 48kHz stereo subtle SFX (`whoosh_soft`, `ui_glass_tick`, `chalk_stroke`, `quill_write`, `impact_sub`, `gear_tick`, `reveal_shimmer`, `transition_swell`), optional copyright-free `--ambient` underscore sidechain-ducked under narration (`sidechaincompress`), and safe Windows two-step `-14 LUFS / -1.5 dBTP` broadcast mastering:
```powershell
python .agents/skills/onuronon-video/scripts/mix_episode_audio.py `
  --video Projects/<slug>/_batch_build/stitched_video_only.mp4 `
  --voice Projects/<slug>/vo.mp3 `
  --ambient --ambient-db -23 `
  --sfx-cues Projects/<slug>/sfx_cues.json `
  --out Export/<slug>_16_9_master.mp4
```

---

## 4. Aspect Ratio Policy (`16:9` Default; Rigorous Native `9:16` Opt-In Only)

- **Default (`16:9` — `1920×1080`)**: Always render & assemble `16:9` by default via `render_episode_batch.py --manifest episode_manifest.json --assemble`.
- **Native `9:16` (`1080×1920`) — ONLY on Explicit User Command or Approval**:
  - **NEVER** letterbox or blur-pad a `16:9` render into the center of a vertical frame (leaves top/bottom unused).
  - Compose every scene **natively for `1080×1920`** so the full canvas is alive edge-to-edge while keeping all readable text, equations, and UI strictly clear of social platform overlays:
    - **Top 12% (`y = 0..230px` / `y > +6.08u`)**: background/atmosphere only (no text).
    - **Bottom 22% (`y = 1498..1920px` / `y < -4.48u`)**: background/atmosphere only (no text/cards).
    - **Right-Edge Icon Column (`x = 906..1080px, y = 882..1498px` / `x > +3.05u, y ∈ [-4.48, +0.65]`)**: clear for Like, Comment, Share & Audio buttons!
  - Use `OM.configure_vertical_9_16()` + `SafeZones.TITLE_9_16 / TOP_GRAPH_9_16 / BOTTOM_EQ_9_16` (auto-checked by `audit_frame_geometry` for `social_ui_hits=0`) in Manim, `.mg-vertical-stage` (`.mg-v-header`, `.mg-v-hero-zone`, `.mg-v-lower-zone`) in MoGraph, and `render_episode_batch.py --format 9:16`.

---

## 5. Standalone Bilingual HarfBuzz Caption Burner (`scripts/render_captions.py`)

Burn word-synced English **and/or Bengali (`বাংলা`)** broadcast captions onto **any** finished MP4 (Manim, 2D Cartoon, or stitched multi-engine episode) using offline OFL fonts + Playwright Chromium HarfBuzz PNG state caching (zero broken `যুক্তাক্ষর`, zero FFmpeg `drawtext` bugs, auto-detects Chrome/Edge on Windows):
```powershell
python .agents/skills/onuronon-video/scripts/render_captions.py `
  --video Export/<slug>_16_9_master.mp4 `
  --cues Projects/<slug>/vo.srt `
  --style doc-pill `
  --active-color "#F4B942" `
  --out Export/<slug>_16_9_captioned.mp4
```
- `--style`: `doc-pill` (default YouTube documentary), `kinetic-pop` (high-energy / Shorts/Reels), or `editorial-bar` (archival/interview strip).
- Automatically shifts caption safe-zone upward above the bottom 22% social overlay whenever the input video is `9:16`.
