"""Antlers and the crystals set in them. Points are (dx, s, r) from the front and side traces."""
from spirit_common import hull, knot, strand, tube

GROUP = '05 antlers'
# name, path of ((dx, s, r), radius)
BRANCHES = (
    ('beam', (((11, 474, 197), 10), ((38, 498, 173), 12), ((72, 530, 156), 11.5), ((97, 556, 148), 11))),
    ('long branch', (((95, 553, 150), 10), ((124, 590, 158), 9.5), ((139, 634, 153), 9), ((147, 668, 138), 8),
                     ((148, 678, 103), 6.5))),
    ('upper branch', (((97, 556, 150), 10.5), ((92, 567, 117), 10), ((80, 552, 97), 9), ((60, 534, 84), 7.5),
                      ((43, 521, 79), 5))),
    ('outer branch', (((97, 556, 142), 8.5), ((117, 592, 118), 8.5), ((122, 603, 93), 7), ((106, 608, 82), 5))),
    ('outer tine', (((118, 596, 117), 6.5), ((134, 628, 104), 6), ((140, 642, 91), 4.5))),
    ('inner tine', (((36, 496, 172), 8), ((35, 489, 148), 7.5), ((20, 481, 120), 4))),
)
CRYSTAL = (68, 533, 132)            # middle of the crystal each side
CRYSTAL_HALF, CRYSTAL_TALL = 13, 29


def build_crystal() -> None:
    dx, s, r = CRYSTAL
    half, tall = CRYSTAL_HALF, CRYSTAL_TALL
    ring = [(dx + half * x, s + half * y, r + 2) for x, y in
            ((1, 0), (.5, .87), (-.5, .87), (-1, 0), (-.5, -.87), (.5, -.87))]
    hull('antler crystal', ring + [(dx, s, r - tall), (dx, s, r + tall * .85)], 'glow', GROUP, both=True)


# vine rings round a branch: from, to, radius
WRAPS = (((58, 513, 165), (65, 520, 160), 14), ((93, 567, 124), (92, 565, 114), 12.5),
         ((126, 592, 159), (132, 604, 157), 12))
# hanging vines: dx, column, top row, bottom row, knot row
DROPS = ((142, 674, 118, 172, 150), (135, 637, 152, 228, 200), (95, 562, 130, 205, 190))
LOOP = ((96, 560, 150), (112, 579, 183), (118, 598, 191), (128, 618, 180), (137, 637, 154))


def build_vines() -> None:
    for i, (start, end, radius) in enumerate(WRAPS):
        tube(f'antler vine wrap {i}', [(start, radius), (end, radius)], 'vine', GROUP, sides=6, both=True)
    for i, (dx, s, top, bottom, bead_row) in enumerate(DROPS):
        strand(f'antler vine drop {i}', [(dx, s, top), (dx, s, bottom)], 3.2, 'vine', GROUP)
        knot(f'antler vine knot {i}', (dx, s, bead_row), 5.2, 'vine', GROUP)
    strand('antler vine loop', list(LOOP), 3.2, 'vine', GROUP)
    strand('antler vine tail', [(118, 598, 191), (118, 599, 218)], 3, 'vine', GROUP)


def build() -> None:
    for name, path in BRANCHES:
        tube('antler ' + name, list(path), 'bark_light' if 'tine' in name else 'plate_dark', GROUP, sides=6,
             both=True)
    build_crystal()
    build_vines()
