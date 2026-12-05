// Blizzard Owl-Griffin WINGS: two raised wings. RUN ORDER 4 of 5 (adds to the scene).
// Source: dragon_method/model/owl_wings.py. Each wing = closed base plate (11 level rings over the traced side outline), white arm band (upper arm + forearm tube) and fanned feather blades
// in roof-tile tiers (secondary blue, primary ice, greater/marginal/lesser coverts white) on BOTH faces, mapped onto a twisted wing surface x(d,h). The table WT below was computed once from
// the traced side/front/back wing polygons (per height h: side d front, d back, averaged inner x, outer x), so the silhouette follows all three views.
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
const WT = [[210, -109.4, -134.9, 83.9, 142.4], [220, -92.4, -132.5, 78.9, 145.6], [230, -75.5, -130.1, 74.9, 148.7], [240, -61.5, -127.6, 70.9, 150.3], [250, -47.5, -125.3, 67.7, 151.5], [260, -35.8, -123.3, 65.6, 152.9], [270, -26.1, -121.2, 63.5, 157.1], [280, -16.4, -119.2, 61.4, 166.8], [290, -5.0, -137.2, 59.6, 167.5], [300, 8.8, -153.0, 58.4, 167.5], [310, 22.6, -150.1, 57.2, 167.5], [320, 39.7, -147.2, 56.0, 167.5], [330, 185.4, -144.2, 54.8, 167.4], [340, 183.2, -141.3, 53.8, 167.8], [350, 174.2, -138.4, 53.2, 165.7], [360, 167.0, -133.2, 52.7, 169.9], [370, 161.5, -126.2, 52.1, 169.4], [380, 155.9, -119.2, 51.5, 167.9], [390, 155.0, -112.1, 51.3, 165.1], [400, 155.0, -85.9, 51.6, 162.3], [410, 156.4, -102.0, 51.8, 159.2], [420, 158.5, -94.5, 51.9, 156.9], [430, 160.6, -87.0, 52.0, 155.1], [440, 163.6, -78.6, 54.0, 154.6], [450, 168.4, -68.6, 52.1, 156.3], [460, 173.3, -58.6, 52.3, 156.0], [470, 179.1, -46.9, 52.5, 153.0], [480, 185.6, -31.6, 53.6, 149.2], [490, 191.8, -37.2, 54.7, 144.1], [500, 197.8, -29.1, 56.2, 138.4], [510, 201.9, -19.6, 61.0, 132.0], [520, 205.0, -2.2, 68.2, 126.6], [530, 205.9, 15.2, 72.0, 121.9], [540, 202.7, 37.5, 76.1, 116.3], [550, 198.5, 61.1, 80.5, 109.9], [560, 187.8, 90.3, 86.1, 102.1], [570, 149.6, 117.7, 97.1, 103.2]];
const TWIST = 2.4, STEP = 4, PLATE_THICK = 4;
const rowAt = (h) => { const hh = Math.min(Math.max(h, WT[0][0]), WT[WT.length - 1][0]); for (let i = 0; i + 1 < WT.length; i++) { const a = WT[i], b = WT[i + 1]; if (hh >= a[0] && hh <= b[0]) { const s = (hh - a[0]) / (b[0] - a[0]); return [1, 2, 3, 4].map(k => a[k] + (b[k] - a[k]) * s); } } return WT[WT.length - 1].slice(1); };
const wingX = (d, h) => { const [front, back, inner, outer] = rowAt(h), share = Math.min(1, Math.max(0, (front - d) / Math.max(front - back, 1))); return inner + (outer - inner) * (1 - (1 - share) ** TWIST); };
const wpoint = (d, h, s) => [s * wingX(d, h), d, h];
const wnormal = (d, h, s) => { const e = 3, ddd = (wingX(d + e, h) - wingX(d - e, h)) / (2 * e), ddh = (wingX(d, h + e) - wingX(d, h - e)) / (2 * e), n = nrm([1, -ddd, -ddh]); return [s * n[0], n[1], n[2]]; };
// base plate outline in the side plan (d, h)
const OUTLINE = [[180, 321], [188, 335], [170, 355], [155, 382], [155, 404], [162, 437], [175, 464], [188, 484], [200, 504], [207, 527], [200, 549], [185, 563], [160, 567], [130, 575], [98, 563], [60, 550], [18, 532], [-22, 509], [-40, 487], [-52, 467], [-82, 437], [-109, 401], [-111, 392], [-137, 355], [-154, 297], [-140, 291], [-118, 286], [-126, 247], [-136, 206], [-110, 210], [-76, 230], [-41, 250], [-22, 241], [18, 251], [58, 268], [98, 261], [144, 265], [165, 300]];
const outlineSpan = (h) => { const v = h + .37, xs = []; for (let i = 0; i < OUTLINE.length; i++) { const a = OUTLINE[i], b = OUTLINE[(i + 1) % OUTLINE.length]; if ((a[1] - v) * (b[1] - v) < 0) xs.push(a[0] + (v - a[1]) / (b[1] - a[1]) * (b[0] - a[0])); } xs.sort((p, q) => p - q); return xs.length >= 2 ? [xs[0], xs[xs.length - 1]] : null; };
const BAND_UPPER = [[[166, 326], 24], [[140, 345], 25], [[129, 372], 25], [[127, 404], 25]];
const BAND_FORE = [[[127, 404], 25], [[132, 440], 26], [[145, 474], 26], [[159, 505], 25], [[170, 533], 22], [[172, 553], 16], [[160, 566], 8]];
// feather tiers: [name, colour, roots (d,h), tips (d,h), width, offset from the plate mid-plane, thickness share]
const TIERS = [
  ['secondary', 'blue', [[150, 334], [116, 342], [82, 340], [48, 332]], [[84, 280], [44, 266], [6, 262], [-32, 254]], 46, 4, .15],
  ['primary', 'ice', [[100, 390], [62, 402], [22, 408], [-18, 409], [-58, 404], [-96, 395]], [[58, 330], [8, 298], [-40, 254], [-88, 222], [-132, 212], [-152, 296]], 56, 6, .15],
  ['greater', 'white_mid', [[142, 530], [128, 494], [116, 460], [107, 430], [104, 404]], [[-45, 472], [-80, 440], [-106, 406], [-45, 410], [30, 412]], 50, 9, .15],
  ['marginal', 'white_lit', [[178, 560], [130, 552], [80, 540]], [[90, 546], [30, 524], [-40, 488]], 48, 12, .15],
  ['lesser', 'white', [[146, 547], [120, 486], [103, 425], [112, 365]], [[108, 526], [86, 462], [72, 404], [84, 340]], 42, 15, .12]];
const mappedBlade = (name, root, tip, width, s, sign, offset, thick, colour) => { const [rd, rh] = root, [td, th] = tip, ad = td - rd, ah = th - rh, L = Math.hypot(ad, ah) || 1, pd = -ah / L, ph = ad / L;
  const at = (along, over, lift) => { const d = rd + ad * along + pd * over, h = rh + ah * along + ph * over, n = mul(wnormal(d, h, s), sign), rise = .08 + .92 * Math.min(1, along / .6); return add3(wpoint(d, h, s), mul(n, offset * rise + lift)); };
  const depth = width * thick; hullP(name, [at(0, width * .22, -1), at(0, -width * .22, -1), at(.4, width / 2, 0), at(.4, -width / 2, 0), at(.75, width * .3, 1.5), at(.75, -width * .3, 1.5), at(1, 0, 4), at(.42, width * .08, depth)], colour); };
for (const [s, t] of [[1, 'L'], [-1, 'R']]) {
  const rings = []; for (let h = 212; h <= 570; h += 34) { const sp = outlineSpan(h); if (!sp || sp[1] - sp[0] < 40) continue; const lo = sp[0] + 5, hi = sp[1] - 5, ds = [0, 1, 2, 3].map(i => hi + (lo - hi) * i / 3);
    rings.push(ds.map(d => add3(wpoint(d, h, s), mul(wnormal(d, h, s), PLATE_THICK / 2))).concat(ds.slice().reverse().map(d => sub(wpoint(d, h, s), mul(wnormal(d, h, s), PLATE_THICK / 2))))); }
  skinP(`wing_${t}_plate`, rings, 'white_shade', false);
  for (const [nm, path] of [['upper_arm', BAND_UPPER], ['forearm', BAND_FORE]]) skinP(`wing_${t}_${nm}`, tubeRings(path.map(([[d, h], r]) => [add3(wpoint(d, h, s), mul(wnormal(d, h, s), 4)), r]), 7), 'white_lit', false);
  for (const [tier, colour, roots, tips, width, offset, thick] of TIERS) { const count = roots.length;
    roots.forEach((r, i) => { for (const [face, sign] of [['out', 1], ['in', -1]]) { const off = offset + STEP * (count - 1 - i) / Math.max(count - 1, 1) - STEP / 2; mappedBlade(`feather_wing_${t}_${tier}${i + 1}_${face}`, r, tips[i], width, s, sign, off, thick, colour); } }); }
}
return await runParts();
