// Jungle Spirit BODY + PAWS + TAIL + ARMOUR + VINES, ported from the approved Blender build to Forma (2026-12-03).
// Source numbers: rei-test/toolkits/faceted-creature-kit/examples/jungle_spirit/ spirit_body.py, spirit_foliage.py, spirit_armour.py
// (owner's reference-sheet pixels: dx sideways, s side column, r row). Frame = Forma world, Z up, creature faces -Y.
// Run AFTER build.js, in a SEPARATE forma_code call (no reset here: it appends to the scene build.js made).
// RESULT (2026-12-03): +266 parts, 0 errors; whole creature 429 parts, 9,436 triangles = OVER the 7,000 budget by 1,743
//   (inspect('tris'): hidden~693). Reads clearly as the Jungle Spirit in front/side/3q/back.
// NOT exact: skins are ONE colour per part (Blender coloured each face side), leaves are plain flat blades (no side notches,
//   curved spines or 3 tones), rails are per-segment boxes (small gaps at bends), plates lose their 3-tone bevel.
// TODO next: cut triangles (inspect('tris') lists per part), compare with the sheet, owner review.
const f = (n) => Number(n).toFixed(4); const hex = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const COL = { bark: '6e3b1b', bark_light: 'a35d2b', bark_dark: '482511', bark_deep: '2c170b', plate: 'bd7430', plate_light: 'e29a3d', plate_dark: '854a1e', tan: 'd29159', tan_light: 'eeb47d', tan_dark: '9c5f34', lime: 'b9e30c', lime_shade: '93c40c', leaf: '54a420', leaf_shade: '3b861f', deep: '27692a', deep_shade: '184f23', glow: '93f20c', glow_light: 'dcff8c', vine: '79bd12', gold: 'd8bd2e', wood_tan: 'c4874f' };
const TONE = { L: 'lime', B: 'lime_shade', M: 'leaf', S: 'leaf_shade', D: 'deep' };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a) => Math.hypot(...a), nrm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`; const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const UNIT = 0.02; const W = (dx, s, r) => [dx * UNIT, (s - 640) * UNIT, (561 - r) * UNIT]; const mirrorX = (p) => [-p[0], p[1], p[2]];
const parts = []; const add = (name, expr, colour) => parts.push([name, `${expr} | color(${hex(COL[colour]).map(f).join(',')}) | flat()`]);
const hullB = (name, pts, colour, both = true) => { const w = pts.map(p => W(...p)); add(name + (both ? ' R' : ''), H(w), colour); if (both) add(name + ' L', H(w.map(mirrorX)), colour); };
const skinE = (rings) => `skin([${rings.map(rg => '[' + rg.map(P3).join(',') + ']').join(',')}])`;
const skinB = (name, rings, colour, both = false) => { const w = rings.map(rg => rg.map(p => W(...p))); add(name + (both ? ' R' : ''), skinE(w), colour); if (both) add(name + ' L', skinE(w.map(rg => rg.map(mirrorX))), colour); };
const ringT = (p, t, n, r, N) => { const b = cross(t, n); const o = []; for (let k = 0; k < N; k++) { const th = k * 2 * Math.PI / N; o.push(add3(p, add3(mul(n, r * Math.cos(th)), mul(b, r * Math.sin(th))))); } return o; };
const tubeE = (path, N = 6) => { const pts = path.map(([c, r]) => [W(...c), r * UNIT]); const rings = []; let n = null; for (let i = 0; i < pts.length; i++) { const t = nrm(sub(pts[Math.min(i + 1, pts.length - 1)][0], pts[Math.max(i - 1, 0)][0])); if (!n) { n = nrm(cross(t, Math.abs(t[2]) < .9 ? [0, 0, 1] : [1, 0, 0])); } else { n = nrm(sub(n, mul(t, dot(n, t)))); } rings.push(ringT(pts[i][0], t, n, pts[i][1], N)); } return skinE(rings); };
const mir = (path) => path.map(([c, r]) => [[-c[0], c[1], c[2]], r]);
const tubeB = (name, path, colour, N = 6, both = true) => { add(name + (both ? ' R' : ''), tubeE(path, N), colour); if (both) add(name + ' L', tubeE(mir(path), N), colour); };
const strand = (name, pts, r, colour, both = true) => tubeB(name, pts.map(p => [p, r]), colour, 3, both);
const knot = (name, c, h, colour) => hullB(name, [[c[0] + h, c[1], c[2]], [c[0] - h, c[1], c[2]], [c[0], c[1] + h, c[2]], [c[0], c[1] - h, c[2]], [c[0], c[1], c[2] - h * 1.5], [c[0], c[1], c[2] + h * 1.5]], colour, true);
const leafAt = (name, a, b, wide, tone, fd) => { const ax = sub(b, a), L = len(ax), ud = nrm(ax); let face = sub(fd, mul(ud, dot(fd, ud))); face = len(face) < 1e-4 ? nrm(sub([0, 0, 1], mul(ud, ud[2]))) : nrm(face); const x = nrm(cross(face, ud)); const al = Math.atan2(face[2], ud[2]) * 180 / Math.PI, be = -Math.asin(Math.max(-1, Math.min(1, x[2]))) * 180 / Math.PI, ga = Math.atan2(x[1], x[0]) * 180 / Math.PI; add(name, `leaf(${f(L)},${f(wide)},${f(wide * .12)}) | rotate(${f(al)},0,0) | rotate(0,${f(be)},0) | rotate(0,0,${f(ga)}) | move(${P3(a)})`, TONE[tone]); };
const leafB = (name, root, tip, width, tone, core, both = true) => { for (const sg of (both ? [1, -1] : [1])) { const a = W(sg * root[0], root[1], root[2]), b = W(sg * tip[0], tip[1], tip[2]); leafAt(name + (both ? (sg > 0 ? ' R' : ' L') : ''), a, b, width * UNIT, tone, sub(mul(add3(a, b), .5), W(sg * core[0], core[1], core[2]))); } };
const railB = (name, path, hh, ht, colour, both = false, closed = false) => { for (const sg of (both ? [1, -1] : [1])) { const pts = path.map(p => W(sg * p[0], p[1], p[2])); const n = pts.length; const segs = closed ? n : n - 1; for (let i = 0; i < segs; i++) { const p = pts[i], q = pts[(i + 1) % n]; const a = nrm(sub(q, p)); let up = Math.abs(a[2]) < .85 ? [0, 0, 1] : [0, 1, 0]; up = nrm(sub(up, mul(a, dot(up, a)))); const sd = nrm(cross(a, up)); const c = []; for (const e of [p, q]) for (const u of [-1, 1]) for (const s of [-1, 1]) c.push(add3(e, add3(mul(up, u * hh * UNIT), mul(sd, s * ht * UNIT)))); add(`${name}${both ? (sg > 0 ? ' R' : ' L') : ''} ${i}`, H(c), colour); } } };
// ---- BODY ----
const SHOULDER = .27;
const trunkRing = (s, top, bottom, half) => { const tall = bottom - top; return [[-half * .55, s, top], [half * .55, s, top], [half, s, top + tall * .3], [half, s, bottom - tall * .34], [half * .5, s, bottom], [-half * .5, s, bottom], [-half, s, bottom - tall * .34], [-half, s, top + tall * .3]]; };
const limbRing = (row, front, back, inner, outer) => { const mid = (inner + outer) / 2, b = (back - front) * SHOULDER; return [[mid, front, row], [outer, front + b, row], [outer, back - b, row], [mid, back, row], [inner, back - b, row], [inner, front + b, row]]; };
const TRUNK = { chest: [[470, 340, 396, 32], [486, 308, 422, 56], [526, 292, 436, 70], [572, 298, 428, 60], [600, 308, 412, 44]], waist: [[582, 308, 408, 42], [630, 314, 416, 36], [668, 318, 402, 39], [698, 322, 392, 48]], hips: [[668, 322, 394, 46], [698, 320, 420, 66], [736, 328, 426, 66], [764, 344, 408, 46], [778, 362, 390, 22]] };
for (const [n, rs] of Object.entries(TRUNK)) skinB('body_' + n, rs.map(r => trunkRing(...r)), 'bark');
{ const NECK = [[356, 478, 570, 38], [300, 474, 548, 32], [258, 466, 522, 26], [222, 472, 508, 20]]; skinB('body_neck', NECK.map(([r, fr, b, h]) => [[-h * .55, fr, r], [h * .55, fr, r], [h, fr + (b - fr) * .35, r], [h, b - (b - fr) * .3, r], [h * .5, b, r], [-h * .5, b, r], [-h, b - (b - fr) * .3, r], [-h, fr + (b - fr) * .35, r]]), 'bark_dark'); }
const FRONT_LEG = [[368, 498, 578, 30, 90], [412, 512, 592, 30, 96], [447, 486, 584, 25, 97], [474, 508, 558, 34, 86], [497, 480, 574, 27, 97], [523, 504, 552, 36, 87], [542, 478, 564, 29, 95]];
const HIND_LEG = [[346, 690, 758, 30, 88], [392, 660, 764, 29, 101], [424, 674, 790, 33, 97], [448, 712, 816, 39, 92], [470, 740, 788, 43, 81], [498, 728, 794, 37, 91], [517, 714, 804, 31, 97], [532, 732, 788, 40, 85], [544, 704, 798, 31, 96]];
skinB('leg_front', FRONT_LEG.map(r => limbRing(...r)), 'bark', true); skinB('leg_hind', HIND_LEG.map(r => limbRing(...r)), 'bark', true);
// ---- PAWS ----
const PAW_TALL = .82, TOE_LONG = .78, TOE_GAP = 1.1, CLAW_HALF = .22; const low = (row) => 561 - (561 - row) * PAW_TALL;
const TOES = [[.19, 16, 'tan_dark'], [.27, 5, 'tan'], [.28, 0, 'tan_light'], [.26, 10, 'tan']];
const paw = (name, front, outer, inner, back) => {
  hullB(`paw_${name} heel`, [[inner + 6, front + 30 * TOE_LONG, 561], [outer - 6, front + 30 * TOE_LONG, 561], [inner + 4, back, 561], [outer - 4, back, 561], [inner + 8, front + 34 * TOE_LONG, low(523)], [outer - 8, front + 34 * TOE_LONG, low(523)], [inner + 8, back - 8, low(525)], [outer - 8, back - 8, low(525)]], 'bark');
  let left = inner; TOES.forEach(([share, step, colour], i) => { const right = left + (outer - inner) * share; const l = left + TOE_GAP, r = right - TOE_GAP, fr = front + step;
    const st = [[0, 3, 561], [0, 0, 549], [2, 4, 534], [7, 15, 523], [5, 34, 524], [2, 46, 534], [0, 46, 561]]; const pts = []; for (const [inset, behind, row] of st) for (const x of [l + inset, r - inset]) pts.push([x, fr + behind * TOE_LONG, low(row)]);
    hullB(`paw_${name} toe ${i}`, pts, colour);
    const mid = (l + r) / 2, half = (r - l) * CLAW_HALF; hullB(`paw_${name} claw ${i}`, [[mid - half, fr - 1.5, 561], [mid + half, fr - 1.5, 561], [mid - half, fr - 1.5, low(550)], [mid + half, fr - 1.5, low(550)], [mid, fr + .5, low(541)], [mid, fr - 5.5, 561], [mid - half, fr + 7, low(558)], [mid + half, fr + 7, low(558)], [mid, fr + 8, low(545)]], 'bark_deep');
    left = right; }); };
paw('front', 470, 99, 27, 563); paw('hind', 704, 100, 29, 798);
// ---- TAIL ----
{ const SPINE = [[742, 342, 28], [782, 326, 38], [814, 350, 40], [832, 396, 34], [840, 446, 24], [844, 498, 11]];
  const spineAt = (sh) => { const pl = Math.min(Math.max(sh, 0), 1) * (SPINE.length - 1); const i = Math.min(Math.floor(pl), SPINE.length - 2); const a = SPINE[i], b = SPINE[i + 1], t = pl - i; const ds = b[0] - a[0], dr = b[1] - a[1], L = Math.hypot(ds, dr); return [a[0] + ds * t, a[1] + dr * t, a[2] + (b[2] - a[2]) * t, dr / L, -ds / L]; };
  const onTail = (sh, turn, swell, lift = 0) => { const [s, row, rad, os, or] = spineAt(sh); const reach = rad * swell + lift; const along = Math.cos(turn * Math.PI / 180) * reach, dx = Math.sin(turn * Math.PI / 180) * reach; return [Math.abs(dx) < .01 ? 0 : dx, s + os * along, row + or * along]; };
  tubeB('tail_core', SPINE.map(([s, r, rad]) => [[0, s, r], rad]), 'leaf_shade', 8, false);
  const STEPS = [.06, .25, .45, .65, .84], REACH = .40, LIFT = 27;
  [[0, 'LLLMD', 50, false], [52, 'LLMML', 46, true], [112, 'MMDDM', 42, true], [180, 'DDDDD', 40, false]].forEach(([turn, tones, width, mirrored]) => STEPS.forEach((sh, i) => { const end = sh + REACH; const [s, row] = spineAt((sh + end) / 2); leafB(`tail_leaf ${turn} ${i}`, onTail(sh, turn, .78), onTail(end, turn, 1.0, LIFT), width * (1 - .08 * i), tones[i], [0, s, row], mirrored); }));
  [['B', [0, 738, 316], [0, 852, 384], 56], ['L', [0, 690, 328], [0, 822, 272], 52], ['M', [0, 652, 322], [0, 742, 270], 40], ['L', [14, 712, 328], [30, 806, 280], 40], ['L', [0, 740, 322], [0, 862, 328], 54], ['L', [0, 818, 400], [0, 878, 460], 44], ['D', [0, 836, 458], [0, 850, 556], 40], ['L', [10, 840, 462], [20, 866, 540], 34]].forEach(([tone, root, tip, width], i) => leafB(`tail_plume ${i}`, root, tip, width, tone, [0, 800, 380], root[0] > 0)); }
// ---- ARMOUR ----
const PLATES = { 'shoulder plate': [[[90, 484, 342], [84, 522, 306], [80, 557, 287], [90, 592, 306], [113, 591, 368], [110, 556, 406], [108, 515, 400], [111, 486, 372]], 99], 'hip plate': [[[112, 686, 389], [96, 722, 343], [94, 750, 343], [105, 766, 372], [116, 755, 424], [118, 735, 442], [118, 708, 418]], 106] };
const RUNES = { 'shoulder plate': [[517, 384], [515, 337], [540, 323], [563, 335], [561, 361], [540, 373], [527, 357], [531, 343], [546, 341], [550, 352]], 'hip plate': [[739, 362], [747, 373], [744, 394], [727, 416], [713, 398], [723, 383], [736, 386], [731, 401]] };
for (const [name, [outline, floor]] of Object.entries(PLATES)) { const ms = outline.reduce((a, p) => a + p[1], 0) / outline.length, mr = outline.reduce((a, p) => a + p[2], 0) / outline.length;
  const inward = (sh, depth, shift = 0) => outline.map(([dx, s, r]) => [depth !== undefined ? depth : dx + shift, s + (ms - s) * sh, r + (mr - r) * sh]);
  skinB('armour_' + name, [inward(.2, undefined, -38), inward(0), inward(.17, undefined, 3), inward(.28, floor), inward(.62, floor)], 'plate', true);
  strand('armour_' + name + ' rune', RUNES[name].map(([s, r]) => [floor + 1.5, s, r]), 3.2, 'glow'); }
const legAt = (rows, row) => { for (let i = 0; i < rows.length - 1; i++) { const a = rows[i], b = rows[i + 1]; if (a[0] <= row && row <= b[0]) { const t = (row - a[0]) / (b[0] - a[0]); return [1, 2, 3, 4].map(k => a[k] + (b[k] - a[k]) * t); } } const e = row < rows[0][0] ? rows[0] : rows[rows.length - 1]; return e.slice(1); };
const onLeg = (leg, corner, row, lift) => { const [fr, bk, inn, out] = legAt(leg, row); const [dx, s, r] = limbRing(row, fr, bk, inn, out)[corner]; const ox = dx - (inn + out) / 2, os = s - (fr + bk) / 2; const l = Math.hypot(ox, os) || 1; return [dx + ox / l * lift, s + os / l * lift, r]; };
const STRAPS = { front: [['sweep', 'plate_light', [[4, 468, 2, 1], [5, 460, 7, 4], [0, 444, 9, 6], [1, 423, 10, 6], [2, 404, 8, 6], [2, 392, .6, 17]]], ['sweep edge', 'plate_dark', [[5, 468, 2, 3], [0, 454, 3.5, 4.5], [1, 435, 3.5, 4.5], [2, 414, 2.5, 4]]], ['cuff', 'plate_light', [[3, 513, 5, 2], [2, 511, 7, 4], [1, 505, 9, 6], [0, 488, 11, 7], [5, 505, 9, 5], [4, 511, 6, 2]]], ['cuff lip', 'plate_dark', [[2, 521, 3, 4], [1, 516, 3.5, 6], [0, 501, 4, 7], [5, 516, 3.5, 5]]]], hind: [['sweep', 'plate_light', [[4, 490, 2, 1], [5, 482, 6, 4], [0, 468, 8, 5], [1, 452, 9, 6], [2, 434, 8, 6], [2, 424, .6, 15]]], ['cuff', 'plate_light', [[3, 513, 6, 3], [2, 512, 7, 5], [1, 510, 8, 6], [0, 506, 9, 6], [5, 510, 8, 4], [4, 512, 6, 2]]], ['hock cap', 'plate', [[0, 440, 2, 2], [1, 424, 7, 5], [2, 414, 10, 7], [3, 416, 9, 7], [4, 428, 3, 2]]]] };
const VW = { front: [466, 454, 440, 450, 478, 476], hind: [486, 474, 456, 466, 494, 494] };
for (const [ln, leg] of [['front', FRONT_LEG], ['hind', HIND_LEG]]) { for (const [n, colour, stops] of STRAPS[ln]) for (let i = 0; i < stops.length - 1; i++) { const pts = []; for (const [corner, row, half, lift] of [stops[i], stops[i + 1]]) for (const off of [lift, -3]) { const [dx, s, r] = onLeg(leg, corner, row, off); pts.push([dx, s, r - half], [dx, s, r + half]); } hullB(`armour_${ln} ${n} ${i}`, pts, colour); }
  railB(`armour_${ln} vine wrap`, VW[ln].map((row, c) => onLeg(leg, c, row, 3)), 4, 4.4, 'vine', true, true); }
hullB('armour_shin gem', [[97, 528, 461], [97, 539, 475], [97, 528, 489], [97, 518, 475], [82, 528, 475], [103, 528, 475]], 'glow');
hullB('armour_cannon gem', [[63, 794, 446], [77, 792, 466], [63, 788, 489], [49, 792, 466], [63, 776, 466], [63, 800, 466]], 'glow');
hullB('armour_moss clump', [[90, 782, 500], [102, 794, 504], [96, 806, 513], [80, 800, 519], [86, 776, 515], [102, 780, 509], [92, 794, 496]], 'lime_shade');
[['upper arm bark', 'bark_light', [[84, 508, 394], [102, 524, 404], [103, 546, 434], [90, 524, 448], [80, 512, 428], [90, 542, 398]]], ['forearm bark', 'bark', [[82, 536, 444], [101, 552, 450], [97, 568, 468], [81, 550, 476], [78, 538, 462]]], ['thigh bark', 'bark', [[86, 668, 374], [106, 682, 388], [104, 706, 422], [86, 690, 430], [80, 662, 398], [94, 700, 374]]], ['belly ridge', 'bark', [[34, 592, 394], [49, 604, 390], [46, 650, 396], [32, 664, 404], [38, 630, 414]]], ['flank slab', 'bark_light', [[34, 648, 330], [47, 660, 340], [46, 692, 352], [34, 688, 374], [38, 656, 364]]], ['flank slab low', 'bark', [[33, 640, 368], [45, 652, 376], [44, 676, 388], [32, 672, 400], [36, 644, 392]]], ['rump slab', 'bark_light', [[34, 742, 328], [50, 756, 342], [40, 772, 366], [30, 766, 340], [48, 740, 356]]]].forEach(([n, c, pts]) => hullB('armour_' + n, pts, c));
{ const OC = (x, u, v) => [x * 2.0, 456 + (u - 204) * 1.85, 362 + (v - 142.5) * 1.85];
  const cs = (n, pts, c, mirrored = true) => { const full = pts.concat(mirrored ? pts.filter(p => p[0]).map(p => [-p[0], p[1], p[2]]) : []); hullB('armour_' + n, full.map(p => OC(...p)), c, !mirrored); };
  const cr = (n, pts, half, c, o = {}) => railB('armour_' + n, pts.map(p => OC(...p)), half * 1.85, half * 1.85, c, !!o.both, !!o.closed);
  cs('chest mount', [[14, 207, 124], [23, 211, 142], [15, 209, 162], [0, 206, 168], [0, 206, 121], [13, 222, 126], [19, 224, 142], [12, 222, 160], [0, 222, 166], [0, 222, 122]], 'bark_deep');
  cr('chest frame', [[0, 121], [15, 128], [21, 142], [15, 157], [0, 165], [-15, 157], [-21, 142], [-15, 128]].map(([x, v]) => [x, 205.5, v]), 2.9, 'plate_light', { closed: true });
  cr('chest ring', [[0, 128], [10, 133.5], [12.5, 142.5], [9.5, 152], [0, 157.5], [-9.5, 152], [-12.5, 142.5], [-10, 133.5]].map(([x, v]) => [x, 204.5, v]), 1.7, 'vine', { closed: true });
  cs('chest gem', [[0, 205, 129.5], [8, 205, 136], [8, 205, 148], [0, 205, 156], [0, 198.5, 137], [3.6, 199.5, 142.5], [0, 199, 148.5], [4, 207.5, 142]], 'glow');
  cs('chest gem heart', [[0, 197.3, 135.5], [4.2, 199.6, 141], [0, 197.8, 146], [2.5, 201, 141], [0, 201, 134], [0, 201, 148]], 'glow_light');
  cr('chest chevron', [[-18, 204, 153.5], [-8, 203, 163], [0, 202.5, 169.5], [8, 203, 163], [18, 204, 153.5]], 2.0, 'gold');
  cr('chest wing', [[15, 207, 128], [25, 208, 121.5], [34, 217, 131], [34, 219, 149], [25, 209, 163], [14, 207, 157]], 2.7, 'plate', { both: true });
  cs('chest wing knot', [[30, 211, 128], [38, 216, 134], [33, 214, 140], [29, 218, 134], [36, 221, 128], [32, 213, 124]], 'wood_tan', false); }
hullB('armour_crystal socket', [[38, 578, 312], [38, 601, 289], [38, 624, 312], [38, 622, 336], [38, 601, 348], [38, 580, 334], [53, 586, 314], [53, 601, 300], [53, 616, 314], [53, 601, 338]], 'plate_light');
hullB('armour_back crystal', [[52, 601, 296], [52, 615, 316], [52, 601, 336], [52, 587, 316], [66, 601, 315], [46, 601, 316]], 'glow');
railB('armour_saddle strap', [[26, 622, 313], [35, 660, 321], [44, 694, 324], [50, 724, 336], [44, 748, 358]], 6, 5, 'plate', true);
railB('armour_flank strap', [[40, 634, 332], [45, 660, 346], [48, 690, 356]], 5, 5.5, 'plate_dark', true);
strand('armour_flank vine loop', [[42, 586, 330], [41, 591, 363], [40, 611, 379], [39, 634, 368], [43, 646, 336]], 4.6, 'vine');
[['flank vine long', [[40, 613, 377], [42, 613, 454]], 430], ['flank vine drop', [[41, 642, 345], [45, 645, 440]], 394]].forEach(([n, p, b]) => { strand('armour_' + n, p, 3, 'vine'); knot('armour_' + n + ' knot', [p[0][0] + 1, p[0][1] + 1, b], 4.6, 'vine'); });
leafB('armour_leg leaf', [86, 566, 400], [124, 606, 432], 26, 'L', [0, 560, 440]); leafB('armour_leg leaf low', [92, 568, 408], [110, 592, 462], 20, 'M', [0, 560, 440]);
strand('armour_leg vine', [[101, 576, 420], [112, 600, 442], [112, 600, 498]], 3, 'vine'); knot('armour_leg vine knot', [112, 600, 474], 5, 'vine');
// ---- build ----
const errs = []; for (const [n, e] of parts) { try { await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g, '_')} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 110)); } }
return { added: parts.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
// then: await forma.export('<path>.png', { size: 1000, views: ['front','side','3q','back'] });  await forma.export('<path>.glb', { scene: true });
