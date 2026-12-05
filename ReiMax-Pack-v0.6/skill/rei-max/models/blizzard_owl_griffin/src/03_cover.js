// HEAD Blizzard Owl-Griffin COVERING: chest bib lobes, neck ruff, back mantle shingles, scapulars, belly + haunch fur. RUN ORDER 3 of 5 (run after build_01 and build_02).
// HEAD Source: dragon_method/model/owl_cover.py. Lobes/blades are rooted on the body by a ray hit against the rings of build_01 (the same body data is pasted below, only to rebuild that surface; no body solid is added here).
// HEAD Thick only where the sheet bulges: bib and ruff are fluffy lobes (hem 0.15-0.17 x length), mantle thin shingles, belly/haunch a few thin locks.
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
