// Blizzard Owl-Griffin BODY FUR: shingle rows of thin white fur locks over the haunches, flanks, belly sides, front and hind legs. RUN ORDER 6 of 6 (adds to the scene; run after build_01 to build_05).
// Why it exists: the Blender build left haunch, flank and leg cores as bare smooth balls (owner rule: no bare core under fur). The source covers these with 3 haunch tufts and a belly fringe only;
// this script is NEW (not in the Blender scripts): rows are placed by ray hits on the body rings (same body data pasted below), tips down and back, alternating white / shade white.
// ---- shared helpers (pasted at the top of every build_0N_*.js by assemble.sh; edit src/helpers.js, then re-run assemble.sh) ----
// Frame: Forma world, Z up, creature faces -Y. A point is (x, d, h) in the Blender project's units (1 unit = 1 sheet pixel of the body views):
//   x sideways (+ = the creature's LEFT, as in the Blender build), d forward (toward the beak) from the hip, h above ground. World = (x*U, -d*U, h*U), U = 0.01.
const f = (n) => Number(n).toFixed(4);
const hexc = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
// measured palette (OWL_HANDOFF.md): whites, grey, ice/mid/pale/dusky blues, dark slate; iris from the head close-up
const COL = { white_lit: 'f4f5fa', white: 'eeeff5', white_mid: 'e8e9f0', white_shade: 'dde0e9', grey: 'a5a9b8', ice: 'b3dff5', blue: '7bb3dc', pale_blue: 'acc5df', dusky: '718ead', slate: '4a627e', iris: '22b3ef' };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len = (a) => Math.hypot(a[0], a[1], a[2]), nrm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const TAU = Math.PI * 2, rad = (d) => d * Math.PI / 180;
const U = 0.01, W = (p) => [p[0] * U, -p[1] * U, p[2] * U];
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`;
const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const parts = [], TRI = [];
const paint = (expr, colour) => `${expr} | color(${hexc(COL[colour]).map(f).join(',')}) | flat()`;
const addP = (name, expr, colour) => parts.push([name, paint(expr, colour)]);
const hullP = (name, pts, colour) => addP(name, H(pts.map(W)), colour);
const sg = (n) => (n < 0 ? 'm' : 'p') + Math.abs(n);               // signed number for part names (no + or -)
// closed solid through rings of equal point count; tree=name registers its surface for ray hits (covering roots)
const addTree = (name, rings) => { for (let i = 0; i + 1 < rings.length; i++) { const A = rings[i], B = rings[i + 1], n = A.length;
  for (let j = 0; j < n; j++) { const a = A[j], b = A[(j + 1) % n], c = B[(j + 1) % n], d = B[j]; TRI.push([name, a, b, c], [name, a, c, d]); } }
  for (const R of [rings[0], rings[rings.length - 1]]) { const n = R.length, m = R.reduce((a, p) => add3(a, p), [0, 0, 0]).map(v => v / n); for (let j = 0; j < n; j++) TRI.push([name, m, R[j], R[(j + 1) % n]]); } };   // end caps: fans, so rays do not slip through the open ends
const skinP = (name, rings, colour, tree = true) => { addP(name, `skin([${rings.map(r => '[' + r.map(p => P3(W(p))).join(',') + ']').join(',')}])`, colour); if (tree) addTree(name, rings); };
// nearest hit of a ray on registered solids whose name passes ok(); returns {p, n} (normal turned toward the ray origin) or null
const hit = (o, dir, ok = () => true) => { dir = nrm(dir); let best = null;
  for (const [nm, a, b, c] of TRI) { if (!ok(nm)) continue; const e1 = sub(b, a), e2 = sub(c, a), pv = cross(dir, e2), det = dot(e1, pv); if (Math.abs(det) < 1e-9) continue;
    const tv = sub(o, a), u = dot(tv, pv) / det; if (u < 0 || u > 1) continue; const qv = cross(tv, e1), v = dot(dir, qv) / det; if (v < 0 || u + v > 1) continue; const t = dot(e2, qv) / det;
    if (t > 1e-6 && (!best || t < best.t)) { let n = nrm(cross(e1, e2)); if (dot(n, dir) > 0) n = mul(n, -1); best = { t, p: add3(o, mul(dir, t)), n }; } }
  return best; };
// level ring of `sides` corners round centre (x, d, h)
const ring = (c, hx, hd, sides = 8, turn = 0) => Array.from({ length: sides }, (_, i) => { const a = turn + TAU * (i + .5) / sides; return [c[0] + hx * Math.cos(a), c[1] + hd * Math.sin(a), c[2]]; });
// body section at station d: profile = [(share of floor->roof height, share of half-width)] bottom to top, +x side then the -x side back down
const section = (d, profile, floor, roof, half, cx = 0) => profile.map(([s, w]) => [cx + half * w, d, floor + (roof - floor) * s]).concat(profile.slice().reverse().map(([s, w]) => [cx - half * w, d, floor + (roof - floor) * s]));
// faceted tapered tube: path = [[(x,d,h), radius], ...]
const tubeRings = (path, sides) => { const pts = path.map(p => p[0]); return path.map(([p, r], i) => { const ax = nrm(sub(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)])); let s = cross(ax, [0, 0, 1]); if (len(s) < .3) s = cross(ax, [1, 0, 0]); s = nrm(s); const n = nrm(cross(ax, s));
  return Array.from({ length: sides }, (_, k) => { const a = TAU * (k + .5) / sides; return add3(p, mul(add3(mul(s, Math.cos(a)), mul(n, Math.sin(a))), r)); }); }); };
// a leg segment lofted on its own bone: rings square to the bone, swell/pinch given per ring share, alternate rings turned half a facet
const segmentRings = (start, end, hx, hd, sides = 10, shares = [-.08, .22, .5, .78, 1.06]) => { const axis = nrm(sub(end, start)), hint = [0, 1, 0]; let face = sub(hint, mul(axis, dot(hint, axis)));
  face = len(face) < 1e-6 ? sub([0, 0, 1], mul(axis, axis[2])) : face; face = nrm(face); let across = nrm(cross(axis, face)); if (across[0] < 0) across = mul(across, -1);
  return shares.map((sh, i) => { const c = add3(start, mul(sub(end, start), sh)), tw = .5 * (i % 2); return Array.from({ length: sides }, (_, k) => { const a = TAU * (k + .5 + tw) / sides; return add3(c, add3(mul(across, hx[i] * Math.cos(a)), mul(face, hd[i] * Math.sin(a)))); }); }); };
// feather blade / fur lock: pointed diamond lens with a raised ridge on its top face and a keel (6 points)
const blade = (name, root, tip, width, normal, colour, o = {}) => { const { thick = .1, widest = .42, lift = 0, sink = 0 } = o; const n = nrm(normal); const a = sub(root, mul(n, sink)), b = add3(tip, mul(n, lift)), axis = sub(b, a);
  let side = nrm(cross(axis, n)); let up = nrm(cross(side, axis)); if (dot(up, n) < 0) up = mul(up, -1); const c = add3(a, mul(axis, widest)), depth = width * thick;
  hullP(name, [a, b, add3(c, mul(side, width / 2)), sub(c, mul(side, width / 2)), add3(add3(a, mul(axis, widest + .06)), mul(up, depth)), sub(add3(a, mul(axis, widest - .04)), mul(up, depth * .55))], colour); };
// fluffy lobe (ruff, bib): broad pointed plate with a real hem thickness, low ridge, root sunk into the body (8 points)
const lobe = (name, root, tip, width, normal, colour, o = {}) => { const { thick = .16, sink = 6, ridge = .06 } = o; const n = nrm(normal), a = root, axis = sub(tip, a), length = len(axis);
  const side = nrm(cross(axis, n)); let up = nrm(cross(side, axis)); if (dot(up, n) < 0) up = mul(up, -1); const hem = length * thick, rs = sub(a, mul(up, sink)), sh = add3(a, mul(axis, .5));
  hullP(name, [add3(rs, mul(side, width * .32)), sub(rs, mul(side, width * .32)), add3(add3(sh, mul(side, width / 2)), mul(up, hem * .5)), add3(sub(sh, mul(side, width / 2)), mul(up, hem * .5)),
    sub(add3(sh, mul(side, width * .42)), mul(up, hem * .5)), sub(sub(sh, mul(side, width * .42)), mul(up, hem * .5)), tip, add3(add3(a, mul(axis, .42)), mul(up, hem * (.5 + ridge * 10)))], colour); };
// tile = thin shingle blade rooted on a surface hit (root, surface normal): tip runs down the surface (direction `down`), width across
const tangentDown = (n, down = [0, 0, -1]) => { const nn = nrm(n), t = sub(down, mul(nn, dot(down, nn))); return len(t) > 1e-4 ? nrm(t) : [0, -1, 0]; };
const tile = (name, root, normal, length, width, colour, down = [0, 0, -1], thick = .08) => { const n = nrm(normal), tip = add3(root, mul(tangentDown(n, down), length)); blade(name, root, tip, width, n, colour, { thick, widest: .45, lift: 1.5, sink: 2.5 }); };
// run the collected parts: report duplicates, errors, triangle total
const runParts = async () => { const errs = [], seen = new Set(), vn = (n) => n.replace(/[^A-Za-z0-9_]/g, '_');
  for (const [n, e] of parts) { if (seen.has(vn(n))) errs.push('DUPLICATE NAME ' + n); seen.add(vn(n)); try { await forma.eval(`${vn(n)} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 110)); } }
  return { added: parts.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] }; };
// ---- body ring data shared by build_01 (builds the solids) and build_03 (only needs their surfaces for covering roots) ----
// Source: Creatures/Blizzard Owl-Griffin/dragon_method/model/owl_body.py + owl_legs.py (numbers read off the traced sheet, 1 unit = 1 sheet pixel).
const BREAST_SHAPE = [[0, .35], [.1, .66], [.3, .92], [.5, .98], [.7, 1.0], [.88, .95], [1.0, .55]];
const BREAST_ROWS = [[140, 165, 298, 68], [170, 158, 312, 78], [205, 154, 316, 84], [240, 157, 316, 84], [270, 176, 313, 79], [298, 200, 307, 66], [322, 234, 298, 40]];
const WAIST_SHAPE = [[0, .42], [.15, .8], [.35, .97], [.55, 1.0], [.75, .94], [.9, .75], [1.0, .4]];
const WAIST_ROWS = [[40, 152, 278, 64], [70, 160, 272, 60], [100, 168, 270, 57], [130, 164, 276, 60], [160, 158, 292, 70]];
const PELVIS_SHAPE = [[0, .5], [.2, .85], [.45, 1.0], [.7, .95], [.88, .75], [1.0, .35]];
const PELVIS_ROWS = [[-58, 186, 238, 30], [-40, 160, 262, 48], [-12, 148, 280, 56], [18, 146, 282, 58], [48, 150, 277, 62]];
const CROUP = [[[0, -10, 240], 50, 48], [[0, -8, 266], 46, 44], [[0, -5, 284], 32, 32], [[0, -3, 291], 12, 12]];
const SHOULDER = [[[72, 200, 205], 18, 30], [[76, 196, 232], 26, 46], [[75, 192, 265], 27, 52], [[68, 186, 298], 24, 46], [[55, 180, 322], 16, 30], [[45, 178, 334], 7, 14]];
const HAUNCH = [[[54, 18, 118], 26, 40], [[56, 14, 138], 40, 62], [[58, 10, 168], 46, 74], [[58, 8, 205], 47, 76], [[56, 4, 240], 43, 66], [[57, 0, 262], 35, 46], [[60, -4, 277], 14, 22]];
const NECK = [[[0, 200, 285], 70, 72], [[0, 210, 325], 64, 66], [[0, 220, 365], 61, 62], [[0, 230, 405], 58, 60], [[0, 240, 440], 52, 52], [[0, 252, 470], 44, 36]];
const THROAT = [[-44, 300, 366], [44, 300, 366], [-58, 282, 328], [58, 282, 328], [0, 326, 352], [0, 322, 316], [-34, 306, 298], [34, 306, 298], [0, 290, 290], [0, 268, 360], [-50, 258, 322], [50, 258, 322], [0, 258, 296]];
const TAIL = [[[0, -18, 268], 20], [[0, -40, 240], 19], [[0, -58, 206], 16], [[0, -76, 178], 14], [[0, -96, 156], 13]];
// legs: [start, end, half_x per ring, half_d per ring] for the +x (left) side; rings at shares -.08 .22 .5 .78 1.06
const FRONT = { upper: [[55, 228, 258], [56, 195, 132], [34, 40, 43, 43, 39], [44, 57, 58, 52, 42]], forearm: [[56, 200, 132], [60, 235, 60], [40, 42, 40, 37, 34], [46, 55, 57, 50, 40]] };
const HIND = { gaskin: [[56, 80, 162], [59, -36, 92], [36, 41, 42, 41, 40], [22, 28, 28, 25, 23]], metatarsus: [[61, -30, 100], [63, -10, 40], [40, 45, 47, 47, 44], [30, 40, 43, 43, 36]] };
const SIDES = [[1, 'L'], [-1, 'R']];
const mirX = (p, s) => [s * p[0], p[1], p[2]];
// emit(name, rings, colour): the caller either builds the solid (build_01) or only registers its surface (build_03)
const bodyRings = (emit) => {
  const sec = (rows, shape) => rows.map(([d, fl, ro, h]) => section(d, shape, fl, ro, h));
  emit('torso_breast', sec(BREAST_ROWS, BREAST_SHAPE), 'white');
  emit('torso_waist', sec(WAIST_ROWS, WAIST_SHAPE), 'white');
  emit('torso_pelvis', sec(PELVIS_ROWS, PELVIS_SHAPE), 'white');
  emit('torso_croup', CROUP.map(([c, hx, hd]) => ring(c, hx, hd, 8)), 'white_lit');
  for (const [s, t] of SIDES) {
    emit(`torso_shoulder_${t}`, SHOULDER.map(([c, hx, hd]) => ring(mirX(c, s), hx, hd, 8)), 'white');
    emit(`torso_haunch_${t}`, HAUNCH.map(([c, hx, hd]) => ring(mirX(c, s), hx, hd, 8)), 'white');
  }
  emit('neck_core', NECK.map(([c, hx, hd]) => ring(c, hx, hd, 10)), 'white_mid');
  emit('torso_tailstem', tubeRings(TAIL, 8), 'white');
  for (const [s, t] of SIDES) {
    for (const [nm, spec] of [['upper_arm', FRONT.upper], ['forearm', FRONT.forearm]]) emit(`leg_front_${t}_${nm}`, segmentRings(mirX(spec[0], s), mirX(spec[1], s), spec[2], spec[3], 8), 'white_mid');
    for (const [nm, spec] of [['gaskin', HIND.gaskin], ['metatarsus', HIND.metatarsus]]) emit(`leg_hind_${t}_${nm}`, segmentRings(mirX(spec[0], s), mirX(spec[1], s), spec[2], spec[3], 8), 'white_mid');
  }
};
bodyRings((name, rings) => addTree(name, rings));            // surface only
const rowOf = (n, side, tag, rows, okFn, length, width, back = .45, lift = 0) => rows.forEach(([h, ds], i) => ds.forEach((d, k) => {
  const r = hit([side * 400, d, h], [-side, 0, 0], okFn); if (!r) return;
  tile(`feather_${n}_${tag}_${i + 1}_${k + 1}`, r.p, r.n, length, width, (i + k) % 2 ? 'white_shade' : 'white_mid', [0, -back, -1]); }));
for (const [s, t] of SIDES) {
  // haunch ball: six rows, last row on the thigh's lower swell
  rowOf('haunch', s, t, [[266, [-30, 0, 30, 54]], [240, [-42, -14, 14, 42, 66]], [214, [-48, -20, 8, 36, 64]], [188, [-42, -12, 18, 46]], [162, [-32, -2, 28, 56]], [136, [-14, 16, 44]]], (n) => n === `torso_haunch_${t}`, 38, 36, .5);
  // haunch back: three rows facing the rear (rays from behind), tips down, so the rump reads furred in the back view
  [[250, [40, 66, 92]], [214, [44, 72, 98]], [178, [48, 76, 102]]].forEach(([h, xs], i) => xs.forEach((x, k) => { const r = hit([s * x, -500, h], [0, 1, 0], (n) => n === `torso_haunch_${t}`); if (!r) return;
    tile(`feather_haunchback_${t}_${i + 1}_${k + 1}`, r.p, r.n, 36, 34, (i + k) % 2 ? 'white_shade' : 'white_mid', [0, 0, -1]); }));
  // flank: waist and breast sides, three rows
  rowOf('flank', s, t, [[282, [30, 70, 110, 150]], [250, [20, 60, 100, 140]], [220, [34, 78, 120]]], (n) => n === 'torso_waist' || n === 'torso_breast' || n === 'torso_pelvis', 40, 38, .5);
  // front leg: upper arm and forearm; hind leg: gaskin and metatarsus
  rowOf('foreleg', s, t, [[210, [222]], [180, [214]], [150, [204]], [118, [214]], [88, [226]]], (n) => n.startsWith(`leg_front_${t}`), 32, 40, .1);
  rowOf('hindleg', s, t, [[140, [60, 20]], [112, [-4, 30]], [82, [-24]], [58, [-6]]], (n) => n.startsWith(`leg_hind_${t}`), 30, 36, .1);
}
return await runParts();
