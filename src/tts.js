// Voice: sherpa-onnx TTS (free, offline). Optional ElevenLabs when ELEVENLABS_API_KEY is set.
// Word timings: each line is synthesized whole; word k's onset is taken from the length of the
// synthesized prefix "w1..w(k-1)" (same model, same voice), scaled to the full line.
const path = require('path');
const fs = require('fs');
const ROOT = path.join(__dirname, '..');
const M = (p) => path.join(ROOT, 'models', p);

const VOICES = {
  en: () => ({
    model: { kokoro: { model: M('kokoro-int8-en-v0_19/model.int8.onnx'), voices: M('kokoro-int8-en-v0_19/voices.bin'),
      tokens: M('kokoro-int8-en-v0_19/tokens.txt'), dataDir: M('kokoro-int8-en-v0_19/espeak-ng-data') },
      numThreads: 4, provider: 'cpu', debug: 0 },
    maxNumSentences: 1,
  }),
  ar: () => ({
    model: { vits: { model: M('vits-piper-ar_JO-kareem-medium/ar_JO-kareem-medium.onnx'),
      tokens: M('vits-piper-ar_JO-kareem-medium/tokens.txt'), dataDir: M('vits-piper-ar_JO-kareem-medium/espeak-ng-data'),
      noiseScale: 0.4, noiseScaleW: 0.5 }, numThreads: 4, provider: 'cpu', debug: 0 },
    maxNumSentences: 1,
  }),
};
// kokoro v0_19 speaker ids
const KOKORO = { af: 0, af_bella: 1, af_nicole: 2, af_sarah: 3, af_sky: 4, am_adam: 5, am_michael: 6, bf_emma: 7, bf_isabella: 8, bm_george: 9, bm_lewis: 10 };

let ttsCache = {};
function engine(lang) {
  if (!ttsCache[lang]) {
    const sherpa = require('sherpa-onnx-node');
    ttsCache[lang] = new sherpa.OfflineTts(VOICES[lang]());
  }
  return ttsCache[lang];
}

// [start, end] of speech in seconds, by a short-window energy gate.
function speechBounds(s, sr) {
  const win = Math.round(sr * 0.01);
  let peak = 0;
  for (let i = 0; i < s.length; i++) peak = Math.max(peak, Math.abs(s[i]));
  const th = peak * 0.04;
  const loud = (i) => { let m = 0; for (let j = i; j < Math.min(s.length, i + win); j++) m = Math.max(m, Math.abs(s[j])); return m > th; };
  let a = 0, b = s.length - win;
  while (a < s.length && !loud(a)) a += win;
  while (b > a && !loud(b)) b -= win;
  return [a / sr, Math.min(s.length, b + win) / sr];
}

function synth(lang, text, opts) {
  const t = engine(lang);
  const sid = lang === 'en' ? (KOKORO[opts.voice] ?? KOKORO.am_michael) : 0;
  const a = t.generate({ text, sid, speed: opts.speed || 1.0 });
  return { samples: a.samples, sr: a.sampleRate };
}

// Relative spoken length of one word, from its letters (diacritics count as short vowels).
function weight(w, lang) {
  let x = 0.6, prevV = false;
  for (const c of w) {
    const v = /[aeiouy]/i.test(c);
    if (v) x += prevV ? 0.35 : 1.0; // a vowel group is one sound
    prevV = v;
    if (v) continue;
    if (/[a-z0-9]/i.test(c)) x += 0.65;
    else if (/[\u064B-\u0650\u0652]/.test(c)) x += 0.55; // tanwin + short vowels, sukun
    else if (c === '\u0651') x += 0.7; // shadda: doubled consonant
    else if (/[اويىآ]/.test(c)) x += 1.1;
    else if (/[\u0621-\u064A]/.test(c)) x += 0.75;
  }
  return x;
}

function align(samples, sr, sayWords, lang, P = {}) {
  const dur = samples.length / sr, n = sayWords.length;
  // tuned against Whisper word times with tools/tune-align.js (mean error ~0.06 s)
  const D = lang === 'ar' ? { pause: 2.2, fin: 1.4 } : { pause: 3.5, fin: 1.8 };
  const PAUSE = P.pause ?? D.pause, FIN = P.fin ?? D.fin; // a comma/period inside the line costs about this many letters of time
  const wts = sayWords.map((w, i) => weight(w, lang) * (i === n - 1 ? FIN : 1) + (i < n - 1 && /[,.;:!?،؛]$/.test(w) ? PAUSE : 0));
  const total = wts.reduce((a, b) => a + b, 0);
  const hop = Math.round(sr * 0.01);
  const env = [];
  for (let i = 0; i + hop <= samples.length; i += hop) { let e = 0; for (let j = i; j < i + hop; j++) e += samples[j] * samples[j]; env.push(Math.sqrt(e / hop)); }
  const onsets = [0];
  let acc = 0;
  for (let k = 1; k < n; k++) {
    acc += wts[k - 1];
    const prior = (acc / total) * dur;
    let best = prior;
    // after a pause, the next word starts where the sound comes back
    if (/[,.;:!?،؛]$/.test(sayWords[k - 1])) { let f = Math.round(best / 0.01); const th = Math.max(...env) * 0.08; while (f < env.length - 1 && env[f] < th) f++; best = f * 0.01; }
    onsets.push(Math.max(onsets[k - 1] + 0.06, best));
  }
  return onsets;
}

// line: { say: "spoken text", words: ["caption","words"] } -- `say` may carry Arabic diacritics.
// Returns trimmed samples and per-word onsets (seconds from trimmed start): a length-weighted
// prior for each boundary, snapped to the quietest 10 ms frame nearby in the real audio.
function synthLine(lang, line, opts = {}) {
  const full = synth(lang, line.say, opts);
  const [s0, s1] = speechBounds(full.samples, full.sr);
  const sr = full.sr;
  const samples = full.samples.slice(Math.floor(s0 * sr), Math.ceil(s1 * sr));
  const dur = s1 - s0;
  const sayWords = line.say.split(/\s+/).filter(Boolean);
  const n = line.words.length;
  if (sayWords.length !== n) throw new Error(`line "${line.say}": spoken words (${sayWords.length}) != caption words (${n})`);
  const onsets = align(samples, sr, sayWords, lang);
  return { samples, sr, dur, onsets };
}

async function elevenLine(lang, line, opts) {
  // Optional premium voice. Timings come from the API's character alignment.
  const key = process.env.ELEVENLABS_API_KEY;
  const voice = opts.elevenVoice || 'JBFqnCBsd6RMkjVDRZzb';
  const r = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${voice}/with-timestamps?output_format=pcm_24000`, {
    method: 'POST', headers: { 'xi-api-key': key, 'content-type': 'application/json' },
    body: JSON.stringify({ text: line.say, model_id: 'eleven_multilingual_v2' }),
  });
  if (!r.ok) throw new Error(`ElevenLabs ${r.status}: ${await r.text()}`);
  const j = await r.json();
  const pcm = Buffer.from(j.audio_base64, 'base64');
  const all = new Float32Array(pcm.length / 2);
  for (let i = 0; i < all.length; i++) all[i] = pcm.readInt16LE(i * 2) / 32768;
  const sr = 24000;
  const [s0, s1] = speechBounds(all, sr);
  const al = j.alignment, onsets = [];
  let w = 0, inWord = false;
  for (let i = 0; i < al.characters.length; i++) {
    const sp = /\s/.test(al.characters[i]);
    if (!sp && !inWord) { onsets.push(Math.max(0, al.character_start_times_seconds[i] - s0)); w++; }
    inWord = !sp;
  }
  if (onsets.length !== line.words.length) throw new Error('ElevenLabs alignment word count mismatch');
  return { samples: all.slice(Math.floor(s0 * sr), Math.ceil(s1 * sr)), sr, dur: s1 - s0, onsets };
}

async function voiceLine(lang, line, opts) {
  if (process.env.ELEVENLABS_API_KEY) return elevenLine(lang, line, opts);
  return synthLine(lang, line, opts);
}

function writeWav(file, samples, sr, channels = 1) {
  const b = Buffer.alloc(44 + samples.length * 2);
  b.write('RIFF', 0); b.writeUInt32LE(36 + samples.length * 2, 4); b.write('WAVEfmt ', 8);
  b.writeUInt32LE(16, 16); b.writeUInt16LE(1, 20); b.writeUInt16LE(channels, 22); b.writeUInt32LE(sr, 24);
  b.writeUInt32LE(sr * 2 * channels, 28); b.writeUInt16LE(2 * channels, 32); b.writeUInt16LE(16, 34);
  b.write('data', 36); b.writeUInt32LE(samples.length * 2, 40);
  for (let i = 0; i < samples.length; i++) b.writeInt16LE(Math.round(Math.max(-1, Math.min(1, samples[i])) * 32767), 44 + i * 2);
  fs.writeFileSync(file, b);
}

// Whisper often starts a word inside the pause before it. Lines are separated by >=200 ms of silence, and a
// word never contains a pause that long (stop closures, even geminates, stay under ~160 ms), so:
//  - a >=180 ms silence (or one touching f0) starting in the first half of the span [f0, f1] -> word starts after it
//  - a span that ends in silence was misplaced into the pause -> the word starts at the next voice onset
function onsetAfterSilence(env, f0, f1, th) {
  const half = f0 + (f1 - f0) / 2;
  const runs = []; // [start, end) silent runs that start in the first half
  for (let f = f0, st = -1; f <= f1 + 1 && f < env.length; f++) {
    const quiet = f <= f1 && env[f] < th;
    if (quiet && st < 0) st = f;
    if (!quiet && st >= 0) { if (st <= half) runs.push([st, f]); st = -1; }
  }
  const long = runs.filter(([a, b]) => b - a >= 18).sort((x, y) => (y[1] - y[0]) - (x[1] - x[0]))[0];
  const pick = long || runs.find(([a]) => a === f0);
  if (!pick) return f0;
  let f = pick[1];
  if (f > f1) while (f < env.length - 1 && f < f1 + 150 && env[f] < th) f++; // span ended in silence
  return f;
}

module.exports = { onsetAfterSilence, align, synth, voiceLine, writeWav, speechBounds };
