"""Skull Gorilla S3 claw scars: a raised tan rim around REAL recessed slashes. Each scar = a tan patch hull a few px proud
of the body with three diagonal slash pockets cut through it, over a dark-brown plate so the grooves read dark.
Placement from the sheet: chest diagonal, both shoulders, both hind thighs (front view, sheet px, dx from centre)."""
import math

from common import at, kit

G = '05 scars'
JAG = [1.0, .78, 1.0, .84, 1.0, .76, 1.0, .86]                        # fixed jagged radius per corner (deterministic)
# (name, dx, row, front s (surface), half width, half height, rotation deg)
SCARS = [('chest', 52, 338, 484, 36, 30, -28), ('shoulder_r', 104, 282, 514, 28, 24, 24),
         ('shoulder_l', -104, 282, 514, 28, 24, -24), ('thigh_r', 48, 412, 626, 22, 22, 20),
         ('thigh_l', -48, 412, 626, 22, 22, -20)]
RIM, DEPTH, SLASH_W, GROOVES = 3.0, 18.0, 3.4, (-10, 0, 10)


def rot(x, y, deg):
    a = math.radians(deg)
    return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)


def poly(dx, row, hw, hh, deg, scale=1.0):
    return [rot(hw * scale * j * math.cos(math.radians(45 * i)), hh * scale * j * math.sin(math.radians(45 * i)), deg)
            for i, j in enumerate(JAG)]


def build() -> None:
    for name, dx, row, s, hw, hh, deg in SCARS:
        outline = poly(dx, row, hw, hh, deg)
        pts = [at(dx + x, s - RIM, row + y) for x, y in outline] + [at(dx + x, s + DEPTH, row + y) for x, y in outline]
        patch = kit.hull(f'{name}_rim', pts, 'scar_tan', G)
        under = [at(dx + x, s + DEPTH - 3, row + y) for x, y in poly(dx, row, hw, hh, deg, .86)] + \
                [at(dx + x, s + DEPTH + 1, row + y) for x, y in poly(dx, row, hw, hh, deg, .86)]
        kit.hull(f'{name}_floor', under, 'scar_dark', G)
        for g in GROOVES:                                             # three slashes across the patch, real pockets
            cx, cy = rot(0, g, deg + 90 - 55)
            half = hw * .78
            ends = [rot(-half, -SLASH_W / 2, deg - 25), rot(half, -SLASH_W / 2, deg - 25),
                    rot(half, SLASH_W / 2, deg - 25), rot(-half, SLASH_W / 2, deg - 25)]
            cut_pts = [at(dx + cx + x, s - RIM - 2, row + cy + y) for x, y in ends] + \
                      [at(dx + cx + x, s + DEPTH - 3, row + cy + y) for x, y in ends]
            kit.cut(patch, cut_pts)
