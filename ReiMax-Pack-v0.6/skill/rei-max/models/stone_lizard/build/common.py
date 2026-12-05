"""Stone Lizard S2 helpers: sheet px -> kit px, and the few solid makers every part family uses.

Coordinates are (dx, s, r): dx sideways from the centre line (front view, already scaled by FRONT_SCALE),
s = side-view sheet column (snout ~315, rump ~820), r = sheet row (ground GROUND). Numbers: build/landmarks.py.
"""
import math

try:
    import bpy  # noqa: F401
    import kit
except ImportError:
    import forma_kit as kit

SCALE = 2              # kit px per sheet px
S0 = 560               # side column at world y = 0
GROUND = 488           # ground row
FRONT_SCALE = .95      # the front view is drawn ~5% larger than the side view (eye height 216 vs 207 px)
BEVEL = .16            # share of a slab's size pulled in on its outer faces (crisp chiselled corners)

# S4 colours (2026-12-04): sampled from the sheet's side view (stone pixels at the 20/50/80% brightness marks:
# #1b1a19, #373534, #5b5a5a; orange #fca818; bone #d7cbbf), greys lifted by 1/0.7 for Forma's darker light
STONE = {'stone': '4e4c4a', 'stone_dark': '272625', 'stone_light': '828181', 'orange': 'fca818',
         'bone': 'e6ded0', 'bone_dark': 'b8ae9e', 'void': '141214'}
kit.COLOURS.update(STONE)


def fw(dx: float) -> float:
    """front-view half-width in sheet px -> side-view scale"""
    return dx * FRONT_SCALE


def at(dx: float, s: float, r: float) -> tuple:
    return dx * SCALE, 700 + (s - S0) * SCALE, 995 - (GROUND - r) * SCALE


def _shrink(poly: list, k: float) -> list:
    cs = sum(p[0] for p in poly) / len(poly)
    cr = sum(p[1] for p in poly) / len(poly)
    return [(cs + (s - cs) * (1 - k), cr + (r - cr) * (1 - k)) for s, r in poly]


def slab(name: str, poly: list, half: float, colour: str, group: str, dx0: float = 0.0,
         both: bool = False, bevel: float = BEVEL, inner: float = None, drop: float = 0.0) -> list:
    """side-view polygon [(s, r)] pushed out to +-half around dx0; the outer faces are bevelled.
    inner: half-width on the body side (dx0 - inner); defaults to half.
    drop: rows the +x face sits lower than the -x face (a roof-like slope seen from the front)."""
    inner = half if inner is None else inner
    small = _shrink(poly, bevel)
    hi, lo = drop / 2, -drop / 2
    pts = []
    for s, r in poly:
        pts += [at(dx0 + half * (1 - bevel * .6), s, r + hi), at(dx0 - inner * (1 - bevel * .6), s, r + lo)]
    for s, r in small:
        pts += [at(dx0 + half, s, r + hi), at(dx0 - inner, s, r + lo)]
    return kit.hull(name, pts, colour, group, both=both)


def ring(s: float, top: float, bot: float, half: float, top_w: float = .62, bot_w: float = .72) -> list:
    """8-point chamfered cross-section at side column s"""
    mid = (top + bot) / 2
    pts = [(-half * top_w, s, top), (half * top_w, s, top), (half, s, top + (mid - top) * .45),
           (half, s, mid + (bot - mid) * .45), (half * bot_w, s, bot), (-half * bot_w, s, bot),
           (-half, s, mid + (bot - mid) * .45), (-half, s, top + (mid - top) * .45)]
    return [at(*p) for p in pts]


def loft(name: str, stations: list, colour: str, group: str, **shape) -> list:
    """ring skin through stations [(s, top, bot, half)]"""
    return kit.skin(name, [ring(*st, **shape) for st in stations], lambda band, side: colour, group, split=False)


def chunk(name: str, a: tuple, b: tuple, ra: float, rb: float, colour: str, group: str,
          both: bool = False, flat: float = 1.0) -> list:
    """octagonal block between two centres a=(dx, s, r) and b, radii ra -> rb (sheet px).
    The cross-section lies across the a->b direction in the side plane; flat scales the sideways radius."""
    ds, dr = b[1] - a[1], b[2] - a[2]
    ln = math.hypot(ds, dr) or 1
    ns, nr = -dr / ln, ds / ln                    # in-plane normal
    pts = []
    for (dx, s, r), rad in ((a, ra), (b, rb)):
        for k in range(8):
            ang = math.pi / 8 + k * math.pi / 4
            c, w = math.cos(ang) * rad, math.sin(ang) * rad * flat
            pts.append(at(dx + w, s + ns * c, r + nr * c))
    return kit.hull(name, pts, colour, group, both=both)


ROUND = .6             # core roundness under the traced armour: round 4 value, the look the owner chose (2026-12-04)


MASS_SIDES = 8          # S4 trim: torso core rings (hidden under the armour but for the seams); S2/S3 used 12


def ring12(s: float, top: float, bot: float, half: float, p: float = ROUND, n: int = None) -> list:
    """rounded cross-section (superellipse) at side column s, MASS_SIDES points"""
    mid, vh = (top + bot) / 2, (bot - top) / 2
    n = n or MASS_SIDES
    pts = []
    for k in range(n):
        a = math.radians(180 / n + 360 / n * k)
        c, sn = math.cos(a), math.sin(a)
        pts.append(at(half * math.copysign(abs(c) ** p, c), s, mid + vh * math.copysign(abs(sn) ** p, sn)))
    return pts


def mass(name: str, stations: list, colour: str, group: str) -> list:
    """rounded faceted mass: hull of 12-point rings at stations [(s, top, bot, half)]"""
    return kit.hull(name, [p for st in stations for p in ring12(*st)], colour, group)


COLUMN_SIDES = 6        # S4 trim: leg blocks use 6-sided rings (S2/S3 used 12); they sit under the leg plates


def column(name: str, rows: list, dx0: float, colour: str, group: str, both: bool = True, p: float = ROUND,
           sides: int = None) -> list:
    """rounded leg block: hull of horizontal rings [(row, s_centre, s_half, dx_half)], COLUMN_SIDES points each"""
    n = sides or COLUMN_SIDES
    pts = []
    for r, sc, sl, xh in rows:
        for k in range(n):
            a = math.radians(180 / n + 360 / n * k)
            c, sn = math.cos(a), math.sin(a)
            pts.append(at(dx0 + xh * math.copysign(abs(c) ** p, c), sc + sl * math.copysign(abs(sn) ** p, sn), r))
    return kit.hull(name, pts, colour, group, both=both)
