"""Rei Max stage 1, the trace step: reference sheet -> flat colour regions, heights, polygons, spines.

  python trace_step.py SHEET.png --view side=0,0,268,355 --view front=270,0,620,355 --out OUT

Writes into OUT: parts_map_<view>.png (THE main picture: reference | the view cut into numbered flat pieces, shade =
height level), regions.json (polygon, height, n, solid, note per piece, in SHEET pixels), heightmap.png, overlay.png.
Plain `python` has no numpy/cv2: use python.

Reused from the owner's frozen 29-Nov kit (vendor/facet_trace.py, copied unchanged): creature_mask (backdrop found
from the border), backdrop_colour, outline (hugging simplified polygon), stacking (which region lies over which,
read from shading at borders). vendor/midline_lite.py is midline.py's mirror-centre search. The optional --depth
uses facet_depth.py's Depth Anything V2 estimator (vendor/depth_estimate.py); nothing else needs a model.
What is new here is only the coarser step: facet_trace's own faces are too fragmented for studded art, so
colours are merged into K groups first. No gate fails the run; problems are printed as NOTE lines.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'vendor'))
import facet_trace as ft          # noqa: E402  (frozen kit file)
import midline_lite               # noqa: E402

WORK = 1100            # the crop is enlarged (or reduced) to this many pixels on its long side
GROUPS = 16            # colour groups the creature is merged into
MIN_SHARE = .0008      # smallest region, as a share of the crop area
SPINE_POINTS = 8       # control points on a centreline
THIN = 3.0             # long side / short side of the fitted rectangle that makes a region a spine candidate
ACCENT_HUES = ((80, 100),)   # hue ranges (OpenCV 0-179) kept as their own colour group: cyan eyes and gems
LEVELS = 8             # height plateaus
NAMES = (              # (name, test on (h 0-179, s 0-255, v 0-255)); first match wins
    ('black', lambda h, s, v: v < 70), ('charcoal', lambda h, s, v: v < 115 and s < 90),
    ('cream', lambda h, s, v: s < 60 and v > 200), ('grey', lambda h, s, v: s < 60),
    ('cyan', lambda h, s, v: 80 <= h <= 100 and s > 90), ('green', lambda h, s, v: 35 <= h < 80 and s > 70),
    ('red', lambda h, s, v: (h < 7 or h > 165) and s > 90), ('brown', lambda h, s, v: h < 25 and v < 150),
    ('orange', lambda h, s, v: h < 19 and s > 90), ('gold', lambda h, s, v: h < 34 and s > 70),
    ('tan', lambda h, s, v: h < 34),
)


def read(path) -> np.ndarray:
    picture = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR)
    if picture is None:
        raise SystemExit(f'{path}: OpenCV cannot read it (png, jpg, webp); convert it first')
    return picture


def colour_name(bgr) -> str:
    h, s, v = (int(x) for x in cv2.cvtColor(np.uint8([[bgr]]), cv2.COLOR_BGR2HSV)[0, 0])
    return next((name for name, test in NAMES if test(h, s, v)), 'other')


def flat_groups(big: np.ndarray, creature: np.ndarray, groups: int) -> tuple:
    """label image (0 = not creature) and the group colours (BGR): mean-shift flattened, then k-means in Lab"""
    flat = cv2.pyrMeanShiftFiltering(big, 6, 14)
    lab = cv2.cvtColor(flat, cv2.COLOR_BGR2LAB).astype(np.float32)
    inside = creature > 0
    samples = lab[inside]
    pick = samples[np.random.default_rng(7).choice(len(samples), min(len(samples), 60000), replace=False)]
    cv2.setRNGSeed(7)
    _, _, centres = cv2.kmeans(pick, groups, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, .5), 2,
                               cv2.KMEANS_PP_CENTERS)
    labels = np.zeros(inside.shape, np.int32)
    labels[inside] = 1 + np.argmin(((samples[:, None, :] - centres[None]) ** 2).sum(axis=2), axis=1)
    bgr = cv2.cvtColor(centres.reshape(1, -1, 3).astype(np.uint8), cv2.COLOR_LAB2BGR)[0]
    # small saturated accents (eyes, gems) are pulled out by hue first: k-means merges them into a pale group
    hsv = cv2.cvtColor(flat, cv2.COLOR_BGR2HSV)
    for low, high in ACCENT_HUES:
        accent = inside & (hsv[..., 0] >= low) & (hsv[..., 0] <= high) & (hsv[..., 1] > 90) & (hsv[..., 2] > 120)
        if accent.sum() > 40:
            bgr = np.vstack([bgr, np.uint8([flat[accent].mean(axis=0)])])
            labels[accent] = len(bgr)
    return labels, bgr


def light_backdrop(big: np.ndarray) -> np.ndarray:
    """backdrop colour: median of the pale, low-colour pixels on the crop border (a border that the creature
    runs off is mixed, so the plain median of facet_trace.backdrop_colour can land on the creature's colour)"""
    border = np.concatenate([big[:4].reshape(-1, 3), big[-4:].reshape(-1, 3), big[:, :4].reshape(-1, 3),
                             big[:, -4:].reshape(-1, 3)])
    hsv = cv2.cvtColor(border.reshape(-1, 1, 3), cv2.COLOR_BGR2HSV).reshape(-1, 3)
    pale = border[(hsv[:, 2] > 150) & (hsv[:, 1] < 50)]
    return np.median(pale if len(pale) > 50 else border, axis=0).astype(np.float32)


def spine(mask: np.ndarray, points: int) -> dict:
    """centreline of a long thin region: slice along the principal axis, take the middle of each slice.
    returns {'points': [[x, y]...], 'width': [w...]} in mask pixels"""
    ys, xs = np.nonzero(mask)
    pts = np.column_stack([xs, ys]).astype(np.float32)
    mean = pts.mean(axis=0)
    _, vectors = np.linalg.eigh(np.cov((pts - mean).T))
    axis, side = vectors[:, 1], vectors[:, 0]
    along, across = (pts - mean) @ axis, (pts - mean) @ side
    edges = np.linspace(along.min(), along.max(), points + 1)
    out, widths = [], []
    for a, b in zip(edges[:-1], edges[1:]):
        pick = (along >= a) & (along <= b)
        if pick.sum() < 3:
            continue
        mid = (across[pick].max() + across[pick].min()) / 2
        centre = mean + axis * (a + b) / 2 + side * mid
        out.append([float(centre[0]), float(centre[1])])
        widths.append(float(across[pick].max() - across[pick].min()))
    return {'points': out, 'width': widths}


def depth_levels(big: np.ndarray, masks: list, model: Path) -> list:
    """median nearness of each region from Depth Anything V2 (0 far .. 1 near); [] if it cannot run"""
    try:
        import depth_estimate
        near = depth_estimate.model_estimator(model, 518)(big)
    except Exception as error:                     # noqa: BLE001  the depth model is optional
        print(f'NOTE depth model not used: {error}')
        return []
    near = (near - near.min()) / max(float(np.ptp(near)), 1e-6)
    return [float(np.median(near[m > 0])) for m in masks]


DARK_V = 115             # value below which a pixel counts as dark (matches the 'charcoal' colour name)
EYE_SAT, EYE_VAL = 110, 185   # an eye pixel is at least this saturated and bright
EYE_RING_DARK = .45      # share of the ring around a bright blob that must be dark for it to be an eye
EYE_MIN_SHARE = .00004   # smallest eye, share of the crop area
EYE_MAX_ELONG = 2.6      # an eye is compact; claws are bigger, chevrons and slivers longer (Ash Phoenix, 2026-12-04)


def fill_gaps(big: np.ndarray, body: np.ndarray, masks: list, minimum: float) -> tuple:
    """creature pixels no region kept (dark plumage splits over many colour groups, each piece then too small) become
    new regions: dark and light leftovers separately, each connected piece at least `minimum` px.
    Returns (new masks, their mean BGR colours); the input list is not changed."""
    covered = np.zeros(body.shape, np.uint8)
    for m in masks:
        covered |= m > 0
    rest = body & (covered == 0)
    dark = cv2.cvtColor(big, cv2.COLOR_BGR2HSV)[..., 2] < DARK_V
    new_masks, new_colours = [], []
    for family in (rest & dark, rest & ~dark):
        piece = cv2.morphologyEx(np.uint8(family) * 255, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        count, parts, stats, _ = cv2.connectedComponentsWithStats(piece)
        for part in range(1, count):
            if stats[part, cv2.CC_STAT_AREA] >= minimum:
                m = cv2.morphologyEx(np.uint8(parts == part) * 255, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
                new_masks.append(m)
                new_colours.append(big[parts == part].mean(axis=0).astype(np.uint8))
    return new_masks, new_colours


def find_eyes(big: np.ndarray, body: np.ndarray, masks: list, minimum: float) -> tuple:
    """small bright saturated blobs mostly ringed by dark pixels: eyes of any hue (k-means folds a yellow eye into the
    gold of the beak, and the size filters then drop it). A blob already held by a small region (a cyan eye from
    ACCENT_HUES) is skipped. Returns (masks, mean BGR colours)."""
    small_owner = np.zeros(body.shape, bool)
    for m in masks:
        if (m > 0).sum() <= 3 * minimum:
            small_owner |= m > 0
    hsv = cv2.cvtColor(big, cv2.COLOR_BGR2HSV)
    bright = body & (hsv[..., 1] >= EYE_SAT) & (hsv[..., 2] >= EYE_VAL)
    dark = hsv[..., 2] < DARK_V
    smallest = EYE_MIN_SHARE * big.shape[0] * big.shape[1]
    count, parts, stats, _ = cv2.connectedComponentsWithStats(np.uint8(bright) * 255)
    ring_kernel = np.ones((9, 9), np.uint8)
    new_masks, new_colours = [], []
    for part in range(1, count):
        area = stats[part, cv2.CC_STAT_AREA]
        if not smallest <= area <= minimum:          # bigger than the smallest kept region is a claw or a plate
            continue
        blob = np.uint8(parts == part) * 255
        (_, _), (w, h), _ = cv2.minAreaRect(cv2.findNonZero(blob))
        if max(w, h) > EYE_MAX_ELONG * max(min(w, h), 1):
            continue
        if small_owner[blob > 0].mean() > .6:
            continue
        ring = (cv2.dilate(blob, ring_kernel) > 0) & (blob == 0)
        if dark[ring].mean() >= EYE_RING_DARK:
            new_masks.append(blob)
            new_colours.append(big[parts == part].mean(axis=0).astype(np.uint8))
    return new_masks, new_colours


def trace_view(name: str, sheet: np.ndarray, box: tuple, args) -> tuple:
    left, top, right, bottom = box
    crop = sheet[top:bottom, left:right]
    scale = WORK / max(crop.shape[:2])
    big = cv2.resize(crop, None, fx=scale, fy=scale, interpolation=cv2.INTER_LANCZOS4 if scale > 1 else cv2.INTER_AREA)
    creature = ft.creature_mask(big)
    labels, colours = flat_groups(big, creature, args.groups)
    backdrop = light_backdrop(big)
    for g, colour in enumerate(colours, start=1):    # a colour group the same as the backdrop is background
        if np.linalg.norm(colour.astype(np.float32) - backdrop) < ft.BACKDROP_STEP:
            labels[labels == g] = 0
    body = labels > 0
    minimum = args.min_share * big.shape[0] * big.shape[1]
    masks, owners = [], []
    for g in range(1, len(colours) + 1):
        group = cv2.morphologyEx(np.uint8(labels == g) * 255, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        count, parts, stats, _ = cv2.connectedComponentsWithStats(group)
        for part in range(1, count):
            if stats[part, cv2.CC_STAT_AREA] >= minimum:
                masks.append(cv2.morphologyEx(np.uint8(parts == part) * 255, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
                owners.append(g)
    gap_masks, gap_colours = fill_gaps(big, body, masks, minimum)
    eye_masks, eye_colours = find_eyes(big, body, masks, minimum)
    first_gap, first_eye = len(masks), len(masks) + len(gap_masks)
    for new_masks, new_colours in ((gap_masks, gap_colours), (eye_masks, eye_colours)):
        for m, c in zip(new_masks, new_colours):
            colours = np.vstack([colours, np.uint8([c])])
            masks.append(m)
            owners.append(len(colours))
    layer, over = ft.stacking(masks, big)
    near = depth_levels(big, masks, Path(args.depth)) if args.depth else []

    def to_sheet(p) -> list:
        return [round(left + float(p[0]) / scale, 1), round(top + float(p[1]) / scale, 1)]

    regions, count_by_name, mask_of = [], {}, []
    for i, mask in enumerate(masks):
        corners, lost = ft.outline(mask)
        if corners is None or len(corners) < 3:
            continue
        colour = colours[owners[i] - 1]
        kind = colour_name(colour)
        (_, _), (w, h), _ = cv2.minAreaRect(np.int32(corners))
        x0, y0, bw, bh = cv2.boundingRect(np.uint8(mask))
        edge = x0 <= 2 or y0 <= 2 or x0 + bw >= big.shape[1] - 2 or y0 + bh >= big.shape[0] - 2
        fill = float((mask > 0).sum()) / max(bw * bh, 1)
        if fill < .12 and np.hypot(bw, bh) > .4 * np.hypot(*big.shape[:2]):
            continue                     # a long sparse sliver: a grid line or ground line, not a part
        gap = np.linalg.norm(colour.astype(np.float32) - backdrop)
        is_eye = i >= first_eye
        if not is_eye and (min(w, h) < args.thin_px or gap < 28 or (edge and (gap < 60 or min(bw, bh) < 25))):
            continue                     # grid lines, the sheet's top bar, leftover backdrop cells
        count_by_name[kind] = count_by_name.get(kind, 0) + 1
        elongation = max(w, h) / max(min(w, h), 1)
        region = {'id': f'{name}-{kind}-{count_by_name[kind]:02d}', 'view': name, 'colour_name': kind,
                  'colour': '%02x%02x%02x' % (int(colour[2]), int(colour[1]), int(colour[0])),
                  'polygon': [to_sheet(p) for p in corners],
                  'area_share': round(float((mask > 0).sum()) / max(body.sum(), 1), 4),
                  'layer': layer[i], '_over': sorted(over[i]), '_mask': i, 'elongation': round(elongation, 2),
                  'lost': round(lost, 2)}
        if is_eye:
            region['accent'] = 'eye'     # small bright blob ringed by dark: never dropped or merged downstream
        elif i >= first_gap:
            region['filled'] = True      # made by the gap fill from pixels no colour group kept
        if near:
            region['depth'] = round(near[i], 3)
        if elongation >= THIN and w * h > 4 * minimum:
            line = spine(mask, args.spine)
            region['spine'] = {'points': [to_sheet(p) for p in line['points']],
                               'width': [round(x / scale, 1) for x in line['width']]}
        regions.append(region)
        mask_of.append(i)
    ids = {r['_mask']: r['id'] for r in regions}
    owner = np.zeros(big.shape[:2], np.int64)
    for i in ids:
        owner[masks[i] > 0] = i + 2
    touches = {r['id']: set() for r in regions}
    for a, b, length in ft._pairs(owner).tolist():
        if length >= 12 and a - 2 in ids and b - 2 in ids:
            touches[ids[a - 2]].add(ids[b - 2])
            touches[ids[b - 2]].add(ids[a - 2])
    for r in regions:                                # `over` held mask indexes; make them region ids
        r['over'] = sorted(ids[j] for j in r.pop('_over') if j in ids)
        r['touches'] = sorted(touches[r['id']])
        del r['_mask']
    biggest = max((r['area_share'] for r in regions), default=0)
    notes = [f'{name}: {len(regions)} regions, scale x{scale:.2f}, backdrop BGR {backdrop.astype(int).tolist()}']
    if biggest > .45:
        notes.append(f'{name}: one region holds {biggest:.0%} of the creature; same-colour touching parts are merged')
    return regions, notes, big, scale, (left, top)


def heights(regions: list) -> None:
    """plateau per region. Rank = stacking layer (read from shading at borders), refined by depth when present.
    Heights only decide depth and layer order of measured regions; nothing is extruded from them."""
    by_view = {}
    for r in regions:
        by_view.setdefault(r['view'], []).append(r)
    for rows in by_view.values():
        raw = np.array([(r.get('depth', 0) * 4 + r['layer']) for r in rows])
        rank = raw.argsort().argsort() / max(len(raw) - 1, 1)          # percentile, so all LEVELS plateaus are used
        for r, share in zip(rows, rank):
            r['height'] = int(round(share * (LEVELS - 1)))


def build_notes(regions: list, views: dict) -> None:
    """per piece: what it sits in front of / behind (from touching neighbours' heights), and a suggested solid.
    A suggestion only: hull = convex solid of the polygon points, skin = a ring section wrapped round a larger form,
    blade = tapering shard or chain along the spine."""
    by_id = {r['id']: r for r in regions}
    for r in regions:
        near = [by_id[t] for t in r['touches'] if t in by_id]
        front_of = [n['id'] for n in near if n['height'] < r['height']]
        behind = [n['id'] for n in near if n['height'] > r['height']]
        r['in_front_of'], r['behind'] = front_of[:4], behind[:4]
        box = views[r['view']]['box']
        wide = (max(p[0] for p in r['polygon']) - min(p[0] for p in r['polygon'])) / max(box[2] - box[0], 1)
        if r.get('spine'):
            r['solid'] = 'blade'
        elif r['area_share'] > .03 or wide > .4:
            r['solid'] = 'skin'
        else:
            r['solid'] = 'hull'
        parts = [f"{r['solid']}, height {r['height']}/{LEVELS - 1}"]
        if front_of:
            parts.append('in front of ' + ', '.join(i.split('-', 1)[1] for i in front_of[:3]))
        if behind:
            parts.append('behind ' + ', '.join(i.split('-', 1)[1] for i in behind[:3]))
        r['note'] = '; '.join(parts)


def parts_maps(out: Path, results: list) -> None:
    """THE main picture: per view, the reference on the left, the same view cut into numbered flat pieces on the
    right. Shade = height level (light = near the viewer, dark = far), a dark outline between pieces."""
    for regions, big, scale, origin in results:
        cut = np.full(big.shape, 30, np.uint8)
        view = regions[0]['view'] if regions else 'view'
        for r in sorted(regions, key=lambda r: (r['height'], -r['area_share'])):
            poly = np.int32([[(x - origin[0]) * scale, (y - origin[1]) * scale] for x, y in r['polygon']])
            shade = int(45 + 200 * r['height'] / (LEVELS - 1))
            cv2.fillPoly(cut, [poly], (shade, shade, shade))
            cv2.polylines(cut, [poly], True, (0, 0, 0), 3, cv2.LINE_AA)
        for n, r in enumerate(sorted(regions, key=lambda r: r['id']), start=1):
            r['n'] = n
            poly = np.int32([[(x - origin[0]) * scale, (y - origin[1]) * scale] for x, y in r['polygon']])
            cx, cy = (int(v) for v in poly.mean(axis=0))
            ink = (0, 0, 0) if r['height'] > 3 else (255, 255, 255)
            cv2.putText(cut, str(n), (cx - 8, cy + 5), cv2.FONT_HERSHEY_SIMPLEX, .45, ink, 1, cv2.LINE_AA)
        panel = np.hstack([big, np.full((big.shape[0], 6, 3), 255, np.uint8), cut])
        cv2.imencode('.png', panel)[1].tofile(str(out / f'parts_map_{view}.png'))


def pictures(out: Path, results: list) -> None:
    sheets_over, sheets_height = [], []
    for regions, big, scale, origin in results:
        over, level = (big * .55).astype(np.uint8), np.zeros(big.shape[:2], np.uint8)

        def px(points) -> np.ndarray:
            return np.int32([[(x - origin[0]) * scale, (y - origin[1]) * scale] for x, y in points])

        for r in sorted(regions, key=lambda r: r['layer']):
            poly = px(r['polygon'])
            bgr = tuple(int(r['colour'][k:k + 2], 16) for k in (4, 2, 0))
            cv2.fillPoly(over, [poly], bgr)
            cv2.polylines(over, [poly], True, (20, 20, 20), 2, cv2.LINE_AA)
            cv2.fillPoly(level, [poly], int(40 + 215 * r['height'] / (LEVELS - 1)))
            if 'spine' in r:
                line = px(r['spine']['points'])
                cv2.polylines(over, [line], False, (60, 60, 255), 2, cv2.LINE_AA)
                for p in line:
                    cv2.circle(over, (int(p[0]), int(p[1])), 6, (80, 255, 80), -1)
                    cv2.circle(over, (int(p[0]), int(p[1])), 6, (0, 0, 0), 1)
            cx, cy = (int(v) for v in poly.mean(axis=0))
            tag = r['id'].split('-', 1)[1]
            cv2.putText(over, tag, (cx - 24, cy), cv2.FONT_HERSHEY_PLAIN, 1.1, (0, 0, 0), 3)
            cv2.putText(over, tag, (cx - 24, cy), cv2.FONT_HERSHEY_PLAIN, 1.1, (255, 255, 255), 1)
        sheets_over.append(np.hstack([big, over]))
        sheets_height.append(cv2.cvtColor(level, cv2.COLOR_GRAY2BGR))
    for name, items in (('overlay.png', sheets_over), ('heightmap.png', sheets_height)):
        wide = max(i.shape[1] for i in items)
        rows = [np.pad(i, ((0, 0), (0, wide - i.shape[1]), (0, 0))) for i in items]
        cv2.imencode('.png', np.vstack(rows))[1].tofile(str(out / name))


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('sheet')
    parser.add_argument('--view', action='append', metavar='NAME=L,T,R,B', help='sheet-pixel box; repeat per view')
    parser.add_argument('--out', default='trace_out')
    parser.add_argument('--groups', type=int, default=GROUPS, help='colour groups (more = finer regions)')
    parser.add_argument('--min-share', type=float, default=MIN_SHARE, help='smallest region as share of the crop')
    parser.add_argument('--thin-px', type=float, default=12, help='regions thinner than this (work px) are lines')
    parser.add_argument('--spine', type=int, default=SPINE_POINTS, help='control points per centreline')
    parser.add_argument('--depth', metavar='ONNX', help='optional Depth Anything V2 model to refine heights')
    parser.add_argument('--centre', action='append', metavar='NAME=X', help='mirror line of a view in sheet px')
    args = parser.parse_args(argv)
    sheet = read(args.sheet)
    views = {}
    for spec in args.view or [f'view=0,0,{sheet.shape[1]},{sheet.shape[0]}']:
        name, box = spec.split('=')
        views[name] = tuple(int(v) for v in box.split(','))
        left, top, right, bottom = views[name]
        if not (0 <= left < right <= sheet.shape[1] and 0 <= top < bottom <= sheet.shape[0]):
            raise SystemExit(f'{name}: box {views[name]} is not inside the {sheet.shape[1]}x{sheet.shape[0]} picture')
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    every, results, notes, info = [], [], [], {}
    given = dict(c.split('=') for c in args.centre or [])
    for name, box in views.items():
        regions, view_notes, big, scale, origin = trace_view(name, sheet, box, args)
        every += regions
        notes += view_notes
        results.append((regions, big, scale, origin))
        centre = float(given[name]) if name in given else None
        match = None
        if centre is None and name.lower().startswith(('front', 'back')):
            creature = cv2.resize(ft.creature_mask(big), (box[2] - box[0], box[3] - box[1])) > 127
            column, match = midline_lite.centre_of(creature)
            centre = box[0] + column
        info[name] = {'box': list(box), 'scale_to_work': round(scale, 3), 'centre_x': centre,
                      'centre_match': None if match is None else round(match, 3)}
    heights(every)
    build_notes(every, {n: {'box': b} for n, b in views.items()})
    parts_maps(out, results)
    pictures(out, results)
    (out / 'regions.json').write_text(json.dumps({
        'units': 'sheet pixels, origin top left of the whole image', 'sheet': str(Path(args.sheet).resolve()),
        'views': info, 'levels': LEVELS, 'regions': every}, indent=1), encoding='utf-8')
    for line in notes:
        print('NOTE', line)
    print(f'{len(every)} regions -> {out}\\regions.json, overlay.png, heightmap.png. Open overlay.png and look.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
