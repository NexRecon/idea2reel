// Voice first: synthesize every line, take word onsets, then lay out beats (scenes) around the speech.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { voiceLine, writeWav, onsetAfterSilence } = require('./tts');
const { execFileSync } = require('child_process');
// cache key includes the voice/aligner code, so changing it re-times every line
const TTS_VERSION = crypto.createHash('sha1').update(fs.readFileSync(path.join(__dirname, 'tts.js')) + fs.readFileSync(__filename) + fs.readFileSync(path.join(__dirname, '..', 'tools', 'asr.py'))).digest('hex').slice(0, 8);

const FIRST = 0.9;      // hero on screen before the first word
const LINE_GAP = 0.2;   // between lines of one beat
const BEAT_GAP = 0.42;  // between beats (the whip transition lives here)
const TAIL = 2.2;       // hold on the final frame
const LEAD = 0.36;      // a beat starts this long before its first word
// minimum on-screen time per scene so its action can read
const MIN = { hook: 2.4, name: 2.6, blocks: 2.6, assemble: 2.8, multiply: 2.6, timeline: 2.6, wireframe: 2.9, question: 2.2, wall: 2.4, reveal: 2.4, fall: 3.2, prompt: 3.4 };

function parseLine(line) {
  const words = line.text.split(/\s+/).filter(Boolean).map((w) => ({ text: w.replace(/\*/g, ''), key: /\*/.test(w) }));
  const say = (line.say || line.text).replace(/\*/g, '');
  return { words, say };
}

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

async function voiced(lang, line, opts, cacheDir, fresh) {
  const p = parseLine(line);
  const key = crypto.createHash('sha1').update(JSON.stringify([lang, opts.voice, opts.speed, p.say, process.env.ELEVENLABS_API_KEY ? 'el' : 'sherpa', TTS_VERSION])).digest('hex').slice(0, 16);
  const f = path.join(cacheDir, `tts-${key}.json`);
  if (fs.existsSync(f)) {
    const c = JSON.parse(fs.readFileSync(f));
    return { ...p, ...c, samples: new Float32Array(Buffer.from(c.samples, 'base64').buffer.slice(0)) };
  }
  const r = await voiceLine(lang, { say: p.say, words: p.words.map((w) => w.text) }, opts);
  const samples = Float32Array.from(r.samples);
  const it = { ...p, sr: r.sr, dur: r.dur, onsets: r.onsets, samples, cacheFile: f };
  if (!process.env.ELEVENLABS_API_KEY) fresh.push(it);
  else saveVoiced(it);
  return it;
}

function saveVoiced(it) {
  fs.writeFileSync(it.cacheFile, JSON.stringify({ sr: it.sr, dur: it.dur, onsets: it.onsets, aligned: it.aligned, samples: Buffer.from(it.samples.buffer).toString('base64') }));
}

function layout(spec, vlines, extraPerBeat = 0) {
  let t = FIRST, li = 0;
  const beats = [], lines = [];
  spec.beats.forEach((b, bi) => {
    if (bi > 0) t += BEAT_GAP;
    const t0 = bi === 0 ? 0 : t - LEAD;
    const start = t;
    const bl = [];
    b.lines.forEach((_, k) => {
      if (k > 0) t += LINE_GAP;
      const v = vlines[li++];
      const L = { t0: t, t1: t + v.dur, beat: bi, words: v.words.map((w, i) => ({ ...w, t: +(t + v.onsets[i]).toFixed(4) })), v };
      bl.push(L); lines.push(L);
      t += v.dur;
    });
    const minEnd = t0 + (MIN[b.scene] || 2.4) - LEAD;
    t = Math.max(t, minEnd) + extraPerBeat;
    beats.push({ ...b, index: bi, t0, speechStart: start, lines: bl });
  });
  const duration = t + TAIL;
  beats.forEach((b, i) => (b.t1 = i < beats.length - 1 ? beats[i + 1].t0 : duration));
  return { beats, lines, duration };
}

async function buildTimeline(spec, cacheDir, opts = {}) {
  fs.mkdirSync(cacheDir, { recursive: true });
  const lang = spec.lang;
  let speed = spec.speed || 1.0, tl, vlines;
  for (let tries = 0; tries < 4; tries++) {
    vlines = [];
    const fresh = [];
    for (const b of spec.beats) for (const l of b.lines) vlines.push(await voiced(lang, l, { voice: spec.voice, speed }, cacheDir, fresh));
    refineWithWhisper(fresh, lang, cacheDir);
    fresh.forEach(saveVoiced);
    tl = layout(spec, vlines);
    if (tl.duration <= 44) break;
    speed *= tl.duration / 43; // too long: speak faster
  }
  if (tl.duration < 31 && !opts.anyLength) tl = layout(spec, vlines, (31 - tl.duration) / spec.beats.length);
  if (!opts.anyLength && (tl.duration > 45 || tl.duration < 30)) throw new Error(`script gives ${tl.duration.toFixed(1)} s; must be 30-45 s. Shorten or lengthen the lines.`);

  // voice track
  const sr = vlines[0].sr;
  const voice = new Float32Array(Math.ceil(tl.duration * sr));
  for (const L of tl.lines) voice.set(L.v.samples, Math.round(L.t0 * sr));
  const lines = tl.lines.map(({ v, ...L }) => L);
  const beats = tl.beats.map((b) => ({ ...b, lines: b.lines.map(({ v, ...L }) => L) }));
  return { duration: tl.duration, beats, lines, voice: { samples: voice, sr }, speed };
}

module.exports = { buildTimeline, parseLine };
