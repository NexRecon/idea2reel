// Self-tests of the sound parts: every material sounds different, starts on time, and every music style is its own.
const assert = require('assert');
const { HIT, strike } = require('../src/materials');
const { music, sfx } = require('../src/audio');
const { MUSIC, JOIN_SOUND } = require('../src/spec');

const SR = 48000, rnd = () => { let s = 5; return () => ((s = (s * 16807) % 2147483647) / 2147483647); };
const onset = (b, from) => { const pk = b.reduce((m, x) => Math.max(m, Math.abs(x)), 0); let i = from; while (Math.abs(b[i]) < pk * 0.2) i++; return (i - from) / SR; };
const colour = (b) => { let z = 0, e = 0; for (let i = 1; i < b.length; i++) { z += Math.abs(b[i] - b[i - 1]); e += Math.abs(b[i]); } return z / e; }; // brightness
const seen = [];
for (const k of Object.keys(HIT)) {
  const b = new Float32Array(SR * 1.5); strike(k, b, 4800, 1, 1, rnd(), SR);
  assert(b.every(Number.isFinite) && b.some((x) => Math.abs(x) > 0.05), `${k} is silent or broken`);
  assert(onset(b, 4800) < 0.04, `${k} starts ${onset(b, 4800)} s late (40 ms allowed)`);
  const len = b.reduce((m, x, i) => (Math.abs(x) > 0.02 ? i : m), 0) / SR;
  seen.push([k, colour(b), len]);
}
for (let i = 0; i < seen.length; i++) for (let j = i + 1; j < seen.length; j++) assert(Math.abs(Math.log(seen[i][1] / seen[j][1])) > 0.03 || Math.abs(seen[i][2] - seen[j][2]) > 0.03, `${seen[i][0]} and ${seen[j][0]} sound alike`);
for (const k of Object.values(JOIN_SOUND)) { const b = new Float32Array(SR * 2); sfx(k, b, SR, 1, rnd()); assert(b.some((x) => Math.abs(x) > 0.05), `${k} is silent`); }
{ const a = new Float32Array(SR), b = new Float32Array(SR), r = rnd(); strike('wood', a, 0, 1, 1, r, SR); strike('wood', b, 0, 1, 1, r, SR); assert(a.some((x, i) => Math.abs(x - b[i]) > 0.05), 'two knocks in a row are identical'); }
const tl = { duration: 6, beats: [{ scene: 'a', energy: 3, t0: 0 }, { scene: 'b', energy: 3, reveal: true, t0: 4 }] };
const mix = (o) => music(tl, { music: { bpm: 110, root: 3, mode: 'major', seed: 4, lead: 'bell', drums: 'half', bass: 'long', pad: 'warm', ...o } }).out[0];
const ref = mix({}), rms = (b, a, z) => Math.sqrt(b.slice(a * SR, z * SR).reduce((s, x) => s + x * x, 0) / ((z - a) * SR));
for (const [k, all] of Object.entries(MUSIC)) for (const v of all) { const b = mix({ [k]: v }); assert(b.every(Number.isFinite), `${k} ${v} broken`); if (!['bell', 'half', 'long', 'warm'].includes(v)) assert(rms(b.map((x, i) => x - ref[i]), 1, 2.4) > 0.01, `${k} ${v} changes nothing`); }
assert(rms(ref, 3.93, 3.99) < 0.05 * rms(ref, 1, 2.4), 'the music does not fall silent before the reveal');
console.log(`sound ok: ${seen.length} materials, ${Object.values(MUSIC).flat().length} music parts`);
