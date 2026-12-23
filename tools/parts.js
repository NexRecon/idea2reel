// Lists every reusable part of cycles/ with its arguments and what it does, read from the code itself so it is never out of date.
const fs = require('fs');
const path = require('path');
for (const f of ['kit', 'sets', 'motion']) {
  const src = fs.readFileSync(path.join(__dirname, '..', 'cycles', `${f}.py`), 'utf8').split('\n');
  console.log(`\n# cycles/${f}.py`);
  let cls = false;
  src.forEach((l, i) => {
    if (l.startsWith('# ---')) console.log(`\n## ${l.replace(/^# -+ | -+$/g, '')}`);
    if (/^\S/.test(l)) cls = l.startsWith('class ');
    const k = l.match(/^(\w+(?:, \w+)*) = lambda (.+?): (.+)/); if (k) console.log(`${k[1]}(${k[2]})  - ${k[3].split('#')[0].trim()}`);
    if (!/^( {4})?(def|class) /.test(l) || (l.startsWith(' ') && !cls) || /def _/.test(l)) return;
    const text = src.slice(i, i + 9).join('\n'), m = text.match(/^\s*(?:def|class) (\w+(?:\([\s\S]*?\))?):(?=\s)\s*(?:"""([\s\S]*?)""")?/); if (!m) return;
    console.log(`${cls && l.startsWith(' ') ? '  ctx.' : ''}${m[1].replace(/\s+/g, ' ').replace(/\(self(, )?/, '(')}${m[2] ? '  - ' + m[2].replace(/\s+/g, ' ') : ''}`);
  });
}
const kinds = fs.readFileSync(path.join(__dirname, '..', 'cycles', 'sets.py'), 'utf8').match(/STUFF = \{[\s\S]*?\n    ?'[\s\S]*?\}\n/)[0].match(/'(\w+)': dict/g).map((x) => x.split("'")[1]);
console.log(`\nstuff() surfaces: ${kinds.join(', ')}\nsounds: ${Object.keys(require('../src/materials').HIT).join(', ')}, hit, pop, tick, riser`);
