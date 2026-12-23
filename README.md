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
```
This installs packages, Chromium, fonts, the two voice models and the speech checker (about 1.5 GB).

## Use
In Claude Code, inside this folder:
```
/reel an app that turns old photos into short stories
/reel تطبيق يساعد الطلاب على تنظيم وقت الدراسة
```
Claude writes `ideas/<name>.json` (script, scenes, hero, colors), renders, checks and fixes it.

Without Claude Code, render an existing spec:
```
npm run reel -- ideas/water-bottle.json            # full video
npm run reel -- ideas/water-bottle.json --draft    # fast 540x960 draft
npm run check -- out/water-bottle.mp4              # technical checks
npm run setup:final                                # once: Blender for final quality (about 1 GB)
npm run reel -- ideas/water-bottle.json --final    # Blender Cycles; needs a passing draft, resumes if interrupted
npm run compare                                    # ideas must not share content
```
An NVIDIA GPU is used when available; without one it still works, slower.
Optional: set `ELEVENLABS_API_KEY` in your environment for an ElevenLabs voice.

License: MIT. Fonts, models and libraries: see `THIRD_PARTY_LICENSES.md`.

---

<div dir="rtl">

# idea2reel

اكتب فكرة، واحصل على فيديو ترويجي عمودي. كل شيء (المجسمات والنصوص والصوت والموسيقى) يُصنع بالكود على جهازك. مجاني ولا يحتاج إلى أي مفتاح.

## التثبيت
تحتاج إلى Node 22 أو أحدث، وffmpeg، وcurl، وpython3.
</div>

```
sudo apt install -y nodejs ffmpeg curl python3 python3-venv
npm run setup
```

<div dir="rtl">

## الاستخدام
داخل Claude Code في هذا المجلد اكتب:
</div>

```
/reel تطبيق يساعد الطلاب على تنظيم وقت الدراسة
```

<div dir="rtl">

سيكتب Claude ملف الفكرة، ثم يصنع الفيديو ويفحصه ويصلحه. ستجده في مجلد <code>out</code>.

لصنع فيديو من ملف موجود دون Claude Code:
</div>

```
npm run reel -- ideas/study-planner.json
npm run check -- out/study-planner.mp4
```

<div dir="rtl">

يعمل البرنامج على بطاقة NVIDIA إن وُجدت، ويعمل بدونها ببطء أكبر. الترخيص: MIT.
</div>
