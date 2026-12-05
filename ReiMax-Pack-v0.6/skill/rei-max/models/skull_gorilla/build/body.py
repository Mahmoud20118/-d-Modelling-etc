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
import math

from common import at, box, kit, limb_ring, skin_rings, trunk_ring
from sculpt import build_torso, refine, round_top, swell

G = '03 body'

# trunk slices: (s, top row, bottom row, half dx)
CHEST = [(498, 238, 372, 70), (530, 216, 394, 96), (580, 196, 402, 104), (640, 206, 396, 100), (690, 262, 392, 84)]
WAIST = [(552, 340, 402, 54), (614, 330, 398, 56), (676, 352, 400, 60)]
HIPS = [(648, 304, 422, 66), (700, 322, 432, 72), (736, 362, 430, 58)]
NECK = [(470, 200, 296, 48), (520, 188, 300, 64), (580, 186, 300, 82)]
# raised arm: bottom to top (row, front, back, inner, outer); armpit pinch row 262, elbow bulge row 195, wrist row 150
ARM = [(335, 500, 655, 62, 170), (305, 506, 660, 66, 170), (282, 520, 652, 74, 160), (262, 530, 645, 80, 154),
       (240, 536, 636, 100, 166), (212, 542, 626, 106, 184), (195, 546, 622, 110, 187), (180, 548, 618, 114, 184),
       (165, 550, 612, 112, 172), (150, 552, 606, 110, 152)]   # forearm leans in toward the head and ends at the wrist (row 150)
# fist (sheet: a round clenched fist, rows 100-158): back of the hand + a row of 4 knuckle blocks on top + 4 curled finger
# blocks in front + a thumb across the fingers. (dx0, dx1, r0, r1) per block; bevel is high so every block reads rounded.
FIST_BEVEL = .55
HAND_C, HAND_AXES, HAND_ROWS, HAND_N = (131, 580, 132), (34, 30, 26), (108, 114, 124, 140, 150, 156), 12   # back of hand: an egg centred on the wrist (dx, s, row)
KNUCKLES = [(97 + 17 * i, 97 + 17 * i + 18, (106, 100, 100, 106)[i], 130) for i in range(4)]   # top row, middle two stand taller; blocks touch
FINGERS = [(98 + 16.5 * i, 98 + 16.5 * i + 17.5, 128, 157) for i in range(4)]                   # curled row in front, touching
THUMB = (100, 164, 130, 144)                                                                  # (dx0, dx1, r0, r1): lies across the finger fronts
FIST_S = dict(knuckle=(550, 580), finger=(544, 572), thumb=(537, 553))                       # (front s, back s) of each row
# big front leg: thigh -> knee -> shin, last ring sinks into the foot
FLEG = [(335, 490, 580, 85, 178), (352, 488, 580, 84, 180), (372, 476, 584, 82, 184), (396, 468, 580, 78, 186),
        (420, 465, 562, 80, 182), (440, 466, 548, 84, 174), (457, 468, 545, 84, 166), (480, 470, 546, 84, 164)]
FFOOT = dict(dx0=77, dx1=173, s0=488, s1=556, r0=468, r1=505)
FTOE_X = [(77 + 24 * i, 77 + 24 * i + 23) for i in range(4)]            # fat toes, 1 px gap: the sheet's toes are chunky blocks
FTOE_FRONT, FTOE_BACK, FTOE_TOP = [462, 452, 452, 462], 494, [470, 458, 458, 470]   # stubby near-square toes (the sheet's), not long sticks       # per toe: front s and top row (the middle toes lead and stand tallest)
FOOT_BEVEL = .55
FINSTEP = [(84, 470, 478), (164, 470, 478), (84, 546, 478), (164, 546, 478),
           (80, 462, 496), (170, 462, 496), (80, 550, 496), (170, 550, 496)]   # (dx, s, row) ankle -> instep joining the leg to the toes
HLEG = [(373, 655, 730, 22, 66), (380, 632, 745, 18, 74), (410, 633, 740, 16, 78), (430, 632, 733, 15, 78),
        (450, 640, 725, 15, 76), (470, 656, 712, 15, 72), (486, 662, 706, 17, 66), (500, 664, 708, 18, 66)]
HFOOT = dict(dx0=24, dx1=76, s0=662, s1=724, r0=481, r1=507)
HTOE_X = [(24 + 18 * i, 24 + 18 * i + 17) for i in range(3)]
HTOE_TOP = [490, 482, 490]                                                # per toe top row: the middle toe is the tallest
HINSTEP = [(22, 664, 492), (70, 664, 492), (22, 724, 492), (70, 724, 492),
           (20, 660, 504), (76, 660, 504), (20, 728, 504), (76, 728, 504)]   # instep under the hind leg
# sculpted torso muscle (dx, s, row). Torso front is about s 498 on the chest, 512 at row 380, 530 at row 395.
PEC_RIM = [(6, 494, 298), (40, 488, 292), (78, 498, 296), (92, 510, 320), (80, 514, 342), (40, 508, 352), (8, 502, 352)]
PEC_CREST = [(24, 474, 316), (62, 478, 320), (44, 476, 340)]                          # the front ridge of each pec
ABS = [(6, 52, 348, 366, 484), (6, 48, 369, 386, 492), (6, 42, 389, 404, 508)]       # (dx0, dx1, row0, row1, front s)
OBLIQUE = [(56, 498, 344), (70, 504, 346), (52, 520, 404), (38, 520, 404)]
PELVIC_V = [(40, 534, 406), (6, 546, 430), (6, 578, 430), (40, 566, 406)]
DELTOID = [(112, 520, 250), (150, 540, 246), (176, 560, 262), (176, 600, 290), (140, 520, 292), (112, 560, 300)]


# Gorilla King style chest slab and belly patch (dx, s, row): front plate ~12 px proud of the chest, rooted at s 520+
CHEST_SLAB = [(6, 486, 288), (42, 482, 284), (80, 492, 292), (92, 500, 322), (66, 490, 346), (8, 488, 352),
              (6, 524, 288), (80, 526, 292), (92, 526, 322), (66, 524, 346), (8, 524, 352)]
BELLY_PATCH = [(0, 492, 356), (48, 498, 360), (54, 508, 386), (32, 522, 406), (0, 530, 410),
               (0, 540, 356), (48, 540, 360), (54, 544, 386), (32, 546, 406)]


# blend wings: lower, mid-tone steps that carry the slab / patch down onto the flanks (stepped transition, no cliff edge)
CHEST_WRAP = [(70, 494, 298), (102, 504, 306), (114, 518, 328), (98, 520, 354), (66, 500, 348),
              (70, 530, 298), (102, 530, 306), (114, 530, 328), (98, 530, 354), (66, 530, 348)]
BELLY_WRAP = [(44, 502, 362), (64, 516, 374), (62, 532, 400), (38, 538, 412), (46, 512, 384),
              (44, 546, 362), (64, 548, 374), (62, 548, 400), (38, 548, 412)]


def hullp(name: str, pts: list, colour: str, both: bool = True) -> None:
    kit.hull(name, [at(*p) for p in pts], colour, G, both=both)


def fist() -> None:
    """clenched fist on the wrist: back of hand, 4 knuckle blocks on top, 4 curled finger blocks in front, thumb across"""
    pts = []
    for row in HAND_ROWS:
        k = math.sqrt(max(0.0, 1 - ((row - HAND_C[2]) / HAND_AXES[2]) ** 2))
        for n in range(HAND_N):
            a = math.radians(180 / HAND_N + 360 / HAND_N * n)
            pts.append(at(HAND_C[0] + HAND_AXES[0] * k * math.cos(a), HAND_C[1] + HAND_AXES[1] * k * math.sin(a), row))
    kit.hull('hand', pts, 'bone', G, both=True)
    for i, (x0, x1, r0, r1) in enumerate(KNUCKLES):
        box(f'knuckle{i}', x0, x1, *FIST_S['knuckle'], r0, r1, 'bone_light', G, both=True, bevel=FIST_BEVEL)
    for i, (x0, x1, r0, r1) in enumerate(FINGERS):
        box(f'finger{i}', x0, x1, *FIST_S['finger'], r0, r1, 'bone', G, both=True, bevel=FIST_BEVEL)
    x0, x1, r0, r1 = THUMB
    box('thumb', x0, x1, *FIST_S['thumb'], r0, r1, 'bone_dark', G, both=True, bevel=FIST_BEVEL)


def build() -> None:
    skin_rings('neck', [trunk_ring(*st) for st in NECK], 'slate', G)
    skin_rings('chest', [trunk_ring(*st) for st in CHEST], 'slate', G)       # the Gorilla King way: plain masses ...
    skin_rings('waist', [trunk_ring(*st) for st in WAIST], 'slate_dark', G)
    hullp('chest_slab', CHEST_SLAB, 'slate_light')                              # ... plus a raised chest slab
    hullp('chest_wrap', CHEST_WRAP, 'slate_mid')
    hullp('belly_wrap', BELLY_WRAP, 'slate_mid')
    hullp('belly_patch', BELLY_PATCH, 'slate_light')                            # ... and a lighter belly patch (the abs)
    skin_rings('hips', [trunk_ring(*st) for st in HIPS], 'slate_dark', G)
    arm = refine(ARM)
    arm = swell(arm, 270, 20, front=10, outer=14)             # deltoid cap
    arm = swell(arm, 312, 22, front=8, outer=4)               # biceps / triceps belly
    arm = swell(arm, 212, 14, outer=8)                        # elbow
    skin_rings('arm', [limb_ring(*r) for r in arm], 'slate', G, both=True)
    leg = refine(round_top(FLEG, steps=3, rise=14, shrink=.25, lean=4))
    leg = swell(leg, 362, 30, front=6, outer=5)              # quadriceps
    leg = swell(leg, 410, 12, front=6, outer=6, inner=4)      # knee
    leg = swell(leg, 440, 18, back=10)                        # calf
    skin_rings('leg_f', [limb_ring(*r) for r in leg], 'slate', G, both=True)
    fist()
    hullp('instep_f', FINSTEP, 'slate_dark')
    box('heel_f', **FFOOT, colour='bone_dark', group=G, both=True, bevel=FOOT_BEVEL)
    for i, (x0, x1) in enumerate(FTOE_X):
        box(f'toe_f{i}', x0, x1, FTOE_FRONT[i], FTOE_BACK, FTOE_TOP[i], 507, 'bone', G, both=True, bevel=FOOT_BEVEL)
    hind = refine(round_top(HLEG, steps=4, rise=16, shrink=.2, lean=2))
    hind = swell(hind, 395, 26, front=6, back=8, outer=6)     # haunch
    hind = swell(hind, 440, 18, back=8)                       # calf
    skin_rings('leg_h', [limb_ring(*r) for r in hind], 'slate_dark', G, both=True)
    hullp('instep_h', HINSTEP, 'slate_dark')
    box('heel_h', **HFOOT, colour='bone_dark', group=G, both=True, bevel=FOOT_BEVEL)
    for i, (x0, x1) in enumerate(HTOE_X):
        box(f'toe_h{i}', x0, x1, 634, 670, HTOE_TOP[i], 507, 'bone', G, both=True, bevel=FOOT_BEVEL)
