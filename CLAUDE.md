# idea2reel

Idea -> 1080x1920 30-45 s promo video, rendered from code (Blender Cycles, captions in headless Chromium, ffmpeg). `/reel <idea>` is the entry point: see `.claude/skills/reel/SKILL.md` (it holds the content rules: every idea gets its own script, hero, scenes and scene order).

- `src/cli.js` spec -> `src/timeline.js` (layout; voices and word times in `tts.js` + `align.js`) -> `src/final.js` + `cycles/render.py` (Blender frames, scenes in `ideas/<name>.py`) -> `src/render/` (captions, HUD) -> `src/audio.js` + `materials.js` -> `out/<name>.mp4`.
- `ideas/<name>.json` = spec, `ideas/<name>.py` = its Blender scenes. `src/spec.js` enforces the measurable part of `.claude/skills/reel/QUALITY.md`; three older ideas are listed there as LEGACY (old fixed scenes, Three.js fallback in `src/render/scenes.js`).
- `cycles/`: `kit.py` (render setup, modelling, 3D text, animation), `sets.py` (materials, light, sets, props), `motion.py` (camera, joins, weight, particles); ideas do `from reel import *`. `npm run -s parts` lists them. Tools, not templates: colours are arguments, no whole scenes.
- `npm run reel -- <spec>`: no flag = final (Blender, needs a checked draft of exactly this version, resumes), `--draft` = fast mode (same scenes, half size), `npm run stills -- <spec>` = one picture per scene with a report.
- Checks: `npm run check -- <video>`, `npm run compare`, `npm run look -- <video> <timeline>`, `npm test` (sound, checks, joins; about 10 s). Never weaken a check to make it pass. New kind of mistake: add it to `LESSONS.md` with its check.
- Single frames: `.venv-bpy/bin/python cycles/still.py <spec> build/<name>/timeline.json 50 32 <frames>`; flicker: `cycles/noise.py`.
- `src/tts.js`, `src/align.js` and `tools/asr.py` are the voice cache key: editing them makes new voices and moves every scene.
- Everything on GitHub is written in English (Arabic only as spoken/displayed content and test data).
- Never write API keys to files; never draw real brand logos (only exception: an official logo file the user supplies, used unchanged and git-ignored); `reference/` is private and git-ignored.
- `PROGRESS.md` is the improvement log. `README.md` is English, `README.ar.md` is its Arabic version: change both. `docs/media/` holds the only published films (English voice only: the Arabic voice licence is unclear).
