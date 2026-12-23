// Extract frames for review: one per second + 5 around every transition, tiled into contact sheets.
// usage: node tools/look.js <video.mp4> [build/<name>/timeline.json]
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

// Pictures side by side with their names: sheets of 4x3, big enough to judge light and materials.
function contactSheet(items, dir, cols = 4, w = 405, h = 720) {
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const out = [];
  for (let k = 0; k < items.length; k += cols * 3) {
    const part = items.slice(k, k + cols * 3), f = path.join(dir, `sheet-${out.length}.jpg`), one = part.length === 1;
    execFileSync('ffmpeg', ['-v', 'error', '-y', ...part.flatMap((p) => ['-i', p.file]), '-filter_complex',
      part.map((p, i) => `[${i}]scale=${w}:${h},drawtext=text='${p.tag}':x=8:y=8:fontsize=20:fontcolor=yellow:box=1:boxcolor=black@0.6[v${i}]`).join(';') + (one ? '' : `;${part.map((_, i) => `[v${i}]`).join('')}xstack=inputs=${part.length}:layout=${part.map((_, i) => `${(i % cols) * w}_${Math.floor(i / cols) * h}`).join('|')}:fill=gray[o]`),
      '-map', one ? '[v0]' : '[o]', '-frames:v', '1', '-q:v', '3', f]);
    out.push(f);
  }
  return out;
}
module.exports = { contactSheet };

if (require.main === module) {
const [video, tlFile] = process.argv.slice(2);
const name = path.basename(video, '.mp4');
const dir = path.join(path.dirname(video), '..', 'build', name.replace(/\.draft$/, ''), 'look');
fs.rmSync(dir, { recursive: true, force: true });
fs.mkdirSync(dir, { recursive: true });
const dur = parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video]).toString());
const tl = tlFile ? JSON.parse(fs.readFileSync(tlFile)) : null;

const shots = [];
for (let t = 0.5; t < dur - 0.05; t += 1) shots.push({ t, tag: `${t.toFixed(1)}s` });
const cuts = tl ? tl.beats.slice(1).map((b) => b.t0) : [];
for (const c of cuts) for (const d of [-0.2, -0.1, 0, 0.1, 0.2]) shots.push({ t: c + d, tag: `cut ${c.toFixed(2)}${d >= 0 ? '+' : ''}${d}` });

const one = (s, f) => execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', s.t.toFixed(3), '-i', video, '-frames:v', '1', '-vf',
  `scale=270:480,drawtext=text='${s.tag}':x=6:y=6:fontsize=16:fontcolor=yellow:box=1:boxcolor=black@0.6`, f]);
const sec = shots.filter((s) => !s.tag.startsWith('cut'));
const tr = shots.filter((s) => s.tag.startsWith('cut'));
function sheet(list, prefix, cols) {
  list.forEach((s, i) => one(s, path.join(dir, `${prefix}${String(i).padStart(3, '0')}.jpg`)));
  const per = cols * 2;
  for (let k = 0; k * per < list.length; k++) {
    const files = list.slice(k * per, (k + 1) * per).map((_, i) => path.join(dir, `${prefix}${String(k * per + i).padStart(3, '0')}.jpg`));
    if (files.length === 1) files.push(files[0]);
    execFileSync('ffmpeg', ['-v', 'error', '-y', ...files.flatMap((f) => ['-i', f]), '-filter_complex',
      `${files.map((_, i) => `[${i}]`).join('')}xstack=inputs=${files.length}:layout=${files.map((_, i) => `${(i % cols) * 270}_${Math.floor(i / cols) * 480}`).join('|')}:fill=gray`,
      path.join(dir, `sheet-${prefix}${k}.jpg`)]);
  }
}
sheet(sec, 's', 8);
if (tr.length) sheet(tr, 't', 5);
console.log(fs.readdirSync(dir).filter((f) => f.startsWith('sheet')).map((f) => path.join(dir, f)).join('\n'));
}
