---
name: reel
description: Turn a one-line product idea into a finished 1080x1920 30-45 s promo video (out/<name>.mp4), English or Arabic. Use when the user types /reel <idea> or asks to make a reel/promo video from an idea.
---

# /reel <idea> [--lang en|ar] [--draft]

You are the writer and director; the code renders, with no other AI service or key.
**First read [QUALITY.md](QUALITY.md) (the standard) and [LESSONS.md](LESSONS.md) (mistakes never to repeat).** Numbers below (§) are QUALITY.md sections.
`--draft`: stop after step 6 with the draft. Work alone; ask one short question only if an essential fact is missing.

**Everything is new for every idea**: words, hero, sets, colours, scene order, music. Never open another idea's `ideas/*.py` or `*.json` for content. `cycles/` holds tools, not templates.

## Steps
1. **Visual idea (§1).** Write three, reject two, keep the strongest: message, hero, change, world. Prefer an idea in which the hero itself changes.
2. **Script and shot list (§2, §3, §6, §9)** in `ideas/<name>.json` (format below). `npm run -s music` shows the music of the last 3 films: fit the mood of the idea first, then prefer what they did not use. Language of the idea; Arabic written natively. Only facts from the user or an official source.
3. **Scenes** in `ideas/<name>.py`: one function per beat (format below). `npm run -s parts` lists every shared material, light, set, prop, motion and sound.
4. **Stills (§4).** `npm run stills -- ideas/<name>.json`, open every sheet it names and read the report under it. Fix composition, light, detail and materials until each scene could be a poster and each report line is clean (55-80% width, 3+ materials, foreground, background, no sharp boxes, lower quarter filled, nothing grows from nothing). Read each line against its picture: light, time of day and objects must say the same. Two pictures per scene: the opening must already be a picture, not an empty set waiting. Look at a weak scene alone: `--stills 12.5,13.1`. Do not go on with a scene you would not show.
5. **Draft (§3, §5, §6, §8).** `npm run reel -- ideas/<name>.json --draft`, then at once `npm run check -- out/<name>.draft.mp4`, `npm run compare`, and `npm run look -- out/<name>.draft.mp4 build/<name>/timeline.json`; open every sheet. Fix and repeat until all pass. Finished frames are reused, so only changed scenes render again.
6. **Review (§10).** A separate agent scores the draft with [REVIEW.md](REVIEW.md) (give it only the paths). Below 8 anywhere: fix the cause, repeat from step 4 or 5, at most 6 rounds; with `--draft` one round of fixes. Then improve the weakest shot once more.
7. **Final.** `npm run reel -- ideas/<name>.json` (Blender, about 35 min, resumes; refuses to start unless the draft of exactly this version passed). Check and look again with `out/<name>.mp4`; only failing shots are rendered again.
8. **Report**: path, scores, what is still below 8 and why. You cannot hear: ask the user to listen once.

If the user is present, show the script and three stills before step 7.

## Spec: `ideas/<name>.json`
```json
{ "name": "lowercase-dashes", "idea": "...", "lang": "en", "title": "invented name", "voice": "af_bella",
  "visual": { "message": "", "hero": "", "change": "", "world": "", "rejected": ["idea: why it lost", "idea: why it lost"] },
  "palette": { "any": "#RRGGBB", "4 to 6": "#RRGGBB" }, "hero": { "object": "in a few words" },
  "music": { "bpm": 95-130, "root": 0-11, "mode": "major|minor", "seed": 1, "lead": "pluck|bell|marimba|keys|string", "drums": "four|half|shuffle|break|hand|soft", "bass": "drive|long|walk|bounce", "pad": "warm|air|organ" },
  "beats": [ { "scene": "python_function_name", "chapter": "Label", "energy": 0-3, "reveal": true, "hold": 0.6,
      "lines": [{ "text": "Two to seven *words* here.", "say": "Arabic only: same words with diacritics" }],
      "shot": { "action": "", "set": "", "materials": "", "light": "", "camera": "", "sound": "" },
      "out": { "kind": "into|match|wipe|sweep|flash", "dir": "left|right|up|down", "color": "#RRGGBB for flash" } } ] }
```
10-13 beats, 55-85 words (Arabic 35-85), hook spoken by 3.0 s. `energy` = fullness of the music. `reveal` on exactly one beat; give the beat before it a low energy and a `hold` (extra quiet seconds). `out` on all but the last, never the same twice running, 4+ kinds. Voices: am_michael, am_adam, af_bella, af_sarah, bf_emma, bm_george. The validator lists every problem at once.

## Scenes: `ideas/<name>.py`
```python
from reel import *            # everything `npm run parts` lists, plus bpy, Vector, Matrix, random, sin, cos, pi
def my_hero(): C = bpy.data.collections.new('hero'); lathe(..., coll=C); return C   # models return collections
def wiper(): ...              # needed for "wipe": an upright object of this idea, facing -y, with a full outline
def scene_name(ctx):
    world(top, bottom, strength); studio((0, 0, 1)); ...            # set, light
    h = place(my_hero()); ctx.hero(h)                                # the subject: measured, target of into/match
    land(ctx, h, ctx.word('dawn'), (0, 0, 0), material='crust', near=[...], dust='#F5E6CC')   # lands on the word that names it
    shot(ctx, lambda t: (camera_place, target))                      # LAST. Adds the joins, drift and kicks
```
- Units: hero about 2 high, floor z = 0, camera on the -y side looking to +y (about 6-9 away at 50 mm). Times are film seconds: `ctx.t0`, `ctx.t1`, `ctx.word('x')`, `ctx.lines()`.
- Captions end at 82% of the height (one line starts at 76%, two at 70%). Let the subject and its action fill 15-70%, and give the bottom something worth seeing: a near object, a reflection, a pattern, never bare table. 3D words: `title()`, inside x 8-92%, y 13-68%; put `"noCaption": true` on the line that says the same words.
- Solid things come from somewhere: `land()` (from above the picture), `fling()` (from outside), or from behind or below something. In a shelf or under a roof slide them in from the side. `appear()` hides without scaling; `ctx.grows(o)` only for real growth (a plant, a bubble).
- Organic things (dough, fruit, skin, cloth) are never smooth: uneven outline, fine bump, `sss`, a dusting. Vary the spacing, weight and sound of repeated landings.
- Sound comes with `land`, `fling`, `impact`, `pop`; otherwise `ctx.sound(t, kind)`. A silent change (light, colour) is `ctx.mark(t)`. Something new every 0.8 s, also after the last word.
- Give a round `into`/`out_of=(point, radius)` to `shot` when the join should use something other than the hero. For `match`, the two things must have the same outline.
- A part you miss and another idea could use: add it to `cycles/sets.py` or `motion.py` with a docstring, colours as arguments. Models of this idea stay in its file.

Optional ElevenLabs voice only when `ELEVENLABS_API_KEY` is set; never write a key into a file.
