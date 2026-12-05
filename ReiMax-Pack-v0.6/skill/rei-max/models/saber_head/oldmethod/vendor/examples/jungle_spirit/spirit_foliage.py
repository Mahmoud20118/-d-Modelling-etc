"""Tail: a solid core with notched leaves laid on its surface in overlapping rows, then long end plumes.

Every leaf starts inside the core and lies along it, so nothing floats. The mane is in spirit_mane.py.
"""
import math

from spirit_common import leaf, tube

# (s, row, radius) along the tail
SPINE = ((742, 342, 28), (782, 326, 38), (814, 350, 40), (832, 396, 34), (840, 446, 24), (844, 498, 11))
TAIL_STEPS = (.06, .25, .45, .65, .84)   # where each ring of leaves starts, as shares of the tail
TAIL_REACH = .40                    # how far along the tail each leaf runs
TAIL_LIFT = 27                      # how far each tip stands off the tail core
# turn from the outer side (degrees), tones cycled along the tail, width, mirrored
TAIL_ROWS = ((0, 'LLLMD', 50, False), (52, 'LLMML', 46, True), (112, 'MMDDM', 42, True), (180, 'DDDDD', 40, False))
# the plume tips the side view draws beyond the rings
PLUMES = (('B', (0, 738, 316), (0, 852, 384), 56), ('L', (0, 690, 328), (0, 822, 272), 52), ('M', (0, 652, 322), (0, 742, 270), 40),
          ('L', (14, 712, 328), (30, 806, 280), 40), ('L', (0, 740, 322), (0, 862, 328), 54),
          ('L', (0, 818, 400), (0, 878, 460), 44), ('D', (0, 836, 458), (0, 850, 556), 40),
          ('L', (10, 840, 462), (20, 866, 540), 34))


def spine_at(share: float) -> tuple:
    """(s, row, radius, outer s, outer row) this share of the way down the tail"""
    place = min(max(share, 0), 1) * (len(SPINE) - 1)
    i = min(int(place), len(SPINE) - 2)
    a, b, t = SPINE[i], SPINE[i + 1], place - i
    ds, dr = b[0] - a[0], b[1] - a[1]
    long = math.hypot(ds, dr)
    return (a[0] + ds * t, a[1] + dr * t, a[2] + (b[2] - a[2]) * t, dr / long, -ds / long)


def on_tail(share: float, turn: float, swell: float, lift: float = 0.0) -> tuple:
    s, row, radius, out_s, out_r = spine_at(share)
    reach = radius * swell + lift
    along = math.cos(math.radians(turn)) * reach
    dx = math.sin(math.radians(turn)) * reach
    return (0.0 if abs(dx) < .01 else dx), s + out_s * along, row + out_r * along


def build_tail() -> None:
    tube('tail core', [((0, s, r), radius) for s, r, radius in SPINE], 'leaf_shade', '07 tail', sides=8)
    for turn, tones, width, mirrored in TAIL_ROWS:
        for i, share in enumerate(TAIL_STEPS):
            end = share + TAIL_REACH
            s, row = spine_at((share + end) / 2)[:2]
            leaf(f'tail leaf {turn} {i}', on_tail(share, turn, .78), on_tail(end, turn, 1.0, TAIL_LIFT),
                 width * (1 - .08 * i), tones[i], '07 tail', (0, s, row), both=mirrored)
    for i, (tone, root, tip, width) in enumerate(PLUMES):
        leaf(f'tail plume {i}', root, tip, width, tone, '07 tail', (0, 800, 380), both=root[0] > 0)


def build() -> None:
    build_tail()
