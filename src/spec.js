// Validates an idea spec so mistakes fail fast with a clear message (before minutes of rendering).
// Ideas made before QUALITY.md (LEGACY) keep the old fixed scenes; every new idea must follow the standard.
const LEGACY = ['photo-stories', 'saic', 'saic-en', 'study-planner', 'water-bottle'];
const SCENES = ['hook', 'name', 'blocks', 'assemble', 'multiply', 'timeline', 'wireframe', 'question', 'wall', 'reveal', 'fall', 'prompt', 'orbit'];
const PARTS = ['lathe', 'box', 'cylinder', 'sphere', 'torus', 'capsule', 'cone', 'shape', 'panel'];
// kinds of joins between two scenes, with the sound each one makes
const JOIN_SOUND = { into: 'rush', match: 'chime', wipe: 'pass', sweep: 'whoosh', flash: 'shimmer' };
const MUSIC = { lead: ['pluck', 'bell', 'marimba', 'keys', 'string'], drums: ['four', 'half', 'shuffle', 'break', 'hand', 'soft'], bass: ['drive', 'long', 'walk', 'bounce'], pad: ['warm', 'air', 'organ'] };
// marks of other brands we must never draw (the spec is written by a model; keep it honest)
const BRANDS = /\b(claude|anthropic|openai|chatgpt|apple|google|meta|instagram|tiktok|nike|coca|pepsi|samsung|microsoft|amazon)\b/i;
const isLegacy = (spec) => LEGACY.includes(spec.name);
const count = (s) => s.split(/\s+/).filter(Boolean).length;

function legacy(spec, err) {
  for (const k of ['red', 'orange', 'cream', 'blue', 'dark']) if (!/^#[0-9a-fA-F]{6}$/.test(spec.palette?.[k] || '')) err(`palette.${k} must be #RRGGBB`);
  if (!spec.hero?.parts?.length) err('hero.parts missing');
  spec.hero.parts.forEach((p, i) => { if (!PARTS.includes(p.kind)) err(`hero.parts[${i}].kind "${p.kind}" not one of ${PARTS.join(',')}`); });
  spec.beats.forEach((b, i) => { if (!SCENES.includes(b.scene)) err(`beats[${i}].scene "${b.scene}" not one of ${SCENES.join(',')}`); });
}

// The measurable part of QUALITY.md sections 1, 2, 3, 6, 7 and 8. All problems are reported at once.
function standard(spec, err) {
  const bad = [], need = (ok, m) => { if (!ok) bad.push(m); }, beats = spec.beats;
  for (const k of ['message', 'hero', 'change', 'world']) need(spec.visual?.[k], `visual.${k} missing (section 1)`);
  need(spec.visual?.rejected?.length >= 2, 'visual.rejected: name the two weaker visual ideas and why they lost (section 1)');
  const pal = Object.values(spec.palette || {});
  need(pal.length >= 4 && pal.length <= 6 && pal.every((c) => /^#[0-9a-fA-F]{6}$/.test(c)), 'palette: 4-6 named #RRGGBB colours (section 7)');
  need(beats.length >= 10 && beats.length <= 13, `${beats.length} chapters; the standard is 10-13 (section 3)`);
  const words = beats.flatMap((b) => b.lines || []).reduce((n, l) => n + count(l.text), 0), [lo, hi] = spec.lang === 'ar' ? [35, 85] : [55, 85];
  need(words >= lo && words <= hi, `${words} words; the standard is ${lo}-${hi} (section 2)`);
  need(new Set(beats.map((b) => b.scene)).size === beats.length, 'scene names must be unique: each is one function in the idea file');
  need(beats.filter((b) => b.reveal).length === 1 && !beats[0].reveal, 'exactly one beat, not the first, needs "reveal": true (the music drops before it)');
  beats.forEach((b, i) => {
    const at = `beats[${i}] ${b.scene}`, last = i === beats.length - 1;
    need(/^[a-z][a-z0-9_]*$/.test(b.scene || ''), `${at}: scene must be a python function name`);
    need(b.chapter, `${at}: chapter label missing`);
    need([0, 1, 2, 3].includes(b.energy), `${at}: energy 0-3 missing (how full the music is)`);
    for (const k of ['action', 'set', 'materials', 'light', 'camera', 'sound']) need(b.shot?.[k], `${at}: shot.${k} missing (section 9)`);
    (b.lines || []).forEach((l) => { need(count(l.text) >= 2 && count(l.text) <= 7, `${at}: "${l.text}" must have 2-7 words`); need((l.text.match(/\*[^*]+\*/g) || []).length <= 1, `${at}: one *key word* per line`); });
    if (last) return need(!b.out, `${at}: the last scene has no "out"`);
    need(JOIN_SOUND[b.out?.kind], `${at}: out.kind must be one of ${Object.keys(JOIN_SOUND).join(', ')} (section 6)`);
    need(b.out?.kind !== beats[i + 1].out?.kind, `${at}: the same join twice in a row (${b.out?.kind})`);
  });
  need(new Set(beats.map((b) => b.out?.kind).filter(Boolean)).size >= 4, 'use at least 4 different kinds of joins');
  const m = spec.music || {};
  need(m.bpm >= 95 && m.bpm <= 130, 'music.bpm must be 95-130'); need(m.root >= 0 && m.root <= 11, 'music.root must be 0-11'); need(['major', 'minor'].includes(m.mode), 'music.mode must be major or minor'); need(Number.isInteger(m.seed), 'music.seed missing');
  for (const k of Object.keys(MUSIC)) need(MUSIC[k].includes(m[k]), `music.${k} must be one of ${MUSIC[k].join(', ')}`);
  if (bad.length) err(`${bad.length} problem(s) against QUALITY.md\n  - ${bad.join('\n  - ')}`);
}

function validate(spec) {
  const err = (m) => { throw new Error(`spec: ${m}`); };
  if (!/^[a-z0-9-]+$/.test(spec.name || '')) err('name must be lowercase letters, digits, dashes');
  if (!['en', 'ar'].includes(spec.lang)) err('lang must be en or ar');
  if (!spec.title) err('title missing');
  if (!spec.hero?.object) err('hero.object missing (a few words naming the 3D object, e.g. "water bottle")');
  if (!spec.beats?.length) err('beats missing');
  spec.beats.forEach((b, i) => {
    if (!b.lines?.length) err(`beats[${i}] has no lines`);
    b.lines.forEach((l, k) => {
      const n = count(l.text);
      if (n < 1 || n > 8) err(`beats[${i}].lines[${k}] "${l.text}" must have 1-8 words`);
      if (l.say && count(l.say) !== n) err(`beats[${i}].lines[${k}] say/text word counts differ`);
    });
  });
  (isLegacy(spec) ? legacy : standard)(spec, err);
  const all = JSON.stringify([spec.title, spec.beats, spec.handle, spec.screens, spec.design]);
  if (BRANDS.test(all)) err(`mentions a real brand (${all.match(BRANDS)[0]}); every reel must be brand-free`);
  return spec;
}

module.exports = { validate, isLegacy, SCENES, PARTS, JOIN_SOUND, MUSIC };
