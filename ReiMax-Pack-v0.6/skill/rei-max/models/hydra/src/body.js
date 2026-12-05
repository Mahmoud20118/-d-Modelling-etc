// ---- BODY: hips, belly, chest masses, chest chevrons, belly plates, back spikes (hydra_body.py + hydra_details.py) ----
const HIPS = [[-48, 40, 245, 190], [-12, 80, 280, 162], [40, 86, 292, 156], [82, 70, 285, 165]];   // d, half width, top, bottom
const BELLY = [[55, 76, 286, 160], [115, 84, 304, 140], [185, 94, 322, 134]];
const CHEST = [[155, 98, 320, 138], [230, 122, 348, 118], [300, 112, 338, 112], [345, 82, 305, 140], [372, 42, 262, 185]];
const BACK_SPIKES = [[285, 340], [235, 346], [180, 318], [130, 305], [80, 290], [30, 288], [-20, 272]];
const BELLY_RIDGES = [-18, 30, 78, 128, 178];
// nine corners across the body: keeled belly, wide shoulders, flat back
const section = (d, half, top, bottom) => { const t = top - bottom; return [[half * .38, d, top], [half * .82, d, top - t * .16], [half, d, bottom + t * .48], [half * .66, d, bottom + t * .1], [0, d, bottom], [-half * .66, d, bottom + t * .1], [-half, d, bottom + t * .48], [-half * .82, d, top - t * .16], [-half * .38, d, top]]; };
skinP('body_hips', HIPS.map(r => section(...r)), 'red'); skinP('body_belly', BELLY.map(r => section(...r)), 'red'); skinP('body_chest', CHEST.map(r => section(...r)), 'red');
[[272, 205, 80, 354], [224, 160, 92, 346], [174, 112, 70, 328]].forEach(([top, point, half, d], i) => { const sh = top - 22;
  hullP(`body_chest plate ${i + 1}`, [[0, d + 26, top - 18], [0, d + 18, point], [half, d - 8, sh + 14], [-half, d - 8, sh + 14], [half * .6, d - 16, point + 30], [-half * .6, d - 16, point + 30], [0, d - 20, top], [0, d - 30, point + 6]], 'red_light'); });
BACK_SPIKES.forEach(([d, h], i) => spikeP(`body_back spike ${i + 1}`, [0, d + 6, h - 9], [0, d - 30, h + 27], 34, 12, 'red_dark'));
const sectionAt = (table, d) => { for (let i = 0; i < table.length - 1; i++) { const [d0, h0, , b0] = table[i], [d1, h1, , b1] = table[i + 1]; if (d0 <= d && d <= d1) { const s = (d - d0) / (d1 - d0); return [h0 + (h1 - h0) * s, b0 + (b1 - b0) * s]; } } throw new Error('station ' + d); };
BELLY_RIDGES.forEach((d, i) => { const [half, bottom] = sectionAt(d < 55 ? HIPS : BELLY, d), w = half * .6;
  hullP(`body_belly plate ${i + 1}`, [[w, d + 12, bottom + 6], [-w, d + 12, bottom + 6], [w, d - 20, bottom + 6], [-w, d - 20, bottom + 6], [0, d + 26, bottom - 5], [0, d - 16, bottom - 8], [0, d, bottom + 16]], 'red_light'); });
