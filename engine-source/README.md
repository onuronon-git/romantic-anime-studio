# Video Production Tool

A studio for science films: 2D animated people and places, Manim mathematics, web animation, sound, music, the narrator's voice, editing and captions, in Bengali and English.

- **People** start with `Project_Guide/PROJECT_GUIDE.pdf`.
- **AI assistants** start with `AGENTS.md`, then `.agents/skills/onuronon-video/SKILL.md`.

## After downloading
1. `cd .agents/skills/onuronon-video/engine2d` and `npm install` (once; the folder `node_modules` is not stored here).
2. `python .agents/skills/onuronon-video/scripts/check_onuronon_env.py` says what else is missing.

## What is not stored here
The cloned voice and all recordings (`Voices/NAME`, `Voices/recordings`), finished films, backups, fonts that were bought, reference clips. They stay on the owner's computer. `.gitignore` keeps them out: do not force them in.

Keep this repository private. Some parts have their own licence (`SOUND_LICENCES.md`, `LICENSE` files); the skill `onetake` is for noncommercial use only.
