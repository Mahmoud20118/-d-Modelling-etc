// Hydra HEADS: red centre, green upper-left (fin crest), blue upper-right (nose horn), black lower-left, white lower-right: skull, jaw, brow, cheek, eyes, fangs, horns, fins, spikes, eye sockets, mouth lines.
// Source: model/hydra_heads.py + eye_sockets / mouth_line of hydra_details.py. RUN ORDER 4 of 6.
// RESULT: +202 parts, 0 errors, 5,346 triangles cumulative. 3 fins (green side crest L, green ear fin R, blue ear fin R) were rejected by Forma as one skin and are rebuilt as thin triangle prisms named <part>_t0.._tN.
// KNOWN GAPS: head fins are plain thin slabs without the middle rows of the Blender sheet; the eye 'glow' is just a bright flat colour.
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
// ---- HEADS: five heads, each skull / jaw / brow / cheek / eye / fangs + its own horns, fins, spikes (hydra_heads.py + eye sockets and mouth lines of hydra_details.py) ----
const MOUTH = [[[26, -25, -8], [24.5, 0, -15], [22.5, 28, -15]], [[22.5, 28, -15], [19, 60, -15.5], [15.5, 86, -15]]];
const buildFace = (h) => {
  h.solid('skull', [[24, -68, 26], [32, -58, -18], [16, -70, -12], [26, -42, 42], [10, -58, 42], [44, -25, 12], [42, -22, -18], [22, -5, 38], [18, 38, 14], [21, 40, -14], [9, 34, 28]]);
  h.solid('upper jaw', [[14, 28, 14], [21, 28, -15], [15, 62, 8], [18, 90, -3], [15, 94, -16], [21, 68, -17], [8, 40, 20], [9, 82, 7], [8, 100, -8]]);
  h.solid('nose ridge', [[8, -8, 41], [8, 22, 28], [6, 50, 21], [4, 66, 13], [7, 30, 14], [6, -8, 28]], h.light);
  h.pair('nostril', [[5, 76, 6], [16, 78, 2], [13, 94, -2], [4, 92, 2], [11, 82, 14], [8, 90, 9], [10, 80, -5]]);
  const sf = sideOfFace;
  h.pair('brow', [[sf(-22) + 8, -26, 35], [sf(28) + 2, 28, 25], [sf(6) + 6, 6, 28], [sf(-22) - 18, -24, 42], [sf(28) - 14, 28, 29], [sf(4) - 14, 4, 40], [sf(-8) - 8, -10, 23]]);
  h.pair('eye', EYE.flatMap(([fw, u]) => [6, -6].map(o => [sf(fw) + o, fw, u])), h.eye, 'eye');
  h.pair('cheek', [[sf(-28) + 8, -34, -8], [sf(-28) + 3, -40, -24], [sf(-4) + 7, -6, -5], [sf(25) + 5, 30, -9], [sf(8) + 4, 8, -24], [sf(-20) - 10, -26, -4], [sf(18) - 10, 18, -22]]);
  const jaw = [[29, -32, -18], [28, -32, -35], [23, 4, -15], [25, 6, -40], [17, 50, -16], [17, 55, -35], [12, 84, -16], [9, 80, -29], [0, 86, -30], [0, 20, -45]];
  hullP(`head_${h.name} jaw`, jaw.concat(jaw.filter(p => p[0]).map(mirrorP)).map(p => h.at(...p)), h.colour);
  [[78, 15, 13], [62, 18, 8], [46, 20, 8]].forEach(([fw, r, lg], i) => { for (const [s, tag] of [[1, 'R'], [-1, 'L']]) h.point(`fang ${i + 1} ${tag}`, [s * (r - 1), fw, -12], [s * (r + 2), fw + 1, -12 - lg], 9, 5, 'tooth'); });
  // stage-3 details: dark socket rim just under each eye, mouth line
  const cf = EYE.reduce((a, e) => a + e[0], 0) / EYE.length, cu = EYE.reduce((a, e) => a + e[1], 0) / EYE.length;
  h.pair('socket', EYE.map(([fw, u]) => [cf + (fw - cf) * 1.28, cu + (u - cu) * 1.42]).flatMap(([fw, u]) => [3.6, -4].map(o => [sf(fw) + o, fw, u])), 'shadow');
  MOUTH.forEach((run, i) => h.pair(`mouth ${i + 1}`, run.flatMap(([r, fw, u]) => [[1.6, 1.6], [1.6, -2], [-5, 0]].map(([o, rise]) => [r + o, fw, u + rise])), 'shadow'));
};
const red = (h) => {
  h.horns('horn', [[[22, -34, 34], 19], [[41, -56, 55], 16], [[50, -78, 70], 13], [[47, -96, 84], 10], [[50, -112, 98], 6], [[66, -128, 114], 1]], 'horn_red');
  h.point('crown spike 1', [0, -2, 34], [0, -18, 84], 17, 10, 'horn_red'); h.point('crown spike 2', [0, -30, 40], [0, -56, 66], 13, 8, 'horn_red');
  h.spikes('cheek spike', [[[32, -40, 22], [76, -66, 48], 32], [[36, -40, 0], [68, -72, 4], 28], [[30, -40, -18], [56, -70, -34], 24], [[22, -30, -32], [34, -56, -56], 18]], h.colour);
  h.spikes('brow spike', [[[34, -24, 32], [50, -52, 52], 14]], h.colour);
  h.pair('muzzle plate', [[17, 40, 4], [24, 42, -6], [20, 66, -12], [16, 68, 2], [12, 52, 12], [12, 56, -8]], 'red_mid');
};
const earFins = (h, colour, edge) => { for (const [s, tag] of [[1, 'R'], [-1, 'L']]) h.fin(`ear fin ${tag}`, [[[s * 30, -38, -4]], [[s * 42, -44, 18], [s * 40, -46, -16]], edge.map(([r, fw, u]) => [s * r, fw, u])], colour); };
const green = (h) => {
  h.fin('crest', [[[0, -10, 28]], [[0, 22, 40], [0, 4, 50], [0, -45, 50], [0, -68, 28]], [[0, 32, 52], [0, 14, 58], [0, 12, 90], [0, -9, 76], [0, -28, 112], [0, -45, 88], [0, -68, 98], [0, -74, 66], [0, -94, 56], [0, -78, 30]]], 'fin_green');
  [[[0, 14, 30], [0, 12, 92]], [[0, -14, 38], [0, -29, 116]], [[0, -40, 38], [0, -69, 101]], [[0, -58, 28], [0, -96, 58]]].forEach(([b, t], i) => h.point(`crest rib ${i + 1}`, b, t, 12, 9, h.colour));
  for (const [s, tag] of [[1, 'R'], [-1, 'L']]) h.fin(`side crest ${tag}`, [[[s * 18, -22, 34]], [[s * 26, -2, 42], [s * 28, -50, 40]], [[s * 38, 6, 62], [s * 36, -12, 56], [s * 52, -34, 86], [s * 46, -48, 60], [s * 62, -70, 68], [s * 40, -64, 34]]], 'fin_green');
  earFins(h, 'fin_green', [[72, -66, 38], [62, -70, 20], [82, -78, 8], [60, -72, -6], [72, -72, -30], [46, -62, -26]]);
  h.spikes('ear rib', [[[34, -40, 10], [76, -68, 39], 9], [[34, -42, 0], [86, -80, 8], 9], [[32, -42, -12], [76, -74, -32], 9]], h.colour);
};
const blue = (h) => {
  h.horns('horn', [[[20, -36, 34], 13], [[30, -60, 62], 10], [[38, -84, 72], 7], [[40, -106, 92], 1]], 'horn_pale');
  hornP(`head_${h.name} nose horn`, [[h.at(0, 66, 9), 13 * h.size], [h.at(0, 78, 36), 9 * h.size], [h.at(0, 76, 60), 5 * h.size], [h.at(0, 66, 80), 1]], 'horn_pale', false);
  earFins(h, 'fin_blue', [[66, -68, 36], [56, -66, 16], [78, -76, 2], [54, -68, -10], [62, -68, -32], [42, -58, -26]]);
  h.spikes('ear rib', [[[34, -40, 8], [70, -70, 37], 9], [[34, -42, -2], [81, -78, 2], 9]], h.colour);
  h.point('crown spike 1', [0, -28, 40], [0, -48, 62], 13, 8, h.colour); h.point('crown spike 2', [0, -52, 36], [0, -76, 52], 13, 8, h.colour);
};
const black = (h) => {
  h.horns('horn', [[[22, -34, 34], 16], [[36, -58, 62], 13], [[42, -70, 76], 9], [[40, -68, 94], 5], [[36, -52, 108], 1]], 'horn_grey');
  h.spikes('crown spike', [[[10, -22, 38], [14, -46, 68], 13], [[10, -46, 38], [16, -76, 56], 12]], h.light);
  h.spikes('ear spike', [[[36, -42, 10], [66, -80, 30], 22], [[34, -42, -8], [56, -78, -8], 16], [[26, -34, -32], [32, -58, -50], 11]], h.colour);
};
const white = (h) => {
  h.horns('horn', [[[20, -30, 34], 15], [[28, -50, 54], 12], [[32, -74, 66], 9], [[32, -94, 80], 6], [[34, -100, 102], 1]], 'horn_white', false);
  h.spikes('frill', [[[36, -40, 14], [58, -88, 34], 20], [[36, -42, -2], [56, -86, 2], 18], [[30, -40, -18], [44, -76, -32], 14]], h.colour);
  h.spikes('crown spike', [[[8, -48, 38], [12, -78, 52], 11]], h.light);
};
for (const [name, orn] of [['red', red], ['green', green], ['blue', blue], ['black', black], ['white', white]]) { buildFace(HEADS[name]); orn(HEADS[name]); }
// ---- build: evaluate every part (a part with a fallback list is rebuilt from that list if Forma rejects the first try), report errors and triangles ----
const errs = [], seen = new Set(), fell = [];
const vn = (n) => n.replace(/[^A-Za-z0-9_]/g, '_');
for (const [n, e, alt] of parts) { if (seen.has(vn(n))) errs.push('DUPLICATE NAME ' + n); seen.add(vn(n));
  try { await forma.eval(`${vn(n)} = ${e}`); } catch (x) {
    if (!alt || !alt.length) { errs.push(n + ': ' + String(x.message).slice(0, 110)); continue; }
    fell.push(n); for (let i = 0; i < alt.length; i++) { try { await forma.eval(`${vn(n)}_t${i} = ${alt[i]}`); } catch (y) { errs.push(n + ' t' + i + ': ' + String(y.message).slice(0, 90)); } } } }
return { added: parts.length, fellBackToTriangles: fell.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
