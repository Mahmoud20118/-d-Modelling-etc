// Blizzard Owl-Griffin COVERING: chest bib lobes, neck ruff, back mantle shingles, scapulars, belly + haunch fur. RUN ORDER 3 of 5 (run after build_01 and build_02).
// Source: dragon_method/model/owl_cover.py. Lobes/blades are rooted on the body by a ray hit against the rings of build_01 (the same body data is pasted below, only to rebuild that surface; no body solid is added here).
// Thick only where the sheet bulges: bib and ruff are fluffy lobes (hem 0.15-0.17 x length), mantle thin shingles, belly/haunch a few thin locks.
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
bodyRings((name, rings) => addTree(name, rings));            // surface only, nothing added to the scene
const isBody = (n) => n.startsWith('torso_') || n.startsWith('neck_core') || n.startsWith('leg_front');
const castOut = (centre, dir, ok, reach = 320) => { const d = nrm(dir); return hit(add3(centre, mul(d, reach)), mul(d, -1), ok); };
// chest bib: V rows of big blue lobes. [root h at front, root h at sides, length, width, colour, angles]
const rg = (a, b, s) => { const o = []; for (let v = a; v <= b; v += s) o.push(v); return o; };
const BIB = [[290, 306, 62, 44, 'pale_blue', rg(-120, 120, 30)], [252, 276, 66, 46, 'ice', rg(-105, 105, 30)], [214, 242, 66, 46, 'pale_blue', rg(-120, 120, 30)], [178, 208, 56, 44, 'ice', rg(-105, 105, 30)]];
BIB.forEach(([hc, hs, length, width, colour, angles], row) => { for (const ang of angles) { const q = rad(ang), h = hc + (hs - hc) * (1 - Math.cos(q)), out = [Math.sin(q), Math.cos(q), 0];
  const r = castOut([0, 205, h], out, isBody); if (!r) continue; const n = nrm(r.n), tip = add3(add3(r.p, mul(tangentDown(n), length * .94)), mul(n, length * .18));
  lobe(`feather_bib_${row + 1}_${sg(ang)}`, r.p, tip, width * 1.18, n, colour, { thick: .17, sink: 6, ridge: .05 }); } });
// neck ruff: white lobed collar. [root h, length, width, lift, skip |angle| below, step]
const NECK_AXIS = [[285, 200], [325, 212], [365, 223], [405, 236], [440, 248], [468, 256]];
const axisD = (h) => { if (h <= NECK_AXIS[0][0]) return NECK_AXIS[0][1]; for (let i = 0; i + 1 < NECK_AXIS.length; i++) { const [h0, d0] = NECK_AXIS[i], [h1, d1] = NECK_AXIS[i + 1]; if (h >= h0 && h <= h1) return d0 + (d1 - d0) * (h - h0) / (h1 - h0); } return NECK_AXIS[NECK_AXIS.length - 1][1]; };
[[306, 56, 52, .5, -1, 30], [338, 62, 46, .5, -1, 30], [382, 62, 46, .42, 55, 30], [426, 60, 54, .36, 80, 36]].forEach(([h, length, width, lift, skip, step], i) => { const row = i + 1;
  for (let ang = -180; ang < 180; ang += step) { if (Math.abs(ang) < skip || Math.abs(ang) >= 150) continue; const q = rad(ang);
    const r = castOut([0, axisD(h), h], [Math.sin(q), Math.cos(q), 0], (n) => n === 'neck_core'); if (!r) continue; const n = nrm(r.n), tip = add3(add3(r.p, mul(tangentDown(n, [0, -.35, -1]), length * .9)), mul(n, length * lift));
    lobe(`feather_ruff${row}_${sg(ang)}`, r.p, tip, width * 1.15, n, row === 1 ? 'white_shade' : row === 2 ? 'white_lit' : row % 2 ? 'white' : 'white_mid', { thick: .15, sink: 7, ridge: .03 }); } });
[-22, 0, 22].forEach((x, i) => blade(`feather_nape_crest_${i + 1}`, [x, 250, 466], [x * 1.3, 196, 494], 30, [x * .02, -.3, 1], 'white_lit', { thick: .14, sink: 6 }));
// back mantle: thin shingle rows seen from behind [h, tiles, half-span, colour]; then one top-down row
[[450, 5, 46, 'white_mid'], [414, 5, 56, 'white_mid'], [378, 6, 60, 'white'], [342, 6, 60, 'white'], [306, 5, 54, 'pale_blue'], [276, 4, 46, 'ice'], [256, 2, 24, 'ice']].forEach(([h, count, half, colour], i) => { const row = i + 1, offset = row % 2 ? .5 : 0;
  for (let k = 0; k < count; k++) { let x = count > 1 ? -half + 2 * half * (k + .5) / count : 0; if (count > 2) x += (half / count) * (offset - .25);
    const r = hit([x, -500, h], [0, 1, 0], (n) => isBody(n) || n === 'torso_tailstem'); if (!r) continue; tile(`feather_mantle${row}_${k + 1}`, r.p, r.n, 42, 2.2 * half / count + 6, colour); } });
for (let k = 0; k < 3; k++) { const x = -46 + 92 * (k + .5) / 3, r = hit([x, 110, 700], [0, 0, -1], isBody); if (r) tile(`feather_mantle_top_${k + 1}`, r.p, r.n, 40, 2.2 * 46 / 3 + 6, 'white_mid', [0, -1, -.2]); }
// scapulars over the shoulder, belly fringe, haunch tufts (both sides)
for (const [s, t] of SIDES) {
  [[180, 330, 78], [132, 312, 74]].forEach(([d, h, length], i) => { const r = hit([s * 400, d, h], [-s, 0, 0], (n) => n.startsWith('torso_')); if (!r) return; const n = nrm(r.n);
    blade(`feather_scapular${i + 1}_${t}`, r.p, add3(r.p, mul(tangentDown(n, [0, -1, -.45]), length)), 42, n, 'white_lit', { thick: .1, lift: 3, sink: 3 }); });
  [[157, 30], [122, 34], [86, 31]].forEach(([d, x], i) => { const r = hit([s * x, d, -200], [0, 0, 1], (n) => n.startsWith('torso_')); if (!r) return;
    blade(`feather_belly${i + 1}_${t}`, r.p, add3(r.p, [s * 4, -22, -9]), 30, r.n, 'white_shade', { thick: .14, sink: 4 }); });
  [[40, 230], [-24, 214], [8, 166]].forEach(([d, h], i) => { const r = hit([s * 400, d, h], [-s, 0, 0], (n) => n === `torso_haunch_${t}`); if (!r) return; const n = nrm(r.n);
    blade(`feather_haunch${i + 1}_${t}`, r.p, add3(r.p, mul(tangentDown(n, [0, -.5, -1]), 32)), 30, n, 'white_shade', { thick: .14, lift: 5, sink: 3 }); });
}
return await runParts();
