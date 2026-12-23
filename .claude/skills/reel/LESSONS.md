# Mistakes we fixed, and what now stops them

Add a line whenever a new kind of mistake is fixed. Prefer a check over a rule.

| Mistake | Stopped by |
|---|---|
| Ideas shared sentences, heroes, scene order, look or music | `npm run compare` (text, hero, order, frames, copied scene code, and music: only the same key, tempo, instruments and rhythm together, or a nearly identical melody)
| A rule against shared keys or tempos would have blocked good films once they ran out | `node tools/music.js --test`: 40 generated ideas, none blocked without a real reason |
| Every video used the same fixed scenes | validator: scenes are free, unique functions; shot list and rejected ideas required |
| Plain cuts, or a camera already at rest at the cut | `out` required and varied; check `joins` |
| Joins that swing through an empty wall or black | check `joins`: 5 frames around each cut |
| A shot froze; draft grain hid it | `shot()` always drifts; check `movement` works on an averaged picture |
| Final started although the scenes had changed since the check | the gate hashes the spec, the scenes and the shared parts |
| A failed final check replaced the draft's result | separate `check.draft.json` and `check.json` |
| Old fast scenes gave black frames that are not in the film | the draft uses the same Blender scenes as the final |
| Effects covered word endings (speech 67%) | effects drop 14 dB while someone speaks; check `speech` |
| Music too close to the voice | the mixer keeps 10 dB; check `sound` |
| Whisper placed words inside pauses; captions came early | `onsetAfterSilence`, near matches; check `captions-sync` |
| Editing the layout code made new voices and moved every scene | alignment lives in `src/align.js`; only it, `tts.js` and `asr.py` renew voices |
| Scenes counted word numbers and broke in another language | `ctx.word('x')`, `ctx.lines()` |
| A key action ran past the end of its scene | time the last action from `ctx.t1`, not only from its word |
| White captions on bright pictures | automatic shade; check `contrast` |
| Text outside the safe area, or two texts overlapping | check `safe-area` |
| Arabic letters split or reversed; digits reversed | `text3d` never splits below a word; check `arabic`; look at 3D numbers in the stills (give digits reversed to the Arabic shaper) |
| Letters with missing faces or open edges | `solid()` refuses them |
| Bevels silently skipped in collections | `bake()` asserts them; report lists `SHARP BOXES` |
| Camera inside or behind an object; subject too small or cropped | the stills report and check `craft` (55-80% of the width) |
| Creams turned grey | Khronos Neutral view transform in `reset()`; never change it |
| Bare floors and empty backgrounds | check `craft`: foreground, background, 3 materials, 3 lights |
| A scene function replaced a shared part of the same name | the renderer refuses the name |
| Unlit parts of glowing lines showed as dark cords | connect the light to `Alpha`, or keep `rest` above 0 |
| Logo distorted or shown too briefly | `logo()` only scales evenly; check `logo` (1.5 s) |
| Logos, voices or private files nearly published | `.gitignore`; look at `git status` before every commit |
| Facts applied too widely, expired dates | rule: note the source of each fact in the spec (`source`), and check its date |
| Real brands in pictures or text | validator |
