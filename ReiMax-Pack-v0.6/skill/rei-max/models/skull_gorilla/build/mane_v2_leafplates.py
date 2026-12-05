"""Skull Gorilla S3: the ice-blue MANE as big chunky notched two-tone leaf plates (kit.leaf3), never thin strands.
 * head mane: three tiers of pointed leaves fanning around the skull (front view: wider than the shoulders, one tall
   tuft on top), each tier set further back so the tiers overlap like a lion's mane;
 * back mane: rows of overlapping leaves rooted ON the back surface from the neck down to the waist, brick pattern
   (every other row offset), longer toward the bottom, narrowing to a pointed V over the hips.
Numbers: head from trace/g_front_head.png, back from the side/back views (trace3_*.png). All constants named."""
import math

from common import at, kit
from sculpt import interp

G = '04 mane'
HEAD_C = (0, 262)                      # (dx, row) centre of the skull in the front view
SKULL_CORE = at(0, 520, 262)           # leaves face away from this point
TIERS = [  # (root radius, tip radius, count, start angle, s of root, width, tones)
    (54, 90, 11, -140, 470, 30, ('mane_light', 'mane_mid')),
    (68, 114, 13, -150, 486, 34, ('mane_mid', 'mane_dark')),
    (82, 140, 11, -135, 502, 38, ('mane_light', 'mane_dark')),
]
SPAN_DEG = 280                          # angle covered (from straight up, both ways), the chin is left open
TOP_TUFT = dict(root=(0, 484, 214), tip=(0, 500, 118), width=40)
ASPECT_X, ASPECT_Y = 1.25, .95          # the mane is wider than tall in the front view
BACK_ROWS = list(range(204, 424, 15))
BACK_HALF = [(200, 62), (215, 94), (250, 106), (300, 104), (340, 98), (380, 88), (420, 62)]
SHOULDER_EXTRA = 26                     # upper rows reach out over the shoulders
SPACING, LEAF_W = 34, 36
BACK_S = [(196, 585), (206, 640), (235, 660), (262, 690), (300, 703), (340, 710), (380, 720), (420, 735), (432, 738)]
V_START = 372                           # from here the rows narrow into the pointed V over the hips


PLATE_THICK, PLATE_WIDEST = .30, .50          # chunky, broad plates (a thin kit leaf read as a shard)
HEAD_NORMAL, BACK_NORMAL = (0, -1, 0), (0, .8, .6)    # world axes: Y+ is back, Z+ is up


def leaf(name, root, tip, width, tones, normal=HEAD_NORMAL, pick=0):
    kit.leaf(name, at(*root), at(*tip), width * 2, tones[pick % 2], G, normal=normal, thick=PLATE_THICK,
             widest=PLATE_WIDEST)


def head_mane() -> None:
    for t, (r0, r1, n, a0, s_root, width, tones) in enumerate(TIERS):
        for i in range(n):
            phi = math.radians(a0 + i * SPAN_DEG / (n - 1) * (1 if t != 1 else 1))
            dx0, row0 = HEAD_C[0] + r0 * math.sin(phi) * ASPECT_X, HEAD_C[1] - r0 * math.cos(phi) * ASPECT_Y
            dx1, row1 = HEAD_C[0] + r1 * math.sin(phi) * ASPECT_X, HEAD_C[1] - r1 * math.cos(phi) * ASPECT_Y
            if abs(math.degrees(phi)) < 6 and t == 2:
                continue                                              # the top tuft stands in for the middle leaf
            leaf(f'head{t}_{i}', (dx0, s_root, row0), (dx1, s_root + 14, row1), width, tones, HEAD_NORMAL, i)
    leaf('top_tuft', TOP_TUFT['root'], TOP_TUFT['tip'], TOP_TUFT['width'] * 1.2, ('mane_light', 'mane_mid'))


def back_half(row: float) -> float:
    return interp(BACK_HALF, row) + (SHOULDER_EXTRA if row < 260 else 0)


def back_mane() -> None:
    for k, row in enumerate(BACK_ROWS):
        w = back_half(row) - 6
        if row > V_START:
            w = max(0.0, w - (row - V_START) * 1.7)                  # narrow into the V
        n = max(1, int(2 * w / SPACING) + 1)
        offset = (SPACING / 2) if k % 2 else 0.0                      # brick pattern
        length = 36 + (row - 200) * .2
        tones = ('mane_light', 'mane_mid') if k % 2 == 0 else ('mane_mid', 'mane_dark')
        for i in range(n):
            dx = (i - (n - 1) / 2) * SPACING + (offset if n > 1 else 0)
            if abs(dx) > w + 4:
                continue
            s_surf = interp(BACK_S, row) - (dx / max(w, 30)) ** 2 * 12
            leaf(f'back{k}_{i}', (dx, s_surf - 4, row), (dx * .96, s_surf + length * .5, row + length), LEAF_W * 1.15, tones, BACK_NORMAL, i)
    leaf('v_tip', (0, 724, 400), (0, 765, 462), 46, ('mane_mid', 'mane_dark'), BACK_NORMAL)


def build() -> None:
    head_mane()
    back_mane()
