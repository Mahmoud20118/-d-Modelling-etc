"""Wing feather rows and shoulder-guard studs (S3). Three rows fan from under the guard, top row outermost:
coverts (orange), secondaries (light orange), primaries (yellow, longest). Tips follow the side view:
(700, 445), (760, 450), (815, 440), (850, 390), (860, 335), and the front view's low tips near row 505.
Left and right are built separately with their own jitter, so the wings are not mirror copies."""
import math

from common import at, kit, posed, wing_pose
from covering import blade, chunk, jitter

G = '09 feathers'
ROWS = [  # name, root start, root end, tip start, tip end, count, width, colour, dx of the row (outer surface)
    ('secondary', (574, 288), (704, 268), (690, 410), (848, 346), 8, 34, 'orange_light', 149),
    ('primary', (584, 360), (700, 286), (640, 506), (862, 334), 9, 36, 'yellow', 141),
]
TIP_LEAN = 10          # tips lean this far toward the body (front view: the wing narrows at the bottom)
FACE_TWIST = .35       # front-edge blades: broad side turned this much toward the front
ROW_BULGE = 8          # px the middle of each row stands out from its ends (the folded wing is convex)
FAN_OUT = 6            # px the last (back) blade's tip opens out beyond the first one's: the fan spreads
STAGGER = 2            # neighbouring blades alternate this far in and out, so edges overlap in layers
TWIST_RANGE = (.2, .42)   # was (.15, .7): owner 2026-12-04, feathers stood up like hair in a lightning storm;   # each blade turns its broad side progressively more toward the front along the row
# the folded wing's front edge: the front view shows a broad stack of feathers hanging beside the body (x 32-150),
# the side view shows the same feathers behind the guard's front drop (s 520-600, r 300-470).
# (dx, s, root row, length, colour) per blade; tips point down and a little out, broad side faces forward
FRONT_EDGE = [(96, 566, 236, 70, 'orange'), (124, 574, 232, 76, 'orange'),
              (92, 572, 296, 80, 'orange_light'), (120, 580, 290, 86, 'orange_light'), (140, 590, 300, 78, 'orange'),
              (96, 582, 366, 92, 'yellow'), (124, 590, 360, 100, 'yellow'), (140, 600, 372, 86, 'orange_light'),
              (104, 600, 430, 84, 'yellow'), (130, 606, 426, 88, 'yellow')]
EDGE_SPREAD = 2        # tips move this far outward from their root (the 40-wide blades already reach the outline)
FRONT_WIDTH = 40
STUD_R, STUD_H = 8, 5  # stud radius and height, sheet px
STUD_SIDES = 6         # hexagonal knobs (8 sides cost 28 tris each; 6 cost 20)
STUDS_TOP = [(102, 614, 186), (106, 656, 184), (104, 700, 186)]     # on the guard top, facing up
STUDS_FRONT = [(142, 552, 262)]                                     # on the guard front drop, facing out


def wing(side: int) -> None:
    tag = 'R' if side > 0 else 'L'
    for name, r0, r1, t0, t1, count, width, colour, dx in ROWS:
        for i in range(count):
            t = i / (count - 1)
            root = (r0[0] + (r1[0] - r0[0]) * t + jitter(4), r0[1] + (r1[1] - r0[1]) * t + jitter(4))
            tip = (t0[0] + (t1[0] - t0[0]) * t + jitter(6), t0[1] + (t1[1] - t0[1]) * t + jitter(6))
            # owner 2026-12-04: the rows read as a wall. Each blade now sits on a curved wing (bulge mid-row), the fan
            # opens outward toward the back, neighbours alternate in and out, and each turns a little more than the
            # last, so the row is a layered fan of separate feathers, not one flat plane.
            ddx = dx + jitter(3) + ROW_BULGE * math.sin(math.pi * t) + (STAGGER if i % 2 else -STAGGER)
            tip_dx = ddx - TIP_LEAN + FAN_OUT * t
            twist = TWIST_RANGE[0] + (TWIST_RANGE[1] - TWIST_RANGE[0]) * t
            blade(f'{name} {tag}{i}', (side * ddx, root[0], root[1]), (side * tip_dx, tip[0], tip[1]),
                  width + jitter(3), 3.5, (side, -twist, -.08 * t), colour, G)


def front_edge(side: int) -> None:
    tag = 'R' if side > 0 else 'L'
    for i, (dx, s, r, length, colour) in enumerate(FRONT_EDGE):
        ddx = dx + jitter(3)
        root = (side * ddx, s + jitter(3), r + jitter(4))
        tip = (side * (ddx + EDGE_SPREAD + jitter(3)), s + 14, r + length + jitter(5))
        blade(f'edge {tag}{i}', root, tip, FRONT_WIDTH + jitter(3), 4, (side * .3, -1, 0), colour, G)


def stud(name: str, centre: tuple, axis: tuple) -> None:
    """round knob: two octagons along `axis` (up, or out along dx), wider at the base"""
    pts = []
    for lift, radius in ((0, STUD_R), (STUD_H, STUD_R * .82)):
        for k in range(STUD_SIDES):
            a = math.tau * k / STUD_SIDES
            u, v = math.cos(a) * radius, math.sin(a) * radius
            if axis[2]:              # facing up (r decreases)
                p = (centre[0] + u, centre[1] + v, centre[2] - lift)
            else:                    # facing out along dx
                p = (centre[0] + axis[0] * lift, centre[1] + u, centre[2] + v)
            pts.append(p)
    kit.hull(name, [at(*p) for p in pts], 'gold_dark', G)


COVERT_GRID = (228, 318, 26, 566, 746, 32)   # rows under the guard down to the flight feathers, columns s 566-746
COVERT_TONES = ('orange', 'orange_light', 'orange')


def wing_surf(a: float, b: float, side: int) -> tuple:
    """outer face of the folded wing: a = row, b = side column; leans in toward the body lower down and further
    back, like the wing core it covers"""
    dx = 150 - (a - 230) * .05 - (b - 600) * .02
    n = (side, -.15, -.1)
    k = (n[0] ** 2 + n[1] ** 2 + n[2] ** 2) ** .5
    return (side * dx, b, a), (n[0] / k, n[1] / k, n[2] / k)


def coverts(side: int) -> None:
    """owner pointer (purple phoenix reference): the wing top is tiled with pointed covert feathers in tiers"""
    tag = 'R' if side > 0 else 'L'
    a0, a1, da, b0, b1, db = COVERT_GRID
    for row in range(int((a1 - a0) / da) + 1):
        a = a0 + row * da
        shift = db / 2 if row % 2 else 0
        b = b0 + shift
        col = 0
        while b <= b1:
            chunk(f'covert plate {tag}{row}_{col}', wing_surf, a + jitter(3), b + jitter(4), da, db, side,
                  COVERT_TONES[(row + col) % 3], G)
            b += db
            col += 1


def build() -> None:
    with posed(wing_pose):           # same pose as wings.py, so feathers, plates and studs stay on the wing
        build_unposed()
    inner_face()


def build_unposed() -> None:
    for side in (1, -1):
        coverts(side)
        wing(side)
        front_edge(side)
        tag = 'R' if side > 0 else 'L'
        for i, (dx, s, r) in enumerate(STUDS_TOP):
            stud(f'stud top {tag}{i}', (side * dx, s, r), (0, 0, 1))
        for i, (dx, s, r) in enumerate(STUDS_FRONT):
            stud(f'stud front {tag}{i}', (side * dx, s, r), (side, 0, 0))


# coverage 2026-12-04 (owner: 'make sure everything is covered'): the wing's inner face (toward the body) showed bare
# core from the 3/4-back view. A few big plates tile it, built last (no covering.jitter calls) so nothing else moves.
INNER_GRID = (250, 430, 60, 560, 720, 55)     # rows, columns on the inner face; big cells to stay in budget


def inner_surf(a: float, b: float, side: int) -> tuple:
    dx = 96 - (a - 230) * .06 - (b - 600) * .03
    n = (-side, -.1, -.1)
    k = (n[0] ** 2 + n[1] ** 2 + n[2] ** 2) ** .5
    return (side * dx, b, a), (n[0] / k, n[1] / k, n[2] / k)


def inner_face() -> None:
    a0, a1, da, b0, b1, db = INNER_GRID
    with posed(wing_pose):
        for side in (1, -1):
            tag = 'R' if side > 0 else 'L'
            for row in range(int((a1 - a0) / da) + 1):
                b = b0 + (db / 2 if row % 2 else 0)
                col = 0
                while b <= b1:
                    chunk(f'inner plate {tag}{row}_{col}', inner_surf, a0 + row * da, b, da, db, side,
                          COVERT_TONES[(row + col) % 3], G)
                    b += db
                    col += 1
