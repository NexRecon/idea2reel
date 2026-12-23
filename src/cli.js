#!/usr/bin/env node
// idea2reel: spec JSON (written by Claude from a one-sentence idea) -> out/<name>.mp4
// usage: node src/cli.js ideas/<name>.json [--draft | --stills [t1,t2]] [--lang en|ar] [--excerpt 5] [--any-length]
// (nothing)   the final video: Blender Cycles, 1080x1920. Starts only after the draft passed `npm run check`; resumes if interrupted.
// --draft     fast mode: the same Blender scenes at half size and few samples, about 0.25 s per frame.
// --stills    two pictures per scene, early and late (or at the given seconds) with a measured report of each scene: composition and light are cheap to fix here.
// --excerpt 5 only the opening scenes, up to 5 s, as out/<name>.excerpt.mp4.
// Old ideas whose scenes do not all exist in Blender are drawn by Three.js instead (--three forces it).
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { buildTimeline } = require('./timeline');
const { render } = require('./render');
const { mixAudio } = require('./audio');
const { isArabic } = require('./text');
const { validate, isLegacy } = require('./spec');
const { renderFinal, draftProblem, excerpt, ideaFile } = require('./final');
const { contactSheet } = require('../tools/look');

const ROOT = path.join(__dirname, '..');

function args(argv) {
  const a = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith('--')) { const k = argv[i].slice(2); a[k] = argv[i + 1] && !/^--|\.json$/.test(argv[i + 1]) ? argv[++i] : true; } else a._.push(argv[i]);
  }
  return a;
}

async function main() {
  const a = args(process.argv.slice(2));
  if (!a._[0]) { console.error('usage: node src/cli.js ideas/<name>.json [--lang en|ar] [--draft] [--stills t1,t2]'); process.exit(2); }
  const spec = JSON.parse(fs.readFileSync(a._[0], 'utf8'));
  spec.lang = a.lang || spec.lang || (isArabic(JSON.stringify(spec.beats)) ? 'ar' : 'en');
  validate(spec);
  const name = spec.name;
  const py = ideaFile(spec), source = fs.existsSync(py) ? fs.readFileSync(py, 'utf8') : '';
  const missing = spec.beats.map((b) => b.scene).filter((x) => !new RegExp(`^def ${x}\\(`, 'm').test(source));
  if (missing.length && !isLegacy(spec)) throw new Error(`write these scenes in ${path.relative(ROOT, py)} first: ${missing.join(', ')}`);
  const blender = !a.three && !missing.length, final = blender && !a.draft && !a.stills;
  const draft = !!a.draft || !!a.stills;
  const W = draft ? 540 : 1080, H = draft ? 960 : 1920, fps = 30;
  const clip = a.excerpt ? Number(a.excerpt) : 0;
  const outName = name + (clip ? '.excerpt' : '');
  const work = path.join(ROOT, 'build', outName);
  fs.mkdirSync(work, { recursive: true });
  fs.mkdirSync(path.join(ROOT, 'out'), { recursive: true });

  if (final && !clip) {
    const why = draftProblem(a._[0], path.join(ROOT, 'build', name));
    if (why) throw new Error(`final render refused: ${why}. Run --draft, then npm run check -- out/${name}.draft.mp4`);
  }
  console.log(`[1/4] voice + word timings (${spec.lang})`);
  let tl = await buildTimeline(spec, path.join(ROOT, 'build', 'tts-cache'), { anyLength: !!a['any-length'] });
  if (clip) tl = excerpt(tl, clip);
  console.log(`      ${tl.duration.toFixed(2)} s, ${tl.lines.length} lines, speed ${tl.speed.toFixed(2)}`);
  const { voice, ...tlJson } = tl;
  fs.writeFileSync(path.join(work, 'timeline.json'), JSON.stringify(tlJson, null, 1));

  if (a.stills && blender) { // how each scene opens, and after its action has happened
    const at = a.stills === true ? tl.beats.flatMap((b) => [b.t0 + 0.5, b.t0 + (b.t1 - b.t0) * 0.72]) : String(a.stills).split(',').map(Number), only = at.map((t) => Math.round(t * fps));
    const { plates, craft } = await renderFinal({ spec, timeline: tl, fps, work, samples: 16, scale: 50, only });
    const sheet = contactSheet(only.map((f) => ({ file: `${plates[f]}.png`, tag: `${tl.beats.findLast((b) => b.t0 <= f / fps).scene} ${(f / fps).toFixed(2)}s` })), path.join(work, 'stills'));
    for (const c of craft) console.log(`      ${c.scene.padEnd(14)} subject ${c.width.map((x) => Math.round(x * 100)).join('/')}% of width, materials ${c.materials.join('+')}, lights ${c.lights}, foreground ${c.foreground ? 'yes' : 'NO'}, background ${c.background ? 'yes' : 'NO'}, lower quarter ${c.lower ? 'yes' : 'EMPTY'}${c.grown.length ? ', GROWS FROM NOTHING ' + c.grown.join(' ') : ''}${c.emptyJoin.length ? ', NOTHING IN VIEW AT ITS ' + c.emptyJoin.join('+').toUpperCase() + ' FRAME' : ''}${c.bare.length ? ', SHARP BOXES ' + c.bare.join(' ') : ''}`);
    console.log(`look at: ${sheet.map((f) => path.relative(ROOT, f)).join(' ')}`);
    return;
  }
  if (a.stills) {
    const times = String(a.stills).split(',').map(Number);
    const rep = await render({ spec, timeline: tl, W, H, fps, draft: true, stills: times.map((t) => Math.round(t * fps)), stillDir: path.join(work, 'stills') });
    console.log(`stills in ${path.join(work, 'stills')} (${rep.seconds.toFixed(1)} s)`, rep.errors.length ? rep.errors : '');
    return;
  }

  console.log(`[2/4] render ${W}x${H} @ ${fps} fps`);
  const video = path.join(work, 'video.mp4');
  const rep = blender ? await renderFinal({ spec, timeline: tl, fps, work, video, ...(draft && { samples: 8, scale: 50 }) }) : await render({ spec, timeline: tl, W, H, fps, draft, video });
  fs.writeFileSync(path.join(work, 'render.json'), JSON.stringify(rep));
  console.log(`      ${rep.frames} frames in ${rep.seconds.toFixed(0)} s on ${rep.mode}`);
  if (rep.errors.length) console.log('      browser errors:', rep.errors.slice(0, 5));

  console.log('[3/4] music, sound effects, mix, loudness');
  const audio = mixAudio(tl, spec, rep.events, work);

  console.log('[4/4] mux');
  const out = path.join(ROOT, 'out', `${outName}${draft ? '.draft' : ''}.mp4`);
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', video, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-t', tl.duration.toFixed(3), '-movflags', '+faststart', out]);
  fs.copyFileSync(a._[0], path.join(work, 'spec.json'));
  console.log(`done: ${path.relative(process.cwd(), out)}`);
}

main().catch((e) => { console.error(e.stack || e); process.exit(1); });
