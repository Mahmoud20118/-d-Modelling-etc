// ---- body ring data shared by build_01 (builds the solids) and build_03 (only needs their surfaces for covering roots) ----
// Source: Creatures/Blizzard Owl-Griffin/dragon_method/model/owl_body.py + owl_legs.py (numbers read off the traced sheet, 1 unit = 1 sheet pixel).
const BREAST_SHAPE = [[0, .35], [.1, .66], [.3, .92], [.5, .98], [.7, 1.0], [.88, .95], [1.0, .55]];
const BREAST_ROWS = [[140, 165, 298, 68], [170, 158, 312, 78], [205, 154, 316, 84], [240, 157, 316, 84], [270, 176, 313, 79], [298, 200, 307, 66], [322, 234, 298, 40]];
const WAIST_SHAPE = [[0, .42], [.15, .8], [.35, .97], [.55, 1.0], [.75, .94], [.9, .75], [1.0, .4]];
const WAIST_ROWS = [[40, 152, 278, 64], [70, 160, 272, 60], [100, 168, 270, 57], [130, 164, 276, 60], [160, 158, 292, 70]];
const PELVIS_SHAPE = [[0, .5], [.2, .85], [.45, 1.0], [.7, .95], [.88, .75], [1.0, .35]];
const PELVIS_ROWS = [[-58, 186, 238, 30], [-40, 160, 262, 48], [-12, 148, 280, 56], [18, 146, 282, 58], [48, 150, 277, 62]];
const CROUP = [[[0, -10, 240], 50, 48], [[0, -8, 266], 46, 44], [[0, -5, 284], 32, 32], [[0, -3, 291], 12, 12]];
const SHOULDER = [[[72, 200, 205], 18, 30], [[76, 196, 232], 26, 46], [[75, 192, 265], 27, 52], [[68, 186, 298], 24, 46], [[55, 180, 322], 16, 30], [[45, 178, 334], 7, 14]];
const HAUNCH = [[[54, 18, 118], 26, 40], [[56, 14, 138], 40, 62], [[58, 10, 168], 46, 74], [[58, 8, 205], 47, 76], [[56, 4, 240], 43, 66], [[57, 0, 262], 35, 46], [[60, -4, 277], 14, 22]];
const NECK = [[[0, 200, 285], 70, 72], [[0, 210, 325], 64, 66], [[0, 220, 365], 61, 62], [[0, 230, 405], 58, 60], [[0, 240, 440], 52, 52], [[0, 252, 470], 44, 36]];
const THROAT = [[-44, 300, 366], [44, 300, 366], [-58, 282, 328], [58, 282, 328], [0, 326, 352], [0, 322, 316], [-34, 306, 298], [34, 306, 298], [0, 290, 290], [0, 268, 360], [-50, 258, 322], [50, 258, 322], [0, 258, 296]];
const TAIL = [[[0, -18, 268], 20], [[0, -40, 240], 19], [[0, -58, 206], 16], [[0, -76, 178], 14], [[0, -96, 156], 13]];
// legs: [start, end, half_x per ring, half_d per ring] for the +x (left) side; rings at shares -.08 .22 .5 .78 1.06
const FRONT = { upper: [[55, 228, 258], [56, 195, 132], [34, 40, 43, 43, 39], [44, 57, 58, 52, 42]], forearm: [[56, 200, 132], [60, 235, 60], [40, 42, 40, 37, 34], [46, 55, 57, 50, 40]] };
const HIND = { gaskin: [[56, 80, 162], [59, -36, 92], [36, 41, 42, 41, 40], [22, 28, 28, 25, 23]], metatarsus: [[61, -30, 100], [63, -10, 40], [40, 45, 47, 47, 44], [30, 40, 43, 43, 36]] };
const SIDES = [[1, 'L'], [-1, 'R']];
const mirX = (p, s) => [s * p[0], p[1], p[2]];
// emit(name, rings, colour): the caller either builds the solid (build_01) or only registers its surface (build_03)
const bodyRings = (emit) => {
  const sec = (rows, shape) => rows.map(([d, fl, ro, h]) => section(d, shape, fl, ro, h));
  emit('torso_breast', sec(BREAST_ROWS, BREAST_SHAPE), 'white');
  emit('torso_waist', sec(WAIST_ROWS, WAIST_SHAPE), 'white');
  emit('torso_pelvis', sec(PELVIS_ROWS, PELVIS_SHAPE), 'white');
  emit('torso_croup', CROUP.map(([c, hx, hd]) => ring(c, hx, hd, 8)), 'white_lit');
  for (const [s, t] of SIDES) {
    emit(`torso_shoulder_${t}`, SHOULDER.map(([c, hx, hd]) => ring(mirX(c, s), hx, hd, 8)), 'white');
    emit(`torso_haunch_${t}`, HAUNCH.map(([c, hx, hd]) => ring(mirX(c, s), hx, hd, 8)), 'white');
  }
  emit('neck_core', NECK.map(([c, hx, hd]) => ring(c, hx, hd, 10)), 'white_mid');
  emit('torso_tailstem', tubeRings(TAIL, 8), 'white');
  for (const [s, t] of SIDES) {
    for (const [nm, spec] of [['upper_arm', FRONT.upper], ['forearm', FRONT.forearm]]) emit(`leg_front_${t}_${nm}`, segmentRings(mirX(spec[0], s), mirX(spec[1], s), spec[2], spec[3], 8), 'white_mid');
    for (const [nm, spec] of [['gaskin', HIND.gaskin], ['metatarsus', HIND.metatarsus]]) emit(`leg_hind_${t}_${nm}`, segmentRings(mirX(spec[0], s), mirX(spec[1], s), spec[2], spec[3], 8), 'white_mid');
  }
};
