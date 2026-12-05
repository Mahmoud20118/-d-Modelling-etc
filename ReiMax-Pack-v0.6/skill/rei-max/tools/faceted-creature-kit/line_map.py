"""Which drawn lines are shape and which are only paint (system Python with OpenCV and onnxruntime).

  python line_map.py <depth_job.json> [--view side] [--out FOLDER]

Uses the traced pieces of one view and the same depth model as facet_depth.py. Every border between flat-colour
facets is sorted into:
  silhouette  the outer edge                      (white)
  part        two traced pieces, or a depth jump  (magenta)
  ridge       surfaces lean away from the line: convex            (red)
  valley      surfaces lean into the line: concave                (cyan)
  material    same tilt both sides: a colour change, NOT geometry (yellow)
Views are cut from the job's "front_picture". Their boxes come from parts_job.json beside the job, or from
  "boxes": {"side": [left, top, right, bottom]}
No depth features are needed, so this runs right after part tracing.

  python line_map.py <job.json> --inked [--view side]

--inked follows the picture's own drawn lines over the whole creature; no traced pieces are needed. The job
gives "front_picture" and "boxes", and may give (all in sheet pixels):
  "ignore": {view: [[left, top, right, bottom], ...]}   painted over first: labels, a neighbouring view
  "behind": {view: [polygon, ...]}                     parts standing behind another, such as a far leg
  "parts":  {view: {"name": polygon}}                  named parts, drawn on <view>_parts.png with the share of
                                                       the creature they cover; what is left shows red
  "centre": {view: column}                             a part named "... L" is mirrored to "... R" about it
                                                       (leave uneven things, such as a tilted crown, unmirrored)
  "brighten": 20, or {view: 20, ...}                   for black or very dark creatures: the brightest value (5 to
                                                       40) of the drawn lines. Lines are traced on a brightened
                                                       copy; the pictures still show the original
  "gold_edges": true                                   also traces the brown grooves and facet edges on gold parts
  "hand_lines": {view: {kind: [[[x, y], ...], ...]}}   lines typed by hand where the tracer misses them (brow,
                                                       eyes, nostrils, mouth). kind: silhouette, part, raised,
                                                       sunk, colour
Writes <view>_lines.png (reference, lines on it, lines alone) and <view>_lines.json.
The tilts are one picture's estimate: check ridges and valleys against the other views before building.

  python line_map.py <job.json> --grid [left top right bottom] [--zoom 4] [--view side]

--grid writes <view>_grid.png, the view or the given box enlarged with sheet-pixel ticks, for reading off
points to type into the job or the model. It needs no depth model.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

import depth
import facet_depth
import studio
import trace_set

RELIEF = .5          # the estimate's whole range is taken to be this share of the picture's short side
TURN = 14            # degrees the tilt must change across a line to count as a ridge or valley
STEP = .03           # a depth jump over this share of the short side is a part edge
COLOURS = {'silhouette': (255, 255, 255), 'part': (240, 60, 240), 'ridge': (50, 50, 235),
           'valley': (230, 215, 40), 'material': (20, 215, 250), 'behind': (90, 205, 90)}  # blue, green, red
ORDER = ('material', 'valley', 'ridge', 'part', 'behind', 'silhouette')   # later ones are drawn on top
WORDS = {'silhouette': 'silhouette', 'part': 'part outline (inked)', 'ridge': 'convex ridge',
         'valley': 'concave valley', 'material': 'material boundary (not geometry)',
         'behind': 'behind (separate part)'}
EASE = 3.0           # how far a border may be straightened when drawn, picture pixels

# tracing from the picture's own drawn lines, all sizes in pixels of the picture enlarged UPSCALE times
UPSCALE = 4
BLACK = 48           # a pixel whose brightest channel is under this is a drawn line
DIM, CONTRAST = 100, 26      # so is a dim pixel this much darker than what surrounds it
REACH = 17           # how far round a pixel its surroundings are looked at (wider than any drawn line)
SPECK = 150          # smallest region between lines
SMALLEST = 150       # smallest shade inside a region
ALIKE, SEEN_THROUGH = 5, .4  # an enclosed hole stays open when this share of it is this close to the backdrop
SNAP = 10            # sheet pixels a named part reaches out to take the creature's edge beside it
PART_COLOURS = ((60, 140, 240), (60, 200, 90), (230, 170, 40), (200, 80, 200), (40, 210, 230), (180, 120, 90),
                (120, 90, 230), (150, 200, 40))
MISSED = (30, 30, 235)
# brightening a dark creature for tracing: only pixels whose brightest channel is under DARK change, so pale
# parts are not mistaken for backdrop. Judged on a real black creature; a continuous curve found far fewer lines
DARK, LINE_LEVELS = 90, (5, 40)
HAND_KINDS = {'silhouette': 'silhouette', 'part': 'part', 'raised': 'ridge', 'sunk': 'valley', 'colour': 'material'}
GRID_STEP = 20       # sheet pixels between grid ticks


def read_job(path: Path, inked: bool = False) -> dict:
    """the depth job, without asking for depth features: the line map comes before them"""
    try:
        job = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise depth.DepthError(f'cannot read {path}: {error}') from error
    if inked and 'front_picture' not in job:
        raise depth.DepthError('job.json needs a "front_picture"')
    if not inked and ('pieces' not in job or 'front' not in job):
        raise depth.DepthError('job.json needs "pieces" and "front"')
    return {'front': 'front', **job, 'folder': path.resolve().parent}


def view_box(job: dict, view: str):
    """the view's box on the sheet: from this job, else from the part-tracing job beside it"""
    box = job.get('boxes', {}).get(view) or (job.get('front_box') if view == job['front'] else None)
    if box:
        return box
    try:
        parts = json.loads((job['folder'] / 'parts_job.json').read_text(encoding='utf-8'))
        return parts['views'][view]['box']
    except (OSError, ValueError, KeyError):
        return None


def view_picture(job: dict, traced: dict, view: str) -> np.ndarray:
    if not job.get('front_picture'):
        raise depth.DepthError('the job needs a "front_picture"')
    box = view_box(job, view)
    if not box:
        source = studio.read_picture(job['folder'] / job['front_picture'])
        width, height = traced['sizes'][view]
        if view != job['front'] or source is None or abs(source.shape[1] / source.shape[0] - width / height) > .03:
            raise depth.DepthError(f'add "boxes": {{"{view}": [left, top, right, bottom]}} to the job')
    job = {k: v for k, v in job.items() if k != 'front_box'}
    return depth.front_colour({**job, 'front_box': box} if box else job, traced['sizes'][view])


def facet_map(picture: np.ndarray, traced: dict, view: str) -> tuple:
    """(facet label of every pixel inside the creature, piece number of each label)"""
    pieces = [p for p in traced['pieces'] if p['view'] == view]
    if not pieces:
        raise depth.DepthError(f'no traced pieces for the {view} view')
    areas = {p['id']: cv2.contourArea(np.float32(p['points'])) for p in pieces}
    order = sorted(areas, key=areas.get, reverse=True)             # small pieces sit on top of large ones
    owner = facet_depth.piece_owner(traced, view, order)
    labels = facet_depth.split_facets(picture, owner)
    piece_of = np.zeros(int(labels.max()) + 1, np.int32)
    for label in np.unique(labels[labels > 0]):
        piece_of[label] = np.bincount(owner[labels == label]).argmax()
    inside = depth.fill_gaps(np.uint8(np.where(labels > 0, 255, 0))) > 0
    return np.where(inside, facet_depth.nearest_label(labels), 0), piece_of


# ---------------------------------------------------------------- tracing from the drawn lines

def gold_lines(picture: np.ndarray) -> np.ndarray:
    """edges inside gold areas: grooves on shiny metal are drawn brown, too pale to count as ink"""
    blue, green, red = (picture[..., i].astype(int) for i in range(3))
    gold = cv2.erode(np.uint8((red - blue > 70) & (green - blue > 40)), np.ones((3, 3), np.uint8))
    shade = cv2.GaussianBlur(cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    edges = cv2.dilate(cv2.Canny(shade, 40, 90), np.ones((2, 2), np.uint8))
    edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))   # both sides of a thin groove
    return (edges > 0) & (gold > 0)


def inked_picture(job: dict, view: str, level=None, gold: bool = False) -> tuple:
    """(the view cut from the sheet and enlarged, its box), ignored areas painted with the backdrop.
    With a `level` or `gold` this is a tracing copy: brightened, gold grooves inked, both before enlarging,
    which keeps thin lines"""
    box = job.get('boxes', {}).get(view)
    if not box:
        raise depth.DepthError(f'add "boxes": {{"{view}": [left, top, right, bottom]}} to the job')
    source = studio.read_picture(job['folder'] / job['front_picture'])
    if source is None:
        raise depth.DepthError(f'cannot open {job["front_picture"]}')
    source = source[..., :3].copy()
    box = sheet_box(box, source, view)
    left, top, right, bottom = box
    cut = source[top:bottom, left:right]
    backdrop = np.median(np.concatenate([cut[0], cut[:, 0], cut[:, -1]]), axis=0)
    for x0, y0, x1, y1 in job.get('ignore', {}).get(view, []):
        x0, y0, x1, y1 = (max(0, int(round(v))) for v in (x0, y0, x1, y1))
        source[y0:y1, x0:x1] = backdrop
    grooves = gold_lines(source) if gold else None
    if level is not None:
        source = brightened(source, level)
    if grooves is not None:
        source[grooves] = 0
    return cv2.resize(source[top:bottom, left:right], None, fx=UPSCALE, fy=UPSCALE,
                      interpolation=cv2.INTER_LANCZOS4), box


def sheet_box(box: list, sheet: np.ndarray, view: str) -> list:
    """the box as whole sheet pixels; stop on one that reaches past the sheet, which slicing would silently
    crop, wrap or empty"""
    try:
        left, top, right, bottom = (int(round(v)) for v in box)
    except (TypeError, ValueError) as error:
        raise depth.DepthError(f'the {view} box must be [left, top, right, bottom], not {box!r}') from error
    height, width = sheet.shape[:2]
    if not (0 <= left < right <= width and 0 <= top < bottom <= height):
        raise depth.DepthError(f'the {view} box {list(box)} does not fit the {width} x {height} sheet')
    return [left, top, right, bottom]


def enlarged(polygon: list, box: list) -> np.ndarray:
    """sheet pixels -> pixels of the enlarged view"""
    return np.int32(np.round((np.float32(polygon) - box[:2]) * UPSCALE))


def behind_mask(job: dict, view: str, box: list, shape: tuple) -> np.ndarray:
    mask = np.zeros(shape, np.uint8)
    for polygon in job.get('behind', {}).get(view, []):
        cv2.fillPoly(mask, [enlarged(polygon, box)], 1)
    return mask > 0


def fill_painted_holes(picture: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """close the enclosed holes that are mostly not backdrop colour: pale highlights, not see-through gaps"""
    if mask.all():
        return mask
    lab = cv2.cvtColor(picture, cv2.COLOR_BGR2LAB).astype(float)
    backdrop = np.median(lab[~mask], axis=0)
    count, found = cv2.connectedComponents(np.uint8(~mask), connectivity=4)
    outside = set(np.unique(np.concatenate([found[0], found[-1], found[:, 0], found[:, -1]])))
    filled = mask.copy()
    for number in set(range(1, count)) - outside:
        hole = found == number
        if (np.linalg.norm(lab[hole] - backdrop, axis=1) < ALIKE).mean() < SEEN_THROUGH:
            filled |= hole
    return filled


def drawn_lines(picture: np.ndarray) -> np.ndarray:
    """the pixels of the picture's own dark lines"""
    value = picture.max(axis=2)
    around = cv2.morphologyEx(value, cv2.MORPH_CLOSE,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (REACH, REACH)))
    return (value < BLACK) | ((value < DIM) & (cv2.subtract(around, value) > CONTRAST))


def mark_drawn(edges: list, line: np.ndarray) -> list:
    """a border that runs along a drawn line is a part outline, even where the line does not close a shape"""
    marked = []
    for edge in edges:
        spots = np.array(edge['points'])
        if edge['kind'] != 'silhouette' and line[spots[:, 1], spots[:, 0]].mean() > .5:
            edge = {**edge, 'kind': 'part'}
        marked.append(edge)
    return marked


def inked_facets(picture: np.ndarray, mask: np.ndarray, behind: np.ndarray, line: np.ndarray) -> tuple:
    """(facet labels, drawn region of each facet, facets that stand behind)"""
    labels = np.zeros(mask.shape, np.int32)
    piece_of, far, region = [0], set(), 0
    for is_far, side in ((False, mask & ~line & ~behind), (True, mask & ~line & behind)):
        count, found, stats, _ = cv2.connectedComponentsWithStats(np.uint8(side), connectivity=4)
        for number in range(1, count):
            x, y, width, height, area = stats[number]
            if area < SPECK:
                continue
            region += 1
            window = (slice(max(y - 6, 0), y + height + 6), slice(max(x - 6, 0), x + width + 6))
            inside = found[window] == number
            shades = facet_depth.split_facets(picture[window], np.int32(inside), SMALLEST)
            first = len(piece_of)
            labels[window][inside] = shades[inside] + first - 1
            piece_of += [region] * int(shades.max())
            if is_far:
                far.update(range(first, len(piece_of)))
    if not region:
        raise depth.DepthError('no creature found in this box')
    return np.where(mask, facet_depth.nearest_label(labels), 0), np.array(piece_of, np.int32), far


def mark_behind(edges: list, far: set) -> list:
    """lines of a part behind get their own colour; where it meets a near part, that is the near outline"""
    marked = []
    for edge in edges:
        a, b = edge['facets']
        if b in far and (a == 0 or a in far):
            edge = {**edge, 'kind': 'behind'}
        elif a and (a in far) != (b in far):
            edge = {**edge, 'kind': 'silhouette'}
        marked.append(edge)
    return marked


def named_parts(job: dict, view: str, box: list) -> dict:
    """name -> polygon in the enlarged view; "... L" is mirrored about the view's centre"""
    centre = job.get('centre', {}).get(view)
    made = {}
    for name, polygon in job.get('parts', {}).get(view, {}).items():
        made[name] = enlarged(polygon, box)
        if centre is not None and name.endswith(' L'):
            made[name[:-1] + 'R'] = enlarged([[2 * centre - x, y] for x, y in polygon], box)
    return made


def parts_drawing(picture: np.ndarray, mask: np.ndarray, parts: dict) -> tuple:
    """(reference beside the named parts, percent of the creature they cover).

    A part reaches out up to SNAP sheet pixels, so its outline follows the creature's drawn edge."""
    claimed = np.zeros(mask.shape, np.int32)
    names = list(parts)
    for number, name in enumerate(names, start=1):
        area = np.zeros(mask.shape, np.uint8)
        cv2.fillPoly(area, [parts[name]], 1)
        claimed[(area > 0) & mask] = number
    if claimed.any():
        away = cv2.distanceTransform(np.uint8(claimed == 0), cv2.DIST_L2, 5)
        near = mask & (claimed == 0) & (away <= SNAP * UPSCALE)
        claimed[near] = facet_depth.nearest_label(claimed)[near]
    shown = (picture * .45 + 60).astype(np.uint8)
    kinds = list(dict.fromkeys(name.removesuffix(' L').removesuffix(' R') for name in names))
    outlines, spots = [], []
    for number, name in enumerate(names, start=1):
        spot = claimed == number
        if not spot.any():
            continue
        colour = PART_COLOURS[kinds.index(name.removesuffix(' L').removesuffix(' R')) % len(PART_COLOURS)]
        shown[spot] = (shown[spot] * .4 + np.array(colour) * .6).astype(np.uint8)
        contours, _ = cv2.findContours(np.uint8(spot), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        outlines += [cv2.approxPolyDP(c, EASE, True) for c in contours]
        if not name.endswith(' R'):                              # words sit at the roomiest point of the part
            room = cv2.distanceTransform(np.pad(np.uint8(spot), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]
            spots.append((name.removesuffix(' L'), np.unravel_index(room.argmax(), room.shape)))
    shown[mask & (claimed == 0)] = MISSED
    size = max(.5, picture.shape[1] / 1500)
    cv2.polylines(shown, outlines, True, (255, 255, 255), max(1, int(size * 3)), cv2.LINE_AA)
    for words, (y, x) in spots:
        (width, height), _ = cv2.getTextSize(words, cv2.FONT_HERSHEY_SIMPLEX, size, 2)
        at = (int(np.clip(x - width // 2, 0, max(0, picture.shape[1] - width))), int(y + height // 2))
        for colour, thick in (((0, 0, 0), max(3, int(size * 7))), ((255, 255, 255), max(1, int(size * 2)))):
            cv2.putText(shown, words, at, cv2.FONT_HERSHEY_SIMPLEX, size, colour, thick, cv2.LINE_AA)
    share = 100 * ((claimed > 0) & mask).sum() / max(1, mask.sum())
    sheet = np.hstack([depth.labelled(picture, 'reference'), depth.labelled(shown, 'parts (red = not traced)')])
    return sheet, share


# ---------------------------------------------------------------- tilts, borders and the drawing

def facet_planes(labels: np.ndarray, estimate: np.ndarray) -> tuple:
    """depth in picture pixels (bigger = farther) and one plane per facet"""
    inside = labels > 0
    low, high = np.percentile(estimate[inside], (1, 99))
    far = -estimate * (RELIEF * min(labels.shape) / max(float(high - low), 1e-6))
    ys, xs = np.indices(labels.shape)
    planes = np.zeros((int(labels.max()) + 1, 3))
    for label in np.unique(labels[inside]):
        region = labels == label
        inner = cv2.erode(region.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        use = inner if inner.sum() >= 12 else region
        planes[label] = facet_depth.fit_plane(xs[use], ys[use], far[use])
    return far, planes


def borders(labels: np.ndarray, planes: np.ndarray) -> dict:
    """(facet a, facet b) -> its border pixels, with the change of tilt and the depth jump at each"""
    found = {}
    for axis in (1, 0):                                            # neighbours side by side, then above and below
        near = labels[:, :-1] if axis else labels[:-1, :]
        beyond = labels[:, 1:] if axis else labels[1:, :]
        ys, xs = np.nonzero(near != beyond)
        a, b = near[ys, xs], beyond[ys, xs]
        slope = 0 if axis else 1
        turn = np.degrees(np.arctan(planes[b, slope]) - np.arctan(planes[a, slope]))
        # the creature's own pixel of the pair: the far one when the near one is backdrop, else the near one
        qx, qy = np.where(a == 0, xs + axis, xs), np.where(a == 0, ys + (1 - axis), ys)
        at_a = planes[a, 0] * xs + planes[a, 1] * ys + planes[a, 2]
        at_b = planes[b, 0] * xs + planes[b, 1] * ys + planes[b, 2]
        jump = np.abs(at_b - at_a)
        for row in range(len(a)):
            key = (int(min(a[row], b[row])), int(max(a[row], b[row])))
            found.setdefault(key, []).append((int(xs[row]), int(ys[row]), float(turn[row]), float(jump[row]),
                                              int(qx[row]), int(qy[row])))
    return found


def sort_borders(found: dict, piece_of: np.ndarray, short: int) -> list:
    edges = []
    for (a, b), pixels in found.items():
        values = np.array(pixels, float)
        turn, jump = float(values[:, 2].mean()), float(np.median(values[:, 3]))
        if a == 0:
            kind = 'silhouette'
        elif piece_of[a] != piece_of[b] or jump > STEP * short:
            kind = 'part'
        elif abs(turn) > TURN:
            kind = 'ridge' if turn > 0 else 'valley'
        else:
            kind = 'material'
        # the outer edge is drawn on the creature's own pixel, not on the backdrop beside it
        spots = [[p[4], p[5]] if a == 0 else [p[0], p[1]] for p in pixels]
        edges.append({'kind': kind, 'facets': [a, b], 'turn': 0.0 if a == 0 else round(turn, 1),
                      'pixels': len(pixels), 'points': spots})
    return edges


def straight_lines(points: list) -> list:
    """one border's pixels as a few straight-sided polylines"""
    spots = np.array(points)
    low = spots.min(axis=0) - 2
    local = np.zeros(tuple((spots.max(axis=0) - low + 3)[::-1]), np.uint8)
    local[spots[:, 1] - low[1], spots[:, 0] - low[0]] = 255
    contours, _ = cv2.findContours(local, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    return [np.int32(cv2.approxPolyDP(c, EASE, True).reshape(-1, 2) + low) for c in contours]


def drawing(picture: np.ndarray, edges: list) -> np.ndarray:
    on_top = (picture * .45 + 60).astype(np.uint8)
    alone = np.full(picture.shape, 26, np.uint8)
    thick = max(2, min(picture.shape[:2]) // 600 + 1)
    for kind in ORDER:
        lines = [line for e in edges if e['kind'] == kind for line in straight_lines(e['points'])]
        for sheet in (on_top, alone):
            cv2.polylines(sheet, lines, True, COLOURS[kind], thick, cv2.LINE_AA)
    sheet = np.hstack([depth.labelled(picture, 'reference'), depth.labelled(on_top, 'lines on it'),
                       depth.labelled(alone, 'lines alone')])
    size = max(1.0, sheet.shape[1] / 2600)
    key = np.full((int(44 * size), sheet.shape[1], 3), 26, np.uint8)
    x = 16
    for kind, words in WORDS.items():
        if kind == 'behind' and not any(e['kind'] == kind for e in edges):
            continue
        cv2.rectangle(key, (int(x), int(14 * size)), (int(x + 18 * size), int(30 * size)), COLOURS[kind], -1)
        cv2.putText(key, words, (int(x + 26 * size), int(29 * size)), cv2.FONT_HERSHEY_SIMPLEX, .6 * size,
                    (235, 235, 235), max(1, int(size)), cv2.LINE_AA)
        x += (56 + len(words) * 11) * size
    return np.vstack([key, sheet])


def brightened(picture: np.ndarray, level: int) -> np.ndarray:
    """a tracing copy of a dark creature: ink up to about `level` stays black, dark fills are lifted clear of it"""
    if not isinstance(level, int) or not LINE_LEVELS[0] <= level <= LINE_LEVELS[1]:
        raise depth.DepthError(f'"brighten" is the brightest value of the drawn lines, {LINE_LEVELS[0]} to '
                               f'{LINE_LEVELS[1]}, not {level!r}')
    curve = np.interp(np.arange(256), [0, level * .55, level, 55, DARK, 255], [0, 0, 80, 150, 165, 255])
    dark = picture.max(axis=2) < DARK
    made = picture.copy()
    made[dark] = curve.astype(np.uint8)[picture[dark]]
    return made


def hand_edges(job: dict, view: str, box: list, shape: tuple) -> list:
    """the job's hand-typed lines of this view, in the same form as the traced ones"""
    edges = []
    for kind, lines in job.get('hand_lines', {}).get(view, {}).items():
        if kind not in HAND_KINDS:
            raise depth.DepthError(f'unknown hand line kind "{kind}": use {", ".join(HAND_KINDS)}')
        for line in lines:
            canvas = np.zeros(shape, np.uint8)
            if len(line) > 1:
                cv2.polylines(canvas, [enlarged(line, box)], False, 1)
            ys, xs = np.nonzero(canvas)
            if not len(xs):
                raise depth.DepthError(f'a "{kind}" hand line in the {view} view needs two points inside its box')
            edges.append({'kind': HAND_KINDS[kind], 'facets': [0, 0], 'turn': 0.0, 'pixels': len(xs),
                          'points': np.column_stack([xs, ys]).tolist(), 'by': 'hand'})
    return edges


def grid(job_path: Path, view, out, box: list, zoom: int) -> int:
    """a box of the sheet enlarged with ticks numbered in sheet pixels"""
    job = read_job(job_path, True)
    view = view or job['front']
    box = box or job.get('boxes', {}).get(view)
    if not box or len(box) != 4:
        raise depth.DepthError('--grid takes left top right bottom, or the view needs a box in "boxes"')
    source = studio.read_picture(job['folder'] / job['front_picture'])
    if source is None:
        raise depth.DepthError(f'cannot open {job["front_picture"]}')
    if zoom <= 0:
        raise depth.DepthError(f'--zoom must be 1 or more, not {zoom}')
    left, top, right, bottom = sheet_box(box, source, view)
    made = cv2.resize(source[top:bottom, left:right, :3], None, fx=zoom, fy=zoom, interpolation=cv2.INTER_LANCZOS4)
    for axis, (low, high) in enumerate(((left, right), (top, bottom))):
        for value in range((low // GRID_STEP + 1) * GRID_STEP, high, GRID_STEP):
            spot = (value - low) * zoom
            start, end, words = (((spot, 0), (spot, 8), (spot - 10, 22)) if axis == 0
                                 else ((0, spot), (8, spot), (12, spot + 4)))
            cv2.line(made, start, end, (0, 0, 220), 2)
            cv2.putText(made, str(value), words, cv2.FONT_HERSHEY_SIMPLEX, .4, (0, 0, 220), 1, cv2.LINE_AA)
    out = (out or job['folder'] / 'lines').resolve()
    out.mkdir(parents=True, exist_ok=True)
    studio.write_picture(out / f'{view}_grid.png', made)
    print(f'look at: {out / f"{view}_grid.png"}')
    return 0


def run(job_path: Path, view, out, estimate, inked: bool = False) -> int:
    job = read_job(job_path, inked)
    view = view or job['front']
    if inked:
        picture, box = inked_picture(job, view)
        mask = fill_painted_holes(picture, trace_set.by_backdrop(picture) > 0)
        level = job.get('brighten')
        level = level.get(view) if isinstance(level, dict) else level
        gold = bool(job.get('gold_edges'))
        traced_from = picture if level is None and not gold else inked_picture(job, view, level, gold)[0]
        line = drawn_lines(traced_from)
        labels, piece_of, far = inked_facets(traced_from, mask, behind_mask(job, view, box, mask.shape), line)
    else:
        traced = depth.load_pieces(job)
        if view not in traced['sizes']:
            raise depth.DepthError(f'no traced pieces for the {view} view')
        picture = view_picture(job, traced, view)
        (labels, piece_of), far, line = facet_map(picture, traced, view), set(), None
    _, planes = facet_planes(labels, estimate(picture))
    edges = sort_borders(borders(labels, planes), piece_of, min(labels.shape))
    if inked:
        edges = mark_behind(mark_drawn(edges, line), far) + hand_edges(job, view, box, mask.shape)
    out = (out or job['folder'] / 'lines').resolve()
    out.mkdir(parents=True, exist_ok=True)
    studio.write_picture(out / f'{view}_lines.png', drawing(picture, edges))
    if inked and job.get('parts', {}).get(view):
        sheet, share = parts_drawing(picture, mask, named_parts(job, view, box))
        studio.write_picture(out / f'{view}_parts.png', sheet)
        print(f'{view}: parts cover {share:.0f}% of the creature; red is not traced yet')
    (out / f'{view}_lines.json').write_text(json.dumps({'edges': edges}), encoding='utf-8')
    counts = {k: sum(e['kind'] == k for e in edges) for k in COLOURS}
    print(f'{view}: ' + ', '.join(f'{n} {k}' for k, n in counts.items()))
    print(f'look at: {out / f"{view}_lines.png"}')
    return 0


def main(argv: list, estimate=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('job', type=Path)
    parser.add_argument('--view')
    parser.add_argument('--inked', action='store_true', help="follow the picture's own drawn lines")
    parser.add_argument('--out', type=Path)
    parser.add_argument('--model', type=Path, default=Path(os.environ.get('REI_DEPTH_MODEL') or facet_depth.MODEL))
    parser.add_argument('--grid', type=int, nargs='*', metavar='EDGE', help='enlarged crop with sheet-pixel ticks')
    parser.add_argument('--zoom', type=int, default=UPSCALE)
    arguments = parser.parse_args(argv)
    try:
        if arguments.grid is not None:
            return grid(arguments.job, arguments.view, arguments.out, arguments.grid, arguments.zoom)
        estimate = estimate or facet_depth.model_estimator(arguments.model, facet_depth.DETAIL)
        return run(arguments.job, arguments.view, arguments.out, estimate, arguments.inked)
    except (facet_depth.FacetError, depth.DepthError) as error:
        print('FAIL:', error)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
