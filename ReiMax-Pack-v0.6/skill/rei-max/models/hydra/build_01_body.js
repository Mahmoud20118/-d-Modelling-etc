// Hydra (five-headed dragon) BODY: hips/belly/chest masses, chest chevrons, belly plates, back spikes. Ported 2026-12-03 to Forma.
// Source: Hydra Dragon Model/model/ hydra_body.py + hydra_details.py (belly_ridges), hydra_common.py colours (approved stage 4 numbers; x sideways, d forward, h up, pixels).
// RUN ORDER 1 of 6 (this one resets the scene): 01 body, 02 legs, 03 necks, 04 heads, 05 wings, 06 tail. Paste ONE file per forma_code call. Do not edit build_*.js: edit src/ + headers.json and run assemble.js.
// RESULT: 18 parts, 0 errors, 332 triangles cumulative.
// KNOWN GAPS: one flat colour per part (Blender coloured the belly keel and back faces separately); no studs yet.
await forma.reset();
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
// ---- BODY: hips, belly, chest masses, chest chevrons, belly plates, back spikes (hydra_body.py + hydra_details.py) ----
const HIPS = [[-48, 40, 245, 190], [-12, 80, 280, 162], [40, 86, 292, 156], [82, 70, 285, 165]];   // d, half width, top, bottom
const BELLY = [[55, 76, 286, 160], [115, 84, 304, 140], [185, 94, 322, 134]];
const CHEST = [[155, 98, 320, 138], [230, 122, 348, 118], [300, 112, 338, 112], [345, 82, 305, 140], [372, 42, 262, 185]];
const BACK_SPIKES = [[285, 340], [235, 346], [180, 318], [130, 305], [80, 290], [30, 288], [-20, 272]];
const BELLY_RIDGES = [-18, 30, 78, 128, 178];
// nine corners across the body: keeled belly, wide shoulders, flat back
const section = (d, half, top, bottom) => { const t = top - bottom; return [[half * .38, d, top], [half * .82, d, top - t * .16], [half, d, bottom + t * .48], [half * .66, d, bottom + t * .1], [0, d, bottom], [-half * .66, d, bottom + t * .1], [-half, d, bottom + t * .48], [-half * .82, d, top - t * .16], [-half * .38, d, top]]; };
skinP('body_hips', HIPS.map(r => section(...r)), 'red'); skinP('body_belly', BELLY.map(r => section(...r)), 'red'); skinP('body_chest', CHEST.map(r => section(...r)), 'red');
[[272, 205, 80, 354], [224, 160, 92, 346], [174, 112, 70, 328]].forEach(([top, point, half, d], i) => { const sh = top - 22;
  hullP(`body_chest plate ${i + 1}`, [[0, d + 26, top - 18], [0, d + 18, point], [half, d - 8, sh + 14], [-half, d - 8, sh + 14], [half * .6, d - 16, point + 30], [-half * .6, d - 16, point + 30], [0, d - 20, top], [0, d - 30, point + 6]], 'red_light'); });
BACK_SPIKES.forEach(([d, h], i) => spikeP(`body_back spike ${i + 1}`, [0, d + 6, h - 9], [0, d - 30, h + 27], 34, 12, 'red_dark'));
const sectionAt = (table, d) => { for (let i = 0; i < table.length - 1; i++) { const [d0, h0, , b0] = table[i], [d1, h1, , b1] = table[i + 1]; if (d0 <= d && d <= d1) { const s = (d - d0) / (d1 - d0); return [h0 + (h1 - h0) * s, b0 + (b1 - b0) * s]; } } throw new Error('station ' + d); };
BELLY_RIDGES.forEach((d, i) => { const [half, bottom] = sectionAt(d < 55 ? HIPS : BELLY, d), w = half * .6;
  hullP(`body_belly plate ${i + 1}`, [[w, d + 12, bottom + 6], [-w, d + 12, bottom + 6], [w, d - 20, bottom + 6], [-w, d - 20, bottom + 6], [0, d + 26, bottom - 5], [0, d - 16, bottom - 8], [0, d, bottom + 16]], 'red_light'); });
// ---- build: evaluate every part (a part with a fallback list is rebuilt from that list if Forma rejects the first try), report errors and triangles ----
const errs = [], seen = new Set(), fell = [];
const vn = (n) => n.replace(/[^A-Za-z0-9_]/g, '_');
for (const [n, e, alt] of parts) { if (seen.has(vn(n))) errs.push('DUPLICATE NAME ' + n); seen.add(vn(n));
  try { await forma.eval(`${vn(n)} = ${e}`); } catch (x) {
    if (!alt || !alt.length) { errs.push(n + ': ' + String(x.message).slice(0, 110)); continue; }
    fell.push(n); for (let i = 0; i < alt.length; i++) { try { await forma.eval(`${vn(n)}_t${i} = ${alt[i]}`); } catch (y) { errs.push(n + ' t' + i + ': ' + String(y.message).slice(0, 90)); } } } }
return { added: parts.length, fellBackToTriangles: fell.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
