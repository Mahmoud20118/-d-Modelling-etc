"""S3 covering helpers: one diamond feather blade, and points on the approved S2 surfaces (neck, torso, thigh) so
every blade roots on the real body. Surfaces are read from the S2 station tables, never retyped.
Points are (dx, s, r) sheet pixels; r grows DOWN, s grows toward the tail."""
import math
import random

from body import HIPS, NECK, TORSO, TORSO_POINTS
from common import at, kit
from limbs import SHIN, THIGH

SEED = 20261204                       # fixed seed: a rebuild gives the same feathers
RNG = random.Random(SEED)
SINK = 3                              # roots sit this far inside the surface so no blade floats


def jitter(amount: float) -> float:
    return RNG.uniform(-amount, amount)


def _sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def _add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    n = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
    return (0.0, 0.0, 0.0) if n < 1e-9 else _mul(a, 1 / n)


def blade(name: str, root: tuple, tip: tuple, width: float, thick: float, face: tuple, colour: str,
          group: str, widest: float = .42) -> object:
    """diamond feather: narrow root, widest at `widest` of the length, pointed tip, thickness along `face`
    (the direction the blade's broad side looks toward). 7 points, about 10 triangles."""
    axis = _norm(_sub(tip, root))
    across = _norm(_cross(axis, face))
    if across == (0.0, 0.0, 0.0):
        across = _norm(_cross(axis, (0, 0, 1)))
    up = _norm(_cross(across, axis))
    mid = _add(root, _mul(_sub(tip, root), widest))
    pts = [_add(root, _mul(across, width * .22)), _add(root, _mul(across, -width * .22)),
           _add(mid, _mul(across, width * .5)), _add(mid, _mul(across, -width * .5)),
           _add(mid, _mul(up, thick)), _add(mid, _mul(up, -thick * .6)), tip]
    return kit.hull(name, [at(*p) for p in pts], colour, group)[0]


def _lerp_station(stations: list, key: int, value: float) -> tuple:
    """linear interpolation of a station table on column `key` (clamped to the ends)"""
    rows = sorted(stations, key=lambda st: st[key])
    if value <= rows[0][key]:
        return rows[0]
    for a, b in zip(rows, rows[1:]):
        if value <= b[key]:
            t = (value - a[key]) / max(b[key] - a[key], 1e-9)
            return tuple(x + (y - x) * t for x, y in zip(a, b))
    return rows[-1]


# Coverage pass 2026-12-04 (owner: 'there are still some naked parts'): the cores are lofted POLYGONS (common.vring
# octagon, common.hring ten-gon) whose corners stand up to 17% outside the ellipse the surfaces used to follow, so
# the corner ridges (front of the neck, top of the back, thigh sides) poked through the tufts. Points now sit on the
# polygon itself: the ellipse direction is pushed out to the polygon edge. Unit coordinates (across, along/down).
VRING_POLY = [(.6, -1), (1, -.6), (1, .6), (.6, 1), (-.6, 1), (-1, .6), (-1, -.6), (-.6, -1)]
HRING_POLY = [(-.55, -1), (.55, -1), (.9, -.55), (1, 0), (.9, .55), (.6, 1), (-.6, 1), (-.9, .55), (-1, 0),
              (-.9, -.55)]
if TORSO_POINTS == 8:            # common.hring drops the upper shoulder pair
    HRING_POLY = [q for i, q in enumerate(HRING_POLY) if i not in (2, 9)]


def _poly_reach(poly: list, u: float, v: float) -> float:
    """distance along (u, v) from the centre to the polygon edge, in units of the (u, v) length"""
    best = 1e9
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        ex, ey = x1 - x0, y1 - y0
        den = u * ey - v * ex
        if abs(den) < 1e-12:
            continue
        t = (x0 * ey - y0 * ex) / den
        w = (x0 * v - y0 * u) / den
        if t > 0 and -1e-9 <= w <= 1 + 1e-9:
            best = min(best, t)
    return 1.0 if best == 1e9 else best


def upright_point(stations: list, r: float, theta: float, side: int = 1) -> tuple:
    """(point, outward normal) on an upright vring loft (cdx, cs, r, hx, hs); theta 0 = front (small s),
    90 = outside (+dx for side +1), 180 = back"""
    cdx, cs, _, hx, hs = _lerp_station(stations, 2, r)
    a = math.radians(theta)
    n = _norm((side * math.sin(a) * hs, -math.cos(a) * hx, 0))
    k = _poly_reach(VRING_POLY, math.sin(a), -math.cos(a))
    p = (side * cdx + side * hx * math.sin(a) * k, cs - hs * math.cos(a) * k, r)
    return _sub(p, _mul(n, SINK)), n


def neck_point(r: float, theta: float, side: int = 1) -> tuple:
    return upright_point(NECK, r, theta, side)


def thigh_point(r: float, theta: float, side: int = 1) -> tuple:
    return upright_point(THIGH, r, theta, side)


def torso_point(s: float, phi: float, side: int = 1) -> tuple:
    """(point, outward normal) on the torso loft at column s; phi 0 = top of the back, 90 = side, 180 = belly"""
    _, top, bot, half = _lerp_station(TORSO, 0, s)
    mid, rv = (top + bot) / 2, (bot - top) / 2
    a = math.radians(phi)
    n = _norm((side * math.sin(a) * rv, 0, -math.cos(a) * half))
    k = _poly_reach(HRING_POLY, math.sin(a), -math.cos(a))
    p = (side * half * math.sin(a) * k, s, mid - rv * math.cos(a) * k)
    return _sub(p, _mul(n, SINK)), n


# ---------------------------------------------------------------- wrapping plates (owner correction 2026-12-04:
# the sheet's plumage is big chunky plates that wrap the whole body, not small hanging blades)
PLATE_LIFT, PLATE_TIP_LIFT, PLATE_THICK = 3.0, 11.0, 6.0   # sheet px: top edge, lifted lower point, plate depth
RUMP_DEPTH = 60          # the rear-face search looks only this far forward from the torso's tail end


def neck_surf(a: float, b: float, side: int) -> tuple:
    """surface point and normal on the neck: a = row, b = angle (0 front, 90 outside, 180 back)"""
    p, n = upright_point(NECK, a, b, side)
    return _add(p, _mul(n, SINK)), n


# coverage pass 2026-12-04: the thigh's flat bottom showed round the knee from below, so the coat surface runs on
# past the thigh's last ring onto the top of the shin; the lowest tufts tuck over the knee instead of stopping short.
KNEE_DROP = 14                      # rows below the thigh's last ring
THIGH_COAT = THIGH + [(SHIN[0][0], SHIN[0][1] - 2, THIGH[-1][2] + KNEE_DROP, SHIN[0][3] + 2, SHIN[0][4] + 2)]


def thigh_surf(a: float, b: float, side: int) -> tuple:
    p, n = upright_point(THIGH_COAT, a, b, side)
    return _add(p, _mul(n, SINK)), n


def torso_surf(a: float, b: float, side: int) -> tuple:
    """surface point and normal on the torso: a = angle from the spine (0) down the side to the belly (180),
    b = side column s"""
    p, n = torso_point(b, a, side)
    return _add(p, _mul(n, SINK)), n


def hips_surf(a: float, b: float, side: int) -> tuple:
    p, n = upright_point(HIPS, a, b, side)
    return _add(p, _mul(n, SINK)), n


def _inside_torso(dx: float, s: float, r: float) -> bool:
    _, top, bot, half = _lerp_station(TORSO, 0, s)
    if s > TORSO[-1][0]:
        return False
    mid, rv = (top + bot) / 2, (bot - top) / 2
    u, v = dx / max(half, 1), (r - mid) / max(rv, 1)
    size = math.hypot(u, v)
    return size < 1e-9 or size <= _poly_reach(HRING_POLY, u / size, v / size)


def rump_surf(a: float, b: float, side: int) -> tuple:
    """the torso's REAR face, seen in the back view: a = row, b = dx from the centre line (side mirrors it).
    Walks forward from behind the body until it enters the torso; normal leans back and out."""
    dx = side * b              # signed (coverage pass): tufts left of the centre line cross it, so no bare seam
    deepest = TORSO[-1][0] - RUMP_DEPTH
    while True:                          # a corner outside the rear end is pulled toward the centre line
        s = TORSO[-1][0] + 2
        while s > deepest and not _inside_torso(dx, s, a):
            s -= 2
        if s > deepest or abs(dx) < 2:
            break
        dx *= .85
    _, top, bot, half = _lerp_station(TORSO, 0, s)
    mid, rv = (top + bot) / 2, (bot - top) / 2
    n = _norm((dx / max(half, 1), 1.4, (a - mid) / max(rv, 1)))
    return (dx, s, a), n


# the skull as an ellipsoid for the head plates (owner: the head is plated like the body). Centre and radii fit the
# S2 skull hull in head.py: s 452-552, rows 140-228, half width 50.
HEAD_C = (0, 505, 184)
HEAD_R = (50, 52, 44)                 # radius across (dx), along (s), up-down (r)


def head_surf(a: float, b: float, side: int) -> tuple:
    """point and normal on the skull: a = angle from the beak direction (0 = face front, 180 = back of the head),
    b = angle around that axis (0 = top, 90 = side, 180 = under the jaw). Increasing a runs AWAY from the face, so
    plates point back along the skull and fan outward around the face."""
    sa, ca = math.sin(math.radians(a)), math.cos(math.radians(a))
    sb, cb = math.sin(math.radians(b)), math.cos(math.radians(b))
    d = (side * sa * sb, -ca, -sa * cb)
    p = (HEAD_C[0] + HEAD_R[0] * d[0], HEAD_C[1] + HEAD_R[1] * d[1], HEAD_C[2] + HEAD_R[2] * d[2])
    n = _norm((d[0] / HEAD_R[0], d[1] / HEAD_R[1], d[2] / HEAD_R[2]))
    return p, n


def head_down_surf(a: float, b: float, side: int) -> tuple:
    """the skull with plates flowing DOWN like the neck rows: a = angle from the crown (0) to under the jaw (180),
    b = angle around the vertical from the back of the head (0) to the side (90) and the face (180)"""
    sa, ca = math.sin(math.radians(a)), math.cos(math.radians(a))
    sb, cb = math.sin(math.radians(b)), math.cos(math.radians(b))
    d = (side * sa * sb, sa * cb, -ca)
    p = (HEAD_C[0] + HEAD_R[0] * d[0], HEAD_C[1] + HEAD_R[1] * d[1], HEAD_C[2] + HEAD_R[2] * d[2])
    n = _norm((d[0] / HEAD_R[0], d[1] / HEAD_R[1], d[2] / HEAD_R[2]))
    return p, n


def chunk(name: str, surf, a: float, b: float, da: float, db: float, side: int, colour: str, group: str,
          reach: float = 1.45, tip_lift: float = None) -> object:
    """a thick faceted plate that HUGS the surface: top edge and side corners are sampled on the surface at (a, b)
    +- the cell size, the lower point is the chevron tip, lifted so the next row shows a layered edge.
    `a` runs DOWN the surface (rows), `b` runs across it. Plates are bigger than the grid cell, so they overlap."""
    tip = PLATE_TIP_LIFT if tip_lift is None else tip_lift
    corners = [(a - da * .55, b - db * .62, PLATE_LIFT), (a - da * .55, b + db * .62, PLATE_LIFT),
               (a + da * .35, b - db * .66, PLATE_LIFT + 2), (a + da * .35, b + db * .66, PLATE_LIFT + 2),
               (a + da * reach, b, tip)]
    pts = []
    for ca, cb, lift in corners:
        p, n = surf(ca, cb, side)
        pts.append(_add(p, _mul(n, lift)))
        if lift < tip:                                  # inner face, so the plate is a chunk, not a sheet
            pts.append(_add(p, _mul(n, lift - PLATE_THICK)))
    return kit.hull(name, [at(*q) for q in pts], colour, group)[0]


def shingle(name: str, root: tuple, normal: tuple, length: float, width: float, colour: str, group: str,
            down: float = .85, out: float = .35, back: float = 0.0, thick: float = 3.0) -> object:
    """a plumage blade rooted at `root`, pointing mostly down, a little out from the surface (and back)"""
    direction = _norm(_add(_add((0, 0, down), _mul(normal, out)), (0, back, 0)))
    tip = _add(root, _mul(direction, length))
    return blade(name, root, tip, width, thick, normal, colour, group)


# ---------------------------------------------------------------- tuft coat (owner 2026-12-04, 'Fur tuft lab'
# screenshot: about 550 clumps at about 7 tris each, evenly spaced plus gap-fill, hidden ones dropped; a dense layered
# coat for less than the plates). One tuft = a 6-point hull: root edge and two side corners hugging the surface, a
# lifted ridge, a pointed tip down the flow, and a buried keel so it is a lock, not a sheet. About 8 tris.
TUFT_MIN = .82          # spaced pass: no two tufts closer than this, in cell units (sa across rows, sb across columns)
TUFT_GAP = .62          # gap-fill pass: a probe point farther than this from every tuft gets one
TUFT_TRIES = 40         # dart throws per wanted tuft in the spaced pass
TUFT_PER_CELL = 1.15    # spaced pass aims for this many tufts per sa x sb cell
TUFT_WIDE = .8         # side corners at this share of sb (coverage pass: was .7; wider locks close the gaps)
TUFT_KEEL = False       # coverage pass: the buried keel (6-point hull, 8 tris) is dropped; the root edge sits ON the
                        # surface instead (5-point wedge, 6 tris), which pays for the new patches and wider coverage
TUFT_BASE = 2.5   # lift of the root edge and side corners (px)


def tuft(name: str, surf, a: float, b: float, sa: float, sb: float, side: int, colour: str, group: str,
         reach: float = 1.7, lift: float = 9.0) -> object:
    pts = []
    base = TUFT_BASE
    for ca, cb, up in ((a - sa * .45, b, base), (a - sa * .1, b - sb * TUFT_WIDE, base),
                       (a - sa * .1, b + sb * TUFT_WIDE, base), (a + sa * .45, b, lift * .65), (a + sa * reach, b, lift)):
        p, n = surf(ca, cb, side)
        pts.append(_add(p, _mul(n, up)))
    if TUFT_KEEL:
        p, n = surf(a + sa * .2, b, side)
        pts.append(_add(p, _mul(n, -3.0)))             # buried keel
    return kit.hull(name, [at(*q) for q in pts], colour, group)[0]


def coat_points(a_rng: tuple, b_rng: tuple, sa: float, sb: float, seed: int, skip=None) -> list:
    """evenly spaced tuft roots (dart throwing, fixed seed), then gap-fill probes on a fine grid; (a, b, kind)"""
    rng = random.Random(seed)
    (a0, a1), (b0, b1) = a_rng, b_rng

    def far(a, b, limit):
        return all(((a - pa) / sa) ** 2 + ((b - pb) / sb) ** 2 >= limit * limit for pa, pb, _ in pts)
    pts = []
    want = int((a1 - a0) / sa * (b1 - b0) / sb * TUFT_PER_CELL) + 1
    for _ in range(want * TUFT_TRIES):
        a, b = rng.uniform(a0, a1), rng.uniform(b0, b1)
        if (skip is None or not skip(a, b)) and far(a, b, TUFT_MIN):
            pts.append((a, b, 'spaced'))
            if len(pts) >= want:
                break
    a = a0
    while a <= a1:
        b = b0
        while b <= b1:
            if (skip is None or not skip(a, b)) and far(a, b, TUFT_GAP):
                pts.append((a, b, 'fill'))
            b += sb / 3
        a += sa / 3
    return sorted(pts)


# ---------------------------------------------------------------- coverage pass 2026-12-04 (owner: 'there are still
# some naked parts on the phoenix make sure everything is covered')
def inside_upright(stations: list, dx: float, s: float, r: float, margin: float = 0.0) -> bool:
    """is the sheet point inside an upright vring loft (right side given, mirrored)? margin shrinks the solid"""
    rows = [st[2] for st in stations]
    if not min(rows) + margin <= r <= max(rows) - margin:
        return False
    cdx, cs, _, hx, hs = _lerp_station(stations, 2, r)
    u, v = (abs(dx) - cdx) / max(hx - margin, 1), (s - cs) / max(hs - margin, 1)
    size = math.hypot(u, v)
    return size < 1e-9 or size <= _poly_reach(VRING_POLY, u / size, v / size)


def hips_cap_surf(a: float, b: float, side: int) -> tuple:
    """the flat bottom of the hip block between the thighs, seen from below: a = s (front to back), b = signed dx"""
    return (side * b, a, HIPS[-1][2]), (0.0, 0.0, 1.0)


def quad_surf(c00: tuple, c01: tuple, c10: tuple, c11: tuple, inside: tuple):
    """bilinear patch over a face of a solid (right side corners in sheet px, mirrored by side): a = 0..1 from the
    c00-c01 edge to the c10-c11 edge (the flow), b = 0..1 across; the normal points away from `inside`"""
    def lerp(p, q, t):
        return _add(p, _mul(_sub(q, p), t))

    def surf(a: float, b: float, side: int) -> tuple:
        top, bot = lerp(c00, c01, b), lerp(c10, c11, b)
        p = lerp(top, bot, a)
        n = _norm(_cross(_sub(bot, top), _sub(lerp(c01, c11, a), lerp(c00, c10, a))))
        if sum(x * y for x, y in zip(n, _sub(p, inside))) < 0:
            n = _mul(n, -1)
        return (side * p[0], p[1], p[2]), (side * n[0], n[1], n[2])
    return surf
