// Ash Phoenix WINGS, ported from the Blender build to Forma (2026-12-03). NOT owner-reviewed.
// Source: %USERPROFILE%\Documents\Creatures\Ash Phoenix\ (Blender-era scripts; model.py is the final entry) -> ap_wings.py (retry-2 ROWS: four feather rows rooted along the arm, pauldrons). Numbers are the sheet pixels (dx, s, r) of ref/sheet.png, carried over unchanged.
// RUN ORDER 4 of 5. Paste into ONE forma_code call (or run_headless.mjs). Built: dark core, four overlapping feather rows, gold pauldrons with studs. See STATUS.md for results and known gaps.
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
// ---- WINGS: dark core, four overlapping rows of long pointed feathers rooted along the arm, gold pauldrons with studs (ap_wings.py, retry-2 ROWS) ----
const LIGHTER = { ember: 'fire_deep', fire_deep: 'fire', fire: 'fire_light', fire_light: 'sun', sun: 'sun_light', sun_light: 'sun_light' };
const RAISE = 20, ROOT_DX = 90, LAYER_DX = 9;
// row = [root s from,to], [root r from,to], [angle below horizontal from,to], [length from,to], count, width, tones (underneath first, upper coverts lie on top)
const ROWS = [[[545, 640], [312, 318], [54, 38], [196, 192], 7, 46, ['sun', 'sun_light']], [[555, 682], [286, 292], [44, 30], [208, 172], 8, 50, ['fire_light', 'sun']],
  [[570, 722], [256, 262], [36, 25], [172, 122], 8, 50, ['fire', 'fire_light']], [[598, 742], [226, 234], [28, 21], [124, 96], 7, 46, ['fire_deep', 'fire']]];
const tipDx = (r) => 118 + .3 * (r - 270);             // folded wing flares out toward the bottom (front trace dx ~128 at r 300, ~166 at r 470)
const STATIONS = [[570, 252 - RAISE], [615, 218 - RAISE], [690, 202 - RAISE], [760, 230 - RAISE]];
const capTop = (s, x) => { for (let i = 0; i < 3; i++) { const [s0, t0] = STATIONS[i], [s1, t1] = STATIONS[i + 1]; if (s <= s1) return t0 + (t1 - t0) * (s - s0) / (s1 - s0) + 28 * (x - 86) / 66; } return STATIONS[3][1]; };
const stud = (name, sg, x, s, r) => hullS(name, [[-9, 0], [-4.5, 8], [4.5, 8], [9, 0], [4.5, -8], [-4.5, -8]].flatMap(([dx, ds]) => [6, -8].map(h => [sg * (x + dx), s + ds, r + h])), 'gold_light');
const sideStud = (name, sg, x, s, r) => hullS(name, [[-9, 0], [-4.5, 8], [4.5, 8], [9, 0], [4.5, -8], [-4.5, -8]].flatMap(([ds, dr]) => [x - 6, x + 8].map(xx => [sg * xx, s + ds, r + dr])), 'gold_light');
for (const [sg, tag] of [[1, 'R'], [-1, 'L']]) {
  hullS(`wing_${tag} core`, [[84, 560, 240], [100, 600, 222], [104, 730, 234], [112, 770, 262], [124, 740, 330], [126, 660, 420], [104, 600, 456], [88, 560, 400], [86, 550, 320]].map(([x, s, r]) => [sg * x, s, r]), 'ember_dark');
  ROWS.forEach(([ss, rr, aa, ll, n, width, tones], layer) => { for (let i = 0; i < n; i++) { const t = i / (n - 1), s0 = ss[0] + (ss[1] - ss[0]) * t, r0 = rr[0] + (rr[1] - rr[0]) * t, phi = (aa[0] + (aa[1] - aa[0]) * t) * Math.PI / 180, length = ll[0] + (ll[1] - ll[0]) * t, tipR = r0 + length * Math.sin(phi);
      const root = [sg * (ROOT_DX + LAYER_DX * layer), s0, r0], tip = [sg * (tipDx(tipR) + LAYER_DX * layer), s0 + length * Math.cos(phi), tipR], normal = [sg * 1, 0, .27], tone = tones[i % 2];
      bladeS(`wing_${tag} feather`, root, tip, width, tone, normal, .06, .28);
      if (layer === 0 || layer === 3) continue;                       // ribs only on the two middle rows (budget)
      const rr0 = root.map((a, k) => a + (tip[k] - a) * .32 + normal[k] * 3), rr1 = root.map((a, k) => a + (tip[k] - a) * .92 + normal[k] * 2);
      bladeS(`wing_${tag} feather rib`, rr0, rr1, width * .3, LIGHTER[tone], normal, .04); } });
  const cap = [], plate = []; for (const [s, top] of STATIONS) { cap.push([sg * 86, s, top], [sg * 152, s, top + 28], [sg * 148, s, top + 38], [sg * 86, s, top + 10]); plate.push([sg * 90, s, top + 9], [sg * 146, s, top + 34], [sg * 144, s, top + 44], [sg * 90, s, top + 17]); }
  hullS(`wing_${tag} pauldron`, cap, 'gold'); hullS(`wing_${tag} pauldron trim`, plate, 'ash_dark');
  hullS(`wing_${tag} pauldron front`, [[90, 582, 252], [150, 578, 278], [164, 552, 282], [150, 534, 318], [104, 552, 330], [92, 560, 300]].map(([x, s, r]) => [sg * x, s, r - RAISE]), 'gold');
  for (const s of [628, 668, 710]) stud(`wing_${tag} pauldron stud`, sg, 118, s, capTop(s, 118));
  sideStud(`wing_${tag} front stud`, sg, 160, 546, 296 - RAISE);
}
return await runParts();
