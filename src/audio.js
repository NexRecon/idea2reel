// Sound: original procedural music (about 123 BPM), synthesized sound effects placed on scene events,
// music ducked under the voice and dropped to near silence before the reveal, then loudness-normalised.
const fs = require('fs');
const path = require('path');
const { execFileSync, spawnSync } = require('child_process');
const { writeWav } = require('./tts');

const SR = 48000;
let R0 = Math.random; // replaced by a seeded generator per mix (deterministic output)

function rng(seed) { let s = (seed >>> 0) || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
const mtof = (m) => 440 * Math.pow(2, (m - 69) / 12);
const dbToGain = (db) => Math.pow(10, db / 20);

// RBJ biquad, coefficients refreshed every 32 samples so cutoff can move
class Biquad {
  constructor(type) { this.type = type; this.x1 = this.x2 = this.y1 = this.y2 = 0; }
  set(f, q) {
    const w = 2 * Math.PI * Math.min(f, SR * 0.45) / SR, a = Math.sin(w) / (2 * q), c = Math.cos(w);
    let b0, b1, b2;
    if (this.type === 'lp') { b0 = (1 - c) / 2; b1 = 1 - c; b2 = b0; }
    else if (this.type === 'hp') { b0 = (1 + c) / 2; b1 = -(1 + c); b2 = b0; }
    else { b0 = a; b1 = 0; b2 = -a; }
    const a0 = 1 + a;
    this.b0 = b0 / a0; this.b1 = b1 / a0; this.b2 = b2 / a0; this.a1 = (-2 * c) / a0; this.a2 = (1 - a) / a0;
  }
  run(x) { const y = this.b0 * x + this.b1 * this.x1 + this.b2 * this.x2 - this.a1 * this.y1 - this.a2 * this.y2; this.x2 = this.x1; this.x1 = x; this.y2 = this.y1; this.y1 = y; return y; }
}

// ---------- instruments: each adds into buf (mono Float32Array) at sample offset ----------
function kick(buf, at, g = 1) {
  const n = Math.round(SR * 0.45);
  let ph = 0;
  for (let i = 0; i < n && at + i < buf.length; i++) {
    const t = i / SR, f = 45 + 95 * Math.exp(-t * 28);
    ph += (2 * Math.PI * f) / SR;
    buf[at + i] += g * Math.sin(ph) * Math.exp(-t * 7.5) * (i < 40 ? i / 40 : 1) + g * 0.25 * (i < 120 ? (R0() * 2 - 1) * Math.exp(-i / 30) : 0);
  }
}
function clap(buf, at, g, r) {
  const bp = new Biquad('bp'); bp.set(1500, 0.9);
  const n = Math.round(SR * 0.25);
  for (let i = 0; i < n && at + i < buf.length; i++) {
    const t = i / SR;
    const env = (t < 0.03 ? (Math.floor(t / 0.009) % 2 ? 0.6 : 1) : 1) * Math.exp(-t * 18);
    buf[at + i] += g * bp.run(r() * 2 - 1) * env * 2.2;
  }
}
function hat(buf, at, g, r, open = false) {
  const hp = new Biquad('hp'); hp.set(7500, 0.7);
  const n = Math.round(SR * (open ? 0.18 : 0.045));
  for (let i = 0; i < n && at + i < buf.length; i++) buf[at + i] += g * hp.run(r() * 2 - 1) * Math.exp(-(i / SR) * (open ? 18 : 70));
}
function bassNote(buf, at, dur, midi, g) {
  const lp = new Biquad('lp');
  const f = mtof(midi), n = Math.round(SR * dur);
  let ph = 0, ph2 = 0;
  for (let i = 0; i < n && at + i < buf.length; i++) {
    const t = i / SR;
    if (i % 32 === 0) lp.set(180 + 900 * Math.exp(-t * 9), 1.1);
    ph += f / SR; ph2 += (f * 0.5) / SR;
    const saw = 2 * (ph % 1) - 1, sub = Math.sin(2 * Math.PI * ph2);
    const env = Math.min(1, i / 200) * Math.min(1, (n - i) / 400);
    buf[at + i] += g * (lp.run(saw) * 0.7 + sub * 0.5) * env;
  }
}
function padChord(bufL, bufR, at, dur, notes, g, cutoff = 1400) {
  const n = Math.round(SR * dur);
  const lpL = new Biquad('lp'), lpR = new Biquad('lp'); lpL.set(cutoff, 0.7); lpR.set(cutoff, 0.7);
  const voices = notes.flatMap((m) => [-0.09, 0.0, 0.08].map((d) => ({ f: mtof(m + d), ph: R0() })));
  for (let i = 0; i < n && at + i < bufL.length; i++) {
    const t = i / SR;
    const env = Math.min(1, t / 0.35) * Math.min(1, (dur - t) / 0.4);
    let l = 0, r = 0;
    voices.forEach((v, k) => { v.ph += v.f / SR; const s = 2 * (v.ph % 1) - 1; if (k % 2) l += s; else r += s; });
    bufL[at + i] += g * lpL.run(l) * env / voices.length * 2;
    bufR[at + i] += g * lpR.run(r) * env / voices.length * 2;
  }
}
function pluck(buf, at, midi, g) {
  const f = mtof(midi), n = Math.round(SR * 0.35);
  let ph = 0;
  for (let i = 0; i < n && at + i < buf.length; i++) {
    ph += f / SR;
    const tri = 1 - 4 * Math.abs((ph % 1) - 0.5);
    buf[at + i] += g * (tri * 0.7 + Math.sin(2 * Math.PI * ph * 2) * 0.3) * Math.exp(-(i / SR) * 11);
  }
}

// ---------- sound effects ----------
function sfx(type, buf, at, g, r) {
  if (type === 'whoosh') {
    const n = Math.round(SR * 0.55), bp = new Biquad('bp');
    for (let i = 0; i < n; i++) {
      const j = at - Math.round(n * 0.6) + i; if (j < 0 || j >= buf.length) continue;
      const t = i / n;
      if (i % 32 === 0) bp.set(300 + 3800 * Math.sin(Math.PI * t) ** 2, 1.4);
      const env = Math.sin(Math.PI * Math.min(1, t * 1.15)) ** 2;
      buf[j] += g * bp.run(r() * 2 - 1) * env * 3.0;
    }
  } else if (type === 'hit') {
    const n = Math.round(SR * 1.2);
    let ph = 0;
    const lp = new Biquad('lp'); lp.set(2500, 0.7);
    for (let i = 0; i < n && at + i < buf.length; i++) {
      const t = i / SR, f = 32 + 70 * Math.exp(-t * 14);
      ph += (2 * Math.PI * f) / SR;
      buf[at + i] += g * (Math.sin(ph) * Math.exp(-t * 3.2) * 1.1 + lp.run(r() * 2 - 1) * Math.exp(-t * 16) * 0.6);
    }
  } else if (type === 'pop') {
    const n = Math.round(SR * 0.09);
    let ph = 0;
    for (let i = 0; i < n && at + i < buf.length; i++) {
      const t = i / SR; ph += (2 * Math.PI * (520 + 900 * Math.exp(-t * 60))) / SR;
      buf[at + i] += g * Math.sin(ph) * Math.exp(-t * 45) * 0.8;
    }
  } else if (type === 'tick') {
    const n = Math.round(SR * 0.025), hp = new Biquad('bp'); hp.set(3200 + r() * 1500, 2);
    for (let i = 0; i < n && at + i < buf.length; i++) buf[at + i] += g * (hp.run(r() * 2 - 1) * 2.5 + Math.sin(i * 0.5) * 0.2) * Math.exp(-i / (SR * 0.004));
  } else if (type === 'riser') {
    // reversed swell that ends at `at`
    const n = Math.round(SR * 1.4), bp = new Biquad('bp');
    for (let i = 0; i < n; i++) {
      const j = at - n + i; if (j < 0) continue;
      const t = i / n; if (i % 32 === 0) bp.set(400 + 5000 * t * t, 2);
      buf[j] += g * bp.run(r() * 2 - 1) * t * t * 2.0;
    }
  }
}

// music arrangement per scene: how full the band is (0 silent .. 3 full)
const DENSITY = { hook: 1, name: 3, blocks: 2, assemble: 3, multiply: 3, timeline: 3, wireframe: 2, question: 1, wall: 2, reveal: 3, fall: 3, prompt: 1 };

function music(tl, spec) {
  R0 = rng((spec.music && spec.music.seed) || 7);
  const m = spec.music || {};
  const bpm = m.bpm || 123, beat = 60 / bpm, r = rng(m.seed || 7);
  const root = 36 + ((m.root ?? 2) % 12); // bass octave
  const minor = (m.mode || 'minor') === 'minor';
  const progs = minor ? [[0, 8, 3, 10], [0, 5, 8, 7], [0, 3, 8, 10], [0, 10, 8, 7]] : [[0, 7, 9, 5], [0, 5, 7, 5], [0, 9, 5, 7]];
  const prog = progs[Math.floor(r() * progs.length)];
  const triad = (d) => (minor ? [0, 3, 7] : [0, 4, 7]).map((x) => x + d);
  const n = Math.ceil(tl.duration * SR);
  const L = new Float32Array(n), R = new Float32Array(n), drums = new Float32Array(n), bass = new Float32Array(n), lead = new Float32Array(n);
  const reveal = tl.beats.find((b) => b.scene === 'reveal');
  const densityAt = (t) => { let d = 1; for (const b of tl.beats) if (t >= b.t0) d = DENSITY[b.scene] ?? 2; return d; };
  const bars = Math.ceil(tl.duration / (beat * 4));
  const arp = [0, 7, 12, 7, 3, 7, 12, 15].map((x) => (minor ? x : x === 3 ? 4 : x === 15 ? 16 : x));
  for (let bar = 0; bar < bars; bar++) {
    const deg = prog[bar % 4];
    const tb = bar * 4 * beat;
    const dens = densityAt(tb + 0.01);
    padChord(L, R, Math.round(tb * SR), beat * 4 + 0.3, triad(deg).map((x) => x + root + 24), dens >= 2 ? 0.16 : 0.2, dens >= 3 ? 2200 : 1100);
    for (let b = 0; b < 4; b++) {
      const t = tb + b * beat, at = Math.round(t * SR);
      const d = densityAt(t);
      if (d >= 2) kick(drums, at, 0.9);
      if (d >= 3 && (b === 1 || b === 3)) clap(drums, at, 0.35, r);
      for (let s = 0; s < 2; s++) if (d >= 2) hat(drums, at + Math.round(s * beat * SR / 2), s ? 0.16 : 0.08, r, d >= 3 && s === 1 && b === 3);
      if (d >= 2) for (let s = 0; s < 2; s++) bassNote(bass, at + Math.round(s * beat * SR / 2), beat / 2 - 0.02, root + deg + (s && d >= 3 ? 12 : 0), 0.42);
      if (d >= 1) for (let s = 0; s < 4; s++) if (d >= 3 || s % 2 === 0) pluck(lead, at + Math.round(s * beat * SR / 4), root + 36 + deg + arp[(b * 4 + s) % 8], d >= 3 ? 0.11 : 0.08);
    }
  }
  // sidechain pump from the kick grid + mix
  const out = [new Float32Array(n), new Float32Array(n)];
  for (let i = 0; i < n; i++) {
    const t = i / SR, ph = (t % beat) / beat;
    const pump = densityAt(t) >= 2 ? 0.55 + 0.45 * Math.min(1, ph * 3.2) : 1;
    const c = (bass[i] + lead[i] * 0.9) * pump;
    out[0][i] = L[i] * pump + c + drums[i] * 0.9 + lead[i] * 0.15;
    out[1][i] = R[i] * pump + c + drums[i] * 0.9 - lead[i] * 0.15;
  }
  // automation: drop almost to silence just before the reveal, back in on the reveal
  if (reveal) {
    const a = reveal.t0 - 1.4, b = reveal.t0 - 0.05;
    for (let i = Math.max(0, Math.round(a * SR)); i < Math.min(n, Math.round(reveal.t0 * SR)); i++) {
      const t = i / SR, k = Math.min(1, (t - a) / (b - a));
      const g = t > b ? dbToGain(-40) : dbToGain(-40 * Math.min(1, k * 1.4));
      out[0][i] *= g; out[1][i] *= g;
    }
  }
  // fade in/out
  for (let i = 0; i < n; i++) { const t = i / SR; const g = Math.min(1, t / 0.4) * Math.min(1, (tl.duration - t) / 1.2); out[0][i] *= g; out[1][i] *= g; }
  return { out, reveal, beat };
}

function readWavFloat(file) {
  const raw = execFileSync('ffmpeg', ['-v', 'error', '-i', file, '-ac', '1', '-ar', String(SR), '-f', 'f32le', '-'], { maxBuffer: 1 << 30 });
  return new Float32Array(raw.buffer, raw.byteOffset, raw.length / 4);
}

// returns path of the final normalised stereo wav
function mixAudio(tl, spec, events, workDir) {
  const n = Math.ceil(tl.duration * SR);
  const vf = path.join(workDir, 'voice.wav');
  writeWav(vf, tl.voice.samples, tl.voice.sr);
  const voice = readWavFloat(vf).slice(0, n);
  const { out: mus, reveal } = music(tl, spec);
  // sidechain: duck music under the voice (attack 25 ms, release 300 ms)
  const env = new Float32Array(n);
  let e = 0;
  const att = Math.exp(-1 / (SR * 0.025)), rel = Math.exp(-1 / (SR * 0.3));
  for (let i = 0; i < n; i++) { const x = Math.abs(voice[i] || 0); e = x > e ? att * e + (1 - att) * x : rel * e + (1 - rel) * x; env[i] = e; }
  let vpk = 0; for (let i = 0; i < n; i++) vpk = Math.max(vpk, env[i]);
  const fx = new Float32Array(n), r = rng(11);
  const evs = [...events];
  if (reveal) evs.push({ t: reveal.t0 - 0.02, type: 'riser', gain: 0.5 }, { t: reveal.t0 + 0.02, type: 'hit', gain: 1.1 });
  for (const ev of evs) sfx(ev.type, fx, Math.round(ev.t * SR), (ev.gain ?? 1) * ({ whoosh: 0.32, hit: 0.75, pop: 0.35, tick: 0.25, riser: 0.4 }[ev.type] || 0.3), r);
  const L = new Float32Array(n), Rr = new Float32Array(n);
  const vg = 1.0 / Math.max(vpk * 2.2, 1e-3) * 0.45;
  for (let i = 0; i < n; i++) {
    const duck = dbToGain(-11 * Math.min(1, env[i] / (vpk * 0.25)));
    const v = (voice[i] || 0) * vg;
    const f = fx[i] * 0.8 * dbToGain(-14 * Math.min(1, env[i] / (vpk * 0.15))); // effects step back while someone speaks, or they hide word endings
    L[i] = v + mus[0][i] * 0.22 * duck + f;
    Rr[i] = v + mus[1][i] * 0.22 * duck + f;
  }
  const inter = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) { inter[2 * i] = L[i]; inter[2 * i + 1] = Rr[i]; }
  const mixf = path.join(workDir, 'mix.wav');
  writeFloatWav(mixf, inter, SR, 2);
  // loudness: gain + 4x-oversampled peak limiter (true-peak safe), repeated until -14 LUFS +/- 0.2
  const final = path.join(workDir, 'audio.wav');
  let gain = 0;
  for (let k = 0; k < 4; k++) {
    const af = `volume=${gain.toFixed(2)}dB,aresample=192000,alimiter=limit=${dbToGain(-1.8).toFixed(4)}:attack=1:release=60:level=false,aresample=48000`;
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', mixf, '-af', af, '-c:a', 'pcm_s16le', final]);
    const m = measureLoudness(final);
    if (k === 0 && !isFinite(m.I)) break;
    if (Math.abs(m.I + 14) < 0.2 && m.TP < -1.0) break;
    gain += -14 - m.I;
  }
  return final;
}

function writeFloatWav(file, samples, sr, ch) {
  const b = Buffer.alloc(44 + samples.length * 4);
  b.write('RIFF', 0); b.writeUInt32LE(36 + samples.length * 4, 4); b.write('WAVEfmt ', 8);
  b.writeUInt32LE(16, 16); b.writeUInt16LE(3, 20); b.writeUInt16LE(ch, 22); b.writeUInt32LE(sr, 24);
  b.writeUInt32LE(sr * 4 * ch, 28); b.writeUInt16LE(4 * ch, 32); b.writeUInt16LE(32, 34);
  b.write('data', 36); b.writeUInt32LE(samples.length * 4, 40);
  Buffer.from(samples.buffer, samples.byteOffset, samples.length * 4).copy(b, 44);
  fs.writeFileSync(file, b);
}

function measureLoudness(file) {
  const e = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-af', 'ebur128=peak=true', '-f', 'null', '-'], { encoding: 'utf8' }).stderr;
  const sum = e.slice(e.lastIndexOf('Summary:'));
  return { I: parseFloat(sum.match(/I:\s+(-?[\d.]+) LUFS/)[1]), TP: parseFloat(sum.match(/Peak:\s+(-?[\d.]+|-inf) dBFS/)[1]) };
}

module.exports = { mixAudio, measureLoudness };
