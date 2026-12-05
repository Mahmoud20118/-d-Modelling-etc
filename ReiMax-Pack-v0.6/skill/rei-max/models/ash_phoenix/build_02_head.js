// Ash Phoenix HEAD, ported from the Blender build to Forma (2026-12-03). NOT owner-reviewed.
// Source: %USERPROFILE%\Documents\Creatures\Ash Phoenix\ (Blender-era scripts; model.py is the final entry) -> ap_head.py (skull, face, beak, crest, ruff). Numbers are the sheet pixels (dx, s, r) of ref/sheet.png, carried over unchanged.
// RUN ORDER 2 of 5. Paste into ONE forma_code call (or run_headless.mjs). Built: skull, brow, deep eye, hooked beak, 3-spike crest, ruff of dark feathers. See STATUS.md for results and known gaps.
// ---- shared helpers (same text is pasted at the top of every build_*.js; edit src/_helpers.js, then run `node assemble.mjs`) ----
// Frame: Forma world, Z up, creature faces -Y. A point is (dx, s, r) = the Blender-era sheet pixels:
//   dx sideways from the centre line, s = side-view column (beak left, tail right), r = image row (feet at row 668).
// World = (dx*U, (s-700)*U, (668-r)*U), U = 0.01  (same as the Blender kit: PX = 0.01, ground 668).
// All maths below stays in sheet space (r grows DOWN); only W() converts to world.
const f = (n) => Number(n).toFixed(3);
const hexc = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const COL = { ash: '4a4852', ash_dark: '2c2a31', ash_light: '6b6875', ash_warm: '55504f', gold: 'e0a93a', gold_light: 'f3c456', gold_dark: '9a6d1c', fire: 'f0791b', fire_light: 'ff9a2e', fire_deep: 'd9531a', ember: 'c23a17', ember_dark: '8e2412', sun: 'fbc01d', sun_light: 'ffd94a', eye_yellow: 'ffd21a', beak_dark: '8a5a14', void: '120d10' };
const add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = (a) => Math.hypot(a[0], a[1], a[2]), nrm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, lerp3 = (a, b, t) => add3(a, mul(sub(b, a), t));
const U = 0.01, S0 = 700, GROUND = 668;
const W = (p) => [p[0] * U, (p[1] - S0) * U, (GROUND - p[2]) * U];
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`;
const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const mir = (p) => [-p[0], p[1], p[2]];
const parts = [], seen = {};
const paint = (e, c) => `${e} | color(${hexc(COL[c]).map(f).join(',')}) | flat()`;
const add = (name, expr, c) => { seen[name] = (seen[name] || 0) + 1; parts.push([seen[name] > 1 ? `${name} ${seen[name]}` : name, paint(expr, c)]); };
// convex solid from sheet points; both = R and L copies (x mirrored)
const hullS = (name, pts, c, both = false) => { const w = pts.map(W); if (!both) return add(name, H(w), c); add(name + ' R', H(w), c); add(name + ' L', H(w.map(mir)), c); };
const skinE = (rings) => `skin([${rings.map(r => '[' + r.map(P3).join(',') + ']').join(',')}])`;
const skinS = (name, rings, c) => add(name, skinE(rings.map(r => r.map(W))), c);
// eight-point sections (kit.oct_v / oct_u in sheet coordinates)
const octagon = (r, cx, cs, hx, hs, cham = .38) => { const a = hx * cham, b = hs * cham; return [[cx - hx + a, cs - hs, r], [cx + hx - a, cs - hs, r], [cx + hx, cs - hs + b, r], [cx + hx, cs + hs - b, r], [cx + hx - a, cs + hs, r], [cx - hx + a, cs + hs, r], [cx - hx, cs + hs - b, r], [cx - hx, cs - hs + b, r]]; };
const octagonU = (s, rt, rb, half, c, cx = 0) => [[cx - half + c, s, rt], [cx + half - c, s, rt], [cx + half, s, rt + c], [cx + half, s, rb - c], [cx + half - c, s, rb], [cx - half + c, s, rb], [cx - half, s, rb - c], [cx - half, s, rt + c]];
// piecewise-linear table [[row, a, b, ...], ...]: null outside the rows (interp) or clamped (lerpTab)
const interp = (tab, r) => { if (r < tab[0][0] || r > tab[tab.length - 1][0]) return null; for (let i = 0; i < tab.length - 1; i++) if (r <= tab[i + 1][0]) { const t = (r - tab[i][0]) / (tab[i + 1][0] - tab[i][0]); return tab[i].slice(1).map((v, k) => v + (tab[i + 1][k + 1] - v) * t); } return tab[tab.length - 1].slice(1); };
const lerpTab = (tab, r) => interp(tab, Math.min(Math.max(r, tab[0][0]), tab[tab.length - 1][0]))[0];
// ---- implicit solids so feathers can be rooted on the real body (replaces the Blender BVH ray casts) ----
// g(p) < 1 inside, grows outward. rowsSolid: stacked octagon masses [[row, centre s, half dx, half ds]] (union of tables).
const rowsSolid = (tabs, cx = 0, cham = .38) => ({ g: (p) => { let best = Infinity; for (const tab of tabs) { const q = interp(tab, p[2]); if (!q) continue; const ax = Math.abs(p[0] - cx) / q[1], ay = Math.abs(p[1] - q[0]) / q[2]; const g = Math.max(ax, ay, (ax + ay) / (2 - cham)); if (g < best) best = g; } return best; } });
const unionS = (...ss) => ({ g: (p) => Math.min(...ss.map(s => s.g(p))) });
const grad = (S, p) => { const h = 1.5, c = (v) => Math.min(v, 3), out = [0, 0, 0]; for (let k = 0; k < 3; k++) { const a = p.slice(), b = p.slice(); a[k] += h; b[k] -= h; out[k] = c(S.g(a)) - c(S.g(b)); } return nrm(out); };
// outermost surface point at theta degrees round from the front (0 = toward the beak, 90 = +dx) and row r, rays cast inward toward centre [cx, cs]
const surf = (S, theta, r, centre) => { const a = theta * Math.PI / 180, d = [Math.sin(a), -Math.cos(a), 0], c = [centre[0], centre[1], r];
  for (let t = 320; t >= 0; t -= 2) { if (S.g(add3(c, mul(d, t))) < 1) { let lo = t, hi = t + 2; for (let i = 0; i < 14; i++) { const m = (lo + hi) / 2; if (S.g(add3(c, mul(d, m))) < 1) lo = m; else hi = m; }
      const pt = add3(c, mul(d, hi)); let n = grad(S, pt); if (dot(n, d) < 0) n = mul(n, -1); return { p: pt, n, rad: hi }; } } return null; };
// one flat shingle feather lying on the surface (kit lay): root sunk, shoulders and tip on the surface, tip raised `lift`; o.centre(row)->[cx,cs]; o.rowOf(theta)->row line the feather hangs from
const lay = (S, name, theta, r, length, width, colour, o = {}) => { const cfn = o.centre, lift = o.lift ?? 4, rowOf = o.rowOf;
  const sf = (th, row) => surf(S, th, row, cfn(row));
  const root = sf(theta, r); if (!root) return false;
  const downTo = (th, top, row) => { for (const k of [1, .8, .6, .4, .25, .12, .02]) { const h = sf(th, top + (row - top) * k); if (h) return { p: add3(h.p, [0, 0, (row - top) * (1 - k)]), n: h.n }; } return null; };
  const line = (th) => rowOf ? rowOf(th) : r;
  const half = (width / 2 / Math.max(root.rad, 20)) * 180 / Math.PI;
  const tip = downTo(theta, r, r + length), mid = downTo(theta, r, r + length * .45);
  const sh = [1, -1].map(s => downTo(theta + s * half, line(theta + s * half), line(theta + s * half) + length * .36));
  const co = [1, -1].map(s => sf(theta + s * half * .85, line(theta + s * half * .85)));
  if (!tip || !mid || sh.includes(null) || co.includes(null)) return false;
  hullS(name, [sub(root.p, mul(root.n, 5)), add3(root.p, mul(root.n, .8)), add3(tip.p, mul(tip.n, lift)), add3(mid.p, mul(mid.n, 2.6)), ...sh.map(h => add3(h.p, mul(h.n, 1.4))), ...co.map(h => add3(h.p, mul(h.n, .6)))], colour); return true; };
const frame = (axis, normal) => { let side = cross(axis, normal); if (len(side) < 1e-6) side = cross(axis, [0, 1, 0]); if (len(side) < 1e-6) side = cross(axis, [1, 0, 0]); side = nrm(side); return [side, nrm(cross(side, axis))]; };
// long four-sided crystal: narrow buried root, widest near `belly`, sharp tip (kit.shard). normal = direction the broad face looks (sheet space).
const shardS = (name, base, tip, width, thick, colour, normal = null, both = false, belly = .32) => { for (const sg of both ? [1, -1] : [1]) {
    const b = [sg * base[0], base[1], base[2]], t = [sg * tip[0], tip[1], tip[2]], axis = nrm(sub(t, b));
    const broad = normal ? [sg * normal[0], normal[1], normal[2]] : (Math.abs(b[0]) > 25 ? [b[0], 0, 0] : [0, 0, -1]); const [side, n] = frame(axis, broad), w = width / 2, h = thick / 2, pts = [t];
    for (const [c, k] of [[b, .55], [lerp3(b, t, belly), 1]]) for (const [sx, ny] of [[1, 0], [0, 1], [-1, 0], [0, -.75]]) pts.push(add3(c, add3(mul(side, sx * w * k), mul(n, ny * h * k))));
    hullS(name + (both ? (sg > 0 ? ' R' : ' L') : ''), pts, colour); } };
// closed diamond of four triangles: feathers / layered pelt at the least cost (kit.leaf)
const leafS = (name, root, tip, width, colour, normal, thick = .13, widest = .45) => { const axis = sub(tip, root), [side, out] = frame(nrm(axis), normal), mid = sub(lerp3(root, tip, widest), mul(out, len(axis) * thick));
  hullS(name, [root, tip, add3(mid, mul(side, width / 2)), sub(mid, mul(side, width / 2))], colour); };
// long pointed feather as one solid: narrow buried root, shoulders, raised midrib, sharp tip (ap_common.blade)
const bladeS = (name, root, tip, width, colour, normal, rise = .09, shoulder = .25) => { const a = root, axis = sub(tip, root), L = len(axis), n = nrm(normal); let side = cross(axis, n); if (len(side) < 1e-6) side = cross(axis, [0, 0, 1]); side = nrm(side);
  let out = nrm(cross(side, axis)); if (dot(out, n) < 0) out = mul(out, -1); const w = width / 2, P = (k, s, o) => add3(add3(a, mul(axis, k)), add3(mul(side, s), mul(out, o)));
  hullS(name, [a, tip, P(shoulder, w, 0), P(shoulder, -w, 0), P(.78, w * .92, -L * rise * .3), P(.78, -w * .92, -L * rise * .3), P(.5, 0, L * rise), P(.82, 0, L * rise * .5)], colour); };
// ---- evaluate every part; report errors, count, triangles ----
const runParts = async () => { const errs = []; const vn = (n) => n.replace(/[^A-Za-z0-9_]/g, '_');
  for (const [n, e] of parts) { try { await forma.eval(`${vn(n)} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 110)); } }
  return { added: parts.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] }; };
// ---- HEAD: skull, forehead plate, brow, deep yellow eye, hooked beak with long forward lower mandible, three-spike crest, ruff (ap_head.py) ----
const SKULL = [[552, 160, 246, 36, 12], [524, 150, 252, 45, 14], [494, 148, 246, 45, 14], [468, 160, 228, 37, 12], [450, 176, 214, 24, 9]];   // [s, top row, bottom row, half dx, chamfer]
const CENTRE = 498, DARK = ['ash', 'ash_light', 'ash_dark', 'ash_warm'];
skinS('head_skull', SKULL.map(([s, t, b, h, c]) => octagonU(s, t, b, h, c)), 'ash');
hullS('head_forehead plate', [[0, 468, 126], [26, 460, 160], [-26, 460, 160], [0, 440, 208], [14, 446, 186], [-14, 446, 186], [0, 452, 168], [18, 474, 162], [-18, 474, 162], [0, 484, 180]], 'fire_light');
hullS('head_brow', [[12, 438, 166], [14, 441, 177], [30, 443, 171], [52, 456, 152], [54, 459, 165], [30, 470, 158], [14, 466, 168]], 'ash_dark', true);
hullS('head_cheek plate', [[22, 446, 200], [48, 478, 194], [46, 482, 214], [18, 450, 216]], 'ash_light', true);
hullS('head_socket pad', [[16, 456, 174], [40, 458, 173], [40, 482, 188], [16, 482, 190], [20, 457, 192], [40, 460, 191]], 'ash_dark', true);
hullS('head_eye', [[24, 446, 179], [24, 447, 189], [36, 448, 173], [36, 451, 188], [49, 456, 171], [49, 459, 182], [32, 468, 182], [42, 468, 180]], 'eye_yellow', true);
hullS('head_cere', [[46, 468, 196], [-46, 468, 196], [36, 452, 214], [-36, 452, 214], [0, 436, 224], [0, 440, 190], [28, 474, 214], [-28, 474, 214]], 'gold');
hullS('head_upper beak', [[24, 470, 192], [-24, 470, 192], [22, 470, 226], [-22, 470, 226], [15, 432, 200], [-15, 432, 200], [12, 434, 228], [-12, 434, 228], [0, 420, 197], [0, 398, 243], [0, 424, 230]], 'gold');
hullS('head_beak ridge', [[5, 462, 192], [-5, 462, 192], [0, 440, 192], [0, 404, 233], [0, 462, 204]], 'gold_light');
hullS('head_lower beak', [[18, 470, 226], [-18, 470, 226], [17, 470, 246], [-17, 470, 246], [10, 424, 236], [-10, 424, 236], [8, 418, 242], [-8, 418, 242], [0, 402, 240], [0, 450, 254]], 'gold_dark');
hullS('head_mouth line', [[13, 470, 225], [-13, 470, 225], [9, 428, 229], [-9, 428, 229], [0, 410, 236], [13, 470, 229], [-13, 470, 229], [9, 428, 233], [-9, 428, 233]], 'void');
hullS('head_nostril', [[5, 446, 199], [8, 450, 199], [7, 450, 205], [5, 446, 204]], 'void', true);
hullS('head_beak hook', [[7, 414, 226], [-7, 414, 226], [0, 398, 236], [5, 410, 244], [-5, 410, 244], [0, 403, 264], [0, 416, 240]], 'gold');
shardS('head_crest centre', [0, 480, 160], [0, 582, 30], 48, 30, 'fire_light', [0, -1, 0], false, .34);
shardS('head_crest side', [22, 476, 158], [62, 580, 88], 38, 22, 'fire', [0, -1, 0], true, .3);
shardS('head_crest brow', [20, 462, 160], [44, 498, 116], 26, 14, 'fire', [0, -1, 0], true, .35);
// ruff: tiers rooted in the skull (and neck); cheeks swept out and back, the nape hangs down. Face (|theta|<78 above row 236) stays clear.
const SK = SKULL;
const skullSolid = { g: (p) => { const s = p[1]; if (s > SK[0][0] || s < SK[4][0]) return Infinity; for (let i = 0; i < 4; i++) if (s >= SK[i + 1][0]) { const t = (SK[i][0] - s) / (SK[i][0] - SK[i + 1][0]), v = (k) => SK[i][k] + (SK[i + 1][k] - SK[i][k]) * t, top = v(1), bot = v(2), half = v(3), c = v(4), mid = (top + bot) / 2, hh = (bot - top) / 2, x = Math.abs(p[0]), y = Math.abs(p[2] - mid); return Math.max(x / half, y / hh, (x + y) / (half + hh - c)); } return Infinity; } };
const TREE = unionS(skullSolid, rowsSolid([[[196, 500, 42, 46], [232, 504, 52, 54], [268, 512, 62, 64], [300, 524, 70, 74]], [[262, 512, 66, 66], [292, 526, 80, 86], [330, 543, 86, 100]]]));
let ruff = 0;
[162, 176, 190, 204, 218, 232, 246].forEach((row, k) => { for (let j = 0; j < 16; j++) { const th = -180 + (j + (k % 2 ? .5 : 0)) * 360 / 16; if (Math.abs(th) < 78 && row < 236) continue;
    const h = surf(TREE, th, row, [0, CENTRE]); if (!h) continue; const n = h.n, p = h.p;
    if (Math.abs(th) < 130 && row >= 170 && row <= 232) { const tip = add3(p, mul(add3(add3(mul(n, .7), [0, .2, 0]), [0, 0, .55]), 42)); shardS('head_cheek tuft', sub(p, mul(n, 6)), tip, 30, 10, DARK[k % 4], [0, -1, 0], false, .35); ruff++; continue; }
    let tip; if (Math.abs(th) < 100) tip = add3(p, mul(add3(add3(mul(n, .45), [0, .3, 0]), [0, 0, .6]), 35));
    else { const dn = n[2]; let down = nrm(sub([0, 0, 1], mul(n, dn))); tip = add3(p, mul(add3(mul(down, .85), mul(n, .5)), 35)); }
    leafS('head_ruff feather', sub(p, mul(n, 5)), tip, 33, DARK[k % 4], n, .1); ruff++; } });
const res = await runParts(); res.ruff = ruff; return res;
