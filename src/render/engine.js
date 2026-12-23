// Browser side: deterministic frame renderer. Node calls window.setup(data) once, then window.frame(i).
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { TexturePass } from 'three/addons/postprocessing/TexturePass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { SCENES } from './scenes.js';
import { clamp, easeIn, easeOut, prog, smooth } from './lib.js';

const WHIP = 0.24; // seconds on each side of a cut

const Grade = {
  uniforms: { tDiffuse: { value: null }, seed: { value: 0 }, ca: { value: 0 }, flash: { value: 0 }, vig: { value: 0.32 }, grain: { value: 0.035 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.); }',
  fragmentShader: `
    uniform sampler2D tDiffuse; uniform float seed, ca, flash, vig, grain; varying vec2 vUv;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)) + seed) * 43758.5453); }
    void main(){
      vec2 d = (vUv - .5);
      vec3 c;
      c.r = texture2D(tDiffuse, vUv + d * ca * .02).r;
      c.g = texture2D(tDiffuse, vUv).g;
      c.b = texture2D(tDiffuse, vUv - d * ca * .02).b;
      c += flash;
      c *= 1. - vig * smoothstep(.25, .95, length(d * vec2(1.0, .7)) * 1.4);
      c += (h(vUv * 1000.) - .5) * grain;
      gl_FragColor = vec4(c, 1.);
    }`,
};

let R, composer, accRT, sceneRT, accQuad, accScene, accCam, texPass, bloom, grade;
let D, beats = [], W, H, consoleErrors = [];

function accMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: { tex: { value: null }, w: { value: 1 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }',
    fragmentShader: 'uniform sampler2D tex; uniform float w; varying vec2 vUv; void main(){ gl_FragColor = texture2D(tex, vUv) * w; }',
    blending: THREE.AdditiveBlending, depthTest: false, depthWrite: false, transparent: true,
  });
}

window.setup = async (data) => {
  D = data; W = data.W; H = data.H;
  document.documentElement.lang = data.spec.lang;
  document.documentElement.style.setProperty('--u', String(W / 1080));
  await document.fonts.ready;
  for (const f of ['800 40px Inter', 'italic 40px ISerif', '800 40px Cairo', '700 40px Amiri', '40px Plex']) await document.fonts.load(f, data.spec.lang === 'ar' ? 'ا' : 'a');

  const canvas = document.getElementById('c');
  if (data.plates) { // final mode: the 3D picture is a ready-made image, only captions and HUD are drawn here
    canvas.width = W; canvas.height = H;
    beats = data.timeline.beats.map((beat) => ({ beat }));
    return { gpu: 'plates', events: [] };
  }
  R = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  R.setPixelRatio(1); R.setSize(W, H, false);
  canvas.style.width = W + 'px'; canvas.style.height = H + 'px';
  R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
  R.toneMapping = THREE.NeutralToneMapping; R.toneMappingExposure = 1.0; // keeps brand colours true (ACES greyed the creams)
  const gl = R.getContext();
  const dbg = gl.getExtension('WEBGL_debug_renderer_info');
  const gpu = dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);

  sceneRT = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: data.draft ? 2 : 4 });
  accRT = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType });
  accQuad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), accMaterial());
  accQuad.frustumCulled = false;
  accScene = new THREE.Scene(); accScene.add(accQuad);
  accCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

  composer = new EffectComposer(R, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType }));
  texPass = new TexturePass(accRT.texture);
  composer.addPass(texPass);
  bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.55, 0.55, 0.82);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());
  grade = new ShaderPass(Grade);
  composer.addPass(grade);

  const pmrem = new THREE.PMREMGenerator(R);
  const env = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

  const ctx = { THREE, W, H, spec: data.spec, palette: data.spec.palette, env, lang: data.spec.lang, draft: data.draft, timeline: data.timeline,
    shape: (text, opts) => window.__shape(text, opts || {}), renderer: R };
  beats = [];
  for (const b of data.timeline.beats) {
    const S = SCENES[b.scene];
    if (!S) throw new Error('unknown scene ' + b.scene);
    const s = new S(ctx, b);
    await s.build();
    s.scene.environment = s.scene.environment || env;
    beats.push(s);
  }
  // compile everything once so the first frames are not slow or blank
  for (const s of beats) { s.update(s.beat.t0 + 0.01); R.compile(s.scene, s.camera); }
  const events = beats.flatMap((s, i) => {
    const ev = s.events();
    if (i > 0) ev.push({ t: s.beat.t0 - 0.06, type: 'whoosh', gain: 1 });
    return ev;
  }).sort((a, b) => a.t - b.t);
  return { gpu, events };
};

function beatAt(t) {
  let i = beats.findIndex((s) => t < s.beat.t1);
  if (i < 0) i = beats.length - 1;
  return i;
}

// Transition across a cut: the outgoing camera rushes into its hero, the incoming one pulls back out of its own hero
// (with a roll that alternates direction). Motion blur turns it into a zoom smear; the hero stays centred through
// the cut, so the cut reads as one object becoming the next and never shows empty background.
const _hp = new THREE.Vector3();
function applyWhip(i, t) {
  const b = beats[i].beat;
  let a = 0, d = 1;
  if (i < beats.length - 1 && t > b.t1 - WHIP) { a = easeIn(prog(t, b.t1 - WHIP, b.t1)); d = i % 2 ? -1 : 1; }
  else if (i > 0 && t < b.t0 + WHIP) { a = 1 - easeOut(prog(t, b.t0, b.t0 + WHIP)); d = (i - 1) % 2 ? -1 : 1; }
  if (a !== 0) {
    const s = beats[i], c = s.camera;
    let dist = 4;
    if (s.h && s.h.visible) { s.h.updateMatrixWorld(); dist = c.position.distanceTo(s.h.getWorldPosition(_hp)); }
    if (s.h && s.h.visible) { // aim at the hero so the push goes into it
      const k = smooth(Math.min(1, a * 1.6));
      const m = new THREE.Matrix4().lookAt(c.position, _hp, c.up);
      const q = new THREE.Quaternion().setFromRotationMatrix(m);
      c.quaternion.slerp(q, k);
    }
    c.rotateZ(d * a * a * 0.5);
    c.translateZ(-a * dist * 0.72);
    c.updateMatrixWorld();
  }
  return Math.abs(a);
}

// Around a cut the two whipping shots dissolve into each other inside the motion-blur shutter (each sub-frame
// shows one of them, the share moving from outgoing to incoming), so a cut never passes through empty background.
const MIX = 0.12;
function renderAt(t, pick = 0.5) {
  let i = beatAt(t);
  const b = beats[i].beat;
  if (i > 0 && t < b.t0 + MIX && pick > smooth(clamp((t - b.t0 + MIX) / (2 * MIX)))) i -= 1;
  else if (i < beats.length - 1 && t > b.t1 - MIX && pick <= smooth(clamp((t - b.t1 + MIX) / (2 * MIX)))) i += 1;
  const s = beats[i];
  s.update(t);
  const a = applyWhip(i, t);
  R.setRenderTarget(sceneRT);
  R.render(s.scene, s.camera);
  return { i, a };
}

const captionState = { key: null };
function captions(t) {
  const lines = D.timeline.lines;
  let li = -1;
  for (let k = 0; k < lines.length; k++) if (lines[k].t0 - 0.001 <= t) li = k;
  const el = document.getElementById('capline');
  const L = lines[li];
  const next = lines[li + 1];
  const show = L && (!next || (t < L.t1 + 0.55 && t < next.t0)) && t < D.timeline.beats[L.beat].t1 && !L.noCaption; // never over the next scene
  if (!show) { if (captionState.key !== null) { el.innerHTML = ''; captionState.key = null; } return null; }
  if (captionState.key !== li) {
    el.innerHTML = '';
    L.words.forEach((w, k) => {
      const s = document.createElement('span');
      s.className = 'w' + (w.key ? ' k' : '');
      s.textContent = w.text + (k < L.words.length - 1 ? ' ' : '');
      el.appendChild(s);
    });
    el.dir = D.spec.lang === 'ar' ? 'rtl' : 'ltr';
    captionState.key = li;
  }
  const spans = el.children;
  L.words.forEach((w, k) => {
    const a = clamp((t - w.t) / 0.12);
    const on = t >= w.t;
    const st = spans[k].style;
    st.opacity = on ? String(0.55 + 0.45 * a) : '0';
    st.transform = `translateY(${(1 - easeOut(a)) * 0.22}em) scale(${0.92 + 0.08 * easeOut(a)})`;
  });
  return li;
}

function rectOf(el) { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }

// captions + HUD, with their boxes for the safe-area / overlap check
function overlay(fi, T, b) {
  const li = captions(T);
  document.getElementById('hl').textContent = `${D.spec.title} / ${b.chapter || b.scene}`;
  document.getElementById('hr').textContent = `frame ${String(fi).padStart(4, '0')} of ${String(D.frames).padStart(4, '0')}`;

  // report text boxes for the safe-area / overlap check
  const boxes = [];
  if (li !== null) {
    const words = [...document.getElementById('capline').children];
    const vis = words.filter((w) => w.style.opacity !== '0');
    if (vis.length) boxes.push({ kind: 'caption', line: li, rect: rectOf(document.getElementById('capline')), visibleWords: vis.length });
  }
  boxes.push({ kind: 'hud', rect: rectOf(document.getElementById('hl')) }, { kind: 'hud', rect: rectOf(document.getElementById('hr')) });
  return { boxes };
}

// Text needs 4.5:1 against the picture behind it. Each text gets a soft shade, only as strong as needed; it follows the picture slowly, so it
// never flickers. The caption is always white; the corner labels turn dark on bright pictures.
const probe = Object.assign(document.createElement('canvas'), { width: 18, height: 6 });
const shades = {};
const lin = (c) => (c / 255 <= 0.04045 ? c / 255 / 12.92 : ((c / 255 + 0.055) / 1.055) ** 2.4);
function legible(id, box, beat) {
  const el = document.getElementById('shade-' + id), S = shades[id] ||= { a: 0, key: null, dark: false };
  if (!box) { S.a = 0; el.style.opacity = '0'; return; }
  const [x0, y0, x1, y1] = box.rect, g = probe.getContext('2d', { willReadFrequently: true });
  g.drawImage(document.getElementById('c'), x0, y0, x1 - x0, y1 - y0, 0, 0, 18, 6);
  const d = g.getImageData(0, 0, 18, 6).data;
  const mean = [0, 1, 2].map((k) => { let q = 0; for (let i = k; i < d.length; i += 4) q += d[i]; return (q * 4) / d.length; }), tint = mean.map((c) => Math.round(c * 0.16)); // a dark tone of the scene itself, not grey
  const contrast = (a, dark) => { // worst tenth of the area; dark text on a white shade, or white text on a black one
    const o = [], to = dark ? [255, 255, 255] : tint, m = (c, k) => lin(c + (to[k] - c) * a); for (let i = 0; i < d.length; i += 4) o.push(0.2126 * m(d[i], 0) + 0.7152 * m(d[i + 1], 1) + 0.0722 * m(d[i + 2], 2));
    o.sort((p, q) => p - q); return dark ? (o[Math.floor(o.length * 0.1)] + 0.05) / 0.058 : 1.05 / (o[Math.floor(o.length * 0.9)] + 0.05);
  };
  const key = id === 'cap' ? box.line : beat, fresh = S.key !== key;
  const need = (dark) => { let a = 0; while (a < 0.8 && contrast(a, dark) < 5) a += 0.02; return a; };
  if (id !== 'cap' && (fresh || Math.abs(need(true) - need(false)) > 0.25)) S.dark = need(true) < need(false);
  const n = need(S.dark); S.a = fresh || n > S.a ? n : S.a + (n - S.a) * 0.08; S.key = key;
  const c = S.dark ? '255,255,255' : tint.join(','), p = (id === 'cap' ? 0.085 : 0.016) * H, w = id === 'cap' ? W : 0.05 * W;
  Object.assign(el.style, { left: `${x0 - w}px`, width: `${x1 - x0 + 2 * w}px`, top: `${y0 - p}px`, height: `${y1 - y0 + 2 * p}px`, opacity: String(S.a),
    background: `linear-gradient(rgba(${c},0), rgba(${c},1) ${p * 0.9}px, rgba(${c},1) calc(100% - ${p * 0.9}px), rgba(${c},0))` });
  if (id !== 'cap') document.getElementById(id).style.color = S.dark ? 'rgb(14,14,18)' : 'rgb(255,255,255)';
  box.contrast = contrast(S.a, S.dark);
}

window.frame = async (fi, plate) => {
  const fps = D.fps, T = fi / fps;
  const ib = beatAt(T), sb = beats[ib], b = sb.beat;
  if (plate) {
    const img = new Image(); img.src = plate; await img.decode();
    document.getElementById('c').getContext('2d').drawImage(img, 0, 0, W, H);
    const { boxes } = overlay(fi, T, b); legible('cap', boxes.find((x) => x.kind === 'caption'), ib); ['hl', 'hr'].forEach((id, k) => legible(id, boxes.filter((x) => x.kind === 'hud')[k], ib)); return { beat: ib, whip: 0, boxes };
  }
  const nearCut = (ib < beats.length - 1 && T > b.t1 - WHIP - 0.05) || (ib > 0 && T < b.t0 + WHIP + 0.05);
  const N = nearCut ? (D.draft ? 10 : 18) : (D.draft ? 4 : 8);
  const shutter = nearCut ? 1.0 : 0.5;
  accQuad.material.uniforms.tex.value = sceneRT.texture;
  accQuad.material.uniforms.w.value = 1 / N;
  R.setRenderTarget(accRT); R.setClearColor(0x000000, 0); R.clear();
  let whip = 0;
  for (let k = 0; k < N; k++) {
    const ts = T + ((k + 0.5) / N - 0.5) * shutter / fps;
    const r = renderAt(Math.max(0, ts), ((k * 0.618034 + 0.31) % 1));
    whip = Math.max(whip, r.a);
    R.setRenderTarget(accRT); R.autoClear = false; R.render(accScene, accCam); R.autoClear = true;
  }
  grade.uniforms.seed.value = (fi * 7.31) % 100;
  grade.uniforms.ca.value = whip * 1.4 + (sb.ca ? sb.ca(T) : 0);
  grade.uniforms.flash.value = whip * whip * 0.18 + (sb.flash ? sb.flash(T) : 0);
  R.setRenderTarget(null);
  composer.render();

  const { boxes } = overlay(fi, T, b);
  // text is only 'held' (and checked) when the camera is not whipping
  for (const tx of sb.texts && !nearCut ? sb.texts(T) : []) {
    const box = new THREE.Box3().setFromObject(tx.obj);
    if (box.isEmpty()) continue;
    const pts = [];
    for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
      const v = new THREE.Vector3(x, y, z).project(sb.camera);
      if (v.z > 1) continue;
      pts.push([(v.x + 1) / 2 * W, (1 - v.y) / 2 * H]);
    }
    if (!pts.length) continue;
    boxes.push({ kind: '3d', label: tx.label, rect: [Math.min(...pts.map((p) => p[0])), Math.min(...pts.map((p) => p[1])), Math.max(...pts.map((p) => p[0])), Math.max(...pts.map((p) => p[1]))] });
  }
  return { beat: ib, whip, boxes };
};

window.addEventListener('error', (e) => consoleErrors.push(String(e.message)));
