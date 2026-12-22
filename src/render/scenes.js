// The scenes of a reel. Each scene owns a THREE.Scene + camera, is driven by global time t,
// and keys its motion to the word onsets of its lines (voice first, then animation).
import {
  THREE, clamp, lerp, smooth, easeOut, easeIn, easeInOut, expoOut, backOut, land, prog, rng, hashStr, noise1,
  col, mix, material, buildHero, wireOf, text3d, textFlat, Sparks, Dust, TileFloor, roundedPanel, stripeTexture, RoundedBoxGeometry,
} from './lib.js';

class Base {
  constructor(ctx, beat) {
    this.ctx = ctx; this.beat = beat; this.pal = ctx.palette;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(34, ctx.W / ctx.H, 0.05, 400);
    this.seed = hashStr(ctx.spec.name + ':' + beat.scene + ':' + beat.index); // layouts differ per idea
    this.variant = beat.variant ?? hashStr(ctx.spec.name) % 3;
    this.r = rng(this.seed);
    this.words = beat.lines.flatMap((l) => l.words);
  }
  get t0() { return this.beat.t0; }
  get t1() { return this.beat.t1; }
  get dur() { return this.beat.t1 - this.beat.t0; }
  async build() {}
  update() {}
  events() { return []; }
  texts() { return []; }
  // onset of the n-th spoken word in this beat (clamped)
  w(n) { const ws = this.words; return ws.length ? ws[Math.min(n, ws.length - 1)].t : this.t0 + 0.4; }
  bg(color, fogNear = 12, fogFar = 45) {
    this.scene.background = col(color);
    this.scene.fog = new THREE.Fog(col(color), fogNear, fogFar);
  }
  lights({ key = '#ffffff', keyI = 2.6, rim = '#ffffff', rimI = 30, fill = '#ffffff', fillI = 0.5, envI = 0.6, keyPos = [4, 9, 6], rimPos = [-5, 4, -5], shadowSize = 8 } = {}) {
    const k = new THREE.DirectionalLight(col(key), keyI);
    k.position.set(...keyPos); k.castShadow = true;
    k.shadow.mapSize.set(this.ctx.draft ? 1024 : 2048, this.ctx.draft ? 1024 : 2048);
    const sc = k.shadow.camera; sc.left = -shadowSize; sc.right = shadowSize; sc.top = shadowSize; sc.bottom = -shadowSize; sc.near = 0.5; sc.far = 40;
    k.shadow.bias = -0.0004; k.shadow.normalBias = 0.02; k.shadow.radius = 6;
    this.scene.add(k, k.target);
    const r = new THREE.PointLight(col(rim), rimI, 30, 1.6); r.position.set(...rimPos); this.scene.add(r);
    this.scene.add(new THREE.HemisphereLight(col(fill), col(this.pal.dark), fillI));
    this.scene.environmentIntensity = envI;
    this.key = k; this.rim = r;
    return k;
  }
  hero() { return buildHero(this.ctx.spec.hero, this.pal); }
  // big soft radial glow behind the action so dark scenes never go to flat black
  backdrop(color, pos = [0, 2, -8], size = 16, strength = 0.55) {
    const tex = canvasTex(256, 256, (g, w, h) => {
      const gr = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
      gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.45, 'rgba(255,255,255,.35)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
      g.fillStyle = gr; g.fillRect(0, 0, w, h);
    });
    const m = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshBasicMaterial({ map: tex, color: col(color).multiplyScalar(strength), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false }));
    m.position.set(...pos); m.renderOrder = 10; // drawn last (depth-tested) so it also glows over the distant floor
    this.scene.add(m); return m;
  }
  handheld(t, amt = 1) {
    const c = this.camera;
    c.rotateX(noise1(t * 0.7, 1) * 0.006 * amt);
    c.rotateY(noise1(t * 0.6, 2) * 0.008 * amt);
    c.rotateZ(noise1(t * 0.5, 3) * 0.004 * amt);
  }
  // distance at which an object of width w fills `frac` of the frame width
  fitDist(w, frac = 0.7) {
    const hf = 2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(this.camera.fov) / 2) * this.camera.aspect);
    return w / (frac * 2 * Math.tan(hf / 2));
  }
  // distance at which an object of height h fills `frac` of the frame height
  fitDistH(h, frac) { return h / (frac * 2 * Math.tan(THREE.MathUtils.degToRad(this.camera.fov) / 2)); }
  async text(str, opts = {}) {
    const ar = this.ctx.lang === 'ar';
    const shaped = await this.ctx.shape(str, { font: opts.font || (ar ? 'arabic' : 'sans'), wght: opts.wght || 800 });
    return opts.flat ? textFlat(shaped, opts) : text3d(shaped, opts);
  }
}

// 1. Hero spinning in the dark, sparks on the beat of the words.
class Hook extends Base {
  async build() {
    const p = this.pal;
    this.bg(p.dark, 7, 22);
    this.lights({ key: p.cream, keyI: 1.4, rim: p.red, rimI: 60, rimPos: [-3, 3, -3], fill: p.orange, fillI: 0.25, envI: 0.45 });
    const r2 = new THREE.PointLight(col(p.orange), 40, 20, 1.5); r2.position.set(3.5, 1, -2); this.scene.add(r2);
    this.backdrop(p.red, [0, 7.2, -7], 16, 0.45);
    this.h = this.hero(); this.scene.add(this.h);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), material('gloss', mix(p.dark, '#000', 0.2), { roughness: 0.12 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; this.scene.add(floor);
    this.halo = new THREE.Mesh(new THREE.TorusGeometry(1.0, 0.01, 8, 160), material('glow', p.red, { intensity: 5 }));
    this.halo.position.y = this.h.userData.height * 0.5; this.scene.add(this.halo);
    this.dust = new Dust(140, p.orange, [10, 7, 10], this.seed, 0.014, 4); this.scene.add(this.dust.mesh);
    this.sparks = this.words.slice(0, 4).map((w, i) => { const s = new Sparks(60, [p.red, p.orange, p.cream], this.seed + i, { spread: 0.15 }); this.scene.add(s.mesh); return s; });
  }
  update(t) {
    const lt = t - this.t0, h = this.h.userData.height;
    this.h.rotation.y = lt * 1.6 + Math.sin(lt * 0.8) * 0.3;
    this.h.position.y = 0.25 + Math.sin(lt * 1.7) * 0.06;
    this.halo.rotation.set(Math.PI / 2 + Math.sin(lt) * 0.2, lt * 0.5, 0);
    this.halo.scale.setScalar(1 + 0.08 * Math.sin(lt * 3));
    this.dust.update(t);
    this.sparks.forEach((s, i) => { s.origin.set(Math.sin(i * 2.1) * 0.6, h * 0.55, Math.cos(i * 2.1) * 0.6); s.update(t - this.w(i)); });
    const d = lerp(7.4, 6.3, easeOut(lt / this.dur));
    this.camera.position.set(Math.sin(lt * 0.25) * 0.8, h * 0.7, d);
    this.camera.lookAt(0, h * 0.4, 0);
    this.handheld(t);
  }
  events() { return this.words.slice(0, 4).map((w) => ({ t: w.t, type: 'pop', gain: 0.6 })); }
}

// 2. The name rises letter by letter out of a rippling tile floor.
class Name extends Base {
  async build() {
    const p = this.pal;
    this.bg(p.red, 9, 34);
    this.lights({ key: '#fff4e8', keyI: 3.2, keyPos: [3, 10, 8], rim: p.cream, rimI: 40, rimPos: [-4, 5, -6], fill: p.cream, fillI: 0.6, envI: 0.7, shadowSize: 10 });
    this.floor = new TileFloor(30, 44, 0.55, mix(p.red, p.dark, 0.55), p.orange, this.seed, 16);
    this.scene.add(this.floor.mesh);
    this.title = await this.text(this.ctx.spec.title, { size: 1.0, color: p.cream, side: mix(p.cream, p.orange, 0.6) });
    this.title.position.set(0, 0, 0);
    this.scene.add(this.title);
    this.h = this.hero(); this.h.scale.setScalar(0.62); this.scene.add(this.h);
    this.units = this.title.userData.units;
    // the name lands when the name is spoken; letters follow in quick succession
    const nameWord = this.words.find((w) => w.key) || this.words[Math.min(1, this.words.length - 1)];
    this.tName = nameWord ? nameWord.t - 0.12 : this.t0 + 0.5;
    this.step = Math.min(0.09, 0.6 / Math.max(1, this.units.length));
    this.units.forEach((u, i) => { u.userData.t = this.tName + i * this.step; this.floor.sources.push({ x: u.position.x, z: 0, t0: u.userData.t, amp: 0.35 }); });
    this.floor.sources.push({ x: 0, z: -1.2, t0: this.tName - 0.15, amp: 0.6 });
    this.sparks = new Sparks(120, [p.cream, p.orange, '#ffffff'], this.seed, { spread: 0.5 }); this.scene.add(this.sparks.mesh);
    const tb = new THREE.Box3().setFromObject(this.title);
    this.dist = Math.max(this.fitDist(this.title.userData.width, 0.8), this.fitDistH(tb.max.y - tb.min.y + 0.3, 0.17));
    this.heroScale = 0.9;
  }
  update(t) {
    const lt = t - this.t0;
    this.floor.update(t);
    for (const u of this.units) {
      const k = t - u.userData.t;
      u.visible = k > 0;
      u.position.y = lerp(-1.3, 0.12, backOut(k / 0.42, 2.2));
      u.rotation.x = k < 0 ? 0.6 : (1 - easeOut(k / 0.5)) * 0.6;
    }
    // hero drops in just before the name and keeps spinning beside it
    const W = this.title.userData.width;
    const hk = t - (this.tName - 0.45);
    // the hero slams down behind the name (its impact starts the ripple), then floats above it
    const drop = hk < 0 ? 0 : Math.min(1, hk / 0.3);
    const rise = easeOut(prog(t, this.tName + 0.1, this.tName + 0.9));
    this.h.position.set(0, lerp(lerp(7, 0.0, easeIn(drop)), 1.7 + Math.sin(lt * 2) * 0.05, rise), -1.2);
    this.h.scale.setScalar(this.heroScale);
    this.h.rotation.y = lt * 2.2;
    this.h.rotation.z = 0.12 * Math.sin(lt * 1.3);
    this.sparks.origin.set(0, 0.6, 0.3); this.sparks.update(t - this.tName - this.units.length * this.step * 0.5);
    const d = this.dist * lerp(1.12, 1.0, easeOut(lt / this.dur));
    this.camera.position.set(lerp(-0.5, 0.4, lt / this.dur), d * 0.42, d);
    this.camera.lookAt(0, 1.05, 0);
    this.handheld(t);
  }
  events() {
    const ev = [{ t: this.tName - 0.12, type: 'hit', gain: 1 }];
    this.units.forEach((u) => ev.push({ t: u.userData.t + 0.12, type: 'tick', gain: 0.5 }));
    return ev;
  }
  texts(t) { return t > this.tName + this.units.length * this.step + 0.4 ? [{ obj: this.title, label: 'title' }] : []; }
}

function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t;
}
// small "screens" made from the idea: its own labels (spec.screens), its colours, a silhouette of its hero
function thumbTextures(ctx, n, seed) {
  const pal = ctx.palette, r = rng(seed), ar = ctx.lang === 'ar';
  const labels = ctx.spec.screens && ctx.spec.screens.length ? ctx.spec.screens : [ctx.spec.title];
  const heroCols = ctx.spec.hero.parts.map((p) => pal[p.color] || p.color).filter((c) => /^#/.test(c));
  const cs = [pal.red, pal.orange, pal.cream, pal.blue];
  return Array.from({ length: n }, (_, i) => canvasTex(320, 200, (g, w, h) => {
    const bgc = cs[i % 4], fg = bgc === pal.cream ? pal.dark : '#ffffff';
    g.fillStyle = bgc; g.fillRect(0, 0, w, h);
    // hero silhouette: stacked rounded blocks in the hero's own colours
    const hx = ar ? w * 0.22 : w * 0.78, hc = heroCols.length ? heroCols : [pal.dark];
    for (let k = 0; k < 3; k++) { g.fillStyle = hc[(i + k) % hc.length]; const bw = 46 - k * 10; g.beginPath(); g.roundRect(hx - bw / 2, h * 0.78 - (k + 1) * 34, bw, 32, 10); g.fill(); }
    g.fillStyle = fg; g.textAlign = ar ? 'right' : 'left'; g.direction = ar ? 'rtl' : 'ltr';
    g.font = `800 ${ar ? 34 : 30}px ${ar ? 'Cairo' : 'Inter'}`;
    const label = labels[i % labels.length];
    const x = ar ? w - 18 : 18;
    g.fillText(label.length > 16 ? label.slice(0, 15) + '…' : label, x, 52);
    g.globalAlpha = 0.6; g.fillRect(ar ? w - 18 - 90 - r() * 40 : 18, 70, 90 + r() * 40, 7); g.fillRect(ar ? w - 18 - 60 : 18, 86, 60, 7); g.globalAlpha = 1;
  }));
}

// 3. "It doesn't just X. It Y." -- lines of text turn into coloured blocks as the hero sweeps across.
class Blocks extends Base {
  async build() {
    const p = this.pal, ar = this.ctx.lang === 'ar';
    this.bg(p.dark, 8, 26);
    this.lights({ key: p.cream, keyI: 1.2, rim: p.orange, rimI: 25, fill: p.blue, fillI: 0.35, envI: 0.5 });
    const src = this.beat.code && this.beat.code.length ? this.beat.code : this.ctx.timeline.lines.slice(0, 7).map((l) => l.words.map((w) => w.text).join(' '));
    this.plane = new THREE.Group(); this.scene.add(this.plane);
    const colors = [p.cream, p.orange, p.red, p.blue, p.cream, p.orange];
    this.items = [];
    const lh = 0.62;
    for (let i = 0; i < Math.min(8, src.length + 2); i++) {
      const str = src[i % src.length];
      const shaped = await this.ctx.shape(str, { font: ar ? 'arabic' : 'mono', wght: 500 });
      const txt = textFlat(shaped, { size: 0.3, left: true, mat: new THREE.MeshBasicMaterial({ color: col(p.cream).multiplyScalar(1.6), toneMapped: false }) });
      const x0 = -2.4 + (i % 3) * 0.35;
      const row = new THREE.Group(); row.position.set(x0, -i * lh, 0); this.plane.add(row); row.add(txt);
      // one block per word, the width of the word
      const scale = 0.3 / (shaped.upem * 0.72);
      const ws = new Map();
      shaped.glyphs.forEach((g) => { const a = ws.get(g.word) || [Infinity, -Infinity]; a[0] = Math.min(a[0], g.x * scale); a[1] = Math.max(a[1], (g.x + g.adv) * scale); ws.set(g.word, a); });
      [...ws.values()].forEach(([a, b], k) => {
        const bw = Math.max(0.12, b - a - 0.04);
        const blk = roundedPanel(bw, 0.4, 0.16, 0.08, colors[(i + k * 2) % colors.length], 'gloss');
        blk.position.set((a + b) / 2, 0.1, 0.05); blk.scale.set(1, 0.001, 0.001);
        row.add(blk);
        this.items.push({ blk, x: x0 + (a + b) / 2, row: i, txt });
      });
      this.items.filter((it) => it.row === i).forEach((it) => (it.txt = txt));
    }
    this.plane.rotation.set(-1.0, 0, 0.32);
    this.plane.position.set(0.3, 1.6, -1.5);
    this.h = this.hero(); this.h.scale.setScalar(0.38); this.scene.add(this.h);
    this.trail = new Sparks(140, [p.orange, p.red, p.cream], this.seed, { spread: 1.4, gravity: 0.6 }); this.scene.add(this.trail.mesh);
    this.tSweep = this.w(2) - 0.1;
    this.sweepDur = Math.min(1.6, this.t1 - this.tSweep - 0.6);
    this.items.forEach((it) => (it.t = this.tSweep + ((it.x + 3) / 6) * this.sweepDur * 0.7 + it.row * 0.04));
  }
  update(t) {
    const lt = t - this.t0;
    for (const it of this.items) {
      const k = prog(t, it.t, it.t + 0.28);
      it.blk.scale.set(1, Math.max(0.001, backOut(k, 2)), Math.max(0.001, backOut(k, 2)));
    }
    // each line's text squashes away as its blocks grow
    for (const txt of new Set(this.items.map((it) => it.txt))) {
      const k = Math.max(...this.items.filter((q) => q.txt === txt).map((q) => prog(t, q.t, q.t + 0.3)));
      txt.scale.y = Math.max(0.001, 1 - k);
    }
    // hero sweeps over the lines, just ahead of the conversion front
    const sk = prog(t, this.tSweep - 0.25, this.tSweep + this.sweepDur);
    const hp = new THREE.Vector3(lerp(-3.2, 3.4, easeInOut(sk)), 0, 0.9);
    this.plane.localToWorld(hp.set(hp.x, -1.6 - Math.sin(sk * Math.PI) * 0.6, 0.9));
    this.h.position.copy(sk > 0 && sk < 1 ? hp : sk <= 0 ? this.plane.localToWorld(new THREE.Vector3(-3.4, -1.0, 1.2)) : this.plane.localToWorld(new THREE.Vector3(3.6, -2.2, 1.2)));
    this.h.rotation.set(0.4, lt * 4, 0.3);
    this.trail.origin.copy(this.h.position); this.trail.update(t - this.tSweep + 0.2);
    this.camera.position.set(lerp(0.6, -0.2, lt / this.dur), 1.6, lerp(10.5, 9.4, easeOut(lt / this.dur)));
    this.camera.lookAt(0, 0.2, 0);
    this.handheld(t);
  }
  events() {
    const ev = [{ t: this.tSweep - 0.15, type: 'whoosh', gain: 0.5 }];
    const rows = new Map(); this.items.forEach((it) => { if (!rows.has(it.row)) rows.set(it.row, it.t); });
    rows.forEach((t) => ev.push({ t: t + 0.05, type: 'pop', gain: 0.35 }));
    return ev;
  }
}

// 4. Pieces fly in and assemble into a finished design (an app / poster card), the hero lands last.
class Assemble extends Base {
  async build() {
    const p = this.pal;
    this.bg(p.orange, 10, 40);
    this.lights({ key: '#fff1e0', keyI: 3.0, keyPos: [-4, 10, 7], rim: p.cream, rimI: 20, fill: p.cream, fillI: 0.9, envI: 0.8, shadowSize: 7 });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), material('matte', p.orange)); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; this.scene.add(floor);
    this.card = new THREE.Group(); this.scene.add(this.card);
    const W = 3.0, H = 4.6;
    const base = roundedPanel(W, H, 0.14, 0.18, p.cream, 'satin'); this.card.add(base); this.base = base;
    const L = (x, y, w, h, c, d = 0.08, kind = 'gloss') => { const m = roundedPanel(w, h, d, Math.min(w, h) * 0.18, c, kind); m.userData.home = new THREE.Vector3(x, y, 0.07 + d / 2); return m; };
    const ar = this.ctx.lang === 'ar';
    const design = this.beat.design || this.ctx.spec.design || {};
    const T = async (str, x, y, size, color, wght = 800) => {
      const g = await this.text(str, { flat: true, size, wght, mat: new THREE.MeshBasicMaterial({ color: col(color) }) });
      const s = Math.min(1, (W - 0.5) / g.userData.width); g.scale.setScalar(s);
      const holder = new THREE.Group(); holder.add(g); holder.userData.home = new THREE.Vector3(x, y, 0.1); return holder;
    };
    const img = L(0, 0.55, 2.6, 1.7, '#ffffff', 0.06, 'satin');
    img.material.map = thumbTextures(this.ctx, 1, this.seed + 9)[0]; img.material.needsUpdate = true;
    this.pieces = [await T(design.heading || this.ctx.spec.title, 0, 1.85, 0.36, p.dark), img];
    for (const [i, row] of (design.rows || []).slice(0, 2).entries()) this.pieces.push(await T(row, 0, -0.62 - i * 0.42, 0.2, mix(p.dark, p.cream, 0.25), 600));
    const tiles = (design.tiles || []).slice(0, 3);
    // labels ride on their tile / button so they always land together
    const onPiece = async (piece, str, size, depth) => {
      const g = await this.text(str, { flat: true, size, wght: 700, mat: new THREE.MeshBasicMaterial({ color: col('#ffffff') }) });
      const w = piece.geometry.boundingBox ? piece.geometry.boundingBox.max.x - piece.geometry.boundingBox.min.x : 0.7;
      g.scale.setScalar(Math.min(1, (w - 0.12) / g.userData.width)); g.position.set(0, -size * 0.35, depth / 2 + 0.01); piece.add(g);
    };
    for (const [i, label] of tiles.entries()) { const tile = L((i - (tiles.length - 1) / 2) * 0.9, -1.55, 0.78, 0.62, [p.blue, p.orange, p.red][i % 3]); tile.geometry.computeBoundingBox(); await onPiece(tile, label, 0.14, 0.08); this.pieces.push(tile); }
    if (design.button) { const b = L(0, -2.1, 1.8, 0.32, p.red); b.geometry.computeBoundingBox(); await onPiece(b, design.button, 0.15, 0.08); this.pieces.push(b); }
    const r = this.r;
    this.pieces.forEach((m, i) => { this.card.add(m); m.userData.from = new THREE.Vector3((r() - 0.5) * 12, (r() - 0.2) * 10, 4 + r() * 6); m.userData.spin = new THREE.Euler((r() - 0.5) * 6, (r() - 0.5) * 6, (r() - 0.5) * 6); });
    this.card.rotation.set(-0.62, 0, 0.12); this.card.position.set(0, 2.55, 0);
    this.h = this.hero(); this.h.scale.setScalar(0.62); this.scene.add(this.h);
    // pieces arrive on the words, the rest in quick succession
    const ws = this.words.map((w) => w.t);
    const startT = Math.max(this.t0 + 0.4, (ws[0] ?? this.t0 + 0.4) - 0.05);
    this.pieces.forEach((m, i) => (m.userData.t = i < ws.length ? Math.max(startT + i * 0.1, ws[i] - 0.05) : startT + i * 0.16));
    this.tHero = Math.min(this.t1 - 0.7, Math.max(...this.pieces.map((m) => m.userData.t)) + 0.25);
    this.puff = new Sparks(90, [p.cream, '#ffffff', p.red], this.seed, { spread: 0.1, gravity: 2 }); this.scene.add(this.puff.mesh);
  }
  update(t) {
    const lt = t - this.t0;
    const kb = prog(t, this.t0 + 0.02, this.t0 + 0.45);
    this.base.scale.setScalar(Math.max(0.001, backOut(kb, 1.4)));
    this.base.rotation.z = (1 - easeOut(kb)) * 0.6;
    for (const m of this.pieces) {
      const k = prog(t, m.userData.t, m.userData.t + 0.42);
      const e = backOut(k, 1.3);
      m.visible = k > 0;
      m.position.lerpVectors(m.userData.from, m.userData.home, e);
      m.rotation.set(m.userData.spin.x * (1 - easeOut(k)), m.userData.spin.y * (1 - easeOut(k)), m.userData.spin.z * (1 - easeOut(k)));
    }
    const home = this.card.localToWorld(new THREE.Vector3(0, 0.75, 0.15));
    const hk = prog(t, this.tHero, this.tHero + 0.5);
    this.h.position.set(home.x, lerp(6, home.y, easeIn(Math.min(1, hk * 1.6))) + (hk >= 0.62 ? 0.12 * Math.sin((hk - 0.62) * 9) * Math.exp(-(hk - 0.62) * 8) : 0), home.z);
    this.h.rotation.y = lt * 1.5;
    this.h.visible = hk > 0;
    this.puff.origin.copy(home); this.puff.update(t - this.tHero - 0.3);
    const d = lerp(10.2, 9.0, easeOut(lt / this.dur));
    this.camera.position.set(Math.sin(lt * 0.4) * 0.6, 3.6, d);
    this.camera.lookAt(0, 2.3, 0);
    this.handheld(t);
  }
  events() { return [...this.pieces.map((m) => ({ t: m.userData.t + 0.3, type: 'pop', gain: 0.5 })), { t: this.tHero + 0.3, type: 'hit', gain: 0.7 }]; }
}

// 5. One item multiplies into hundreds.
class Multiply extends Base {
  async build() {
    const p = this.pal;
    this.bg(p.blue, 14, 60);
    this.lights({ key: '#ffffff', keyI: 2.6, keyPos: [5, 12, 6], rim: p.cream, rimI: 30, fill: '#ffffff', fillI: 0.9, envI: 0.8, shadowSize: 14 });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(200, 200), material('satin', mix(p.blue, '#ffffff', 0.15))); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; this.scene.add(floor);
    this.h = this.hero(); this.scene.add(this.h);
    // instanced copies of every hero part
    const N = this.ctx.draft ? 360 : 520, r = this.r;
    this.cells = [];
    const side = Math.ceil(Math.sqrt(N * 1.3));
    for (let i = 0; i < side; i++) for (let j = 0; j < side; j++) {
      const x = (i - (side - 1) / 2) * 1.35 + (r() - 0.5) * 0.3, z = -(j) * 1.35 + 3 + (r() - 0.5) * 0.3;
      const d = Math.hypot(x, z);
      if (d < 1.2 || this.cells.length >= N) continue;
      this.cells.push({ x, z, d, ry: r() * Math.PI * 2, s: 0.75 + r() * 0.2 });
    }
    this.cells.sort((a, b) => a.d - b.d);
    this.h.updateMatrixWorld(true);
    this.inst = [];
    this.h.traverse((m) => {
      if (!m.isMesh) return;
      const im = new THREE.InstancedMesh(m.geometry, m.material, this.cells.length);
      im.castShadow = true; im.receiveShadow = true; im.frustumCulled = false;
      this.inst.push({ im, local: m.matrixWorld.clone() });
      this.scene.add(im);
    });
    this.tGo = this.w(1) - 0.1; // copies start on the second word
    this.cells.forEach((c, i) => (c.t = this.tGo + c.d * 0.055 + (i % 7) * 0.01));
    this._m = new THREE.Matrix4(); this._g = new THREE.Matrix4();
  }
  update(t) {
    const lt = t - this.t0;
    this.h.rotation.y = lt * 1.2;
    this.cells.forEach((c, i) => {
      const k = prog(t, c.t, c.t + 0.35);
      const s = k <= 0 ? 0.0001 : backOut(k, 2.4) * c.s;
      const y = k <= 0 ? 0 : (1 - easeOut(k)) * 1.2;
      this._g.compose(new THREE.Vector3(c.x, y, c.z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, c.ry + lt * 0.8, 0)), new THREE.Vector3(s, s, s));
      for (const { im, local } of this.inst) { this._m.multiplyMatrices(this._g, local); im.setMatrixAt(i, this._m); }
    });
    for (const { im } of this.inst) im.instanceMatrix.needsUpdate = true;
    const k = easeInOut(prog(t, this.tGo - 0.2, this.t1));
    this.camera.position.set(lerp(0.4, 2.0, k), lerp(2.3, 9.5, k), lerp(5.2, 11, k));
    this.camera.lookAt(0, lerp(1.1, 0, k), lerp(0, -5, k));
    this.handheld(t);
  }
  events() { const ev = [{ t: this.tGo, type: 'pop', gain: 0.8 }]; for (let i = 0; i < 10; i++) ev.push({ t: this.tGo + 0.12 + i * 0.09, type: 'tick', gain: 0.4 - i * 0.03 }); return ev; }
}

// 6. A moving timeline with a glowing playhead; the spoken words pop up as pills on it.
class Timeline extends Base {
  async build() {
    const p = this.pal, ar = this.ctx.lang === 'ar';
    this.bg(mix(p.dark, p.red, 0.25), 8, 30);
    this.lights({ key: '#ffe8d8', keyI: 1.8, keyPos: [2, 10, 6], rim: p.orange, rimI: 30, fill: p.red, fillI: 0.5, envI: 0.6 });
    this.track = new THREE.Group(); this.scene.add(this.track);
    const tex = thumbTextures(this.ctx, 8, this.seed);
    const r = this.r;
    this.clips = [];
    for (let row = 0; row < 4; row++) {
      let x = -6;
      while (x < 40) {
        const w = 1.0 + r() * 2.2;
        const m = roundedPanel(w - 0.08, 0.7, 0.18, 0.08, '#ffffff', 'satin');
        m.material.map = tex[Math.floor(r() * tex.length)]; m.material.needsUpdate = true;
        m.position.set(x + w / 2, 0.09, -row * 1.0);
        m.rotation.x = -Math.PI / 2;
        this.track.add(m); this.clips.push({ m, x0: x, x1: x + w, row, hit: false });
        x += w;
      }
    }
    const base = new THREE.Mesh(new THREE.PlaneGeometry(200, 60), material('gloss', mix(p.dark, '#000', 0.2), { roughness: 0.25 })); base.rotation.x = -Math.PI / 2; base.position.y = -0.01; base.receiveShadow = true; this.scene.add(base);
    // playhead
    this.ph = new THREE.Group(); this.scene.add(this.ph);
    const beam = new THREE.Mesh(new THREE.BoxGeometry(0.05, 4.6, 0.05), material('glow', p.cream, { intensity: 6 })); beam.position.y = 2.3; this.ph.add(beam);
    const glow = new THREE.Mesh(new THREE.PlaneGeometry(0.9, 6), new THREE.MeshBasicMaterial({ color: col(p.orange).multiplyScalar(1.2), transparent: true, opacity: 0.18, blending: THREE.AdditiveBlending, depthWrite: false })); glow.position.set(0, 2.3, 0.02); this.ph.add(glow);
    const line = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.02, 4.4), material('glow', p.cream, { intensity: 6 })); line.position.set(0, 0.2, -1.5); this.ph.add(line);
    this.h = this.hero(); this.h.scale.setScalar(0.55); this.h.position.set(0, 4.62, -0.6); this.ph.add(this.h);
    this.ph.position.set(0, 0, 0.5);
    // spoken words as pills that land on the timeline at their onsets
    this.pills = [];
    for (const [k, w] of this.words.entries()) {
      const shaped = await this.ctx.shape(w.text, { font: ar ? 'arabic' : 'sans', wght: 700 });
      const label = textFlat(shaped, { size: 0.27, mat: new THREE.MeshBasicMaterial({ color: col(k % 3 === 1 ? '#ffffff' : p.dark) }) });
      const pw = label.userData.width + 0.38;
      const pill = roundedPanel(pw, 0.54, 0.28, 0.26, k % 3 === 1 ? p.red : p.cream, 'gloss');
      label.position.z = 0.15; label.position.y = -0.09; pill.add(label);
      pill.userData = { t: w.t, w: pw, k };
      this.scene.add(pill); this.pills.push(pill);
    }
    this.speed = 2.6;
  }
  update(t) {
    const lt = t - this.t0;
    this.track.position.x = -lt * this.speed;
    for (const c of this.clips) {
      const cx0 = c.x0 + this.track.position.x, cx1 = c.x1 + this.track.position.x;
      const under = cx0 < 0 && cx1 > 0;
      c.m.material.emissive = c.m.material.emissive || new THREE.Color();
      c.m.position.y = 0.09 + (under ? 0.12 : 0);
    }
    // pills pop up on their word's onset; layoutPills places them
    for (const pl of this.pills) {
      const k = t - pl.userData.t;
      pl.visible = k >= 0;
      if (!pl.visible) continue;
      pl.scale.setScalar(Math.max(0.001, backOut(Math.min(1, k / 0.3), 2.2)));
      pl.rotation.set(0, 0, (1 - Math.min(1, k / 0.3)) * 0.3);
    }
    this.h.rotation.y = lt * 2;
    const side = this.seed % 2 ? 1 : -1, v = (this.seed % 5) / 4;
    this.camera.position.set(side * lerp(1.6 + v, 0.9 + v, lt / this.dur), 3.4 + v * 1.4, 10.8 - v);
    this.camera.lookAt(side * 0.3, 2.9, -1);
    this.camera.rotateZ(side * (0.02 + v * 0.02));
    this.cx = 0.2 * this.camera.position.x + 0.24 * side;
    this.layoutPills(t);
    this.handheld(t);
  }
  // arrange visible pills in a centred stack of up to 3 per row, newest at the bottom right
  layoutPills(t) {
    const vis = this.pills.filter((p) => p.visible);
    const rows = [];
    let cur = [], wsum = 0;
    vis.forEach((p) => { if (cur.length && wsum + p.userData.w > 2.3) { rows.push(cur); cur = []; wsum = 0; } cur.push(p); wsum += p.userData.w + 0.12; });
    if (cur.length) rows.push(cur);
    const shown = rows.slice(-2);
    rows.slice(0, -2).flat().forEach((p) => (p.visible = false));
    shown.forEach((rw, ri) => {
      const total = rw.reduce((a, p) => a + p.userData.w + 0.12, -0.12);
      let x = (this.cx || 0) - total / 2;
      const ar = this.ctx.lang === 'ar';
      const ordered = ar ? [...rw].reverse() : rw;
      ordered.forEach((p) => { p.position.x = x + p.userData.w / 2; p.position.y = 3.95 - ri * 0.8; p.position.z = 1.4; x += p.userData.w + 0.12; });
    });
  }
  events() {
    const ev = this.pills.map((p) => ({ t: p.userData.t, type: 'pop', gain: 0.45 }));
    for (const c of this.clips) { const tc = this.t0 + c.x0 / this.speed; if (tc > this.t0 && tc < this.t1 && c.row === 0) ev.push({ t: tc, type: 'tick', gain: 0.3 }); }
    return ev;
  }
  texts(t) { return this.pills.filter((p) => p.visible && t - p.userData.t > 0.3).map((p) => ({ obj: p, label: 'pill' })); }
}

// 7. Wireframe -> solid -> lit object in a warm room.
class Wireframe extends Base {
  async build() {
    const p = this.pal;
    this.bgCol = col(mix(p.dark, '#000', 0.3)); this.litCol = col(mix(p.orange, p.cream, 0.25));
    this.scene.background = this.bgCol.clone(); this.scene.fog = new THREE.Fog(this.bgCol.clone(), 10, 30);
    this.lights({ key: '#ffd9b0', keyI: 0.0, keyPos: [-5, 8, 5], rim: p.orange, rimI: 0, fill: p.cream, fillI: 0.05, envI: 0.05 });
    // room: floor, back wall with an arch, striped light from blinds
    const wallMat = material('matte', '#ffffff'); wallMat.map = stripeTexture(mix(p.orange, p.cream, 0.35), mix(p.orange, p.red, 0.35), 10, 0.55, 1024, 1024);
    this.wallMat = wallMat;
    const shape = new THREE.Shape(); shape.moveTo(-8, -1); shape.lineTo(8, -1); shape.lineTo(8, 10); shape.lineTo(-8, 10); shape.lineTo(-8, -1);
    const hole = new THREE.Path(); hole.moveTo(-1.3, 0); hole.lineTo(1.3, 0); hole.lineTo(1.3, 2.6); hole.absarc(0, 2.6, 1.3, 0, Math.PI, false); hole.lineTo(-1.3, 0); shape.holes.push(hole);
    const wall = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: 0.6, bevelEnabled: false }), wallMat); wall.position.set(0.9, 0, -2.6); wall.receiveShadow = true; wall.castShadow = true; this.scene.add(wall);
    const niche = new THREE.Mesh(new THREE.PlaneGeometry(4, 6), material('matte', mix(p.red, p.orange, 0.3))); niche.position.set(0.9, 2, -3.0); this.scene.add(niche);
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(40, 40), material('satin', mix(p.orange, p.cream, 0.2))); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; this.scene.add(floor);
    this.room = [wall, niche, floor];
    this.backdrop(p.orange, [0.9, 2.2, -2.9], 7, 0.45);
    const ped = new THREE.Mesh(new THREE.CylinderGeometry(1.0, 1.05, 0.5, 64), material('satin', p.cream)); ped.position.y = 0.25; ped.castShadow = ped.receiveShadow = true; this.scene.add(ped);
    this.ped = ped;
    const ball = new THREE.Mesh(new THREE.SphereGeometry(0.28, 48, 32), material('gloss', p.dark)); ball.position.set(1.5, 0.28, 0.6); ball.castShadow = true; this.scene.add(ball);
    this.h = this.hero(); this.h.position.y = 0.5; this.scene.add(this.h);
    this.solidMats = [];
    this.h.traverse((m) => { if (m.isMesh) { m.material = m.material.clone(); m.material.transparent = true; m.material.opacity = 0; this.solidMats.push(m.material); } });
    this.wire = wireOf(this.h, p.orange, 5, 3 * this.ctx.W / 1080, [this.ctx.W, this.ctx.H]); this.wire.position.copy(this.h.position); this.wire.scale.copy(this.h.scale); this.scene.add(this.wire);
    const n = this.words.length;
    this.tWire = this.t0 + 0.05;
    this.tSolid = this.words[Math.floor(n * 0.45)]?.t ?? this.t0 + this.dur * 0.45;
    this.tLit = this.words[Math.floor(n * 0.75)]?.t ?? this.t0 + this.dur * 0.7;
    this.sparks = new Sparks(80, [p.orange, p.cream], this.seed, { spread: 0.6, gravity: 1 }); this.scene.add(this.sparks.mesh);
  }
  update(t) {
    const lt = t - this.t0;
    const kw = prog(t, this.tWire, this.tSolid);
    this.wire.userData.reveal(kw);
    const ks = prog(t, this.tSolid, this.tSolid + 0.5);
    this.solidMats.forEach((m) => { m.opacity = ks; m.transparent = ks < 1; m.depthWrite = ks > 0.5; });
    this.wire.userData.mat.opacity = 1 - prog(t, this.tSolid + 0.2, this.tLit + 0.2) * 0.85;
    const kl = easeOut(prog(t, this.tLit, this.tLit + 0.5));
    this.key.intensity = lerp(0.5, 3.4, kl) + ks * 0.3;
    this.rim.intensity = lerp(14, 40, kl);
    this.scene.environmentIntensity = lerp(0.08, 0.7, kl) + ks * 0.1;
    this.scene.background.copy(this.bgCol).lerp(this.litCol, kl);
    this.scene.fog.color.copy(this.scene.background);
    this.wallMat.color.setScalar(lerp(0.16, 1, kl));
    this.h.rotation.y = lt * 0.9;
    this.wire.rotation.y = this.h.rotation.y;
    this.sparks.origin.set(0, 1.6, 0.4); this.sparks.update(t - this.tLit);
    const d = lerp(8.4, 7.2, easeOut(lt / this.dur));
    this.camera.position.set(lerp(-1.4, 0.8, lt / this.dur), 2.4, d);
    this.camera.lookAt(0.2, 1.45, 0);
    this.handheld(t);
  }
  flash(t) { return 0.25 * Math.exp(-Math.max(0, t - this.tLit) * 10) * (t > this.tLit ? 1 : 0); }
  events() { return [{ t: this.tWire + 0.1, type: 'tick', gain: 0.4 }, { t: this.tSolid, type: 'pop', gain: 0.6 }, { t: this.tLit, type: 'hit', gain: 0.6 }]; }
}

// 8. The question: the hero, huge, turning slowly in the dark.
class Question extends Base {
  async build() {
    const p = this.pal;
    this.bg(p.dark, 6, 20);
    this.lights({ key: p.cream, keyI: 1.6, keyPos: [3, 6, 5], rim: p.red, rimI: 80, rimPos: [-2.5, 3, -2], fill: p.blue, fillI: 0.2, envI: 0.7 });
    const r2 = new THREE.PointLight(col(p.orange), 50, 15, 1.4); r2.position.set(2.5, 0.5, -1.5); this.scene.add(r2);
    this.backdrop(p.red, [0, 5.5, -5], 12, 0.45);
    this.h = this.hero(); this.scene.add(this.h);
    this.dust = new Dust(90, p.cream, [6, 5, 6], this.seed, 0.01, 2); this.scene.add(this.dust.mesh);
  }
  update(t) {
    const lt = t - this.t0, h = this.h.userData.height;
    this.h.rotation.set(0.25, lt * 0.55 + 0.6, -0.35);
    this.h.position.set(0, -0.1, 0);
    this.dust.update(t);
    const d = lerp(3.9, 3.3, easeOut(lt / this.dur));
    this.camera.position.set(0.3, h * 0.5, d);
    this.camera.lookAt(0, h * 0.48, 0);
    this.handheld(t, 0.6);
  }
}

// 9. A wall of screens that bursts outward (into the reveal).
class Wall extends Base {
  async build() {
    const p = this.pal;
    this.bg(p.dark, 10, 40);
    this.lights({ key: '#ffffff', keyI: 0.6, rim: p.orange, rimI: 10, fill: '#ffffff', fillI: 0.3, envI: 0.3 });
    const tex = thumbTextures(this.ctx, 12, this.seed);
    const r = this.r;
    const N = this.ctx.draft ? 300 : 420;
    this.screens = [];
    const groups = tex.map((tx) => {
      const im = new THREE.InstancedMesh(new RoundedBoxGeometry(1.0, 0.62, 0.04, 2, 0.03), new THREE.MeshStandardMaterial({ map: tx, emissive: '#ffffff', emissiveMap: tx, emissiveIntensity: 1.25, roughness: 0.4 }), Math.ceil(N / tex.length) + 1);
      im.frustumCulled = false; im.count = 0; this.scene.add(im); return im;
    });
    // screens on the inside of a sphere-ish tunnel around the camera axis
    for (let i = 0; i < N; i++) {
      const a = r() * Math.PI * 2, z = -2 - r() * 26, rad = 2.6 + r() * 1.6 + Math.max(0, -z - 10) * 0.08;
      const g = groups[i % groups.length];
      const s = { im: g, idx: g.count++, pos: new THREE.Vector3(Math.cos(a) * rad * 0.62, Math.sin(a) * rad, z), a, spin: new THREE.Vector3(r() - 0.5, r() - 0.5, r() - 0.5).multiplyScalar(8), vel: 4 + r() * 10, d: r() };
      this.screens.push(s);
    }
    this.backdrop(p.orange, [0, 0, -30], 30, 0.5);
    this.h = this.hero(); this.h.scale.setScalar(0.5); this.h.position.set(0, -0.5, -9); this.scene.add(this.h);
    this.ring = new THREE.Mesh(new THREE.TorusGeometry(0.6, 0.05, 8, 96), material('glow', p.orange, { intensity: 8 })); this.ring.position.set(0, 0, -9); this.scene.add(this.ring);
    this.tBurst = this.t1 - 0.55;
    this._m = new THREE.Matrix4(); this._q = new THREE.Quaternion(); this._e = new THREE.Euler();
  }
  update(t) {
    const lt = t - this.t0;
    const kb = Math.max(0, t - this.tBurst);
    for (const s of this.screens) {
      const p = s.pos.clone();
      // face the axis
      const look = Math.atan2(p.y, p.x);
      this._e.set(0, 0, 0);
      const out = new THREE.Vector3(p.x, p.y, 0).normalize();
      if (kb > 0) { p.addScaledVector(out, s.vel * kb * kb * 3 + kb * 2); p.z += s.vel * kb * 2.5; }
      this._q.setFromEuler(new THREE.Euler(-out.y * 0.9 + s.spin.x * kb, out.x * 0.9 + s.spin.y * kb, s.spin.z * kb * 0.5));
      const sc = 1 + kb * 0.5;
      this._m.compose(p, this._q, new THREE.Vector3(sc, sc, sc));
      s.im.setMatrixAt(s.idx, this._m);
    }
    this.scene.children.forEach((c) => { if (c.isInstancedMesh) c.instanceMatrix.needsUpdate = true; });
    this.h.rotation.y = lt * 2;
    const pulse = Math.max(0, t - (this.tBurst - 0.25));
    this.ring.scale.setScalar(1 + pulse * 14);
    this.ring.material.emissiveIntensity = 8 * Math.exp(-pulse * 3);
    this.ring.visible = pulse > 0;
    const zc = lerp(4, -3.5, easeIn(prog(t, this.t0, this.t1)) * 0.6 + prog(t, this.t0, this.t1) * 0.4);
    this.camera.position.set(0, 0, zc);
    this.camera.lookAt(0, 0, zc - 10);
    this.camera.rotateZ(lt * 0.25);
    this.handheld(t);
  }
  flash(t) { return 0.35 * Math.exp(-Math.max(0, t - this.tBurst) * 6) * (t > this.tBurst ? 1 : 0); }
  events() { return [{ t: this.tBurst, type: 'hit', gain: 0.6 }, { t: this.tBurst + 0.1, type: 'whoosh', gain: 0.8 }]; }
}

// 10. The reveal: the name + hero in the dark, sparks everywhere.
class Reveal extends Base {
  async build() {
    const p = this.pal;
    this.bg(mix(p.dark, '#000', 0.4), 16, 45);
    this.lights({ key: '#fff6ea', keyI: 2.6, keyPos: [2, 6, 8], rim: p.orange, rimI: 50, rimPos: [-3, 4, -3], fill: p.blue, fillI: 0.3, envI: 0.8 });
    this.backdrop(p.orange, [0, 1.2, -7], 18, 0.32);
    this.title = await this.text(this.ctx.spec.title, { size: 1.0, color: p.cream, side: mix(p.cream, p.orange, 0.5), unit: 'word' });
    this.scene.add(this.title);
    this.h = this.hero(); this.h.scale.setScalar(0.8); this.scene.add(this.h);
    this.stars = new Dust(260, p.cream, [14, 12, 10], this.seed, 0.012, 5); this.stars.mesh.position.set(0, -3, -4); this.scene.add(this.stars.mesh);
    this.sparks = [0, 1].map((i) => { const s = new Sparks(120, [p.orange, p.cream, p.red], this.seed + i, { spread: 0.25, gravity: 1.5 }); this.scene.add(s.mesh); return s; });
    const tb = new THREE.Box3().setFromObject(this.title);
    this.dist = Math.max(this.fitDist(this.title.userData.width, 0.7), this.fitDistH(tb.max.y - tb.min.y + 0.3, 0.17));
    const front = new THREE.DirectionalLight(col('#fff3e6'), 1.6); front.position.set(0, 1.5, 10); this.scene.add(front);
  }
  update(t) {
    const lt = t - this.t0;
    const k = expoOut(lt / 0.7);
    this.title.position.set(0, 0.55, lerp(-14, 0, k));
    this.title.rotation.y = (1 - k) * 0.5;
    this.h.position.set(0, lerp(6, 1.75, easeOut(lt / 0.6)), -0.4);
    this.h.rotation.y = lt * 1.4 + 0.4;
    this.stars.update(t);
    this.sparks[0].origin.set(-0.8, 1.6, 0); this.sparks[0].update(lt - 0.15);
    this.sparks[1].origin.set(0.8, 0.0, 0.2); this.sparks[1].update(lt - 0.45);
    const d = this.dist * lerp(1.02, 0.97, lt / this.dur);
    this.camera.position.set(0, 1.4, d);
    this.camera.lookAt(0, 1.05, 0);
    this.handheld(t);
  }
  events() { return [{ t: this.t0 + 0.6, type: 'pop', gain: 0.5 }]; }
  texts(t) { return t - this.t0 > 0.8 ? [{ obj: this.title, label: 'title' }] : []; }
}

// 11. Heavy words fall: "No X. No Y. Just Z." each line drops on its words and lands with a thud.
class Fall extends Base {
  async build() {
    const p = this.pal;
    this.bg(p.cream, 12, 40);
    this.lights({ key: '#fff6e8', keyI: 3.2, keyPos: [-3, 11, 7], rim: p.orange, rimI: 15, fill: '#ffffff', fillI: 1.0, envI: 0.8, shadowSize: 8 });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), material('matte', p.cream)); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; this.scene.add(floor);
    this.lineObjs = [];
    const n = this.beat.lines.length;
    for (const [i, L] of this.beat.lines.entries()) {
      const str = L.words.map((w) => w.text).join(' ');
      const last = i === n - 1;
      const g = await this.text(str, { size: 0.62, color: last ? p.blue : p.red, side: mix(last ? p.blue : p.red, p.dark, 0.35), unit: 'word' });
      g.userData.t = L.words[0].t - 0.08;
      g.userData.units.forEach((u, k) => (u.userData.t = (L.words[k] ? L.words[k].t : L.words[0].t) - 0.1));
      this.scene.add(g); this.lineObjs.push(g);
    }
    this.maxW = Math.max(...this.lineObjs.map((g) => g.userData.width));
    this.h = this.hero(); this.h.scale.setScalar(0.75); this.scene.add(this.h);
    this.tHero = this.lineObjs[this.lineObjs.length - 1].userData.t + 0.15;
    this.dust = new Sparks(80, [p.orange, p.red, '#ffffff'], this.seed, { spread: 0.1, gravity: 4, intensity: 2 }); this.scene.add(this.dust.mesh);
    this.dist = this.fitDist(this.maxW, 0.74);
    this.bg(p.cream, this.dist + 4, this.dist + 40); // fog starts behind the words, never on them
  }
  update(t) {
    const lt = t - this.t0;
    const n = this.lineObjs.length, LH = 0.98;
    let shake = 0, squash = 0;
    // lines stack up: each new line falls onto the previous one; the stack squashes on impact
    this.lineObjs.forEach((g, i) => {
      g.position.set(0, (n - 1 - i) * 0, 0);
      for (const u of g.userData.units) {
        const k = t - u.userData.t;
        u.visible = k > -0.4;
        const fallY = k < 0 ? 7 * (-k / 0.4) ** 1.6 : 0;
        const b = k >= 0 ? Math.abs(Math.sin(k * 14)) * Math.exp(-k * 10) * 0.18 : 0;
        u.position.y = fallY + b;
        u.rotation.z = k < 0 ? (u.userData.order % 2 ? 0.25 : -0.25) * (-k / 0.4) : 0;
        if (k >= 0 && k < 0.15) { shake = Math.max(shake, 1 - k / 0.15); if (i > 0) squash = Math.max(squash, 1 - k / 0.15); }
      }
    });
    // stack order: first line at the bottom
    this.lineObjs.forEach((g, i) => { g.position.y = i * LH * (i ? 1 - squash * 0.04 : 1); g.position.z = -i * 0.05; });
    const top = (n - 1) * LH + LH;
    const hk = prog(t, this.tHero - 0.35, this.tHero);
    this.h.visible = hk > 0;
    this.h.position.set(0, top - 0.05 + lerp(8, 0, easeIn(hk)) + (hk >= 1 ? Math.abs(Math.sin((t - this.tHero) * 10)) * Math.exp(-(t - this.tHero) * 7) * 0.25 : 0), -0.1);
    this.h.rotation.y = 0.5 + lt * 0.6;
    if (t > this.tHero && t < this.tHero + 0.15) shake = Math.max(shake, 1.5);
    this.dust.origin.set(0, top, 0); this.dust.update(t - this.tHero);
    const d = this.dist;
    this.camera.position.set(0, 1.7, d);
    this.camera.lookAt(0, 0.7 + (top - 2.4) * 0.5, 0);
    this.camera.translateY(shake * 0.05 * Math.sin(t * 90));
    this.handheld(t);
  }
  events() { return [...this.lineObjs.flatMap((g) => g.userData.units.map((u) => ({ t: u.userData.t, type: 'hit', gain: 0.55 }))), { t: this.tHero, type: 'hit', gain: 0.9 }]; }
  texts(t) {
    // every line whose words have all landed
    return this.lineObjs.filter((g) => t > Math.max(...g.userData.units.map((u) => u.userData.t)) + 0.3).map((g) => ({ obj: g, label: 'fall' }));
  }
}

// 12. The prompt bar is typed, the hero pops out of the send button, then the handle.
class Prompt extends Base {
  async build() {
    const p = this.pal, ar = this.ctx.lang === 'ar';
    this.bg(mix(p.cream, p.orange, 0.35), 10, 36);
    this.lights({ key: '#fff6e8', keyI: 2.8, keyPos: [-2, 9, 8], rim: p.orange, rimI: 15, fill: '#ffffff', fillI: 1.0, envI: 0.9, shadowSize: 6 });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), material('matte', mix(p.cream, p.orange, 0.35))); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; this.scene.add(floor);
    this.bar = new THREE.Group(); this.scene.add(this.bar);
    const BW = 3.3;
    const body = roundedPanel(BW, 0.62, 0.32, 0.3, '#ece6dc', 'satin'); this.bar.add(body);
    this.btn = new THREE.Mesh(new THREE.SphereGeometry(0.24, 48, 32), material('gloss', p.red)); this.btn.scale.z = 0.5;
    this.btn.position.set(ar ? -BW / 2 + 0.36 : BW / 2 - 0.36, 0, 0.17); this.bar.add(this.btn);
    const promptText = this.beat.prompt || this.ctx.spec.title;
    const shaped = await this.ctx.shape(promptText, { font: ar ? 'arabic' : 'sans', wght: 600 });
    this.typed = textFlat(shaped, { size: 0.2, left: true, mat: new THREE.MeshBasicMaterial({ color: col(p.dark) }) });
    const tw = this.typed.userData.width;
    const avail = BW - 0.95;
    const s = Math.min(1, avail / tw);
    this.typed.scale.setScalar(s);
    this.typed.position.set(ar ? BW / 2 - 0.25 - tw * s : -BW / 2 + 0.25, -0.06, 0.17);
    this.bar.add(this.typed);
    this.caret = new THREE.Mesh(new THREE.BoxGeometry(0.012, 0.2, 0.01), new THREE.MeshBasicMaterial({ color: col(p.dark) })); this.caret.position.z = 0.17; this.bar.add(this.caret);
    this.bar.position.set(0, 1.8, 0); this.bar.rotation.x = -0.12;
    // three framings so ideas never end on the same picture: 0 hero above the bar; 1 dark set, side camera, hero
    // beside the bar; 2 hero towering behind the bar
    if (this.variant === 1) {
      this.bg(mix(p.dark, p.blue, 0.25), 10, 36); floor.material = material('gloss', mix(p.dark, p.blue, 0.2), { roughness: 0.2 });
      this.bar.rotation.y = 0.32; this.bar.position.set(-0.25, 1.4, 0);
      this.heroEnd = { x: 0.85, y: 2.45, z: -0.9, s: 0.8 }; this.camX = -1.8;
    } else if (this.variant === 2) {
      this.bg(mix(p.blue, p.cream, 0.25), 10, 40); floor.material = material('satin', mix(p.blue, p.cream, 0.35));
      this.bar.position.set(0, 1.25, 0.6);
      this.heroEnd = { x: 0, y: 1.0, z: -2.4, s: 1.55 }; this.camX = 0;
    } else { this.heroEnd = { x: 0, y: 2.3, z: -0.6, s: 0.85 }; this.camX = 0; }
    this.handle = this.beat.handle || this.ctx.spec.handle;
    if (this.handle) {
      this.hText = await this.text(this.handle, { flat: true, size: 0.2, font: 'sans', wght: 600, mat: new THREE.MeshBasicMaterial({ color: col(p.dark) }) });
      this.hText.position.set(this.bar.position.x, this.bar.position.y - 0.75, this.bar.position.z + 0.1); this.hText.rotation.y = this.bar.rotation.y; this.scene.add(this.hText);
    }
    this.h = this.hero(); this.scene.add(this.h);
    this.units = this.typed.userData.units;
    const L = this.beat.lines[0];
    this.tType = L ? L.words[0].t - 0.15 : this.t0 + 0.3;
    this.tTypeEnd = Math.min(this.t1 - 1.4, (L ? L.t1 : this.t0 + 1.6) + 0.1);
    this.tPress = this.tTypeEnd + 0.15;
  }
  update(t) {
    const lt = t - this.t0;
    const kt = prog(t, this.tType, this.tTypeEnd);
    const n = Math.floor(kt * this.units.length + 1e-6);
    this.units.forEach((u, i) => (u.visible = i < n));
    const lastVis = this.units[n - 1];
    const bb = new THREE.Box3();
    if (lastVis) { bb.setFromObject(lastVis); const lp = this.bar.worldToLocal(bb.max.clone()); const lp2 = this.bar.worldToLocal(bb.min.clone()); this.caret.position.x = (this.ctx.lang === 'ar' ? lp2.x - 0.03 : lp.x + 0.03); }
    else this.caret.position.x = this.typed.position.x + (this.ctx.lang === 'ar' ? this.typed.userData.width * this.typed.scale.x : 0);
    this.caret.visible = Math.floor(t * 2.5) % 2 === 0 || (kt > 0 && kt < 1);
    const kp = t - this.tPress;
    this.btn.scale.set(1, 1, 0.5).multiplyScalar(kp > 0 && kp < 0.25 ? 1 - Math.sin(kp / 0.25 * Math.PI) * 0.25 : 1);
    // hero pops out of the button and settles above the bar
    const bw = this.bar.localToWorld(this.btn.position.clone());
    const kh = prog(t, this.tPress + 0.1, this.tPress + 0.7);
    this.h.visible = kh > 0;
    const he = this.heroEnd;
    this.h.position.set(lerp(bw.x, he.x, easeOut(kh)), lerp(bw.y, he.y, backOut(kh, 1.6)), lerp(bw.z, he.z, kh));
    this.h.scale.setScalar(he.s * Math.max(0.01, easeOut(kh * 1.5)));
    this.h.rotation.y = lt * 2;
    if (this.hText) { const kk = easeOut(prog(t, this.tPress + 0.5, this.tPress + 0.9)); this.hText.visible = kk > 0; this.hText.position.y = this.bar.position.y - lerp(1.0, 0.75, kk); this.hText.children.forEach((m) => { m.material.transparent = true; m.material.opacity = kk; }); }
    const d = this.fitDist(3.6, 0.86);
    this.camera.position.set(this.camX, 3.6 + lt * 0.03, d * lerp(1.06, 1.0, easeOut(lt / this.dur)));
    this.camera.lookAt(this.camX * 0.15, 2.0, 0);
    this.handheld(t, 0.5);
  }
  events() {
    const ev = this.units.map((_, i) => ({ t: this.tType + (i / this.units.length) * (this.tTypeEnd - this.tType), type: 'tick', gain: 0.3 }));
    ev.push({ t: this.tPress, type: 'pop', gain: 0.8 }, { t: this.tPress + 0.45, type: 'hit', gain: 0.4 });
    return ev;
  }
  texts(t) { return this.hText && t > this.tPress + 0.9 ? [{ obj: this.hText, label: 'handle' }] : []; }
}

// 13. Orbit: the idea's own items (beat.items) fly in on the spoken words and circle the hero like a schedule ring.
class Orbit extends Base {
  async build() {
    const p = this.pal, ar = this.ctx.lang === 'ar';
    this.bg(mix(p.dark, p.blue, 0.35), 9, 34);
    this.backdrop(p.blue, [0, 3.4, -7], 14, 0.5);
    this.lights({ key: '#f2f4ff', keyI: 2.4, keyPos: [3, 9, 6], rim: p.orange, rimI: 26, fill: p.blue, fillI: 0.7, envI: 0.8 });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), material('gloss', mix(p.dark, p.blue, 0.2), { roughness: 0.2 }));
    floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; this.scene.add(floor);
    this.h = this.hero(); this.h.scale.setScalar(0.95); this.scene.add(this.h);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(1.25, 0.025, 8, 160), material('glow', p.orange, { intensity: 4 }));
    ring.rotation.x = Math.PI / 2; ring.position.y = 0.06; this.scene.add(ring); this.ring = ring;
    const items = (this.beat.items && this.beat.items.length ? this.beat.items : this.words.map((w) => w.text)).slice(0, 6);
    const ws = this.words.map((w) => w.t);
    this.items = [];
    for (const [k, str] of items.entries()) {
      const shaped = await this.ctx.shape(str, { font: ar ? 'arabic' : 'sans', wght: 750 });
      const dark = k % 2 === 0;
      const label = textFlat(shaped, { size: 0.22, mat: new THREE.MeshBasicMaterial({ color: col(dark ? '#ffffff' : p.dark) }) });
      const w = label.userData.width + 0.36;
      const tile = roundedPanel(w, 0.46, 0.16, 0.18, dark ? [p.red, p.blue, p.orange][(k / 2) % 3 | 0] : p.cream, 'gloss');
      label.position.set(0, -0.07, 0.1); tile.add(label);
      const t = Math.min(this.t1 - 0.6, ws.length ? ws[Math.min(ws.length - 1, Math.round((k * (ws.length - 1)) / Math.max(1, items.length - 1)))] - 0.05 : this.t0 + 0.3 + k * 0.3);
      tile.userData = { t, a: k * 2.4, w, k };
      this.scene.add(tile); this.items.push(tile);
    }
    this.burst = new Sparks(70, [p.cream, p.orange, '#ffffff'], this.seed, { spread: 0.15, gravity: 1.5 }); this.scene.add(this.burst.mesh);
  }
  update(t) {
    const lt = t - this.t0;
    const spin = lt * 0.55;
    this.h.position.y = 0.05 + Math.sin(lt * 2.2) * 0.06;
    this.h.rotation.y = -lt * 0.9;
    for (const it of this.items) {
      const k = prog(t, it.userData.t, it.userData.t + 0.45);
      it.visible = k > 0;
      // helix: one height per item so front-facing labels never cover each other, all above the caption band
      const a = it.userData.a + spin, R = 0.8;
      const home = new THREE.Vector3(Math.sin(a) * R, 1.75 + it.userData.k * 0.4, Math.cos(a) * R);
      const from = new THREE.Vector3(Math.sin(a) * 7, 6, Math.cos(a) * 7);
      it.position.lerpVectors(from, home, expoOut(k));
      it.scale.setScalar(Math.max(0.001, backOut(k, 1.6) * 0.72));
      it.lookAt(this.camera.position.x, it.position.y, this.camera.position.z);
    }
    const last = this.items.filter((it) => t >= it.userData.t + 0.3).pop();
    if (last) { this.burst.origin.copy(last.position); this.burst.update(t - last.userData.t - 0.3); } else this.burst.update(-1);
    this.ring.scale.setScalar(1 + Math.sin(lt * 3) * 0.015);
    const ca = -0.25 + lt * 0.08;
    this.camera.position.set(Math.sin(ca) * 10.5, 3.3, Math.cos(ca) * 10.5);
    this.camera.lookAt(0, 1.85, 0);
    this.handheld(t);
  }
  events() {
    return this.items.map((it) => ({ t: it.userData.t + 0.3, type: 'pop', gain: 0.5 }));
  }
  texts(t) { return this.items.filter((it) => it.visible && t - it.userData.t > 0.45 && it.position.z > 0.2).map((obj) => ({ obj, label: 'orbit' })); }
}

export const SCENES = { hook: Hook, name: Name, blocks: Blocks, assemble: Assemble, multiply: Multiply, timeline: Timeline, wireframe: Wireframe, question: Question, wall: Wall, reveal: Reveal, fall: Fall, prompt: Prompt, orbit: Orbit };
