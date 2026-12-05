// Blizzard Owl-Griffin TAIL TUFT + LEG FUR LOCKS. RUN ORDER 5 of 5 (adds to the scene).
// Source: dragon_method/model/owl_tail.py (tuft core + four fans of feather blades, white over blue) and owl_legs.py (elbow, ankle, hock and stifle fur locks).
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
const TCORE = [[[0, -136, 12], 6, 6], [[0, -134, 46], 22, 21], [[0, -131, 82], 34, 33], [[0, -126, 118], 42, 40], [[0, -116, 148], 42, 42], [[0, -100, 168], 18, 18]];
skinP('tail_tuft_core', TCORE.map(([c, hx, hd]) => ring(c, hx, hd, 7)), 'pale_blue', false);
const tcentre = (h) => { const r = TCORE.slice().sort((a, b) => a[0][2] - b[0][2]); for (let i = 0; i + 1 < r.length; i++) { const a = r[i][0], b = r[i + 1][0]; if (h >= a[2] && h <= b[2]) return a[1] + (b[1] - a[1]) * (h - a[2]) / (b[2] - a[2]); } return r[r.length - 1][0][1]; };
// [colour, root h, root radius (x,d), tip h, tip radius (x,d), count, width, angle offset]
[['ice', 112, [40, 36], 22, [20, 18], 6, 44, 0], ['pale_blue', 80, [30, 27], 12, [10, 9], 5, 36, 36], ['white_mid', 162, [26, 24], 110, [52, 48], 6, 46, 30], ['white_lit', 166, [16, 16], 132, [46, 44], 4, 40, 0]]
  .forEach(([colour, h0, r0, h1, r1, count, width, turn], k) => { for (let i = 0; i < count; i++) { const q = rad(360 * i / count + turn), dx = Math.sin(q), dd = -Math.cos(q);
    blade(`feather_tail_tuft${k + 1}_${i + 1}`, [r0[0] * dx * .85, tcentre(h0) + r0[1] * dd * .85, h0], [r1[0] * dx, tcentre(h1) + r1[1] * dd, h1], width, [dx, dd, .25], colour, { thick: .14, widest: .45, lift: 2, sink: 3 }); } });
// leg fur locks (+x side, mirrored): [name, root, tip, width, facing]
const FRONT_LOCKS = [['elbow_tuft1', [52, 160, 150], [52, 140, 112], 38, [0, -1, -.2]], ['elbow_tuft2', [80, 164, 140], [86, 144, 106], 32, [.4, -1, 0]], ['ankle_cuff', [66, 262, 80], [68, 290, 50], 46, [0, 1, .4]]];
const HIND_LOCKS = [['hock_tuft', [60, -40, 104], [60, -68, 78], 36, [0, -1, 0]], ['stifle_tuft', [60, 82, 150], [62, 94, 118], 34, [0, 1, 0]], ['ankle_cuff', [64, 22, 70], [66, 44, 46], 44, [0, 1, .4]]];
for (const [s, t] of [[1, 'L'], [-1, 'R']]) for (const [pre, tab] of [['front', FRONT_LOCKS], ['hind', HIND_LOCKS]]) for (const [nm, r, p, w, fc] of tab)
  blade(`feather_leg_${pre}_${t}_${nm}`, [s * r[0], r[1], r[2]], [s * p[0], p[1], p[2]], w, [s * fc[0], fc[1], fc[2]], 'white_shade', { thick: .16, sink: 3 });
return await runParts();
