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
