// Avalanche Drake 1/4: BODY CORES + PAWS + CHEST BIB + BELLY BANDS. Ported to Forma 2026-12-03 (Rei Max). NOT owner-reviewed.
// Source (treated as final): Documents/Creatures/Avalanche Drake/model.py (29 Nov 18:28, coloured+covered build, 594 parts / 6,548 tris) and shingles.py; reference ref/sheet.png (copy: ./sheet.png).
//   numbers: TORSO, FRONT_LEG, HIND_LEG, TAIL_PATH, RUFF, paw(), chest chevron rows/half widths, belly bands. Not used: dragon_method/model/drake_*.py (30 Nov, grey-stage rebuild with spike scales, never coloured).
// Run order: 1) this file (it RESETS the scene), 2) build_02_head.js, 3) build_03_wings.js, 4) build_04_scales.js. One forma_code call each. Then render: forma.export(path,{size:1000,views:['front','side','3q','back']}).
// Result: 49 parts, ~1,380 tris, 0 errors. Frame: world Z up, creature faces -Y; sheet px (x,u,row) -> world ((x)*.01,(u-700)*.01,(660-row)*.01).
// Known gaps: chevrons/belly plates are placed on the analytic torso ellipses (Blender ray-cast them from the views); one colour per part; torso core is 12-gon, legs 8-gon with level rings.
// ---- shared helpers (same text at the top of every build_*.js) ----
// Frame: Forma world, Z up, creature faces -Y. Points are (x, u, row) in reference-sheet pixels of the old Blender model:
//   x = sideways from the centre line (+ = creature's right), u = side-view column (nose at 372, tail at 960), row = sheet row (ground 659).
//   World = W(x,u,row) = (x*.01, (u-700)*.01, (660-row)*.01): identical to the Blender kit's world, so every number is the approved Blender number.
const f = (n) => Number(n).toFixed(4);
const hexc = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const COL = { core: '3b4c6a', pale_a: 'c7cdd3', pale_b: 'a8b2c0', pale_c: 'b9c1cc', snout: '627a9a', snout_l: '7a8fae', plate: '7d93b4', brow: '566d8e', jaw: 'a9b4c3', wing: '9db5d3', wing_b: '86a0c3', bone: '516889', cry_a: '4fcdf5', cry_b: '7ce7fb', cry_c: '2ea6e0', cry_d: 'a8f4ff', toe: 'c9c4c1', toe_d: 'a39e9b', eye_c: '22d8ff', mouth: '151c27', sc_a: '3f5272', sc_b: '4d6283', sc_hi: '6d82a4', sc_mid: '586d90', sc_lo: '475878' };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a) => Math.hypot(...a), nrm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], lerp = (a, b, t) => add3(a, mul(sub(b, a), t));
const U = 0.01, W = (p) => [p[0] * U, (p[1] - 700) * U, (660 - p[2]) * U];
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`;
const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const mirX = (p) => [-p[0], p[1], p[2]];
const parts = [];
const add = (name, expr, colour) => parts.push([name, `${expr} | color(${hexc(COL[colour]).map(f).join(',')}) | flat()`]);
// hull of sheet points; both=true adds the mirrored left copy (names get ' R' / ' L')
const hullB = (name, pts, colour, both = false) => { add(name + (both ? ' R' : ''), H(pts.map(W)), colour); if (both) add(name + ' L', H(pts.map(mirX).map(W)), colour); };
const mass = (name, right, colour) => hullB(name, right.concat(right.filter(p => p[0]).map(mirX)), colour);   // symmetric hull from right-hand points
const skinE = (rings) => `skin([${rings.map(r => '[' + r.map(P3).join(',') + ']').join(',')}])`;
const skinB = (name, rings, colour, both = false) => { add(name + (both ? ' R' : ''), skinE(rings.map(r => r.map(W))), colour); if (both) add(name + ' L', skinE(rings.map(r => r.map(mirX).map(W))), colour); };
// ring skin around a path [[x,u,row],r px]: a faceted tapered tube (kit.tube), sides-gon rings
const tubeRings = (path, sides) => { const pts = path.map(([p]) => W(p)); return path.map(([, r], i) => { const ax = nrm(sub(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)])); let s = cross(ax, [1, 0, 0]); if (len(s) < .3) s = cross(ax, [0, 1, 0]); s = nrm(s); const n = nrm(cross(ax, s)); const ring = []; for (let k = 0; k < sides; k++) { const a = 2 * Math.PI * (k + .5) / sides; ring.push(add3(pts[i], mul(add3(mul(s, Math.cos(a)), mul(n, Math.sin(a))), r * U))); } return ring; }); };
const tubeB = (name, path, colour, sides, both = false) => { const rg = (pp) => skinE(tubeRings(pp, sides)); add(name + (both ? ' R' : ''), rg(path), colour); if (both) add(name + ' L', rg(path.map(([p, r]) => [mirX(p), r])), colour); };
// crystal / shard: tip + three rings (kit shard_rings), hull. base/tip are sheet points, w in px
const shardPts = (base, tip, w, sides = 6, belly = .38, twist = 0) => { const ax = sub(tip, base), d = nrm(ax); const ref = Math.abs(d[0]) < .85 ? [1, 0, 0] : [0, 1, 0]; const e1 = nrm(cross(d, ref)), e2 = nrm(cross(d, e1)); const pts = [tip]; for (const [fr, rad] of [[0, .42], [belly, 1], [belly + .32, .66]]) { const c = add3(base, mul(ax, fr)); for (let k = 0; k < sides; k++) { const a = 2 * Math.PI * (k + twist) / sides + (fr === belly ? Math.PI / sides : 0); pts.push(add3(c, mul(add3(mul(e1, Math.cos(a)), mul(e2, Math.sin(a))), w * rad / 2))); } } return pts; };
const crystal = (name, base, tip, w, colour, sides = 6, belly = .38, twist = 0) => hullB(name, shardPts(base, tip, w, sides, belly, twist), colour);
// flat double-sided slab on a triangle/polygon of sheet points, thickness in px
const slab = (name, pts, thick, colour, both = false) => { const nn = mul(nrm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))), thick / 2); hullB(name, pts.map(q => add3(q, nn)).concat(pts.map(q => sub(q, nn))), colour, both); };
// torso-style ring: 12-point ellipse (u, rows yt..yb, half width hw)
const ring = (u, yt, yb, hw, n = 12) => { const yc = (yt + yb) / 2, hh = (yb - yt) / 2; const r = []; for (let k = 0; k < n; k++) { const a = 2 * Math.PI * (k + .5) / n; r.push([hw * Math.sin(a), u, yc - hh * Math.cos(a)]); } return r; };
const limbRing = (y, cu, rx, ru, cx, n = 8) => { const r = []; for (let k = 0; k < n; k++) { const a = 2 * Math.PI * (k + .5) / n, s = k % 2 ? 1 : .94; r.push([cx + rx * Math.sin(a) * s, cu - ru * Math.cos(a) * s, y]); } return r; };
const runParts = async () => { const errs = []; for (const [n, e] of parts) { try { await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g, '_')} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 120)); } } return errs; };
// ---- end helpers ----
await forma.reset();
// ---- cores (model.py build_cores): torso loft, 4 leg skins, tail tube, neck ruff loft ----
const TORSO = [[432, 352, 440, 38], [448, 322, 462, 66], [470, 288, 498, 92], [500, 258, 536, 112], [540, 232, 530, 122], [590, 226, 500, 128], [640, 234, 488, 130], [690, 238, 494, 130], [740, 256, 520, 124], [780, 290, 522, 108], [814, 340, 498, 78], [830, 384, 470, 42]];
const FRONT_LEG = [[430, 528, 52, 64], [500, 528, 50, 60], [545, 524, 47, 54], [590, 520, 44, 48], [625, 514, 43, 46], [648, 510, 45, 48]];
const HIND_LEG = [[440, 735, 62, 74], [500, 725, 60, 66], [545, 716, 55, 60], [590, 722, 49, 52], [625, 727, 46, 48], [648, 724, 48, 50]];
const TAIL_PATH = [[800, 400, 78], [836, 450, 70], [864, 498, 58], [884, 530, 46]];
const RUFF = [[462, 176, 318, 84], [490, 168, 324, 96], [520, 174, 328, 96], [546, 196, 324, 84]];
skinB('body_torso core', TORSO.map(([u, yt, yb, hw]) => ring(u, yt, yb, hw)), 'core');
for (const [name, st] of [['front', FRONT_LEG], ['hind', HIND_LEG]]) for (const [sgn, tag] of [[1, ' R'], [-1, ' L']]) skinB(`leg_${name} core${tag}`, st.map(([y, cu, rx, ru]) => limbRing(y, cu, rx, ru, 76 * sgn)), 'core');
tubeB('tail_core', TAIL_PATH.map(([u, y, r]) => [[0, u, y], r]), 'core', 8);
skinB('neck_ruff core', RUFF.map(([u, yt, yb, hw]) => ring(u, yt, yb, hw, 10)), 'core');
// ---- paws: a pad and four toes per foot (model.py paw) ----
const paw = (cx, ub, tag) => {
  hullB('leg_paw pad ' + tag, [[cx - 45, ub + 18, 632], [cx + 45, ub + 18, 632], [cx - 45, ub + 22, 659], [cx + 45, ub + 22, 659], [cx - 42, ub - 42, 650], [cx + 42, ub - 42, 650], [cx - 40, ub - 44, 659], [cx + 40, ub - 44, 659]], 'sc_a');
  [-33, -11, 11, 33].forEach((off, j) => { const lead = (j === 1 || j === 2) ? 12 : 0, x0 = cx + off;
    hullB(`leg_toe ${j} ${tag}`, [[x0 - 10, ub - 18 - lead, 634], [x0 + 10, ub - 18 - lead, 634], [x0 - 10, ub - 16 - lead, 659], [x0 + 10, ub - 16 - lead, 659], [x0 - 8, ub - 58 - lead, 648], [x0 + 8, ub - 58 - lead, 648], [x0, ub - 66 - lead, 659], [x0 - 5, ub - 44 - lead, 626], [x0 + 5, ub - 44 - lead, 626]], j % 2 === 0 ? 'toe' : 'pale_a'); });
};
paw(76, 505, 'front R'); paw(-76, 505, 'front L'); paw(76, 752, 'hind R'); paw(-76, 752, 'hind L');
// ---- chest chevron bib, belly bands: placed on the analytic torso (no ray casting in Forma) ----
const tab = (u) => { if (u <= TORSO[0][0]) return TORSO[0]; for (let i = 0; i < TORSO.length - 1; i++) { const a = TORSO[i], b = TORSO[i + 1]; if (u <= b[0]) { const t = (u - a[0]) / (b[0] - a[0]); return a.map((v, k) => v + (b[k] - v) * t); } } return TORSO[TORSO.length - 1]; };
const frontU = (x, row) => { for (let u = 432; u < 600; u += .5) { const [, yt, yb, hw] = tab(u), yc = (yt + yb) / 2, hh = (yb - yt) / 2; if ((x / hw) ** 2 + ((row - yc) / hh) ** 2 <= 1) return u; } return null; };
const bottomRow = (x, u) => { const [, yt, yb, hw] = tab(u), yc = (yt + yb) / 2, hh = (yb - yt) / 2, q = 1 - (x / hw) ** 2; return q > 0 ? yc + hh * Math.sqrt(q) : null; };
const sideX = (row, u) => { const [, yt, yb, hw] = tab(u), yc = (yt + yb) / 2, hh = (yb - yt) / 2, q = 1 - ((row - yc) / hh) ** 2; return q > 0 ? hw * Math.sqrt(q) : null; };
[318, 352, 386, 420, 454, 488].forEach((r, k) => { const hw = [50, 58, 62, 60, 52, 38][k];
  for (const [sg, tag] of [[-1, ' L'], [1, ' R']]) {
    const quad = [[-sg * 4.3, r + 23], [-sg * 4.3, r + 62], [sg * hw * .5, r + 11.5], [sg * hw * .5, r + 50.5], [sg * hw, r], [sg * hw, r + 39]];
    const pts = []; let ok = true;
    for (const [x, row] of quad) { const u = frontU(x, row); if (u === null) { ok = false; break; } pts.push([x, u - 6, row], [x, u + 2, row]); }
    if (ok) hullB(`body_chest chevron ${k}${tag}`, pts, k % 2 ? 'pale_b' : 'pale_a');
  } });
[598, 620, 638].forEach((u, k) => { for (const [sg, tag] of [[-1, ' L'], [1, ' R']]) {
  const quad = [[-sg * 4, u], [-sg * 4, u + 26], [sg * 54, u + 2], [sg * 54, u + 24]], pts = []; let ok = true;
  for (const [x, uu] of quad) { const b = bottomRow(x, uu); if (b === null) { ok = false; break; } pts.push([x, uu, b + 3], [x, uu, b - 1.5]); }
  if (ok) hullB(`body_belly band ${k}${tag}`, pts, k % 2 ? 'pale_c' : 'pale_b'); } });
[590, 614, 638].forEach((c, k) => { for (const [sg, tag] of [[1, ' R'], [-1, ' L']]) {
  const quad = [[c, 448], [c + 29, 448], [c, 478], [c + 29, 478]], pts = []; let ok = true;
  for (const [uu, row] of quad) { const x = sideX(row, uu); if (x === null) { ok = false; break; } pts.push([sg * (x + 3), uu, row], [sg * (x - 1.5), uu, row]); }
  if (ok) hullB(`body_belly side ${k}${tag}`, pts, k % 2 ? 'pale_b' : 'pale_c'); } });
const errs = await runParts();
return { parts: parts.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
