// When is the music of two ideas the same? Only when everything that makes it recognisable is shared, or when the melody is.
// Keys (24) and tempos (about 12 that sound different) run out after a few films, so sharing one of them is never a fault.
// usage: npm run -s music            the music of the last 3 films and what they have not used
//        node tools/music.js --test  40 generated ideas: nothing may be blocked without a real reason
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { melody } = require('../src/audio');
const { MUSIC } = require('../src/spec');

const ROOT = path.join(__dirname, '..');
const SAME_MELODY = 0.8; // unrelated melodies reach 0.67 at most (180,000 pairs); with 2 of 16 notes changed a melody still scores 0.86
const KEYS = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
const film = (s) => s.versionOf || s.name;
const parts = ({ music: m = {} }) => ({ key: `${KEYS[m.root ?? 2]} ${m.mode || 'minor'}`, tempo: m.bpm || 123, instruments: [m.lead || 'pluck', m.bass || 'drive', m.pad || 'warm'].join(' + '), rhythm: m.drums || 'four' });
const near = (k, a, b) => (k === 'tempo' ? Math.abs(a.tempo - b.tempo) < 3 : a[k] === b[k]);
const likeness = (a, b) => { const p = melody(a), q = melody(b); let all = 0, same = 0; p.forEach((x, i) => { if (x !== null || q[i] !== null) { all++; if (x === q[i]) same++; } }); return same / all; };

// the reason why two ideas have the same music, or null
function sameMusic(a, b) {
  const p = parts(a), q = parts(b), s = likeness(a, b);
  if (Object.keys(p).every((k) => near(k, p, q))) return `same music: ${p.key}, ${p.tempo}/${q.tempo} bpm, ${p.instruments}, ${p.rhythm} rhythm`;
  return s >= SAME_MELODY ? `nearly the same melody (${Math.round(s * 100)}% of the notes)` : null;
}

// a wish, never a failure: what an idea repeats from the films before it
function repeats(spec, before) {
  const p = parts(spec);
  return before.flatMap((o) => { const q = parts(o), k = Object.keys(p).filter((x) => near(x, p, q)); return k.length >= 2 ? [`${film(o)}: same ${k.map((x) => `${x} (${p[x]})`).join(', ')}`] : []; });
}

// newest film first: by the commit that added it, a film not committed yet is the newest; one entry per film
function films(specs) {
  const added = {}; let t = 0;
  try { for (const l of execFileSync('git', ['log', '--diff-filter=A', '--format=%ct', '--name-only', '--', 'ideas/*.json'], { cwd: ROOT, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).split('\n')) if (/^\d+$/.test(l)) t = +l; else if (l) added[path.basename(l, '.json')] = t; } catch { /* no git: names only */ }
  const seen = new Set();
  return [...specs].sort((a, b) => (added[b.name] ?? Infinity) - (added[a.name] ?? Infinity) || 0).filter((s) => !seen.has(film(s)) && seen.add(film(s)));
}
const last3 = (spec, specs) => { const f = films(specs), i = f.findIndex((s) => film(s) === film(spec)); return f.slice(i + 1).slice(0, 3); };
const readAll = () => fs.readdirSync(path.join(ROOT, 'ideas')).filter((f) => f.endsWith('.json')).map((f) => JSON.parse(fs.readFileSync(path.join(ROOT, 'ideas', f))));

module.exports = { sameMusic, repeats, last3 };

function test() {
  const assert = require('assert'); let x = 12345; const r = () => (x = (x * 16807) % 2147483647) / 2147483647, pick = (a) => a[Math.floor(r() * a.length)];
  // like real authors: everyone picks from the same few seeds, and most tempos sit between 100 and 120
  const make = (i) => ({ name: `idea-${i + 1}`, music: { bpm: r() < 0.7 ? 100 + Math.floor(r() * 21) : 95 + Math.floor(r() * 36), root: Math.floor(r() * 12), mode: pick(['major', 'minor']), seed: pick([1, 3, 7, 7, 11, 42]), ...Object.fromEntries(Object.entries(MUSIC).map(([k, v]) => [k, pick(v)])) } });
  const made = [], blocked = [], oldRule = new Set(); let wishes = 0;
  for (let i = 0; i < 40; i++) {
    const s = make(i), p = parts(s);
    for (const o of made) { const why = sameMusic(s, o), q = parts(o); if (why) blocked.push(`${s.name} / ${o.name}: ${why}`); if (p.key === q.key || near('tempo', p, q) || (s.music.lead === o.music.lead && p.rhythm === q.rhythm)) oldRule.add(s.name); }
    if (repeats(s, made.slice(-3)).length) wishes++;
    console.log(`${s.name.padEnd(8)} ${p.key.padEnd(8)} ${p.tempo} bpm  ${p.instruments.padEnd(24)} ${p.rhythm.padEnd(8)} seed ${String(s.music.seed).padEnd(3)} closest melody ${made.length ? Math.round(Math.max(...made.map((o) => likeness(s, o))) * 100) + '%' : '-'}  ${blocked.some((b) => b.startsWith(`${s.name} /`)) ? 'BLOCKED' : 'ok'}`);
    made.push(s);
  }
  console.log(`\n40 ideas, ${(40 * 39) / 2} pairs: ${blocked.length} blocked (the old rule would have blocked ${oldRule.size} of the 40); ${wishes} got a note about the last 3 films`);
  blocked.forEach((b) => console.log('  ' + b));
  assert.equal(blocked.length, 0, 'an idea was blocked: read the reason above');
  // real reasons must still be caught
  const a = make(0), m = a.music, but = (o, name = 'other') => ({ name, music: { ...m, ...o } });
  assert.match(sameMusic(a, but({ bpm: m.bpm + 2, seed: 999 })), /same music/); // everything shared, another melody
  assert.match(sameMusic(a, { ...but({ root: (m.root + 5) % 12, bpm: 128, drums: m.drums === 'half' ? 'hand' : 'half', lead: m.lead === 'bell' ? 'keys' : 'bell' }), versionOf: a.name }), /same melody/); // the same tune in another dress
  for (const o of [{ root: (m.root + 1) % 12 }, { bpm: m.bpm + 3 }, { drums: m.drums === 'half' ? 'hand' : 'half' }, { lead: m.lead === 'bell' ? 'keys' : 'bell' }, { bass: m.bass === 'long' ? 'walk' : 'long' }]) assert.equal(sameMusic(a, but(o)), null, `one difference is enough: ${JSON.stringify(o)}`);
  console.log('music rule ok: copies and copied melodies are caught, one real difference is enough');
}

if (require.main === module) {
  if (process.argv.includes('--test')) test();
  else {
    const f = films(readAll()).slice(0, 3); console.log('last 3 films, newest first:');
    for (const s of f) { const p = parts(s); console.log(`  ${film(s).padEnd(16)} ${p.key}, ${p.tempo} bpm, ${p.instruments}, ${p.rhythm} rhythm`); }
    for (const [k, all] of Object.entries(MUSIC)) console.log(`not used lately, ${k}: ${all.filter((v) => !f.some((s) => (s.music[k] || { lead: 'pluck', drums: 'four', bass: 'drive', pad: 'warm' }[k]) === v)).join(', ')}`);
  }
}
