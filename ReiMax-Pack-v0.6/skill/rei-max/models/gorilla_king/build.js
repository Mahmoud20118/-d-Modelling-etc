// Gorilla King (HEAD + CROWN + MANE/BACK FUR + BIB), ported from the approved Blender build to Forma (2026-12-03).
// Source: faceted-creature-kit gorilla in scratch-workspaces/.../scratch-2026-11-27-e2d160/gorilla/ :
//   gorilla_common.py (W mapping, leaf), gorilla_head.py, gorilla_crown.py, gorilla_mane.py (owner's reference-sheet pixels: dx, s column, r row).
// Run order: 1) this file (it RESETS the scene), 2) build_body.js (appends). Each is pasted into ONE forma_code call.
// Frame: Forma world, Z up, creature faces -Y: x = dx*0.02, y = (s-760)*0.02, z = (445-r)*0.02.
// Known gaps: see STATUS.md (leaves are flat blades without side notches/arch; slabs and cheek plate are convex hulls, so zigzag outline notches are filled; one colour per part).
await forma.reset();
const f = (n) => Number(n).toFixed(4);
const hex = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const COL = { fur: '2b2933', fur_light: '3a3844', fur_dark: '201e27', fur_deep: '141319', skin: 'd9c4b4', skin_light: 'e9d8c9', skin_dark: 'b79f91', pad: '4a4042', gold: 'f0b918', gold_light: 'ffd23f', gold_dark: 'c89208', eye: 'e3261f', void: '0c0b10' };
const TONE = { L: 'fur_light', M: 'fur', D: 'fur_dark', P: 'skin_light' };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a) => Math.hypot(...a), nrm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`; const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const UNIT = 0.02, GROUND = 445, MIDDLE = 760; const W = (dx, s, r) => [dx * UNIT, (s - MIDDLE) * UNIT, (GROUND - r) * UNIT];
const mirrorX = (p) => [-p[0], p[1], p[2]];
const parts = []; const add = (name, expr, colour) => parts.push([name, `${expr} | color(${hex(COL[colour]).map(f).join(',')}) | flat()`]);
const hullB = (name, pts, colour, both = false) => { const w = pts.map(p => W(...p)); add(name + (both ? ' R' : ''), H(w), colour); if (both) add(name + ' L', H(w.map(mirrorX)), colour); };
const mass = (name, right, colour) => hullB(name, right.concat(right.filter(p => p[0]).map(p => [-p[0], p[1], p[2]])), colour);
const skinE = (rings) => `skin([${rings.map(rg => '[' + rg.map(P3).join(',') + ']').join(',')}])`;
const skinB = (name, rings, colour, both = false) => { const w = rings.map(rg => rg.map(p => W(...p))); add(name + (both ? ' R' : ''), skinE(w), colour); if (both) add(name + ' L', skinE(w.map(rg => rg.map(mirrorX))), colour); };
// slab: flat-sided zigzag slab (Blender fan) -> hull of near face, far face and the raised hub. R and L.
const slab = (name, front, hub, thick, colour) => { for (const sg of [1, -1]) { const pts = []; for (const [dx, s, r] of front) { pts.push(W(sg * dx, s, r), W(sg * dx, s + thick, r)); } pts.push(W(sg * hub[0], hub[1], hub[2]), W(sg * hub[0], hub[1] + thick, hub[2])); add(name + (sg > 0 ? ' R' : ' L'), H(pts), colour); } };
// native flat blade root a -> tip b (world), face direction fd (world)
const leafAt = (name, a, b, wide, tone, fd) => { const ax = sub(b, a), L = len(ax), ud = nrm(ax); let face = sub(fd, mul(ud, dot(fd, ud))); face = len(face) < 1e-4 ? nrm(sub([0, 0, 1], mul(ud, ud[2]))) : nrm(face); const x = nrm(cross(face, ud));
  const al = Math.atan2(face[2], ud[2]) * 180 / Math.PI, be = -Math.asin(Math.max(-1, Math.min(1, x[2]))) * 180 / Math.PI, ga = Math.atan2(x[1], x[0]) * 180 / Math.PI;
  add(name, `leaf(${f(L)},${f(wide)},${f(wide * .12)}) | rotate(${f(al)},0,0) | rotate(0,${f(be)},0) | rotate(0,0,${f(ga)}) | move(${P3(a)})`, TONE[tone]); };
// sheet-space lock: root/tip as (dx,s,r), normal as (dx,s,r)-axes direction (r is down, so z = -r)
const lock = (name, root, tip, width, tone, normal) => leafAt(name, W(...root), W(...tip), width * UNIT, tone, [normal[0], normal[1], -normal[2]]);
// ================= HEAD (gorilla_head.py) =================
const SOCKET = [[10, 590, 152], [64, 600, 145], [64, 600, 165], [12, 590, 165], [11, 620, 155], [60, 630, 149], [58, 630, 163], [13, 620, 163]];
const pair = (n, pts, c) => hullB('head_' + n, pts, c, true);
const skullR = [[22, 640, 112], [44, 668, 112], [30, 705, 104], [50, 712, 114], [34, 728, 125], [50, 722, 180], [62, 665, 140], [66, 695, 150], [54, 646, 130], [60, 655, 175], [6, 608, 125], [34, 614, 132], [6, 618, 170], [30, 628, 172], [43, 634, 150], [44, 644, 172], [44, 640, 200], [40, 700, 205], [20, 620, 195]];
mass('head_forehead plate', [[8, 596, 140], [0, 592, 146], [18, 602, 126], [24, 614, 132], [0, 612, 112], [22, 628, 116], [0, 630, 110]], 'fur_light');
pair('temple ridge', [[48, 634, 124], [62, 650, 134], [64, 662, 160], [50, 644, 146], [48, 650, 118], [55, 654, 166]], 'fur_dark');
slab('head_angry brow', [[0, 586, 143], [30, 589, 133], [50, 606, 125], [60, 622, 132], [58, 624, 140], [40, 598, 144], [20, 590, 151], [11, 589, 158], [0, 585, 157]], [26, 585, 142], 22, 'skin');
pair('brow shadow', [[11, 602, 153], [40, 610, 144], [40, 620, 145], [11, 614, 155], [24, 601, 148], [40, 610, 146], [11, 602, 155]], 'void');
pair('eye', [[14, 600, 157], [37, 607, 149], [33, 604, 159], [18, 601, 163], [14, 615, 157], [37, 620, 149], [33, 617, 159], [18, 615, 163]], 'eye');
const MUZZLE = [[161, 596, 10], [172, 585, 18], [184, 575, 25], [194, 569, 30], [201, 571, 31]], CHIN = [[205, 574, 30], [214, 573, 29], [222, 578, 26], [229, 590, 19]], MB = 624;
const snout = (n, rows, c) => skinB('head_' + n, rows.map(([r, fr, w]) => [[-w, MB, r], [-w, fr + 15, r], [-w * .6, fr + 3, r], [0, fr, r], [w * .6, fr + 3, r], [w, fr + 15, r], [w, MB, r]]), c);
snout('muzzle', MUZZLE, 'skin_light'); snout('chin', CHIN, 'skin');
const CHEEK = [[24, 168], [33, 167], [41, 165], [51, 150], [48, 161], [57, 170], [43, 180], [55, 200], [48, 224], [36, 217], [35, 206], [34, 193], [26, 177]];
const cheekS = (dx, r) => 568 + 1.22 * dx + .1 * (r - 190);
slab('head_cheek plate', CHEEK.map(([dx, r]) => [dx, cheekS(dx, r), r]), [42, cheekS(42, 190), 190], 22, 'skin');
pair('nostril', [[3, 580, 171], [13, 586, 176], [11, 585, 179], [4, 579, 175], [4, 590, 172], [12, 592, 177]], 'void');
mass('head_mouth line', [[0, 570, 201.5], [20, 576, 202], [20, 576, 204.5], [0, 570, 204.5], [0, 598, 202], [20, 598, 204]], 'void');
pair('mouth corner', [[18, 574, 201.5], [18, 575, 204.5], [34, 588, 208], [34, 588, 211], [18, 598, 202], [32, 600, 211]], 'void');
mass('head_jaw sides', [[30, 600, 206], [38, 646, 196], [28, 646, 222], [22, 604, 226], [0, 606, 228], [0, 640, 224], [26, 604, 204]], 'skin_dark');
pair('ear', [[52, 668, 132], [65, 676, 122], [72, 690, 130], [66, 693, 150], [55, 678, 157], [50, 670, 148], [50, 692, 136]], 'skin');
pair('ear inner', [[66, 673, 130], [74, 682, 133], [70, 682, 148], [61, 672, 148], [58, 684, 136], [67, 689, 141]], 'skin_dark');
// ================= CROWN (gorilla_crown.py) =================
{ const CEN = [-2, 673, 99], HX = 52, HS = 54, TILT = 19, HH = 14, SIDES = 10; const SECTION = [[.96, -HH], [1.12, -3], [1.08, HH], [.72, HH], [.68, -5]];
  const rp = (turn, out = 1, up = 0) => [CEN[0] + HX * out * Math.sin(turn), CEN[1] - HS * out * Math.cos(turn), CEN[2] + TILT * Math.cos(turn) - up];
  const loops = []; for (let i = 0; i < SIDES; i++) loops.push(SECTION.map(([o, u]) => rp(Math.PI * 2 * (i + .5) / SIDES, o, u)));
  for (let i = 0; i < SIDES; i++) hullB(`crown_ring ${i}`, loops[i].concat(loops[(i + 1) % SIDES]), 'gold');
  const block = (name, turn, wide, tall, colour, taper = .7) => { const c = []; for (const [share, up] of [[1, HH - 5], [taper, HH + tall]]) for (const sd of [-1, 1]) for (const out of [.76, 1.16]) c.push(rp(turn + sd * wide * share, 1 + (out - 1) * share, up)); hullB('crown_' + name, c, colour); };
  const point = (name, turn, wide, shoulder, tip) => { block(name + ' foot', turn, wide, shoulder, 'gold_light', .75); const top = []; for (const sd of [-1, 1]) for (const out of [.86, 1.1]) top.push(rp(turn + sd * wide * .75, out, HH + shoulder - 4)); hullB('crown_' + name + ' tip', top.concat([tip, [tip[0] + 14, tip[1] + 4, tip[2] + 9], [tip[0] + 3, tip[1] + 11, tip[2] + 3]]), 'gold_light'); };
  point('tall point', -1.05, .46, 30, [-70, 640, 32]); point('back point', 2.6, .42, 18, [14, 714, 34]);
  [['stud front', -.42, .2, 18], ['stud right', .55, .14, 9], ['stud side', 1.6, .13, 9], ['knob', -2.5, .16, 14]].forEach(([n, t, w, h]) => block(n, t, w, h, 'gold')); }
// ================= MANE / BACK (gorilla_mane.py) =================
const HUMP = [[688, 112, 196, 104], [724, 98, 206, 148], [768, 96, 214, 164], [815, 114, 226, 150], [856, 150, 244, 118], [892, 196, 262, 88], [918, 246, 280, 54]], ANGLES = [-104, -74, -40, 0, 40, 74, 104], DROOP = 24, LIFT_TIP = 27, HEM_LIFT = 31, SINK = 5;
const station = (s) => { s = Math.min(Math.max(s, HUMP[0][0]), HUMP[HUMP.length - 1][0]); for (let i = 0; i < HUMP.length - 1; i++) { const a = HUMP[i], b = HUMP[i + 1]; if (s <= b[0]) { const t = (s - a[0]) / (b[0] - a[0]); return [1, 2, 3].map(k => a[k] + (b[k] - a[k]) * t); } } return HUMP[HUMP.length - 1].slice(1); };
const onBack = (s, angle, lift) => { const [top, centre, half] = station(s); const past = Math.max(0, s - HUMP[HUMP.length - 1][0]); const t = angle * Math.PI / 180; return [(half + lift) * Math.sin(t), s, centre - (centre - top + lift) * Math.cos(t) + DROOP * Math.sin(t) ** 2 + past * .9]; };
const surfaceNormal = (s, dx) => { const [top, centre, half] = station(s); const turn = Math.asin(Math.max(-.97, Math.min(.97, dx / half))); const slope = (station(s + 12)[0] - top) / 12; const n = [Math.sin(turn) / half, slope * Math.cos(turn) / (centre - top), Math.cos(turn) / (centre - top)]; return nrm(n); };
const besideAngle = (s, r) => { let best = 30, bd = 1e9; for (let a = 30; a < 116; a += 2) { const d = Math.abs(onBack(s, a, 0)[2] - r); if (d < bd) { bd = d; best = a; } } return best; };
const beside = (s, r, lift) => { const p = onBack(s, besideAngle(s, r), lift); return [p[0], s, r]; };
const humpRing = ([s, top, centre, half]) => { const ring = ANGLES.map(a => { const t = a * Math.PI / 180; return [half * Math.sin(t), s, centre - (centre - top) * Math.cos(t) + DROOP * Math.sin(t) ** 2]; }); const low = centre + (centre - top) * .45; return ring.concat([[half * .5, s, low], [-half * .5, s, low]]); };
skinB('mane_back hump', HUMP.map(humpRing), 'fur_deep');
const TIERS = [[692, 'fur_light', [[-72, 756], [-55, 738], [-37, 802], [-16, 764], [-2, 816], [17, 760], [35, 794], [53, 742], [74, 770]]], [738, 'fur', [[-92, 796], [-68, 788], [-50, 864], [-27, 820], [-7, 878], [11, 832], [31, 870], [52, 806], [71, 842], [94, 788]]], [798, 'fur_light', [[-84, 846], [-60, 838], [-41, 910], [-19, 866], [4, 930], [24, 874], [43, 902], [61, 848], [83, 862]]], [850, 'fur', [[-62, 902], [-39, 892], [-17, 952], [3, 912], [22, 958], [41, 896], [64, 914]]]];
TIERS.forEach(([top, colour, hem], i) => skinB(`mane_layer ${i}`, hem.map(([angle, end]) => { const mid = (top + end) / 2; return [onBack(top, angle * .8, 1), onBack(mid, angle * .92, HEM_LIFT * .5), onBack(end, angle, HEM_LIFT), onBack(mid, angle * .92, -SINK), onBack(top, angle * .8, -SINK)]; }), colour));
const FAN = [[[60, 736, 122], [152, 778, 115], 48, 'M'], [[86, 730, 134], [192, 764, 147], 52, 'L'], [[114, 722, 154], [222, 742, 203], 56, 'M'], [[126, 716, 180], [219, 732, 246], 50, 'D'], [[-66, 738, 120], [-160, 774, 119], 46, 'L'], [[-90, 728, 136], [-196, 756, 158], 54, 'M'], [[-116, 720, 156], [-222, 740, 202], 58, 'L'], [[-128, 714, 182], [-223, 730, 247], 48, 'D']];
FAN.forEach(([r, t, w, tn], i) => lock(`mane_fan ${i}`, r, t, w, tn, [r[0] / 400, .75, .66]));
const FLANK = [[[786, 114], [890, 111], 44, 'L'], [[802, 152], [954, 178], 62, 'M'], [[684, 156], [822, 175], 62, 'L'], [[700, 190], [800, 226], 50, 'D'], [[850, 190], [956, 224], 52, 'M']];
const UNEVEN = [[5, 2, .9], [-7, -1, 1.1], [4, 4, .94], [-9, 3, 1.08], [6, -4, .9]];
FLANK.forEach(([[s0, r0], [s1, r1], width, tone], i) => { for (const [side, tag, [ds, dr, wider]] of [[1, 'L', [0, 0, 1]], [-1, 'R', UNEVEN[i]]]) { const ss = s0 + ds * .5, root = onBack(ss, besideAngle(ss, r0 + dr * .5), -4), tip = beside(s1 + ds, r1 + dr, LIFT_TIP - 6 + 5 * (i % 3)); const n = surfaceNormal((s0 + s1) / 2, side * (root[0] + tip[0]) / 2); lock(`mane_flank ${tag} ${i}`, [side * root[0], root[1], root[2]], [side * tip[0], tip[1], tip[2]], width * wider * 1.08, tone, n); } });
const DRAPE = [[[56, 704, 114], [111, 704, 103], 34, 'M'], [[64, 696, 128], [163, 702, 118], 44, 'L'], [[72, 688, 142], [200, 704, 146], 48, 'M'], [[110, 690, 148], [203, 694, 168], 40, 'D'], [[96, 680, 152], [222, 698, 196], 52, 'L'], [[100, 698, 166], [221, 704, 246], 52, 'M'], [[82, 676, 164], [181, 672, 215], 48, 'M'], [[68, 670, 162], [130, 658, 213], 42, 'L'], [[62, 668, 158], [122, 664, 172], 30, 'D'], [[58, 672, 172], [81, 660, 201], 28, 'D'], [[-58, 704, 112], [-110, 706, 103], 32, 'M'], [[-66, 696, 126], [-167, 700, 119], 46, 'L'], [[-74, 688, 140], [-205, 702, 145], 46, 'M'], [[-108, 692, 150], [-207, 696, 167], 38, 'D'], [[-98, 680, 150], [-227, 700, 196], 54, 'L'], [[-102, 698, 168], [-226, 706, 245], 50, 'M'], [[-84, 674, 166], [-188, 670, 215], 50, 'M'], [[-70, 668, 160], [-134, 656, 210], 40, 'L'], [[-62, 666, 154], [-106, 662, 166], 28, 'D'], [[-56, 690, 166], [-82, 658, 200], 30, 'D']];
DRAPE.forEach(([r, t, w, tn], i) => lock(`mane_drape ${i}`, r, t, w, tn, [r[0] / 500, -.85, .52]));
hullB('mane_pad', [[48, 686, 112], [118, 702, 118], [172, 712, 150], [184, 714, 192], [140, 690, 206], [70, 682, 204], [50, 686, 150], [56, 716, 108], [130, 730, 130], [160, 736, 190], [90, 720, 210]], 'fur_dark', true);
const BIB = [['bib upper', [632, 244, .25], [30, 250], [[0, 244], [23, 228], [38, 217], [48, 222], [61, 201], [80, 222], [94, 244], [74, 237], [80, 268], [62, 262], [36, 275], [27, 268], [0, 298]]], ['bib lower', [658, 280, .9], [18, 288], [[0, 266], [34, 250], [66, 255], [52, 292], [34, 296], [0, 344]]]];
BIB.forEach(([name, [start, row, lean], [hx, hr], outline]) => { const col = (dx, r) => start + (r - row) * lean + dx * .4; slab('mane_' + name, outline.map(([dx, r]) => [dx, col(dx, r), r]), [hx, col(hx, hr) - 1, hr], 22, 'skin'); });
// ================= build =================
const errs = []; const ev = async (n, e) => { try { await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g, '_')} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 110)); } };
for (const [n, e] of parts) await ev(n, e);
{ const full = skullR.concat(skullR.filter(p => p[0]).map(p => [-p[0], p[1], p[2]])).map(p => W(...p)); await ev('head_skull', `${H(full)} | color(${hex(COL.fur).map(f).join(',')}) | flat()`);
  for (const s of [1, -1]) { try { await forma.eval(`head_skull = head_skull | cut(${H(SOCKET.map(p => W(s * p[0], p[1], p[2])))})`); } catch (x) { errs.push('skull socket ' + s); } } }
return { parts: parts.length + 1, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
// then (after build_body.js): await forma.export('<path>.png', { size: 1000, views: ['front','side','3q','back'] });
