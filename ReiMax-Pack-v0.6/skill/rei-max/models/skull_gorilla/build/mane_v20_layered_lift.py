"""Skull Gorilla S3 mane (pass 13: ROUNDED hems, SUB columns per tuft, see constants SUB/POW/CURL), built the Gorilla King way (learned from models/gorilla_king/build.js, lines 60-77, not copied):
 * a dark hump core under the fur, so no body shows through;
 * each TIER is ONE lofted skin across the back: every column is a 5-point cross-section [top, mid, hem, mid under, top under],
   and the hem rows alternate long (a tip) and short (a valley), so one continuous sheet has a zigzag pointed hem;
 * 5 tiers overlap down the back, alternating a light and a mid tone, ending in a V over the hips;
 * the head gets the same sheets as three arcs around the skull, tiers set further back one after another.
Sheets are seated on the real body (ray cast, build/seat_mane.py -> mane_seats.json); all numbers are named constants."""
import json
import math
import os

from common import at, kit

G = '04 mane'
kit.COLOURS.update({'mane_deep': '3b566b'})
SEATS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mane_seats.json')))
GRID, DXS, ROWS_G = SEATS['grid'], SEATS['dx'], SEATS['rows']
SINK, VALLEY, TOP_LIFT = 14.0, .60, 8.0                            # how far the sheet sinks into the body; valley depth as a share of a tip
TIP_LIFT, VALLEY_LIFT = 22.0, 12.0
UNEVEN = [1.0, .74, 1.24, .88, 1.16, .80, 1.30, .94]   # fixed per-tip length pattern (deterministic): the hem is uneven                 # how far the hem flares off the body at a tip / in a valley
# --- back tiers: (top row, tip length, tone)
BACK_TIERS = [(192, 62, 'mane_light'), (218, 66, 'mane_mid'), (242, 70, 'mane_light'), (272, 74, 'mane_mid'),
              (302, 78, 'mane_light'), (334, 82, 'mane_mid'), (366, 86, 'mane_light'), (390, 78, 'mane_mid')]
BACK_HALF = [(188, 60), (215, 94), (250, 106), (300, 104), (340, 98), (380, 74), (420, 40)]
SHOULDER_EXTRA, TIP_SPACING = 48, 54
HUMP = [(580, 196, 402, 104), (640, 206, 396, 100), (690, 262, 392, 84), (530, 216, 394, 96)]   # trunk slices under the fur
# --- head arcs: (root radius, tip length, tips, plane s, tone)
HEAD_C = (0.0, 262.0)
HEAD_N = 2                # extra tufts per head arc: narrower rounded locks instead of a smooth hood
HEAD_TIERS = [(50, 40, 3 + HEAD_N, 462, 'mane_light'), (62, 50, 4 + HEAD_N, 474, 'mane_mid'), (76, 58, 3 + HEAD_N, 486, 'mane_light'), (90, 64, 4 + HEAD_N, 498, 'mane_mid')]
ARC_DEG, ASPECT_X, ASPECT_Y, TOP_BOOST = 160, 1.3, .95, 1.0
HEAD_VALLEY, HEAD_POW = .4, .6   # head arcs: deeper valleys + rounder teeth so the locks read as separate
HEAD_DROOP = 1.7                                   # downward pull on the head tufts (gravity), 0 = a sunflower
HEAD_SWEEPS = [30.0, 52.0, 76.0, 98.0]               # tier t sweeps back this far: the outer arcs reach the first back tier (connected mane)
HEAD_SWEEP = 28.0                                   # the hem sweeps back over the shoulders like the sheet's mane (cap, not a wall)


def interp(table, x):
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return table[-1][1]


def seat(dx, row):
    ix = round((dx - DXS[0]) / (DXS[1] - DXS[0])); ir = round((row - ROWS_G[0]) / (ROWS_G[1] - ROWS_G[0]))
    for rr in (0, 1, -1, 2, -2):
        for cc in (0, 1, -1):
            hit = GRID.get(f'{DXS[min(max(ix + cc, 0), len(DXS) - 1)]},{ROWS_G[min(max(ir + rr, 0), len(ROWS_G) - 1)]}')
            if hit:
                return hit[0], hit[1]
    return None


def surf(dx, row, lift):
    """point on (lift > 0: above) the real back surface behind (dx, row)"""
    hit = seat(dx, row)
    if not hit:
        return None
    s, n = hit
    return (dx + n[0] * lift, s + n[1] * lift, row + n[2] * lift)


ROOF, ROOF_S = SEATS.get('roof', {}), SEATS.get('roof_s', [])
BRIDGE = [(484, 58, 'mane_light'), (514, 62, 'mane_mid'), (546, 66, 'mane_light'), (560, 60, 'mane_mid')]    # tiers over the neck and shoulder top
ROOF_HALF = [(470, 52), (500, 68), (540, 88), (580, 100), (640, 100)]


def roof(dx, s, lift):
    """point on (lift > 0: above) the neck/shoulder roof at (dx, s), found by rays from above"""
    ix = round((dx - DXS[0]) / (DXS[1] - DXS[0])); i_s = round((s - ROOF_S[0]) / (ROOF_S[1] - ROOF_S[0]))
    hit = ROOF.get(f'{DXS[min(max(ix, 0), len(DXS) - 1)]},{ROOF_S[min(max(i_s, 0), len(ROOF_S) - 1)]}')
    if not hit:
        return None
    r, n = hit
    return (dx + n[0] * lift, s + n[1] * lift, r + n[2] * lift)


def bridge_tier(k, s0, length, tone):
    half = interp(ROOF_HALF, s0)
    n = max(2, round(2 * half / TIP_SPACING))
    cols = []
    for j in range(SUB * n + 1):
        x = -half + j * (2 * half / (SUB * n))
        b = hem(j, n)
        ln = length * (UNEVEN[(j * 3 + k * 5) % 8] if b > .95 else 1.0) * (VALLEY + (1 - VALLEY) * b)
        lift = BRIDGE_LIFT
        e = s0 + ln
        cols.append([roof(x, s0, TOP_LIFT), roof(x, (s0 + e) / 2, lift * .8), roof(x, e, lift * CURL),
                     roof(x, (s0 + e) / 2, -SINK), roof(x, s0, -SINK)])
    sheet(f'bridge{k}', cols, tone)


SUB, POW, CURL, LIFTC = 4, .35, .7, True
UNDER_LIFT, BRIDGE_LIFT = 17.0, 17.0   # under-layer and neck bridge tiers keep the low hem (their offsets cross if lifted more)
HEM_LIFT = 30.0     # how far the hem stands off the body
LAYER_STEP = 1.5    # each tier down the back stands off a bit more than the one above: visible layers   # columns per tuft; hem roundness (lower = blunter, flatter tip); hem end curls back this much; one hem lift for all columns


def hem(j, n, pw=None):
    """hem shape 0..1 and whether this column is a tip, for column j of an n-tuft sheet (SUB columns per tuft)"""
    tuft = min(j // SUB, n - 1); u = (j - tuft * SUB) / SUB
    b = math.sin(math.pi * u) ** (POW if pw is None else pw) if SUB > 2 else (1.0 if j % 2 == 1 else 0.0)
    return b


def lift_at(b):
    return HEM_LIFT if LIFTC else VALLEY_LIFT + (TIP_LIFT - VALLEY_LIFT) * b


def sheet(name, columns, colour):
    rings = [[at(*p) for p in col] for col in columns if col and all(col)]
    if len(rings) >= 2:
        kit.skin(name, rings, lambda band, k: colour, G, split=False)


def tier_dir(top, end, half):
    """one lift direction for the whole tier: the average surface normal along its middle row (parallel offsets cannot cross each other)"""
    ns = [seat(x, (top + end) / 2) for x in (-half, -half / 2, 0.0, half / 2, half)]
    ns = [h[1] for h in ns if h]
    v = [sum(n[i] for n in ns) / len(ns) for i in range(3)]
    m = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / m for c in v)


def back_tier(k, top, length, tone):
    half = interp(BACK_HALF, top) + (SHOULDER_EXTRA if top < 262 else 0)
    n = max(2, round(2 * half / TIP_SPACING))
    d = tier_dir(top, top + length, half)
    cols = []
    for j in range(SUB * n + 1):
        x = -half + j * (2 * half / (SUB * n))
        b = hem(j, n)
        ln = length * (VALLEY + (1 - VALLEY) * b)
        if top > 380 and b > .95 and abs(x) < half / n * .6:
            ln = min(ln * 1.1, 470 - top)                             # the centre tuft leads the V, but stays above the ground
        lift = lift_at(b) + LAYER_STEP * (k % 20)
        end = top + ln

        def up(row, amount, x=x):
            """seat point + a shared-direction offset: the base follows the body, the offset is the same for every column"""
            h = seat(x, row)
            if not h:
                return None
            nrm = h[1]
            base = (x + nrm[0] * -SINK, h[0] + nrm[1] * -SINK, row + nrm[2] * -SINK)
            return (base[0] + d[0] * (amount + SINK), base[1] + d[1] * (amount + SINK), base[2] + d[2] * (amount + SINK))
        if k >= 20:                                                   # hidden dark under-layer: per-column normals, hem stays low
            low = UNDER_LIFT
            cols.append([surf(x, top, TOP_LIFT), surf(x, (top + end) / 2, low * .8), surf(x, end, low * CURL),
                         surf(x, (top + end) / 2, -SINK), surf(x, top, -SINK)])
            continue
        cols.append([up(top, TOP_LIFT), up((top + end) / 2, lift * .8), up(end, lift * CURL),
                     surf(x, (top + end) / 2, -SINK), surf(x, top, -SINK)])
    sheet(f'back{k}', cols, tone)


def head_tier(t, r0, length, n, s_t, tone):
    HEAD_SWEEP = HEAD_SWEEPS[t]
    cols = []
    m = SUB * n + 1
    for j in range(m):
        a = math.radians(-ARC_DEG + j * 2 * ARC_DEG / (m - 1))
        b = hem(j, n, HEAD_POW)
        tip = b > .95
        boost = TOP_BOOST if tip and abs(math.degrees(a)) < 2 * ARC_DEG / (m - 1) * .6 else 1.0
        ln = length * (HEAD_VALLEY + (1 - HEAD_VALLEY) * b) * boost * (.5 + .5 * abs(math.sin(a)))   # gravity: sides hang long, the crown stays low
        d = (math.sin(a) * ASPECT_X, -math.cos(a) * ASPECT_Y)

        dd = (d[0], d[1] + HEAD_DROOP * abs(math.sin(a)) ** 1.2)             # sides hang down: a mane, not petals
        root = (HEAD_C[0] + d[0] * r0, HEAD_C[1] + d[1] * r0)

        def p(r, s, root=root, dd=dd):
            return (root[0] + dd[0] * (r - r0), s, root[1] + dd[1] * (r - r0))
        cols.append([p(r0, s_t), p(r0 + ln * .5, s_t + HEAD_SWEEP * .35), p(r0 + ln, s_t + HEAD_SWEEP), p(r0 + ln * .5, s_t + HEAD_SWEEP * .35 + 10), p(r0, s_t + 12)])
    sheet(f'head{t}', cols, tone)


def hump_core() -> None:
    from common import skin_rings, trunk_ring
    rings = [trunk_ring(s + 3, top - 3, top + .62 * (bottom - top), half + 3) for s, top, bottom, half in sorted(HUMP)]
    skin_rings('hump', rings, 'mane_deep', G)


def build() -> None:
    hump_core()
    for k, (s0, length, tone) in enumerate(BRIDGE):
        if ROOF:
            bridge_tier(k, s0, length, tone)
    for k, (top, length, tone) in enumerate(BACK_TIERS):
        back_tier(k + 20, top + 12, length * .8, 'mane_dark')        # darker under-layer between the tiers: denser fur
    for k, (top, length, tone) in enumerate(BACK_TIERS):
        back_tier(k, top, length, tone)
    for t, (r0, length, n, s_t, tone) in enumerate(HEAD_TIERS):
        head_tier(t, r0, length, n, s_t, tone)
