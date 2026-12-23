# idea2reel

Type an idea, get a vertical promo video. Everything (3D, text, voice, music) is made by code on your machine. Free; no API key needed.

```
/reel a smart water bottle that reminds you to drink
```
-> `out/water-bottle.mp4` (1080x1920, 30 fps, 30-45 s, H.264 + AAC). English or Arabic.

## Install (Debian/Ubuntu)
Needs Node 22+, ffmpeg, curl, python3 (and optionally `uv`).
```
sudo apt install -y nodejs ffmpeg curl python3 python3-venv
npm run setup
npm run setup:final
```
The first installs packages, Chromium, fonts, the two voice models and the speech checker (about 1.5 GB); the second Blender for the 3D scenes (about 1 GB).

## Use
In Claude Code, inside this folder:
```
/reel an app that turns old photos into short stories
/reel تطبيق يساعد الطلاب على تنظيم وقت الدراسة
```
Claude writes `ideas/<name>.json` (script, shot list) and `ideas/<name>.py` (3D scenes), renders, checks and fixes it.

Without Claude Code, render an existing spec:
```
npm run stills -- ideas/<name>.json                # one picture per scene
npm run reel -- ideas/<name>.json --draft          # fast half-size draft
npm run check -- out/<name>.draft.mp4              # technical and quality checks
npm run reel -- ideas/<name>.json                  # final video in Blender Cycles; needs a passing draft, resumes if interrupted
npm run compare                                    # ideas must not share content
npm test                                           # self-tests
```
The quality standard every video follows is in `.claude/skills/reel/QUALITY.md`.
An NVIDIA GPU is used when available; without one it still works, slower.
Optional: set `ELEVENLABS_API_KEY` in your environment for an ElevenLabs voice.

License: MIT. Fonts, models and libraries: see `THIRD_PARTY_LICENSES.md`.
