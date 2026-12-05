// Gorilla King BODY + LEGS + FEET + ARMS + GOLD BANDS + FISTS, ported from the approved Blender build to Forma (2026-12-03).
// Source: scratch-workspaces/.../scratch-2026-11-27-e2d160/gorilla/ gorilla_body.py, gorilla_arms.py (sheet pixels dx, s, r).
// Run AFTER build.js, in a SEPARATE forma_code call (no reset: it appends to the scene build.js made).
// Frame: Forma world, Z up, creature faces -Y: x = dx*0.02, y = (s-760)*0.02, z = (445-r)*0.02.
const f = (n) => Number(n).toFixed(4);
const hex = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const COL = { fur: '2b2933', fur_light: '3a3844', fur_dark: '201e27', fur_deep: '141319', skin: 'd9c4b4', skin_light: 'e9d8c9', skin_dark: 'b79f91', pad: '4a4042', gold: 'f0b918', gold_light: 'ffd23f', gold_dark: 'c89208' };
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`; const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const UNIT = 0.02, GROUND = 445, MIDDLE = 760; const W = (dx, s, r) => [dx * UNIT, (s - MIDDLE) * UNIT, (GROUND - r) * UNIT];
const mirrorX = (p) => [-p[0], p[1], p[2]];
const parts = []; const add = (name, expr, colour) => parts.push([name, `${expr} | color(${hex(COL[colour]).map(f).join(',')}) | flat()`]);
const hullB = (name, pts, colour, both = false) => { const w = pts.map(p => W(...p)); add(name + (both ? ' R' : ''), H(w), colour); if (both) add(name + ' L', H(w.map(mirrorX)), colour); };
const mass = (name, right, colour) => hullB(name, right.concat(right.filter(p => p[0]).map(p => [-p[0], p[1], p[2]])), colour);
const skinE = (rings) => `skin([${rings.map(rg => '[' + rg.map(P3).join(',') + ']').join(',')}])`;
const skinB = (name, rings, colour, both = false) => { const w = rings.map(rg => rg.map(p => W(...p))); add(name + (both ? ' R' : ''), skinE(w), colour); if (both) add(name + ' L', skinE(w.map(rg => rg.map(mirrorX))), colour); };
// ---- TRUNK, NECK, SHOULDER, CHEST SLAB, BELLY ----
const SHOULDER = .27;
const TRUNK = { chest: [[664, 212, 262, 42], [706, 182, 300, 92], [730, 165, 322, 108], [782, 175, 316, 96], [808, 200, 305, 74]], waist: [[772, 225, 322, 64], [822, 228, 312, 54], [864, 248, 332, 56]], hips: [[834, 258, 336, 54], [872, 252, 356, 74], [906, 268, 352, 62], [928, 296, 322, 14]] };
const trunkRing = ([s, top, bottom, half]) => { const t = bottom - top; return [[-half * .55, s, top], [half * .55, s, top], [half, s, top + t * .3], [half, s, bottom - t * .34], [half * .5, s, bottom], [-half * .5, s, bottom], [-half, s, bottom - t * .34], [-half, s, top + t * .3]]; };
for (const [n, rs] of Object.entries(TRUNK)) skinB('body_' + n, rs.map(trunkRing), 'fur');
mass('body_neck', [[48, 668, 150], [58, 700, 130], [66, 748, 150], [56, 760, 235], [42, 668, 240], [30, 648, 215], [40, 722, 128]], 'fur_dark');
hullB('body_shoulder', [[70, 694, 208], [136, 710, 192], [178, 726, 224], [168, 696, 268], [106, 668, 246], [80, 780, 178], [150, 772, 205], [160, 770, 262], [76, 772, 285], [110, 730, 172]], 'fur', true);
hullB('body_chest slab', [[8, 662, 232], [52, 684, 215], [84, 698, 235], [72, 700, 285], [14, 706, 300], [14, 720, 220], [70, 720, 230], [50, 720, 300]], 'fur_dark', true);
mass('body_belly patch', [[0, 736, 336], [46, 762, 308], [68, 784, 296], [0, 822, 328], [44, 802, 294], [0, 750, 310]], 'skin_dark');
// ---- LEGS + FEET ----
const limbRing = ([row, front, back, inner, outer]) => { const mid = (inner + outer) / 2, b = (back - front) * SHOULDER; return [[mid, front, row], [outer, front + b, row], [outer, back - b, row], [mid, back, row], [inner, back - b, row], [inner, front + b, row]]; };
const LEG = [[292, 838, 912, 24, 84], [324, 810, 936, 22, 100], [360, 790, 896, 26, 108], [386, 842, 890, 38, 86], [410, 872, 920, 34, 90], [430, 854, 914, 32, 94], [443, 844, 904, 30, 94]];
skinB('leg_hind', LEG.map(limbRing), 'fur', true);
hullB('foot_heel', [[34, 842, 445], [92, 842, 445], [36, 906, 445], [90, 906, 445], [36, 846, 418], [90, 846, 418], [40, 898, 424], [86, 898, 424]], 'fur_dark', true);
[[26, 50, 806, 415], [52, 80, 796, 409], [82, 104, 806, 414]].forEach(([inner, outer, front, top], i) => { const mid = (inner + outer) / 2; hullB(`foot_toe ${i}`, [[inner + 3, front + 6, 445], [outer - 3, front + 6, 445], [inner, front + 1, 437], [outer, front + 1, 437], [inner + 2, front, 427], [outer - 2, front, 427], [mid - 6, front + 9, top], [mid + 6, front + 9, top], [inner + 2, front + 22, top + 2], [outer - 2, front + 22, top + 2], [inner + 1, front + 50, 445], [outer - 1, front + 50, 445], [inner + 2, front + 48, 428], [outer - 2, front + 48, 428]], 'skin', true); });
// ---- ARMS (front legs): thick shoulder, pinched elbow, wide forearm ----
const ARM = [[200, 712, 786, 92, 140], [230, 704, 812, 92, 190], [264, 688, 806, 100, 224], [294, 668, 772, 118, 212], [322, 636, 740, 106, 222], [352, 616, 728, 106, 222], [388, 622, 712, 112, 214]];
const armRing = ([row, front, back, inner, outer]) => { const wide = (outer - inner) * .3, deep = (back - front) * .28; return [[inner + wide, front, row], [outer - wide, front, row], [outer, front + deep, row], [outer, back - deep, row], [outer - wide, back, row], [inner + wide, back, row], [inner, back - deep, row], [inner, front + deep, row]]; };
skinB('arm', ARM.map(armRing), 'fur', true);
// ---- GOLD BANDS (slanted 8-sided, two stacked) ----
{ const BC = [167, 682], BFS = 614, BSL = .25; const bandRing = (top, drop, hx, hs) => [[-.5, -1], [.5, -1], [1, -.5], [1, .5], [.5, 1], [-.5, 1], [-1, .5], [-1, -.5]].map(([x, s]) => { const col = BC[1] + s * hs; return [BC[0] + x * hx, col, top + (col - BFS) * BSL + drop]; });
  [[305, 24, 68, 70, 'gold_light'], [332, 25, 67, 69, 'gold']].forEach(([top, tall, hx, hs, c], i) => skinB(`band ${i}`, [bandRing(top, 0, hx - 5, hs - 5), bandRing(top, 5, hx, hs), bandRing(top, tall - 5, hx, hs), bandRing(top, tall, hx - 5, hs - 5)], c, true)); }
// ---- FISTS ----
hullB('fist', [[108, 626, 366], [220, 626, 366], [112, 610, 386], [216, 610, 386], [100, 608, 412], [226, 608, 412], [110, 722, 368], [218, 722, 368], [102, 716, 420], [224, 716, 420], [112, 632, 430], [216, 632, 430]], 'fur', true);
[[121, 152, 0], [155, 187, -4], [190, 220, 2]].forEach(([inner, outer, shift], i) => { const mid = (inner + outer) / 2, fr = 590 + shift;
  hullB(`knuckle ${i}`, [[inner, fr + 14, 390], [outer, fr + 14, 390], [inner + 3, fr + 4, 402], [outer - 3, fr + 4, 402], [inner, fr + 8, 420], [outer, fr + 8, 420], [inner, fr + 52, 388], [outer, fr + 52, 388], [inner, fr + 52, 424], [outer, fr + 52, 424]], 'fur_dark', true);
  hullB(`finger tip ${i}`, [[mid - 5, fr + 9, 408], [mid + 5, fr + 9, 408], [inner + 3, fr + 1, 415], [outer - 3, fr + 1, 415], [inner + 1, fr - 5, 427], [outer - 1, fr - 5, 427], [inner, fr - 1, 437], [outer, fr - 1, 437], [inner + 5, fr + 5, 445], [outer - 5, fr + 5, 445], [inner + 2, fr + 30, 410], [outer - 2, fr + 30, 410], [inner + 2, fr + 38, 445], [outer - 2, fr + 38, 445]], 'skin', true); });
hullB('thumb', [[88, 658, 394], [116, 648, 394], [90, 704, 394], [114, 704, 400], [90, 664, 424], [118, 664, 424], [96, 700, 426]], 'fur_dark', true);
hullB('thumb tip', [[90, 662, 420], [116, 656, 420], [86, 690, 424], [114, 692, 424], [94, 668, 445], [114, 666, 445], [92, 698, 442], [112, 698, 442]], 'skin', true);
hullB('palm pad', [[128, 646, 428], [206, 646, 428], [126, 660, 444], [208, 660, 444], [132, 706, 443], [204, 706, 443], [126, 718, 422], [206, 718, 422]], 'pad', true);
// ---- build ----
const errs = []; for (const [n, e] of parts) { try { await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g, '_')} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 110)); } }
return { added: parts.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
// then: await forma.export('<path>.png', { size: 1000, views: ['front','side','3q','back'] });  close-up: parts:['head_*'] / ['crown_*']
