"""Ash Phoenix v2: shared mapping, colours and solid helpers (kit style, runs in Blender or tools/forma_kit.py).

Every point is (dx, s, r) in sheet pixels of refs/sheet.png, measured from the gridded crops in trace/:
  dx = sideways from the front-view centre line (sheet column FRONT_CENTRE)
  s  = side-view sheet column (beak tip about 400, tail tips about 915; the side view faces left = the nose is small s)
  r  = sheet row (crest tip 37, ground GROUND)
"""
import math

try:
    import bpy  # noqa: F401  (present only inside Blender)
    import kit
except ImportError:
    import forma_kit as kit

FRONT_CENTRE = 203          # front-view mirror line, sheet column
GROUND = 667                # ground row
MID_S = 600                 # side column that maps to world y = 0
SCALE = 2                   # kit pixels per sheet pixel

COLOURS = {                 # S4: sampled from refs/sheet.png, lifted for Forma's darker light (sheet gold fdb444
    # rendered c1943e at the first S4 try, about 0.7x; black plumage rendered near pure black)
    'plume': '4a454c', 'plume_light': '68626e', 'plume_dark': '302b34',
    'orange': 'ff7418', 'orange_light': 'ffa22c', 'red': 'e8401a', 'yellow': 'ffcc22',
    'gold': 'ffc24c', 'gold_dark': 'e09c30', 'beak': 'ffc454', 'eye': 'fff25a', 'void': '140d10',
}


# Wing pose (owner 2026-12-04, griffin reference: 'the wings weren't straight, they were angled'). Every wing point
# (cores, guards, studs, plates, blades, bone) turns about the shoulder joint, so the folded wing leans out from the
# body toward its back and bottom and its back end sweeps up. Angles in degrees, applied sweep -> lean -> splay.
WING_PIVOT = (90, 560, 230)  # shoulder joint (dx, s, r)
WING_SWEEP = 7               # pitch: points behind the shoulder rise (the tip sweeps up and back)
WING_LEAN = 10               # roll about the body's long axis: points below the shoulder swing out
WING_SPLAY = 4               # yaw about the vertical: points behind the shoulder swing out
WING_TUCK = 10               # after the turn the whole wing moves this far toward the body (keeps the front width)
_POSE = None                 # the active point transform; wings.py and wing_feathers.py switch it on with posed()


def _turn(u: float, v: float, deg: float) -> tuple:
    c, k = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return u * c - v * k, u * k + v * c


def wing_pose(dx: float, s: float, r: float) -> tuple:
    """rigid turn of one wing point about WING_PIVOT; the left wing (dx < 0) is the mirror image"""
    sign = -1 if dx < 0 else 1
    x, y, z = abs(dx) - WING_PIVOT[0], s - WING_PIVOT[1], r - WING_PIVOT[2]   # z grows DOWN like the sheet rows
    z, y = _turn(z, y, WING_SWEEP)         # back (y > 0) goes up (z smaller)
    z, x = _turn(z, x, WING_LEAN)          # low (z > 0) goes out (x larger)
    x, y = _turn(x, y, -WING_SPLAY)        # back (y > 0) goes out
    return sign * (x + WING_PIVOT[0] - WING_TUCK), y + WING_PIVOT[1], z + WING_PIVOT[2]


class posed:
    """with posed(wing_pose): every at() inside passes through the pose"""
    def __init__(self, fn):
        self.fn = fn

    def __enter__(self):
        global _POSE
        self.prev, _POSE = _POSE, self.fn

    def __exit__(self, *exc):
        global _POSE
        _POSE = self.prev


def at(dx: float, s: float, r: float) -> tuple:
    """sheet pixels -> kit pixels (x, u, v); kit v 995 is world z 0, so the ground row sits at z 0"""
    if _POSE is not None:
        dx, s, r = _POSE(dx, s, r)
    return dx * SCALE, 700 + (s - MID_S) * SCALE, 995 - (GROUND - r) * SCALE


def mass(name: str, pts: list, colour: str, group: str) -> object:
    """centred solid: give the right half (dx >= 0); the left half is mirrored in"""
    full = list(pts) + [(-x, s, r) for x, s, r in pts if x]
    return kit.hull(name, [at(*p) for p in full], colour, group)[0]


def pair(name: str, pts: list, colour: str, group: str) -> list:
    """left and right copies of a solid given on the + side"""
    return kit.hull(name, [at(*p) for p in pts], colour, group, both=True)


def hring(s: float, top: float, bot: float, half: float, tw: float = .55, bw: float = .6, sh: float = .9,
          points: int = 10) -> list:
    """ten-point cross-section across the body at side column s (flat top and belly, shoulders, sides)"""
    mid = (top + bot) / 2
    pts = [(-half * tw, s, top), (half * tw, s, top), (half * sh, s, top + (mid - top) * .45), (half, s, mid),
           (half * sh, s, mid + (bot - mid) * .55), (half * bw, s, bot), (-half * bw, s, bot),
           (-half * sh, s, mid + (bot - mid) * .55), (-half, s, mid), (-half * sh, s, top + (mid - top) * .45)]
    if points == 8:          # budget: drop the upper shoulder pair (the torso is fully under plates)
        pts = [p for i, p in enumerate(pts) if i not in (2, 9)]
    return [at(*p) for p in pts]


def vring(cdx: float, cs: float, r: float, hx: float, hs: float, cham: float = .4) -> list:
    """eight-point cross-section of an upright limb or neck at row r, centred on (cdx, cs)"""
    c = 1 - cham
    pts = [(cdx + hx * c, cs - hs, r), (cdx + hx, cs - hs * c, r), (cdx + hx, cs + hs * c, r),
           (cdx + hx * c, cs + hs, r), (cdx - hx * c, cs + hs, r), (cdx - hx, cs + hs * c, r),
           (cdx - hx, cs - hs * c, r), (cdx - hx * c, cs - hs, r)]
    return [at(*p) for p in pts]


def body_skin(name: str, stations: list, colour: str, group: str, **shape) -> object:
    """horizontal loft through hring stations (s, top, bot, half)"""
    return kit.skin(name, [hring(*st, **shape) for st in stations], lambda band, side: colour, group,
                    split=False)[0]


def limb_skin(name: str, stations: list, colour: str, group: str, both: bool = True) -> list:
    """upright loft through vring stations (cdx, cs, r, hx, hs), right side given; both=True mirrors it"""
    return kit.skin(name, [vring(*st) for st in stations], lambda band, side: colour, group, both=both, split=False)


def spike(name: str, root: tuple, tip: tuple, width: float, thick: float, colour: str, group: str,
          normal: tuple = (1, 0, 0), belly: float = .32) -> list:
    """faceted pointed blade from root to tip (sheet points); mirrored when it is off the centre line"""
    both = bool(root[0] or tip[0])
    return kit.shard(name, at(*root), at(*tip), width * SCALE, thick * SCALE, colour, group, normal=normal,
                     both=both, belly=belly)
