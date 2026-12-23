#!/usr/bin/env node
// idea2reel: spec JSON (written by Claude from a one-sentence idea) -> out/<name>.mp4
// usage: node src/cli.js ideas/<name>.json [--lang en|ar] [--draft | --final] [--stills 1.5,3,8.2] [--any-length]
// --draft: fast 540x960 (Three.js). --final: Blender Cycles, only after the draft passed `npm run check`; resumes if interrupted.
// --draft --blender: the draft from the real Blender scenes at low quality, for ideas whose scenes all exist there.
// --excerpt 5: only the opening scenes, up to 5 s, as out/<name>.excerpt.mp4.
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const { buildTimeline } = require('./timeline');
const { render } = require('./render');
const { mixAudio } = require('./audio');
const { isArabic } = require('./text');
const { validate } = require('./spec');
const { renderFinal, draftProblem, excerpt } = require('./final');

const ROOT = path.join(__dirname, '..');

function args(argv) {
  const a = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith('--')) { const k = argv[i].slice(2); a[k] = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : true; } else a._.push(argv[i]);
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
  const draft = !!a.draft || !!a.stills;
  const W = draft ? 540 : 1080, H = draft ? 960 : 1920, fps = 30;
  const clip = a.excerpt ? Number(a.excerpt) : 0;
  const outName = name + (clip ? '.excerpt' : '');
  const work = path.join(ROOT, 'build', outName);
  fs.mkdirSync(work, { recursive: true });
  fs.mkdirSync(path.join(ROOT, 'out'), { recursive: true });

  if (a.final) {
    const why = draftProblem(a._[0], path.join(ROOT, 'build', name));
    if (why) throw new Error(`final render refused: ${why}. Run --draft, then npm run check -- out/${name}.draft.mp4`);
  }
  console.log(`[1/4] voice + word timings (${spec.lang})`);
  let tl = await buildTimeline(spec, path.join(ROOT, 'build', 'tts-cache'), { anyLength: !!a['any-length'] });
  if (clip) tl = excerpt(tl, clip);
  console.log(`      ${tl.duration.toFixed(2)} s, ${tl.lines.length} lines, speed ${tl.speed.toFixed(2)}`);
  const { voice, ...tlJson } = tl;
  fs.writeFileSync(path.join(work, 'timeline.json'), JSON.stringify(tlJson, null, 1));

  if (a.stills) {
    const times = String(a.stills).split(',').map(Number);
    const rep = await render({ spec, timeline: tl, W, H, fps, draft: true, stills: times.map((t) => Math.round(t * fps)), stillDir: path.join(work, 'stills') });
    console.log(`stills in ${path.join(work, 'stills')} (${rep.seconds.toFixed(1)} s)`, rep.errors.length ? rep.errors : '');
    return;
  }

  console.log(`[2/4] render ${W}x${H} @ ${fps} fps`);
  const video = path.join(work, 'video.mp4');
  const rep = a.final || a.blender ? await renderFinal({ spec, timeline: tl, fps, work, video, ...(draft && { samples: 8, scale: 50 }) }) : await render({ spec, timeline: tl, W, H, fps, draft, video });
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
