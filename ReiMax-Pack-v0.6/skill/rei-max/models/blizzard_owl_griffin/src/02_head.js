// HEAD Blizzard Owl-Griffin HEAD. RUN ORDER 2 of 5 (adds to the scene; run after build_01).
// HEAD Source: dragon_method/model/owl_head.py (traces of the head close-up + side view). Cranium, scalloped ruff ring (18 segments), disc plates, cheeks, facial ridge, hooked beak,
// HEAD deep eyes (dark socket, iris, pupil), 3 brow crests a side, 5 crown tufts. All parts are named head_*. Colours: face white, rim shade white, crests and beak mid blue, iris cyan.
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
