# idea2reel

**Type one sentence. Get a vertical promo video, with 3D scenes, voice, captions, music and sound, all made by code on your own machine.**

English · [العربية](README.ar.md)

```
/reel a small bakery that bakes bread at dawn
```

<table>
<tr>
<td align="center"><a href="docs/media/daybread.mp4?raw=true"><img src="docs/media/daybread.gif" width="270" alt="Moving preview of the Daybread film: a moon over roofs, dough being cut, a loaf rising like the sun, the name on a shelf"></a><br><b>Daybread</b><br><a href="docs/media/daybread.mp4?raw=true">Download with sound (33 s, 5 MB)</a></td>
<td align="center"><a href="docs/media/sun-loaf.mp4?raw=true"><img src="docs/media/sun-loaf.gif" width="270" alt="Moving preview of the Sun Loaf film: dough by candlelight, a blade drawing a sun, a loaf over a wheat field, the loaf in its basket"></a><br><b>Sun Loaf</b><br><a href="docs/media/sun-loaf.mp4?raw=true">Download with sound (35 s, 6 MB)</a></td>
</tr>
</table>

Both films came from the same sentence above, in two separate runs. Each run invents its own name, script, sets, colours and music. These are half-size drafts, shown as they came out.

## What it does

```mermaid
flowchart LR
  A["Your sentence"] --> B["Script, shot list<br>and 3D scenes<br>(Claude Code)"]
  B --> C["Voice and<br>word timings"]
  C --> D["Blender Cycles<br>renders the scenes"]
  D --> E["Captions, music,<br>sound effects"]
  E --> F["Automatic checks<br>and a separate reviewer"]
  F -- "fix" --> B
  F --> G["out/name.mp4"]
  G ~~~ H[" "]
  style H fill:none,stroke:none
```

1. **Idea.** Claude Code invents a visual idea and writes the script, the shot list and the 3D scenes. No scene is copied from another idea.
2. **Voice first.** An offline voice speaks the script. Every movement and caption follows the spoken words.
3. **Picture and sound.** Blender Cycles renders the scenes. Music and sound effects are generated and mixed.
4. **Review.** Automatic checks measure the result, and a separate agent scores it.

The result is `out/<name>.mp4`: 1080x1920, 30 fps, 30-45 seconds, H.264 + AAC, in English or Arabic.

### One film, scene by scene

![The twelve scenes of the Daybread film](docs/media/daybread-scenes.jpg)

## Requirements
- Linux. Tested on Ubuntu 26.04 only; macOS and Windows are not tested.
- Node.js 22 or newer with npm, git, ffmpeg, curl, bzip2, Python 3 with venv.
- [uv](https://docs.astral.sh/uv/), or Python 3.13. Blender needs exactly 3.13.
- About 5 GB of free disk space.
- An NVIDIA graphics card is strongly recommended. Without one it works, but much slower.
- [Claude Code](https://claude.com/claude-code) for the `/reel` command. It needs a Claude account and uses your plan or API credit. The rest needs no account and no API key.

## Install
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
It is saved as `build/dawn-bakery/stills/sheet-0.jpg` and shows the sunrise scene (row 2, picture 2 above).

## Use /reel
Open Claude Code in this folder and type:
```
/reel an app that turns old photos into short stories
/reel تطبيق يساعد الطلاب على تنظيم وقت الدراسة
```
Add `--draft` to stop at a draft, or `--lang en` / `--lang ar` to choose the language. Claude writes `ideas/<name>.json` (script and shot list) and `ideas/<name>.py` (3D scenes), then renders, checks and fixes them.

## Draft and final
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

## Expected times
Measured on a laptop with an NVIDIA RTX 5050 (8 GB) and an Intel i7-14650HX:

| Step | Time |
|---|---|
| Stills, two per scene | about 30 seconds |
| Draft of a 33-second video | about 5 minutes (0.3 s per frame) |
| Final of a 32-second video | about 35 minutes (2.1 s per frame) |
| `/reel <idea> --draft`, from sentence to checked draft | about 50 minutes; two test runs used 9 and 11 US dollars at API list prices |

Without a graphics card, expect many hours for a final. That is an estimate from single frames; a full video was never rendered that way.

## Latest scores
Test idea: "a small bakery that bakes bread at dawn", made in a fresh session with only the `/reel` command. A separate agent scored each draft from 0 to 10. Our own minimum is 8. Round 1 is the Sun Loaf film above, round 2 is Daybread.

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

## Known limits
- Objects can pass through each other; no check looks for that yet.
- Organic things such as bread and dough can look modelled rather than real, and flames look alike.
- The soft shade behind captions and corner labels can be visible on bright, smooth pictures.
- Some movements are faster than the words that describe them.
- Nobody listens during production: sound is judged only by measurements. Listen once before you publish.
- Claude invents names. Check that a name is free before you use it.
- The Arabic voice is **not cleared for commercial use**. See [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md).
- `ideas/photo-stories`, `study-planner` and `water-bottle` are older examples made before the current quality standard.

## Optional
Set `ELEVENLABS_API_KEY` in your environment to use an ElevenLabs voice. Never write the key into a file.

## License
The code is MIT, see [LICENSE](LICENSE). Blender, fonts, voices and libraries have their own licences: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md). The quality standard is in [.claude/skills/reel/QUALITY.md](.claude/skills/reel/QUALITY.md).
