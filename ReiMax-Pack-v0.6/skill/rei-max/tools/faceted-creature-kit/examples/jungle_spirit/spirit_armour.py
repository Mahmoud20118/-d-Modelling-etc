"""Armour blocked in as raised masses: shield plates, the chest cradle and gem, the back crystals, leg bands
and bark slabs. The raised rune lines and the vines belong to the coverings stage."""
import math

import bmesh

import kit
from spirit_body import FRONT_LEG, HIND_LEG, limb_ring
from spirit_common import hull, knot, leaf, rail, strand, world

GROUP = '08 armour'
# rim outline (dx, s, r) and floor depth dx
PLATES = {
    'shoulder plate': (((90, 484, 342), (84, 522, 306), (80, 557, 287), (90, 592, 306), (113, 591, 368),
                        (110, 556, 406), (108, 515, 400), (111, 486, 372)), 99),
    'hip plate': (((112, 686, 389), (96, 722, 343), (94, 750, 343), (105, 766, 372), (116, 755, 424),
                   (118, 735, 442), (118, 708, 418)), 106),
}
CHEST_S, CHEST_ROW, CHEST_SCALE = 456, 362, 1.85       # where the chest setting sits, and its size
PLATE_ROOT = 38                     # how far each plate's back reaches into the body, sheet pixels
# Armour straps are open plates that sweep across a leg and taper to points, never level closed rings.
# Each stop: leg corner (0 front, 1 outer front, 2 outer back, 3 back, 4 inner back, 5 inner front), row,
# half height, how far it stands off the leg
STRAPS = {
    'front': (
        ('sweep', 'plate_light', ((4, 468, 2, 1), (5, 460, 7, 4), (0, 444, 9, 6), (1, 423, 10, 6),
                                  (2, 404, 8, 6), (2, 392, .6, 17))),
        ('sweep edge', 'plate_dark', ((5, 468, 2, 3), (0, 454, 3.5, 4.5), (1, 435, 3.5, 4.5),
                                      (2, 414, 2.5, 4))),
        ('cuff', 'plate_light', ((3, 513, 5, 2), (2, 511, 7, 4), (1, 505, 9, 6), (0, 488, 11, 7),
                                 (5, 505, 9, 5), (4, 511, 6, 2))),
        ('cuff lip', 'plate_dark', ((2, 521, 3, 4), (1, 516, 3.5, 6), (0, 501, 4, 7), (5, 516, 3.5, 5))),
    ),
    'hind': (
        ('sweep', 'plate_light', ((4, 490, 2, 1), (5, 482, 6, 4), (0, 468, 8, 5), (1, 452, 9, 6),
                                  (2, 434, 8, 6), (2, 424, .6, 15))),
        ('cuff', 'plate_light', ((3, 513, 6, 3), (2, 512, 7, 5), (1, 510, 8, 6), (0, 506, 9, 6),
                                 (5, 510, 8, 4), (4, 512, 6, 2))),
        ('hock cap', 'plate', ((0, 440, 2, 2), (1, 424, 7, 5), (2, 414, 10, 7), (3, 416, 9, 7),
                               (4, 428, 3, 2))),
    ),
}
# green vines spiralling round each leg: rows at corners 0 to 5
VINE_WRAPS = {'front': (466, 454, 440, 450, 478, 476), 'hind': (486, 474, 456, 466, 494, 494)}
VINE_HALF, VINE_DEPTH, VINE_LIFT = 4, 4.4, 3
SINK_IN = 3                         # how far a strap's back sinks into the leg, sheet pixels


def framed(name: str, outline: tuple, floor: float) -> None:
    """a plate with a bevelled rim round a sunk floor"""
    mid_s = sum(p[1] for p in outline) / len(outline)
    mid_r = sum(p[2] for p in outline) / len(outline)

    def inward(share: float, depth=None, shift: float = 0) -> list:
        return [(depth if depth is not None else dx + shift, s + (mid_s - s) * share, r + (mid_r - r) * share)
                for dx, s, r in outline]

    rings = [inward(.2, shift=-PLATE_ROOT), inward(0), inward(.17, shift=3), inward(.28, floor),
             inward(.62, floor)]
    slots = ['plate_dark', 'plate_light', 'bark']
    for sign, tag in ((1, ' R'), (-1, ' L')):
        bm = bmesh.new()
        loops = [[bm.verts.new(world(sign * dx, s, r)) for dx, s, r in ring] for ring in rings]
        count = len(outline)
        for band, (a, b) in enumerate(zip(loops, loops[1:])):
            for k in range(count):
                j = (k + 1) % count
                bm.faces.new((a[k], a[j], b[j], b[k])).material_index = (0, 1, 0, 2)[band]
        bm.faces.new(loops[0]).material_index = 0
        bm.faces.new(loops[-1]).material_index = 2
        ob = kit._finish(name + tag, bm, slots[0], GROUP)
        for tone in slots[1:]:
            ob.data.materials.append(kit.material(tone))


def leg_at(rows: tuple, row: float) -> tuple:
    """(front, back, inner, outer) of a leg at this row"""
    for a, b in zip(rows, rows[1:]):
        if a[0] <= row <= b[0]:
            t = (row - a[0]) / (b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * t for i in range(1, 5))
    end = rows[0] if row < rows[0][0] else rows[-1]
    return end[1:]


def on_leg(leg: tuple, corner: int, row: float, lift: float) -> tuple:
    """a point `lift` sheet pixels off this corner of the leg"""
    front, back, inner, outer = leg_at(leg, row)
    dx, s, r = limb_ring(row, front, back, inner, outer)[corner]
    out_x, out_s = dx - (inner + outer) / 2, s - (front + back) / 2
    long = math.hypot(out_x, out_s) or 1
    return dx + out_x / long * lift, s + out_s / long * lift, r


def strap(name: str, leg: tuple, stops: tuple, colour: str) -> None:
    """one flat-faced plate per stretch between two stops, so the strap follows the leg's planes"""
    for i, pair in enumerate(zip(stops, stops[1:])):
        points = []
        for corner, row, half, lift in pair:
            for off in (lift, -SINK_IN):
                dx, s, r = on_leg(leg, corner, row, off)
                points += [(dx, s, r - half), (dx, s, r + half)]
        hull(f'{name} {i}', points, colour, GROUP, both=True)


def build_leg_details() -> None:
    for leg_name, leg in (('front', FRONT_LEG), ('hind', HIND_LEG)):
        for name, colour, stops in STRAPS[leg_name]:
            strap(f'{leg_name} {name}', leg, stops, colour)
        path = [on_leg(leg, corner, row, VINE_LIFT) for corner, row in enumerate(VINE_WRAPS[leg_name])]
        rail(f'{leg_name} vine wrap', path, VINE_HALF, VINE_DEPTH, 'vine', GROUP, both=True, closed=True)
    hull('shin gem', [(97, 528, 461), (97, 539, 475), (97, 528, 489), (97, 518, 475), (82, 528, 475),
                      (103, 528, 475)], 'glow', GROUP, both=True)
    hull('cannon gem', [(63, 794, 446), (77, 792, 466), (63, 788, 489), (49, 792, 466), (63, 776, 466),
                        (63, 800, 466)], 'glow', GROUP, both=True)
    hull('moss clump', [(90, 782, 500), (102, 794, 504), (96, 806, 513), (80, 800, 519), (86, 776, 515),
                        (102, 780, 509), (92, 794, 496)], 'lime_shade', GROUP, both=True)


def slab(name: str, points: tuple, colour: str = 'bark_light') -> None:
    hull(name, list(points), colour, GROUP, both=True)


def build_bark() -> None:
    """raised bark slabs that give the trunk and thighs their ridges"""
    slab('upper arm bark', ((84, 508, 394), (102, 524, 404), (103, 546, 434), (90, 524, 448), (80, 512, 428),
                            (90, 542, 398)))
    slab('forearm bark', ((82, 536, 444), (101, 552, 450), (97, 568, 468), (81, 550, 476), (78, 538, 462)),
         'bark')
    slab('thigh bark', ((86, 668, 374), (106, 682, 388), (104, 706, 422), (86, 690, 430), (80, 662, 398),
                        (94, 700, 374)), 'bark')
    slab('belly ridge', ((34, 592, 394), (49, 604, 390), (46, 650, 396), (32, 664, 404), (38, 630, 414)),
         'bark')
    slab('flank slab', ((34, 648, 330), (47, 660, 340), (46, 692, 352), (34, 688, 374), (38, 656, 364)))
    slab('flank slab low', ((33, 640, 368), (45, 652, 376), (44, 676, 388), (32, 672, 400), (36, 644, 392)),
         'bark')
    slab('rump slab', ((34, 742, 328), (50, 756, 342), (40, 772, 366), (30, 766, 340), (48, 740, 356)))


def on_chest(x: float, u: float, v: float) -> tuple:
    """first-model chest point -> (dx, s, r) on this sheet"""
    return x * 2.0, CHEST_S + (u - 204) * CHEST_SCALE, CHEST_ROW + (v - 142.5) * CHEST_SCALE


def chest_solid(name: str, points: list, colour: str, mirrored: bool = True) -> None:
    full = list(points) + ([(-x, u, v) for x, u, v in points if x] if mirrored else [])
    hull(name, [on_chest(*p) for p in full], colour, GROUP, both=not mirrored)


def chest_rail(name: str, points: list, half: float, colour: str, **options) -> None:
    rail(name, [on_chest(*p) for p in points], half * CHEST_SCALE, half * CHEST_SCALE, colour, GROUP, **options)


def build_chest() -> None:
    """mount, hexagon frame, vine ring, gem with a bright heart, gold chevron and a wooden loop each side"""
    chest_solid('chest mount', [(14, 207, 124), (23, 211, 142), (15, 209, 162), (0, 206, 168), (0, 206, 121),
                                (13, 222, 126), (19, 224, 142), (12, 222, 160), (0, 222, 166), (0, 222, 122)],
                'bark_deep')
    hexagon = [(0, 121), (15, 128), (21, 142), (15, 157), (0, 165), (-15, 157), (-21, 142), (-15, 128)]
    chest_rail('chest frame', [(x, 205.5, v) for x, v in hexagon], 2.9, 'plate_light', closed=True)
    ring = [(0, 128), (10, 133.5), (12.5, 142.5), (9.5, 152), (0, 157.5), (-9.5, 152), (-12.5, 142.5),
            (-10, 133.5)]
    chest_rail('chest ring', [(x, 204.5, v) for x, v in ring], 1.7, 'vine', closed=True)
    chest_solid('chest gem', [(0, 205, 129.5), (8, 205, 136), (8, 205, 148), (0, 205, 156), (0, 198.5, 137),
                              (3.6, 199.5, 142.5), (0, 199, 148.5), (4, 207.5, 142)], 'glow')
    chest_solid('chest gem heart', [(0, 197.3, 135.5), (4.2, 199.6, 141), (0, 197.8, 146), (2.5, 201, 141),
                                    (0, 201, 134), (0, 201, 148)], 'glow_light')
    chest_rail('chest chevron', [(-18, 204, 153.5), (-8, 203, 163), (0, 202.5, 169.5), (8, 203, 163),
                                 (18, 204, 153.5)], 2.0, 'gold')
    chest_rail('chest wing', [(15, 207, 128), (25, 208, 121.5), (34, 217, 131), (34, 219, 149), (25, 209, 163),
                              (14, 207, 157)], 2.7, 'plate', both=True)
    chest_solid('chest wing knot', [(30, 211, 128), (38, 216, 134), (33, 214, 140), (29, 218, 134),
                                    (36, 221, 128), (32, 213, 124)], 'wood_tan', mirrored=False)


def build_back() -> None:
    hull('crystal socket', [(38, 578, 312), (38, 601, 289), (38, 624, 312), (38, 622, 336), (38, 601, 348),
                            (38, 580, 334), (53, 586, 314), (53, 601, 300), (53, 616, 314), (53, 601, 338)],
         'plate_light', GROUP, both=True)
    hull('back crystal', [(52, 601, 296), (52, 615, 316), (52, 601, 336), (52, 587, 316), (66, 601, 315),
                          (46, 601, 316)], 'glow', GROUP, both=True)
    rail('saddle strap', [(26, 622, 313), (35, 660, 321), (44, 694, 324), (50, 724, 336), (44, 748, 358)],
         6, 5, 'plate', GROUP, both=True)
    rail('flank strap', [(40, 634, 332), (45, 660, 346), (48, 690, 356)], 5, 5.5, 'plate_dark', GROUP, both=True)


# the glowing spiral drawn on each plate: (column, row)
RUNES = {
    'shoulder plate': ((517, 384), (515, 337), (540, 323), (563, 335), (561, 361), (540, 373), (527, 357),
                       (531, 343), (546, 341), (550, 352)),
    'hip plate': ((739, 362), (747, 373), (744, 394), (727, 416), (713, 398), (723, 383), (736, 386),
                  (731, 401)),
}
RUNE_RADIUS = 3.2


def build_vines() -> None:
    """the loop on each flank, its hanging cords, and the leaves and cord on each front leg"""
    strand('flank vine loop', [(42, 586, 330), (41, 591, 363), (40, 611, 379), (39, 634, 368), (43, 646, 336)],
           4.6, 'vine', GROUP)
    for name, points, bead_row in (('flank vine long', [(40, 613, 377), (42, 613, 454)], 430),
                                   ('flank vine drop', [(41, 642, 345), (45, 645, 440)], 394)):
        strand(name, points, 3, 'vine', GROUP)
        knot(name + ' knot', (points[0][0] + 1, points[0][1] + 1, bead_row), 4.6, 'vine', GROUP)
    leaf('leg leaf', (86, 566, 400), (124, 606, 432), 26, 'L', GROUP, (0, 560, 440))
    leaf('leg leaf low', (92, 568, 408), (110, 592, 462), 20, 'M', GROUP, (0, 560, 440))
    strand('leg vine', [(101, 576, 420), (112, 600, 442), (112, 600, 498)], 3, 'vine', GROUP)
    knot('leg vine knot', (112, 600, 474), 5, 'vine', GROUP)


def build() -> None:
    for name, (outline, floor) in PLATES.items():
        framed(name, outline, floor)
        strand(name + ' rune', [(floor + 1.5, s, r) for s, r in RUNES[name]], RUNE_RADIUS, 'glow', GROUP)
    build_vines()
    build_leg_details()
    build_bark()
    build_chest()
    build_back()
