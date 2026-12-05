"""The leaf mane, in named layers over a dark root mass: a bright bib in front, a darker layer behind it,
broad rows down the neck and back, and points swept out along both sides.

The layout is the first Jungle Spirit mane, which the owner preferred, kept in that model's own units and
carried onto this sheet by the same conversion as the head.
"""
from spirit_common import hull, leaf
from spirit_head import ACROSS, head

G = '06 mane'
# root, tip, width, tone
FRONT_BIB = (                                           # faces forward, front-most layer
    ((0, 214, 90), (0, 204, 110), 18, 'L'), ((0, 211, 98), (0, 199.5, 130), 17, 'L'),
    ((7, 213, 89), (12, 201.5, 121), 14, 'B'), ((10, 214, 85), (26, 204.5, 110), 15, 'L'),
    ((12, 217, 80), (39, 209, 104), 15, 'L'), ((13, 219, 75), (51, 217, 100), 13, 'B'),
    ((13, 220, 72), (42, 218, 86), 11, 'B'), ((11, 222, 66), (36, 226, 71), 10, 'M'),
)
FRONT_UNDER = (                                         # darker layer behind the bib
    ((0, 218, 106), (0, 207, 137), 15, 'S'), ((6, 219, 100), (21, 209, 132), 14, 'S'),
    ((13, 220, 96), (37, 213, 126), 15, 'D'), ((19, 222, 92), (48, 218, 114), 14, 'S'),
    ((22, 226, 86), (50, 226, 94), 12, 'D'),
)
BACK_ROWS = (                                           # broad layers down the neck onto the back
    ((0, 225, 62), (0, 253, 73), 18, 'L'), ((0, 232, 71), (0, 273, 83), 25, 'L'),
    ((0, 241, 81), (0, 290, 94), 28, 'B'), ((0, 249, 91), (0, 303, 106), 27, 'L'),
    ((0, 256, 95), (0, 292, 117), 22, 'B'), ((9, 232, 66), (28, 264, 84), 17, 'B'),
    ((13, 238, 75), (36, 270, 98), 20, 'L'), ((17, 245, 85), (45, 269, 109), 19, 'B'),
    ((9, 251, 93), (22, 289, 117), 20, 'L'), ((22, 252, 95), (45, 270, 116), 17, 'M'),
    # the high crest rows that carry the mane up behind the ears
    ((0, 224, 64), (0, 262, 52), 19, 'L'), ((7, 227, 65), (25, 264, 55), 15, 'B'),
    ((0, 238, 70), (0, 285, 66), 23, 'M'), ((10, 244, 78), (31, 284, 79), 17, 'L'),
)
SIDE_SWEEP = (                                          # swept back along both sides of the neck
    ((10, 228, 66), (31, 253, 64), 11, 'B'), ((12, 229, 74), (39, 267, 77), 13, 'L'),
    ((14, 233, 83), (35, 281, 88), 13, 'B'), ((13, 223, 80), (43, 246, 91), 13, 'L'),
    ((13, 225, 89), (52, 241, 107), 13, 'B'), ((15, 234, 91), (46, 268, 101), 14, 'M'),
    ((18, 238, 98), (39, 291, 103), 12, 'S'), ((15, 226, 96), (46, 238, 121), 13, 'S'),
    ((22, 240, 102), (48, 262, 117), 12, 'D'), ((20, 224, 104), (30, 233, 129), 13, 'D'),
    ((16, 222, 96), (31, 218, 122), 12, 'D'),
)
UNDER_CHEST = (                                         # hang below the chest gem
    ((0, 217, 150), (0, 214, 184), 17, 'M'), ((8, 219, 150), (16, 217, 178), 13, 'S'),
    ((13, 222, 150), (25, 226, 172), 12, 'D'), ((3, 223, 155), (7, 236, 181), 13, 'D'),
)
# name, rows, which way the faces look, widening, notches per side, droop, tip lift, length, forward shift
LAYERS = (
    ('mane bib', FRONT_BIB, (0, -1, .25), 1.38, 2, .07, .12, 1.16, 5),
    ('mane under', FRONT_UNDER, (0, -1, .15), 1.38, 1, .07, .06, 1.12, 4),
    ('mane back', BACK_ROWS, (0, .6, .8), 1.12, 2, .05, .09, 1.1, 0),
    ('mane side', SIDE_SWEEP, (1, -.1, .45), 1.45, 1, .09, .14, 1.18, 0),
    ('chest leaf', UNDER_CHEST, (0, -1, .1), 1.15, 1, .07, .08, 1.0, 0),
)
# tone, root, tip, width: leaves draping from the mane over the chest sides, as the side view draws
DRAPE = (('L', (30, 486, 338), (46, 438, 392), 30), ('M', (46, 494, 346), (72, 464, 406), 28),
         ('D', (40, 504, 352), (56, 492, 414), 26))
# the dark mass the leaves grow from, right half
CORE = ((9, 226, 66), (14, 222, 82), (20, 224, 104), (16, 217, 119), (7, 214, 121), (7, 235, 71),
        (14, 240, 84), (19, 244, 99), (10, 254, 101), (8, 216, 92))


def longer(root: tuple, tip: tuple, share: float) -> tuple:
    return tuple(a + (b - a) * share for a, b in zip(root, tip))


def build() -> None:
    full = list(CORE) + [(-x, u, v) for x, u, v in CORE]
    hull('mane core', [head(*p) for p in full], 'deep_shade', G)
    for name, rows, normal, fat, teeth, droop, lift, length, forward in LAYERS:
        for i, (root, tip, width, tone) in enumerate(rows):
            end = longer(root, tip, length)
            leaf(f'{name} {i}', head(*root), head(end[0], end[1] - forward, end[2]), width * fat * ACROSS, tone, G,
                 both=root[0] != 0 or tip[0] != 0, teeth=teeth, normal=normal, droop=droop, lift=lift)
    for i, (tone, root, tip, width) in enumerate(DRAPE):
        leaf(f'mane drape {i}', root, tip, width, tone, G, (0, 530, root[2]), lift=.1)

