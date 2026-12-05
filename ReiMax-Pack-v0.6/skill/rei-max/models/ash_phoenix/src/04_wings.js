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
