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
THICK, SHOULDER_K, ROOT_SINK, POLE_DEPTH = .30, .50, 3.0, 30.0
FLARE = .24                                                          # shoulders reach this x width past the root slot       # ridge height (x tuft width), shoulder pull, burial
LIFT = .34                                                           # outward share of the tip direction (reach)
TEETH = False                                                        # side teeth made needle spikes (tried 2026-12-04), off
TOOTH_LEN, TOOTH_OUT = .62, .30                                      # side tooth: length share, sideways reach x width
LIGHTER = {'mane_dark': 'mane_mid', 'mane_mid': 'mane_light', 'mane_light': 'mane_light'}
OVERLAP = 2.05                                                       # tuft length = OVERLAP x tier spacing
# --- head halo tiers: (root radius, tip radius, tufts, root plane s, tones)
HEAD_C = (0.0, 262.0)                                                # (dx, row) of the skull centre
HEAD_TIERS = [(52, 88, 9, 464, 'mane_light'), (68, 112, 11, 480, 'mane_mid'), (84, 140, 9, 496, 'mane_light')
              ]
ARC_DEG, ASPECT_X, ASPECT_Y, TOP_BOOST = 150, 1.25, .95, 1.5
# --- back tiers
BACK_TOP, BACK_BOTTOM, TUFT_W = 184, 440, 38
BACK_HALF = [(200, 62), (215, 94), (250, 106), (300, 104), (340, 98), (380, 88), (420, 62)]
SHOULDER_EXTRA, V_START, V_NARROW = 56, 340, 1.7
BACK_TONES = ['mane_light', 'mane_mid', 'mane_light', 'mane_mid', 'mane_dark', 'mane_mid']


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


def sawtooth(name, roots, tips, normals, pole, colour):
    """one solid tier: roots (n+1) on the surface, tips (n); each tuft a fat wedge with an outside ridge and a buried pole"""
    n = len(tips)
    centres = [mul(add(roots[i], roots[i + 1]), .5) for i in range(n)]
    dirs = [sub(tips[i], centres[i]) for i in range(n)]
    for i in range(n):
        width = math.sqrt(dot(sub(roots[i + 1], roots[i]), sub(roots[i + 1], roots[i])))
        nrm = normals[i]
        ridge = add(add(centres[i], mul(dirs[i], .46)), mul(nrm, THICK * width))
        side = unit(sub(roots[i + 1], roots[i]))
        left = add(sub(roots[i], mul(side, FLARE * width)), mul(add(dirs[max(0, i - 1)], dirs[i]), .5 * SHOULDER_K))
        right = add(add(roots[i + 1], mul(side, FLARE * width)), mul(add(dirs[i], dirs[min(n - 1, i + 1)]), .5 * SHOULDER_K))
        sink = mul(nrm, -ROOT_SINK)
        pol = pole(centres[i], nrm)
        pts = [add(roots[i], sink), add(roots[i + 1], sink), left, right, ridge, tips[i], pol]
        kit.hull(f'{name}_{i}', [at(*p) for p in pts], colour, G)
        if not TEETH:
            continue
        out = -1 if i % 2 else 1                                      # side tooth: the notch of a leaf (alternate sides)
        base, root_s = (left, roots[i]) if out < 0 else (right, roots[i + 1])
        along = mul(side, out)
        tip2 = add(add(base, mul(dirs[i], TOOTH_LEN)), mul(along, TOOTH_OUT * width))
        ridge2 = add(add(add(base, mul(dirs[i], TOOTH_LEN * .5)), mul(nrm, THICK * width * .8)), mul(along, .1 * width))
        kit.hull(f'{name}_{i}t', [at(*p) for p in [base, add(root_s, sink), ridge2, tip2, pol]], LIGHTER[colour], G)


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
        length = 47 + (row - BACK_TOP) * .15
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


BASE_SLICES = [(580, 196, 402, 104), (640, 206, 396, 100), (690, 262, 392, 84), (530, 216, 394, 96)]    # trunk slices (s, top, bottom, half)


def base_shell() -> None:
    from common import skin_rings, trunk_ring
    rings = [trunk_ring(s + 4, top - 4, top + .62 * (bottom - top), half + 4) for s, top, bottom, half in sorted(BASE_SLICES)]
    skin_rings('base', rings, 'mane_dark', G)


def build() -> None:
    base_shell()
    head_mane()
    back_mane()
