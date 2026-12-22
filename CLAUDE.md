# idea2reel

Idea -> 1080x1920 30-45 s promo video, rendered from code (Three.js in headless Chromium, ffmpeg). `/reel <idea>` is the entry point: see `.claude/skills/reel/SKILL.md` (it holds the content rules: every idea gets its own script, hero, scenes and scene order).

- `src/cli.js` spec -> `src/timeline.js` (voice first, word timings) -> `src/render.js` + `src/render/` (frames) -> `src/audio.js` (music, SFX, mix) -> `out/<name>.mp4`.
- `ideas/*.json` specs, validated by `src/spec.js`. Scenes live in `src/render/scenes.js` (`SCENES` map).
- Checks: `npm run check -- <video>` (format, frames, loudness, speech, caption sync, safe area, Arabic) and `npm run compare` (no shared sentences/heroes/scene order between ideas). Never weaken a check to make it pass.
- Drafts: `--draft` (540x960). Look at frames: `npm run look -- <video> build/<name>/timeline.json`.
- Never write API keys to files; never draw real brand logos; `reference/` is private and git-ignored.
- `PROGRESS.md` is the improvement log.
