// Jungle Spirit (head + mane + antlers + vines + crystals), ported from the approved Blender build to Forma (2026-12-03).
// Numbers come from rei-test/toolkits/faceted-creature-kit/examples/jungle_spirit/ : spirit_head.py, spirit_mane.py,
// spirit_antlers.py, spirit_common.py (owner's reference-sheet pixels: dx sideways, s side column, r row).
// Needs the NEW Forma build (hull, skin, leaf, inspect('tris'), whole-scene PNG). Run: paste this whole file into ONE forma_code call.
// Frame: Forma world, Z up, creature faces -Y (x = dx*0.02, y = (s-640)*0.02, z = (561-r)*0.02) = the Blender kit's world.
// RESULT (2026-12-03): 163 parts, 0 errors, 4,216 triangles (budget 7,000), builds in about 1 s, native preview 90 ms.
// NOT yet ported: body, legs, paws, armour, chest gem, foliage tail; leaves are plain flat blades (Blender had side notches,
//   curved spines and 3 tones); mane is one tone per leaf; stud texture (use studs() later); not compared with the sheet; owner has not reviewed.
await forma.reset();
const f = (n) => Number(n).toFixed(4);
const hex = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const COL = { face: '74452c', face_light: '9a6341', muzzle: 'bd8a62', paw: 'cd9b74', wood_light: 'a0613a', wood_deep: '382219', wood_tan: 'c4874f', void: '150f10', gold: 'd8bd2e', fang: 'e8d6b8', vine_dark: '4b8a10', vine: '79bd12', glow: '93f20c', lime: 'b9e30c', lime_shade: '93c40c', leaf: '54a420', leaf_shade: '3b861f', deep: '27692a', deep_shade: '184f23', plate_dark: '854a1e', bark_light: 'a35d2b' };
const TONE = { L: 'lime', B: 'lime_shade', M: 'leaf', S: 'leaf_shade', D: 'deep' };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a) => Math.hypot(...a), nrm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`;
const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const GROUND = 561, MIDDLE = 640, UNIT = 0.02;
const W = (dx, s, r) => [dx * UNIT, (s - MIDDLE) * UNIT, (GROUND - r) * UNIT];
const NOSE = 420, EYER = 211, ALONG = 1.85, ACROSS = 2.0, OLDN = 189.2, OLDE = 68, EYE_OUT = .7, EYE_FWD = .6, EAR_SEAT = 1.2;
const head = (x, u, v) => [x * ACROSS, NOSE + (u - OLDN) * ALONG, EYER + (v - OLDE) * ALONG]; const HW = (x, u, v) => W(...head(x, u, v));
const parts = []; const add = (name, expr, colour) => parts.push([name, `${expr} | color(${hex(COL[colour]).map(f).join(',')}) | flat()`]);
const mirrorX = (p) => [-p[0], p[1], p[2]];
const mass = (name, pts, colour) => { const full = pts.concat(pts.filter(p => p[0]).map(p => [-p[0], p[1], p[2]])); add(name, H(full.map(p => HW(...p))), colour); };
const pair = (name, pts, colour) => { const r = pts.map(p => HW(...p)); add(name + ' R', H(r), colour); add(name + ' L', H(r.map(mirrorX)), colour); };
// ---- HEAD (spirit_head.py) ----
const skullPts = [[10, 205, 63], [14, 215, 60], [15, 226, 64], [12, 235, 70], [16, 214, 74], [15, 228, 82], [11, 232, 87], [9, 209, 84], [8, 204, 68], [13, 207, 70]];
const sockets = [[3.5, 198, 70], [14, 202, 65.5], [14.5, 204, 71], [5, 200, 75], [3.5, 211, 70], [14, 215, 65.5], [14.5, 216, 71], [5, 212, 75]];
mass('head_nose bridge', [[2.8, 197, 72.5], [3.4, 207, 64], [5, 213, 63.5], [4.2, 199, 78], [5, 211, 76], [2.6, 195.5, 74]], 'face_light');
mass('head_forehead plate', [[5, 207, 64.5], [10, 210, 58.5], [11, 224, 57], [7, 227, 62], [3, 204, 59.5], [9, 218, 66]], 'face_light');
pair('head_angry brow', [[1.5, 205, 68], [3, 201.5, 69.5], [14.5, 205, 61], [17, 212, 62], [15, 220, 66], [3, 213, 67], [13, 208, 66.5], [5, 204.5, 71]], 'wood_light');
pair('head_brow shadow', [[3, 202.5, 69.8], [13.5, 205, 64], [14.5, 210, 66], [4.5, 207, 72]], 'wood_deep');
pair('head_eye', [[4.6, 204.2, 72], [12.6, 206.4, 66.8], [13, 208, 69.8], [6.2, 205.4, 74], [6, 210, 71], [12, 212, 68]].map(p => [p[0] + EYE_OUT, p[1] - EYE_FWD, p[2]]), 'glow');
pair('head_cheek block', [[9, 206, 74], [16, 213, 72], [17.5, 224, 76], [15, 231, 83], [10, 218, 86], [8, 208, 81], [15, 214, 82]], 'face');
pair('head_cheek ridge', [[11, 206, 75], [17, 212, 73.5], [18.5, 222, 78], [15, 214, 78.5]], 'wood_light');
mass('head_muzzle block', [[5.5, 192.5, 75], [8, 196, 73.5], [10.5, 211, 74], [11.5, 214, 83], [8.5, 196, 84], [6.2, 192, 82.5], [7, 205, 72]], 'face_light');
pair('head_muzzle pad', [[.4, 190.8, 79], [5, 190.5, 78.5], [8.6, 193.5, 80], [8.4, 195, 85], [5, 191.5, 86], [.6, 191.2, 85.2], [2, 200, 79.5], [8, 201, 80.5], [7.4, 201, 85], [1.5, 201, 85.6]], 'muzzle');
mass('head_nose', [[5, 189.6, 74.5], [3.6, 192, 72.8], [3.8, 194.5, 78.2], [1.4, 189.2, 79.6], [5.2, 193, 74.2], [2, 196, 75]], 'wood_deep');
mass('head_mouth line', [[5.5, 196, 83.2], [8, 214, 82.8], [5.2, 196, 86], [7.4, 214, 85.6], [3, 193.5, 85]], 'void');
mass('head_lower jaw', [[5.2, 193.6, 85.8], [6, 197, 85.4], [9.4, 222, 83], [8.6, 230, 85], [7.4, 224, 90.5], [5.6, 200, 92], [4.4, 194.4, 90.6]], 'face');
mass('head_chin plate', [[3.4, 193, 87], [3.8, 197, 92.6], [3, 194, 91.6], [4, 204, 92.4]], 'muzzle');
const shard = (name, base, tip, width, thick, colour, normal = [0, -1, 0]) => { const b = HW(...base), t = HW(...tip); const ax = sub(t, b); const L = len(ax); const a = nrm(ax); let nw = nrm([normal[0] * UNIT, normal[1] * UNIT, -normal[2] * UNIT]); nw = nrm(sub(nw, mul(a, dot(nw, a)))); if (len(nw) < 1e-3) nw = [0, -1, 0]; const sd = nrm(cross(a, nw)); const w = width * ALONG * UNIT, th = thick * ALONG * UNIT; const pts = []; for (const s of [-1, 1]) for (const k of [-1, 1]) pts.push(add3(add3(b, mul(sd, w * s)), mul(nw, th * k))); pts.push(t); pts.push(add3(b, mul(a, L * .45))); add(name + ' R', H(pts), colour); add(name + ' L', H(pts.map(mirrorX)), colour); };
shard('head_fang', [7.7, 196.4, 82.6], [8.4, 195.4, 93], 3.4, 3, 'fang'); shard('head_small tooth', [8.2, 204, 83.4], [8.9, 204, 88.4], 2.6, 2.2, 'fang');
pair('head_ear', [[13, 219, 65.5], [14, 229, 62.5], [33, 237, 59.5], [21, 232, 72], [13.5, 224, 74], [19, 222.5, 62.5]], 'muzzle');
pair('head_ear inner', [[16, 219.8 + EAR_SEAT, 66], [29, 232 + EAR_SEAT, 60.8], [19, 222.5 + EAR_SEAT, 71], [22, 227 + EAR_SEAT, 65]], 'paw');
shard('head_brow horn', [12, 216, 62], [21, 224, 52], 5, 4, 'wood_tan');
{ const pts = [[0, 207.5, 52.5], [5.6, 203, 60.5], [0, 199.5, 69], [-5.6, 203, 60.5]].map(p => HW(...p)); const h = 1.35 * ALONG * UNIT, d = 1.6 * ALONG * UNIT; for (let i = 0; i < 4; i++) { const p = pts[i], q = pts[(i + 1) % 4]; const a = nrm(sub(q, p)); const up = nrm(cross(a, [0, 1, 0])); const P8 = []; for (const e of [p, q]) for (const sy of [-1, 1]) for (const sh of [-1, 1]) P8.push([e[0] + up[0] * h * sh, e[1] + sy * d + up[1] * h * sh, e[2] + up[2] * h * sh]); add('head_crest frame ' + i, H(P8), 'gold'); } }
mass('head_crest backing', [[0, 208, 53.5], [5, 204, 60.5], [0, 200.5, 68], [4, 213, 61], [0, 213, 55], [0, 210, 66]], 'vine_dark');
add('head_crest gem', H([[0, 205.4, 55.5], [3.2, 202.6, 60.5], [0, 200.8, 65], [-3.2, 202.6, 60.5], [0, 200.3, 59], [0, 207, 62]].map(p => HW(...p))), 'glow');
// ---- native flat leaf from root a to tip b, face direction fd (world). Orientation = Rz*Ry*Rx applied in that pipe order ----
const leafAt = (name, a, b, wide, tone, fd) => { const ax = sub(b, a), L = len(ax), ud = nrm(ax); let face = sub(fd, mul(ud, dot(fd, ud))); face = len(face) < 1e-4 ? nrm(sub([0, 0, 1], mul(ud, ud[2]))) : nrm(face); const x = nrm(cross(face, ud));
  const al = Math.atan2(face[2], ud[2]) * 180 / Math.PI, be = -Math.asin(Math.max(-1, Math.min(1, x[2]))) * 180 / Math.PI, ga = Math.atan2(x[1], x[0]) * 180 / Math.PI;
  add(name, `leaf(${f(L)},${f(wide)},${f(wide * .12)}) | rotate(${f(al)},0,0) | rotate(0,${f(be)},0) | rotate(0,0,${f(ga)}) | move(${P3(a)})`, TONE[tone]); };
const FACEP = W(0, 512, 215);
const headLeaf = (name, root, tip, width, tone, both = true) => { for (const sg of (both ? [1, -1] : [1])) { const ra = head(...root), rb = head(...tip); const a = W(sg * ra[0], ra[1], ra[2]), b = W(sg * rb[0], rb[1], rb[2]); const mid = mul(add3(a, b), .5); leafAt(name + (both ? (sg > 0 ? ' R' : ' L') : ''), a, b, width * ACROSS * UNIT, tone, sub(mid, [sg * FACEP[0], FACEP[1], FACEP[2]])); } };
[[[0, 214, 61], [0, 214, 36], 8.5, 'L'], [[4.5, 217, 61], [8, 221, 42], 7, 'L'], [[8, 222, 62], [14, 233, 49], 6.5, 'M'], [[0, 221, 60], [0, 237, 44], 9, 'M'], [[0, 226, 66], [0, 250, 55], 10, 'D']].forEach(([r, t, w, tn], i) => headLeaf('head_crest leaf ' + i, r, t, w, tn, !!r[0]));
[[[13, 213, 74], [21, 211, 92], 7.5, 'L'], [[14, 220, 74], [28, 227, 87], 8, 'M']].forEach(([r, t, w, tn], i) => headLeaf('head_cheek leaf ' + i, r, t, w, tn, true));
// ---- MANE (spirit_mane.py) ----
const FRONT_BIB = [[[0, 214, 90], [0, 204, 110], 18, 'L'], [[0, 211, 98], [0, 199.5, 130], 17, 'L'], [[7, 213, 89], [12, 201.5, 121], 14, 'B'], [[10, 214, 85], [26, 204.5, 110], 15, 'L'], [[12, 217, 80], [39, 209, 104], 15, 'L'], [[13, 219, 75], [51, 217, 100], 13, 'B'], [[13, 220, 72], [42, 218, 86], 11, 'B'], [[11, 222, 66], [36, 226, 71], 10, 'M']];
const FRONT_UNDER = [[[0, 218, 106], [0, 207, 137], 15, 'S'], [[6, 219, 100], [21, 209, 132], 14, 'S'], [[13, 220, 96], [37, 213, 126], 15, 'D'], [[19, 222, 92], [48, 218, 114], 14, 'S'], [[22, 226, 86], [50, 226, 94], 12, 'D']];
const BACK_ROWS = [[[0, 225, 62], [0, 253, 73], 18, 'L'], [[0, 232, 71], [0, 273, 83], 25, 'L'], [[0, 241, 81], [0, 290, 94], 28, 'B'], [[0, 249, 91], [0, 303, 106], 27, 'L'], [[0, 256, 95], [0, 292, 117], 22, 'B'], [[9, 232, 66], [28, 264, 84], 17, 'B'], [[13, 238, 75], [36, 270, 98], 20, 'L'], [[17, 245, 85], [45, 269, 109], 19, 'B'], [[9, 251, 93], [22, 289, 117], 20, 'L'], [[22, 252, 95], [45, 270, 116], 17, 'M'], [[0, 224, 64], [0, 262, 52], 19, 'L'], [[7, 227, 65], [25, 264, 55], 15, 'B'], [[0, 238, 70], [0, 285, 66], 23, 'M'], [[10, 244, 78], [31, 284, 79], 17, 'L']];
const SIDE_SWEEP = [[[10, 228, 66], [31, 253, 64], 11, 'B'], [[12, 229, 74], [39, 267, 77], 13, 'L'], [[14, 233, 83], [35, 281, 88], 13, 'B'], [[13, 223, 80], [43, 246, 91], 13, 'L'], [[13, 225, 89], [52, 241, 107], 13, 'B'], [[15, 234, 91], [46, 268, 101], 14, 'M'], [[18, 238, 98], [39, 291, 103], 12, 'S'], [[15, 226, 96], [46, 238, 121], 13, 'S'], [[22, 240, 102], [48, 262, 117], 12, 'D'], [[20, 224, 104], [30, 233, 129], 13, 'D'], [[16, 222, 96], [31, 218, 122], 12, 'D']];
const UNDER_CHEST = [[[0, 217, 150], [0, 214, 184], 17, 'M'], [[8, 219, 150], [16, 217, 178], 13, 'S'], [[13, 222, 150], [25, 226, 172], 12, 'D'], [[3, 223, 155], [7, 236, 181], 13, 'D']];
const LAYERS = [['mane bib', FRONT_BIB, [0, -1, .25], 1.38, 1.16, 5], ['mane under', FRONT_UNDER, [0, -1, .15], 1.38, 1.12, 4], ['mane back', BACK_ROWS, [0, .6, .8], 1.12, 1.1, 0], ['mane side', SIDE_SWEEP, [1, -.1, .45], 1.45, 1.18, 0], ['chest leaf', UNDER_CHEST, [0, -1, .1], 1.15, 1.0, 0]];
const longer = (r, t, s) => r.map((a, i) => a + (t[i] - a) * s);
for (const [name, rows, normal, fat, length, forward] of LAYERS) rows.forEach(([root, tip, width, tone], i) => { const end = longer(root, tip, length); const both = root[0] !== 0 || tip[0] !== 0;
  for (const sg of (both ? [1, -1] : [1])) { const ra = head(...root), rb = head(end[0], end[1] - forward, end[2]); const a = W(sg * ra[0], ra[1], ra[2]), b = W(sg * rb[0], rb[1], rb[2]); leafAt(`mane_${name} ${i}${both ? (sg > 0 ? ' R' : ' L') : ''}`, a, b, width * fat * ACROSS * UNIT, tone, [sg * normal[0], normal[1], normal[2]]); } });
[['L', [30, 486, 338], [46, 438, 392], 30], ['M', [46, 494, 346], [72, 464, 406], 28], ['D', [40, 504, 352], [56, 492, 414], 26]].forEach(([tone, root, tip, width], i) => { for (const sg of [1, -1]) leafAt(`mane_drape ${i} ${sg > 0 ? 'R' : 'L'}`, W(sg * root[0], root[1], root[2]), W(sg * tip[0], tip[1], tip[2]), width * UNIT, tone, sub(mul(add3(W(sg * root[0], root[1], root[2]), W(sg * tip[0], tip[1], tip[2])), .5), W(0, 530, root[2]))); });
{ const CORE = [[9, 226, 66], [14, 222, 82], [20, 224, 104], [16, 217, 119], [7, 214, 121], [7, 235, 71], [14, 240, 84], [19, 244, 99], [10, 254, 101], [8, 216, 92]]; const full = CORE.concat(CORE.map(p => [-p[0], p[1], p[2]])); add('mane_core', H(full.map(p => HW(...p))), 'deep_shade'); }
// ---- ANTLERS (spirit_antlers.py): N-sided tubes via skin with parallel-transported rings ----
const ring = (p, t, n, r, N) => { const b = cross(t, n); const o = []; for (let k = 0; k < N; k++) { const th = k * 2 * Math.PI / N; o.push(add3(p, add3(mul(n, r * Math.cos(th)), mul(b, r * Math.sin(th))))); } return o; };
const tubeExpr = (path, N = 6) => { const pts = path.map(([c, r]) => [W(...c), r * UNIT]); const rings = []; let n = null; for (let i = 0; i < pts.length; i++) { const t = nrm(sub(pts[Math.min(i + 1, pts.length - 1)][0], pts[Math.max(i - 1, 0)][0])); if (!n) { n = nrm(cross(t, Math.abs(t[2]) < .9 ? [0, 0, 1] : [1, 0, 0])); } else { n = nrm(sub(n, mul(t, dot(n, t)))); } rings.push(ring(pts[i][0], t, n, pts[i][1], N)); } return `skin([${rings.map(rg => '[' + rg.map(P3).join(',') + ']').join(',')}])`; };
const mir = (path) => path.map(([c, r]) => [[-c[0], c[1], c[2]], r]);
const BR = [['beam', [[[11, 474, 197], 10], [[38, 498, 173], 12], [[72, 530, 156], 11.5], [[97, 556, 148], 11]]], ['long branch', [[[95, 553, 150], 10], [[124, 590, 158], 9.5], [[139, 634, 153], 9], [[147, 668, 138], 8], [[148, 678, 103], 6.5]]], ['upper branch', [[[97, 556, 150], 10.5], [[92, 567, 117], 10], [[80, 552, 97], 9], [[60, 534, 84], 7.5], [[43, 521, 79], 5]]], ['outer branch', [[[97, 556, 142], 8.5], [[117, 592, 118], 8.5], [[122, 603, 93], 7], [[106, 608, 82], 5]]], ['outer tine', [[[118, 596, 117], 6.5], [[134, 628, 104], 6], [[140, 642, 91], 4.5]]], ['inner tine', [[[36, 496, 172], 8], [[35, 489, 148], 7.5], [[20, 481, 120], 4]]]];
for (const [n, path] of BR) { const c = n.includes('tine') ? 'bark_light' : 'plate_dark'; add('antler_' + n + ' R', tubeExpr(path), c); add('antler_' + n + ' L', tubeExpr(mir(path)), c); }
{ const [dx, s, r] = [68, 533, 132], half = 13, tall = 29; const rg = [[1, 0], [.5, .87], [-.5, .87], [-1, 0], [-.5, -.87], [.5, -.87]].map(([x, y]) => W(dx + half * x, s + half * y, r + 2)); const pts = rg.concat([W(dx, s, r - tall), W(dx, s, r + tall * .85)]); add('antler_crystal R', H(pts), 'glow'); add('antler_crystal L', H(pts.map(mirrorX)), 'glow'); }
const WR = [[[58, 513, 165], [65, 520, 160], 14], [[93, 567, 124], [92, 565, 114], 12.5], [[126, 592, 159], [132, 604, 157], 12]];
WR.forEach(([a, b, r], i) => { const p = [[a, r], [b, r]]; add(`antler_vine wrap ${i} R`, tubeExpr(p), 'vine'); add(`antler_vine wrap ${i} L`, tubeExpr(mir(p)), 'vine'); });
const DR = [[142, 674, 118, 172, 150], [135, 637, 152, 228, 200], [95, 562, 130, 205, 190]];
DR.forEach(([dx, s, top, bot, bead], i) => { const p = [[[dx, s, top], 3.2], [[dx, s, bot], 3.2]]; add(`antler_vine drop ${i} R`, tubeExpr(p, 3), 'vine'); add(`antler_vine drop ${i} L`, tubeExpr(mir(p), 3), 'vine');
  const h = 5.2, k = [W(dx + h, s, bead), W(dx - h, s, bead), W(dx, s + h, bead), W(dx, s - h, bead), W(dx, s, bead - h * 1.5), W(dx, s, bead + h * 1.5)]; add(`antler_vine knot ${i} R`, H(k), 'vine'); add(`antler_vine knot ${i} L`, H(k.map(mirrorX)), 'vine'); });
{ const lp = [[[96, 560, 150], 3.2], [[112, 579, 183], 3.2], [[118, 598, 191], 3.2], [[128, 618, 180], 3.2], [[137, 637, 154], 3.2]]; add('antler_vine loop R', tubeExpr(lp, 3), 'vine'); add('antler_vine loop L', tubeExpr(mir(lp), 3), 'vine');
  const tp = [[[118, 598, 191], 3], [[118, 599, 218], 3]]; add('antler_vine tail R', tubeExpr(tp, 3), 'vine'); add('antler_vine tail L', tubeExpr(mir(tp), 3), 'vine'); }
// ---- build ----
const errs = []; const ev = async (n, e) => { try { await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g, '_')} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 110)); } };
for (const [n, e] of parts) await ev(n, e);
{ const full = skullPts.concat(skullPts.filter(p => p[0]).map(p => [-p[0], p[1], p[2]])).map(p => HW(...p)); await ev('head_skull', `${H(full)} | color(${hex(COL.face).map(f).join(',')}) | flat()`);
  for (const s of [1, -1]) { try { await forma.eval(`head_skull = head_skull | cut(${H(sockets.map(p => HW(s * p[0], p[1], p[2])))})`); } catch (x) { errs.push('skull socket ' + s); } } }
return { parts: parts.length + 1, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
// then: await forma.export('<path>.png', { size: 1000, views: ['front','side','3q','back'] });  await forma.export('<path>.glb', { scene: true });
// close-up: forma.export('<path>.png', { size: 900, parts: ['head_*'], views: ['front'] })
