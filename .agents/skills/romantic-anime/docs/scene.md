# Scene Architecture, Cinematography & Subtle Acting

## 1. Data-Driven Scene Config (`episodes/*/scenes/*.json`)
Every scene is defined declaratively in JSON (compatible with `engine2d` concepts and extended for 5-layer anime parallax):
```json
{
  "scene_id": "EP01_PILOT_HOOK",
  "location_id": "TRAIN_STATION_001",
  "lighting_variant": "rainy",
  "fps": 24,
  "resolution": [1920, 1080],
  "shots": [
    {
      "shot_id": "S01_ESTABLISH",
      "start": 0.0,
      "duration": 7.0,
      "camera": {
        "shot_type": "establishing",
        "zoom_start": 1.00,
        "zoom_end": 1.07,
        "pan_start": [-20, 0],
        "pan_end": [15, -5],
        "easing": "smooth_ease_in_out"
      },
      "characters": [
        {
          "character_id": "ADRIAN_001",
          "wardrobe": "default",
          "position": "left_mid",
          "facing": "right",
          "pose": "stand",
          "expression": "sad",
          "acting": { "blink": true, "breath": true, "hair_sway": true }
        }
      ],
      "dialogue": [
        {
          "line_id": "L01",
          "character_id": "ADRIAN_001",
          "voice_id": "ADRIAN_VOICE_01",
          "emotion": "quiet_heartbreak",
          "offset": 1.2,
          "text": "People always say that the hardest part of losing someone is saying goodbye."
        }
      ]
    }
  ]
}
```

## 2. Cinematic Shot Grammar
- **Establishing:** Introduces location, weather, light mood, and isolation/scale.
- **Medium:** Shows posture, hands, distance between characters, and physical tension.
- **Close-up:** Reserved for emotional turns, hesitation, unspoken hurt, and quiet affection.
- **Over-the-shoulder (OTS):** Grounds dialogue in shared space while keeping foreground framing.
- **Silhouette:** Separation, departure, rain-veiled mystery (e.g., Elena under umbrella on the wet platform).

## 3. Never Static Talking Heads — Mandatory Motion Checklist
Every shot MUST include at least 3 simultaneous living motions:
1. **Camera:** Slow motivated push-in (`1.00 → 1.06–1.12`), gentle parallax drift, or subtle focus shift.
2. **Character Micro-Acting:** Natural breathing cycle (~0.24 Hz chest/shoulder rise), organic blinking (every 3.2–4.8 s, double-blink on emotional realization), subtle gaze shift before head turns, gentle hair/jacket wind sway.
3. **Environment Motion:** Multi-depth slanted rain, wet ground splashes, train headlight sweep, drifting mist, flickering/warm-pulsing practical lamps.
4. **Motivated Transitions:** Soft cuts on sound bridges, slow cross-dissolves for memory/flashback shifts, deliberate 0.4–0.8 s silence holds after heavy lines.
