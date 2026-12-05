// Saber-tooth lion HEAD, built in Forma from the owner's reference (side + front views on a grid), 2026-12-03.
// This is a NEW creature: there were no traced numbers, so every coordinate is ESTIMATED BY EYE from the reference image
// (reference px: dx = sideways px from the face centre line (front view centre x=445), xs = side-view column (nose ~25, back ~265), y = row from top).
// Frame: Forma world, Z up, face toward -Y. world = ((dx)*0.02, (xs-140)*0.02, (330-y)*0.02). Paste into ONE forma_code call.
// RESULT: 88 parts, 0 errors, about 2,050 triangles (budget 7,000). Reads as the design (crown + gem, cyan eyes, open red mouth, sabre fangs, orange crest and ruffs,
//   black mane behind, gold spikes). NOT a match yet: skull is boxy and flat-sided, face too square, mane sparse and leaf-like instead of spiky shards,
//   whisker pad and jaw too plain, fur colour tones not sampled from the sheet, no stud texture. Owner has not reviewed.
// NOTE: the owner said never to reuse the old Sabretooth model; this build starts from the reference picture only.
await forma.reset();
const f = (n) => Number(n).toFixed(4); const hex = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const COL = { orange: 'e8791c', orange_dk: 'c4560f', orange_lt: 'f59a3a', black: '2b282f', black2: '403c46', cream: 'efe6d0', white: 'fbf7ec', gold: 'd8aa32', gold_dk: 'a8801f', cyan: '38f0e8', red: 'b02a44', nose: '3a1f26' };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a) => Math.hypot(...a), nrm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`; const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const U = 0.02; const W = (dx, xs, y) => [dx * U, (xs - 140) * U, (330 - y) * U]; const mirrorX = (p) => [-p[0], p[1], p[2]];
const parts = []; const add = (n, e, c) => parts.push([n, `${e} | color(${hex(COL[c]).map(f).join(',')}) | flat()`]);
const mass = (n, pts, c) => { const full = pts.concat(pts.filter(p => p[0]).map(p => [-p[0], p[1], p[2]])); add(n, H(full.map(p => W(...p))), c); };
const pair = (n, pts, c) => { const r = pts.map(p => W(...p)); add(n + ' R', H(r), c); add(n + ' L', H(r.map(mirrorX)), c); };
const leafAt = (name, a, b, wide, colour, fd) => { const ax = sub(b, a), L = len(ax), ud = nrm(ax); let face = sub(fd, mul(ud, dot(fd, ud))); face = len(face) < 1e-4 ? nrm(sub([0, 0, 1], mul(ud, ud[2]))) : nrm(face); const x = nrm(cross(face, ud)); const al = Math.atan2(face[2], ud[2]) * 180 / Math.PI, be = -Math.asin(Math.max(-1, Math.min(1, x[2]))) * 180 / Math.PI, ga = Math.atan2(x[1], x[0]) * 180 / Math.PI; add(name, `leaf(${f(L)},${f(wide)},${f(wide * .14)}) | rotate(${f(al)},0,0) | rotate(0,${f(be)},0) | rotate(0,0,${f(ga)}) | move(${P3(a)})`, colour); };
const blade = (name, root, tip, w, c, sides = true) => { for (const sg of (sides && root[0] !== 0 ? [1, -1] : [1])) { const a = W(sg * root[0], root[1], root[2]), b = W(sg * tip[0], tip[1], tip[2]); const fd = sub(b, W(0, 160, 190)); leafAt(name + (sides && root[0] !== 0 ? (sg > 0 ? ' R' : ' L') : ''), a, b, w * U, c, fd); } };
const rail = (name, path, hh, ht, c) => { const pts = path.map(p => W(...p)); for (let i = 0; i < pts.length - 1; i++) { const p = pts[i], q = pts[i + 1]; const a = nrm(sub(q, p)); let up = Math.abs(a[2]) < .85 ? [0, 0, 1] : [0, 1, 0]; up = nrm(sub(up, mul(a, dot(up, a)))); const sd = nrm(cross(a, up)); const cc = []; for (const e of [p, q]) for (const u of [-1, 1]) for (const s of [-1, 1]) cc.push(add3(e, add3(mul(up, u * hh * U), mul(sd, s * ht * U)))); add(`${name} ${i}`, H(cc), c); } };
// skull, brow, eyes
mass('head_skull', [[62, 125, 100], [78, 165, 92], [80, 230, 115], [82, 240, 190], [75, 235, 255], [55, 150, 268], [62, 118, 190], [36, 105, 100]], 'orange');
mass('head_forehead', [[45, 95, 105], [60, 125, 90], [30, 175, 70], [0, 150, 70], [45, 150, 95]], 'orange_lt');
pair('head_brow', [[14, 72, 168], [56, 78, 148], [60, 104, 158], [20, 94, 174], [36, 72, 158]], 'black');
pair('head_eye', [[16, 66, 186], [52, 72, 166], [54, 80, 196], [20, 78, 206]], 'cyan');
// muzzle, nose, whisker pad, mouth, jaw, teeth, fangs
mass('head_muzzle', [[42, 28, 215], [56, 62, 205], [58, 112, 200], [60, 116, 256], [48, 42, 252], [30, 25, 236], [0, 24, 226]], 'orange');
mass('head_nose', [[16, 22, 214], [14, 30, 240], [0, 22, 250], [0, 20, 214], [18, 46, 212]], 'nose');
mass('head_whisker pad', [[40, 30, 238], [84, 58, 230], [96, 118, 246], [74, 108, 266], [36, 38, 262]], 'white');
mass('head_mouth', [[30, 30, 262], [36, 70, 266], [30, 70, 312], [0, 32, 308], [0, 30, 264]], 'red');
mass('head_jaw', [[36, 38, 302], [52, 100, 300], [50, 112, 326], [36, 72, 344], [0, 42, 342]], 'white');
mass('head_lower teeth', [[30, 36, 322], [40, 70, 326], [30, 70, 350], [0, 38, 350]], 'white');
{ const dx = 58; const base = [[dx - 12, 46, 226], [dx + 10, 46, 226], [dx - 12, 82, 234], [dx + 10, 82, 234]]; const pts = base.concat([[dx + 2, 40, 348], [dx, 60, 288]]); const w = pts.map(p => W(...p)); add('head_sabre fang R', H(w), 'white'); add('head_sabre fang L', H(w.map(mirrorX)), 'white'); }
pair('head_small fang', [[24, 40, 250], [34, 42, 250], [28, 58, 262], [29, 36, 284]], 'white');
// crown: gold band, back band, gem + frame, horns
rail('head_crown band', [[-90, 112, 108], [-52, 92, 152], [0, 82, 178], [52, 92, 152], [90, 112, 108]], 7, 6, 'gold');
rail('head_crown band back L', [[-90, 112, 108], [-100, 150, 96], [-96, 205, 100]], 6, 6, 'gold_dk');
rail('head_crown band back R', [[90, 112, 108], [100, 150, 96], [96, 205, 100]], 6, 6, 'gold_dk');
add('head_crown gem', H([[0, 76, 98], [14, 80, 135], [0, 78, 172], [-14, 80, 135], [0, 92, 135], [0, 70, 135]].map(p => W(...p))), 'cyan');
add('head_crown gem frame', H([[0, 78, 90], [22, 82, 135], [0, 80, 180], [-22, 82, 135], [0, 92, 135], [0, 72, 135]].map(p => W(...p))), 'gold');
pair('head_crown horn', [[88, 112, 108], [100, 116, 108], [98, 128, 106], [100, 122, 36], [92, 120, 40]], 'gold');
pair('head_ear', [[70, 190, 100], [88, 200, 96], [82, 215, 102], [92, 208, 52], [76, 200, 60]], 'orange_dk');
// mane, crest, ruffs, white cheek tufts (layered blades)
{ const mk = (tag, pts, w, c) => pts.forEach(([r, t], i) => blade(`mane_${tag} ${i}`, r, t, w, c));
  mk('black top', [[[40, 185, 95], [70, 215, 30]], [[75, 190, 105], [115, 230, 50]], [[100, 195, 140], [160, 245, 110]], [[105, 195, 185], [170, 255, 190]], [[95, 195, 235], [150, 250, 290]], [[60, 190, 262], [90, 240, 335]]], 34, 'black');
  mk('black low', [[[85, 200, 230], [130, 255, 330]], [[55, 195, 255], [70, 250, 345]], [[0, 200, 262], [0, 260, 350]]], 40, 'black2');
  mk('orange crest', [[[0, 140, 100], [0, 150, 22]], [[22, 140, 100], [48, 160, 42]], [[40, 150, 100], [88, 185, 62]], [[28, 125, 105], [62, 140, 35]]], 30, 'orange');
  mk('orange crest dk', [[[8, 165, 96], [20, 215, 35]], [[55, 170, 110], [110, 225, 75]]], 26, 'orange_dk');
  mk('orange ruff', [[[92, 150, 150], [160, 110, 125]], [[98, 150, 175], [168, 108, 170]], [[100, 150, 200], [165, 112, 215]], [[96, 152, 228], [140, 118, 262]], [[88, 180, 130], [150, 160, 100]], [[95, 170, 160], [160, 150, 150]], [[100, 170, 190], [165, 150, 205]], [[92, 175, 225], [145, 160, 275]]], 32, 'orange');
  mk('orange ruff dk', [[[96, 160, 185], [160, 178, 160]], [[90, 165, 235], [130, 190, 290]]], 28, 'orange_dk');
  mk('white cheek', [[[88, 125, 244], [92, 118, 338]], [[78, 135, 252], [82, 142, 335]], [[60, 140, 262], [58, 150, 330]]], 26, 'white'); }
pair('head_gold spike', [[130, 200, 330], [150, 205, 336], [140, 215, 326], [168, 208, 268]], 'gold');
pair('head_gold spike low', [[100, 150, 340], [120, 155, 342], [112, 168, 334], [132, 160, 288]], 'gold_dk');
// build
const errs = []; for (const [n, e] of parts) { try { await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g, '_')} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 100)); } }
return { parts: parts.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
// then: await forma.export('<path>.png', { size: 1000, views: ['front','side','3q','back'] });
