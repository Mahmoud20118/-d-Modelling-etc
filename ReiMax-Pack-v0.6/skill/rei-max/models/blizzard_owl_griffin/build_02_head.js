// Blizzard Owl-Griffin HEAD. RUN ORDER 2 of 5 (adds to the scene; run after build_01).
// Source: dragon_method/model/owl_head.py (traces of the head close-up + side view). Cranium, scalloped ruff ring (18 segments), disc plates, cheeks, facial ridge, hooked beak,
// deep eyes (dark socket, iris, pupil), 3 brow crests a side, 5 crown tufts. All parts are named head_*. Colours: face white, rim shade white, crests and beak mid blue, iris cyan.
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
const F = (gx, gy) => [(gx - 173.3) * .566, 420.5 + (163.4 - gy) * .566];
const solid = (name, pts, colour) => hullP(`head_${name}`, pts, colour);
const both = (name, ptsR, colour) => { solid(`${name}_R`, ptsR, colour); solid(`${name}_L`, ptsR.map(([x, d, h]) => [-x, d, h]), colour); };
const px = (t) => { const n = t.replace(/,/g, ' ').split(/\s+/).filter(Boolean).map(Number); const o = []; for (let i = 0; i < n.length; i += 2) o.push([n[i], n[i + 1]]); return o; };
const faceD = (x, h) => 322 - .55 * Math.abs(x) - .0042 * (h - 405) ** 2;
// bevelled face plate from a close-up outline: front face on the disc surface (+lift), smaller back face `thick` behind, optional raised centre
const plate = (outline, { lift = 0, thick = 16, shrink = .7, bulge = 0, slope = () => 0 } = {}) => {
  const xy = outline.map(p => F(...p)), cx = xy.reduce((a, p) => a + p[0], 0) / xy.length, ch = xy.reduce((a, p) => a + p[1], 0) / xy.length;
  const front = xy.map(([x, h]) => [x, faceD(x, h) + lift + slope(x, h), h]);
  const back = xy.map(([x, h]) => [cx + (x - cx) * shrink, faceD(x, h) + lift + slope(x, h) - thick, ch + (h - ch) * shrink]);
  const pts = front.concat(back); if (bulge) pts.push([cx, faceD(cx, ch) + lift + slope(cx, ch) + bulge, ch]); return pts; };
const radius = (poly, [ox, oh], a) => { const dx = Math.cos(a), dh = Math.sin(a); let best = null;
  for (let i = 0; i < poly.length; i++) { const [x1, h1] = poly[i], [x2, h2] = poly[(i + 1) % poly.length], ex = x2 - x1, eh = h2 - h1, den = dx * eh - dh * ex; if (Math.abs(den) < 1e-9) continue;
    const t = ((x1 - ox) * eh - (h1 - oh) * ex) / den, u = ((x1 - ox) * dh - (h1 - oh) * dx) / den; if (t > 0 && u >= -1e-6 && u <= 1 + 1e-6) best = best === null ? t : Math.max(best, t); }
  return best || 0; };
const DISC_PX = '175,104 215,109 255,124 285,150 301,180 304,210 296,240 270,263 230,273 200,269 175,283 150,269 120,273 80,263 54,240 46,210 49,180 64,150 94,124 135,109';
const RUFF_PX = '175,94 230,94 270,104 291,114 307,125 317,155 329,175 334,186 324,205 331,225 335,245 326,265 330,285 331,315 331,331 310,341 280,331 250,311 220,301 175,301 130,301 96,311 66,331 36,341 18,331 19,300 21,275 11,245 16,225 25,205 14,185 23,165 29,155 39,135 36,125 57,105 80,99 120,94';
const BROW_PX = '100,117 108,132 120,140 110,145 101,155 86,157 70,152 60,147 56,128 68,108 84,110';
const LATERAL_PX = '62,149 86,157 101,157 106,163 106,176 108,188 95,214 73,240 54,240 45,210 48,180';
const LID_PX = '100,187 118,196 140,195 155,183 163,194 151,214 125,205 95,214';
const MEDIAL_PX = '149,146 157,138 165,165 161,182 151,205 145,212 151,180 154,162';
const UPPER_PX = '100,128 135,121 152,123 157,138 157,150 151,157 147,145 122,139 106,134';
const CHEEK_PX = '73,240 95,214 125,204 150,214 160,245 155,268 125,273 95,266';
const RIDGE_PX = '150,110 175,100 200,110 196,140 186,165 175,172 164,165 154,140';

// cranium: round skull wider than tall; front cut back along the face cone so the disc plates show; base flat at h 345
{ const cd = 255, ch = 412, ax = 80, adp = 57, ah = 76, pts = [[0, cd - 6, ch + ah], [0, cd - adp, ch]];
  for (const [lat, narrow] of [[-62, 1], [-32, 1], [0, 1], [30, .9], [55, .55], [75, .4]]) { const r = Math.cos(rad(lat)), h = ch + ah * Math.sin(rad(lat));
    for (let i = 0; i < 12; i++) { const a = TAU * (i + .5) / 12, x = ax * r * narrow * Math.cos(a), d = cd - (lat > 40 ? 4 : 0) + adp * r * Math.sin(a); pts.push([x, Math.min(d, 300 - .5 * Math.abs(x)), Math.max(h, 345)]); } }
  for (const h of [360, 385, 410, 435, 455]) pts.push([0, 300, h], [12, 294, h], [-12, 294, h]);
  solid('cranium', pts, 'white'); }

// ruff ring: 18 scalloped segments round the disc, lip raised in front of the disc edge, back sunk into the cranium
{ const disc = px(DISC_PX).map(p => F(...p)), ruff = px(RUFF_PX).map(p => F(...p)), brow = px(BROW_PX).map(p => F(...p)), centre = [0, 400], n = 18, half = Math.PI / n * 1.3;
  const rIn = (a) => Math.max((radius(disc, centre, a) + radius(disc, centre, Math.PI - a)) / 2, radius(brow, centre, a), radius(brow, centre, Math.PI - a));
  const rOut = (a) => .5 * (radius(ruff, centre, a) + radius(ruff, centre, Math.PI - a));
  const lipD = (a) => 271 + 11 * Math.max(Math.sin(a), 0) + 26 * Math.max(-Math.sin(a), 0), outD = (a) => 256 + 12 * Math.max(Math.sin(a), 0) + 25 * Math.max(-Math.sin(a), 0);
  for (let i = 0; i < n; i++) { const mid = Math.PI / 2 - TAU * i / n, pts = [];
    [mid - half, mid, mid + half].forEach((a, k) => { const ca = Math.cos(a), sa = Math.sin(a), ri = rIn(a), ro = Math.max(rOut(a), rIn(a) + 6), tip = k === 1 ? 3 : -1;
      pts.push([(ri - 1) * ca, lipD(a) + 2, centre[1] + (ri - 1) * sa], [(ro + tip) * ca, outD(a), centre[1] + (ro + tip) * sa], [(ri - 12) * ca, lipD(a) - 26, centre[1] + (ri - 12) * sa], [(ro - 8) * ca, outD(a) - 18, centre[1] + (ro - 8) * sa]); });
    const ca = Math.cos(mid), sa = Math.sin(mid), rm = .5 * (rIn(mid) + rOut(mid)); pts.push([rm * ca, Math.max(lipD(mid), outD(mid)) + 1, centre[1] + rm * sa]);
    solid(`ruff_${String(i).padStart(2, '0')}`, pts, 'white_shade'); } }

// disc plates round the eye (outer brow dips into the cup over the eye's outer corner so the side view still sees the whole eye), cheek lobes, raised facial ridge
const lateralDrop = (x, h) => -.2 * Math.max(0, Math.abs(x) - 30) - (Math.abs(x) > 30 ? 1.4 * Math.max(0, 433 - h) : 0);
both('disc_brow', plate(px(BROW_PX), { lift: 7, thick: 22, slope: lateralDrop }), 'white_lit');
both('disc_lateral', plate(px(LATERAL_PX), { lift: -4, thick: 20 }), 'white_lit');
both('disc_lid', plate(px(LID_PX), { lift: 1.5, thick: 20, slope: (x, h) => -.35 * Math.max(0, Math.abs(x) - 24) }), 'white_lit');
both('disc_medial', plate(px(MEDIAL_PX), { lift: 3, thick: 22 }), 'white_lit');
both('disc_brow_upper', plate(px(UPPER_PX), { lift: 6, thick: 24 }), 'white_lit');
both('cheek', plate(px(CHEEK_PX), { lift: 2, thick: 26, bulge: 9, shrink: .6 }), 'white_lit');
{ const pts = []; for (const [gx, gy] of px(RIDGE_PX)) { const [x0, h] = F(gx, gy), x = Math.abs(gx - 173.3) > 1 ? Math.sign(x0) * .5 * (Math.abs(x0) + Math.abs(F(346.6 - gx, gy)[0])) : 0;
    pts.push([x, 330 - .9 * Math.abs(x) - .35 * Math.max(0, h - 440), h], [x * .7, 284, h - 2]); }
  for (const h of [448, 432, 420]) pts.push([0, 333 - .3 * Math.max(0, h - 440), h]); solid('ridge', pts, 'white_lit'); }

// beak: short hook, root buried in the ridge and cheeks; side front d 353, hook tip (d 339, h 354)
solid('beak_upper', [[0, 337, 416], [8, 322, 412], [-8, 322, 412], [6, 314, 404], [-6, 314, 404], [17, 322, 391], [-17, 322, 391], [10, 344, 393], [-10, 344, 393], [0, 352, 388], [9, 331, 373], [-9, 331, 373], [0, 349, 369], [3, 338, 358], [-3, 338, 358], [0, 339, 354],
  [12, 316, 385], [-12, 316, 385], [0, 333, 421], [7, 326, 420], [-7, 326, 420], [8, 290, 404], [-8, 290, 404], [8, 290, 386], [-8, 290, 386], [0, 290, 376]], 'blue');
solid('beak_lower', [[6, 318, 386], [-6, 318, 386], [5, 330, 374], [-5, 330, 374], [0, 335, 369], [0, 316, 378], [0, 304, 388], [4, 306, 392], [-4, 306, 392]], 'blue');

// eyes: measured off the close-up, lens faces forward-outward 36 deg; deep dark socket cup, almond iris, round pupil
{ const EYE_X = 26.6, EYE_D = 305, EYE_H = 419.2, TURN = rad(36), IA = 13, IB = 9.8, SA = 16, SB = 14, PR = 6.2, PUP = 3, PIN = 1;
  const almond = (a, b, cut = 0, aOut = null) => { const o = aOut === null ? a : aOut; return [[-a, -.05 * b], [-.62 * a, .78 * b - cut], [-.05 * a, b], [.6 * o, .86 * b], [o, .08 * b], [.6 * o, -.84 * b], [0, -b], [-.6 * a, -.8 * b]]; };
  for (const [s, t] of [[1, 'L'], [-1, 'R']]) {
    const n = nrm([s * Math.sin(TURN), Math.cos(TURN), .06]); let u = nrm(cross([0, 0, 1], n)); if (u[0] * s < 0) u = mul(u, -1); let v = nrm(cross(n, u)); if (v[2] < 0) v = mul(v, -1);
    const c = [s * EYE_X, EYE_D, EYE_H], at = (a, b, tt, sc = 1) => add3(add3(c, mul(u, a * sc)), add3(mul(v, b * sc), mul(n, tt)));
    solid(`eye_socket_${t}`, almond(SA, SB).map(([a, b]) => at(a, b, -.6)).concat(almond(SA, SB, 0, IA * .55).map(([a, b]) => at(a, b, -7, .8))), 'slate');
    solid(`eye_iris_${t}`, almond(IA, IB, 1.2).map(([a, b]) => at(a, b, 2.4)).concat(almond(IA, IB, 1.2).map(([a, b]) => at(a, b, -5, .78))), 'iris');
    const pp = []; for (let i = 0; i < 8; i++) { const q = TAU * (i + .5) / 8, a = PR * Math.cos(q) - PIN, b = PUP + PR * Math.sin(q); pp.push(at(a, b, 2.9), at(a * .8 - PIN * .2, b * .8 + PUP * .2, .4)); }
    solid(`eye_pupil_${t}`, pp, 'slate'); } }

// head feather blade (diamond section, widest at `widest`, 3/4 width at 72%); want = the direction its width should take
const hblade = (name, root, tip, width, thick, colour, want, widest = .42, rs = .28, anchor = null) => { const a = root, b = tip, axis = sub(b, a), an = nrm(axis); const w = nrm(sub(want, mul(an, dot(want, an)))), t = nrm(cross(an, w));
  const pts = [add3(a, mul(w, width * rs)), sub(a, mul(w, width * rs)), add3(a, mul(t, thick * .5)), sub(a, mul(t, thick * .5)), b];
  for (const [share, wide, deep] of [[widest, 1, 1], [.72, .72, .7]]) { const m = add3(a, mul(axis, share)); pts.push(add3(m, mul(w, width * .5 * wide)), sub(m, mul(w, width * .5 * wide)), add3(m, mul(t, thick * .5 * deep)), sub(m, mul(t, thick * .5 * deep))); }
  if (anchor) pts.push(anchor); solid(name, pts, colour); };
// brow crests (right side x<0): root at the inner eye corner, tips up/out/back (fitted to close-up, body front and side traces)
const CRESTS = [[[-12.9, 342, 425.3], [-86, 244.2, 522.2], 40, 9, [.08, 1, .2]], [[-10.2, 339.8, 418.6], [-77.3, 290.7, 496.2], 36.9, 8.5, [.62, .78, .77]], [[-27.3, 319.3, 433.5], [-80.1, 305, 476.7], 20, 8, [.02, .54, .72]]];
CRESTS.forEach(([root, tip, width, thick, want], i) => { for (const [s, t] of [[-1, 'R'], [1, 'L']]) { const r = [Math.abs(root[0]) * s, root[1], root[2]], tp = [Math.abs(tip[0]) * s, tip[1], tip[2]];
  hblade(`crest_${i + 1}_${t}`, r, tp, width, thick, 'blue', [-s * want[0], want[1], want[2]], .58, .12, [r[0] * .3, r[1] - 7, r[2] - 1]); } });
// crown tufts: white blades on the skull top between the crest roots, lying back
[[[0, 288, 452], [0, 250, 503], 26, 8], [[-7, 285, 450], [-16, 226, 498], 24, 7.5], [[7, 285, 450], [16, 226, 498], 24, 7.5], [[-12, 278, 447], [-29, 202, 480], 22, 7], [[12, 278, 447], [29, 202, 480], 22, 7]]
  .forEach(([r, tp, w, th], i) => hblade(`crown_${i}`, r, tp, w, th, 'white_lit', [.75, 0, 1], .5));
return await runParts();
