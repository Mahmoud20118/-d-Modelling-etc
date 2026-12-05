"""Stone Lizard S3 bolts: the round bolt heads the sheet draws on the shoulder plate, the hip plate and the head
plates (measured on gridded crops of the side view, 2026-12-04). Each bolt is a short chamfered octagonal stud seated
on the plate's outer face: side bolts read the armour surface from tools/armour/traced_armour.side_surface, so a bolt
never floats or sinks whatever the plate's lift. Seen from the front and back these are the bolts on the outer
shoulder and hip edges (no separate front/back bolts are drawn)."""
import math

import plates
from common import at, fw, kit

G = '05 bolts'
BOLT_R = 4.8            # sheet px: bolt head radius (drawn ~8-10 px across with its shadow)
BOLT_H = 5.0            # sheet px the head stands out of the plate
BOLT_SIDES = 6          # S4 trim: hexagonal bolts (8 sides cost 28 tris a piece, 6 cost 20)
COLLAR = (1.25, 1.6)    # dark ring under the head: (radius share, sheet px tall): the sheet's shadow round each bolt
BOLT_SINK = 2.5         # sheet px seated into the plate
TOP_K = .75             # top radius share: chamfered, blocky dome
SIDE_BOLTS = [(531, 307), (510, 328),            # shoulder plate (s, r)
              (643, 330), (680, 328)]            # hip plate
FRONT_BOLTS = [(-106, 315), (-124, 346)]        # (dx, r) from the front view (51,306) and (32,338): outer shoulder
BACK_BOLTS = [(-88, 267), (-111, 324), (-75, 321)]   # back view (917,268), (893,315), (931,312): outer hip plates
HEAD_BOLTS = [(fw(50), 361, 233),                # (dx, s, r): on the brow's top face
              (fw(88), 432, 238)]                # on the temple's top face


def _octagon_x(dx: float, s: float, r: float, rad: float) -> list:
    return [at(dx, s + math.cos(a) * rad, r + math.sin(a) * rad)
            for a in (math.pi / BOLT_SIDES + k * 2 * math.pi / BOLT_SIDES for k in range(BOLT_SIDES))]


def side_stud(name: str, dx0: float, dx1: float, s: float, r: float) -> list:
    """bolt along +x (side face): a dark collar on the plate, then the light chamfered head"""
    ring_r, ring_h = BOLT_R * COLLAR[0], COLLAR[1]
    kit.hull(name + '_ring', _octagon_x(dx0, s, r, ring_r) + _octagon_x(dx0 + BOLT_SINK + ring_h, s, r, ring_r * .9),
             'stone_dark', G, both=True)
    return kit.hull(name, _octagon_x(dx0, s, r, BOLT_R) + _octagon_x(dx1, s, r, BOLT_R * TOP_K), 'stone_light', G,
                    both=True)


def _octagon_s(dx: float, s: float, r: float, rad: float) -> list:
    return [at(dx + math.cos(a) * rad, s, r + math.sin(a) * rad)
            for a in (math.pi / BOLT_SIDES + k * 2 * math.pi / BOLT_SIDES for k in range(BOLT_SIDES))]


def face_stud(name: str, dx: float, s0: float, s1: float, r: float) -> list:
    """bolt along the side column (front or back face): dark collar on the plate at s0, light head out to s1"""
    out = 1 if s1 > s0 else -1
    ring_r = BOLT_R * COLLAR[0]
    kit.hull(name + '_ring', _octagon_s(dx, s0, r, ring_r) + _octagon_s(dx, s0 + out * (BOLT_SINK + COLLAR[1]), r,
             ring_r * .9), 'stone_dark', G, both=True)
    return kit.hull(name, _octagon_s(dx, s0, r, BOLT_R) + _octagon_s(dx, s1, r, BOLT_R * TOP_K), 'stone_light', G,
                    both=True)


def _polygon_r(dx: float, s: float, r: float, rad: float) -> list:
    return [at(dx + math.cos(a) * rad, s + math.sin(a) * rad, r)
            for a in (math.pi / BOLT_SIDES + k * 2 * math.pi / BOLT_SIDES for k in range(BOLT_SIDES))]


def stud(name: str, base: tuple, tip: tuple) -> list:
    """bolt standing up on a top face (axis along the row): dark collar, then the light chamfered head"""
    dx, s, r0 = base
    r1 = tip[2]
    up = -1 if r1 < r0 else 1
    ring_r = BOLT_R * COLLAR[0]
    kit.hull(name + '_ring', _polygon_r(dx, s, r0, ring_r) + _polygon_r(dx, s, r0 + up * (BOLT_SINK + COLLAR[1]),
             ring_r * .9), 'stone_dark', G, both=True)
    return kit.hull(name, _polygon_r(dx, s, r0, BOLT_R) + _polygon_r(dx, s, r1, BOLT_R * TOP_K), 'stone_light', G,
                    both=True)


def build() -> None:
    import traced_armour as ta
    facets = ta.load(plates.FACETS)['side']
    for i, (s, r) in enumerate(SIDE_BOLTS):
        dx = ta.side_surface(facets, plates.side_dx, s, r, s_range=plates.SKIP_S)
        if dx is None:
            raise ValueError(f'bolt {i} at ({s}, {r}) has no plate under it')   # fail loudly: never a floating bolt
        side_stud(f'bolt_side{i}', dx - BOLT_SINK, dx + BOLT_H, s, r)
    allf = ta.load(plates.FACETS)
    for tag, bolts, view_cx, face, facing, k in (
            ('front', FRONT_BOLTS, plates.FRONT_CX, plates.front_face, -1, plates.FRONT_LIFT),
            ('back', BACK_BOLTS, plates.BACK_CX, plates.rear_face, +1, 1.0)):
        for i, (dx, r) in enumerate(bolts):
            s = ta.view_surface(allf[tag], plates._view(view_cx), face, facing, dx, r, lift_k=k)
            if s is None and tag == 'back':          # no back plate there: the side armour is what the back view sees
                s = next((c for c in range(840, 600, -2)
                          if (ta.side_surface(facets, plates.side_dx, c, r, s_range=plates.SKIP_S) or 0) >= abs(dx)), None)
            if s is None:
                print(f'bolts: {tag} bolt {i} at ({dx}, {r}) has no plate under it: skipped')   # never floating
                continue
            face_stud(f'bolt_{tag}{i}', dx, s - facing * BOLT_SINK, s + facing * BOLT_H, r)
    for i, (dx, s, r) in enumerate(HEAD_BOLTS):
        stud(f'bolt_head{i}', (dx, s, r + BOLT_SINK), (dx, s, r - BOLT_H))
