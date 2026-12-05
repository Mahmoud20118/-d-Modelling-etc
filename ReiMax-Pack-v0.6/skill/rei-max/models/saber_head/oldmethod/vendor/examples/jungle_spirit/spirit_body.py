"""Torso, neck, legs and paws, from the stage 1 trace.

Each leg is traced on its own: the near hind shin runs from column 736 to 792. The dark strip in front of it
in the side view is the far leg, so it is not part of this one.
"""
from spirit_common import hull, skin

# chest, waist and hip masses: (s, top row, bottom row, half width)
TRUNK = {
    'chest': ((470, 340, 396, 32), (486, 308, 422, 56), (526, 292, 436, 70), (572, 298, 428, 60),
              (600, 308, 412, 44)),
    'waist': ((582, 308, 408, 42), (630, 314, 416, 36), (668, 318, 402, 39), (698, 322, 392, 48)),
    'hips': ((668, 322, 394, 46), (698, 320, 420, 66), (736, 328, 426, 66), (764, 344, 408, 46),
             (778, 362, 390, 22)),
}
# (row, front s, back s, half width) up into the head
NECK = ((356, 478, 570, 38), (300, 474, 548, 32), (258, 466, 522, 26), (222, 472, 508, 20))
# (row, front s, back s, inner dx, outer dx). Wide knees and cuffs alternate with pinched joints, and the
# section centres step back and forward, so each leg zigzags instead of standing as a post.
FRONT_LEG = ((368, 498, 578, 30, 90), (412, 512, 592, 30, 96), (447, 486, 584, 25, 97), (474, 508, 558, 34, 86),
             (497, 480, 574, 27, 97), (523, 504, 552, 36, 87), (542, 478, 564, 29, 95))
HIND_LEG = ((346, 690, 758, 30, 88), (392, 660, 764, 29, 101), (424, 674, 790, 33, 97), (448, 712, 816, 39, 92),
            (470, 740, 788, 43, 81), (498, 728, 794, 37, 91), (517, 714, 804, 31, 97), (532, 732, 788, 40, 85),
            (544, 704, 798, 31, 96))
SHOULDER = .27                      # how much of a section's depth its slanted front and back faces take
# (front s of the toes, outer dx, inner dx, back s)
# a paw is only a little wider and longer than the ankle above it
PAWS = {'front': (470, 99, 27, 563), 'hind': (704, 100, 29, 798)}
PAW_TALL, TOE_LONG = .82, .78       # paw height and toe length against the traced paw
# inner to outer: share of the paw's width, how far its face sits back, colour. One small shaded inner toe,
# then three big pale ones with the middle leading
TOES = ((.19, 16, 'tan_dark'), (.27, 5, 'tan'), (.28, 0, 'tan_light'), (.26, 10, 'tan'))
TOE_GAP, CLAW_HALF = 1.1, .22       # dark slit between toes (sheet pixels); claw half width as a share of a toe


def trunk_ring(s: float, top: float, bottom: float, half: float) -> list:
    """eight flat planes round the body at column s"""
    tall = bottom - top
    return [(-half * .55, s, top), (half * .55, s, top), (half, s, top + tall * .3),
            (half, s, bottom - tall * .34), (half * .5, s, bottom), (-half * .5, s, bottom),
            (-half, s, bottom - tall * .34), (-half, s, top + tall * .3)]


def trunk_colour(band: int, side: int) -> str:
    return ('bark', 'bark_light', 'bark', 'bark_dark', 'bark_deep', 'bark_dark', 'bark', 'bark_light')[side]


def limb_ring(row: float, front: float, back: float, inner: float, outer: float) -> list:
    """six sides with a sharp ridge down the front and the back"""
    mid, b = (inner + outer) / 2, (back - front) * SHOULDER
    return [(mid, front, row), (outer, front + b, row), (outer, back - b, row), (mid, back, row),
            (inner, back - b, row), (inner, front + b, row)]


def limb_colour(band: int, side: int) -> str:
    return ('bark_light', 'bark', 'bark_dark', 'bark_dark', 'bark_dark', 'bark')[side]


def build_trunk() -> None:
    for name, rings in TRUNK.items():
        skin(name, [trunk_ring(*ring) for ring in rings], trunk_colour, '01 body')
    neck = [[(-h * .55, f, r), (h * .55, f, r), (h, f + (b - f) * .35, r), (h, b - (b - f) * .3, r),
             (h * .5, b, r), (-h * .5, b, r), (-h, b - (b - f) * .3, r), (-h, f + (b - f) * .35, r)]
            for r, f, b, h in NECK]
    skin('neck', neck, lambda band, side: 'bark_dark', '01 body')


def build_legs() -> None:
    for name, rows in (('front leg', FRONT_LEG), ('hind leg', HIND_LEG)):
        skin(name, [limb_ring(*row) for row in rows], limb_colour, '02 legs', both=True, split=False)


def low(row: float) -> float:
    """a traced paw row, squashed toward the ground"""
    return 561 - (561 - row) * PAW_TALL


def build_paw(name: str, front: float, outer: float, inner: float, back: float) -> None:
    hull(name + ' paw heel', [(inner + 6, front + 30 * TOE_LONG, 561), (outer - 6, front + 30 * TOE_LONG, 561), (inner + 4, back, 561),
                              (outer - 4, back, 561), (inner + 8, front + 34 * TOE_LONG, low(523)), (outer - 8, front + 34 * TOE_LONG, low(523)),
                              (inner + 8, back - 8, low(525)), (outer - 8, back - 8, low(525))], 'bark', '03 paws', both=True)
    left = inner
    for i, (share, step, colour) in enumerate(TOES):
        right = left + (outer - inner) * share
        build_toe(f'{name} toe {i}', f'{name} claw {i}', left + TOE_GAP, right - TOE_GAP, front + step, colour)
        left = right


def build_toe(name: str, claw: str, left: float, right: float, front: float, colour: str) -> None:
    """one domed toe with a dark claw set in the foot of its face"""
    # (inset from the toe's sides, how far behind its face, row)
    stations = ((0, 3, 561), (0, 0, 549), (2, 4, 534), (7, 15, 523), (5, 34, 524), (2, 46, 534), (0, 46, 561))
    points = [(x, front + behind * TOE_LONG, low(row)) for inset, behind, row in stations for x in (left + inset, right - inset)]
    hull(name, points, colour, '03 paws', both=True)
    mid, half = (left + right) / 2, (right - left) * CLAW_HALF
    hull(claw, [(mid - half, front - 1.5, 561), (mid + half, front - 1.5, 561), (mid - half, front - 1.5, low(550)),
                (mid + half, front - 1.5, low(550)), (mid, front + .5, low(541)), (mid, front - 5.5, 561),
                (mid - half, front + 7, low(558)), (mid + half, front + 7, low(558)), (mid, front + 8, low(545))],
         'bark_deep', '03 paws', both=True)


def build() -> None:
    build_trunk()
    build_legs()
    for name, shape in PAWS.items():
        build_paw(name, *shape)
