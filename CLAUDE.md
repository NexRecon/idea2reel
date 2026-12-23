# idea2reel

Idea -> 1080x1920 30-45 s promo video, rendered from code (Three.js in headless Chromium, ffmpeg). `/reel <idea>` is the entry point: see `.claude/skills/reel/SKILL.md` (it holds the content rules: every idea gets its own script, hero, scenes and scene order).

- `src/cli.js` spec -> `src/timeline.js` (voice first, word timings) -> `src/render.js` + `src/render/` (frames) -> `src/audio.js` (music, SFX, mix) -> `out/<name>.mp4`.
- `ideas/*.json` specs, validated by `src/spec.js`. Scenes live in `src/render/scenes.js` (`SCENES` map).
- Checks: `npm run check -- <video>` (format, frames, loudness, speech, caption sync, safe area, Arabic) and `npm run compare` (no shared sentences/heroes/scene order between ideas). Never weaken a check to make it pass.
- Drafts: `--draft` (540x960). Look at frames: `npm run look -- <video> build/<name>/timeline.json`.
- Two modes: `--draft` (Three.js, 540x960: timing and motion) and `--final` (Blender Cycles: `src/final.js` -> `cycles/render.py`, models per idea in `ideas/<name>.py`). Final refuses to start until `npm run check` passed on that spec's draft (only the draft's size may fail). Every frame is saved in `build/<name>/frames/`; the same command resumes. `--excerpt 5` renders only the opening.
- `--draft --blender`: low-quality draft of the real Blender scenes (use it when all scenes of the idea exist in `ideas/<name>.py`).
- Everything on GitHub is written in English (Arabic only as spoken/displayed content and test data).
- Cycles stills: `.venv-bpy/bin/python cycles/still.py <spec> build/<name>/timeline.json 50 32 <frames>`; flicker: `cycles/noise.py`.
- `src/timeline.js`, `src/tts.js` and `tools/asr.py` are part of the voice cache key: editing them regenerates every voice line and shifts timing.
- Never write API keys to files; never draw real brand logos (only exception: the official SAIC logo file in `ideas/saic.py`, used unchanged, git-ignored); `reference/` is private and git-ignored.
- `PROGRESS.md` is the improvement log.
