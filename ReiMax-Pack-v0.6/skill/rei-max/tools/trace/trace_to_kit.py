"""regions.json (from trace_step.py) -> kit-style point tables (dx, s, r) a creature script can import.

  python trace_to_kit.py OUT\\regions.json [--out OUT\\traced_points.py] [--front front] [--side side]
        [--depth 40] [--min-area 0.002]

The convention is the owner's Blender kit (spirit_common.at / saber_head.at): all numbers are SHEET pixels,
  dx = sideways from the face centre line (front view column minus its mirror centre),
  s  = side-view column in the sheet,   r = sheet row (front and side views share the sheet's rows).
Output module: PARTS = {name: {'view', 'mirror', 'colour', 'height', 'layer', 'points', 'spine'}} and CENTRE_X.
  mirror 'pair'  -> points are the right half; call kit.hull(name, pts, colour, group, both=True)
  mirror 'mass'  -> the part straddles the centre line; points are the right half incl. dx=0; mirror them in
How a part gets its three numbers:
  front + side region of the same colour at the same rows  -> front outline (dx, r) x side extent (s) at each row,
                                                              and side outline (s, r) x front half-width (dx) at each row
  front only  -> s = the face plane (front-most side column at that row) pushed back by (1 - height) * --depth px
                 (HEURISTIC: the height plateau only orders depth, it never extrudes anything)
  side only   -> dx = front body half-width at that row x (0.3 + 0.7 * height) (HEURISTIC), mirror 'pair'
spine: for thin regions, [(dx, s, r, width)] from the side (else front) centreline, 8 control points.
"""
import argparse
import json
from pathlib import Path

import numpy as np

DEPTH = 40.0           # sheet px a lowest-height front-only region sits behind the face plane
MIN_AREA = .002        # regions smaller than this share of their view are left out of the tables


def hull_extent(polygon: np.ndarray, row: float) -> tuple:
    """(min x, max x) of a polygon at a row (clamped to its own rows)"""
    ys = polygon[:, 1]
    row = min(max(row, ys.min()), ys.max())
    xs = []
    for a, b in zip(polygon, np.roll(polygon, -1, axis=0)):
        if (a[1] - row) * (b[1] - row) <= 0 and a[1] != b[1]:
            xs.append(a[0] + (b[0] - a[0]) * (row - a[1]) / (b[1] - a[1]))
    return (min(xs), max(xs)) if xs else (polygon[:, 0].min(), polygon[:, 0].max())


def row_overlap(a: np.ndarray, b: np.ndarray) -> float:
    lo, hi = max(a[:, 1].min(), b[:, 1].min()), min(a[:, 1].max(), b[:, 1].max())
    span = max(a[:, 1].max(), b[:, 1].max()) - min(a[:, 1].min(), b[:, 1].min())
    return max(hi - lo, 0) / max(span, 1e-6)


def pair_up(front: list, side: list) -> list:
    """greedy one-to-one pairs (front, side) of the same colour name; score = row overlap x size likeness"""
    scored = []
    for i, f in enumerate(front):
        for j, s in enumerate(side):
            if f['colour_name'] != s['colour_name']:
                continue
            score = row_overlap(np.array(f['polygon']), np.array(s['polygon'])) * \
                min(f['area_share'], s['area_share']) / max(f['area_share'], s['area_share'])
            if score > .25:
                scored.append((score, i, j))
    used_f, used_s, out = set(), set(), []
    for _, i, j in sorted(scored, reverse=True):
        if i not in used_f and j not in used_s:
            used_f.add(i)
            used_s.add(j)
            out.append((front[i], side[j]))
    return out


def spine_points(side_spine: dict, centre: float, front_spine) -> list:
    """(dx, s, r, width): the side spine gives (s, r); dx from the front spine at the nearest row, else 0"""
    out = []
    for (x, y), w in zip(side_spine['points'], side_spine['width']):
        dx = 0.0
        if front_spine and front_spine['points']:
            fx, _ = min(front_spine['points'], key=lambda p: abs(p[1] - y))
            dx = abs(fx - centre)
        out.append((round(dx, 1), round(x, 1), round(y, 1), round(w, 1)))
    return out


def build(data: dict, front: str, side: str, depth: float, min_area: float) -> dict:
    centre = data['views'][front].get('centre_x')
    if centre is None:
        raise SystemExit(f'no mirror centre for view {front}: rerun trace_step.py with --centre {front}=X')
    fronts = [r for r in data['regions'] if r['view'] == front and r['area_share'] >= min_area]
    sides = [r for r in data['regions'] if r['view'] == side and r['area_share'] >= min_area]
    all_side = np.vstack([np.array(r['polygon']) for r in sides])
    all_front = np.vstack([np.array(r['polygon']) for r in fronts])
    top_level = max(data['levels'] - 1, 1)

    def face_plane(row: float) -> float:
        near = all_side[np.abs(all_side[:, 1] - row) < 6]
        return float((near if len(near) else all_side)[:, 0].min())

    def half_width(row: float) -> float:
        near = all_front[np.abs(all_front[:, 1] - row) < 6]
        return float(np.abs(near[:, 0] - centre).max()) if len(near) else 0.0

    def out_of(row: float, height: int) -> float:
        """side-only region: the nearer to the viewer (higher), the further out sideways it sits"""
        return half_width(row) * (.3 + .7 * height / top_level)

    parts, taken = {}, set()
    side_for = {f['id']: s for f, s in pair_up(fronts, sides)}
    for f in fronts:
        poly = np.array(f['polygon'])
        mid = poly[:, 0].mean() - centre
        mirror = 'mass' if abs(mid) < .25 * np.ptp(poly[:, 0]) else ('pair' if mid > 0 else 'drop')
        if mirror == 'drop':                          # the left-hand twin: the right-hand one is built with both=True
            continue
        s_region = side_for.get(f['id'])
        pts = []
        for x, y in poly:
            dx = max(x - centre, 0.0) if mirror == 'mass' else x - centre
            if s_region is not None:
                lo, hi = hull_extent(np.array(s_region['polygon']), y)
                pts += [(dx, lo, y), (dx, hi, y)]
            else:
                pts.append((dx, face_plane(y) + (1 - f['height'] / top_level) * depth, y))
        if s_region is not None:
            taken.add(s_region['id'])
            for x, y in s_region['polygon']:
                pts.append((max(hull_extent(poly, y)[1] - centre, 0.0), x, y))
        spine = None
        if (s_region or {}).get('spine') or f.get('spine'):
            spine = spine_points((s_region or {}).get('spine') or f['spine'], centre, f.get('spine') if s_region else None)
        parts[f['id']] = {'view': 'front+side' if s_region else 'front', 'mirror': mirror, 'colour': f['colour'],
                          'height': f['height'], 'layer': f['layer'], 'points': pts, 'spine': spine}
    for s in sides:
        if s['id'] in taken:
            continue
        poly = np.array(s['polygon'])
        spine = None
        if s.get('spine'):
            spine = [(round(out_of(y, s['height']), 1), round(x, 1), round(y, 1), round(w, 1))
                     for (x, y), w in zip(s['spine']['points'], s['spine']['width'])]
        parts[s['id']] = {'view': 'side', 'mirror': 'pair', 'colour': s['colour'], 'height': s['height'],
                          'layer': s['layer'], 'points': [(out_of(y, s['height']), x, y) for x, y in poly], 'spine': spine}
    return {'CENTRE_X': centre, 'LEVELS': data['levels'], 'PARTS': parts}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('regions')
    parser.add_argument('--out')
    parser.add_argument('--front', default='front')
    parser.add_argument('--side', default='side')
    parser.add_argument('--depth', type=float, default=DEPTH)
    parser.add_argument('--min-area', type=float, default=MIN_AREA)
    args = parser.parse_args()
    made = build(json.loads(Path(args.regions).read_text(encoding='utf-8')), args.front, args.side, args.depth, args.min_area)
    out = Path(args.out) if args.out else Path(args.regions).with_name('traced_points.py')
    lines = ['"""Measured kit-style points (dx, s, r) in sheet pixels. Written by trace_to_kit.py; do not edit by hand."""',
             f'CENTRE_X = {made["CENTRE_X"]}', f'LEVELS = {made["LEVELS"]}', 'PARTS = {']
    for name, p in sorted(made['PARTS'].items()):
        rounded = [(round(float(a), 1), round(float(b), 1), round(float(c), 1)) for a, b, c in p['points']]
        lines.append(f'    {name!r}: {{"view": {p["view"]!r}, "mirror": {p["mirror"]!r}, "colour": {p["colour"]!r}, '
                     f'"height": {p["height"]}, "layer": {p["layer"]},\n        "points": {rounded!r},\n'
                     f'        "spine": {p["spine"]!r}}},')
    lines.append('}')
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    kinds = {}
    for p in made['PARTS'].values():
        kinds[p['view']] = kinds.get(p['view'], 0) + 1
    print(f'{len(made["PARTS"])} parts -> {out}  ({kinds})')


if __name__ == '__main__':
    main()
