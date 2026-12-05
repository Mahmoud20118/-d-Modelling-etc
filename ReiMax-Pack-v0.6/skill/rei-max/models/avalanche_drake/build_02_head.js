// Avalanche Drake 2/4: HEAD (skull, snout, nose pad, mouth, lower jaw, chin, brows, crest, cheeks, eyes, nostrils, 2 horns). Run AFTER build_01 (appends, no reset).
// Source: model.py build_head(), numbers as in Blender (kit.block -> mass(), kit.hull both=True -> hullB(...,true), kit.tube -> tubeB). Fixed by eye vs the head close-up: cheek plates bigger, eyes bigger/more outward.
// Result: 19 parts, ~440 tris, 0 errors. Known gaps: head still reads short and pig-like against the sheet (wedge snout rise, V brow, big cheek triangles not reached); skull is a plain box behind the ruff; horns thinner than the sheet's.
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
// ---- head (model.py build_head): skull, long snout, nose pad, mouth line, lower jaw, chin, brows, crest, cheeks, eyes, nostrils, horns ----
mass('head_skull', [[0, 500, 190], [52, 498, 196], [56, 496, 280], [0, 500, 296], [40, 440, 205], [0, 438, 200], [40, 440, 270], [0, 440, 282]], 'sc_a');
mass('head_snout', [[0, 374, 252], [10, 374, 253], [24, 375, 276], [0, 375, 279], [0, 404, 236], [13, 404, 238], [32, 406, 270], [31, 404, 280], [0, 446, 212], [20, 446, 216], [42, 446, 250], [37, 446, 279], [0, 446, 281]], 'snout');
mass('head_nose pad', [[0, 369, 251], [8, 369, 252], [24, 372, 264], [18, 377, 275], [0, 377, 276], [0, 390, 243], [12, 392, 245], [28, 394, 266], [0, 414, 236], [12, 414, 238]], 'snout_l');
mass('head_mouth', [[0, 376, 279], [30, 384, 279], [36, 446, 281], [0, 446, 283], [0, 376, 283], [30, 384, 284], [36, 446, 285]], 'mouth');
mass('head_lower jaw', [[0, 384, 284], [24, 388, 284], [26, 392, 298], [0, 388, 302], [42, 446, 284], [50, 480, 292], [46, 480, 312], [0, 446, 316], [38, 446, 304]], 'jaw');
mass('head_chin plate', [[0, 386, 294], [16, 390, 296], [14, 396, 306], [0, 394, 308], [0, 388, 300]], 'pale_a');
hullB('head_brow', [[6, 420, 209], [8, 422, 217], [40, 424, 205], [66, 430, 201], [68, 434, 212], [40, 426, 215], [58, 486, 200], [58, 488, 216], [30, 440, 194], [44, 466, 189]], 'brow', true);
mass('head_forehead crest', [[0, 432, 224], [40, 446, 202], [0, 488, 136], [0, 440, 190], [26, 466, 168], [0, 436, 226], [34, 474, 196]], 'plate');
// fix by eye (reference head close-up): cheek plates are big pale triangles sweeping out and back from under the eye; eyes larger and more outward than the Blender numbers
hullB('head_cheek plate', [[46, 438, 236], [104, 462, 228], [98, 492, 262], [58, 462, 284], [62, 440, 264]], 'pale_c', true);
hullB('head_eye', [[32, 432, 223], [64, 423, 219], [76, 452, 225], [58, 454, 243], [32, 436, 238]], 'eye_c', true);
for (const [sg, tag] of [[1, ' R'], [-1, ' L']]) hullB('head_nostril' + tag, [[sg * 10, 369, 258], [sg * 18, 369, 258], [sg * 18, 371, 266], [sg * 10, 371, 268], [sg * 12, 378, 260], [sg * 16, 378, 264]], 'mouth');
// swept-back crystal horns (side trace: base col 468 row 204, tip col 534 row 100): outer horn plus a darker inner core
tubeB('head_horn', [[[42, 468, 204], 23], [[62, 478, 185], 21], [[76, 490, 160], 18], [[80, 504, 132], 14], [[72, 520, 112], 9], [[64, 534, 100], 2.5]], 'cry_b', 6, true);
tubeB('head_horn inner', [[[48, 470, 204], 10], [[68, 482, 186], 9], [[80, 494, 160], 8], [[82, 508, 134], 6], [[74, 522, 116], 3]], 'cry_a', 5, true);
const errs = await runParts();
return { parts: parts.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
