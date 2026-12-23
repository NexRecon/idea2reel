---
name: reel
description: Turn a one-line product idea into a finished 1080x1920 30-45 s promo video (out/<name>.mp4), English or Arabic. Use when the user types /reel <idea> or asks to make a reel/promo video from an idea.
---

# /reel <idea> [--lang en|ar]

You (Claude Code) are the writer and director. The code renders; it needs no other AI service or key.

## Every idea gets completely new content
Only the style and quality stay the same between videos. For each idea:
1. Write a new script: its own hook, benefits, question, reveal and call to action. The formula below is a rhythm, not sentences to copy.
2. Everything shown comes from the idea: hero 3D object, on-screen text, screens, labels, code lines, prompt, colors, music mood.
3. Choose the scenes that explain this idea best, and their order. Do not use every scene every time. Add a new scene class in `src/render/scenes.js` when the idea needs one.
4. Write in the language of the idea (Arabic idea -> Arabic reel, unless `--lang`). Arabic is written natively, never translated from English.
5. Do not invent facts, numbers, prices or customer reviews. If something essential is missing, ask the user one short question; otherwise continue.
6. No text or object from the reference video or from an earlier idea (anything in `ideas/`) may appear.

## Steps
1. Write `ideas/<name>.json` (lowercase-dash name). Read 1-2 existing specs only for the format, never for content.
2. `npm run reel -- ideas/<name>.json --draft` (540x960). Fix spec errors it reports.
3. `npm run look -- out/<name>.draft.mp4 build/<name>/timeline.json`, then open every `build/<name>/look/sheet-*.jpg` and look: cut-off or overlapping text, empty frames, hero missing, unreadable words.
4. `npm run check -- out/<name>.draft.mp4` and `npm run compare` (cross-idea originality). Fix and repeat until both pass.
5. Final quality (Blender Cycles, `--final`) only after step 4 passes, and only for ideas whose scenes all exist in `ideas/<name>.py`; the command says which are missing. Being converted: today all of `saic` and the water bottle opening (hook, name). When every scene exists there, draft with `--draft --blender` so the checks see the real scenes. Otherwise use the full render below.
6. Full render: `npm run reel -- ideas/<name>.json`, then `npm run check -- out/<name>.mp4`. Tell the user the path.

## Script rhythm (2-7 words per sentence)
hook -> big product name -> "It doesn't just X. It Y." (in the idea's own words) -> 3-4 short benefit demos -> a question to the viewer -> reveal -> "No A. No B. Just C." -> call to action. 30-45 s of speech in total.

## Spec format
- `name`, `idea`, `lang` (en|ar), `title` (invented product name, no real brands), `handle` (invented), `voice` (en only: kokoro speaker such as am_michael, af_bella, bf_emma, am_adam).
- `palette`: red, orange, cream, blue, dark (#RRGGBB) — chapter colors chosen for this idea.
- `music`: `bpm` (about 123), `root` 0-11, `mode` major|minor, `seed`.
- `hero`: `object` (what it is, in words) and `parts` (kinds: lathe profile, box size, cylinder r/h, sphere r, torus r/tube/arc, capsule, cone, panel; `pos`, `rot`, `color` = palette key or hex, `material` gloss|satin|matte|metal|glass|glow). Normalized to about 2 units tall.
- `screens`: short labels drawn on the small screens (wall, timeline clips, cards).
- `design` (for `assemble`): `heading`, `rows`, `tiles`, `button`.
- `beats`: list of `{ scene, chapter, lines: [{ text, say? }] }`; mark the key word as `*word*`. Arabic: `text` without diacritics (captions), `say` the same words fully diacritized (voice). Extra per scene: `code` (blocks), `items` (orbit), `prompt` (prompt).

## Scenes (pick and order per idea)
hook (hero spins in the dark), name (name rises from rippling tiles), blocks (text lines -> colored blocks), assemble (design pieces fly together), multiply (one becomes hundreds), timeline (moving timeline, glowing playhead, word pills), wireframe (wire -> solid -> lit), orbit (idea's items circle the hero), question (huge hero close-up), wall (tunnel of screens bursts), reveal (title + hero), fall (heavy words stack), prompt (prompt bar typed, hero pops out, handle).

ElevenLabs voice is used only if `ELEVENLABS_API_KEY` is set in the environment. Never write a key into a file.
