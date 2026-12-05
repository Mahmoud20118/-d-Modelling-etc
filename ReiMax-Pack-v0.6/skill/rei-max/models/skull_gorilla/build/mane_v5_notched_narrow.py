"""Skull Gorilla S3: the ice-blue MANE, built the way the Lure a Pet Vault fur rules say (learned, not copied):
 * one TIER is one solid sawtooth: n+1 root points along a path on the body surface, shared by neighbours so there are no
   gaps, and n tips; each tuft is a FAT WEDGE (short, wide shoulders, a raised ridge on the outside, a buried pole);
 * tiers are staggered half a tuft and half overlapped (length about 2 x tier spacing); few and fat (about 6-9 per tier);
 * roots are seated on the REAL body by ray cast (build/seat_mane.py -> mane_seats.json), tips lie down the surface and
   lift a little; a darker tone at the top of the stack and lighter lower tiers so the tiers read, also from behind.
Head: three halo tiers in front-facing planes around the skull (tall tuft on top); back: tiers from the neck to the waist
narrowing into a pointed V over the hips. All numbers are named constants."""
import json
import math
import os

from common import at, kit

G = '04 mane'
SEATS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mane_seats.json')))
GRID, DXS, ROWS_G = SEATS['grid'], SEATS['dx'], SEATS['rows']
THICK, SHOULDER_K, ROOT_SINK, POLE_DEPTH = .42, .50, 3.0, 30.0
FLARE = .24                                                          # shoulders reach this x width past the root slot       # ridge height (x tuft width), shoulder pull, burial
LIFT = .34                                                           # outward share of the tip direction (reach)
OVERLAP = 2.05                                                       # tuft length = OVERLAP x tier spacing
# --- head halo tiers: (root radius, tip radius, tufts, root plane s, tones)
HEAD_C = (0.0, 262.0)                                                # (dx, row) of the skull centre
HEAD_TIERS = [(52, 88, 9, 464, 'mane_light'), (68, 112, 11, 480, 'mane_mid'), (84, 140, 9, 496, 'mane_light')
              ]
ARC_DEG, ASPECT_X, ASPECT_Y, TOP_BOOST = 150, 1.25, .95, 1.5
# --- back tiers
BACK_TOP, BACK_BOTTOM, TUFT_W = 184, 434, 38
BACK_HALF = [(200, 62), (215, 94), (250, 106), (300, 104), (340, 98), (380, 88), (420, 62)]
SHOULDER_EXTRA, V_START, V_NARROW = 56, 340, 1.7
BACK_TONES = ['mane_mid', 'mane_light', 'mane_mid', 'mane_light']


def add(a, b): return tuple(x + y for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def mul(a, k): return tuple(x * k for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def unit(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return tuple(x / n for x in a)


def interp(table, x):
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return table[-1][1]


# notched leaf profile along its length: (t along, width factor, ridge height factor); the narrow entries are the notches
PROFILE = [(0.0, 1.00, .55), (0.20, 1.10, 1.00), (0.36, .78, .90), (0.52, 1.00, 1.00), (0.66, .64, .80), (0.82, .66, .55),
           (1.00, .06, .12)]
LEAF_WIDTH_K, ARCH = 1.75, .10          # leaf width as a share of its root slot (neighbours overlap), outward bow of the spine


def notched_leaf(name, centre, direction, side, nrm, width, colour):
    """one notched leaf: a skin of 3-point rings (ridge, left edge, right edge) along a bowed spine, alternating wide and
    narrow so the edges are real saw-tooth notches; thick ridge, base sunk into the body"""
    length = math.sqrt(dot(direction, direction))
    d = unit(direction)
    rings = []
    for t, wf, hf in PROFILE:
        spine = add(add(centre, mul(d, length * t)), mul(nrm, length * ARCH * math.sin(math.pi * t)))
        if t == 0.0:
            spine = add(spine, mul(nrm, -ROOT_SINK))
        hw, ridge_h = .5 * width * wf, THICK * width * hf
        rings.append([at(*add(spine, mul(nrm, ridge_h))), at(*sub(spine, mul(side, hw))), at(*add(spine, mul(side, hw)))])
    kit.skin(name, rings, lambda band, k: colour, G, split=False)


def sawtooth(name, roots, tips, normals, pole, colour):
    """one solid tier: roots (n+1) on the surface shared by neighbours, tips (n); each tuft one notched leaf"""
    n = len(tips)
    for i in range(n):
        centre = mul(add(roots[i], roots[i + 1]), .5)
        slot = sub(roots[i + 1], roots[i])
        width = math.sqrt(dot(slot, slot)) * LEAF_WIDTH_K
        nrm = normals[i]
        side = unit(sub(slot, mul(nrm, dot(slot, nrm))))                 # across the leaf, in the surface
        notched_leaf(f'{name}_{i}', centre, sub(tips[i], centre), side, nrm, width, colour)


def seat(dx, row):
    """(s, normal) of the body surface behind the point (dx, row), nearest grid cell, None if the ray missed"""
    ix = round((dx - DXS[0]) / (DXS[1] - DXS[0])); ir = round((row - ROWS_G[0]) / (ROWS_G[1] - ROWS_G[0]))
    for rr in (0, 1, -1):
        for cc in (0, 1, -1):
            hit = GRID.get(f'{DXS[min(max(ix + cc, 0), len(DXS) - 1)]},{ROWS_G[min(max(ir + rr, 0), len(ROWS_G) - 1)]}')
            if hit:
                return hit[0], tuple(hit[1])
    return None


def back_tier(k, row, length, tone):
    half = interp(BACK_HALF, row) + (SHOULDER_EXTRA if row < 262 else 0)
    if row > V_START:
        half = max(TUFT_W * .5, half - (row - V_START) * V_NARROW)
    stagger = TUFT_W / 2 if k % 2 else 0.0
    for _ in range(10):                                              # shrink until every root sits on the body
        n = max(1, int(2 * half / TUFT_W))
        roots, normals, ok = [], [], True
        for j in range(n + 1):
            dx = (j - n / 2) * TUFT_W + (stagger if n > 2 else 0)
            dx = max(-half - 2, min(half + 2, dx))
            hit = seat(dx, row)
            if not hit:
                ok = False
                break
            roots.append((dx, hit[0], row)); normals.append(hit[1])
        if ok:
            break
        half -= 8
    else:
        return
    tips, nrms = [], []
    for i in range(n):
        nrm = unit(add(normals[i], normals[i + 1]))
        down = unit(sub((0.0, 0.0, 1.0), mul(nrm, nrm[2])))             # along the surface, downward
        d = unit(add(down, mul(nrm, LIFT)))                              # tips sweep back and off the body
        c = mul(add(roots[i], roots[i + 1]), .5)
        scale = length * (1.3 if (n % 2 and i == n // 2 and row > V_START) else 1.0)   # centre tuft leads the V
        tips.append(add(c, mul(d, scale))); nrms.append(nrm)
    sawtooth(f'back{k}', roots, tips, nrms, lambda c, nrm: add(c, mul(nrm, -POLE_DEPTH)), tone)


def back_mane() -> None:
    row, k = float(BACK_TOP), 0
    while row <= BACK_BOTTOM:
        length = 46 + (row - BACK_TOP) * .13
        back_tier(k, row, length, BACK_TONES[k % len(BACK_TONES)])
        row += length / OVERLAP
        k += 1


def head_mane() -> None:
    for t, (r0, r1, n, s_t, tone) in enumerate(HEAD_TIERS):
        step = 2 * ARC_DEG / n
        ang = [math.radians(-ARC_DEG + j * step + (step / 2 if t % 2 else 0)) for j in range(n + 1)]
        ang = [a for a in ang if abs(math.degrees(a)) <= ARC_DEG + 1]
        roots = [(HEAD_C[0] + r0 * math.sin(a) * ASPECT_X, s_t, HEAD_C[1] - r0 * math.cos(a) * ASPECT_Y) for a in ang]
        tips, nrms = [], []
        for i in range(len(ang) - 1):
            am = (ang[i] + ang[i + 1]) / 2
            boost = TOP_BOOST if abs(math.degrees(am)) < step * .6 else 1.0
            rr = r0 + (r1 - r0) * boost
            tips.append((HEAD_C[0] + rr * math.sin(am) * ASPECT_X, s_t + 14, HEAD_C[1] - rr * math.cos(am) * ASPECT_Y))
            nrms.append((0.0, -1.0, 0.0))
        sawtooth(f'head{t}', roots, tips, nrms, lambda c, nrm, s_t=s_t: (0.0, s_t + 40, HEAD_C[1]), tone)


def build() -> None:
    head_mane()
    back_mane()
