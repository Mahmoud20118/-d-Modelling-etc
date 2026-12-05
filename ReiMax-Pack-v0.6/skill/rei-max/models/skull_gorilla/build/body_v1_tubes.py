"""Skull Gorilla body, S2b grey shape. Numbers read off trace/g_front_body.png and trace/g_side_body.png (sheet px,
dx from the centre line x=202, s = side-view column, row = sheet row, ground row 509).
Limb reading (owner to confirm): the sheet draws SIX limbs: two raised arms with fists, two big FRONT legs (outer
pillars with 5 cream toes), and two smaller HIND legs (inner, 3 round toes). Right half is built with both=True."""
from common import blob, box, kit, mass, tube

G = '03 body'

# torso stations (row, half_dx, s_front, s_back): deep barrel chest, narrowing abs, hips; back = mane base line
CHEST = [(212, 92, 520, 644), (250, 92, 497, 668), (300, 100, 488, 692), (344, 94, 492, 702)]
WAIST = [(330, 90, 494, 700), (372, 66, 506, 712), (404, 62, 540, 722)]
HIPS = [(384, 68, 560, 728), (412, 74, 580, 738), (432, 62, 612, 726)]
# neck / trapezius hump joining the head to the shoulders
NECK = [(196, 60, 472, 560), (250, 84, 478, 600), (296, 92, 488, 640)]
# upper-arm mass hanging from the shoulder to the front-leg tops (sheet: scarred bulge x 40-130, rows 250-340)
UPARM_C = [(112, 584, 262), (122, 576, 306), (120, 556, 344)]
UPARM_R = [(56, 60), (56, 62), (50, 56)]
# raised arms: shoulder -> elbow -> wrist; (dx, s, row) and (rx, rs)
ARM_C = [(104, 585, 262), (152, 582, 208), (112, 554, 164)]
ARM_R = [(48, 54), (44, 48), (40, 44)]
FIST = dict(dx0=76, dx1=146, s0=494, s1=560, r0=100, r1=170)
KNUCKLES = [(80, 110, 496, 104, 134), (112, 142, 496, 104, 134), (78, 108, 496, 136, 166), (110, 140, 496, 136, 166)]
# big front legs (outer pillars): thigh -> knee -> shin; foot pad and 5 toes
FLEG_C = [(127, 506, 360), (127, 484, 418), (125, 498, 466)]
FLEG_R = [(56, 64), (50, 58), (45, 48)]
FFOOT = dict(dx0=78, dx1=176, s0=448, s1=548, r0=458, r1=507)
FTOES = [(80 + 19.6 * i, 80 + 19.6 * i + 17.5) for i in range(5)]        # five toes across the front face
# smaller hind legs (inner): haunch -> shin; foot with 3 round toes
HLEG_C = [(50, 676, 380), (50, 692, 432), (48, 668, 486)]
HLEG_R = [(44, 64), (36, 48), (30, 36)]
HFOOT = dict(dx0=22, dx1=80, s0=636, s1=706, r0=486, r1=507)
HTOES = [(24 + 19.5 * i, 24 + 19.5 * i + 16.5) for i in range(3)]
# blocky ab plates and pecs on the chest front (dx half, rows, s_front)
ABS = [(332, 350, 490), (354, 372, 497), (376, 394, 506)]


def build() -> None:
    mass('neck', NECK, 'slate', G)
    mass('chest', CHEST, 'slate', G)
    mass('waist', WAIST, 'slate', G)
    mass('hips', HIPS, 'slate_dark', G)
    for i, (r0, r1, sf) in enumerate(ABS):
        box(f'abs{i}', 3, 33, sf - 10, sf + 8, r0, r1, 'slate_dark', G, both=True, bevel=.3)
    for i, (r0, r1) in enumerate([(266, 302), (302, 336)]):
        box(f'pec{i}', 6, 66, 474, 506, r0, r1, 'slate_dark', G, both=True, bevel=.3)
    blob('shoulder', (110, 586, 256), 60, 60, 54, 'slate', G, both=True)
    tube('arm_mass', UPARM_C, UPARM_R, 'slate', G, both=True)
    blob('triceps', UPARM_C[1], 56, 62, 40, 'slate', G, both=True)
    tube('arm_up', ARM_C[:2], ARM_R[:2], 'slate', G, both=True)
    blob('elbow', ARM_C[1], 44, 46, 44, 'slate', G, both=True)
    tube('forearm', ARM_C[1:], ARM_R[1:], 'slate', G, both=True)
    blob('wrist', ARM_C[2], 42, 46, 36, 'slate', G, both=True)
    box('fist', **FIST, colour='bone', group=G, both=True, bevel=.2)
    for i, (x0, x1, sf, r0, r1) in enumerate(KNUCKLES):
        box(f'knuckle{i}', x0, x1, sf - 12, sf + 8, r0, r1, 'bone_light', G, both=True, bevel=.35)
    blob('thigh_f', FLEG_C[0], 56, 64, 52, 'slate', G, both=True)
    tube('leg_f', FLEG_C, FLEG_R, 'slate', G, both=True)
    blob('knee_f', FLEG_C[1], 50, 56, 40, 'slate', G, both=True)
    box('foot_f', **FFOOT, colour='bone_dark', group=G, both=True, bevel=.25)
    for i, (x0, x1) in enumerate(FTOES):
        box(f'toe_f{i}', x0, x1, 442, 480, 460, 507, 'bone', G, both=True, bevel=.3)
    blob('haunch', HLEG_C[0], 48, 66, 58, 'slate_dark', G, both=True)
    tube('leg_h', HLEG_C, HLEG_R, 'slate_dark', G, both=True)
    box('foot_h', **HFOOT, colour='bone_dark', group=G, both=True, bevel=.25)
    for i, (x0, x1) in enumerate(HTOES):
        box(f'toe_h{i}', x0, x1, 626, 656, 490, 507, 'bone', G, both=True, bevel=.35)
