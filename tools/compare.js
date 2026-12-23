#!/usr/bin/env node
// Cross-idea check: every idea must have its own content. Fails when two ideas share a sentence or on-screen text,
// a hero object, the same scene order, or near-identical frames; or when text from the reference video appears.
// usage: node tools/compare.js [ideas/a.json ideas/b.json ...]   (default: every ideas/*.json)
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

const ROOT = path.join(__dirname, '..');
// text seen in the reference video (it belongs to its creator; none of it may be reused)
const REFERENCE = ['opus 5.6', 'opus', 'so how good is it really', 'no templates', 'no after effects', 'just a prompt', 'every word lands all on the beat', 'ux'];

const norm = (s) => String(s).toLowerCase().replace(/\*/g, '').replace(/[\u064B-\u0652\u0670]/g, '').replace(/[^\p{L}\p{N}\s]/gu, ' ').replace(/\s+/g, ' ').trim();

// every string that is spoken or drawn: lines, code, screens, design, items, prompt, title, handle, chapter labels
function texts(spec) {
  const out = [spec.title, spec.handle, ...(spec.screens || [])];
  const d = spec.design || {};
  out.push(d.heading, d.button, ...(d.rows || []), ...(d.tiles || []));
  for (const b of spec.beats) {
    out.push(b.chapter, b.prompt, ...(b.code || []), ...(b.items || []));
    for (const l of b.lines) out.push(l.text);
  }
  return out.filter(Boolean).map((t) => ({ raw: t, n: norm(t) })).filter((t) => t.n);
}

const { isLegacy } = require('../src/spec');
const { sameMusic, repeats, last3 } = require('./music');
const film = (spec) => spec.versionOf || spec.name;
const heroSig = (spec) => (spec.hero.parts || []).map((p) => [p.kind, ...[p.r, p.h, p.tube, ...(p.size || [])].filter((v) => v != null).map((v) => Math.round(v * 10))].join(':')).sort();
function jaccard(a, b) {
  const m = new Map(); a.forEach((x) => m.set(x, (m.get(x) || 0) + 1));
  if (!a.length || !b.length) return 0;
  let inter = 0; b.forEach((x) => { if (m.get(x) > 0) { inter++; m.set(x, m.get(x) - 1); } });
  return inter / (a.length + b.length - inter);
}

// python functions of an idea file, as sets of their longer lines: a whole scene must never be reused
function functions(spec) {
  const f = path.join(ROOT, 'ideas', `${film(spec)}.py`), out = new Map(); if (!fs.existsSync(f)) return out;
  for (const part of fs.readFileSync(f, 'utf8').split(/^(?=def )/m).slice(1)) { const L = new Set(part.split('\n').slice(1).map((l) => l.trim()).filter((l) => l.length > 25 && !l.startsWith('#') && !l.startsWith('"'))); if (L.size >= 4) out.set(part.match(/^def (\w+)/)[1], L); }
  return out;
}
const copied = (a, b) => [...a].filter((l) => b.has(l)).length / Math.min(a.size, b.size);

// 64-bit difference hashes of one frame per second
function frameHashes(video) {
  const raw = execFileSync('ffmpeg', ['-v', 'error', '-i', video, '-vf', 'fps=1,scale=9:8:flags=area,format=gray', '-f', 'rawvideo', '-'], { maxBuffer: 1 << 26 });
  const hs = [];
  for (let o = 0; o + 72 <= raw.length; o += 72) {
    let bits = '';
    for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) bits += raw[o + y * 9 + x] > raw[o + y * 9 + x + 1] ? '1' : '0';
    hs.push(bits);
  }
  return hs;
}
const hamming = (a, b) => { let d = 0; for (let i = 0; i < a.length; i++) d += a[i] !== b[i]; return d; };

function compare(files) {
  const ideas = files.map((f) => {
    const spec = JSON.parse(fs.readFileSync(f, 'utf8'));
    const video = [`out/${spec.name}.mp4`, `out/${spec.name}.draft.mp4`].map((v) => path.join(ROOT, v)).find((v) => fs.existsSync(v));
    return { spec, t: texts(spec), sig: heroSig(spec), order: spec.beats.map((b) => b.scene).join(' > '), video };
  });
  const fails = [];
  for (const a of ideas) for (const t of a.t) {
    const hit = REFERENCE.find((r) => t.n === r || (r.split(' ').length > 1 && t.n.includes(r)));
    if (hit) fails.push(`${a.spec.name}: "${t.raw}" is text from the reference video`);
  }
  for (let i = 0; i < ideas.length; i++) for (let j = i + 1; j < ideas.length; j++) {
    const A = ideas[i], B = ideas[j], pair = `${A.spec.name} / ${B.spec.name}`;
    if (film(A.spec) === film(B.spec)) continue; // the same film in another language shares its pictures on purpose
    const bt = new Map(B.t.map((t) => [t.n, t.raw]));
    for (const t of A.t) if (bt.has(t.n)) fails.push(`${pair}: both show "${t.raw}"`);
    if (norm(A.spec.hero.object) === norm(B.spec.hero.object)) fails.push(`${pair}: same hero object "${A.spec.hero.object}"`);
    const sim = jaccard(A.sig, B.sig);
    if (sim >= 0.5) fails.push(`${pair}: hero shapes ${Math.round(sim * 100)}% identical`);
    if (!isLegacy(A.spec) || !isLegacy(B.spec)) {
      const music = sameMusic(A.spec, B.spec); if (music) fails.push(`${pair}: ${music}`);
      for (const [f, a] of functions(A.spec)) for (const [g, b] of functions(B.spec)) { const s = copied(a, b); if (s > 0.4) fails.push(`${pair}: scene code ${f}() is ${Math.round(s * 100)}% copied from ${g}(); shared parts belong in cycles/, scenes are new`); }
    }
    if (A.order === B.order) fails.push(`${pair}: same scene order (${A.order})`);
    if (A.video && B.video) {
      const ha = frameHashes(A.video), hb = frameHashes(B.video);
      let close = 0, ex = '';
      ha.forEach((h, s) => hb.forEach((g, u) => { if (hamming(h, g) <= 3) { close++; if (!ex) ex = `${s}s~${u}s`; } }));
      if (close) fails.push(`${pair}: ${close} near-identical frame pairs (first ${ex})`);
    }
  }
  // variety against the last 3 films is a wish: it is shown, it never fails
  const notes = ideas.filter((x) => !isLegacy(x.spec)).flatMap((x) => repeats(x.spec, last3(x.spec, ideas.map((y) => y.spec))).map((n) => `${x.spec.name}: music repeats a recent film, change it if the mood allows. ${n}`));
  return { notes, ideas: ideas.map((x) => ({ name: x.spec.name, hero: x.spec.hero.object, order: x.order, video: x.video && path.relative(ROOT, x.video) })), fails };
}

if (require.main === module) {
  // self-check: identical specs must fail on text, hero and order
  const dir = fs.mkdtempSync(path.join(require('os').tmpdir(), 'cmp-'));
  const s = { name: 'zz-a', title: 'Zed', music: { bpm: 100, root: 1, mode: 'major' }, hero: { object: 'cube', parts: [{ kind: 'box', size: [1, 1, 1] }] }, beats: [{ scene: 'hook', chapter: 'Go', lines: [{ text: 'Hello there' }] }] };
  fs.writeFileSync(`${dir}/a.json`, JSON.stringify(s)); fs.writeFileSync(`${dir}/b.json`, JSON.stringify({ ...s, name: 'zz-b' }));
  const self = compare([`${dir}/a.json`, `${dir}/b.json`]).fails;
  if (!(self.some((f) => /both show/.test(f)) && self.some((f) => /hero object/.test(f)) && self.some((f) => /scene order/.test(f)) && self.some((f) => /same music/.test(f)))) { console.error('compare self-check failed', self); process.exit(2); }

  const args = process.argv.slice(2);
  const files = args.length ? args : fs.readdirSync(path.join(ROOT, 'ideas')).filter((f) => f.endsWith('.json')).map((f) => path.join(ROOT, 'ideas', f));
  const r = compare(files);
  for (const x of r.ideas) console.log(`  ${x.name.padEnd(16)} hero: ${x.hero}\n  ${''.padEnd(16)} scenes: ${x.order}\n  ${''.padEnd(16)} video: ${x.video || '(not rendered)'}`);
  r.notes.forEach((n) => console.log('NOTE  ' + n));
  if (r.fails.length) { r.fails.forEach((f) => console.log('FAIL  ' + f)); process.exit(1); }
  console.log(`PASS  ${r.ideas.length} ideas share no sentence, text, hero object, scene order or frame`);
}

module.exports = { compare };
