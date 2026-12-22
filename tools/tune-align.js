// Dev tool: measure word-onset error of the aligner against Whisper. node tools/tune-align.js en|ar
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const { synth, speechBounds, align, writeWav } = require('../src/tts');
const lang = process.argv[2];
const L = {
  en: ["Meet Sip, the bottle that remembers.", "It doesn't just hold water.", "It knows when you forget.", "One glow, and you drink.",
    "It tracks every single sip.", "Your day, mapped in light.", "So how much did you drink today?", "No apps to open. No alarms.",
    "Just a bottle that cares.", "Old photos, new stories.", "It reads every faded face.", "Make me a reel about Sip."],
  ar: ["وَقْتُكَ يَضِيعُ؟", "تَعَرَّفْ عَلَى مُنَظِّمِ الدِّرَاسَةِ", "لَا يُذَكِّرُكَ فَقَطْ، بَلْ يُخَطِّطُ مَعَكَ", "يَقْسِمُ الْمَوَادَّ إِلَى جَلَسَاتٍ",
    "يَرْسُمُ جَدْوَلَكَ كُلَّ صَبَاحٍ", "يُتَابِعُ تَقَدُّمَكَ يَوْمًا بِيَوْمٍ", "فَمَا الَّذِي يَنْقُصُكَ؟", "لَا فَوْضَى. لَا نِسْيَانَ. فَقَطْ تَرْكِيزٌ.", "اِبْدَأِ الْيَوْمَ"],
}[lang];
const tmp = process.env.TMPDIR || '/tmp';
const strip = (w) => w.replace(/[\u064B-\u0652\u0670]/g, '').replace(/[^\p{L}\p{N}']/gu, '').toLowerCase().replace(/[أإآا]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه');
const cache = path.join(tmp, `tune_${lang}.json`);
let data;
if (fs.existsSync(cache)) data = JSON.parse(fs.readFileSync(cache));
else {
  data = [];
  for (const say of L) {
    const a = synth(lang, say, {}); const [s0, s1] = speechBounds(a.samples, a.sr);
    const s = a.samples.slice(Math.floor(s0 * a.sr), Math.ceil(s1 * a.sr));
    const pad = new Float32Array(Math.round(a.sr * 0.6)); const buf = new Float32Array(pad.length + s.length + pad.length); buf.set(s, pad.length);
    const f = path.join(tmp, 'tune.wav'); writeWav(f, buf, a.sr);
    const asr = JSON.parse(execFileSync(path.join(__dirname, '../.venv/bin/python'), [path.join(__dirname, 'asr.py'), f, lang], { stdio: ['ignore', 'pipe', 'ignore'] }));
    data.push({ say, sr: a.sr, s: Array.from(s), asr: asr.map((w) => ({ ...w, s: w.s - 0.6 })) });
    console.error(say, asr.map((w) => w.w).join(' '));
  }
  fs.writeFileSync(cache, JSON.stringify(data));
}
function evalP(P, show) {
  const errs = [];
  for (const d of data) {
    const words = d.say.split(/\s+/); const on = align(Float32Array.from(d.s), d.sr, words, lang, P);
    // whisper starts that fall in silence are moved to where sound begins
    let j = 0;
    words.forEach((w, i) => {
      const k = d.asr.findIndex((a, q) => q >= j && strip(a.w) === strip(w)); if (k < 0) return; j = k + 1;
      let ws = Math.max(0, d.asr[k].s); if (i === 0) ws = 0;
      errs.push(Math.abs(on[i] - ws)); if (show) console.log(w.padEnd(16), on[i].toFixed(2), ws.toFixed(2), (on[i] - ws).toFixed(2));
    });
  }
  errs.sort((a, b) => a - b);
  return { n: errs.length, mean: +(errs.reduce((a, b) => a + b, 0) / errs.length).toFixed(3), p90: errs[Math.floor(errs.length * 0.9)], over: errs.filter((e) => e > 0.15).length };
}
if (process.argv[3] === 'grid') {
  const res = [];
  for (const fin of [1, 1.4, 1.8, 2.2, 2.8]) for (const pause of [1, 2.2, 3.5, 5]) for (const win of [0, 0.05, 0.1]) for (const pen of [2, 6]) res.push({ fin, pause, win, pen, ...evalP({ fin, pause, win, pen }) });
  res.sort((a, b) => a.over - b.over || a.mean - b.mean); console.log(res.slice(0, 8));
} else console.log(evalP({}, true));
