"""Skull Gorilla helpers. Coordinates are (dx, s, r) in SHEET px: dx sideways from the centre line (front view,
centre x = 202), s = side-view column (nose ~421, rump ~765, creature faces small s), r = sheet row (ground GROUND).
Head numbers come from the head close-up (CU px, see cu()), depths from the side view. Numbers: build/landmarks_s1.py."""
try:
    import bpy  # noqa: F401
    import kit
except ImportError:
    import forma_kit as kit

SCALE = 2            # kit px per sheet px
S0 = 263             # side column drawn at world y = 0 (s = side-view sheet x - 382, nose at s 0)
GROUND = 388         # ground row of the sheet (paw bottoms)
CU_X0, CU_R0 = 1355, 218     # head close-up: centre line x, brow-top row
CU_K = .46                   # close-up -> front/side-view scale (skull 200 px wide there, 92-95 px in the front view)
FRONT_BROW_ROW = 210         # row of the brow top in the front view

# S2 colours: sampled from the sheet and lifted by 1/0.7 for Forma's darker light (style-studs.md)
PALETTE = {'slate': '5d7690', 'slate_dark': '3c4e60', 'bone': 'ecd2b8', 'bone_light': 'f6e4d0', 'bone_dark': 'c9a98a',
           'slate_light': '7592ad', 'slate_mid': '678199', 'fur_core': '6d8fa5', 'void': '0e1316', 'mane_light': 'cfe6f0', 'mane_mid': '9ec3d8', 'mane_dark': '6d8fa5'}
kit.COLOURS.update(PALETTE)


def at(dx: float, s: float, r: float) -> tuple:
    return dx * SCALE, 700 + (s - S0) * SCALE, 995 - (GROUND - r) * SCALE


def cu(x: float, r: float) -> tuple:
    """head close-up px -> (dx, row) in the front view's sheet px (dx >= 0 is the creature's right half)"""
    return (x - CU_X0) * CU_K, FRONT_BROW_ROW + (r - CU_R0) * CU_K


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def shrink(poly: list, k: float) -> list:
    cx = sum(p[0] for p in poly) / len(poly)
    cr = sum(p[1] for p in poly) / len(poly)
    return [(cx + (x - cx) * (1 - k), cr + (r - cr) * (1 - k)) for x, r in poly]


def blk(name: str, poly: list, s_front, s_back: float, colour: str, group: str, bevel: float = .14,
        both: bool = False, bevel_depth: float = 3.0):
    """chiselled block: a (dx, row) outline extruded from the front plane to s_back. s_front is a number or a
    (s_at_top, s_at_bottom) pair, so the face can lean forward going down (a skull profile). The front face is the
    outline shrunk by `bevel`, joined to the full outline `bevel_depth` px behind it. The hull is convex."""
    rows = [p[1] for p in poly]
    top, bot = min(rows), max(rows)

    def sf(r):
        if not isinstance(s_front, tuple):
            return s_front
        return lerp(s_front[0], s_front[1], (r - top) / ((bot - top) or 1))
    small = shrink(poly, bevel)
    pts = [at(x, sf(r), r) for x, r in small]
    pts += [at(x, sf(r) + bevel_depth, r) for x, r in poly]
    pts += [at(x, s_back, r) for x, r in poly]
    return kit.hull(name, pts, colour, group, both=both)


def pocket(poly: list, s_front: float, s_back: float) -> list:
    """kit points of a cut volume through the outline from s_front to s_back"""
    return [at(x, s, r) for x, r in poly for s in (s_front, s_back)]


# ---------------------------------------------------------------- body helpers (S2b)
import math


def _sub(a, b): return tuple(x - y for x, y in zip(a, b))
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def _unit(a):
    n = math.sqrt(sum(x * x for x in a)) or 1.0
    return tuple(x / n for x in a)


def tube_ring(c: tuple, tangent: tuple, rx: float, rs: float, n: int = 8, p: float = .8) -> list:
    """octagonal ring around centre c=(dx, s, row), perpendicular to tangent; rx along the dx-ish axis, rs along s-ish"""
    t = _unit(tangent)
    n1 = _unit(_cross(t, (0, 1, 0))) if abs(t[1]) < .95 else (1, 0, 0)
    n2 = _unit(_cross(t, n1))
    pts = []
    for k in range(n):
        a = math.radians(180 / n + 360 / n * k)
        ca, sa = math.cos(a), math.sin(a)
        ca, sa = math.copysign(abs(ca) ** p, ca), math.copysign(abs(sa) ** p, sa)
        pts.append(tuple(c[i] + n1[i] * rx * ca + n2[i] * rs * sa for i in range(3)))
    return pts


def tube(name: str, centres: list, radii: list, colour: str, group: str, both: bool = False, n: int = 8) -> list:
    """faceted limb through centres [(dx, s, row)] with radii [(rx, rs)]: one convex hull per segment, rings square
    to the path, so bends and tapers are real facets (the pieces overlap at every joint through the shared ring)"""
    rings = []
    for i, c in enumerate(centres):
        a = centres[max(i - 1, 0)]
        b = centres[min(i + 1, len(centres) - 1)]
        rings.append(tube_ring(c, _sub(b, a), *radii[i], n=n))
    made = []
    for i in range(len(rings) - 1):
        pts = [at(*q) for q in rings[i] + rings[i + 1]]
        made += kit.hull(f'{name}{i}', pts, colour, group, both=both)
    return made


def blob(name: str, c: tuple, rx: float, rs: float, rr: float, colour: str, group: str, both: bool = False,
         lat: int = 3, lon: int = 8) -> list:
    """faceted ellipsoid (a chamfered ball) centred at c=(dx, s, row)"""
    pts = [at(c[0], c[1], c[2] - rr), at(c[0], c[1], c[2] + rr)]
    for i in range(1, lat + 1):
        phi = math.pi * i / (lat + 1)
        for k in range(lon):
            a = math.radians(180 / lon + 360 / lon * k)
            pts.append(at(c[0] + rx * math.sin(phi) * math.cos(a), c[1] + rs * math.sin(phi) * math.sin(a),
                          c[2] - rr * math.cos(phi)))
    return kit.hull(name, pts, colour, group, both=both)


def ring_h(row: float, dx: float, s0: float, s1: float, p: float = .7, n: int = 10) -> list:
    """horizontal rounded cross-section at sheet row: half-width dx, side columns s0..s1"""
    sc, sh = (s0 + s1) / 2, (s1 - s0) / 2
    pts = []
    for k in range(n):
        a = math.radians(180 / n + 360 / n * k)
        ca, sa = math.cos(a), math.sin(a)
        pts.append(at(dx * math.copysign(abs(ca) ** p, ca), sc + sh * math.copysign(abs(sa) ** p, sa), row))
    return pts


def mass(name: str, stations: list, colour: str, group: str, p: float = .7) -> list:
    """convex torso mass through stations [(row, half_dx, s_front, s_back)]"""
    return kit.hull(name, [q for st in stations for q in ring_h(*st[:1], st[1], st[2], st[3], p)], colour, group)


def box(name: str, dx0: float, dx1: float, s0: float, s1: float, r0: float, r1: float, colour: str, group: str,
        both: bool = False, bevel: float = .18) -> list:
    """chiselled block: outer faces pulled in by `bevel` of the smaller size"""
    b = bevel * min(dx1 - dx0, s1 - s0, r1 - r0) / 2
    pts = []
    for i, (dxa, sa, ra) in enumerate([(x, s, r) for x in (dx0, dx1) for s in (s0, s1) for r in (r0, r1)]):
        pts.append(at(dxa + (b if dxa == dx0 else -b), sa + (b if sa == s0 else -b), ra + (b if ra == r0 else -b)))
    pts += [at(x, s, r) for x, s, r in [(dx0 + b, s0, r0 + b), (dx1 - b, s0, r0 + b), (dx0 + b, s0, r1 - b),
                                         (dx1 - b, s0, r1 - b), (dx0 + b, s1, r0 + b), (dx1 - b, s1, r0 + b),
                                         (dx0 + b, s1, r1 - b), (dx1 - b, s1, r1 - b), (dx0, s0 + b, r0 + b),
                                         (dx0, s0 + b, r1 - b), (dx0, s1 - b, r0 + b), (dx0, s1 - b, r1 - b),
                                         (dx1, s0 + b, r0 + b), (dx1, s0 + b, r1 - b), (dx1, s1 - b, r0 + b),
                                         (dx1, s1 - b, r1 - b)]]
    return kit.hull(name, pts, colour, group, both=both)


# ---------------------------------------------------------------- measured ring stations (the Gorilla King method)
def trunk_ring(s: float, top: float, bottom: float, half: float) -> list:
    """vertical slice of the trunk at side column s: top row, bottom row, half-width from the front view.
    Narrow back, full flanks, narrower belly: an 8-point chamfered barrel (kit px)."""
    t = bottom - top
    pts = [(-half * .55, top), (half * .55, top), (half, top + t * .3), (half, bottom - t * .34),
           (half * .5, bottom), (-half * .5, bottom), (-half, bottom - t * .34), (-half, top + t * .3)]
    return [at(x, s, r) for x, r in pts]


def limb_ring(row: float, front: float, back: float, inner: float, outer: float, cut: float = .28) -> list:
    """horizontal slice of a limb at a sheet row: front/back side columns from the side view, inner/outer dx from the
    front view. 8 points, corners chamfered by `cut`, so each ring is its own measured rectangle."""
    wide, deep = (outer - inner) * cut, (back - front) * cut
    pts = [(inner + wide, front), (outer - wide, front), (outer, front + deep), (outer, back - deep),
           (outer - wide, back), (inner + wide, back), (inner, back - deep), (inner, front + deep)]
    return [at(x, s, row) for x, s in pts]


def skin_rings(name: str, rings: list, colour: str, group: str, both: bool = False) -> list:
    """closed skin through equal-length rings; mirrored for both=True"""
    return kit.skin(name, rings, lambda band, k: colour, group, both=both, split=False)


PALETTE_S3 = {'mane_light': 'cfe6f0', 'mane_mid': '9ec3d8', 'mane_dark': '6d8fa5', 'scar_tan': 'd9ae80',
              'scar_dark': '6b4a30'}
kit.COLOURS.update(PALETTE_S3)


# Thunder Wolf palette (S2 greys + S3/S4 accents), lifted for Forma's darker light like the gorilla's
PALETTE_WOLF = {'wolf_dark': '3f4a5a', 'wolf_mid': '71849c', 'wolf_light': 'a3b6cc', 'fur_white': 'eaf0f7', 'cyan': '35c6e6',
                'nose': '14161a', 'fang': 'ecd9b8', 'claw': '1a1d23', 'bolt': 'f5c518'}
kit.COLOURS.update(PALETTE_WOLF)
