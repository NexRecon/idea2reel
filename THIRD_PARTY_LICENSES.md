# Third-party licenses

Nothing below is committed to this repository; `npm run setup` downloads it.

## Code
| Package | Version | License |
|---|---|---|
| three.js | 0.188.0 | MIT |
| playwright-core (+ Chromium) | 1.66.1 | Apache-2.0 (Chromium: BSD-3-Clause and others) |
| harfbuzzjs | 1.6.4 | MIT (HarfBuzz: Old MIT) |
| sherpa-onnx-node | 1.13.8 | Apache-2.0 |
| faster-whisper (checker only) | 1.2.1 | MIT |
| Whisper "small" weights (checker only) | - | MIT |
| Blender as a Python module, bpy (`--final` only) | 5.2.6 | GPL-3.0-or-later (scripts that import it, `cycles/` and `ideas/*.py`, stay MIT, which is GPL-compatible) |
| shapely / numpy / pillow (`--final` only) | - | BSD-3-Clause / BSD-3-Clause / MIT-CMU |
| ffmpeg (system) | - | LGPL/GPL, used as an external program |

## Fonts (google/fonts)
| Font | License |
|---|---|
| Inter | SIL Open Font License 1.1 |
| Instrument Serif Italic | SIL Open Font License 1.1 |
| Cairo | SIL Open Font License 1.1 |
| Amiri Bold | SIL Open Font License 1.1 |
| IBM Plex Mono Medium | SIL Open Font License 1.1 |

## Voice models (sherpa-onnx releases)
| Model | License |
|---|---|
| kokoro-int8-en-v0_19 (English) | Apache-2.0 |
| vits-piper-ar_JO-kareem-medium (Arabic) | Piper voice; dataset license "see URL" (github.com/AliMokhammad/arabicttstrain). Check it before commercial use. |

Optional: ElevenLabs voice, only when you set `ELEVENLABS_API_KEY` yourself (their terms apply).
