// Avalanche Drake 3/4: DORSAL CRYSTALS (5 + 5 side blades), TAIL CLUB (ball + shards), WINGS (arm, 4 finger bones, 8 membrane slabs per wing). Run AFTER build_02 (appends).
// Source: model.py build_crystals(), build_tail_club(), build_wings() with the same numbers (DORSAL, CLUB, A/W/tips).
// Result: 48 parts, ~970 tris, 0 errors. Known gaps: membrane slabs are flat triangles (each 8 tris), not one scalloped skin; wings are held half open as in Blender, the sheet's wings sit higher and fold closer to the body; club shards are fewer than the sheet's crystal cluster.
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
// ---- dorsal crystals, tail club, wings (model.py build_crystals / build_tail_club / build_wings) ----
const DORSAL = [[[569, 214], [603, 150], 64], [[625, 242], [664, 180], 68], [[679, 268], [720, 214], 64], [[732, 290], [766, 250], 58], [[775, 328], [812, 284], 50]];
DORSAL.forEach(([[bu, by], [tu, ty], w], i) => {
  crystal(`crystal_dorsal ${i}`, [0, bu - 2, by + 36], [0, tu, ty], w, i % 2 ? 'cry_b' : 'cry_a', 6, .4);
  crystal(`crystal_dorsal side ${i}`, [0, bu + 16, by + 36], [0, tu + 8, ty + 24], w * .55, 'cry_c', 5, .4);
});
// club: a 16-point ball with outward shards (the shards that point back up the tail are skipped)
const CLUB = [0, 910, 566], ball = [];
for (let k = 0; k < 16; k++) { const th = Math.acos(1 - 2 * (k + .5) / 16), ph = Math.PI * (1 + Math.sqrt(5)) * k; ball.push([CLUB[0] + 52 * Math.sin(th) * Math.cos(ph), CLUB[1] + 56 * Math.sin(th) * Math.sin(ph), CLUB[2] - 54 * Math.cos(th)]); }
hullB('tail_club core', ball, 'cry_c');
{ const tones = ['cry_a', 'cry_b', 'cry_d', 'cry_a', 'cry_c'], intoTail = [0, -.64, -.77]; let n = 0;
  for (let k = 0; k < 16; k++) { const th = Math.acos(1 - 2 * (k + .5) / 16), ph = Math.PI * (1 + Math.sqrt(5)) * k + .6; const d = [Math.sin(th) * Math.cos(ph) * .9, Math.sin(th) * Math.sin(ph), -Math.cos(th)];
    if (dot(nrm(d), intoTail) > .5) continue;
    const base = add3(CLUB, mul(d, 36)), tip = add3(CLUB, mul(d, 80 + 12 * ((k * 7) % 5) / 4));
    crystal(`tail_club shard ${n}`, base, tip, 50 + 3 * (k % 4), tones[k % 5], 5, .38, (k % 3) / 3); n++; } }
// wings: arm to a wrist, leading finger, three more finger bones, flat double-sided membrane panels (held half open)
const A = [62, 566, 292], Wr = [104, 572, 262], T = [[160, 588, 436], [188, 650, 420], [208, 714, 398], [214, 778, 366]];
tubeB('wing_arm', [[A, 10], [Wr, 8.5]], 'bone', 6, true);
tubeB('wing_leading finger', [[Wr, 8.5], [add3(lerp(Wr, T[3], .5), [0, 0, -6]), 6], [T[3], 2.5]], 'bone', 6, true);
for (let k = 0; k < 3; k++) tubeB(`wing_finger ${k}`, [[Wr, 5.5], [T[k], 2.2]], 'bone', 5, true);
slab('wing_root panel', [A, Wr, T[0]], 7, 'wing_b', true);
slab('wing_inner bay', [A, T[0], [116, 612, 408]], 7, 'wing', true);
for (let k = 0; k < 3; k++) { const notch = add3(lerp(lerp(T[k], T[k + 1], .5), Wr, .14), [-5, 0, 0]);
  slab(`wing_panel ${k}`, [Wr, T[k], notch], 7, k % 2 ? 'wing_b' : 'wing', true);
  slab(`wing_panel ${k}b`, [Wr, notch, T[k + 1]], 7, k % 2 ? 'wing' : 'wing_b', true); }
const errs = await runParts();
return { parts: parts.length, errs, tris: String(await forma.inspect('tris')).split('\n')[0] };
