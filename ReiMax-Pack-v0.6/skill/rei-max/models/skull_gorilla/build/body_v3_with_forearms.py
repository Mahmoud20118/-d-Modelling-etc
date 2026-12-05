"""Skull Gorilla body, S2 grey shape, v3: measured ring stations (Gorilla King method) + sculpted muscle.
 * trunk = chest / waist / hips skins through vertical slices (s, top, bottom, half); limbs = one skin per limb through
   horizontal rings (row, front, back, inner, outer) read off the gridded crops (trace/g_*.png);
 * muscle is sculpted as raised, chiselled masses ROOTED in the torso with real dark grooves between them: two
   pec masses with a crest and a sternum groove, a 3-row ab block grid with a centre groove, obliques, a pelvic V,
   deltoid caps, knee caps and shin plates;
 * the raised arm is a bent arm: thick upper arm with a biceps/elbow bulge, a forearm leaning IN toward the head
   (sheet: outer edge x 15 at row 195 to x 50 at row 150), wrist under a sculpted fist (back of hand + 2 rows of
   finger blocks).
Right half, both=True. Six limbs as drawn: 2 raised arms, 2 big front legs (4 toes), 2 smaller hind legs (3 toes)."""
from common import at, box, kit, limb_ring, skin_rings, trunk_ring

G = '03 body'

# trunk slices: (s, top row, bottom row, half dx)
CHEST = [(498, 238, 372, 70), (530, 216, 394, 96), (580, 196, 402, 104), (640, 206, 396, 100), (690, 262, 392, 84)]
WAIST = [(552, 340, 402, 54), (614, 330, 398, 56), (676, 352, 400, 60)]
HIPS = [(648, 304, 422, 66), (700, 322, 432, 72), (736, 362, 430, 58)]
NECK = [(470, 200, 296, 48), (520, 188, 300, 64), (580, 186, 300, 82)]
# raised arm: bottom to top (row, front, back, inner, outer); armpit pinch row 262, elbow bulge row 195, wrist row 150
ARM = [(335, 500, 655, 62, 170), (305, 506, 660, 66, 170), (282, 520, 652, 74, 160), (262, 530, 645, 80, 154),
       (240, 536, 636, 100, 166), (212, 542, 626, 106, 184), (195, 546, 622, 110, 187), (180, 548, 618, 114, 184),
       (165, 550, 612, 112, 172), (150, 552, 606, 110, 152)]
# fist: back of the hand + two rows of finger blocks facing the front (sheet: x 57-125, rows 100-158, 2 x 3 blocks)
HAND = dict(dx0=80, dx1=142, s0=502, s1=560, r0=104, r1=158)
KNUCKLES = [(82, 101, 104, 130), (103, 121, 104, 130), (123, 141, 106, 130)]         # top row (dx0, dx1, r0, r1)
FINGERS = [(86, 104, 132, 154), (106, 124, 132, 154), (126, 142, 134, 154)]          # curled row
# big front leg: thigh -> knee -> shin, last ring sinks into the foot
FLEG = [(335, 490, 580, 85, 178), (352, 488, 580, 84, 180), (372, 476, 584, 82, 184), (396, 468, 580, 78, 186),
        (420, 465, 562, 80, 182), (440, 466, 548, 84, 174), (457, 468, 545, 84, 166), (480, 470, 546, 84, 164)]
FFOOT = dict(dx0=77, dx1=173, s0=512, s1=562, r0=468, r1=505)
FTOE_X = [(77 + 24 * i, 77 + 24 * i + 21) for i in range(4)]
HLEG = [(373, 655, 730, 22, 66), (380, 632, 745, 18, 74), (410, 633, 740, 16, 78), (430, 632, 733, 15, 78),
        (450, 640, 725, 15, 76), (470, 656, 712, 15, 72), (486, 662, 706, 17, 66), (500, 664, 708, 18, 66)]
HFOOT = dict(dx0=24, dx1=76, s0=662, s1=724, r0=488, r1=507)
HTOE_X = [(24 + 18 * i, 24 + 18 * i + 15.5) for i in range(3)]
# sculpted torso muscle (dx, s, row). Torso front is about s 498 on the chest, 512 at row 380, 530 at row 395.
PEC_RIM = [(6, 494, 298), (40, 488, 292), (78, 498, 296), (92, 510, 320), (80, 514, 342), (40, 508, 352), (8, 502, 352)]
PEC_CREST = [(24, 474, 316), (62, 478, 320), (44, 476, 340)]                          # the front ridge of each pec
ABS = [(6, 52, 348, 366, 484), (6, 48, 369, 386, 492), (6, 42, 389, 404, 508)]       # (dx0, dx1, row0, row1, front s)
OBLIQUE = [(56, 498, 344), (70, 504, 346), (52, 520, 404), (38, 520, 404)]
PELVIC_V = [(40, 534, 406), (6, 546, 430), (6, 578, 430), (40, 566, 406)]
DELTOID = [(112, 520, 250), (150, 540, 246), (176, 560, 262), (176, 600, 290), (140, 520, 292), (112, 560, 300)]


def hullp(name: str, pts: list, colour: str, both: bool = True) -> None:
    kit.hull(name, [at(*p) for p in pts], colour, G, both=both)


def pec() -> None:
    back = [(x, s + 26, r) for x, s, r in PEC_RIM]
    hullp('pec', PEC_RIM + PEC_CREST + back, 'slate_light')
    hullp('pec_shadow', [(x, s + 8, r + 3) for x, s, r in PEC_RIM] + [(10, 516, 356), (50, 524, 356)], 'slate_dark')


def abdomen() -> None:
    for i, (x0, x1, r0, r1, sf) in enumerate(ABS):
        box(f'abs{i}', x0, x1, sf, sf + 30, r0, r1, 'slate_light', G, both=True, bevel=.42)
    hullp('oblique', OBLIQUE + [(x + 2, s + 22, r) for x, s, r in OBLIQUE], 'slate')
    hullp('pelvic_v', PELVIC_V + [(x, s + 14, r + 4) for x, s, r in PELVIC_V], 'slate_light')


def build() -> None:
    skin_rings('neck', [trunk_ring(*st) for st in NECK], 'slate', G)
    skin_rings('chest', [trunk_ring(*st) for st in CHEST], 'slate', G)
    skin_rings('waist', [trunk_ring(*st) for st in WAIST], 'slate_dark', G)
    skin_rings('hips', [trunk_ring(*st) for st in HIPS], 'slate_dark', G)
    pec()
    abdomen()
    skin_rings('arm', [limb_ring(*r) for r in ARM], 'slate', G, both=True)
    hullp('deltoid', DELTOID + [(x - 8, s + 20, r) for x, s, r in DELTOID], 'slate_light')
    box('hand', **HAND, colour='bone', group=G, both=True, bevel=.2)
    for i, (x0, x1, r0, r1) in enumerate(KNUCKLES):
        box(f'knuckle{i}', x0, x1, 484, 508, r0, r1, 'bone_light', G, both=True, bevel=.38)
    for i, (x0, x1, r0, r1) in enumerate(FINGERS):
        box(f'finger{i}', x0, x1, 488, 506, r0, r1, 'bone', G, both=True, bevel=.45)
    skin_rings('leg_f', [limb_ring(*r) for r in FLEG], 'slate', G, both=True)
    hullp('knee_f', [(100, 462, 400), (160, 462, 400), (170, 466, 420), (90, 466, 420), (100, 480, 392), (160, 480, 392)],
          'slate_light', both=False)
    box('heel_f', **FFOOT, colour='bone_dark', group=G, both=True, bevel=.25)
    for i, (x0, x1) in enumerate(FTOE_X):
        box(f'toe_f{i}', x0, x1, 452, 516, 462, 507, 'bone', G, both=True, bevel=.3)
    skin_rings('leg_h', [limb_ring(*r) for r in HLEG], 'slate_dark', G, both=True)
    box('heel_h', **HFOOT, colour='bone_dark', group=G, both=True, bevel=.25)
    for i, (x0, x1) in enumerate(HTOE_X):
        box(f'toe_h{i}', x0, x1, 636, 668, 490, 507, 'bone', G, both=True, bevel=.35)
