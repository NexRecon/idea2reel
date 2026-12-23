# idea2reel — progress log

## Setup notes (decisions made without asking)
- Reference found at ~/Downloads/<random>.mp4 (720x1280, 40.2 s, filmed monitor). Copied to `reference/reel.mp4` (git-ignored).
- Machine is an RTX **5050 Laptop** (hybrid Intel + NVIDIA), not a 5060. Headless Chromium picks NVIDIA via
  `--use-angle=gl` + PRIME offload env vars; falls back to SwiftShader (software) automatically.
- Word timings: the "prefix synthesis" idea was off by up to 0.28 s (single words get stretched), so the aligner uses
  letter-weighted durations with sentence-final lengthening, tuned against Whisper (`tools/tune-align.js`): mean error
  0.06 s (en) / 0.05 s (ar).
- Speech recognition for `npm run check`: faster-whisper `small` in `.venv` (audio decoded by ffmpeg; PyAV version clash).
- Loudness: ffmpeg loudnorm linear mode undershot (-15.2); replaced by gain + 4x-oversampled limiter loop.
- Name used in the bottle demo: "Aquin" (invented). Handles are invented, no real brands; spec validator rejects brand names.

## Reference analysis (40 frames, contact sheets)
Chapters: dark hook (glossy red starburst) -> red "Opus 5.6" on rippling glossy tiles -> dark code lines -> colored blocks ->
orange UI pieces assembling -> blue phone multiplying + giant "UX" letters -> dark/red timeline + word pills
("every word lands all on the beat") -> wireframe lamp -> solid lamp in orange arched room with striped light ->
huge red starburst "So how good is it, really?" -> tunnel wall of screens -> burst -> "Opus 5.6" sparkles ->
cream "No templates." / "No After Effects." red heavy words falling -> prompt bar "Just a prompt." + handle.
Captions small white bold sans, key word italic serif; HUD mono top-left "Opus 5.6 / Code", top-right "frame 0366 of 2384".

## Round 0 (pipeline)
- 5 s prototype (voice + 2 scenes + captions + music) works; then all 12 scenes in a first rough pass.
- Stills of the 33 s water-bottle draft: whole chain works on GPU.

## Round 1 — water bottle ("Aquin"), first full-quality render
Technical (npm run check, 1080x1920): ALL PASS — format ok (33.3 s), 0 black/frozen/flat frames, 0 console errors,
-14.1 LUFS / -1.5 dBTP, speech 97.1%, captions 66/66 within 0.15 s (mean 0.023 s), safe area 0 frames, arabic n/a.
Render 137 s on GPU (0.14 s/frame).

What was wrong during the round and what changed:
- Caption sync: letter-weight aligner had ±0.15 s spread (5 outliers) -> per-line Whisper word alignment on the clean
  voice (no text prompt: prompting made timestamps worse), silence-aware; checker refines Whisper starts that fall in
  silence. TTS cache key now hashes the voice/alignment code.
- Black runs at wireframe start / dark whips -> backdrop glows, wire drawn from frame 1.
- Fall scene: words piled over captions -> lines now stack on each other, hero lands on top.
- Wireframe invisible (1 px lines) -> fat screen-space lines (LineSegments2).
- Timeline pills off-screen, reveal title over captions, prompt debris jumble -> recomposed / removed.

Design scores (0-10, vs reference frames):
| item | score | evidence |
|---|---|---|
| 3D quality | 5 | glossy pieces exist but colours read dull/grey (cream title looks grey-brown), weak speculars |
| Motion | 6 | heavy landings + whip blur work; several holds are static (prompt end, wireframe middle) |
| Transitions | 5 | every cut is a blurred whip, but no object-to-object morphs; some whips pass through empty colour |
| Composition | 6 | most scenes fill 9:16 now; hook and reveal leave the lower 35% empty |
| Hero fits idea | 6 | bottle with glowing ring is clear, but plain; drives most scenes |
| Captions/typography | 7 | bold sans + italic serif key word match the reference; timeline pills crowd the caption |
| Sound placement | 5 | events exist for every landing/whip (not heard; needs your ears) |
Next: (1) tone mapping / materials, (2) fill lower thirds (reflective floors), (3) pill vs caption spacing.

## Round 2 — colour and framing (water bottle)
- ACES tone mapping greyed every cream/orange -> NeutralToneMapping: palette colours now read as chosen.
- Hook/question had a hard horizon line; 3 tweaks of a mirror floor failed (hard line, upside-down title) ->
  changed method: no mirror, dark gloss floor fogging into the background, glow placed fully above the horizon.
- Timeline pills moved above the caption band; hook reframed closer.

## Round 3 — every idea gets its own content (user clarification, added to PROMPT.md and the /reel skill)
What was wrong: all ideas used the same 12 scenes in the same order, the same "screens" art, a card with the same
stripes, and the Arabic script reused (translated) bottle sentences ("you'd never have to guess"). Bottle code lines
had invented numbers (45 min, 2.5 L).
What changed:
- New check `npm run compare` (tools/compare.js, self-tested): fails if two ideas share any sentence or on-screen
  string, the same hero object or ~same hero shapes, the same scene order, near-identical frames (64-bit dHash at
  1 fps, distance <= 3), or any text seen in the reference video. Result: PASS for the 3 test ideas.
- Specs now carry `hero.object`, `screens` (labels on all small screens), `design` (assemble card text), `items`.
  Screens/cards are drawn from these, in the idea's language and colours, with a hero silhouette.
- New scene `orbit` (the idea's items circle the hero in a helix) for the study planner.
- Scene orders: bottle 12 scenes; photos 11 (wireframe early as "restore", no assemble); study 10 (orbit, no
  multiply/wireframe/wall). Timeline camera side/height/tilt now depend on the idea's seed.
- New scripts for photos and study planner; Arabic written natively; words the Arabic voice says badly replaced
  (يهرب، تستيقظ، حقها، خطط، رتب -> other natural words). No numbers, prices or reviews in any script.
- Caption timing: Whisper word starts that fall in a pause are moved to the next voice onset; one shared function
  (`onsetAfterSilence`, self-tested) is used by both the pipeline and the checker.
- Glass material: transmission rendered black -> clear-coated transparent shell (hourglass reads as glass).

Technical (drafts 540x960; format FAIL only because of draft size):
| idea | frames | loudness | speech | caption sync | safe area | arabic |
|---|---|---|---|---|---|---|
| water-bottle | pass | -14.1 / -1.6 | 97.1% | 66/66 (0.024) | 0 | n/a |
| photo-stories | pass | -14.1 / -1.4 | 96.5% | 55/55 (0.022) | 0 | n/a |
| study-planner | pass | -14.2 / -1.4 | 90.0% | 36/36 (0.031) | 0 | pass |
compare: PASS.

Design scores (all three drafts):
| item | score | evidence |
|---|---|---|
| 3D quality | 6 | vivid glossy colours now; glass hourglass good; floors and backgrounds still plain |
| Motion | 6 | landings and orbit work; prompt end and reveal hold are static |
| Transitions | 5 | whips at 5.5 s / 22.5 s (photos) and 19.5 s (study) pass through empty background colour |
| Composition | 6 | orbit/timeline fixed; fall scene in photos is washed out by fog |
| Hero fits idea | 7 | bottle, photo print, hourglass are each clearly the idea and drive most scenes |
| Captions/typography | 7 | Arabic joined RTL captions in Cairo/Amiri, English sans + italic serif; no overlaps |
| Sound placement | 5 | events at every landing/whip by timestamps (cannot hear; needs ears) |
Next: (1) transitions that never show empty background, (2) fall fog / reveal hold, (3) richer floors.

## Round 4 — transitions
What was wrong: sideways whips turned both cameras away from their content, so the frames at each cut were flat
background colour (photos 5.5 s, 22.5 s; study 19.5 s). Adding a dissolve inside the shutter did not help (both shots
were still turned away) -> changed method: the outgoing camera turns toward its hero and rushes into it, the incoming
camera pulls back out of its own hero, with an alternating roll; the two shots dissolve over +-0.12 s inside the
motion-blur shutter. Cut frames now show the hero smeared through the cut (one object becoming the next).
Also: fall-scene fog now starts behind the words (photos' "No editing." was washed out).
Checks: all three drafts pass everything except draft size; compare PASS.
Scores: Transitions 5 -> 7 (every cut carries a hero; incoming shots whose hero appears late, e.g. wireframe, still
start on a dim room). Composition 6 -> 7 (fall no longer foggy). Others unchanged.

## Round 5 — no two ideas look alike
What was wrong: on the full renders `npm run compare` failed: the closing prompt scenes of all three ideas had the
same framing (near-identical frames at 26-29 s). Root cause: scene random seeds depended only on scene + index, not
on the idea.
What changed: scene seeds now include the idea name (every layout varies per idea); the prompt scene has three
framings (hero above the bar / dark set with side camera and hero beside the bar / hero towering behind the bar),
picked from the idea name or `beat.variant`. Timeline tilt reduced and pill rows spaced (pills overlapped).
Full renders 1080x1920: ALL CHECKS PASS for all three; compare PASS.
| idea | duration | LUFS / TP | speech | captions | 
|---|---|---|---|---|
| water-bottle | 33.10 s | -14.1 / -1.6 | 97.1% | 66/66, mean 0.024 s |
| photo-stories | 31.00 s | -14.1 / -1.6 | 96.5% | 55/55, mean 0.019 s |
| study-planner | 34.00 s | -14.1 / -1.5 | 90.0% | 36/36, mean 0.031 s |

Fresh copy (README only): `git clone` into an empty folder, `npm run setup` OK in 1m57s (fonts, voice models,
Whisper venv, skill present); `npm run reel -- ideas/photo-stories.json --draft` rendered on the GPU (930 frames in
29 s) and passed every check except format (draft is 540x960 by design). Full-size render in the fresh copy not run.

## Status after round 5
Rounds done: 5 of 25. Technical checks: all pass on all three full renders. compare: PASS.

Design scores (target >= 8 each; none reached yet):
| item | score |
|---|---|
| 3D quality | 6 |
| Motion | 6 |
| Transitions | 7 |
| Composition | 7 |
| Hero fits idea | 7 |
| Captions/typography | 7 |
| Sound placement | 5 (judged by loudness and event times only; I cannot hear) |

Open problems:
- Floors and backgrounds are plain; no texture or depth cues.
- Reveal hold and prompt ending are static.
- Incoming wireframe shot starts on a dim room before the hero appears.
- Assemble card is blank for ~0.4 s before pieces arrive.
- Photo hero's print face reads as blank cream from some angles.
- Inter "w" renders heavier in flat 3D text (overlapping contours in the variable font).
- Whisper misses the product names (Aquin, Memoa, وقتي); Arabic voice mispronounces some words.
- Arabic voice model (piper kareem) dataset licence is "see URL"; needs checking before commercial use.
- Sound placement unverified by ear.

Next steps (round 6+):
1. Sound: list music/SFX event times against visual landings and cuts; fix any offset > 1 frame.
2. 3D quality: richer floors (subtle grid/gradient/reflection), background depth.
3. Motion: slow push or hero turn in the reveal hold and prompt ending.
4. Then: wireframe incoming shot, assemble blank start, photo print face, the "w" glyph.

## Look test — Blender Cycles (loop paused, waiting for the user's approval)
User feedback: the 3D looks ordinary and too simple. Nothing in the pipeline was changed; the test lives in `looktest/`
(bpy 5.2.6 LTS, Cycles, OptiX, in `.venv-bpy`, git-ignored). Stills in `out/looktest/`.
What makes the reference richer than ours:
- Detail: ribs, seams, necks, bases, real screens; ours was 5 plain shapes.
- Materials: metal, clay, opal glass, gloss side by side; ours was one plastic look.
- Light: large soft sources, stripes and lit walls; ours was point lights in the dark, creams went grey-brown.
- Reflections: the tile floor mirrors warm light and the letters; ours had nothing to reflect.
- Depth: sets with alcoves, props, blurred front and back; ours was a fogged empty background.
- Number of objects: hundreds of phones, each different; ours were identical bottles.
- Camera: low and close, wide enough to feel large, with real blur.
Test scenes: hero close up (double-wall glass, water, drops, knurled steel, ribbed cap, set with props); name on relief
tiles; 23 curved rows of bottles with 4 water levels and 5 colourways.
Time per 1080x1920 frame, moving camera, motion blur, 64 samples + OpenImageDenoise, RTX 5050 Laptop:
hero 8.8 s, name 6.7 s, many 18.7 s (first frame ~1 s more). 993 frames: about 2.5-3.2 h (three.js: about 2.5 min).
Not tested: flicker between frames, the other 9 scenes, Arabic text in Blender.
CPU only (hero, 540x960, 64 samples): 17.2 s, so roughly 70 s per full frame, about 19 h or more per video.

## Blender final mode (approved look; bottle and study-planner videos then stopped by the user)
- Speed, 1080x1920, RTX 5050 Laptop: hero 8.8 -> 3.0 s, name 6.7 -> 2.4 s, hundreds of bottles 18.7 -> 4.5 s per frame
  (light tree off, small glows not sampled as lights, 32 samples, fewer bounces, simpler distant bottles). Real clip: 3.5 s average.
- New name set (five nested plaster portals), hidden transition through the bottle's water, 3D text with exact outlines
  (HarfBuzz + shapely; refuses to render a letter with open edges), Arabic still with joined letters.
- `--final` saves every frame, resumes after a kill (tested), and refuses to start before the draft passes.
- Flicker (consecutive frames against 256-sample references): mean 1.1-1.8 of 255 levels, worst 11-18 on wet drops.
- Voice cache key includes `src/timeline.js`: editing it regenerates the voice (cost one caption word its timing; reverted).
- Not finished: the last bottle clip (raised letters) was stopped at the change of plan.

## Syrian AI Community reel (`ideas/saic.json`, `ideas/saic.py`)
- Facts from syrianai.org: ten sessions and eight trainers belong to the AI Engineering Camp only, so the script says "in our camp". The handle is the Instagram one. No call to apply. Script and stills approved by the user.
- All nine scenes exist in Blender. The draft is made from them (`--draft --blender`, 0.24 s per frame): the old Three.js scenes gave black and frozen frames that are not in this film.
- Draft checks: frames pass, -14.1 LUFS / -1.5 dBTP, speech 87.0% (need 80), captions 40/40 within 0.15 s (mean 0.023), safe area 0, Arabic pass. Only the draft size fails, as expected.
- Speech was 67%: sound effects were never lowered under the voice. Now they duck by 14 dB while someone speaks. Phrase endings are spelled the way they are pronounced at a pause.
- Caption timing: near matches from the recogniser are now used (`near` in `src/timeline.js`). Three words of this voice take were still 0.2-0.35 s early and were set by hand to the onsets measured in the waveform. That fix lives in the local voice cache only, so a fresh machine makes a new take and must run the check again.
- Kit bug fixed: bevels were silently skipped on objects in unlinked collections.
- The logo is the official file, untouched, git-ignored; without it the name is shown as text.
- The project is public at github.com/NexRecon/idea2reel (the user's request, replaces "do not push"). Logo, reference, voices and videos stay out.

## Two languages
- English version `ideas/saic-en.json` (`versionOf: saic`): same Blender scenes, 32.4 s. The scenes now follow the script lines instead of fixed word numbers. `compare` skips only pairs of the same film; both are still compared with every other idea.
- Requested: an Arabic voice with a Damascus accent. Candidate: the FastPitch model of nipponjo/tts_arabic, whose first training voice is the Arabic Speech Corpus (speaker "from Damascus", CC BY 4.0). The model also learned from XTTS-v2 speech, so it is for non-commercial use only. Not tried yet. The Arabic final render waits for the voice, because a new voice moves every scene.
- English final done: `out/saic-en.mp4`, 1080x1920, 32.4 s, every check passes (speech 98.4%, captions 60/60, -14.2 LUFS). First full Cycles film: 972 frames at 2.1 s each, 34 minutes. Flicker between two pairs of neighbouring frames, against 128-sample references: mean 0.2-1.2 of 255, worst 10.
- The first final froze for a moment at 5.2 s; the grain of the draft had hidden it. The shot now keeps drifting. A failed final check replaces the draft's result, so the draft must be checked again before the next final.

## The /reel skill follows QUALITY.md (test: "a small bakery that bakes bread at dawn", fresh sessions, drafts only)
- Gaps found between the standard and the code, now closed: joins (five kinds, moving at the cut), weight and reactions (`land`, `impact`), 14 material sounds, music per idea, Blender for drafts and final, a scoring brief, and checks for pacing, joins, movement, contrast, craft, sound. "Fast mode" is a half-size Blender draft.
- Round 1 (53 min, 12 scenes, every automatic check passed). Separate scoring agent: hero 8.5, 3D 7, motion 7, transitions 7.5, composition 7, captions 7, sound 7.5. Its first draft is kept in `build/skilltest/`.
- Fixed in the shared code after round 1: things no longer grow from nothing; captions sit at the lower safe edge with a soft shade in the scene's own colour; corner labels turn dark or light; balanced caption lines; words in 3D are not repeated in the caption; shorter sweeps; `into` opens on the hero's outline; fire and coals; many small landings do not shake the camera. New checks: `twice`, lower quarter, growth from nothing, something in view at each join, the same sound three times, the music's drop before the reveal. Stills now show two pictures per scene.
- The new checks flag the round 1 film where the scoring agent did (title letters, shelf loaves, last roll, three ticks). The music does fall 35-51 dB before the reveal in all six films.
- Limit of the lower quarter check: it sees that something is there, not that it is worth seeing; the scoring agent judges that.
- Round 2 (51 min, 12 scenes, "Daybread", every automatic check passed), new scoring agent, same brief: hero 8.5, 3D 7, motion 7, transitions 7.5, composition 7.5, captions 7, sound 8. Average 7.5 (round 1: 7.36). Five of seven items are still below the standard's minimum of 8. The session's own reviewer had given 8.1, so a review inside the session is too kind.
- The user ended the test here. Open, worst first: objects can pass through each other (no overlap check); scored bread looks like applied leaves; the last caption lies on props; a movement can be faster than the word that names it ("slowly"); flames too alike; `into` can join two unlike pictures; the caption shade and the corner label patches are visible on smooth bright backgrounds; the rule against three equal sounds tempts scenes to change the material instead of pitch and level.
- Round 2 also added: the last caption stays to the end (check `pacing`), and `look` no longer fails on some lengths.
