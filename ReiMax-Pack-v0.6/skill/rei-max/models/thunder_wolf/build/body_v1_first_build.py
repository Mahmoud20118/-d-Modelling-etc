"""Thunder Wolf body, S2 grey shape. Numbers measured from the sheet by build/measure_s1.py (sheet px; s = side x - 382, nose at 0).
 * trunk = one skin through vertical slices (s, top row, bottom row, half dx); neck likewise; tail = ring skin along its curve;
 * legs = one skin per leg through horizontal rings (row, front s, back s, inner dx, outer dx): front legs nearly straight with an
   elbow bulge and a pinched wrist, hind legs zigzag (thigh back, hock back, foot forward);
 * paws only a little wider than the ankle: 4 stubby domed toes, a heel pad, a dark claw per toe (rules.md section 2).
Right half, both=True. The fur coat, ruff and lightning come in S3."""
import math

from common import at, box, kit, limb_ring, skin_rings, trunk_ring

G = '03 body'

# trunk slices (s, top row, bottom row, half dx): the fur core, about 60% of the furred silhouette
TRUNK = [(110, 148, 330, 62), (140, 136, 326, 74), (185, 138, 316, 74), (235, 146, 306, 66), (285, 160, 300, 58), (335, 174, 298, 58)]
NECK = [(56, 128, 232, 40), (80, 114, 250, 50), (106, 120, 262, 58)]
# tail core rings (s, centre row, half dx, half height): from the rump, level, then curling up to the tip
TAIL = [(364, 246, 30, 40), (400, 244, 30, 36), (440, 236, 28, 30), (470, 226, 26, 26), (490, 210, 22, 22), (506, 184, 16, 18),
        (516, 160, 10, 12)]
TAIL_N = 10
# front leg, top to bottom (row, front s, back s, inner dx, outer dx): elbow bulge row 318, pinched wrist row 356
FLEG = [(292, 108, 192, 22, 92), (318, 112, 190, 22, 98), (340, 112, 184, 22, 92), (356, 108, 180, 24, 86), (372, 104, 176, 22, 92),
        (384, 100, 174, 20, 98)]
# hind leg zigzag: thigh row 286-310 (front s 262), hock row 350 (front s 298, back s 378), foot row 380 forward again
HLEG = [(286, 262, 376, 24, 100), (310, 264, 372, 22, 98), (334, 284, 372, 22, 92), (350, 298, 378, 24, 84), (366, 296, 370, 24, 88),
        (380, 280, 364, 20, 96)]
# paws: front (dx0, s toe tips, s toe end, s heel end, row heel top, row bottom), 4 toes of the given pitch and width
FPAW = dict(dx0=18, s_toe=78, s_toe_end=124, s_heel=172, r_heel=366, r_bot=388, pitch=22, width=20, tops=[372, 366, 366, 372])
HPAW = dict(dx0=20, s_toe=262, s_toe_end=306, s_heel=366, r_heel=368, r_bot=388, pitch=19, width=17, tops=[374, 368, 368, 374])
PAW_BEVEL, CLAW_LEN, CLAW_TOP = .55, 9, 10


def oval_ring(s: float, row: float, hx: float, hr: float, n: int = TAIL_N) -> list:
    return [at(hx * math.cos(2 * math.pi * (k + .5) / n), s, row + hr * math.sin(2 * math.pi * (k + .5) / n)) for k in range(n)]


def paw(tag: str, p: dict) -> None:
    box(f'heel_{tag}', p['dx0'], p['dx0'] + 4 * p['pitch'] - 2, p['s_toe_end'] - 6, p['s_heel'], p['r_heel'], p['r_bot'], 'wolf_dark', G,
        both=True, bevel=PAW_BEVEL)
    for i in range(4):
        x0 = p['dx0'] + i * p['pitch']
        box(f'toe_{tag}{i}', x0, x0 + p['width'], p['s_toe'], p['s_toe_end'], p['tops'][i], p['r_bot'], 'wolf_dark', G,
            both=True, bevel=PAW_BEVEL)
        box(f'claw_{tag}{i}', x0 + 3, x0 + p['width'] - 3, p['s_toe'] - CLAW_LEN, p['s_toe'] + 4, p['r_bot'] - CLAW_TOP, p['r_bot'],
            'claw', G, both=True, bevel=PAW_BEVEL)


def build() -> None:
    skin_rings('trunk', [trunk_ring(*st) for st in TRUNK], 'wolf_mid', G)
    skin_rings('neck', [trunk_ring(*st) for st in NECK], 'wolf_mid', G)
    skin_rings('tail', [oval_ring(*r) for r in TAIL], 'wolf_mid', G)
    skin_rings('leg_f', [limb_ring(*r) for r in FLEG], 'wolf_dark', G, both=True)
    skin_rings('leg_h', [limb_ring(*r) for r in HLEG], 'wolf_dark', G, both=True)
    paw('f', FPAW)
    paw('h', HPAW)
