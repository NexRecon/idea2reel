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
