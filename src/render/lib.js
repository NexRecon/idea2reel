// Shared 3D building blocks: materials, hero builder, extruded text, sparks, tile floor, easing.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { SVGLoader } from 'three/addons/loaders/SVGLoader.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';

export { THREE, RoundedBoxGeometry };

// ---------- math ----------
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (t) => { t = clamp(t); return t * t * (3 - 2 * t); };
export const easeOut = (t) => 1 - Math.pow(1 - clamp(t), 3);
export const easeIn = (t) => Math.pow(clamp(t), 3);
export const easeInOut = (t) => { t = clamp(t); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; };
export const expoOut = (t) => (clamp(t) >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(t)));
// overshoot landing: 0 -> 1 with a heavy settle
export const backOut = (t, s = 1.7) => { t = clamp(t) - 1; return 1 + t * t * ((s + 1) * t + s); };
// damped bounce for things that land: starts at 0, settles at 1
export const land = (t, k = 7, f = 2.2) => { t = Math.max(0, t); return 1 - Math.exp(-k * t) * Math.cos(f * Math.PI * t * 2); };
export const prog = (t, a, b) => clamp((t - a) / (b - a));

export function rng(seed) {
  let s = (seed >>> 0) || 1;
  return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
}
export function hashStr(str) { let h = 2166136261; for (const c of str) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; }
// smooth value noise for handheld camera drift
export function noise1(x, seed = 0) {
  const h = (i) => { const s = Math.sin((i + seed * 17.13) * 127.1) * 43758.5453; return s - Math.floor(s); };
  const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f);
  return lerp(h(i), h(i + 1), u) * 2 - 1;
}

export const col = (c) => new THREE.Color(c);
export function mix(a, b, t) { return col(a).lerp(col(b), t); }

// ---------- materials ----------
export function material(kind, color, extra = {}) {
  const c = col(color);
  switch (kind) {
    case 'gloss': return new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.22, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.06, ...extra });
    case 'satin': return new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.45, metalness: 0, clearcoat: 0.4, clearcoatRoughness: 0.3, ...extra });
    case 'matte': return new THREE.MeshStandardMaterial({ color: c, roughness: 0.75, metalness: 0, ...extra });
    case 'metal': return new THREE.MeshStandardMaterial({ color: c, roughness: 0.2, metalness: 1, ...extra });
    // no transmission pass (it rendered black with instancing/sub-frames): reflective see-through shell instead
    case 'glass': return new THREE.MeshPhysicalMaterial({ color: c, roughness: 0.03, metalness: 0, transparent: true, opacity: 0.28, clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 2.2, specularIntensity: 1, depthWrite: false, side: THREE.DoubleSide, ...extra });
    case 'glow': return new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: extra.intensity ?? 4, roughness: 0.4, toneMapped: true });
    default: return new THREE.MeshStandardMaterial({ color: c, roughness: 0.5 });
  }
}

// ---------- hero ----------
// spec.hero.parts: [{kind, color, material, pos, rot, scale, ...}] -- original object per idea.
function partGeometry(p) {
  switch (p.kind) {
    case 'lathe': {
      const pts = p.profile.map(([r, y]) => new THREE.Vector2(r, y));
      return new THREE.LatheGeometry(pts, p.segments || 96);
    }
    case 'box': return new RoundedBoxGeometry(...(p.size || [1, 1, 1]), 6, p.radius ?? 0.08);
    case 'cylinder': return new THREE.CylinderGeometry(p.rTop ?? p.r ?? 0.5, p.rBottom ?? p.r ?? 0.5, p.h ?? 1, p.segments || 64, 1, !!p.open);
    case 'sphere': return new THREE.SphereGeometry(p.r ?? 0.5, 64, 48);
    case 'torus': return new THREE.TorusGeometry(p.r ?? 0.5, p.tube ?? 0.08, 32, 128, p.arc ?? Math.PI * 2);
    case 'capsule': return new THREE.CapsuleGeometry(p.r ?? 0.2, p.h ?? 1, 12, 32);
    case 'cone': return new THREE.ConeGeometry(p.r ?? 0.5, p.h ?? 1, p.segments || 64);
    case 'shape': {
      const data = new SVGLoader().parse(`<svg xmlns="http://www.w3.org/2000/svg"><path d="${p.d}"/></svg>`);
      const shapes = data.paths.flatMap((sp) => SVGLoader.createShapes(sp));
      const g = new THREE.ExtrudeGeometry(shapes, { depth: p.depth ?? 0.2, bevelEnabled: true, bevelThickness: p.bevel ?? 0.04, bevelSize: p.bevel ?? 0.04, bevelSegments: 4, curveSegments: 24 });
      const u = p.unit ?? 0.01;
      g.scale(u, -u, -1); // flip SVG y; flipping z too keeps triangle winding valid
      g.center();
      return g;
    }
    case 'panel': return new RoundedBoxGeometry(...(p.size || [1, 1.6, 0.04]), 4, p.radius ?? 0.06);
    default: throw new Error('unknown hero part kind ' + p.kind);
  }
}

export function stripeTexture(a, b, n = 7, angle = 0.5, w = 512, h = 512) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d'); g.fillStyle = a; g.fillRect(0, 0, w, h);
  g.save(); g.translate(w / 2, h / 2); g.rotate(angle); g.fillStyle = b;
  const s = (Math.max(w, h) * 1.6) / n;
  for (let i = -n; i < n; i++) g.fillRect(i * s, -h, s / 2, h * 2);
  g.restore();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

export function buildHero(heroSpec, palette) {
  const root = new THREE.Group();
  const pal = (c) => palette[c] || c;
  for (const p of heroSpec.parts) {
    const geo = partGeometry(p);
    const kind = p.material || 'gloss';
    const m = material(kind, pal(p.color || 'cream'), kind === 'glow' ? { intensity: p.intensity } : {});
    if (p.stripes) { m.map = stripeTexture(pal(p.color), pal(p.stripes), p.stripeCount || 8); m.color.set('#ffffff'); }
    const mesh = new THREE.Mesh(geo, m);
    mesh.castShadow = kind !== 'glow' && kind !== 'glass'; mesh.receiveShadow = true;
    if (p.pos) mesh.position.set(...p.pos);
    if (p.rot) mesh.rotation.set(...p.rot);
    if (p.scale) Array.isArray(p.scale) ? mesh.scale.set(...p.scale) : mesh.scale.setScalar(p.scale);
    mesh.userData = { part: p };
    root.add(mesh);
  }
  // normalise: hero is about 2 units tall, base at y=0
  const box = new THREE.Box3().setFromObject(root);
  const size = box.getSize(new THREE.Vector3());
  const s = 2 / Math.max(size.y, size.x * 0.8, 1e-3);
  const wrap = new THREE.Group();
  root.scale.setScalar(s);
  root.position.set(-(box.min.x + size.x / 2) * s, -box.min.y * s, -(box.min.z + size.z / 2) * s);
  wrap.add(root);
  wrap.userData.height = size.y * s;
  wrap.userData.width = size.x * s;
  return wrap;
}

// glowing wire version of any object: fat screen-space lines along every mesh edge.
// The group's userData.reveal(k) draws the first k (0..1) of the segments.
export function wireOf(obj, color, intensity = 3, widthPx = 2.5, res = [1080, 1920]) {
  const g = new THREE.Group();
  const mat = new LineMaterial({ color: col(color).multiplyScalar(intensity), linewidth: widthPx, transparent: true, toneMapped: false, worldUnits: false });
  mat.resolution.set(res[0], res[1]);
  obj.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(obj.matrixWorld).invert();
  const lines = [];
  obj.traverse((m) => {
    if (!m.isMesh) return;
    const e = new THREE.EdgesGeometry(m.geometry, 10);
    e.applyMatrix4(new THREE.Matrix4().multiplyMatrices(inv, m.matrixWorld));
    const lg = new LineSegmentsGeometry().fromEdgesGeometry(e);
    const l = new LineSegments2(lg, mat);
    l.userData.n = lg.instanceCount;
    g.add(l); lines.push(l);
  });
  g.userData.mat = mat;
  g.userData.reveal = (k) => lines.forEach((l, i) => { l.geometry.instanceCount = Math.floor(l.userData.n * clamp(k * 1.3 - i * 0.05)); });
  return g;
}

// ---------- 3D text ----------
function glyphShapes(cmds, scale, ox, oy) {
  const sp = new THREE.ShapePath();
  for (const [t, ...v] of cmds) {
    const p = v.map((x, i) => (i % 2 === 0 ? x * scale + ox : x * scale + oy));
    if (t === 'M') sp.moveTo(p[0], p[1]);
    else if (t === 'L') sp.lineTo(p[0], p[1]);
    else if (t === 'Q') sp.quadraticCurveTo(p[0], p[1], p[2], p[3]);
    else if (t === 'C') sp.bezierCurveTo(p[0], p[1], p[2], p[3], p[4], p[5]);
  }
  // decide which winding is "solid" from the largest contour
  let big = null, bigA = 0;
  for (const s of sp.subPaths) { const a = Math.abs(THREE.ShapeUtils.area(s.getPoints())); if (a > bigA) { bigA = a; big = s; } }
  const ccw = big ? !THREE.ShapeUtils.isClockWise(big.getPoints()) : false;
  return sp.toShapes(ccw);
}

// shaped: output of src/text.js shape(). Returns a Group of units (letters, or words for Arabic)
// centred on x, baseline at y=0. opts: size (cap height-ish in world units), depth, bevel, unit:'letter'|'word'
export function text3d(shaped, opts = {}) {
  const size = opts.size ?? 1;
  const scale = size / (shaped.upem * 0.72);
  const depth = opts.depth ?? size * 0.32;
  const bevel = opts.bevel ?? size * 0.05;
  const byWord = opts.unit === 'word' || shaped.rtl;
  const units = new Map();
  shaped.glyphs.forEach((g, i) => {
    const key = byWord ? g.word : i;
    if (!units.has(key)) units.set(key, []);
    units.get(key).push(g);
  });
  const faceMat = opts.faceMat || material('gloss', opts.color || '#FAF2D3');
  const sideMat = opts.sideMat || material('satin', opts.side || opts.color || '#FAF2D3');
  const group = new THREE.Group();
  const width = shaped.width * scale;
  let order = 0;
  for (const [key, gs] of units) {
    const shapes = gs.flatMap((g) => glyphShapes(g.cmds, scale, g.x * scale - width / 2, g.y * scale));
    if (!shapes.length) continue;
    const geo = new THREE.ExtrudeGeometry(shapes, { depth, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel * 0.8, bevelSegments: 4, curveSegments: 6 });
    geo.computeBoundingBox();
    const bb = geo.boundingBox;
    const cx = (bb.min.x + bb.max.x) / 2;
    geo.translate(-cx, 0, -depth / 2);
    const m = new THREE.Mesh(geo, [faceMat, sideMat]);
    m.position.x = cx;
    m.castShadow = true; m.receiveShadow = true;
    m.userData = { key, word: gs[0].word, order: order++, home: m.position.clone(), w: bb.max.x - bb.min.x };
    group.add(m);
  }
  // reading order: Arabic words read right-to-left, so the visually rightmost unit comes first
  const kids = [...group.children].sort((a, b) => (shaped.rtl ? b.position.x - a.position.x : a.position.x - b.position.x));
  kids.forEach((k, i) => (k.userData.order = i));
  group.userData = { width, height: size, units: kids };
  return group;
}

// flat (non-extruded) text for UI surfaces
export function textFlat(shaped, opts = {}) {
  const size = opts.size ?? 0.2;
  const scale = size / (shaped.upem * 0.72);
  const width = shaped.width * scale;
  const mat = opts.mat || new THREE.MeshBasicMaterial({ color: col(opts.color || '#222') });
  const group = new THREE.Group();
  const byWord = opts.unit === 'word' || shaped.rtl;
  const units = new Map();
  shaped.glyphs.forEach((g, i) => { const k = byWord ? g.word : i; if (!units.has(k)) units.set(k, []); units.get(k).push(g); });
  for (const [, gs] of units) {
    const shapes = gs.flatMap((g) => glyphShapes(g.cmds, scale, g.x * scale - (opts.left ? 0 : width / 2), g.y * scale));
    if (!shapes.length) continue;
    const m = new THREE.Mesh(new THREE.ShapeGeometry(shapes, 6), mat);
    m.userData = { x: Math.min(...gs.map((g) => g.x * scale)) };
    group.add(m);
  }
  const kids = [...group.children].sort((a, b) => (shaped.rtl ? b.userData.x - a.userData.x : a.userData.x - b.userData.x));
  group.userData = { width, units: kids };
  return group;
}

// ---------- sparks: thin glowing streaks ----------
export class Sparks {
  constructor(n, colors, seed = 1, opts = {}) {
    const geo = new THREE.BoxGeometry(1, 1, 1);
    this.mat = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false });
    this.mesh = new THREE.InstancedMesh(geo, this.mat, n);
    this.mesh.frustumCulled = false;
    const r = rng(seed);
    this.p = [];
    for (let i = 0; i < n; i++) {
      const dir = new THREE.Vector3(r() * 2 - 1, r() * 1.4 - 0.2, r() * 2 - 1).normalize();
      this.p.push({ dir, speed: 2 + r() * 6, delay: r() * (opts.spread ?? 0.4), life: 0.5 + r() * 0.9, len: 0.08 + r() * 0.25, w: 0.008 + r() * 0.012, seed: r() });
      const c = col(colors[i % colors.length]).multiplyScalar(opts.intensity ?? 6);
      this.mesh.setColorAt(i, c);
    }
    this.origin = new THREE.Vector3();
    this.gravity = opts.gravity ?? 3;
    this._m = new THREE.Matrix4(); this._q = new THREE.Quaternion(); this._v = new THREE.Vector3(); this._s = new THREE.Vector3();
  }
  // t: seconds since burst (negative = hidden)
  update(t) {
    const up = new THREE.Vector3(0, 0, 1);
    this.p.forEach((p, i) => {
      const lt = t - p.delay;
      if (lt < 0 || lt > p.life) { this._m.makeScale(0, 0, 0); this.mesh.setMatrixAt(i, this._m); return; }
      const k = lt / p.life;
      const vel = this._v.copy(p.dir).multiplyScalar(p.speed * (1 - k * 0.6));
      vel.y -= this.gravity * lt;
      const pos = p.dir.clone().multiplyScalar(p.speed * lt * (1 - k * 0.3)).add(this.origin);
      pos.y -= 0.5 * this.gravity * lt * lt;
      this._q.setFromUnitVectors(up, vel.clone().normalize());
      const fade = 1 - k;
      this._s.set(p.w * fade, p.w * fade, p.len * (0.4 + vel.length() * 0.15));
      this._m.compose(pos, this._q, this._s);
      this.mesh.setMatrixAt(i, this._m);
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}

// drifting dust motes / embers (always alive)
export class Dust {
  constructor(n, color, box = [12, 10, 12], seed = 3, size = 0.02, intensity = 3) {
    this.mesh = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 6, 4), new THREE.MeshBasicMaterial({ color: col(color).multiplyScalar(intensity), toneMapped: false }), n);
    this.mesh.frustumCulled = false;
    const r = rng(seed);
    this.p = Array.from({ length: n }, () => ({ x: (r() - 0.5) * box[0], y: r() * box[1] - 1, z: (r() - 0.5) * box[2], s: size * (0.4 + r()), v: 0.1 + r() * 0.3, ph: r() * 10 }));
    this._m = new THREE.Matrix4();
  }
  update(t) {
    this.p.forEach((p, i) => {
      this._m.makeScale(p.s, p.s, p.s).setPosition(p.x + Math.sin(t * 0.4 + p.ph) * 0.3, p.y + ((t * p.v) % 4), p.z + Math.cos(t * 0.3 + p.ph) * 0.3);
      this.mesh.setMatrixAt(i, this._m);
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}

// ---------- rippling tile floor ----------
export class TileFloor {
  constructor(nx, nz, tile, colorA, colorB, seed = 5, front = 14) {
    this.front = front;
    const geo = new RoundedBoxGeometry(tile * 0.94, tile * 0.6, tile * 0.94, 3, tile * 0.08);
    const mat = material('gloss', '#ffffff', { roughness: 0.3, clearcoatRoughness: 0.12 });
    this.mesh = new THREE.InstancedMesh(geo, mat, nx * nz);
    this.mesh.castShadow = true; this.mesh.receiveShadow = true;
    const r = rng(seed);
    this.cells = [];
    let i = 0;
    for (let x = 0; x < nx; x++) for (let z = 0; z < nz; z++) {
      const px = (x - (nx - 1) / 2) * tile, pz = -z * tile + tile * (this.front ?? 14);
      this.cells.push({ x: px, z: pz, j: r() });
      this.mesh.setColorAt(i++, mix(colorA, colorB, r() * 0.45));
    }
    this.tile = tile;
    this.sources = []; // {x, z, t0, amp}
    this._m = new THREE.Matrix4();
  }
  update(t) {
    this.cells.forEach((c, i) => {
      let y = Math.sin(t * 1.3 + c.x * 0.5 + c.z * 0.35) * 0.03 + c.j * 0.02;
      for (const s of this.sources) {
        const dt = t - s.t0; if (dt < 0) continue;
        const d = Math.hypot(c.x - s.x, c.z - s.z);
        const front = dt * 7 - d;
        if (front > 0) y += s.amp * Math.sin(front * 1.6) * Math.exp(-front * 0.45) * Math.exp(-d * 0.08);
      }
      this._m.makeTranslation(c.x, y - this.tile * 0.3, c.z);
      this.mesh.setMatrixAt(i, this._m);
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }
}

export function roundedPanel(w, h, d, r, color, kind = 'gloss') {
  const m = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 4, Math.min(r, d / 2 - 1e-3, w / 2, h / 2)), material(kind, color));
  m.castShadow = true; m.receiveShadow = true;
  return m;
}

export { mergeGeometries };
