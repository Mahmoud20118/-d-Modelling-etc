"""Thunder Wolf S3 fur helpers: seat lookup on the ray-cast fields (build/fur_seats.json from seat_fur.py), one fat leaf
tuft, and a tier layout. Rules: rules.md 3c F-1 (fewer, bigger, thicker pieces, never bald), 4e (wraps edge to edge, short
and flat where the body faces down), 4j (gravity, visible layers); Lure a Pet Vault fur notes (tiers half overlapped and
staggered, tuft about 1.8-2 x tier spacing, few and fat). Points are (dx, s, row) sheet px; rows grow DOWN, s toward the tail.
A tuft is a 7-point hull (about 10 triangles): root edge sunk into the body, widest at WIDEST of its length with a raised
ridge (thickness), a pointed tip flared off the surface, and a buried keel, so it is a lock, not a sheet."""
import json
import math
import os

from common import at, kit

SEATS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fur_seats.json')))
SINK = 3.0            # root edge this far inside the body, so no tuft floats
KEEL = 6.0            # buried keel depth
BASE = 1.5            # lift of the widest corners above the surface
WIDEST = .42          # widest point at this share of the length
ROOT_W = .40          # root edge half-width as a share of the tuft width
DOM = .45             # a field seats a cell only when its ray axis is at least this much of the normal (overlap between fields)
UNEVEN = [1.0, .82, 1.14, .9, 1.08, .78, 1.2, .94]     # fixed per-tuft length pattern (deterministic, uneven hem)
SHIFT = [0.0, .31, .12, .44, .2, .37, .06, .27]        # fixed per-tier sideways shift (cell units): left and right differ


def _add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def _mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def _dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def _cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a):
    n = math.sqrt(_dot(a, a))
    return (0.0, 0.0, 0.0) if n < 1e-9 else _mul(a, 1 / n)


def seat(field: str, u: float, v: float, side: int = 1):
    """(point, outward normal, part name) on the bare body for a grid cell of a field, or None. side -1 mirrors the side field"""
    f = SEATS[field]
    j, i = round((u - f['u0']) / f['step']), round((v - f['v0']) / f['step'])
    if not (0 <= i < f['nv'] and 0 <= j < f['nu']) or f['depth'][i][j] is None:
        return None
    p, n = [0.0, 0.0, 0.0], list(f['normal'][i][j])
    p[f['uv'][0]], p[f['uv'][1]], p[f['axis']] = u, v, f['depth'][i][j]
    if side < 0:
        p[0], n[0] = -p[0], -n[0]
    return tuple(p), tuple(n), f['part'][i][j]


def ray_share(field: str, n: tuple) -> float:
    """how much the normal faces the field's own ray origin (1 = straight at it)"""
    return abs(n[SEATS[field]['axis']])


def tuft(name: str, root: tuple, normal: tuple, flow: tuple, length: float, width: float, thick: float, flare: float,
         colour: str, group: str) -> bool:
    """fat leaf lock rooted at `root`, lying along `flow` (projected on the surface), tip flared `flare` off the surface"""
    n = unit(normal)
    f = unit(_add(flow, _mul(n, -_dot(flow, n))))
    if f == (0.0, 0.0, 0.0):
        return False
    c = unit(_cross(n, f))
    mid = _add(root, _mul(f, length * WIDEST))
    pts = [_add(_add(root, _mul(c, s * width * ROOT_W)), _mul(n, -SINK)) for s in (1, -1)]
    pts += [_add(_add(mid, _mul(c, s * width * .5)), _mul(n, BASE)) for s in (1, -1)]
    pts += [_add(mid, _mul(n, thick)), _add(_add(root, _mul(f, length)), _mul(n, flare)),
            _add(_add(root, _mul(f, length * .3)), _mul(n, -KEEL))]
    kit.hull(name, [at(*p) for p in pts], colour, group)
    return True


def tiers(u_rng: tuple, v_rng: tuple, flow2: tuple, sa: float, sb: float, phase: int = 0):
    """tier layout on a field grid: tier lines square to flow2, tufts every sb along a tier, every other tier shifted half a
    tuft plus a fixed uneven shift; yields (tier k, index m, u, v)"""
    f = unit((flow2[0], flow2[1], 0.0))
    c = (-f[1], f[0])
    corners = [(u, v) for u in u_rng for v in v_rng]
    a_vals = [u * f[0] + v * f[1] for u, v in corners]
    b_vals = [u * c[0] + v * c[1] for u, v in corners]
    k, a = 0, min(a_vals)
    while a <= max(a_vals) + 1e-6:
        off = ((k % 2) * .5 + SHIFT[(k + phase) % len(SHIFT)]) * sb
        m, b = 0, min(b_vals) - sb + off
        while b <= max(b_vals) + sb:
            u, v = a * f[0] + b * c[0], a * f[1] + b * c[1]
            if u_rng[0] <= u <= u_rng[1] and v_rng[0] <= v <= v_rng[1]:
                yield k, m, u, v
            b += sb
            m += 1
        a += sa
        k += 1


def coat(tag: str, z: dict, group: str) -> int:
    """build one fur zone; returns the number of tufts. z keys: field, u, v (ranges), flow2 (grid), flow (3D or p -> 3D),
    sa, sb, length, width, thick, flare, tones (per tier), parts (name prefixes that carry this fur), optional: sides (side
    field: (1, -1)), keep (p -> bool), colour ((p, k, tone) -> colour), dom (ray share needed)"""
    count = 0
    for side in z.get('sides', (1,)):
        for k, m, u, v in tiers(z['u'], z['v'], z['flow2'], z['sa'], z['sb'], phase=0 if side > 0 else 3):
            hit = seat(z['field'], u, v, side)
            if not hit:
                continue
            p, n, part = hit
            if not any(part.startswith(pre) for pre in z['parts']) or ray_share(z['field'], n) < z.get('dom', DOM):
                continue
            if 'keep' in z and not z['keep'](p):
                continue
            tone = z['tones'][k % len(z['tones'])]
            if 'colour' in z:
                tone = z['colour'](p, k, tone)
            flow = z['flow'](p) if callable(z['flow']) else z['flow']
            if z['field'] == 'side':
                flow = (flow[0] * side, flow[1], flow[2])
            ln = z['length'] * UNEVEN[(3 * k + 5 * m) % len(UNEVEN)]
            if tuft(f'{tag}{"R" if side > 0 else "L"}{k}_{m}', p, n, flow, ln, z['width'], z['thick'], z['flare'], tone, group):
                count += 1
    return count
