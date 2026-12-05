"""traced_armour: build a creature's plate armour from the sheet's own traced plates (owner choice 2026-12-04,
Stone Lizard: "this one was better, make the armor like this"). Method and settings: tools/armour/armour.md.

Every facet that tools/trace/facet_parts.py cut out of a view (facets.json) becomes one thick plate seated on the
creature's dark core: the plate's outline is the traced polygon shrunk a little (dark seams), each vertex sits on the
core surface the creature reports, the plate stands off the core by a base lift plus a lift per traced depth level
(nearer plates stand out more), the outer face is pulled in (chiselled edge), and the tone follows the sheet's
brightness. The creature supplies only its surface functions, so the same code works for any body.

Use from a build script (kit-style, run by tools/forma_kit.py):
    sys.path.insert(0, str(SKILL / 'tools' / 'armour')); import traced_armour as ta
    ta.side_plates(facets['side'], side_dx, at, kit, '03 plates', s_range=(478, 800))
    ta.view_plates(facets['front'], to_front, front_face, -1, at, kit, '03 plates', 'front')
    ta.view_plates(facets['back'], to_back, rear_face, +1, at, kit, '03 plates', 'back')
    ta.band_plates(top_point, (486, 806, 40), ((32, 56), (56, 82)), at, kit, '03 plates')
"""
import json
from pathlib import Path

SEAM = .03               # share each plate shrinks toward its centre: hairline seams (owner 2026-12-04: "so thin you can barely see the gap")
LIFT0, LIFT_PER = 3, 2.2  # sheet px a plate stands off the core: base + per traced depth level (0..7)
SINK = 6                 # sheet px a plate's inner face goes into the core (seated, never floating)
CAP = .14                # share of the outer face pulled in: chiselled plate edge (small, so edges do not read as wide gaps)
MIN_SHARE = .0022        # skip slivers smaller than this share of the view
TONES = ((40, 'stone_dark'), (68, 'stone'), (999, 'stone_light'))   # (mean rgb below, colour name)
ZONE = 'zone'            # a surface function returns ZONE where another part covers it on purpose (head, spine,
                         # tail): reported as 'zone', so NO SURFACE lists only real holes in the armour
BAND_TONES = ('stone', 'stone_light', 'stone_dark')
ACCENT_SPREAD, PALE = 60, 150   # saturated (orange) or pale (claws, teeth) facets are accents built elsewhere
BIG_SHARE = .025         # a facet bigger than this share of its view was merged by the tracer: split it
CORNERS = 5              # S4 trim: a plate outline keeps at most this many corners (0 = keep all); see reduce()
SMALL_SHARE, SMALL_CORNERS = .028, 4   # plates smaller than this share of the view keep only 4 corners
GROW_PAD, GROW_REACH = 3, .2   # a new corner stays within 3 px of the plate's box and .2 of its size from the old corners
MAX_GROW = .25           # ...removing a corner may grow the plate by at most this share of its area (never shrink: no gaps)
LAYERS = 2               # 3 = seated base, wall, chiselled top (S2/S3 look); 2 = seated base + chiselled top (S4 budget)
PIECE = 34               # sheet px: rough size of the pieces a big facet is split into (irregular, not a grid)


def load(path) -> dict:
    """facets per view name from facet_parts.py's facets.json"""
    return {name: v['facets'] for name, v in json.loads(Path(path).read_text())['views'].items()}


def tone(rgb: list, tones=TONES):
    if max(rgb) - min(rgb) > ACCENT_SPREAD or sum(rgb) / 3 > PALE:
        return None
    lum = sum(rgb) / 3
    return next(name for limit, name in tones if lum < limit)


def shrink(poly: list, k: float) -> list:
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    return [(cx + (x - cx) * (1 - k), cy + (y - cy) * (1 - k)) for x, y in poly]


def _area(poly: list) -> float:
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))) / 2


def _clip(poly: list, a: tuple, b: tuple) -> list:
    """part of poly nearer seed a than seed b (one Voronoi half-plane, Sutherland-Hodgman)"""
    nx, ny = b[0] - a[0], b[1] - a[1]
    c = (b[0] ** 2 + b[1] ** 2 - a[0] ** 2 - a[1] ** 2) / 2

    def inside(p):
        return p[0] * nx + p[1] * ny <= c

    def cross(p, q):
        dp, dq = p[0] * nx + p[1] * ny - c, q[0] * nx + q[1] * ny - c
        k = dp / (dp - dq)
        return p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k

    out = []
    for p, q in zip(poly, poly[1:] + poly[:1]):
        if inside(q):
            if not inside(p):
                out.append(cross(p, q))
            out.append(q)
        elif inside(p):
            out.append(cross(p, q))
    return out


def split(f: dict, piece: float = PIECE) -> list:
    """a facet the tracer merged too far (share > BIG_SHARE) -> irregular plate-sized pieces (Voronoi cells of
    jittered seeds, so no even grid). Small facets come back unchanged. New dicts; the facet is not changed."""
    poly = [tuple(p) for p in f['polygon']]
    if f['area_share'] <= BIG_SHARE:
        return [f]
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    seeds, row = [], 0
    y = min(ys) + piece / 2
    while y < max(ys):
        x = min(xs) + piece / 2 + (piece / 2 if row % 2 else 0)
        while x < max(xs) + piece / 2:
            n = len(seeds)
            seeds.append((x + piece * .3 * ((n * .618) % 1 - .5), y + piece * .3 * ((n * .382) % 1 - .5)))
            x += piece
        y += piece * .87
        row += 1
    whole = _area(poly) or 1
    pieces = []
    for k, a in enumerate(seeds):
        cell = poly
        for b in seeds:
            if b is not a and cell:
                cell = _clip(cell, a, b)
        if len(cell) >= 3 and _area(cell) > piece * piece * .15:
            share = f['area_share'] * _area(cell) / whole
            pieces.append({**f, 'polygon': cell, 'area_share': max(share, MIN_SHARE),
                           'level': max(0, min(7, f['level'] + (k % 3) - 1))})   # +-1 depth: blocky, not flat
    return pieces


def pieces(facets: list) -> list:
    return [p for f in facets for p in split(f)]


def _convex(poly: list) -> list:
    pts = sorted(set(poly))
    if len(pts) < 3:
        return pts

    def half(seq):
        out = []
        for q in seq:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (q[1] - out[-2][1])
                                     - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(q)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def _meet(a, b, c, d):
    """intersection of line a-b with line c-d, or None when parallel"""
    den = (a[0] - b[0]) * (c[1] - d[1]) - (a[1] - b[1]) * (c[0] - d[0])
    if abs(den) < 1e-9:
        return None
    u = ((a[0] - c[0]) * (c[1] - d[1]) - (a[1] - c[1]) * (c[0] - d[0])) / den
    return a[0] + u * (b[0] - a[0]), a[1] + u * (b[1] - a[1])


def reduce(poly: list, corners: int = CORNERS) -> list:
    """S4 trim: the plate's hull with at most `corners` corners. Each step drops the edge whose removal grows the plate
    least (its two neighbouring edges are extended to meet), so the plate only ever grows and seams never open."""
    poly = _convex(poly)
    if not corners:
        return poly
    whole = _area(poly) or 1
    xs, ys = [q[0] for q in poly], [q[1] for q in poly]
    box = (min(xs) - GROW_PAD, min(ys) - GROW_PAD, max(xs) + GROW_PAD, max(ys) + GROW_PAD)
    reach = GROW_REACH * ((max(xs) - min(xs)) ** 2 + (max(ys) - min(ys)) ** 2) ** .5
    while len(poly) > max(corners, 3):
        best = None
        n = len(poly)
        for i in range(n):
            a, b, c, d = poly[i - 1], poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
            m = _meet(a, b, c, d)
            if m is None or not (box[0] <= m[0] <= box[2] and box[1] <= m[1] <= box[3]):
                continue                                 # the new corner would be a spike past the plate's footprint
            if min(((m[0] - q[0]) ** 2 + (m[1] - q[1]) ** 2) ** .5 for q in (b, c)) > reach:
                continue
            grow = abs((b[0] - m[0]) * (c[1] - m[1]) - (b[1] - m[1]) * (c[0] - m[0])) / 2
            if best is None or grow < best[0]:
                best = (grow, i, m)
        if best is None or (_area(poly) + best[0]) / whole - 1 > MAX_GROW:
            break
        _, i, m = best
        poly = [m if j == i else q for j, q in enumerate(poly) if j != (i + 1) % n]
    return poly


def _corners(f: dict) -> int:
    if not CORNERS:
        return 0
    return SMALL_CORNERS if f['area_share'] < SMALL_SHARE else CORNERS


def _layers(base, mid, top) -> list:
    return [base, mid, top] if LAYERS == 3 else [base, top]


def _lift(f: dict) -> float:
    return LIFT0 + LIFT_PER * f['level']


def report(view: str, made: int, skip: dict) -> None:
    """one line per view: plates built and plates skipped by reason, with where the NO SURFACE ones are.
    Owner 2026-12-04 ("the non armoured body is leaking through"): plates skipped without a word left bare core.
    Read it every build: a NO SURFACE plate outside the head, spine and tail zones is a hole in the armour."""
    parts = [f'{len(v)} {k}' for k, v in sorted(skip.items())]
    print(f'armour {view}: {made} built' + (', skipped ' + ', '.join(parts) if parts else ''))
    if skip.get('NO SURFACE'):
        print(f'  NO SURFACE at (centre col/|dx|, row): {skip["NO SURFACE"][:12]}')


def side_plates(facets: list, side_dx, at, kit, group: str, s_range=(-1e9, 1e9), prefix='side', tones=TONES) -> int:
    """side-view facets -> mirrored plates. side_dx(s, r, cs, cr) = core half-width at (s, r) for a plate whose centre is
    (cs, cr); return <= 0 (or None) outside the core and the plate is skipped. Returns the number of plates."""
    made, skip = 0, {}
    for i, f in enumerate(pieces(facets)):
        colour = tone(f['rgb'], tones)
        poly = shrink(reduce([tuple(p) for p in f['polygon']], _corners(f)), SEAM)
        cs = sum(p[0] for p in poly) / len(poly)
        cr = sum(p[1] for p in poly) / len(poly)
        why = ('accent' if colour is None else 'outside range' if not s_range[0] <= cs <= s_range[1]
               else 'tiny' if f['area_share'] < MIN_SHARE else None)
        lift, pts = _lift(f), []
        for (s, r), (s2, r2) in ([] if why else zip(poly, shrink(poly, CAP))):
            surf = side_dx(s, r, cs, cr)
            if surf == ZONE or not surf or surf <= 0:
                pts, why = [], 'zone' if surf == ZONE else 'NO SURFACE'
                break
            pts += _layers(at(surf - SINK, s, r), at(surf + lift * .6, s, r), at(surf + lift, s2, r2))
        if pts:
            kit.hull(f'{prefix}{i}', pts, colour, group, both=True)
            made += 1
        else:
            skip.setdefault(why, []).append((round(cs), round(cr)))
    report(prefix, made, skip)
    return made


def view_plates(facets: list, to_dx_r, face_s, facing: int, at, kit, group: str, prefix: str, tones=TONES,
                lift_k: float = 1.0) -> int:
    """front (facing -1) or back (facing +1) view facets -> plates on the core face that view sees.
    to_dx_r(x, y) maps sheet px to (dx, r); face_s(dx, r, cx, cr) = side column of the core face there, or None
    (plate skipped). cx is the plate centre's |dx|. lift_k scales how far plates stand off the core (taller armour)."""
    made, skip = 0, {}
    for i, f in enumerate(pieces(facets)):
        colour = tone(f['rgb'], tones)
        poly = shrink(reduce([to_dx_r(x, y) for x, y in f['polygon']], _corners(f)), SEAM)
        cr = sum(p[1] for p in poly) / len(poly)
        cx = abs(sum(p[0] for p in poly) / len(poly))
        why = 'accent' if colour is None else 'tiny' if f['area_share'] < MIN_SHARE else None
        lift, pts = _lift(f) * lift_k, []
        for (dx, r), (dx2, r2) in ([] if why else zip(poly, shrink(poly, CAP))):
            face = face_s(dx, r, cx, cr)
            if face is None or face == ZONE:
                pts, why = [], 'zone' if face == ZONE else 'NO SURFACE'
                break
            pts += _layers(at(dx, face - facing * SINK, r), at(dx, face + facing * lift * .6, r),
                           at(dx2, face + facing * lift, r2))
        if pts:
            kit.hull(f'{prefix}{i}', pts, colour, group)
            made += 1
        else:
            skip.setdefault(why, []).append((round(cx), round(cr)))
    report(prefix, made, skip)
    return made


def band_plates(top_point, s_rows: tuple, bands: tuple, at, kit, group: str, prefix='top', tones=BAND_TONES) -> int:
    """coverage plates in a brick pattern where no view shows the surface square-on (top of the back):
    top_point(s, deg, out) -> (dx, s, r) on the core, `deg` up from the side, pushed `out` px outward."""
    s0, s1, length = s_rows
    n = 0
    for b, (d0, d1) in enumerate(bands):
        s = s0 + (length / 2 if b % 2 else 0)
        while s < s1 - length / 3:                     # the last plate shortens to end at s1 (no bare strip)
            ln = min(length, s1 - s)
            corners = [(s + 3, d0 + 2), (s + ln - 3, d0 + 2), (s + ln - 3, d1 - 2), (s + 3, d1 - 2)]
            pts = []
            for cs, cd in corners:
                for out, pull in (((-SINK, 0), (LIFT0 + 3, 0), (LIFT0 + 6, 3)) if LAYERS == 3 else ((-SINK, 0), (LIFT0 + 6, 3))):
                    p = top_point(cs + (pull if cs < s + ln / 2 else -pull), cd, out)
                    if p:
                        pts.append(at(*p))
            if len(pts) >= 6:
                kit.hull(f'{prefix}{n}', pts, tones[n % len(tones)], group, both=True)
                n += 1
            s += length
    return n


def _inside(poly: list, x: float, y: float) -> bool:
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def side_surface(facets: list, side_dx, s: float, r: float, s_range=(-1e9, 1e9), tones=TONES):
    """outer half-width of the side armour at (s, r): the plate drawn there (after split and seams), its core
    surface plus its lift; None where no plate is built. For seating bolts and other S3 detail on the armour."""
    for f in pieces(facets):
        poly = shrink(reduce([tuple(p) for p in f['polygon']], _corners(f)), SEAM)
        cs = sum(p[0] for p in poly) / len(poly)
        cr = sum(p[1] for p in poly) / len(poly)
        if tone(f['rgb'], tones) is None or not s_range[0] <= cs <= s_range[1] or f['area_share'] < MIN_SHARE:
            continue
        if _inside(poly, s, r):
            surf = side_dx(s, r, cs, cr)
            return surf + _lift(f) if surf != ZONE and surf and surf > 0 else None
    return None


def view_surface(facets: list, to_dx_r, face_s, facing: int, dx: float, r: float, lift_k: float = 1.0, tones=TONES):
    """front (facing -1) or back (+1) armour at (dx, r): side column of the plate's outer face there, or None.
    Mirrors view_plates (split pieces, seams, the same face function and lift), for seating S3 detail."""
    for f in pieces(facets):
        if tone(f['rgb'], tones) is None or f['area_share'] < MIN_SHARE:
            continue
        poly = shrink(reduce([to_dx_r(x, y) for x, y in f['polygon']], _corners(f)), SEAM)
        for sign in (1, -1):                       # the facet may be the mirror side's: test both
            if _inside(poly, dx * sign, r):
                cr = sum(q[1] for q in poly) / len(poly)
                cx = abs(sum(q[0] for q in poly) / len(poly))
                face = face_s(dx * sign, r, cx, cr)
                return None if face is None or face == ZONE else face + facing * _lift(f) * lift_k
    return None

