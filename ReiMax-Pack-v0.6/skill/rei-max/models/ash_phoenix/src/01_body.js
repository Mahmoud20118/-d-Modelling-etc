await forma.reset();
// ---- BODY: neck, chest, waist, hips masses, gold chest plate, layered chevron feather rows all round (ap_body.py) ----
// Widths from the traced outlines: chest depth 440-545 at row 340, hip width +-87, neck +-46 (about every 20 rows).
const NECK = [[196, 500, 42, 46], [232, 504, 52, 54], [268, 512, 62, 64], [300, 524, 70, 74]];   // [row, centre s, half dx, half ds]
const CHEST = [[262, 512, 66, 66], [292, 526, 80, 86], [330, 543, 86, 100], [372, 562, 88, 96], [410, 582, 84, 98], [436, 600, 70, 80]];
const WAIST = [[392, 590, 86, 90], [420, 598, 84, 82], [446, 606, 72, 70]];
const HIPS = [[400, 596, 84, 82], [430, 602, 82, 74], [452, 610, 62, 56]];
const AXIS = [[200, 500], [262, 514], [330, 543], [410, 578], [450, 604], [500, 618]];           // body axis (row -> s) the feather rays aim at
for (const [n, tab] of [['neck', NECK], ['chest', CHEST], ['waist', WAIST], ['hips', HIPS]]) skinS('body_' + n, tab.map(([r, cs, hx, hs]) => octagon(r, 0, cs, hx, hs)), 'ash_dark');
// gold diamond plate with dark rim and stud (front trace: top r 297, sides dx +-40 at r 327, bottom r 367)
hullS('body_chest plate', [[0, 432, 296], [40, 440, 328], [0, 436, 366], [-40, 440, 328], [0, 424, 330]], 'gold_light');
hullS('body_chest plate rim', [[0, 438, 290], [46, 450, 328], [0, 446, 374], [-46, 450, 328], [0, 432, 330]], 'ash_dark');
hullS('body_chest stud', [[-11, 0], [-5.5, 10], [5.5, 10], [11, 0], [5.5, -10], [-5.5, -10]].flatMap(([dx, dr]) => [428, 417].map(s => [dx, s, 332 + dr])), 'gold');
// ---- chevron rows: each row is a downward V on the front and the back (R-015), 22 px steps, feathers overlap the row below ----
const K_V = 1.3, V_FLAT = 75, ROW0 = 262, ROW_STEP = 22, ROW_LAST = 504;
const ROW_TONES = ['ash', 'ash_warm', 'ash_dark', 'ash_warm'];
const ORANGE = { 328: ['fire_deep', 118], 350: ['fire_deep', 118], 372: ['fire', 118], 394: ['fire', 118], 460: ['fire', 42] };
const rise = (th) => { const x = Math.min(Math.abs(th), 180 - Math.abs(th)); return K_V * Math.min(x, V_FLAT) + .3 * Math.max(0, x - V_FLAT); };
const rowColour = (k, r0, th) => { const t = ORANGE[r0]; if (t && Math.abs(th) <= t[1]) return t[0]; if (r0 === ROW0 && Math.abs(th) < 22) return 'fire'; return ROW_TONES[k % 4]; };
const underPlate = (th, r, length = 34, half = 20) => { if (Math.abs(th) > 60) return false; const dx = 90 * Math.sin(Math.abs(th) * Math.PI / 180), inside = (x, rr) => Math.abs(x) / 40 + Math.abs(rr - 331) / 35 <= 1;
  return inside(dx + half * .8, r + length * .4) && inside(dx - half * .8, r + length * .4) && inside(dx, r) && inside(dx, r + length); };
const TREE = rowsSolid([NECK, CHEST, WAIST, HIPS]);
const tab2 = (tab, r) => lerpTab(tab.map(([a, b]) => [a, b]), r);
let made = 0, tried = 0;
for (let k = 0, r0 = ROW0; r0 <= ROW_LAST; k++, r0 += ROW_STEP) { const steps = r0 > 280 ? 18 : 14;
  for (let j = 0; j < steps; j++) { const th = -180 + (j + (k % 2 ? .5 : 0)) * 360 / steps, r = r0 - rise(th);
    if (r < 204 || r > 470 || underPlate(th, r)) continue; if (Math.abs(th) < 90 && r > 452 && Math.abs(th) > 30) continue;
    const width = tab2([[210, 34], [262, 40], [330, 48], [440, 46], [470, 40]], r), length = tab2([[210, 28], [262, 32], [330, 36], [470, 34]], r); tried++;
    if (lay(TREE, 'body_feather', th, r, length, width, rowColour(k, r0, th), { centre: (row) => [0, lerpTab(AXIS, row)], rowOf: (t) => r0 - rise(t) })) made++; } }
const res = await runParts(); res.feathersMade = made; res.feathersTried = tried; return res;
