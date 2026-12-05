// Avalanche Drake 4/4: SCALE COVERING (torso, 4 legs, tail, neck ruff, back rows, face ruff plates). Run LAST (appends). Takes ~6-10 s: ~500 forma.eval calls.
// Source: model.py build_covering(), shingles.py blade()/wrap() (same blade shape, WIDTH 38, LENGTH 46, row spacing 27-30 px, 23 px minimum gap, tips down and back along each part's axis, pale belly band left smooth).
// DIFFERENCE FROM BLENDER: Blender seated ~280 scales from the traced cells in shingles.json by ray casting the three sheet views, then wrapped the rest. Forma has no ray casting, so every seat here is computed on the analytic cores (the traced cells and their tones are NOT used). Tones come from height bands (plate/sc_hi/sc_mid/sc_b), not from the sheet.
// Fixed by eye: chest front covered outside the bib (|x|>62), rump underside covered (shows from behind), leg rings start at row 440, six face-ruff blades added around the cheeks.
// Result: 502 scale parts (torso 186, legs 223, tail 45, ruff 34, back 8, face 6), ~4,016 tris. Whole model with 1-3: 618 parts, 6,818 tris, ~6,386 after hidden-face removal (budget 7,000), 0 errors.
// ---- shared helpers (same text at the top of every build_*.js) ----
// Frame: Forma world, Z up, creature faces -Y. Points are (x, u, row) in reference-sheet pixels of the old Blender model:
//   x = sideways from the centre line (+ = creature's right), u = side-view column (nose at 372, tail at 960), row = sheet row (ground 659).
//   World = W(x,u,row) = (x*.01, (u-700)*.01, (660-row)*.01): identical to the Blender kit's world, so every number is the approved Blender number.
const f = (n) => Number(n).toFixed(4);
const hexc = (h) => [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255);
const COL = { core: '3b4c6a', pale_a: 'c7cdd3', pale_b: 'a8b2c0', pale_c: 'b9c1cc', snout: '627a9a', snout_l: '7a8fae', plate: '7d93b4', brow: '566d8e', jaw: 'a9b4c3', wing: '9db5d3', wing_b: '86a0c3', bone: '516889', cry_a: '4fcdf5', cry_b: '7ce7fb', cry_c: '2ea6e0', cry_d: 'a8f4ff', toe: 'c9c4c1', toe_d: 'a39e9b', eye_c: '22d8ff', mouth: '151c27', sc_a: '3f5272', sc_b: '4d6283', sc_hi: '6d82a4', sc_mid: '586d90', sc_lo: '475878' };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], len = (a) => Math.hypot(...a), nrm = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }, add3 = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k], lerp = (a, b, t) => add3(a, mul(sub(b, a), t));
const U = 0.01, W = (p) => [p[0] * U, (p[1] - 700) * U, (660 - p[2]) * U];
const P3 = (p) => `(${f(p[0])},${f(p[1])},${f(p[2])})`;
const H = (pts) => `hull([${pts.map(P3).join(',')}])`;
const mirX = (p) => [-p[0], p[1], p[2]];
const parts = [];
const add = (name, expr, colour) => parts.push([name, `${expr} | color(${hexc(COL[colour]).map(f).join(',')}) | flat()`]);
// hull of sheet points; both=true adds the mirrored left copy (names get ' R' / ' L')
const hullB = (name, pts, colour, both = false) => { add(name + (both ? ' R' : ''), H(pts.map(W)), colour); if (both) add(name + ' L', H(pts.map(mirX).map(W)), colour); };
const mass = (name, right, colour) => hullB(name, right.concat(right.filter(p => p[0]).map(mirX)), colour);   // symmetric hull from right-hand points
const skinE = (rings) => `skin([${rings.map(r => '[' + r.map(P3).join(',') + ']').join(',')}])`;
const skinB = (name, rings, colour, both = false) => { add(name + (both ? ' R' : ''), skinE(rings.map(r => r.map(W))), colour); if (both) add(name + ' L', skinE(rings.map(r => r.map(mirX).map(W))), colour); };
// ring skin around a path [[x,u,row],r px]: a faceted tapered tube (kit.tube), sides-gon rings
const tubeRings = (path, sides) => { const pts = path.map(([p]) => W(p)); return path.map(([, r], i) => { const ax = nrm(sub(pts[Math.min(i + 1, pts.length - 1)], pts[Math.max(i - 1, 0)])); let s = cross(ax, [1, 0, 0]); if (len(s) < .3) s = cross(ax, [0, 1, 0]); s = nrm(s); const n = nrm(cross(ax, s)); const ring = []; for (let k = 0; k < sides; k++) { const a = 2 * Math.PI * (k + .5) / sides; ring.push(add3(pts[i], mul(add3(mul(s, Math.cos(a)), mul(n, Math.sin(a))), r * U))); } return ring; }); };
const tubeB = (name, path, colour, sides, both = false) => { const rg = (pp) => skinE(tubeRings(pp, sides)); add(name + (both ? ' R' : ''), rg(path), colour); if (both) add(name + ' L', rg(path.map(([p, r]) => [mirX(p), r])), colour); };
// crystal / shard: tip + three rings (kit shard_rings), hull. base/tip are sheet points, w in px
const shardPts = (base, tip, w, sides = 6, belly = .38, twist = 0) => { const ax = sub(tip, base), d = nrm(ax); const ref = Math.abs(d[0]) < .85 ? [1, 0, 0] : [0, 1, 0]; const e1 = nrm(cross(d, ref)), e2 = nrm(cross(d, e1)); const pts = [tip]; for (const [fr, rad] of [[0, .42], [belly, 1], [belly + .32, .66]]) { const c = add3(base, mul(ax, fr)); for (let k = 0; k < sides; k++) { const a = 2 * Math.PI * (k + twist) / sides + (fr === belly ? Math.PI / sides : 0); pts.push(add3(c, mul(add3(mul(e1, Math.cos(a)), mul(e2, Math.sin(a))), w * rad / 2))); } } return pts; };
const crystal = (name, base, tip, w, colour, sides = 6, belly = .38, twist = 0) => hullB(name, shardPts(base, tip, w, sides, belly, twist), colour);
// flat double-sided slab on a triangle/polygon of sheet points, thickness in px
const slab = (name, pts, thick, colour, both = false) => { const nn = mul(nrm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))), thick / 2); hullB(name, pts.map(q => add3(q, nn)).concat(pts.map(q => sub(q, nn))), colour, both); };
// torso-style ring: 12-point ellipse (u, rows yt..yb, half width hw)
const ring = (u, yt, yb, hw, n = 12) => { const yc = (yt + yb) / 2, hh = (yb - yt) / 2; const r = []; for (let k = 0; k < n; k++) { const a = 2 * Math.PI * (k + .5) / n; r.push([hw * Math.sin(a), u, yc - hh * Math.cos(a)]); } return r; };
const limbRing = (y, cu, rx, ru, cx, n = 8) => { const r = []; for (let k = 0; k < n; k++) { const a = 2 * Math.PI * (k + .5) / n, s = k % 2 ? 1 : .94; r.push([cx + rx * Math.sin(a) * s, cu - ru * Math.cos(a) * s, y]); } return r; };
const runParts = async () => { const errs = []; for (const [n, e] of parts) { try { await forma.eval(`${n.replace(/[^A-Za-z0-9_]/g, '_')} = ${e}`); } catch (x) { errs.push(n + ': ' + String(x.message).slice(0, 120)); } } return errs; };
// ---- end helpers ----
// ---- scale covering (model.py build_covering + shingles.py blade/wrap), done analytically: Forma has no ray casting, so each seat is
// computed on the same cores as build_01 (torso ellipses, leg ellipses, tail tube, neck ruff) instead of cast from the sheet views.
// Every scale: a closed 6-point faceted blade (root sunk into the body, tip lifted, low centre ridge, 8 triangles), tips pointing down and back
// along the part's own axis. Rows are placed 27-30 px apart; a seat is skipped if another scale lies within 23 px or if it is buried in another core.
const TORSO = [[432, 352, 440, 38], [448, 322, 462, 66], [470, 288, 498, 92], [500, 258, 536, 112], [540, 232, 530, 122], [590, 226, 500, 128], [640, 234, 488, 130], [690, 238, 494, 130], [740, 256, 520, 124], [780, 290, 522, 108], [814, 340, 498, 78], [830, 384, 470, 42]];
const FRONT_LEG = [[430, 528, 52, 64], [500, 528, 50, 60], [545, 524, 47, 54], [590, 520, 44, 48], [625, 514, 43, 46], [648, 510, 45, 48]];
const HIND_LEG = [[440, 735, 62, 74], [500, 725, 60, 66], [545, 716, 55, 60], [590, 722, 49, 52], [625, 727, 46, 48], [648, 724, 48, 50]];
const TAIL_PATH = [[800, 400, 78], [836, 450, 70], [864, 498, 58], [884, 530, 46]];
const RUFF = [[462, 176, 318, 84], [490, 168, 324, 96], [520, 174, 328, 96], [546, 196, 324, 84]];
const CLUB = [0, 910, 566];
const WIDTH = 38, LENGTH = 46, EMBED = 2, RIDGE = .10, LIFT = 1.2, GAP = 23, STEP = 30;
const DOWN_BACK = nrm([0, .45, 1]);                       // sheet space: row grows downward
const tabAt = (T, u) => { if (u <= T[0][0]) return T[0]; for (let i = 0; i < T.length - 1; i++) { const a = T[i], b = T[i + 1]; if (u <= b[0]) { const t = (u - a[0]) / (b[0] - a[0]); return a.map((v, k) => v + (b[k] - v) * t); } } return T[T.length - 1]; };
const legAt = (T, row) => { if (row <= T[0][0]) return T[0]; for (let i = 0; i < T.length - 1; i++) { if (row <= T[i + 1][0]) { const t = (row - T[i][0]) / (T[i + 1][0] - T[i][0]); return T[i].map((v, k) => v + (T[i + 1][k] - v) * t); } } return T[T.length - 1]; };
const inEllipseU = (T, p) => { if (p[1] < T[0][0] || p[1] > T[T.length - 1][0]) return false; const [, yt, yb, hw] = tabAt(T, p[1]), yc = (yt + yb) / 2, hh = (yb - yt) / 2; return (p[0] / hw) ** 2 + ((p[2] - yc) / hh) ** 2 < 1; };
const inLeg = (T, cx, p) => { if (p[2] < T[0][0] || p[2] > T[T.length - 1][0]) return false; const [, cu, rx, ru] = legAt(T, p[2]); return ((p[0] - cx) / rx) ** 2 + ((p[1] - cu) / ru) ** 2 < 1; };
const tailAt = (u) => { for (let i = 0; i < TAIL_PATH.length - 1; i++) { const a = TAIL_PATH[i], b = TAIL_PATH[i + 1]; if (u <= b[0]) { const t = Math.max(0, (u - a[0]) / (b[0] - a[0])); return [a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]; } } const b = TAIL_PATH[3]; return [b[1], b[2]]; };
const inTail = (p) => { if (p[1] < 800 || p[1] > 884) return false; const [row, r] = tailAt(p[1]); return p[0] ** 2 + (p[2] - row) ** 2 < r * r; };
const LEGS = [[FRONT_LEG, 76], [FRONT_LEG, -76], [HIND_LEG, 76], [HIND_LEG, -76]];
const buried = (p, own) => (own !== 'torso' && inEllipseU(TORSO, p)) || (own !== 'ruff' && inEllipseU(RUFF, p)) || (own !== 'tail' && inTail(p)) || LEGS.some(([T, cx], i) => own !== 'leg' + i && inLeg(T, cx, p));
const placed = [], counts = {};
const tone = (row, i, k) => { const band = row < 300 ? ['plate', 'sc_hi'] : row < 430 ? ['sc_hi', 'sc_mid'] : ['sc_mid', 'sc_b']; return band[(i + k) % 2]; };
// one blade at seat p (sheet space), outward normal n, flow direction fl, local radius rad (px) for the root embed
const blade = (label, i, k, p, n, fl, rad, own) => {
  if (placed.some(q => Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]) < GAP)) return;
  if (buried(add3(p, mul(n, 3)), own)) return;
  let d = sub(fl, mul(n, dot(fl, n))); if (len(d) < .15) d = sub(DOWN_BACK, mul(n, dot(DOWN_BACK, n))); if (len(d) < .15) return; d = nrm(d);
  const emb = EMBED + (.42 * LENGTH) ** 2 / (2 * Math.max(rad, 30));
  const root = sub(sub(p, mul(d, .42 * LENGTH)), mul(n, emb)), mid = add3(p, mul(n, LIFT));
  const a = nrm(sub(mid, root)); let nn = sub(n, mul(a, dot(n, a))); if (len(nn) < .3) return; nn = nrm(nn);
  const t = nrm(cross(nn, a)), wide = add3(root, mul(a, .42 * LENGTH));
  hullB(`scale_${label} ${i}-${k}`, [root, add3(wide, mul(t, WIDTH / 2)), sub(wide, mul(t, WIDTH / 2)), add3(root, mul(a, LENGTH)), add3(add3(root, mul(a, .2 * LENGTH)), mul(nn, RIDGE * LENGTH)), add3(add3(root, mul(a, .64 * LENGTH)), mul(nn, RIDGE * LENGTH))], tone(p[2], i, k));
  placed.push(p); counts[label] = (counts[label] || 0) + 1;
};
// rings round an elliptic body: x = hw sin, row = yc - hh cos; angle range +-limit, half-step offset on odd rings
const wrapEllipse = (label, T, own, u0, u1, ustep, limit, accept, flow) => {
  let i = 0;
  for (let u = u0; u <= u1; u += ustep, i++) {
    const [, yt, yb, hw] = tabAt(T, u), yc = (yt + yb) / 2, hh = (yb - yt) / 2, [, t0, b0, h0] = tabAt(T, u - 6), [, t1, b1, h1] = tabAt(T, u + 6);
    const dhw = (h1 - h0) / 12, dhh = ((b1 - t1) - (b0 - t0)) / 24;
    const lim = (typeof limit === 'function' ? limit(u) : limit) * Math.PI / 180, step = STEP / ((hw + hh) / 2); let th = -lim + (i % 2 ? step / 2 : 0), k = 0;
    for (; th <= lim; th += step, k++) {
      const s = Math.sin(th), c = Math.cos(th), p = [hw * s, u, yc - hh * c];
      const n = nrm([s / hw, -(s * s * dhw / hw + c * c * dhh / hh), -c / hh]);
      if (!accept(n, p)) continue;
      if (label === 'torso' && u >= 592 && u <= 662 && p[2] >= 452 && p[2] <= 484) continue;     // pale belly band stays smooth
      blade(label, i, k, p, n, flow, (hw + hh) / 2, own);
    }
  }
};
// chest front stays smooth only inside the pale bib (|x| < 62); the rump's underside is covered too (it shows from behind)
wrapEllipse('torso', TORSO, 'torso', 470, 836, STEP, u => u >= 730 ? 150 : 125, (n, p) => n[1] > -.5 || Math.abs(p[0]) > 62, DOWN_BACK);
// legs: horizontal rings round each leg's own axis, rows 440..628 every 27 px
LEGS.forEach(([T, cx], li) => {
  let i = 0; for (let row = 440; row < 628; row += 27, i++) { const [, cu, rx, ru] = legAt(T, row), r = (rx + ru) / 2, cnt = Math.max(8, Math.round(2 * Math.PI * r / 32));
    for (let j = 0; j < cnt; j++) { const th = 2 * Math.PI * (j + .5 * (i % 2)) / cnt, c = Math.cos(th), s = Math.sin(th);
      blade('leg' + li, i, j, [cx + rx * c, cu + ru * s, row], nrm([c / rx, s / ru, 0]), nrm([0, .12, 1]), r, 'leg' + li); } } });
// tail: rings round the tail's own axis (back and down), tips toward the club
{ let i = 0; for (let q = 0; q < 3; q++) { const a = TAIL_PATH[q], b = TAIL_PATH[q + 1], seg = Math.hypot(b[0] - a[0], b[1] - a[1]);
    for (let s = 13; s < seg; s += 27, i++) { const fr = s / seg, u = a[0] + (b[0] - a[0]) * fr, row = a[1] + (b[1] - a[1]) * fr, r = a[2] + (b[2] - a[2]) * fr;
      const tg = nrm([0, b[0] - a[0], b[1] - a[1]]), e1 = [1, 0, 0], e2 = nrm(cross(tg, e1)), cnt = Math.max(8, Math.round(2 * Math.PI * r / 32));
      for (let j = 0; j < cnt; j++) { const th = 2 * Math.PI * (j + .5 * (i % 2)) / cnt, n = add3(mul(e1, Math.cos(th)), mul(e2, Math.sin(th))), p = add3([0, u, row], mul(n, r));
        if (Math.hypot(p[0] - CLUB[0], p[1] - CLUB[1], p[2] - CLUB[2]) < 62 || Math.abs(dot(tg, n)) >= .6) continue;
        blade('tail', i, j, p, n, tg, r, 'tail'); } } } }
// neck ruff: rings round the ruff, tips back and down the neck
wrapEllipse('ruff', RUFF, 'ruff', 470, 548, 27, 120, n => n[1] > -.6, nrm([0, .75, 1]));
// last, rows straight down the back (fills the seam where the rump meets the tail root and the top between rings)
for (let i = 0, u = 470; u <= 866; u += 27, i++) for (let j = -3; j <= 3; j++) { const x = (j + .5 * (i % 2)) * 30; let row = null, own = null, n = null;
  if (u <= 830) { const [, yt, yb, hw] = tabAt(TORSO, u), yc = (yt + yb) / 2, hh = (yb - yt) / 2, q = 1 - (x / hw) ** 2; if (q > 0) { row = yc - hh * Math.sqrt(q); own = 'torso'; n = nrm([x / hw ** 2, 0, -Math.sqrt(q) / hh]); } }
  if (u >= 800 && u <= 884) { const [tr, r] = tailAt(u); if (Math.abs(x) < r) { const tt = tr - Math.sqrt(r * r - x * x); if (row === null || tt < row) { row = tt; own = 'tail'; n = nrm([x, 0, -Math.sqrt(r * r - x * x)]); } } }
  if (row !== null && n[2] < -.3) blade('back', i, j + 3, [x, u, row], n, DOWN_BACK, 110, own); }
// face ruff (fix by eye: the reference head is framed by dark plates behind the cheeks and brow; the Blender build only had the neck ruff)
for (const sg of [1, -1]) [[56, 450, 232, .2], [60, 466, 252, .3], [56, 452, 272, .2], [46, 476, 204, .1], [62, 482, 266, .35], [30, 470, 192, 0]].forEach(([x, u, row, o], k) => { const n = nrm([sg * (1 - o), -.1, -.2 + o * .5]); blade('face', k, sg + 1, [sg * x, u, row], n, nrm([sg * .5, .8, .5]), 40, 'ruff'); });
const errs = await runParts();
return { parts: parts.length, counts, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
