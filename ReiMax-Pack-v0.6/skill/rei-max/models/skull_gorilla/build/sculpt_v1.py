"""Sculpted muscle: the surface itself swells and pinches (rules.md N-3), no stuck-on parts.
 * torso = ONE skin through horizontal rings (one every 5-12 rows). Each ring is an outline (dx, s) whose front points are
   pushed forward/back by `front_mod(row, |dx|)`: pec lobes with a shelf under them, a sternum groove, clavicle ridge,
   three ab segments with creases and a centre groove;
 * limbs are the measured ring tables refined to ~12 row steps with muscle swells (`swell`) added on top.
Numbers (row, front s, back s, half dx) are read off trace/parts/torso.png and trace/g_front_body.png."""
import math

from common import at, kit

# torso silhouette by row (sheet px): front s, back s (mane base line), half dx visible from the front
FRONT_S = [(196, 540), (212, 512), (240, 498), (280, 494), (310, 491), (340, 493), (360, 498), (380, 510), (395, 528),
           (410, 552), (432, 585)]
BACK_S = [(196, 585), (206, 640), (235, 660), (262, 690), (300, 703), (340, 710), (380, 720), (420, 735), (432, 738)]
HALF = [(196, 50), (212, 78), (240, 92), (260, 98), (290, 100), (320, 92), (345, 80), (360, 68), (380, 54), (400, 50),
        (420, 56), (432, 50)]
PEC_PROFILE = [(280, 0), (296, 14), (312, 24), (328, 24), (341, 19), (347, 0)]   # forward bulge; the drop at 347 is the pec shelf
FRONT_U = [-1, -.8, -.6, -.42, -.26, -.12, -.03, .03, .12, .26, .42, .6, .8, 1]   # 14 front points across the width
BACK_U = [.8, .4, 0, -.4, -.8]
AB_PERIOD, AB_PHASE = 19.0, 357.0       # ab segment pitch in rows; bulges centre on 357, 376, 395, creases between
ROWS = [196, 204, 212, 220, 228, 236, 246, 256, 266, 276, 284, 290, 296, 302, 308, 314, 320, 326, 332, 338, 342, 346,
        350, 355, 360, 365, 370, 375, 380, 385, 390, 395, 400, 405, 410, 417, 424, 432]


def interp(table: list, x: float) -> float:
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return table[-1][1]


def bump(x: float, centre: float, width: float) -> float:
    t = abs(x - centre) / width
    return 0.0 if t >= 1 else (1 - t * t) ** 2


def front_mod(row: float, n: float) -> float:
    """how far (px) the front surface at |dx| = n is pushed FORWARD (negative = pinched back) at this row"""
    m = interp(PEC_PROFILE, row) * bump(n, 46, 40) if 280 <= row <= 347 else 0.0
    if 285 <= row <= 410:
        m -= 9.0 * bump(n, 0, 10) * min(1.0, (row - 284) / 22.0) * (1.0 if row < 350 else .85)   # fades in under the neck                   # sternum / linea alba groove
    if 212 <= row <= 232:
        m += 6.0 * bump(n, 55, 28) * bump(row, 222, 12)                          # clavicle ridge
    if 348 <= row <= 410:
        seg = math.cos(2 * math.pi * (row - AB_PHASE) / AB_PERIOD)
        fade = bump(n, 22, 36) if n > 4 else 1.0
        edge = min(1.0, (row - 346) / 6.0, (412 - row) / 6.0)
        m += (5.5 + 6.5 * seg) * fade * edge                                      # bulge on the segments, crease between
        m += 4.0 * bump(n, 54, 14) * edge                                         # oblique ridge at the flank
    return m


def torso_ring(row: float) -> list:
    front, back, half = interp(FRONT_S, row), interp(BACK_S, row), interp(HALF, row)
    mid, depth = (front + back) / 2, (back - front) / 2
    pts = []
    for u in FRONT_U:
        x = half * u
        curve = 1 - math.sqrt(max(0.0, 1 - u * u)) * .82                         # the front rounds back toward the flanks
        s = front + (mid - front) * curve * .9 - front_mod(row, abs(x))
        pts.append((x, s))
    pts.append((half, mid))
    for u in BACK_U:
        x = half * u
        pts.append((x, back - depth * .34 * (1 - math.sqrt(max(0.0, 1 - u * u)) * .55)))
    pts.append((-half, mid))
    return [at(x, s, row) for x, s in pts]


def build_torso(group: str) -> None:
    kit.skin('trunk', [torso_ring(r) for r in ROWS], lambda band, k: 'slate', group, split=False)


# ---------------------------------------------------------------- limbs
def refine(rings: list, step: float = 18.0) -> list:
    """(row, front, back, inner, outer) tables -> the same silhouette sampled every ~step rows"""
    rings = sorted(rings)
    out = []
    for a, b in zip(rings, rings[1:]):
        n = max(1, round((b[0] - a[0]) / step))
        for i in range(n):
            t = i / n
            out.append(tuple(a[k] + (b[k] - a[k]) * t for k in range(5)))
    out.append(rings[-1])
    return out


def swell(rings: list, row: float, width: float, front: float = 0.0, back: float = 0.0, outer: float = 0.0,
          inner: float = 0.0) -> list:
    """add a muscle belly centred on `row`: pushes the front/back/outer/inner edges of the rings near it"""
    res = []
    for r, f, b, i, o in rings:
        g = bump(r, row, width)
        res.append((r, f - front * g, b + back * g, i - inner * g, o + outer * g))
    return res
