// Final mode: Blender Cycles renders the 3D plates (saved frame by frame, resumable); captions and HUD are laid over them by the normal overlay.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { spawn } = require('child_process');
const { render } = require('./render');

const ROOT = path.join(__dirname, '..');
const PY = path.join(ROOT, '.venv-bpy', 'bin', 'python');
const { JOIN_SOUND } = require('./spec');
const sha = (files) => crypto.createHash('sha1').update(files.map((f) => fs.readFileSync(f)).join('\0')).digest('hex');
const ideaFile = (spec) => path.join(ROOT, 'ideas', `${spec.versionOf || spec.name}.py`);
// everything that shapes the picture: the spec, the idea's scenes and the shared parts
function hash(specFile) {
  const py = ideaFile(JSON.parse(fs.readFileSync(specFile)));
  return sha([specFile, ...(fs.existsSync(py) ? [py, ...['kit', 'sets', 'motion', 'render'].map((f) => path.join(ROOT, 'cycles', `${f}.py`))] : [])]);
}

// The whole draft must have passed `npm run check` for this exact spec. Only its smaller picture size is ignored.
function draftProblem(specFile, work) {
  const f = path.join(work, 'check.draft.json');
  if (!fs.existsSync(f)) return 'the draft has not been checked';
  const c = JSON.parse(fs.readFileSync(f));
  if (c.specHash !== hash(specFile)) return 'the spec, the scenes or the shared parts changed since the draft was checked';
  const bad = c.results.filter((r) => !r.pass).map((r) => r.id);
  return bad.length ? `the draft fails: ${bad.join(', ')}` : null;
}

async function renderFinal({ spec, timeline, fps, work, video, samples = 32, scale = 100, only }) {
  if (!fs.existsSync(PY)) throw new Error('final mode needs Blender: run `npm run setup:final` once');
  const idea = ideaFile(spec);
  if (!fs.existsSync(idea)) throw new Error(`final mode needs ${path.relative(ROOT, idea)} (the detailed Blender models for this idea)`);
  const dir = path.join(work, only ? 'frames-stills' : scale === 100 ? 'frames' : 'frames-draft');
  fs.mkdirSync(dir, { recursive: true });
  const job = path.join(dir, 'job.json');
  const { voice, ...tl } = timeline;
  fs.writeFileSync(job, JSON.stringify({ spec, timeline: tl, fps, samples, scale, dir, idea, ...(only && { only }) }));
  await new Promise((res, rej) => {
    const p = spawn(PY, [path.join(ROOT, 'cycles', 'render.py'), job], { stdio: ['ignore', 'pipe', 'inherit'] });
    p.stdout.on('data', (d) => String(d).split('\n').forEach((l) => { const f = l.match(/^frame \d+ \((\d+)\//); if (/^(DONE|\w+: \d+ frames)/.test(l) || (f && (only || f[1] % 60 === 0))) console.log('      ' + l); }));
    p.on('close', (c) => (c === 0 ? res() : rej(new Error('Blender render stopped; run the same command again to continue from the last saved frame'))));
  });
  const idx = JSON.parse(fs.readFileSync(path.join(dir, 'index.json')));
  if (only) return { plates: idx.plates, craft: idx.craft };
  const rep = await render({ spec, timeline, W: 10.8 * scale, H: 19.2 * scale, fps, video, plates: idx.plates });
  const joins = timeline.beats.slice(1).map((b, i) => ({ t: b.t0, type: JOIN_SOUND[timeline.beats[i].out?.kind] || 'whoosh', gain: 1 })); // each kind of join has its own sound
  return { ...rep, mode: `cycles (${idx.device})`, events: [...idx.events, ...joins].sort((a, b) => a.t - b.t), marks: idx.marks, craft: idx.craft, perFrame: idx.perFrame };
}

// First seconds of a finished timeline: the scenes that end within `sec`, the last one held until then, later speech cut.
function excerpt(tl, sec) {
  const beats = tl.beats.filter((b) => b.t1 <= sec).map((b) => ({ ...b }));
  if (!beats.length) throw new Error(`no scene ends within ${sec} s`);
  const samples = tl.voice.samples.slice(0, Math.ceil(sec * tl.voice.sr));
  samples.fill(0, Math.floor(beats.at(-1).t1 * tl.voice.sr));
  beats.at(-1).t1 = sec;
  return { ...tl, duration: sec, beats, lines: tl.lines.filter((l) => l.beat < beats.length), voice: { ...tl.voice, samples } };
}

module.exports = { ideaFile, excerpt, renderFinal, draftProblem, hash };
