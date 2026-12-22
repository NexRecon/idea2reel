// Validates an idea spec so mistakes fail fast with a clear message (before minutes of rendering).
const SCENES = ['hook', 'name', 'blocks', 'assemble', 'multiply', 'timeline', 'wireframe', 'question', 'wall', 'reveal', 'fall', 'prompt', 'orbit'];
const PARTS = ['lathe', 'box', 'cylinder', 'sphere', 'torus', 'capsule', 'cone', 'shape', 'panel'];
// marks of other brands we must never draw (the spec is written by a model; keep it honest)
const BRANDS = /\b(claude|anthropic|openai|chatgpt|apple|google|meta|instagram|tiktok|nike|coca|pepsi|samsung|microsoft|amazon)\b/i;

function validate(spec) {
  const err = (m) => { throw new Error(`spec: ${m}`); };
  if (!/^[a-z0-9-]+$/.test(spec.name || '')) err('name must be lowercase letters, digits, dashes');
  if (!['en', 'ar'].includes(spec.lang)) err('lang must be en or ar');
  if (!spec.title) err('title missing');
  for (const k of ['red', 'orange', 'cream', 'blue', 'dark']) if (!/^#[0-9a-fA-F]{6}$/.test(spec.palette?.[k] || '')) err(`palette.${k} must be #RRGGBB`);
  if (!spec.hero?.object) err('hero.object missing (a few words naming the 3D object, e.g. "water bottle")');
  if (!spec.hero?.parts?.length) err('hero.parts missing');
  spec.hero.parts.forEach((p, i) => { if (!PARTS.includes(p.kind)) err(`hero.parts[${i}].kind "${p.kind}" not one of ${PARTS.join(',')}`); });
  if (!spec.beats?.length) err('beats missing');
  spec.beats.forEach((b, i) => {
    if (!SCENES.includes(b.scene)) err(`beats[${i}].scene "${b.scene}" not one of ${SCENES.join(',')}`);
    if (!b.lines?.length) err(`beats[${i}] has no lines`);
    b.lines.forEach((l, k) => {
      const n = l.text.split(/\s+/).filter(Boolean).length;
      if (n < 1 || n > 8) err(`beats[${i}].lines[${k}] "${l.text}" must have 1-8 words`);
      if (l.say && l.say.split(/\s+/).filter(Boolean).length !== n) err(`beats[${i}].lines[${k}] say/text word counts differ`);
    });
  });
  const all = JSON.stringify([spec.title, spec.beats, spec.handle, spec.screens, spec.design]);
  if (BRANDS.test(all)) err(`mentions a real brand (${all.match(BRANDS)[0]}); every reel must be brand-free`);
  return spec;
}

module.exports = { validate, SCENES, PARTS };
