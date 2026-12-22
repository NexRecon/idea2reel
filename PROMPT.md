# Task: build "idea2reel" and keep improving it until it passes

Build an open-source project in this folder. I give it an idea in one sentence; it produces a finished vertical video (MP4) in the style of `reference/reel.mp4`: same kind of 3D design, motion, captions, voice, music and sound effects.

Do not stop at a first version. Work in the loop below: build, render, look, score, fix, repeat, until every check passes. Do not ask me questions unless you are truly blocked; choose a sensible option and note it in `PROGRESS.md`.

## What I must be able to do at the end

Inside Claude Code: `/reel a smart water bottle that reminds you to drink`
Result: `out/<name>.mp4`, with no other step from me.

You (Claude Code) write the script and the scenes from the idea. No extra AI API key may be required.

## Fixed requirements

- 1080x1920 (9:16), full screen, 30 fps, 30-45 seconds, H.264 + AAC. No desk or monitor around it.
- Two languages: English and Arabic. Pick the language from the idea, or from `--lang en|ar`.
- Runs on Debian with an NVIDIA RTX 5060 (8 GB). It must also work without a GPU, only slower.
- Everything rendered from code. No templates, stock footage or After Effects.
- Every idea gets its own original 3D hero object, colors and music. Never put the Claude/Anthropic logo, or any other brand's logo, in the output.
- Free by default. ElevenLabs is optional, only when `ELEVENLABS_API_KEY` is set. Never write a key into a file.

## The style (measured from the reference)

**Script:** hook -> big name -> "It doesn't just X. It Y." -> 4 short demos -> a question -> the reveal -> "No ... No ... Just ..." -> call to action. Sentences of 2 to 7 words.

**Picture**
- One continuous 3D world: thick beveled text, glossy materials, soft shadows, glow, sparks.
- The hero object appears in most scenes and causes what happens in them.
- Scenes to have: hero spinning in the dark; name rising letter by letter from a rippling tile floor; lines of text turning into colored blocks; pieces flying in and assembling into a finished design; one item multiplying into hundreds; a moving timeline with a glowing playhead; wireframe -> solid -> lit object; a wall of screens that bursts; heavy words falling; a prompt bar being typed, then the handle.
- Hidden transitions: fast camera moves with strong motion blur, or one object becoming the next. No plain cuts or slow fades.
- A color per chapter, starting from: `#EB1915` red, `#E68D47` orange, `#FAF2D3` cream, `#7E96E5` blue, `#170A0E` near-black. Adapt to the idea.
- Captions word by word with the voice: bold sans-serif, with the key word in an italic serif.
- Small chapter label and live frame counter in the top corners.

**Sound**
- Order of work: voice first, then word timings, then animation. Movement follows the voice, not only the beat.
- Original music at about 123 BPM, lowered under the voice, dropping almost to silence just before the reveal.
- Whoosh on transitions, hit on big landings, small pops and ticks on small movements.
- Final loudness about -14 LUFS, true peak below -1 dBTP.

## Suggested tools (change them if you find better, and say why)

- Three.js in headless Chromium, rendered frame by frame at fixed times (never screen-recorded), then ffmpeg. Check that it really uses the GPU by reading the WebGL renderer name; fall back to software if not.
- Real motion blur: average several sub-frames.
- Voice: `sherpa-onnx-node` pinned to exactly `1.13.8`. Version 2 dropped the built-in text processing and crashes with these voices. Models are in the `tts-models` release of `k2-fsa/sherpa-onnx` on GitHub:
  - English: `kokoro-int8-en-v0_19.tar.bz2`
  - Arabic: `vits-piper-ar_JO-kareem-medium.tar.bz2`
- For Arabic, keep two texts per line: the caption without diacritics, and the spoken text with full diacritics, so it is pronounced correctly.
- 3D text: shape it with `harfbuzzjs`, then extrude the outlines. This keeps Arabic letters joined and right-to-left. Animate Arabic per word, never per letter.
- Fonts with open licenses only, for example Inter, Instrument Serif, Cairo, Amiri.

## The loop

Keep `PROGRESS.md` updated in every round: round number, scores, what was wrong, what you changed. If the session is interrupted, read it first and continue from there.

**Before round 1:** extract about 40 frames from `reference/reel.mp4` into contact sheets and look at them. Break the project into small parts, and get a 5-second video with voice, one 3D scene and captions working before building the rest.

**Each round:**
1. **Build or fix** the most important problem from the last round.
2. **Render.** Use small stills and drafts (540x960) while fixing. Render at full quality only when a draft passes.
3. **Look.** Extract at least one frame per second plus 5 frames around every transition, and open the images yourself. Never judge a video from the code or from "the command succeeded".
4. **Measure** the technical checks below with a script (`npm run check`).
5. **Score** each design item from 0 to 10 beside the reference frames. Be strict: 8 means someone could believe the same studio made both. Write one sentence of evidence for each score.
6. **Decide.** If anything fails, choose the 1 to 3 worst problems and start the next round.

If the same problem survives 3 rounds, stop adjusting it and use a different method. Never lower a target, delete a check or hide a failure in order to pass.

### Technical checks (all must pass)
- [ ] 1080x1920, 30 fps, 30-45 s, H.264 + AAC, picture and sound equal in length within 0.1 s
- [ ] No unintended black, empty or frozen frames; no browser console errors
- [ ] Loudness -14 LUFS +/- 1, true peak below -1 dBTP
- [ ] Speech recognition on the final audio matches at least 90% of the English script and 80% of the Arabic script
- [ ] Each caption word appears within 0.15 s of when it is spoken
- [ ] No text cut off, overlapping or outside the safe area (keep 8% at the sides, 10% at the top and 18% at the bottom clear)
- [ ] Arabic letters joined and in the right order, in both captions and 3D text

### Design scores (each at least 8 out of 10)
- [ ] 3D quality: light, materials, shadows
- [ ] Motion: weight, speed, motion blur
- [ ] Transitions feel continuous
- [ ] Composition fills the vertical screen, with no large dead areas
- [ ] The hero object is recognizable and clearly fits the idea
- [ ] Captions and typography
- [ ] Sound effects are placed on the matching movements, and the voice stays clear above the music

You cannot hear. Judge sound by measurements and event times, and say so in the final report so that I listen to it myself.

### Finished only when
1. Three different ideas pass every check with the same code and no manual fixing:
   - "a smart water bottle that reminds you to drink"
   - "an app that turns old photos into short stories"
   - "تطبيق يساعد الطلاب على تنظيم وقت الدراسة"
2. A fresh copy of the project in an empty folder installs and makes a video by following only the README.

**Limit:** at most 25 rounds. If you reach it, stop, keep the best version, and tell me honestly what still fails and why.

## The GitHub project
- `.claude/skills/reel/SKILL.md` for the `/reel` command: how to turn an idea into a script, a hero object and scenes, then render, look at the frames and fix them before delivering
- `CLAUDE.md`, a simple `README.md` in English and Arabic, an MIT `LICENSE`, and a list of third-party licenses (code, fonts and voice models)
- One command to install, plus `npm run check`
- `.gitignore` for models, renders, `.env` and `reference/`. The reference video belongs to its creator and must not be uploaded.
- Make local git commits after each round that improves the result. Do not push to GitHub; I will do that.

## Final report
Keep it short: where the videos are, the last scores, the number of rounds, what I should check by ear, and anything that still isn't perfect.

Start now: look at the reference, create `PROGRESS.md`, then begin round 1.

## Clarification (added later): every idea gets completely new content

The content must change completely with every idea I send to /reel. Only the style and quality stay the same.

1. Write a new script for each idea: its own hook, benefits, question, reveal and call to action. The script formula in PROMPT.md is a rhythm to follow, not sentences to copy.
2. Everything shown must come from the idea: 3D object, on-screen text, screens, labels, colors, music mood and sound effects.
3. Choose the scenes that explain this idea best, and their order. Do not use every scene every time. Create a new scene when the idea needs one.
4. Write in the language of the idea. Arabic must be written naturally, not translated from English.
5. Do not invent facts, numbers, prices or customer reviews. If something essential is missing, ask me one short question. Otherwise continue.
6. No text or object from the reference video or from an earlier idea may appear in a new video.

Add this check: compare the scripts and frames of the 3 test ideas. If two videos share a sentence, a hero object or the same scene order, it fails. Fix it and repeat.
