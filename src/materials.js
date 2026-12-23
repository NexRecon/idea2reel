// Struck, poured and rubbed materials: each rings with its own partials, so wood knocks, glass rings and dough thuds.
// f: pitch of a hand-sized object (Hz); p: [ratio, level, decay per second]; noise: [level, centre Hz, decay per second].
const HIT = {
  wood: { f: 230, p: [[1, 1, 26], [2.57, 0.5, 38], [4.9, 0.22, 60]], noise: [0.5, 1400, 90] },
  glass: { f: 1750, p: [[1, 0.7, 5], [2.32, 0.5, 7], [4.25, 0.3, 11], [6.63, 0.15, 16]], noise: [0.15, 6000, 160] },
  metal: { f: 560, p: [[1, 0.6, 7], [1.51, 0.5, 8], [2.44, 0.45, 9], [3.9, 0.3, 13], [5.6, 0.2, 18]], noise: [0.3, 4200, 120] },
  ceramic: { f: 820, p: [[1, 0.8, 22], [2.1, 0.5, 28], [3.7, 0.25, 40]], noise: [0.35, 3000, 130] },
  stone: { f: 120, p: [[1, 1, 20], [1.9, 0.5, 34], [3.3, 0.25, 55]], noise: [0.8, 900, 45] },
  plastic: { f: 640, p: [[1, 0.8, 42], [1.8, 0.4, 55]], noise: [0.4, 2300, 120] },
  soft: { f: 78, p: [[1, 1.1, 17], [1.6, 0.4, 28]], noise: [0.7, 380, 26] }, // dough, cushions, earth
  crust: { f: 300, p: [[1, 0.5, 40], [2.2, 0.25, 60]], noise: [0.9, 1900, 38], grains: 9 }, // bread, dry leaves, snow
  paper: { f: 0, p: [], noise: [1, 3800, 30], grains: 5 },
  cloth: { f: 0, p: [], noise: [0.9, 1000, 14] },
  water: { f: 520, p: [], noise: [0.45, 1700, 9], bubbles: 6 },
  switch: { f: 1500, p: [[1, 0.35, 90], [1.7, 0.2, 110]], noise: [0.9, 3400, 200], twice: 0.055 }, // a lamp, a latch
  puff: { f: 0, p: [], noise: [0.9, 700, 7], swell: 0.05 }, // flour, dust, steam
  fire: { f: 70, p: [], noise: [0.35, 420, 2.2], grains: 14, swell: 0.12 },
};

// size > 1 is bigger and lower. `vary` (0..1) shifts pitch and level, so repeated hits are never identical.
function strike(kind, buf, at, g, size, r, SR) {
  const M = HIT[kind], v = r(), f = M.f * Math.pow(size || 1, -0.45) * (0.88 + 0.24 * v), n = Math.round(SR * 1.1);
  const w = (2 * Math.PI) / SR, q = 0.75, len = Math.min(n, buf.length - at);
  const fc = M.noise[1] * (0.85 + 0.3 * r()), al = Math.sin(w * fc) / (2 * q), a0 = 1 + al, b0 = al / a0, a1 = (-2 * Math.cos(w * fc)) / a0, a2 = (1 - al) / a0;
  const grains = Array.from({ length: M.grains || 0 }, () => [r() * r() * 0.45, 0.3 + r() * 0.7]), bub = Array.from({ length: M.bubbles || 0 }, () => [r() * 0.28, f * (0.7 + r() * 1.6)]);
  let x1 = 0, x2 = 0, y1 = 0, y2 = 0;
  for (let i = 0; i < len; i++) {
    const t = i / SR; let s = 0;
    for (const [k, l, d] of M.p) if (f * k < SR * 0.45) s += l * Math.sin(w * f * k * i) * Math.exp(-d * t);
    for (const [b, bf] of bub) if (t > b) s += 0.5 * Math.sin(2 * Math.PI * bf * (t - b) * (1 + 3 * (t - b))) * Math.exp(-26 * (t - b));
    let e = Math.exp(-M.noise[2] * t); if (M.swell) e *= Math.min(1, t / M.swell);
    for (const [b, l] of grains) if (t > b) e += l * Math.exp(-420 * (t - b));
    const x = (r() * 2 - 1), y = b0 * (x - x2) - a1 * y1 - a2 * y2; x2 = x1; x1 = x; y2 = y1; y1 = y;
    s += y * e * M.noise[0] * 2.6;
    if (M.twice && t > M.twice) s += 0.7 * Math.sin(w * f * 0.8 * (i - M.twice * SR)) * Math.exp(-90 * (t - M.twice));
    buf[at + i] += g * s * Math.min(1, i / 24);
  }
}

module.exports = { HIT, strike };
