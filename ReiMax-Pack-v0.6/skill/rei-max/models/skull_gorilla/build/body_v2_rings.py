"""Skull Gorilla body, S2 grey shape, rebuilt with the Gorilla King method (models/gorilla_king/build_body.js):
 * the trunk is three masses (chest, waist, hips), each a skin through VERTICAL slices (s, top row, bottom row, half
   width): the back line and belly line come from the side view, the width from the front view;
 * every limb is ONE skin through horizontal rings, one ring per ~25 rows, each ring its own measured rectangle
   (front, back from the side view; inner, outer from the front view), so wide thighs, pinched knees and cuffs, and
   the zigzag of a bent leg are in the numbers, not in a fixed radius;
 * extra masses where the sheet has muscle (neck hump, chest slabs, ab blocks), each its own tone.
Numbers: trace/g_f_legs.png, g_s_lower.png, g_front_body.png, g_side_body.png (sheet px). Right half, both=True.
Six limbs as drawn: 2 raised arms with fists, 2 big front legs (4 toes), 2 smaller hind legs (3 toes)."""
from common import at, box, kit, limb_ring, skin_rings, trunk_ring

G = '03 body'

# trunk slices: (s, top row, bottom row, half dx)
CHEST = [(498, 238, 372, 70), (530, 216, 394, 96), (580, 196, 402, 104), (640, 206, 396, 100), (690, 262, 392, 84)]
WAIST = [(552, 340, 402, 54), (614, 330, 398, 56), (676, 352, 400, 60)]
HIPS = [(648, 304, 422, 66), (700, 322, 432, 72), (736, 362, 430, 58)]
NECK = [(470, 200, 296, 48), (520, 188, 300, 64), (580, 186, 300, 82)]       # trapezius hump joining head and shoulders
# raised arm + the hanging shoulder mass: (row, front, back, inner, outer), bottom to top
ARM = [(335, 500, 655, 62, 170), (305, 506, 660, 66, 170), (282, 520, 652, 74, 160), (262, 530, 645, 80, 154),
       (240, 536, 636, 86, 166), (212, 542, 626, 92, 188), (185, 548, 618, 98, 182), (160, 550, 612, 102, 172),
       (138, 550, 606, 106, 166), (118, 552, 600, 112, 150)]   # pinch at the armpit (row 262), elbow bulge (row 212)
FIST = dict(dx0=78, dx1=148, s0=494, s1=560, r0=100, r1=170)
KNUCKLES = [(82, 112, 104, 134), (114, 144, 104, 134), (80, 110, 136, 166), (112, 142, 136, 166)]   # (dx0, dx1, r0, r1)
# big front leg: thigh -> knee -> shin
FLEG = [(335, 490, 580, 85, 178), (352, 488, 580, 84, 180), (372, 476, 584, 82, 184), (396, 468, 580, 78, 186),
        (420, 465, 562, 80, 182), (440, 466, 548, 84, 174), (457, 468, 545, 84, 166), (480, 470, 546, 84, 164)]   # last ring sinks into the foot
FFOOT = dict(dx0=77, dx1=173, s0=512, s1=562, r0=468, r1=505)                # heel
FTOE_X = [(77 + 24 * i, 77 + 24 * i + 21) for i in range(4)]                   # four big toes across the front
# hind leg: haunch -> knee (back) -> shin (forward) -> ankle
HLEG = [(373, 655, 730, 22, 66), (380, 632, 745, 18, 74), (410, 633, 740, 16, 78), (430, 632, 733, 15, 78),
        (450, 640, 725, 15, 76), (470, 656, 712, 15, 72), (486, 662, 706, 17, 66), (500, 664, 708, 18, 66)]
HFOOT = dict(dx0=24, dx1=76, s0=662, s1=724, r0=488, r1=507)
HTOE_X = [(24 + 18 * i, 24 + 18 * i + 15.5) for i in range(3)]
ABS = [(332, 350, 490), (354, 372, 497), (376, 394, 506)]                         # (row0, row1, s_front)


def build() -> None:
    skin_rings('neck', [trunk_ring(*st) for st in NECK], 'slate', G)
    skin_rings('chest', [trunk_ring(*st) for st in CHEST], 'slate', G)
    skin_rings('waist', [trunk_ring(*st) for st in WAIST], 'slate_dark', G)
    skin_rings('hips', [trunk_ring(*st) for st in HIPS], 'slate_dark', G)
    for i, (r0, r1, sf) in enumerate(ABS):
        box(f'abs{i}', 3, 33, sf - 10, sf + 8, r0, r1, 'slate_dark', G, both=True, bevel=.3)
    for i, (r0, r1) in enumerate([(266, 302), (302, 336)]):
        box(f'pec{i}', 6, 66, 474, 506, r0, r1, 'slate_dark', G, both=True, bevel=.3)
    skin_rings('arm', [limb_ring(*r) for r in ARM], 'slate', G, both=True)
    box('fist', **FIST, colour='bone', group=G, both=True, bevel=.2)
    for i, (x0, x1, r0, r1) in enumerate(KNUCKLES):
        box(f'knuckle{i}', x0, x1, 482, 502, r0, r1, 'bone_light', G, both=True, bevel=.35)
    skin_rings('leg_f', [limb_ring(*r) for r in FLEG], 'slate', G, both=True)
    box('heel_f', **FFOOT, colour='bone_dark', group=G, both=True, bevel=.25)
    for i, (x0, x1) in enumerate(FTOE_X):
        box(f'toe_f{i}', x0, x1, 452, 516, 462, 507, 'bone', G, both=True, bevel=.3)
    skin_rings('leg_h', [limb_ring(*r) for r in HLEG], 'slate_dark', G, both=True)
    box('heel_h', **HFOOT, colour='bone_dark', group=G, both=True, bevel=.25)
    for i, (x0, x1) in enumerate(HTOE_X):
        box(f'toe_h{i}', x0, x1, 636, 668, 490, 507, 'bone', G, both=True, bevel=.35)
