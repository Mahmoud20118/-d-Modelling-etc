// node assemble.js  ->  writes build_01_body.js ... build_06_tail.js (each = header + src/_helpers.js + src/<part>.js + src/footer.js).
// Each output file is self-contained and pasteable into ONE forma_code call (Forma's code mode keeps no helper functions between calls).
// Edit src/*.js and the headers in headers.json, then re-run this. Run order = file order; 01 resets the scene, the rest append.
const fs = require('fs'), path = require('path');
const dir = __dirname, src = (n) => fs.readFileSync(path.join(dir, 'src', n), 'utf8');
const headers = JSON.parse(fs.readFileSync(path.join(dir, 'headers.json'), 'utf8'));
const ORDER = [['build_01_body.js', 'body'], ['build_02_legs.js', 'legs'], ['build_03_necks.js', 'necks'], ['build_04_heads.js', 'heads'], ['build_05_wings.js', 'wings'], ['build_06_tail.js', 'tail']];
for (const [out, part] of ORDER) {
  const reset = part === 'body' ? 'await forma.reset();\n' : '';
  const head = headers[part].map(l => '// ' + l).join('\n') + '\n';
  fs.writeFileSync(path.join(dir, out), head + reset + src('_helpers.js') + src(part + '.js') + src('footer.js'));
  console.log('wrote', out);
}
