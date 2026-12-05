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
