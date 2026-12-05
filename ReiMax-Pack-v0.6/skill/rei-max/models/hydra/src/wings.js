// ---- WINGS: arm bones, wrist, thumb claw, four two-or-three-part fingers, four membrane panels a side, each in three flat tones (hydra_wings.py) ----
// x and h come from the front picture, d from the side pictures. Right side typed, left mirrors it.
const SHOULDER = [102, 212, 322], ELBOW = [252, 112, 525], WRIST = [300, 128, 612];
const FINGERS = [[[442, -60, 598], [558, -222, 522], [655, -392, 336]], [[498, -165, 478], [610, -285, 332]], [[405, -80, 436], [462, -125, 290]], [[298, 20, 412], [268, -5, 284]]];
const SCALLOPS = [[[578, -318, 392], [585, -300, 365]], [[505, -195, 375], [490, -160, 345]], [[378, -82, 345], [338, -52, 320]], [[190, 30, 308]]];
const BODY_EDGE = [[66, 70, 280], [78, 160, 318]];
const SKIN = 5, TONES = ['membrane_deep', 'membrane', 'membrane_light'];
const sd = (p, s) => [s * p[0], p[1], p[2]];
const btw = (a, b, t) => lerp(a, b, t);
const ringsOf = (fg) => fg.length > 2 ? fg.slice(0, 2) : [fg[0], btw(fg[0], fg[1], .45)];
for (const [s, tag] of [[1, 'R'], [-1, 'L']]) { const pre = `wing_${tag}`;
  const bone = (name, path) => tubeP(name, path.map(([p, r]) => [sd(p, s), r]), 'bone', 4);
  bone(`${pre} upper arm`, [[SHOULDER, 36], [btw(SHOULDER, ELBOW, .55), 31], [ELBOW, 22]]);
  bone(`${pre} forearm`, [[btw(ELBOW, SHOULDER, .08), 25], [WRIST, 19]]);
  { const [x, d, h] = WRIST; hullP(`${pre} wrist`, [[x + 26, d, h], [x - 26, d, h], [x, d + 24, h], [x, d - 24, h], [x, d, h + 27], [x, d, h - 25]].map(p => sd(p, s)), 'bone');
    tubeP(`${pre} thumb claw`, [[sd([x - 8, d + 8, h + 14], s), 17], [sd([x - 32, d + 44, h + 46], s), 11], [sd([x - 52, d + 76, h + 28], s), 1]], 'claw', 4); }
  FINGERS.forEach((joints, n) => { const path = [WRIST].concat(joints); for (let k = 0; k < path.length - 1; k++) { const a = path[k], b = path[k + 1]; const thick = [16, 12, 8][k]; const start = k === 0 ? a : btw(a, path[k - 1], .05); const end = k === path.length - 2 ? 2 : [12, 8][k];
    bone(`${pre} finger ${n + 1} ${'abc'[k]}`, [[start, thick], [b, end]]); } });
  // membranes: rows run from the wrist outward; each band between two rows is its own flat-toned slab
  const panels = [];
  for (let n = 0; n < 3; n++) { const A = ringsOf(FINGERS[n]), B = ringsOf(FINGERS[n + 1]); panels.push([[WRIST]].concat(A.map((a, i) => [a, btw(a, B[i], .5), B[i]]), [[FINGERS[n][FINGERS[n].length - 1]].concat(SCALLOPS[n], [FINGERS[n + 1][FINGERS[n + 1].length - 1]])])); }
  { const [mid, tip] = FINGERS[3], outer = btw(mid, tip, .45), arm = btw(ELBOW, SHOULDER, .55);
    panels.push([[WRIST], [mid, btw(mid, ELBOW, .5), ELBOW], [outer, btw(outer, arm, .5), arm], [tip].concat(SCALLOPS[3], BODY_EDGE, [SHOULDER])]); }
  panels.forEach((rows, n) => { const R = rows.map(r => r.map(p => sd(p, s))), nv = sheetNormal(R);
    for (let b = 0; b < 3; b++) slab(`${pre} membrane ${n + 1} band ${b + 1}`, R[b].concat(R[b + 1].slice().reverse()), nv, SKIN, TONES[b]); });
}
