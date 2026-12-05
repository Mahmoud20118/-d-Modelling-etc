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
