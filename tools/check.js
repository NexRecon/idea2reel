// Technical checks for a rendered reel. usage: npm run check -- out/<name>.mp4   (exit 1 on any failure)
const fs = require('fs');
const path = require('path');
const { execFileSync, execFile } = require('child_process');
const { measureLoudness } = require('../src/audio');
const { hash } = require('../src/final');
const { isLegacy } = require('../src/spec');
const { quality: measureQuality } = require('./quality');

const ROOT = path.join(__dirname, '..');
const video = process.argv[2];
if (!video) { console.error('usage: npm run check -- out/<name>.mp4'); process.exit(2); }
const name = path.basename(video, '.mp4').replace(/\.draft$/, '');
const work = path.join(ROOT, 'build', name);
const tl = JSON.parse(fs.readFileSync(path.join(work, 'timeline.json')));
const rep = JSON.parse(fs.readFileSync(path.join(work, 'render.json')));
const spec = JSON.parse(fs.readFileSync(path.join(work, 'spec.json')));
const lang = tl.lang || spec.lang || (/[\u0600-\u06FF]/.test(JSON.stringify(spec.beats)) ? 'ar' : 'en');
const results = [];
const check = (id, pass, detail) => { results.push({ id, pass: !!pass, detail }); };

const draft = /\.draft\.mp4$/.test(video), modern = !isLegacy(spec) && rep.mode?.startsWith('cycles');

(async () => {
const run = (cmd, args, opt = {}) => new Promise((res, rej) => execFile(cmd, args, { maxBuffer: 1 << 28, ...opt }, (e, out, err) => (e ? rej(e) : res({ out, err }))));
const lav = async (f) => (await run('ffmpeg', ['-hide_banner', '-nostats', '-i', video, '-vf', f, '-an', '-f', 'null', '-'])).err;
const PW = 54, PH = 96, asrFile = path.join(work, 'asr.json');
// the slow measurements do not depend on each other: all at once
const [probe, blackLog, freezeLog, entLog, small, heard, L] = await Promise.all([
  run('ffprobe', ['-v', 'error', '-show_streams', '-show_format', '-of', 'json', video]),
  lav('blackdetect=d=0.05:pic_th=0.97:pix_th=0.08'), lav('freezedetect=n=0.0015:d=0.5'), lav('scale=270:480,entropy,metadata=print:key=lavfi.entropy.normalized_entropy.normal.Y'),
  run('ffmpeg', ['-v', 'error', '-i', video, '-vf', `scale=${PW}:${PH}:flags=area,format=gray`, '-f', 'rawvideo', '-'], { encoding: 'buffer' }),
  run(path.join(ROOT, '.venv/bin/python'), [path.join(ROOT, 'tools/asr.py'), video, lang]), Promise.resolve().then(() => measureLoudness(video)),
]);

// 1. format (a draft is half size on purpose; everything else about it must already be right)
const pr = JSON.parse(probe.out), size = draft ? [540, 960] : [1080, 1920];
const v = pr.streams.find((s) => s.codec_type === 'video'), a = pr.streams.find((s) => s.codec_type === 'audio');
const vd = parseFloat(v.duration), ad = parseFloat(a?.duration ?? 0), fps = v.r_frame_rate.split('/').reduce((n, d) => n / d);
check('format', v.width === size[0] && v.height === size[1] && Math.abs(fps - 30) < 0.01 && vd >= 30 && vd <= 45 && v.codec_name === 'h264' && a?.codec_name === 'aac' && Math.abs(vd - ad) <= 0.1,
  `${v.width}x${v.height}${draft ? ' (draft size)' : ''} ${fps}fps ${vd.toFixed(2)}s ${v.codec_name}+${a?.codec_name} |v-a|=${Math.abs(vd - ad).toFixed(3)}s`);

// 2. black / empty / frozen frames, console errors
const blackRuns = blackLog.match(/black_start:[\d.]+ black_end:[\d.]+/g) || [], black = blackRuns.length;
const freeze = freezeLog.match(/freeze_start: [\d.]+/g) || [];
const flat = (entLog.match(/normal.Y=([\d.]+)/g) || []).map((s, i) => [i, parseFloat(s.split('=')[1])]).filter(([, e]) => e < 0.18);
check('frames', black === 0 && freeze.length === 0 && flat.length === 0 && rep.errors.length === 0,
  `black runs ${black} ${blackRuns.join(' ')}, frozen runs ${freeze.length} ${freeze.join(' ')}, flat frames ${flat.length}${flat.length ? ' e.g. ' + flat.slice(0, 5).map(([i]) => (i / 30).toFixed(2) + 's').join(',') : ''}, console errors ${rep.errors.length}`);

// 3. loudness
check('loudness', Math.abs(L.I + 14) <= 1 && L.TP < -1, `${L.I} LUFS, true peak ${L.TP} dBTP`);

// 4. speech recognition vs script, 5. caption timing
const norm = (w) => w.replace(/[\u064B-\u0652\u0670\u0640]/g, '').replace(/[^\p{L}\p{N}]/gu, '').toLowerCase()
  .replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه').replace(/^(و|ف)(?=..)/, (m) => m);
const asr = JSON.parse(heard.out);
fs.writeFileSync(asrFile, heard.out);
const script = tl.lines.flatMap((l) => l.words);
// LCS alignment (Arabic also matches when one word contains the other, for attached particles)
const eq = (x, y) => x === y || (lang === 'ar' && x.length > 2 && y.length > 2 && (x.endsWith(y) || y.endsWith(x)));
const S = script.map((w) => norm(w.text)), A = asr.map((w) => norm(w.w));
const dp = Array.from({ length: S.length + 1 }, () => new Int32Array(A.length + 1));
for (let i = S.length - 1; i >= 0; i--) for (let j = A.length - 1; j >= 0; j--) dp[i][j] = eq(S[i], A[j]) ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
const pairs = [];
for (let i = 0, j = 0; i < S.length && j < A.length;) { if (eq(S[i], A[j])) { pairs.push([i, j]); i++; j++; } else if (dp[i + 1][j] >= dp[i][j + 1]) i++; else j++; }
const ratio = pairs.length / S.length;
const missed = script.filter((_, i) => !pairs.some((p) => p[0] === i)).map((w) => w.text);
check('speech', ratio >= (lang === 'ar' ? 0.8 : 0.9), `${(ratio * 100).toFixed(1)}% of ${S.length} script words recognised (need ${lang === 'ar' ? 80 : 90}%). missed: ${missed.join(' ')}`);

// Whisper often starts a word inside the preceding silence; move such starts to where the voice actually begins.
const raw = execFileSync('ffmpeg', ['-v', 'error', '-i', path.join(work, 'voice.wav'), '-ac', '1', '-ar', '16000', '-f', 'f32le', '-'], { maxBuffer: 1 << 30 });
const vs = new Float32Array(raw.buffer, raw.byteOffset, raw.length / 4);
const env = []; for (let i = 0; i + 160 <= vs.length; i += 160) { let m = 0; for (let k = i; k < i + 160; k++) m = Math.max(m, Math.abs(vs[k])); env.push(m); }
const pk = Math.max(...env), th = pk * 0.06;
const { onsetAfterSilence } = require('../src/tts');
const onsetFrom = (t, end) => onsetAfterSilence(env, Math.round(t * 100), Math.min(env.length - 1, Math.round(end * 100)), th) / 100;
const errs = pairs.map(([i, j]) => {
  const appear = Math.ceil(script[i].t * 30 - 1e-6) / 30; // first frame that shows the word
  const spoken = onsetFrom(Math.max(0, asr[j].s), asr[j].e);
  return { w: script[i].text, d: +(appear - spoken).toFixed(3) };
});
const bad = errs.filter((e) => Math.abs(e.d) > 0.15);
check('captions-sync', bad.length === 0 && errs.length > 0, `${errs.length - bad.length}/${errs.length} words within 0.15 s; mean |d| ${(errs.reduce((s, e) => s + Math.abs(e.d), 0) / errs.length).toFixed(3)} s${bad.length ? '; off: ' + bad.slice(0, 8).map((e) => `${e.w}(${e.d > 0 ? '+' : ''}${e.d})`).join(' ') : ''}`);

// 6. safe area + overlap (boxes measured in the renderer every frame)
const W = rep.W, H = rep.H;
const safe = [0.08 * W, 0.1 * H, 0.92 * W, 0.82 * H];
const inside = (r) => r[0] >= safe[0] - 1 && r[1] >= safe[1] - 1 && r[2] <= safe[2] + 1 && r[3] <= safe[3] + 1;
const inter = (p, q) => p[0] < q[2] && q[0] < p[2] && p[1] < q[3] && q[1] < p[3];
const outF = [], ovF = [];
for (const fr of rep.boxes) {
  const bs = fr.boxes;
  const o = bs.filter((b) => !inside(b.rect));
  if (o.length) outF.push(`${(fr.f / 30).toFixed(2)}s ${o.map((b) => b.label || b.kind).join('+')}`);
  const cap = bs.find((b) => b.kind === 'caption');
  const others = bs.filter((b) => b !== cap);
  const ov = [];
  for (let i = 0; i < bs.length; i++) for (let k = i + 1; k < bs.length; k++) if (inter(bs[i].rect, bs[k].rect)) ov.push(`${bs[i].label || bs[i].kind}/${bs[k].label || bs[k].kind}`);
  if (ov.length) ovF.push(`${(fr.f / 30).toFixed(2)}s ${ov[0]}`);
}
check('safe-area', outF.length === 0 && ovF.length === 0, `frames with text outside safe area: ${outF.length}${outF.length ? ' (' + outF.slice(0, 4).join('; ') + ')' : ''}; frames with overlapping text: ${ovF.length}${ovF.length ? ' (' + ovF.slice(0, 4).join('; ') + ')' : ''}`);

// 7. Arabic shaping: joined forms + right-to-left order in the fonts used for captions and 3D text
{
  if (lang === 'ar') {
    const { shape } = require('../src/text');
    const words = [...new Set([...script.map((w) => w.text), ...spec.title.split(/\s+/)])];
    const probs = [];
    for (const w of words) {
      const letters = [...w].filter((c) => /[\u0621-\u064A]/.test(c));
      if (letters.length < 2) continue;
      for (const font of ['arabic', 'arabicSerif']) {
        const s = await shape(w, { font });
        const iso = await Promise.all(letters.map((c) => shape(c, { font })));
        const isoIds = new Set(iso.map((x) => x.glyphs[0]?.gid));
        const joinable = /[بتثجحخسشصضطظعغفقكلمنهيئ]/.test(w.slice(0, -1));
        if (!s.rtl) probs.push(`${w}: not RTL`);
        if (joinable && s.glyphs.every((g) => isoIds.has(g.gid))) probs.push(`${w} (${font}): letters not joined`);
        const cl = s.glyphs.map((g) => g.cluster);
        if (cl.some((c, i) => i && c > cl[i - 1])) probs.push(`${w} (${font}): glyph order not RTL`);
      }
    }
    const dir = rep.captionDir || 'unknown';
    check('arabic', probs.length === 0 && dir === 'rtl', `${words.length} words checked in Cairo + Amiri; caption dir=${dir}; ${probs.length ? probs.slice(0, 5).join('; ') : 'all joined, right-to-left'}`);
  } else check('arabic', true, 'n/a (English reel)');
}
if (modern) measureQuality({ raw: small.out, S: PW * PH, tl, rep, mix: JSON.parse(fs.readFileSync(path.join(work, 'mix.json'))), check });
{

  const out = { video, specHash: hash(path.join(work, 'spec.json')), results, loudness: L, asrWords: asr.length, captionErrors: errs };
  fs.writeFileSync(path.join(work, draft ? 'check.draft.json' : 'check.json'), JSON.stringify(out, null, 1));
  for (const r of results) console.log(`${r.pass ? 'PASS' : 'FAIL'}  ${r.id.padEnd(14)} ${r.detail}`);
  const ok = results.every((r) => r.pass);
  console.log(ok ? '\nALL CHECKS PASS' : '\nSOME CHECKS FAIL');
  process.exit(ok ? 0 : 1);
}
})().catch((e) => { console.error(e); process.exit(2); });
