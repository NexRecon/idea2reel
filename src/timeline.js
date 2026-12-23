// Voice first: synthesize every line, take word onsets, then lay out beats (scenes) around the speech.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { voiceLine } = require('./tts');
const { refineWithWhisper, VOICE_VERSION } = require('./align');

const FIRST = 0.9;      // hero on screen before the first word
const LINE_GAP = 0.2;   // between lines of one beat
const BEAT_GAP = 0.42;  // between beats (the whip transition lives here)
const TAIL = 2.2;       // hold on the final frame
const LEAD = 0.36;      // a beat starts this long before its first word
// minimum on-screen time of the old fast scenes; a beat can ask for its own with `min`, and for a longer ending with `hold`
const MIN = { hook: 2.4, name: 2.6, blocks: 2.6, assemble: 2.8, multiply: 2.6, timeline: 2.6, wireframe: 2.9, question: 2.2, wall: 2.4, reveal: 2.4, fall: 3.2, prompt: 3.4 };

function parseLine(line) {
  const words = line.text.split(/\s+/).filter(Boolean).map((w) => ({ text: w.replace(/\*/g, ''), key: /\*/.test(w) }));
  const say = (line.say || line.text).replace(/\*/g, '');
  return { words, say };
}

async function voiced(lang, line, opts, cacheDir, fresh) {
  const p = parseLine(line);
  const key = crypto.createHash('sha1').update(JSON.stringify([lang, opts.voice, opts.speed, p.say, process.env.ELEVENLABS_API_KEY ? 'el' : 'sherpa', VOICE_VERSION])).digest('hex').slice(0, 16);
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
    b.lines.forEach((line, k) => {
      if (k > 0) t += LINE_GAP;
      const v = vlines[li++];
      const L = { t0: t, t1: t + v.dur, beat: bi, ...(line.noCaption && { noCaption: true }), words: v.words.map((w, i) => ({ ...w, t: +(t + v.onsets[i]).toFixed(4) })), v };
      bl.push(L); lines.push(L);
      t += v.dur;
    });
    const minEnd = t0 + (b.min ?? MIN[b.scene] ?? 1.5) - LEAD;
    t = Math.max(t, minEnd) + (b.hold || 0) + extraPerBeat;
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
