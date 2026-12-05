"""Part planner: the step between the parts map (trace_step.py) and the build.

  python part_planner.py OUT\\regions.json [--out OUT] [--min-area 0.008] [--thin 4] [--gap 5]
        [--colour 28] [--height-gap 4] [--solidity 0.5] [--max-part 0.3] [--core-share 0.06]

Reads regions.json (about 190 small coloured pieces per view) and writes, into --out:
  plan.json                 the REAL parts: name, role, zone, merged member pieces, outline, height, mirror partner,
                            solid strategy, detail level, confidence, and the numbers plan_to_kit.py needs
  parts_map_clean_<view>.png reference | the cleaned parts, coloured by role, numbered with names (the owner approves this)
  detail_plan.md            short per-creature plan: detail where needed, plain elsewhere, what is separate/moves
Rules (all are parameters; defaults are listed in trace.md). A rule that is a guess says so in `confidence`.
  drop     pieces under --min-area of the creature, thinner than --thin sheet px, long straight or sparse slivers
           (grid marks, frame lines), unless small but saturated and near (an eye, a gem)
  merge    touching pieces (across a seam of up to --gap px) whose colour is within --colour (Lab) and whose heights
           differ by at most --height-gap become one part, provided the union stays compact (--solidity) and below
           --max-part of the creature. Pieces of clearly different colour stay separate.
  role     by colour, position (measured centre line, row bands), size and shape: core mass / covering layer / accent
  pair     left and right partners are matched in the front view by mirrored position and colour
  cores    large, central, low pieces are cores; each zone (head, mane) also gets a synthetic core fitted to its
           members' outline (flagged `synthetic`) so plates have something to sit on
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import trace_step as ts          # noqa: E402  (colour names)
import body_plans as bp          # noqa: E402  (anatomy as data: zones, role rules, role strategies)

R = 2                    # raster scale: pixels per sheet pixel
UNKNOWN_COLOUR = (128, 128, 128)


def lab(hexcolour: str) -> np.ndarray:
    b, g, r = (int(hexcolour[i:i + 2], 16) for i in (4, 2, 0))
    return cv2.cvtColor(np.uint8([[[b, g, r]]]), cv2.COLOR_BGR2LAB)[0, 0].astype(float)


def hexof(lab_value: np.ndarray) -> str:
    b, g, r = cv2.cvtColor(np.uint8([[np.clip(lab_value, 0, 255)]]), cv2.COLOR_LAB2BGR)[0, 0]
    return '%02x%02x%02x' % (r, g, b)


def saturation(hexcolour: str) -> float:
    b, g, r = (int(hexcolour[i:i + 2], 16) for i in (4, 2, 0))
    return float(cv2.cvtColor(np.uint8([[[b, g, r]]]), cv2.COLOR_BGR2HSV)[0, 0, 1])


class View:
    """one view: the pieces, their rasters, and the merged parts"""

    def __init__(self, name: str, info: dict, regions: list, args, plan: dict):
        self.name, self.box, self.centre, self.args, self.plan = name, info['box'], info.get('centre_x'), args, plan
        self.w, self.h = int((self.box[2] - self.box[0]) * R), int((self.box[3] - self.box[1]) * R)
        self.pieces = [r for r in regions if r['view'] == name]
        self.dropped = []
        self.span = {}

    def px(self, poly) -> np.ndarray:
        return np.int32([[(x - self.box[0]) * R, (y - self.box[1]) * R] for x, y in poly])

    def mask(self, poly) -> np.ndarray:
        m = np.zeros((self.h, self.w), np.uint8)
        cv2.fillPoly(m, [self.px(poly)], 255)
        return m

    def keep(self) -> list:
        """drop small, thin, sparse pieces; keep small saturated near ones (eyes, gems)"""
        a, kept = self.args, []
        for r in self.pieces:
            (_, _), (w, h), _ = cv2.minAreaRect(np.float32(r['polygon']))
            short, long_ = min(w, h), max(w, h)
            bw = float(np.ptp([p[0] for p in r['polygon']]))
            bh = float(np.ptp([p[1] for p in r['polygon']]))
            fill = cv2.contourArea(np.float32(r['polygon'])) / max(bw * bh, 1)
            accent = saturation(r['colour']) > 110 and r['height'] >= 3 and r['colour_name'] in ('cyan', 'red', 'gold')
            reason = None
            if r.get('accent'):
                kept.append(r)           # an eye found by the trace is never dropped
                continue
            if short < a.thin:
                reason = 'thin'
            elif long_ > 10 * max(short, 1) or (fill < .12 and max(bw, bh) > .25 * max(self.box[2] - self.box[0], 1)):
                reason = 'line'
            if reason:
                self.dropped.append({'id': r['id'], 'reason': reason})
            else:
                kept.append(r)
        return kept

    def piece_zones(self, kept: list) -> list:
        """body-plan zone of each piece from its centroid, against the span of all kept pieces; [] for plans
        without zones (lion), so their merging is unchanged"""
        if not self.plan['zones'] or not kept:
            return []
        xs = [x for r in kept for x, _ in r['polygon']]
        ys = [y for r in kept for _, y in r['polygon']]
        span = {'left': min(xs), 'right': max(xs), 'top': min(ys), 'bottom': max(ys)}
        kind = 'front' if self.name == self.args.front else 'side'
        width = max(span['right'] - span['left'], 1)
        mid = self.centre if self.centre is not None else (span['left'] + span['right']) / 2
        out = []
        for r in kept:
            cx, cy = np.mean(np.array(r['polygon']), axis=0)
            along = (cx - span['left']) / width
            f = {'t': (cy - span['top']) / max(span['bottom'] - span['top'], 1), 'u': abs(cx - mid) / (width / 2),
                 'a': (along if self.args.side_faces == 'left' else 1 - along) if kind == 'side' else None}
            out.append(bp.zone_of(self.plan, kind, f))
        return out

    def merge(self, kept: list) -> list:
        """greedy merge of touching same-colour, same-height pieces into parts (dicts with members + mask)"""
        a = self.args
        masks = [self.mask(r['polygon']) for r in kept]
        labs = [lab(r['colour']) for r in kept]
        seam = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(2 * a.gap * R + 1),) * 2)
        total = max(sum(r['area_share'] for r in kept), 1e-6)
        owner = np.zeros((self.h, self.w), np.int32)
        for i, m in enumerate(masks):
            owner[m > 0] = i + 1
        near = {}
        for i, m in enumerate(masks):
            hit = np.unique(owner[cv2.dilate(m, seam) > 0])
            near[i] = {int(j) - 1 for j in hit if j and j - 1 != i}
        groups = {i: {'members': [i], 'mask': masks[i].copy(), 'area': kept[i]['area_share'], 'lab': labs[i].copy(),
                      'h': kept[i]['height'] * kept[i]['area_share']} for i in range(len(kept))}
        parent = list(range(len(kept)))

        def root(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        pairs = sorted({(min(i, j), max(i, j)) for i in near for j in near[i]},
                       key=lambda p: np.linalg.norm(labs[p[0]] - labs[p[1]]))
        zones = self.piece_zones(kept)
        for i, j in pairs:
            ri, rj = root(i), root(j)
            if ri == rj or kept[i].get('accent') or kept[j].get('accent'):
                continue                 # eyes stay their own part
            if zones and zones[ri] != zones[rj]:
                continue                 # zone barrier: the chest may not swallow the wings
            gi, gj = groups[ri], groups[rj]
            dark = gi['lab'][0] < 70 and gj['lab'][0] < 70           # mane: depth is unreliable on dark art, so merge loosely
            if np.linalg.norm(gi['lab'] - gj['lab']) > (a.colour * 1.6 if dark else a.colour):
                continue
            if not dark and abs(gi['h'] / gi['area'] - gj['h'] / gj['area']) > a.height_gap:
                continue
            if (gi['area'] + gj['area']) / total > (a.max_part * 1.4 if dark else a.max_part):
                continue
            union = cv2.morphologyEx(cv2.bitwise_or(gi['mask'], gj['mask']), cv2.MORPH_CLOSE, seam)
            cnts = cv2.findContours(union, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
            if not cnts:
                continue
            big = max(cnts, key=cv2.contourArea)
            if cv2.contourArea(big) / max(cv2.contourArea(cv2.convexHull(big)), 1) < (a.solidity * .6 if dark else a.solidity):
                continue
            area = gi['area'] + gj['area']
            parent[rj] = ri
            groups[ri] = {'members': gi['members'] + gj['members'], 'mask': union, 'area': area,
                          'lab': (gi['lab'] * gi['area'] + gj['lab'] * gj['area']) / area, 'h': gi['h'] + gj['h']}
            del groups[rj]
        parts = []
        for g in groups.values():
            g['pieces'] = [kept[i] for i in g['members']]
            g['share'] = g['area'] / total
            parts.append(g)
        return parts

    def describe(self, g: dict) -> dict:
        cnts = cv2.findContours(g['mask'], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
        big = max(cnts, key=cv2.contourArea)
        poly = cv2.approxPolyDP(big, 1.2 * R, True)[:, 0, :] / R + np.array(self.box[:2])
        ys, xs = np.nonzero(g['mask'])
        cx, cy = xs.mean() / R + self.box[0], ys.mean() / R + self.box[1]
        spines = [p['spine'] for p in g['pieces'] if p.get('spine')]
        (_, _), (w, h), _ = cv2.minAreaRect(np.float32(poly))
        return {'polygon': [[round(float(x), 1), round(float(y), 1)] for x, y in poly],
                'centroid': [round(float(cx), 1), round(float(cy), 1)],
                'bbox': [round(float(poly[:, 0].min()), 1), round(float(poly[:, 1].min()), 1),
                         round(float(poly[:, 0].max()), 1), round(float(poly[:, 1].max()), 1)],
                'colour': hexof(g['lab']), 'height': int(round(g['h'] / g['area'])), 'share': round(float(g['share']), 4),
                'members': [p['id'] for p in g['pieces']], 'elongation': round(float(max(w, h) / max(min(w, h), 1)), 2),
                'accent': next((p['accent'] for p in g['pieces'] if p.get('accent')), None),
                'spine': max(spines, key=lambda s: len(s['points'])) if spines else None}


def features(p: dict, v: View) -> dict:
    """normalised position and look of a part, the input of the body plan's rules (see body_plans.py)"""
    span = v.span
    name = ts.colour_name(np.uint8([int(p['colour'][4:6], 16), int(p['colour'][2:4], 16), int(p['colour'][0:2], 16)]))
    cx, cy = p['centroid']
    width = max(span['right'] - span['left'], 1)
    mid = v.centre if v.centre is not None else (span['left'] + span['right']) / 2
    kind = 'front' if v.name == v.args.front else 'side'
    along = (cx - span['left']) / width                      # 0 at the left edge of the view
    f = {'colour': name, 'view': kind, 't': (cy - span['top']) / max(span['bottom'] - span['top'], 1),
         'u': abs(cx - mid) / max(width / 2, 1), 'a': None, 'share': p['share'], 'elong': p['elongation'],
         'height': p['height'], 'accent': p['accent']}
    if kind == 'side':
        f['a'] = along if v.args.side_faces == 'left' else 1 - along   # 0 at the nose or beak, 1 at the tail tip
    f['zone'] = bp.zone_of(v.plan, kind, f)
    return f


def role_of(p: dict, v: View) -> tuple:
    """(role, confidence, zone) from the body plan's rules: colour, position, size and shape"""
    f = features(p, v)
    role, conf = bp.classify(v.plan, f)
    return role, conf, f['zone']


def build_view(v: View) -> list:
    parts = [v.describe(g) for g in v.merge(v.keep())]
    small = [p for p in parts if p['share'] < v.args.min_area and not p['accent']
             and not (saturation(p['colour']) > 110 and p['height'] >= 3 and p['share'] > v.args.min_area / 4)]
    v.dropped += [{'id': p['members'][0], 'reason': 'small after merging'} for p in small]
    parts = [p for p in parts if p not in small]
    allx = [x for p in parts for x, _ in p['polygon']]
    ally = [y for p in parts for _, y in p['polygon']]
    v.span = {'left': min(allx), 'right': max(allx), 'top': min(ally), 'bottom': max(ally)}
    for i, p in enumerate(parts):
        p['id'] = f'{v.name}#{i}'
        p['view'] = v.name
        p['other'] = None
        p['role'], p['confidence'], p['zone'] = role_of(p, v)
        p['merged'] = len(p['members'])
        if p['merged'] > 6 and p['confidence'] != 'low':
            p['confidence'] = 'medium' if p['confidence'] == 'high' else 'low'    # a big merge is a guess
    return parts


def mirror_pairs(parts: list, v: View) -> None:
    """front view: partner = same role, similar colour, mirrored about the measured centre line"""
    half = max(v.span['right'] - v.centre, v.centre - v.span['left'], 1)
    height = max(v.span['bottom'] - v.span['top'], 1)
    for p in parts:
        p['mirror'] = {'side': 'centre', 'partner': None}
    for p in parts:
        dx = p['centroid'][0] - v.centre
        if abs(dx) < .08 * half or p['mirror']['partner']:
            continue
        best = None
        for q in parts:
            if q is p or q['role'] != p['role'] or q['mirror']['partner'] or (q['centroid'][0] - v.centre) * dx >= 0:
                continue
            miss = abs(abs(q['centroid'][0] - v.centre) - abs(dx)) / half + abs(q['centroid'][1] - p['centroid'][1]) / height
            if miss < .12 and np.linalg.norm(lab(q['colour']) - lab(p['colour'])) < 35 and (best is None or miss < best[0]):
                best = (miss, q)
        p['mirror']['side'] = 'R' if dx > 0 else 'L'
        if best:
            p['mirror']['partner'] = best[1]['id']
            best[1]['mirror'] = {'side': 'L' if dx > 0 else 'R', 'partner': p['id']}
        else:
            p['mirror']['side'] = 'single'


def link_views(front: list, side: list) -> None:
    """a front part and a side part of the same role at overlapping rows are one part seen twice"""
    scored = []
    for f in front:
        for s in side:
            if f['role'] != s['role']:
                continue
            lo, hi = max(f['bbox'][1], s['bbox'][1]), min(f['bbox'][3], s['bbox'][3])
            span = max(f['bbox'][3], s['bbox'][3]) - min(f['bbox'][1], s['bbox'][1])
            like = 1 - abs(f['share'] - s['share']) / max(f['share'], s['share']) * .5
            if max(hi - lo, 0) / max(span, 1) > .5 and np.linalg.norm(lab(f['colour']) - lab(s['colour'])) < 45                     and max(hi - lo, 0) / max(span, 1) * like > .3:
                scored.append((max(hi - lo, 0) / max(span, 1) * like, f, s))
    for _, f, s in sorted(scored, key=lambda t: -t[0]):
        if f['other'] is None and s['other'] is None:
            f['other'], s['other'] = s['id'], f['id']


BLADE_ELONGATION = 1.8   # a covering part at least this long for its width is built as a blade


def strategy(p: dict, core_share: float, plan: dict) -> None:
    """layer, solid and detail from the body plan's role table; lion-style plans also promote big low parts to cores"""
    role = p['role']
    layer, solid, detail, _ = plan['roles'].get(role, ('covering', 'hull', 'plain', UNKNOWN_COLOUR))
    if plan['zone_of_role'] or not plan['zones']:
        p['zone'] = plan['zone_of_role'].get(role, 'head')
    if role in plan['core_roles'] and p['share'] > core_share and p['height'] <= 3:
        layer, solid = 'core', 'core mass'
    if solid == 'blade?':
        solid = 'blade layer' if p['elongation'] >= BLADE_ELONGATION else 'hull'
    elif solid == 'spine?':
        solid = 'blade layer' if p['spine'] else 'hull'
    p['solid'], p['layer'], p['detail'] = solid, layer, detail


def zone_fit(front: list, side: list, zone: str, centre: float, roles, inset: float, min_s: float = 0.0,
             max_s: float = 1e9) -> dict:
    """synthetic core: stations (s, top, bottom, half) from the side outline of the zone's parts and the front half-width.
    roles = a set of roles, or None for every part tagged with this zone"""
    fit = {'zone': zone, 'inset': inset, 'synthetic': True, 'stations': []}

    def member(p):
        return p['zone'] == zone if roles is None else p['role'] in roles
    sides = [p for p in side if member(p)]
    fronts = [p for p in front if member(p)]
    if not sides:
        return fit
    pts = np.vstack([np.array(p['polygon']) for p in sides])
    pts = pts[(pts[:, 0] >= min_s) & (pts[:, 0] <= max_s)] if ((pts[:, 0] >= min_s) & (pts[:, 0] <= max_s)).sum() > 8 else pts
    cols = np.linspace(pts[:, 0].min(), pts[:, 0].max(), 10)
    fpts = np.vstack([np.array(p['polygon']) for p in fronts]) if fronts else None
    for c0, c1 in zip(cols[:-1], cols[1:]):
        band = pts[(pts[:, 0] >= c0) & (pts[:, 0] <= c1)]
        if len(band) < 3:
            continue
        top, bot = float(np.percentile(band[:, 1], 8)), float(np.percentile(band[:, 1], 92))
        mid = (top + bot) / 2
        row = fpts[np.abs(fpts[:, 1] - mid) < 10] if fpts is not None else []
        half = float(np.abs(row[:, 0] - centre).max()) if len(row) else .5 * (bot - top)
        fit['stations'].append([round(float((c0 + c1) / 2), 1), round(top, 1), round(bot, 1), round(half, 1)])
    return fit


def fit_cores(front: list, side: list, centre: float, plan: dict, args) -> dict:
    """one synthetic core per core zone of the body plan. Lion-style plans split head and mane behind the eyes."""
    if not plan['skull_split']:
        return {zone: zone_fit(front, side, zone, centre, roles, args.core_inset) for zone, roles in plan['cores'].items()}
    head_roles, mane_roles = plan['cores']['head'], plan['cores']['mane']
    eyes = [p for p in side if p['role'] == 'eye']
    allside = [p for p in side if p['role'] in head_roles]
    front_s = min(p['bbox'][0] for p in allside)
    eye_s = float(np.mean([p['centroid'][0] for p in eyes])) if eyes else front_s + 60
    max_s = eye_s + args.skull_length * (eye_s - front_s)         # GUESS: the skull reaches this far behind the eyes
    head_mid = eye_s + .7 * (eye_s - front_s)                      # GUESS: the mane starts behind the skull
    return {'head': zone_fit(front, side, 'head', centre, head_roles, args.core_inset, max_s=max_s),
            'mane': zone_fit(front, side, 'mane', centre, mane_roles, args.core_inset, min_s=head_mid)}


def name_parts(parts: list) -> None:
    """readable unique names; partner and view links are translated from temporary ids"""
    count, rename = {}, {}
    for p in sorted(parts, key=lambda p: (p['view'], p['role'], p['centroid'][1], p['centroid'][0])):
        key = (p['role'], p['view'])
        count[key] = count.get(key, 0) + 1
        side = ' ' + p['mirror']['side'] if p['view'] == 'front' and p['mirror']['side'] in ('R', 'L') else ''
        p['name'] = f"{p['role']}{side} {count[key]}" if p['view'] == 'front' else f"{p['role']} (side) {count[key]}"
        rename[p['id']] = f"{p['view']}:{p['name']}"
    for p in parts:
        p['id'] = rename[p['id']]
        p['other'] = rename.get(p['other'])
        if p.get('mirror', {}).get('partner'):
            p['mirror']['partner'] = rename.get(p['mirror']['partner'])


def role_colour(plan: dict, role: str) -> tuple:
    return plan['roles'].get(role, (None, None, None, UNKNOWN_COLOUR))[3]


def clean_map(out: Path, sheet: np.ndarray, v: View, parts: list) -> None:
    left, top, right, bottom = v.box
    scale = 1100 / max(right - left, bottom - top)
    ref = cv2.resize(sheet[top:bottom, left:right], None, fx=scale, fy=scale,
                     interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LANCZOS4)
    pic = np.full(ref.shape, 28, np.uint8)
    for p in sorted(parts, key=lambda p: (p['layer'] != 'core', p['height'])):
        poly = np.int32([[(x - left) * scale, (y - top) * scale] for x, y in p['polygon']])
        shade = .7 + .3 * p['height'] / 7
        cv2.fillPoly(pic, [poly], tuple(int(c * shade) for c in role_colour(v.plan, p['role'])))
        cv2.polylines(pic, [poly], True, (0, 0, 0), 3, cv2.LINE_AA)
    ordered = sorted(parts, key=lambda p: p['id'])
    for n, p in enumerate(ordered, start=1):
        p['n'] = n
        cx, cy = ((p['centroid'][0] - left) * scale, (p['centroid'][1] - top) * scale)
        label = f"{n} {p['role'][:6]}" if p['share'] > .006 else str(n)
        for ink, thick in (((0, 0, 0), 3), ((255, 255, 255), 1)):
            cv2.putText(pic, label, (int(cx) - 20, int(cy)), cv2.FONT_HERSHEY_SIMPLEX, .4, ink, thick, cv2.LINE_AA)
    strip = np.full((ref.shape[0], 340, 3), 28, np.uint8)
    for i, p in enumerate(ordered[:int(ref.shape[0] / 15) - 1]):
        line = f"{p['n']}: {p['name']} [{p['detail'][0]}{p['confidence'][0]}]"
        cv2.putText(strip, line[:48], (6, 16 + i * 15), cv2.FONT_HERSHEY_PLAIN, .95, (235, 235, 235), 1, cv2.LINE_AA)
    cv2.putText(strip, 'f focal p plain s skip / h m l confidence', (6, ref.shape[0] - 8), cv2.FONT_HERSHEY_PLAIN, .8,
                (150, 200, 150), 1, cv2.LINE_AA)
    sep = np.full((ref.shape[0], 6, 3), 255, np.uint8)
    cv2.imencode('.png', np.hstack([ref, sep, pic, sep, strip]))[1].tofile(str(out / f'parts_map_clean_{v.name}.png'))


def write_detail_plan(out: Path, parts: list, name: str) -> None:
    def names(pred) -> str:
        return ', '.join(sorted({p['role'] for p in parts if pred(p)})) or 'none found'
    text = f"""---
type: plan
status: draft
tags: [detail-plan, anatomy-blowout, part-planner]
relatedTo: [plan, trace]
---
# {name}: detail plan (written by part_planner.py from the trace; edit by hand before building)

## Detail goes here (method-notes item 5)
Focal parts, the ones the owner reads first: {names(lambda p: p['detail'] == 'focal')}.
Eyes sit deep: a pocket cut in the head core under the brow plates, the eye seated inside it.

## Kept plain (strip detail)
Core masses carry the form and stay plain: {names(lambda p: p['layer'] == 'core')} (plus a synthetic core fitted to each core zone).
Skipped: {names(lambda p: p['detail'] == 'skip')}.

## Separate or moving parts (anatomy blowout, item 21)
Each of these is its own part and is never merged into a neighbour: {names(lambda p: p['layer'] == 'accent')}.
Zones (body plan): {', '.join(sorted({p['zone'] for p in parts}))}.
Covering layers (each plate or blade its own solid over a core): {names(lambda p: p['layer'] == 'covering')}.
Mirror pairs (left and right built together): {sum(1 for p in parts if p['mirror']['partner'] and p['mirror']['side'] == 'R')}.

## Guesses to check by eye
Parts with low confidence (role or merge is a guess): {names(lambda p: p['confidence'] == 'low')}.
"""
    (out / 'detail_plan.md').write_text(text, encoding='utf-8')


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('regions')
    ap.add_argument('--out')
    ap.add_argument('--name', default='creature')
    ap.add_argument('--front', default='front')
    ap.add_argument('--side', default='side')
    ap.add_argument('--min-area', type=float, default=None,
                    help="smallest part, share of the view (default: the body plan's min_area)")
    ap.add_argument('--thin', type=float, default=4.0, help='thinner than this many sheet px = a line')
    ap.add_argument('--gap', type=float, default=5.0, help='seam width (sheet px) a merge may bridge')
    ap.add_argument('--colour', type=float, default=28.0, help='Lab distance within which colours merge')
    ap.add_argument('--height-gap', type=float, default=4.0, help='largest height difference that still merges')
    ap.add_argument('--solidity', type=float, default=.5, help='least area/convex-hull area of a merged part')
    ap.add_argument('--max-part', type=float, default=.3, help='largest merged part, share of the view')
    ap.add_argument('--core-share', type=float, default=.06)
    ap.add_argument('--skull-length', type=float, default=1.1, help='skull depth behind the eyes, in eye-to-nose lengths (a guess)')
    ap.add_argument('--core-inset', type=float, default=.88, help='synthetic cores are this share of the zone outline')
    ap.add_argument('--body', default='lion', choices=sorted(bp.PLANS), help='body plan in body_plans.py')
    ap.add_argument('--side-faces', default='left', choices=('left', 'right'), help='which way the side view faces')
    args = ap.parse_args(argv)
    plan_def = bp.PLANS[args.body]
    if args.min_area is None:
        args.min_area = plan_def['min_area']
    data = json.loads(Path(args.regions).read_text(encoding='utf-8'))
    out = Path(args.out) if args.out else Path(args.regions).parent
    sheet = ts.read(data['sheet'])
    views = {n: View(n, data['views'][n], data['regions'], args, plan_def) for n in (args.front, args.side)}
    by_view = {n: build_view(v) for n, v in views.items()}
    centre = data['views'][args.front]['centre_x']
    mirror_pairs(by_view[args.front], views[args.front])
    for p in by_view[args.side]:
        p['mirror'] = {'side': 'centre', 'partner': None}
    link_views(by_view[args.front], by_view[args.side])
    allparts = by_view[args.front] + by_view[args.side]
    for p in allparts:
        strategy(p, args.core_share, plan_def)
    name_parts(allparts)
    fits = fit_cores(by_view[args.front], by_view[args.side], centre, plan_def, args)
    for n, parts in by_view.items():
        clean_map(out, sheet, views[n], parts)
    write_detail_plan(out, allparts, args.name)
    plan = {'units': 'sheet pixels', 'centre_x': centre,
            'params': {k: v for k, v in vars(args).items() if k not in ('regions', 'out')},
            'views': {n: {'box': v.box, 'dropped': v.dropped} for n, v in views.items()}, 'cores': fits, 'parts': allparts}
    (out / 'plan.json').write_text(json.dumps(plan, indent=1, default=float), encoding='utf-8')
    kinds = {}
    for p in allparts:
        kinds[p['layer']] = kinds.get(p['layer'], 0) + 1
    print(f"{len(allparts)} parts {kinds} from {sum(len(v.pieces) for v in views.values())} pieces; dropped "
          f"{sum(len(v.dropped) for v in views.values())} -> {out}\\plan.json, parts_map_clean_*.png, detail_plan.md")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
