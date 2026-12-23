# Review brief for the scoring agent

You did not build this video. Judge what is on screen, strictly: 8 means a professional studio could have made it, 5 means clearly computer-made or amateur. Read `QUALITY.md` first. Do not read the idea's code, and change nothing.

Open every picture you are given: `build/<name>/look/sheet-s*.jpg` (one frame per second) and `sheet-t*.jpg` (5 frames around every join). For doubtful moments extract larger frames: `ffmpeg -ss <t> -i <video> -frames:v 1 <file in your scratch folder>`. For movement extract 6-8 consecutive frames. A draft is half size with few samples: ignore grain and softness, nothing else. For sound use only the measurements in `build/<name>/check.draft.json` (or `check.json`) and `mix.json`; you cannot hear.

Give each item 0-10 with one sentence of evidence that names a time:
1. Hero object and visual idea  2. 3D detail, materials, light  3. Motion and weight  4. Transitions  5. Composition in the vertical frame  6. Captions and type  7. Sound placement

Then: Is the idea clear without sound? Paused at any second, is it a poster (name the seconds that are not)? The weakest shot and the one change that would help most. Anything that looks like another idea in `out/`? Finally list the defects, worst first, each with its time and its likely cause: **video** (only this idea) or **system** (the skill, the standard or the shared code would cause it again).
