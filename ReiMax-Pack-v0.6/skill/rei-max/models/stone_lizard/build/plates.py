"""Stone Lizard plate armour (owner 2026-12-04: "this one was better, make the armor like this").

Built with the shared tool tools/armour/traced_armour.py (method: tools/armour/armour.md): the sheet's traced plates
(trace/facets.json from tools/trace/facet_parts.py) seated on the dark core. This file only says where the core
surface is (torso masses body.CHEST/MIDDLE/HIPS, leg columns legs.FRONT/HIND) and which zones get plates.
"""
import math
import sys
from pathlib import Path

import body
import legs
from common import FRONT_SCALE, GROUND, ROUND, at, kit

SKILL = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(SKILL / 'tools' / 'armour'))
import traced_armour as ta  # noqa: E402

G = '03 plates'
FACETS = Path(__file__).resolve().parent.parent / 'trace' / 'facets.json'
FRONT_CX = 162.5         # front view mirror line (landmarks.py)
BACK_CX = 1010           # back view mirror line
SKIP_S = (396, 800)      # side view: body and legs between the snout and the tail tip
SPINE_R = 270            # side view: plates centred above this row are the spine chain's and the top bands' zone
TOP_EDGE_R = 300         # side view: a plate centred above this row whose corner leaves the torso is the bands' zone
HEAD_S = 478             # side view: plates centred in front of this column are the head's (head.py), unless on a leg
CHEST_BOT = 426          # front view: lowest chest row; below it, between the legs, is open
TOP_S = (486, 788, 40)  # S4: runs to the end of the hips (790); the last plate is shorter   # top-of-back coverage plates: first column, last column, plate length (side px)
FRONT_LIFT = 1.6         # round 7 (owner: "make the armour pieces taller"): front plates stand out further
FLANK_R = 340           # back view: below this row a plate past the narrowed core still gets a surface (above it the side plates cover)
TOP_BANDS = ((32, 56), (56, 82))   # S4: both bands kept (dropping the lower one bared the back from above)   # degrees up from the side (90 = spine line, covered by the spine chain)


def _between(st: list, s: float):
    """interpolated (top, bot, half) of a mass at side column s, or None outside it"""
    for (s0, t0, b0, h0), (s1, t1, b1, h1) in zip(st, st[1:]):
        if s0 <= s <= s1:
            k = (s - s0) / (s1 - s0)
            return t0 + (t1 - t0) * k, b0 + (b1 - b0) * k, h0 + (h1 - h0) * k
    return None


def body_dx(s: float, r: float) -> float:
    """half-width of the core at (s, r): widest of the three torso masses (superellipse section)"""
    best = 0.0
    for st in (body.CHEST, body.MIDDLE, body.HIPS):
        sec = _between(st, s)
        if not sec:
            continue
        top, bot, half = sec
        mid, vh = (top + bot) / 2, (bot - top) / 2
        u = max(-1.0, min(1.0, (r - mid) / vh))
        sn = math.copysign(abs(u) ** (1 / ROUND), u)
        best = max(best, half * max(0.0, 1 - sn * sn) ** (ROUND / 2))
    return best


def leg_of(s: float, r: float):
    for parts, (lo, hi) in ((legs.FRONT, (404 if r > 440 else 430, 540)), (legs.HIND, (604, 730))):
        if lo <= s <= hi and r > (320 if parts is legs.FRONT else 338):   # front leg reaches up into the shoulder
            return parts
    return None


def leg_section(parts: dict, r: float):
    """(s_centre, s_half, dx_half) of the widest leg block at row r"""
    best = None
    for _, rows in parts.values():
        for (r0, c0, l0, x0), (r1, c1, l1, x1) in zip(rows, rows[1:]):
            if r0 <= r <= r1:
                k = (r - r0) / (r1 - r0)
                sec = (c0 + (c1 - c0) * k, l0 + (l1 - l0) * k, (x0 + (x1 - x0) * k) * FRONT_SCALE)
                if best is None or sec[2] > best[2]:
                    best = sec
    return best


def _clamped(parts: dict, r: float):
    rows = [row[0] for _, rs in parts.values() for row in rs]
    return leg_section(parts, max(min(rows), min(max(rows), r)))


def side_dx(s, r, cs, cr):
    leg = leg_of(cs, cr)
    if leg:
        return body.fw(79) + _clamped(leg, r)[2]
    if cs < HEAD_S:
        return ta.ZONE                                               # head: built by head.py
    if cr < SPINE_R:
        return ta.ZONE                                               # above the torso: spine chain and top bands
    half = body_dx(s, r)
    if half <= 0 and cr < TOP_EDGE_R:
        return ta.ZONE                                               # flank top edge reaching past the back line: bands
    return half


def leg_face(parts: dict, r: float, facing: int) -> float:
    """front (-1) or back (+1) side column of a leg at row r, clamped to the leg's rows (shoulder top to sole)"""
    sec = _clamped(parts, r)
    return sec[0] + facing * sec[1]


HOLD = 14                # side px a plate corner may sit from its plate centre's surface (plates stay plates, not rods)
FRONT_COLS = range(440, 622, 2)
REAR_COLS = range(834, 700, -2)


def _scan(adx: float, r: float, cols):
    """first side column (in scan order) where the core reaches out to adx at row r, or None"""
    return next((s for s in cols if body_dx(s, r) >= adx), None)


def _widest(r: float, cols) -> float:
    return max(cols, key=lambda s: body_dx(s, r))


def _held(s, centre: float) -> float:
    return centre if s is None else max(centre - HOLD, min(centre + HOLD, s))


CHEST_FRONT = 452        # side column of the chest plates' centre line at their most forward row
CHEST_BULGE = 380        # row where the chest is most forward
CHEST_ROUND = (26, .004)   # (px the chest sweeps back at dx 80, px per row^2 away from CHEST_BULGE)


def chest_face(dx: float, r: float) -> float:
    """round 7 (owner: "the front is flat"): the chest plates sit on a rounded barrel, sweeping back toward the
    shoulders and toward the jaw and belly, over the pushed-in dark core (body.CHEST_S)"""
    side, row = CHEST_ROUND
    return CHEST_FRONT + side * (dx / 80) ** 2 + row * (r - CHEST_BULGE) ** 2


def front_face(dx, r, cx, cr):
    if cr > 400 and 55 < cx < 125:                                   # front of a front leg (narrowed leg: inner edge ~53)
        return leg_face(legs.FRONT, r, -1)
    if cr > 360 and cx >= 60:                                        # shoulder: front of the leg's upper block
        return leg_face(legs.FRONT, r, -1)
    if 330 < cr < CHEST_BOT and cx < 60:                             # chest under the jaw
        return chest_face(dx, r) if r <= CHEST_BOT + 8 else None   # no flap hanging into the gap between the legs
    if cr > 290 and cx >= 60:                                        # shoulder above the leg: front of the core there
        centre = _scan(cx, cr, FRONT_COLS) or _widest(cr, FRONT_COLS)
        return _held(_scan(abs(dx), r, FRONT_COLS), centre)
    return ta.ZONE                                                   # head: built by head.py


def rear_face(dx, r, cx, cr):
    """the plate's centre picks the surface (rump, or back of a hind leg beside it); each corner finds that surface
    at its own row, held within HOLD of the centre's. Round 7: plates past the narrowed core sit on its widest column."""
    centre = _scan(cx, cr, REAR_COLS)
    if centre is None and cr > 338:
        return leg_face(legs.HIND, r, +1) if cx > 55 else ta.ZONE   # back of a hind leg (inner edge ~53); the gap is open
    if centre is None and cr < FLANK_R:
        return ta.ZONE                                               # top of the back and head: spine chain, bands
    centre = centre if centre is not None else _widest(cr, REAR_COLS)
    return _held(_scan(abs(dx), r, REAR_COLS), centre)


def top_point(s: float, deg: float, out: float):
    """point on the torso core at column s, `deg` up from the side, pushed `out` px outward"""
    best = None
    for st in (body.CHEST, body.MIDDLE, body.HIPS):
        sec = _between(st, s)
        if sec and (best is None or sec[2] > best[2]):
            best = sec
    if not best:
        return None
    top, bot, half = best
    mid, vh = (top + bot) / 2, (bot - top) / 2
    a = math.radians(deg)
    x, z = half * math.cos(a) ** ROUND, vh * math.sin(a) ** ROUND
    k = 1 + out / max(math.hypot(x, z), 1)
    return x * k, s, mid - z * k


def _view(cx):
    return lambda x, y: ((x - cx) * FRONT_SCALE, GROUND - (GROUND - y) * FRONT_SCALE)


def build() -> None:
    facets = ta.load(FACETS)
    ta.side_plates(facets['side'], side_dx, at, kit, G, s_range=SKIP_S)
    ta.view_plates(facets['front'], _view(FRONT_CX), front_face, -1, at, kit, G, 'front', lift_k=FRONT_LIFT)
    ta.view_plates(facets['back'], _view(BACK_CX), rear_face, +1, at, kit, G, 'back')
    ta.band_plates(top_point, TOP_S, TOP_BANDS, at, kit, G)
