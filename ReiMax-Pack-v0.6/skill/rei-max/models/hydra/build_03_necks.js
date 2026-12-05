// Hydra NECKS: five necks x four segments, under-neck spikes, pale throat plates.
// Source: model/hydra_necks.py + throat_plates of hydra_details.py. RUN ORDER 3 of 6. Needs nothing from other scripts (head positions are built into the shared helpers).
// RESULT: +67 parts, 0 errors, 2,530 triangles cumulative.
// DEVIATION: the red neck is 'red', not the source's 'red_dark' (the approved renders and the reference picture show a bright red neck; the dark tone was a Blender blend).
// KNOWN GAPS: neck belly faces are not a second tone (flat per part); throat plates carry the pale colour instead.
// ---- shared helpers (same text is pasted at the top of every build_*.js; edit here, then run assemble.js) ----
// Frame: Forma world, Z up, creature faces -Y. A point is (x, d, h) in the Blender project's pixels:
//   x sideways (+ = creature's right), d forward from the hip, h above ground.  World = (x*U, -d*U, h*U), U = 0.01
//   (identical to the Blender kit's world, so every number below is the approved Blender number).
const f = (n) => Number(n).toFixed(4);
const hexc = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
// Stage 4 flat tones from model/hydra_common.py (COLOURS). Flat colour per part: no blends.
const COL = { red: 'aa2c1e', red_light: 'e25e3c', red_dark: '7c1e1a', red_mid: 'c8452e', horn_red: '70302a', green: '379634', green_light: '7fc243', fin_green: '97d155', blue: '2261c2', blue_light: '62a8e8', fin_blue: '5b93d6', horn_pale: 'b6c4da', black: '34343e', black_light: '4a4a58', horn_grey: '767682', white: 'e2f0f9', white_light: 'b6d6ee', horn_white: 'f2f8ff', bone: '8a281c', membrane_deep: 'c0361a', membrane: 'ee5a1a', membrane_light: 'ff9e2a', claw: '48231e', tooth: 'f4ead4', shadow: '2a1014', eye_red: 'ffa400', eye_green: '6cff52', eye_blue: '38d4ff', eye_black: 'ffdc84', eye_white: '70ecff' };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a) => Math.hypot(...a), nrm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], lerp = (a, b, t) => add3(a, mul(sub(b, a), t));
const U = 0.01, W = (p) => [p[0] * U, -p[1] * U, p[2] * U];
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`;
const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const parts = [];
const paint = (expr, colour) => `${expr} | color(${hexc(COL[colour]).map(f).join(',')}) | flat()`;
const add = (name, expr, colour, alt = []) => parts.push([name, paint(expr, colour), alt.map(e => paint(e, colour))]);
const hullP = (name, pts, colour) => add(name, H(pts.map(W)), colour);
const skinE = (rings) => `skin([${rings.map(r => '[' + r.map(P3).join(',') + ']').join(',')}])`;
const skinP = (name, rings, colour) => add(name, skinE(rings.map(r => r.map(W))), colour);
const mirrorP = (p) => [-p[0], p[1], p[2]];
// four-sided point (5-corner pyramid): base centre -> tip, width/thick in pixels
const spikeP = (name, base, tip, width, thick, colour) => { const a = W(base), b = W(tip), ax = nrm(sub(b, a)); let sd = cross(ax, [1, 0, 0]); if (len(sd) < .3) sd = cross(ax, [0, 0, 1]); sd = nrm(sd); const ot = nrm(cross(ax, sd)), w = width * U / 2, t = thick * U / 2;
  add(name, H([add3(a, mul(sd, w)), add3(a, mul(ot, t)), add3(a, mul(sd, -w)), add3(a, mul(ot, -t)), b]), colour); };
// faceted tapered tube: path = [[(x,d,h), radius_px], ...]
const tubeP = (name, path, colour, sides = 5) => { const pts = path.map(([p]) => W(p)); const rings = path.map(([, r], i) => { const ax = nrm(sub(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)])); let s = sub([1, 0, 0], mul(ax, ax[0])); if (len(s) < 1e-3) s = sub([0, 0, 1], mul(ax, ax[2])); s = nrm(s); const n = cross(ax, s);
    const o = []; for (let k = 0; k < sides; k++) { const a = 2 * Math.PI * (k + .5) / sides; o.push(add3(pts[i], mul(add3(mul(s, Math.cos(a)), mul(n, Math.sin(a))), r * U))); } return o; });
  add(name, skinE(rings), colour); };
// ridged horn = stacked sleeves, each wider than the end below it; smooth horn = one tube
const hornP = (name, path, colour, ridged = true, sides = 5) => { if (!ridged) return tubeP(name, path, colour, sides);
  for (let i = 0; i < path.length - 1; i++) { const [a, ra] = path[i], [b, rb] = path[i + 1]; const past = a.map((p, j) => b[j] + (b[j] - p) * .08); tubeP(`${name} ${i + 1}`, [[a, ra * 1.08], [past, rb * .86]], colour, sides); } };
// thin closed skin (wing membranes, head fins): rows of (x,d,h) points from the root (1 point) to the free edge.
const rimOf = (rows) => rows.map(r => r[0]).concat(rows[rows.length - 1].slice(1), rows.slice(1, -1).map(r => r[r.length - 1]).reverse());
const sheetNormal = (rows) => { const root = W(rows[0][0]), edge = rows[rows.length - 1].map(W); let n = [0, 0, 0]; for (let i = 0; i < edge.length - 1; i++) n = add3(n, cross(sub(edge[i], root), sub(edge[i + 1], root))); return nrm(n); };
// ear-clip a (possibly concave, slightly non-planar) polygon into triangles; w = world points, n = plane normal
const earClip = (w, n) => { const u = nrm(cross(n, Math.abs(n[2]) < .9 ? [0, 0, 1] : [1, 0, 0])), v = cross(n, u), q = w.map(p => [dot(p, u), dot(p, v)]);
  const area = q.reduce((a, p, i) => { const r = q[(i + 1) % q.length]; return a + p[0] * r[1] - r[0] * p[1]; }, 0), sg = area >= 0 ? 1 : -1;
  const cr = (a, b, c) => sg * ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]));
  const inside = (p, a, b, c) => cr(a, b, p) > 1e-12 && cr(b, c, p) > 1e-12 && cr(c, a, p) > 1e-12;
  const idx = q.map((_, i) => i), out = [];
  while (idx.length > 3) { let cut = -1; for (let i = 0; i < idx.length && cut < 0; i++) { const a = idx[(i + idx.length - 1) % idx.length], b = idx[i], c = idx[(i + 1) % idx.length];
      if (cr(q[a], q[b], q[c]) > 1e-12 && !idx.some(k => k !== a && k !== b && k !== c && inside(q[k], q[a], q[b], q[c]))) cut = i; }
    if (cut < 0) cut = 0; const a = idx[(cut + idx.length - 1) % idx.length], b = idx[cut], c = idx[(cut + 1) % idx.length]; out.push([a, b, c]); idx.splice(cut, 1); }
  out.push(idx.slice()); return out; };
// slab = polygon thickened along the plane normal: one skin; if Forma rejects it (concave / twisted), the fallback is one thin hull per ear-clip triangle
const slab = (name, poly, nrmv, thick, colour) => { const w = poly.map(W), t = thick * U / 2;
  const tris = earClip(w, nrmv).filter(tr => len(cross(sub(w[tr[1]], w[tr[0]]), sub(w[tr[2]], w[tr[0]]))) > 1e-5).map(tr => H(tr.map(i => add3(w[i], mul(nrmv, t))).concat(tr.map(i => add3(w[i], mul(nrmv, -t))))));
  add(name, skinE([w.map(p => add3(p, mul(nrmv, t))), w.map(p => add3(p, mul(nrmv, -t)))]), colour, tris); };
const sheetP = (name, rows, thick, colour) => slab(name, rimOf(rows), sheetNormal(rows), thick, colour);
// ---- the five heads (hydra_heads.py): point (r,f,u) = sideways, toward the nose, up ----
class Head {
  constructor(name, origin, yaw, nod, size, colour, light, eye, snout = 1, wide = 1) { Object.assign(this, { name, origin, size, colour, light, eye, snout, wide }); const a = yaw * Math.PI / 180, p = nod * Math.PI / 180;
    this.ahead = [Math.sin(a) * Math.cos(p), Math.cos(a) * Math.cos(p), -Math.sin(p)]; this.across = [Math.cos(a), -Math.sin(a), 0]; this.up = [Math.sin(a) * Math.sin(p), Math.cos(a) * Math.sin(p), Math.cos(p)]; }
  at(r, fw, u) { if (fw > 28) fw = 28 + (fw - 28) * this.snout; return add3(this.origin, mul(add3(add3(mul(this.across, r * this.wide), mul(this.ahead, fw)), mul(this.up, u)), this.size)); }
  solid(part, pts, colour) { const full = pts.concat(pts.filter(p => p[0]).map(mirrorP)); hullP(`head_${this.name} ${part}`, full.map(p => this.at(...p)), colour || this.colour); }
  pair(part, pts, colour, prefix = 'head') { for (const [s, tag] of [[1, 'R'], [-1, 'L']]) hullP(`${prefix}_${this.name} ${part} ${tag}`, pts.map(([r, fw, u]) => this.at(s * r, fw, u)), colour || this.colour); }
  point(part, base, tip, width, thick, colour) { spikeP(`head_${this.name} ${part}`, this.at(...base), this.at(...tip), width * this.size, thick * this.size, colour); }
  spikes(part, items, colour, thick = .62) { items.forEach(([b, t, w], i) => { for (const [s, tag] of [[1, 'R'], [-1, 'L']]) this.point(`${part} ${i + 1} ${tag}`, [s * b[0], b[1], b[2]], [s * t[0], t[1], t[2]], w, w * thick, colour); }); }
  horns(part, path, colour, ridged = true) { for (const [s, tag] of [[1, 'R'], [-1, 'L']]) hornP(`head_${this.name} ${part} ${tag}`, path.map(([p, r]) => [this.at(s * p[0], p[1], p[2]), r * this.size * (r > 1 ? 1.22 : 1)]), colour, ridged); }
  fin(part, rows, colour) { sheetP(`head_${this.name} ${part}`, rows.map(r => r.map(p => this.at(...p))), 4 * this.size, colour); }
}
const sideOfFace = (fw) => 44 - .42 * (fw + 25);
const EYE = [[-10, 21], [7, 20], [27, 12], [10, 7], [-3, 10]];
const HEADS = {
  red: new Head('red', [0, 454, 512], 0, 17, 1.14, 'red', 'red_light', 'eye_red'),
  green: new Head('green', [-184, 337, 492], -39, 15, .97, 'green', 'green_light', 'eye_green'),
  blue: new Head('blue', [184, 337, 490], 39, 15, .97, 'blue', 'blue_light', 'eye_blue'),
  black: new Head('black', [-222, 478, 322], -41, 19, .97, 'black', 'black_light', 'eye_black', 1.06),
  white: new Head('white', [222, 478, 318], 41, 19, .97, 'white', 'white_light', 'eye_white', 1.06, .96),
};
// ---- NECKS: five necks, four segments each, plus throat plates and under-neck spikes (hydra_necks.py + throat_plates of hydra_details.py) ----
// a path row is [(x, d, h), half width, half depth]; the last point is read from the head itself (HEADS[name].at(0,-40,-8)).
const PATHS = {
  red: [[[[0, 296, 232], 64, 50], [[0, 346, 315], 50, 42], [[0, 366, 390], 41, 36], [[0, 384, 455], 34, 32]], [32, 31], 'red'],
  green: [[[[-45, 268, 285], 46, 44], [[-95, 258, 368], 36, 34], [[-128, 262, 432], 30, 29], [[-152, 282, 478], 26, 26]], [25, 25], 'green'],
  black: [[[[-55, 295, 245], 48, 46], [[-108, 350, 292], 42, 40], [[-152, 392, 322], 36, 34], [[-186, 428, 335], 30, 30]], [27, 28], 'black'],
};
PATHS.blue = [PATHS.green[0].map(([p, w, d]) => [mirrorP(p), w, d]), [25, 25], 'blue'];
PATHS.white = [PATHS.black[0].map(([p, w, d]) => [mirrorP(p), w, d]), [27, 28], 'white'];
const LIGHT = { red: 'red_light', green: 'green_light', blue: 'blue_light', black: 'black_light', white: 'white_light' };
const SPIKED = ['green', 'blue', 'black', 'red'];
const THICK = { red: 1.22, green: 1.14, blue: 1.14, black: 1.14, white: 1.14 };
const OUTER_SKIN = .96;
const PROFILE = [[0, 1.06], [.78, .66], [1, -.15], [.55, -.9], [-.55, -.9], [-1, -.15], [-.78, .66]];   // (across, toward the throat)
const rowsOf = (name) => { const [rows, end] = PATHS[name]; return rows.concat([[HEADS[name].at(0, -40, -8), end[0], end[1]]]).map(([p, w, d]) => [p, w * THICK[name], d * THICK[name]]); };
const frame = (pts, i) => { const along = nrm(sub(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)])); const t0 = [0, 1, -.55]; const throat = nrm(sub(t0, mul(along, dot(t0, along)))); return [along, nrm(cross(along, throat)), throat]; };
for (const name of Object.keys(PATHS)) { const rows = rowsOf(name), pts = rows.map(r => r[0]), colour = PATHS[name][2];
  for (let i = 0; i < rows.length - 1; i++) {
    const rings = [[i, OUTER_SKIN], [i + 1, 1.03]].map(([j, grow]) => { const [al, ac, th] = frame(pts, j); const c = j === i ? sub(pts[j], mul(al, rows[j][1] * .24)) : pts[j]; return PROFILE.map(([a, t]) => add3(c, add3(mul(ac, a * rows[j][1] * grow), mul(th, t * rows[j][2] * grow)))); });
    skinP(`neck_${name} ${i + 1}`, rings, colour);
    if (SPIKED.includes(name) && i > 0) { const [al, , th] = frame(pts, i), deep = rows[i][2]; const root = sub(add3(pts[i], mul(sub(pts[i + 1], pts[i]), .35)), mul(th, deep * .7)); const tip = sub(sub(root, mul(th, deep * .75)), mul(al, deep * .35)); spikeP(`neck_${name} ${i + 1} spike`, root, tip, deep * .85, deep * .3, colour); }
    // throat plates: pale pointed plates down the front of each segment (the last segment keeps one, the jaw covers the rest)
    const fr = [frame(pts, i), frame(pts, i + 1)];
    const at = (sh, ac, out) => { const w = rows[i][1] + (rows[i + 1][1] - rows[i][1]) * sh, d = rows[i][2] + (rows[i + 1][2] - rows[i][2]) * sh; return add3(add3(lerp(pts[i], pts[i + 1], sh), mul(lerp(fr[0][1], fr[1][1], sh), ac * w)), mul(lerp(fr[0][2], fr[1][2], sh), out * d)); };
    const steps = i < rows.length - 2 ? [[.04, .50], [.50, .96]] : [[.04, .50]];
    steps.forEach(([low, high], k) => { const mid = (low + high) / 2; const edges = []; for (const [sh, ac, out] of [[mid, .72, .76], [high, .66, .78]]) for (const sd of [1, -1]) edges.push(at(sh, sd * ac, out));
      hullP(`neck_${name} ${i + 1} plate ${k + 1}`, [at(low, 0, 1.2), at(high - .06, 0, 1.1)].concat(edges, [at(mid, 0, .6)]), LIGHT[name]); });
  } }
// ---- build: evaluate every part (a part with a fallback list is rebuilt from that list if Forma rejects the first try), report errors and triangles ----
const errs = [], seen = new Set(), fell = [];
const vn = (n) => n.replace(/[^A-Za-z0-9_]/g, '_');
for (const [n, e, alt] of parts) { if (seen.has(vn(n))) errs.push('DUPLICATE NAME ' + n); seen.add(vn(n));
  try { await forma.eval(`${vn(n)} = ${e}`); } catch (x) {
    if (!alt || !alt.length) { errs.push(n + ': ' + String(x.message).slice(0, 110)); continue; }
    fell.push(n); for (let i = 0; i < alt.length; i++) { try { await forma.eval(`${vn(n)}_t${i} = ${alt[i]}`); } catch (y) { errs.push(n + ' t' + i + ': ' + String(y.message).slice(0, 90)); } } } }
return { added: parts.length, fellBackToTriangles: fell.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
