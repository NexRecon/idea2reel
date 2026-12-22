// HarfBuzz shaping in Node. Returns glyph outlines in visual (left-to-right) order with the
// index of the word each glyph belongs to, so Arabic stays joined and right-to-left.
const fs = require('fs');
const path = require('path');
const FONTS = path.join(__dirname, '..', 'assets', 'fonts');
const FILES = { sans: 'Inter.ttf', serif: 'InstrumentSerif-Italic.ttf', arabic: 'Cairo.ttf', arabicSerif: 'Amiri-Bold.ttf', mono: 'IBMPlexMono-Medium.ttf' };

let hb, faces = {};
async function init() {
  if (!hb) hb = await import('harfbuzzjs');
}
function font(name, wght) {
  const key = `${name}:${wght}`;
  if (!faces[key]) {
    const blob = new hb.Blob(fs.readFileSync(path.join(FONTS, FILES[name])));
    const face = new hb.Face(blob, 0);
    const f = new hb.Font(face);
    if (wght && /Inter|Cairo/.test(FILES[name])) f.setVariations([new hb.Variation('wght', wght)]);
    faces[key] = { f, upem: face.upem };
  }
  return faces[key];
}

const isArabic = (s) => /[\u0600-\u06FF]/.test(s);

// shape("Hello world", {font:'sans', wght:800}) ->
//   { glyphs:[{cmds, x, y, word, cluster}], width, ascent, upem, rtl, words }
async function shape(text, opts = {}) {
  await init();
  const rtl = isArabic(text);
  const name = opts.font || (rtl ? 'arabic' : 'sans');
  const { f, upem } = font(name, opts.wght || 800);
  const buf = new hb.Buffer();
  buf.addText(text);
  buf.guessSegmentProperties();
  hb.shape(f, buf);
  const infos = buf.getGlyphInfos();
  const pos = buf.getGlyphPositions();
  // map UTF-16 offsets (HarfBuzz clusters for JS strings) to word indices
  const wordAt = [];
  let w = -1, inWord = false;
  for (let i = 0; i < text.length; i++) {
    const sp = /\s/.test(text[i]);
    if (!sp && !inWord) w++;
    inWord = !sp;
    wordAt.push(sp ? -1 : w);
  }
  let x = 0;
  const glyphs = [];
  infos.forEach((g, i) => {
    const p = pos[i];
    const cmds = f.glyphToJson(g.codepoint).map((c) => [c.type, ...c.values]);
    if (cmds.length) glyphs.push({ cmds, x: x + p.xOffset, y: p.yOffset, adv: p.xAdvance, word: wordAt[g.cluster], cluster: g.cluster, gid: g.codepoint });
    x += p.xAdvance;
  });
  buf.destroy?.();
  return { text, glyphs, width: x, upem, rtl, words: w + 1 };
}

module.exports = { shape, isArabic };

if (require.main === module) {
  // self-check: Arabic must come out joined (contextual forms) and right-to-left
  (async () => {
    const a = await shape('تطبيق للدراسة');
    const iso = await Promise.all([...'تطبيق'].map((c) => shape(c)));
    const joinedIds = a.glyphs.filter((g) => g.word === 0).map((g) => g.gid);
    const isoIds = iso.map((s) => s.glyphs[0].gid);
    console.assert(a.rtl, 'rtl');
    console.assert(a.glyphs[0].word === 1, 'first visual glyph belongs to the last word (RTL)');
    console.assert(joinedIds.some((id) => !isoIds.includes(id)), 'letters use joined forms');
    const e = await shape('Hello');
    console.assert(e.glyphs[0].word === 0 && e.width > 0, 'latin');
    console.log('text.js ok', a.glyphs.length, 'glyphs');
  })();
}
