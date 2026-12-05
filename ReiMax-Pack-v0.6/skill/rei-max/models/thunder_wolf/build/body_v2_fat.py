"""Thunder Wolf body, S2 v2 (redone by the hard rules after the owner's 'did u even follow the rules').
Numbers measured from the sheet by build/measure_s1.py (sheet px; s = side x - 382, nose at 0; rows; dx from the centre line).
 * rule 3 / 4b: trunk = THREE masses (chest, waist, hips), each one skin through vertical slices (s, top, bottom, half);
   muscle = chest slab + blend wing (pecs, N-5 front) and two glute masses (N-5 back), lighter tones, faceted hulls;
 * rule 1 / N-1: each leg is ONE ridged 6-sided skin of 9 rings, grown from a raised shoulder/thigh mass whose top rounds into the
   body (drumstick end) and stands proud of the torso; dog chains: shoulder -> upper arm -> elbow -> forearm -> carpus -> paw,
   hip -> thigh -> stifle -> lower leg -> rear-pointing hock -> metatarsus -> paw; ring centres zigzag; last ring sinks into the paw;
 * rule 2: paw a little wider than the ankle: 3 big domed toes + 1 small inner toe, slits between, a dark claw seated in each,
   a darker heel. Reference wins on colour: the sheet's toes are dark charcoal, not pale (logged in STATUS);
 * 4i: the tail grows out of the hips (hip slices taper into a thick tail root).
Right half, both=True. Fur coat, ruff and lightning are S3."""
import math

from common import at, box, kit, skin_rings, trunk_ring

G = '03 body'
kit.COLOURS.update({'wolf_shoulder': '56677d', 'paw_toe': '4a5566', 'paw_heel': '2b323d'})

CHEST = [(100, 150, 318, 58), (135, 136, 326, 72), (175, 136, 322, 74), (215, 140, 314, 70)]
WAIST = [(205, 142, 312, 66), (250, 150, 302, 58), (290, 158, 300, 58)]
HIPS = [(280, 158, 304, 62), (320, 160, 306, 68), (355, 168, 296, 62), (378, 190, 272, 44)]
NECK = [(56, 124, 240, 46), (80, 108, 258, 56), (106, 116, 266, 62)]
# tail rings (s, centre row, half dx, half height): thick root inside the hips, level, then curling up to the tip
TAIL = [(366, 238, 36, 42), (400, 242, 30, 36), (440, 236, 28, 30), (470, 226, 26, 26), (490, 210, 22, 22), (506, 184, 16, 18),
        (516, 160, 10, 12)]
TAIL_N = 10
# muscle (dx, s, row): pec slab ~8 px proud of the chest front (s 100), rooted 36 px inside; mid-tone blend wing to the flank
CHEST_SLAB = [(6, 94, 236), (40, 92, 232), (62, 100, 250), (66, 104, 286), (44, 100, 310), (8, 98, 316)]
CHEST_WRAP = [(56, 102, 240), (78, 114, 256), (82, 126, 292), (62, 114, 314)]
GLUTE = [(8, 380, 194), (50, 372, 188), (64, 366, 222), (58, 368, 270), (22, 378, 282), (6, 382, 240)]
SLAB_DEPTH, WRAP_DEPTH, GLUTE_DEPTH = 36, 24, 40
# legs, top to bottom (row, front s, back s, inner dx, outer dx); rows 1-3 = raised shoulder / thigh mass with a round top
FLEG = [(206, 132, 176, 52, 84), (220, 118, 192, 40, 98), (244, 110, 200, 30, 104), (270, 112, 198, 26, 100),
        (294, 120, 198, 24, 96), (318, 116, 184, 26, 92), (340, 112, 176, 28, 88), (354, 112, 170, 28, 86), (366, 106, 168, 26, 90)]
HLEG = [(196, 300, 344, 46, 80), (210, 284, 362, 36, 96), (236, 272, 374, 28, 104), (264, 266, 374, 24, 100),
        (288, 262, 368, 24, 96), (312, 274, 368, 26, 90), (336, 294, 374, 28, 86), (350, 304, 378, 28, 84), (364, 300, 362, 28, 86)]
# paws (rule 2): ankle ~64 wide -> paw ~70 wide; inner small toe set back and lower; big toes domed, middle one tallest
FPAW = dict(heel=(26, 90, 118, 170, 360), small=(22, 34, 96, 124, 370), big=[(35, 53, 362), (54, 72, 358), (73, 91, 362)],
            toe_s=(90, 124), claw_s=(83, 96))
HPAW = dict(heel=(28, 88, 300, 360, 362), small=(24, 35, 280, 306, 372), big=[(36, 52, 364), (53, 69, 360), (70, 86, 364)],
            toe_s=(272, 304), claw_s=(265, 278))
GROUND, PAW_BEVEL, TOE_BEVEL, CLAW_H = 388, .5, .75, 9   # toes: high bevel = domed (rule 2)


def hex_ring(row: float, front: float, back: float, inner: float, outer: float) -> list:
    """6-sided ring with sharp ridges on the inner and outer sides (rule 1: ridged 6-sided leg skin)"""
    w, mid = (outer - inner) * .25, (front + back) / 2
    pts = [(inner + w, front), (outer - w, front), (outer, mid), (outer - w, back), (inner + w, back), (inner, mid)]
    return [at(x, s, row) for x, s in pts]


def oval_ring(s: float, row: float, hx: float, hr: float, n: int = TAIL_N) -> list:
    return [at(hx * math.cos(2 * math.pi * (k + .5) / n), s, row + hr * math.sin(2 * math.pi * (k + .5) / n)) for k in range(n)]


def hullp(name: str, pts: list, colour: str) -> None:
    kit.hull(name, [at(*p) for p in pts], colour, G, both=True)


def paw(tag: str, p: dict) -> None:
    x0, x1, s0, s1, r0 = p['heel']
    box(f'heel_{tag}', x0, x1, s0, s1, r0, GROUND, 'paw_heel', G, both=True, bevel=PAW_BEVEL)
    x0, x1, s0, s1, r0 = p['small']
    box(f'toe_{tag}_inner', x0, x1, s0, s1, r0, GROUND, 'paw_heel', G, both=True, bevel=PAW_BEVEL)
    for i, (x0, x1, r0) in enumerate(p['big']):
        box(f'toe_{tag}{i}', x0, x1, *p['toe_s'], r0, GROUND, 'paw_toe', G, both=True, bevel=TOE_BEVEL)
        box(f'claw_{tag}{i}', x0 + 4, x1 - 4, *p['claw_s'], GROUND - CLAW_H, GROUND, 'claw', G, both=True, bevel=PAW_BEVEL)


def build() -> None:
    for name, table, colour in (('chest', CHEST, 'wolf_mid'), ('waist', WAIST, 'wolf_mid'), ('hips', HIPS, 'wolf_mid'),
                                ('neck', NECK, 'wolf_mid')):
        skin_rings(name, [trunk_ring(*st) for st in table], colour, G)
    hullp('chest_slab', CHEST_SLAB + [(x, s + SLAB_DEPTH, r) for x, s, r in CHEST_SLAB], 'wolf_light')
    hullp('chest_wrap', CHEST_WRAP + [(x, s + WRAP_DEPTH, r) for x, s, r in CHEST_WRAP], 'wolf_shoulder')
    hullp('glute', GLUTE + [(x, s - GLUTE_DEPTH, r) for x, s, r in GLUTE], 'wolf_shoulder')
    skin_rings('tail', [oval_ring(*r) for r in TAIL], 'wolf_mid', G)
    skin_rings('leg_f', [hex_ring(*r) for r in FLEG], 'wolf_dark', G, both=True)
    skin_rings('leg_h', [hex_ring(*r) for r in HLEG], 'wolf_dark', G, both=True)
    paw('f', FPAW)
    paw('h', HPAW)
