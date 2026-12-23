// The measurable part of QUALITY.md for new ideas. Limits come from real footage: plain cuts, empty joins and the frozen shot of
// earlier films fall below them (see PROGRESS.md). Each check here is a mistake that was once made and fixed.
const FPS = 30;
const LIMIT = { newThing: 0.8, hook: 3, joinDetail: 15, moveBeforeCut: 0.5, hold: 0.3, contrast: 4.5, logo: 1.5, voice: 8, drop: 20, width: [0.55, 0.8] };

function quality({ raw, S, tl, rep, mix, check }) {
  const N = Math.floor(raw.length / S), px = (i) => raw.subarray(i * S, i * S + S), beats = tl.beats;
  const detail = (i) => { let m = 0, q = 0; for (const x of px(i)) { m += x; q += x * x; } m /= S; return Math.sqrt(Math.max(0, q / S - m * m)); };
  const move = (i, j) => { const a = px(i), b = px(j); let d = 0; for (let k = 0; k < S; k++) d += Math.abs(a[k] - b[k]); return d / S; };
  const list = (a, n = 5) => a.slice(0, n).join('; ') + (a.length > n ? ` and ${a.length - n} more` : '');

  // pacing: a short hook, varied chapters, something new at least every 0.8 s
  const words = tl.lines.flatMap((l) => l.words), hookEnd = beats[0].lines.at(-1).t1, len = beats.map((b) => b.t1 - b.t0);
  const news = [0, ...words.map((w) => w.t), ...rep.events.map((e) => e.t), ...(rep.marks || []), ...beats.map((b) => b.t0), tl.duration].filter((t) => t >= 0 && t <= tl.duration).sort((a, b) => a - b);
  const gaps = news.slice(1).map((t, i) => [news[i], t - news[i]]).filter(([, g]) => g > LIMIT.newThing + 1e-6);
  const spread = Math.max(...len) - Math.min(...len);
  const closing = tl.lines.at(-1).noCaption || rep.boxes.at(-1)?.boxes.some((b) => b.kind === 'caption'); // the call to action is the last thing to read
  check('pacing', hookEnd <= LIMIT.hook && !gaps.length && spread >= 1 && closing, `last words on screen at the end: ${closing ? 'yes' : 'NO'}; hook ends ${hookEnd.toFixed(2)} s (max ${LIMIT.hook}); chapters ${Math.min(...len).toFixed(1)}-${Math.max(...len).toFixed(1)} s (must differ by 1 s or more); quiet gaps over ${LIMIT.newThing} s: ${gaps.length}${gaps.length ? ' (' + list(gaps.map(([t, g]) => `${g.toFixed(2)} s from ${t.toFixed(2)}`)) + ')' : ''}`);

  // joins: still moving when the cut comes, and no empty background in the 5 frames around it
  const still = [], empty = [];
  beats.slice(1).forEach((b, i) => {
    const c = Math.ceil(b.t0 * FPS - 1e-6), tag = `${beats[i].scene}>${b.scene}`;
    const m = Math.max(move(c - 3, c - 2), move(c - 2, c - 1)); if (m < LIMIT.moveBeforeCut) still.push(`${tag} ${m.toFixed(2)}`);
    const d = [-2, -1, 0, 1, 2].map((k) => detail(c + k)), lo = Math.min(...d); if (lo < LIMIT.joinDetail) empty.push(`${tag} ${lo.toFixed(0)} at ${((c - 2 + d.indexOf(lo)) / FPS).toFixed(2)} s`);
  });
  check('joins', !still.length && !empty.length, `${beats.length - 1} joins; not moving at the cut (< ${LIMIT.moveBeforeCut}): ${still.length} ${list(still)}; empty picture near the cut (contrast < ${LIMIT.joinDetail}): ${empty.length} ${list(empty)}`);

  // no shot holds still (measured on a small averaged picture, so render grain cannot hide a freeze)
  const held = []; for (let i = 0; i + 6 < N; i++) if (move(i, i + 6) < LIMIT.hold) held.push((i / FPS).toFixed(2));
  check('movement', !held.length, `frames that barely change within 0.2 s: ${held.length}${held.length ? ' (from ' + list(held) + ' s)' : ''}`);

  // captions against what is really behind them; logo hold
  const low = rep.boxes.flatMap((f) => f.boxes.filter((b) => b.contrast < LIMIT.contrast).map((b) => `${b.contrast.toFixed(1)} at ${(f.f / FPS).toFixed(2)} s`));
  check('contrast', !low.length, `caption or label frames below ${LIMIT.contrast}:1: ${low.length} ${list(low, 3)}`);
  // the same words in 3D and in the caption at once: one of them is too much
  const plain = (s) => (s || '').toLowerCase().replace(/[^\p{L}\p{N} ]/gu, '').trim(), twice = new Set();
  for (const f of rep.boxes) { const c = f.boxes.find((b) => b.kind === 'caption'); if (c) for (const b of f.boxes) if (plain(b.words) && plain(tl.lines[c.line]?.words.slice(0, c.visibleWords).map((w) => w.text).join(' ')).includes(plain(b.words))) twice.add(b.words); }
  check('twice', !twice.size, `words shown in 3D and in the caption at the same time: ${[...twice].join(', ') || 'none'}${twice.size ? ' (give that line "noCaption": true)' : ''}`);
  const runs = []; let run = 0; for (const f of [...rep.boxes, { boxes: [] }]) { if (f.boxes.some((b) => b.label === 'logo')) run++; else if (run) { runs.push(run / FPS); run = 0; } }
  if (runs.length) check('logo', runs.every((r) => r >= LIMIT.logo), `logo held for ${runs.map((r) => r.toFixed(2)).join(', ')} s (min ${LIMIT.logo})`);

  // craft of each scene, measured in Blender
  const weak = [];
  for (const c of rep.craft) {
    const p = []; const w = c.width;
    if (!w.some((x) => x >= LIMIT.width[0] && x <= LIMIT.width[1])) p.push(`subject ${w.map((x) => Math.round(x * 100)).join('/')}% of the width (55-80)`);
    if (c.materials.length < 3) p.push(`only ${c.materials.length} kinds of material (${c.materials.join(', ')})`);
    if (!c.foreground) p.push('no foreground'); if (!c.background) p.push('nothing behind the subject'); if (!c.lower) p.push('empty lower quarter');
    if (c.grown.length) p.push(`solid things grow from nothing: ${c.grown.join(', ')}`); if (c.emptyJoin.length) p.push(`no object in the picture on its ${c.emptyJoin.join(' and ')} frame`);
    if (c.lights < 3) p.push(`${c.lights} lights`); if (c.bare.length) p.push(`sharp boxes: ${c.bare.join(', ')}`);
    if (p.length) weak.push(`${c.scene}: ${p.join(', ')}`);
  }
  check('craft', !weak.length, `${rep.craft.length - weak.length}/${rep.craft.length} scenes pass${weak.length ? '; ' + weak.join(' | ') : ''}`);

  // sound: the voice above the music, every scene heard, enough different sounds
  const kinds = new Set(mix.events.map((e) => e.type)), mute = beats.filter((b) => !rep.events.some((e) => e.t >= b.t0 && e.t < b.t1)).map((b) => b.scene);
  const seq = [...mix.events].filter((e) => e.type !== 'riser').sort((a, b) => a.t - b.t), triple = seq.filter((e, i) => i > 1 && seq[i - 1].type === e.type && seq[i - 2].type === e.type).map((e) => `${e.type} at ${e.t.toFixed(2)} s`);
  check('sound', mix.voiceOverMusic >= LIMIT.voice && !triple.length && mix.drop >= LIMIT.drop && !mute.length && kinds.size >= 7, `voice ${mix.voiceOverMusic.toFixed(1)} dB above the music (min ${LIMIT.voice}); ${mix.events.length} effects of ${kinds.size} kinds (min 7): ${[...kinds].join(', ')}; the same sound three times in a row: ${triple.length} ${list(triple)}; music falls ${mix.drop.toFixed(0)} dB before the reveal (min ${LIMIT.drop}); scenes without a sound: ${mute.join(', ') || 'none'}`);
}

module.exports = { quality, LIMIT };

if (require.main === module) { // self-test: a frozen, silent, badly framed film must fail every one of these checks
  const S = 100, N = 90, raw = Buffer.alloc(S * N, 80), out = {};
  const L = (t) => ({ t0: t, t1: t + 3.5, words: [{ t }] }), beat = (scene, t0, t1) => ({ scene, t0, t1, lines: [L(t0)] });
  const bad = { tl: { duration: 3, beats: [beat('a', 0, 1.5), beat('b', 1.5, 3)], lines: [L(0)].map((l) => ({ ...l, words: [{ t: 0, text: 'Go' }] })) }, rep: { events: [], marks: [], craft: [{ scene: 'a', width: [0.2, 0.2, 0.2], materials: ['matte'], bare: ['b'], lights: 1, grown: [], emptyJoin: [] }], boxes: [{ f: 0, boxes: [{ kind: 'caption', contrast: 2, line: 0, visibleWords: 1 }, { label: 'logo', words: 'go' }] }] }, mix: { voiceOverMusic: 3, drop: 2, events: [] } };
  quality({ raw, S, ...bad, check: (id, ok) => { out[id] = ok; } });
  const passed = Object.entries(out).filter(([, ok]) => ok).map(([id]) => id);
  if (passed.length || Object.keys(out).length !== 8) { console.error('quality self-test failed', out); process.exit(1); }
  console.log('quality ok: a bad film fails all 8 checks');
}
