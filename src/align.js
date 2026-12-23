// Word onsets of synthesized lines, refined with Whisper word times. Part of the voice cache key (with tts.js and tools/asr.py):
// scene layout lives in timeline.js and can change without making new voices.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { execFileSync } = require('child_process');
const { writeWav, onsetAfterSilence } = require('./tts');

const VOICE_VERSION = crypto.createHash('sha1').update([path.join(__dirname, 'tts.js'), __filename, path.join(__dirname, '..', 'tools', 'asr.py')].map((f) => fs.readFileSync(f)).join('')).digest('hex').slice(0, 8);

const norm = (w) => w.replace(/[\u064B-\u0652\u0670\u0640]/g, '').replace(/[^\p{L}\p{N}]/gu, '').toLowerCase().replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه');

// Same word with a different ending or a swallowed article: at least four letters shared at the start or the end.
const near = (a, b) => a.length > 3 && b.length > 3 && (a.slice(0, 4) === b.slice(0, 4) || a.slice(-4) === b.slice(-4));

// Refine word onsets of freshly synthesized lines with Whisper word timestamps on the clean voice
// (one batched call). Unmatched words, or Whisper times far from the estimate, keep the estimate.
function refineWithWhisper(items, lang, cacheDir) {
  const py = path.join(__dirname, '..', '.venv', 'bin', 'python');
  if (!items.length || !fs.existsSync(py) || process.env.REEL_NO_WHISPER_ALIGN) return;
  const PAD = 0.3, list = [];
  items.forEach((it, i) => {
    const pad = new Float32Array(Math.round(it.sr * PAD));
    const buf = new Float32Array(pad.length * 2 + it.samples.length); buf.set(it.samples, pad.length);
    const f = path.join(cacheDir, `align-${i}.wav`); writeWav(f, buf, it.sr);
    list.push({ file: f, text: it.say });
  });
  const lf = path.join(cacheDir, 'align.json');
  fs.writeFileSync(lf, JSON.stringify(list));
  let res;
  try { res = JSON.parse(execFileSync(py, [path.join(__dirname, '..', 'tools', 'asr.py'), '--batch', lf, lang], { stdio: ['ignore', 'pipe', 'ignore'], maxBuffer: 1 << 26 })); }
  catch (e) { console.warn('      whisper alignment skipped:', e.message.split('\n')[0]); return; }
  items.forEach((it, i) => {
    const a = res[i];
    // energy envelope of the line (10 ms) to push starts that fall in silence forward
    const hop = Math.round(it.sr * 0.01), env = [];
    for (let k = 0; k + hop <= it.samples.length; k += hop) { let m = 0; for (let j = k; j < k + hop; j++) m = Math.max(m, Math.abs(it.samples[j])); env.push(m); }
    const th = Math.max(...env) * 0.06;
    let j = 0;
    it.words.forEach((w, k) => {
      if (k === 0) return;
      let q = a.findIndex((x, n) => n >= j && norm(x.w) === norm(w.text));
      if (q < 0) q = a.findIndex((x, n) => n >= j && n < j + 2 && near(norm(x.w), norm(w.text))); // heard almost right: its time still counts
      if (q < 0) return;
      j = q + 1;
      const t = onsetAfterSilence(env, Math.max(0, Math.round((a[q].s - PAD) * 100)), Math.round((a[q].e - PAD) * 100), th) / 100;
      if (Math.abs(t - it.onsets[k]) < 0.45) it.onsets[k] = +t.toFixed(3);
    });
    for (let k = 1; k < it.onsets.length; k++) it.onsets[k] = Math.max(it.onsets[k], it.onsets[k - 1] + 0.05);
    it.aligned = 'whisper';
  });
}

module.exports = { refineWithWhisper, VOICE_VERSION };
