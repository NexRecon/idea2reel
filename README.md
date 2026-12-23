# idea2reel

[English](#english) · [العربية](#العربية)

## English

Type one sentence, get a vertical promo video. The 3D, text, voice, music and sound effects are all made by code on your own machine.

```
/reel a small bakery that bakes bread at dawn
```

The result is `out/<name>.mp4`: 1080x1920, 30 fps, 30-45 seconds, H.264 + AAC, in English or Arabic.

### What it does
1. Claude Code invents a visual idea and writes the script, the shot list and the 3D scenes for your sentence. No scene is copied from another idea.
2. An offline voice speaks the script. Every movement and caption follows the spoken words.
3. Blender Cycles renders the scenes. Music and sounds are generated and mixed.
4. Automatic checks measure the result, and a separate agent scores it.

### Requirements
- Linux. Tested on Ubuntu 26.04 only; macOS and Windows are not tested.
- Node.js 22 or newer with npm, git, ffmpeg, curl, bzip2, Python 3 with venv.
- [uv](https://docs.astral.sh/uv/), or Python 3.13. Blender needs exactly 3.13.
- About 5 GB of free disk space.
- An NVIDIA graphics card is strongly recommended. Without one it works, but much slower.
- [Claude Code](https://claude.com/claude-code) for the `/reel` command. It needs a Claude account and uses your plan or API credit. The rest needs no account and no API key.

### Install
```
sudo apt install -y git nodejs npm ffmpeg curl bzip2 python3 python3-venv
curl -LsSf https://astral.sh/uv/install.sh | sh
git clone https://github.com/NexRecon/idea2reel.git
cd idea2reel
npm run setup
npm run setup:final
npm test
```
- `setup` downloads the packages, Chromium, the fonts, two voice models and a speech recogniser.
- `setup:final` downloads Blender for the 3D scenes.
- If `uv` is not found after installing it, open a new terminal.
- If Chromium does not start, run `sudo npx playwright-core install-deps chromium`.

Try one picture from the included example, without Claude Code:
```
npm run reel -- ideas/dawn-bakery.json --stills 20
```
It is saved as `build/dawn-bakery/stills/sheet-0.jpg`.

### Use /reel
Open Claude Code in this folder and type:
```
/reel an app that turns old photos into short stories
/reel تطبيق يساعد الطلاب على تنظيم وقت الدراسة
```
Add `--draft` to stop at a draft, or `--lang en` / `--lang ar` to choose the language. Claude writes `ideas/<name>.json` (script and shot list) and `ideas/<name>.py` (3D scenes), then renders, checks and fixes them.

### Draft and final
| | Draft | Final |
|---|---|---|
| Command | `npm run reel -- ideas/<name>.json --draft` | `npm run reel -- ideas/<name>.json` |
| Size | 540x960, some grain | 1080x1920 |
| Output | `out/<name>.draft.mp4` | `out/<name>.mp4` |
| Rule | none | starts only after this exact version passed the draft check |

Both use the same Blender scenes. Finished frames are kept, so a stopped render continues, and a change renders only the scenes it touches.
```
npm run stills -- ideas/<name>.json          # two pictures per scene
npm run check -- out/<name>.draft.mp4        # technical and quality checks
npm run compare                              # ideas must not share content
```

### Expected times
Measured on a laptop with an NVIDIA RTX 5050 (8 GB) and an Intel i7-14650HX:

| Step | Time |
|---|---|
| Stills, two per scene | about 30 seconds |
| Draft of a 33-second video | about 5 minutes (0.3 s per frame) |
| Final of a 32-second video | about 35 minutes (2.1 s per frame) |
| `/reel <idea> --draft`, from sentence to checked draft | about 50 minutes; two test runs used 9 and 11 US dollars at API list prices |

Without a graphics card, expect many hours for a final. That is an estimate from single frames; a full video was never rendered that way.

### Latest scores
Test idea: "a small bakery that bakes bread at dawn", made in a fresh session with only the `/reel` command. A separate agent scored each draft from 0 to 10. Our own minimum is 8.

| Item | Round 1 | Round 2 |
|---|---|---|
| Hero object and idea | 8.5 | 8.5 |
| 3D detail, materials, light | 7 | 7 |
| Motion and weight | 7 | 7 |
| Transitions | 7.5 | 7.5 |
| Composition | 7 | 7.5 |
| Captions and type | 7 | 7 |
| Sound placement (from measurements) | 7.5 | 8 |
| **Average** | **7.4** | **7.5** |

Both drafts passed every automatic check, yet **five of the seven items are still below our minimum**. Passing the checks does not mean studio quality. The scores come from an AI agent, not from people, and only drafts were scored.

### Known limits
- Objects can pass through each other; no check looks for that yet.
- Organic things such as bread and dough can look modelled rather than real, and flames look alike.
- The soft shade behind captions and corner labels can be visible on bright, smooth pictures.
- Some movements are faster than the words that describe them.
- Nobody listens during production: sound is judged only by measurements. Listen once before you publish.
- Claude invents names. Check that a name is free before you use it.
- The Arabic voice is **not cleared for commercial use**. See [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
- `ideas/photo-stories`, `study-planner`, `water-bottle`, `saic` and `saic-en` are older examples made before the current quality standard. The SAIC films need a logo file that is not included.

### Optional
Set `ELEVENLABS_API_KEY` in your environment to use an ElevenLabs voice. Never write the key into a file.

### License
The code is MIT, see [LICENSE](LICENSE). Blender, fonts, voices and libraries have their own licences: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md). The quality standard is in [.claude/skills/reel/QUALITY.md](.claude/skills/reel/QUALITY.md).

---

<div dir="rtl">

## العربية

اكتب جملة واحدة واحصل على فيديو ترويجي عمودي. المشاهد ثلاثية الأبعاد والنصوص والصوت والموسيقى والمؤثرات تُصنع كلها بالكود على جهازك.

</div>

```
/reel تطبيق يساعد الطلاب على تنظيم وقت الدراسة
```

<div dir="rtl">

النتيجة ملف `out/<name>.mp4` بمقاس 1080x1920 وبسرعة 30 إطارًا في الثانية ومدة 30 إلى 45 ثانية، بالعربية أو الإنجليزية.

### ماذا يفعل
1. يبتكر Claude Code فكرة بصرية لجملتك، ويكتب النص وقائمة اللقطات والمشاهد ثلاثية الأبعاد. لا يُنسخ أي مشهد من فكرة أخرى.
2. يقرأ النصَّ صوتٌ يعمل دون إنترنت، وتتبع كل حركة وكل كلمة على الشاشة الكلام المنطوق.
3. يرسم Blender Cycles المشاهد، وتُولَّد الموسيقى والمؤثرات وتُمزج.
4. تقيس فحوص آلية النتيجة، ثم يقيّمها وكيل مستقل.

### المتطلبات
- نظام Linux. جُرّب على Ubuntu 26.04 فقط، ولم يُجرَّب على macOS أو Windows.
- ‏Node.js 22 أو أحدث مع npm، وgit وffmpeg وcurl وbzip2 وPython 3 مع venv.
- ‏[uv](https://docs.astral.sh/uv/) أو Python 3.13، لأن Blender يحتاج الإصدار 3.13 تحديدًا.
- نحو 5 غيغابايت من المساحة الحرة.
- يُنصح بشدة ببطاقة رسوم NVIDIA. يعمل المشروع من دونها، لكن ببطء شديد.
- ‏[Claude Code](https://claude.com/claude-code) لاستخدام الأمر `/reel`، ويحتاج حساب Claude ويستهلك من اشتراكك أو رصيدك. أما الباقي فلا يحتاج حسابًا ولا مفتاح API.

### التثبيت

</div>

```
sudo apt install -y git nodejs npm ffmpeg curl bzip2 python3 python3-venv
curl -LsSf https://astral.sh/uv/install.sh | sh
git clone https://github.com/NexRecon/idea2reel.git
cd idea2reel
npm run setup
npm run setup:final
npm test
```

<div dir="rtl">

- ينزّل `setup` الحزم وChromium والخطوط ونموذجي صوت وأداة التعرف على الكلام.
- ينزّل `setup:final` برنامج Blender للمشاهد ثلاثية الأبعاد.
- إذا لم يُعثر على `uv` بعد تثبيته، فافتح نافذة طرفية جديدة.
- إذا لم يعمل Chromium، فنفّذ `sudo npx playwright-core install-deps chromium`.

جرّب صورة واحدة من المثال المرفق، دون Claude Code:

</div>

```
npm run reel -- ideas/dawn-bakery.json --stills 20
```

<div dir="rtl">

تُحفظ الصورة في `build/dawn-bakery/stills/sheet-0.jpg`.

### استخدام ‎/reel
افتح Claude Code داخل مجلد المشروع واكتب `/reel` ثم فكرتك. أضف `--draft` للتوقف عند المسودة، أو `--lang ar` و`--lang en` لاختيار اللغة. يكتب Claude الملف `ideas/<name>.json` للنص واللقطات، والملف `ideas/<name>.py` للمشاهد، ثم يرسمها ويفحصها ويصلحها.

### المسودة والنسخة النهائية

| | المسودة | النهائية |
|---|---|---|
| الأمر | `npm run reel -- ideas/<name>.json --draft` | `npm run reel -- ideas/<name>.json` |
| المقاس | ‏540x960 مع بعض التحبب | ‏1080x1920 |
| الملف | `out/<name>.draft.mp4` | `out/<name>.mp4` |
| الشرط | لا شيء | لا تبدأ إلا بعد نجاح فحص مسودة النسخة نفسها |

تستخدم النسختان مشاهد Blender نفسها. تُحفظ الإطارات المنجزة، فيُستكمل الرسم إذا توقف، ولا يُعاد إلا رسم المشاهد التي تغيرت.

### الأوقات المتوقعة
قيست على حاسوب محمول ببطاقة NVIDIA RTX 5050 (‏8 غيغابايت) ومعالج Intel i7-14650HX:

| الخطوة | الوقت |
|---|---|
| صورتان لكل مشهد | نحو 30 ثانية |
| مسودة فيديو مدته 33 ثانية | نحو 5 دقائق |
| النسخة النهائية لفيديو مدته 32 ثانية | نحو 35 دقيقة |
| ‏`/reel` مع `--draft` من الجملة إلى مسودة مفحوصة | نحو 50 دقيقة، وكلفت تجربتان 9 و11 دولارًا بأسعار API المعلنة |

من دون بطاقة رسوم توقّع ساعات طويلة للنسخة النهائية. هذا تقدير من إطارات مفردة، ولم يُرسم فيديو كامل بهذه الطريقة.

### آخر التقييمات
فكرة الاختبار: «مخبز صغير يخبز الخبز عند الفجر»، في جلسة جديدة وبالأمر `/reel` وحده. قيّم وكيل مستقل كل مسودة من 0 إلى 10، والحد الأدنى الذي وضعناه هو 8.

| البند | الجولة 1 | الجولة 2 |
|---|---|---|
| العنصر الرئيسي والفكرة | 8.5 | 8.5 |
| التفاصيل والمواد والإضاءة | 7 | 7 |
| الحركة والوزن | 7 | 7 |
| الانتقالات | 7.5 | 7.5 |
| التكوين | 7 | 7.5 |
| النصوص على الشاشة | 7 | 7 |
| مواضع المؤثرات (بالقياس) | 7.5 | 8 |
| **المتوسط** | **7.4** | **7.5** |

اجتازت المسودتان كل الفحوص الآلية، ومع ذلك **ما زالت خمسة بنود من سبعة تحت الحد الأدنى**. اجتياز الفحوص لا يعني جودة الاستوديو. التقييم من وكيل ذكاء اصطناعي لا من أشخاص، وشمل المسودات فقط.

### حدود معروفة
- قد تتداخل الأجسام بعضها في بعض، ولا يوجد فحص لذلك بعد.
- قد تبدو الأشياء العضوية كالخبز والعجين مصنوعة لا حقيقية، وتتشابه ألسنة اللهب.
- قد يظهر الظل الخفيف خلف النصوص على الصور الفاتحة الملساء.
- بعض الحركات أسرع من الكلمات التي تصفها.
- لا أحد يستمع أثناء الإنتاج، فالصوت يُقيَّم بالقياس فقط. استمع إلى الفيديو مرة قبل نشره.
- يبتكر Claude الأسماء. تأكد من أن الاسم غير مستخدم قبل اعتماده.
- الصوت العربي **غير مؤكد الترخيص للاستخدام التجاري**. راجع [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
- الأمثلة `photo-stories` و`study-planner` و`water-bottle` و`saic` و`saic-en` أقدم من معيار الجودة الحالي، ويحتاج فيديو SAIC إلى ملف شعار غير مرفق.

### اختياري
لاستخدام صوت من ElevenLabs، ضع المفتاح في متغير البيئة `ELEVENLABS_API_KEY`. لا تكتب المفتاح في أي ملف.

### الترخيص
الكود برخصة MIT، انظر [LICENSE](LICENSE). ولكل من Blender والخطوط والأصوات والمكتبات رخصته الخاصة: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).

</div>
