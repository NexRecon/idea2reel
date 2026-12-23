// Drives headless Chromium: serves the project, renders each frame at a fixed time, pipes JPEGs to ffmpeg.
const http = require('http');
const fs = require('fs');
const path = require('path');
const { spawn } = require('child_process');
const { chromium } = require('playwright-core');
const { shape } = require('./text');

const ROOT = path.join(__dirname, '..');
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.ttf': 'font/ttf', '.json': 'application/json', '.png': 'image/png', '.wasm': 'application/wasm' };

function serve() {
  return new Promise((res) => {
    const srv = http.createServer((req, rsp) => {
      const p = path.normalize(path.join(ROOT, decodeURIComponent(req.url.split('?')[0])));
      if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { rsp.writeHead(404); return rsp.end(); }
      rsp.writeHead(200, { 'content-type': MIME[path.extname(p)] || 'application/octet-stream' });
      fs.createReadStream(p).pipe(rsp);
    });
    srv.listen(0, '127.0.0.1', () => res(srv));
  });
}

// GPU first (ANGLE on desktop GL; PRIME offload variables pick the NVIDIA GPU on hybrid laptops),
// then plain software WebGL (SwiftShader) if that gives no WebGL2.
const GPU_ENV = { __NV_PRIME_RENDER_OFFLOAD: '1', __GLX_VENDOR_LIBRARY_NAME: 'nvidia', __VK_LAYER_NV_optimus: 'NVIDIA_only' };
const MODES = [
  { name: 'gpu', args: ['--use-angle=gl', '--ignore-gpu-blocklist', '--enable-gpu', '--enable-gpu-rasterization'], env: GPU_ENV },
  { name: 'software', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'], env: {} },
];

async function launch(W, H) {
  for (const m of process.env.REEL_SOFTWARE ? MODES.slice(1) : MODES) {
    const browser = await chromium.launch({ headless: true, args: [...m.args, '--disable-dev-shm-usage', '--hide-scrollbars'], env: { ...process.env, ...m.env } });
    const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
    const gpu = await page.evaluate(() => {
      const g = document.createElement('canvas').getContext('webgl2');
      if (!g) return null;
      const e = g.getExtension('WEBGL_debug_renderer_info');
      return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'webgl2';
    });
    if (gpu) return { browser, page, gpu, mode: /SwiftShader|llvmpipe/i.test(gpu) ? 'software' : m.name };
    await browser.close();
  }
  throw new Error('no WebGL2 available in headless Chromium');
}

// opts: { spec, timeline, W, H, fps, draft, video (path) | stills: [frameIndex], stillDir }
async function render(opts) {
  const { spec, timeline, W, H, fps } = opts;
  const frames = Math.round(timeline.duration * fps);
  const srv = await serve();
  const { browser, page, gpu, mode } = await launch(W, H);
  const errors = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e)));
  await page.exposeFunction('__shape', (text, o) => shape(text, o));
  await page.goto(`http://127.0.0.1:${srv.address().port}/src/render/index.html`);
  await page.waitForFunction(() => typeof window.setup === 'function');
  const data = { W, H, fps, frames, draft: !!opts.draft, plates: !!opts.plates, spec, timeline: { duration: timeline.duration, beats: timeline.beats, lines: timeline.lines } };
  const setup = await page.evaluate((d) => window.setup(d), data);
  console.log(`renderer: ${setup.gpu} (${mode})`);
  const cdp = await page.context().newCDPSession(page);
  const grab = async () => Buffer.from((await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: 94, optimizeForSpeed: true })).data, 'base64');

  const report = { W, H, gpu: setup.gpu, mode, events: setup.events, frames, boxes: [], errors };
  const t0 = Date.now();
  if (opts.stills) {
    fs.mkdirSync(opts.stillDir, { recursive: true });
    for (const fi of opts.stills) {
      await page.evaluate((i) => window.frame(i), fi);
      fs.writeFileSync(path.join(opts.stillDir, `f${String(fi).padStart(4, '0')}.jpg`), await grab());
    }
  } else {
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-',
      '-c:v', 'libx264', '-preset', opts.draft ? 'veryfast' : 'slow', '-crf', opts.draft ? '22' : '16', '-pix_fmt', 'yuv420p', '-r', String(fps), opts.video], { stdio: ['pipe', 'inherit', 'inherit'] });
    const done = new Promise((res, rej) => ff.on('close', (c) => (c ? rej(new Error('ffmpeg failed')) : res())));
    for (let i = 0; i < frames; i++) {
      const plate = opts.plates && '/' + path.relative(ROOT, opts.plates[i]);
      const r = await page.evaluate(([k, p]) => window.frame(k, p), [i, plate && plate + '.png']);
      if (plate) r.boxes.push(...JSON.parse(fs.readFileSync(opts.plates[i] + '.json')));
      report.boxes.push({ f: i, beat: r.beat, boxes: r.boxes });
      const jpg = await grab();
      if (!ff.stdin.write(jpg)) await new Promise((res) => ff.stdin.once('drain', res));
      if (i % 60 === 0) process.stdout.write(`\rframe ${i}/${frames}  ${((Date.now() - t0) / 1000 / (i + 1)).toFixed(2)} s/frame `);
    }
    ff.stdin.end();
    await done;
    process.stdout.write('\n');
  }
  report.captionDir = await page.evaluate(() => document.getElementById('capline').dir);
  report.seconds = (Date.now() - t0) / 1000;
  await browser.close();
  srv.close();
  return report;
}

module.exports = { render };
