"""Step 1 (trace) of a creature from a reference sheet, in one command that checks itself.

  python step1.py <creature folder>            trace every view, check everything, exit 0 only when all pass
  python step1.py <creature folder> --boxes    only find and print the view boxes (seconds), then stop

Reads <folder>/step1.json (see STEP1.md for the layout and a filled example). Per view, side by side:
the hand outlines (body masses, drawn smooth) are traced from the picture's own flat faces; fur areas are
left to "fill", so every lock becomes its own face; then one short mark is set inside each fur face and the
view is traced again from the same faces (found once). Loose or crossing outlines are auto-fixed. Optional
TEED edges and line map run alongside. Then fast_trace.py gate checks every view again.

Writes <out>/<view>/: pieces.json, overlay_<view>.png, job.json (re-runnable with part_trace.py trace),
trace_check.json, log_*.txt; and <out>/step1_report.json. Prints one line per view and every CHECK line.
Exit 0: every check passed. Exit 1: a CHECK failed (listed). Exit 2: the call or step1.json is wrong.
"""
import os

# one maths thread before numpy loads: OpenBLAS sets aside a buffer per CPU thread (12 here), and with little
# memory free it failed to start at all (2026-12-01). The workers get the same through ENV below.
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
os.environ.setdefault('OMP_NUM_THREADS', '1')

import importlib.util  # noqa: E402
import json  # noqa: E402
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

KIT = Path(__file__).resolve().parent
FAST = KIT.parent / 'fast-tracer' / 'fast_trace.py'
sys.path.insert(0, str(KIT))
import facet_trace  # noqa: E402
import part_trace  # noqa: E402

EXAMPLE = {
    "picture": "ref/sheet.png",
    "layout": [None, "front", "side", "back", "side_r", "head"],
    "parts": "trace_src/{view}_parts.py",
    "fur": ["crown fur", "mane L", "tail fur"],
    "rename": {"tail": "tail fur"},
    "smooth": [],
    "out": "trace_locks",
}
PARTS_HELP = ('a .py file with OX, OY, Z = <sheet x>, <sheet y>, <zoom> and P = {"name": [(x, y), ...]} '
              '(optional BEHIND = {...}), points in zoomed pixels: sheet x = OX + x / Z; or a .json file '
              '{"origin": [OX, OY], "zoom": Z, "parts": {"name": [[x, y], ...]}, "behind": {}}')
LONG_SIDE = part_trace.LONG_SIDE
MARK_HALF = 2.0            # half length of a lock's mark (crop pixels): short, so it stays inside the lock
PAD = 4                    # sheet pixels added above and beside a figure so fur tips are never clipped
RULE = .9                  # a sheet row/column this full of non-backdrop is a frame line, not a figure
FRAME_SPREAD = 12          # ...when its pixels are this even (largest channel standard deviation)
SHADOW_GREY = 10           # floor shadow: grey (channel spread at most this)...
SHADOW_DEPTH = (6, 100)    # ...darker than the backdrop by this much...
SHADOW_ZONE = .75          # ...in the lowest quarter of the sheet
FLOOR_RUN, FLOOR_THICK, FLOOR_SHARE = 40, 4, .3   # floor line: grey run this long, this thin, under this share of a box
FLOOR_GREY = 18           # ...grey within this (a blurred line picks up a tint)
FLOOR_GAP = .05           # ...with backdrop just above it along this share (gaps between feet)
GAP_NOISE = 2              # a sheet column/row with this few figure pixels is still a gap
STEP_LIMIT = 600
ENV = {**{k: v for k, v in os.environ.items() if k in ('PATH', 'SYSTEMROOT', 'TEMP', 'TMP', 'USERPROFILE',
                                                       'LOCALAPPDATA', 'APPDATA', 'HOMEDRIVE', 'HOMEPATH')},
       'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1', 'PYTHONDONTWRITEBYTECODE': '1',
       'PYTHONIOENCODING': 'utf-8'}


class CallError(SystemExit):
    """a wrong call or job file: says what was expected, with an example, and exits 2"""

    def __init__(self, what: str, expected: str = '', example: str = ''):
        text = f'STEP1 ERROR: {what}'
        if expected:
            text += f'\n  expected: {expected}'
        if example:
            text += f'\n  example:  {example}'
        print(text, file=sys.stderr)
        super().__init__(2)


# ---------------------------------------------------------------- job file

def load_job(folder: Path) -> dict:
    if not folder.is_dir():
        raise CallError(f'no folder {folder}', 'python step1.py <creature folder>',
                        'python step1.py C:/jobs/Sabretooth')
    path = folder / 'step1.json'
    if not path.is_file():
        raise CallError(f'no step1.json in {folder}', 'a step1.json in the creature folder',
                        json.dumps(EXAMPLE))
    try:
        job = json.loads(path.read_text(encoding='utf-8-sig'))
    except json.JSONDecodeError as error:
        raise CallError(f'step1.json is not valid JSON ({error})', 'JSON like the example',
                        json.dumps(EXAMPLE)) from None
    rules = {'picture': str, 'layout': list, 'parts': str}
    for key, kind in rules.items():
        if not isinstance(job.get(key), kind):
            raise CallError(f'step1.json needs "{key}" ({kind.__name__})', f'"{key}": {json.dumps(EXAMPLE[key])}',
                            json.dumps(EXAMPLE))
    for key, kind in {'fur': list, 'rename': dict, 'smooth': list, 'boxes': dict, 'out': str}.items():
        if key in job and not isinstance(job[key], kind):
            raise CallError(f'"{key}" in step1.json must be a {kind.__name__}', f'"{key}": '
                            + json.dumps(EXAMPLE.get(key, {"side": [287, 5, 590, 200]})))
    names = [v for v in job['layout'] if v is not None]
    if not names or len(set(names)) != len(names) or not all(isinstance(v, str) for v in names):
        raise CallError('"layout" must name every figure on the sheet, left to right, once each; null for a '
                        'figure that is not a view (a title card)', '"layout": [null, "front", "side", ...]')
    if '{view}' not in job['parts']:
        raise CallError(f'"parts" must contain {{view}}: "{job["parts"]}"', '"parts": "trace_src/{view}_parts.py"')
    job.setdefault('fur', [])
    job.setdefault('rename', {})
    job.setdefault('smooth', [])
    job.setdefault('boxes', {})
    job.setdefault('out', 'trace_locks')
    job['folder'] = folder.resolve()
    return job


def read_parts(path: Path, view: str) -> tuple:
    """(origin x, origin y, zoom, {name: points}) of one view's hand outlines"""
    if not path.is_file():
        raise CallError(f'{view}: no hand outlines at {path}', PARTS_HELP)
    if path.suffix == '.json':
        data = json.loads(path.read_text(encoding='utf-8-sig'))
        try:
            (ox, oy), zoom = data['origin'], data['zoom']
            parts = dict(data['parts']) | dict(data.get('behind', {}))
        except (KeyError, TypeError, ValueError):
            raise CallError(f'{view}: {path.name} lacks origin, zoom or parts', PARTS_HELP) from None
    else:
        spec = importlib.util.spec_from_file_location(f'step1_{view}_parts', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if not all(hasattr(module, k) for k in ('OX', 'OY', 'Z', 'P')):
            raise CallError(f'{view}: {path.name} lacks OX, OY, Z or P', PARTS_HELP,
                            "OX, OY, Z = 287, 9, 5\nP = {'head': [(10, 290), (50, 210), (110, 170)]}")
        ox, oy, zoom = module.OX, module.OY, module.Z
        parts = dict(module.P) | dict(getattr(module, 'BEHIND', {}))
    for name, points in parts.items():
        if len(points) < 3:
            raise CallError(f'{view}: hand outline "{name}" has {len(points)} points', 'at least 3 (x, y) points')
    return ox, oy, zoom, parts


# ---------------------------------------------------------------- view boxes

def _runs(filled: np.ndarray) -> list:
    """(start, end) of every run of True"""
    edges = np.flatnonzero(np.diff(np.r_[0, filled.astype(np.int8), 0]))
    return list(zip(edges[::2].tolist(), edges[1::2].tolist()))


EDGE_BAND = 6              # sheet pixels round the edge the backdrop colour is read from


def sheet_backdrop(sheet: np.ndarray) -> np.ndarray:
    """the sheet's backdrop colour: the median of a band EDGE_BAND wide round the edge, so a one-pixel border
    line (Jungle Spirit: white top row, grey 161 bottom row and right column) cannot outvote it"""
    band = EDGE_BAND
    pixels = np.concatenate([sheet[:band].reshape(-1, 3), sheet[-band:].reshape(-1, 3),
                             sheet[:, :band].reshape(-1, 3), sheet[:, -band:].reshape(-1, 3)])
    return np.median(pixels.astype(np.float32), axis=0)


def figure_masks(sheet: np.ndarray) -> tuple:
    """(figure pixels, frame pixels, shadow pixels) of the sheet. Figure: away from the backdrop colour, not a
    frame line, not floor shadow. Frame: rows/columns almost all non-backdrop and even in colour (a sheet
    rule). Shadow: grey, a little darker than the backdrop, low on the sheet."""
    backdrop = sheet_backdrop(sheet)
    away = np.linalg.norm(sheet.astype(np.float32) - backdrop, axis=2) >= facet_trace.BACKDROP_STEP
    frame = np.zeros(away.shape, bool)
    for axis in (0, 1):
        full = away.mean(axis=1 - axis) >= RULE
        even = sheet.std(axis=1 - axis).max(axis=1) <= FRAME_SPREAD
        if axis == 0:
            frame[full & even, :] = True
        else:
            frame[:, full & even] = True
    grey = sheet.max(axis=2).astype(int) - sheet.min(axis=2) <= SHADOW_GREY
    depth = float(backdrop.mean()) - sheet.mean(axis=2)
    shadow = grey & (depth >= SHADOW_DEPTH[0]) & (depth <= SHADOW_DEPTH[1])
    # a drawn floor line under the feet (Jungle Spirit: 2-3 rows of near-black grey): a long, thin, grey run
    lines = cv2.morphologyEx(np.uint8(grey & (depth > SHADOW_DEPTH[1])), cv2.MORPH_OPEN, np.ones((1, FLOOR_RUN), np.uint8))
    thick = cv2.morphologyEx(lines, cv2.MORPH_OPEN, np.ones((FLOOR_THICK + 1, 1), np.uint8))
    floor = (lines > 0) & (thick == 0)
    floor[:int(sheet.shape[0] * SHADOW_ZONE)] = False
    shadow |= floor
    shadow[:int(sheet.shape[0] * SHADOW_ZONE)] = False
    return away & ~frame & ~shadow, frame, shadow


def floor_top(sheet: np.ndarray, left: int, right: int) -> int:
    """the first row of a drawn floor line under these columns (it runs across at least FLOOR_SHARE of them),
    or None: a box stops above it, so the line is not traced into the paws"""
    grey = sheet.max(axis=2).astype(int) - sheet.min(axis=2) <= FLOOR_GREY
    depth = float(sheet_backdrop(sheet).mean()) - sheet.mean(axis=2)
    lines = cv2.morphologyEx(np.uint8(grey & (depth > SHADOW_DEPTH[1])), cv2.MORPH_OPEN, np.ones((1, FLOOR_RUN), np.uint8))
    thick = cv2.morphologyEx(lines, cv2.MORPH_OPEN, np.ones((FLOOR_THICK + 1, 1), np.uint8))
    floor = (lines > 0) & (thick == 0)
    floor[:int(sheet.shape[0] * SHADOW_ZONE)] = False
    # a floor line shows backdrop just above it in the gaps between the feet; a paw's dark bottom edge does not
    backdrop = np.linalg.norm(sheet.astype(np.float32) - sheet_backdrop(sheet), axis=2) < facet_trace.BACKDROP_STEP
    above = np.zeros(floor.shape, bool)
    above[2:] = backdrop[:-2]
    span = floor[:, left:right]
    rows = np.flatnonzero((span.mean(axis=1) >= FLOOR_SHARE) & ((span & above[:, left:right]).mean(axis=1) >= FLOOR_GAP))
    return int(rows[0]) if len(rows) else None


def _even(pixels: np.ndarray, mask: np.ndarray) -> bool:
    return mask.mean() >= RULE and pixels.std(axis=0).max() <= FRAME_SPREAD


def _framed(pixels: np.ndarray, colour) -> bool:
    """an edge row that is still partly the frame line's colour (a panel border fading into the art)"""
    return colour is not None and (np.linalg.norm(pixels.astype(np.float32) - colour, axis=1) < 40).mean() >= .2


def _trim_frame(sheet: np.ndarray, figure: np.ndarray, box: list, colour=None) -> tuple:
    """box with even, full edge rows/columns (a panel's own border) cut off, and those cut rows; colour (the
    sheet's frame-line colour, if it has one) also cuts top and bottom rows partly in that colour"""
    left, top, right, bottom = box
    cut = []
    while bottom - top > 2 and (_even(sheet[top, left:right], figure[top, left:right])
                                or _framed(sheet[top, left:right], colour)):
        cut.append(top)
        top += 1
    while bottom - top > 2 and (_even(sheet[bottom - 1, left:right], figure[bottom - 1, left:right])
                                or _framed(sheet[bottom - 1, left:right], colour)):
        bottom -= 1
        cut.append(bottom)
    while right - left > 2 and _even(sheet[top:bottom, left], figure[top:bottom, left]):
        left += 1
    while right - left > 2 and _even(sheet[top:bottom, right - 1], figure[top:bottom, right - 1]):
        right -= 1
    return [left, top, right, bottom], cut


def _main_rows(counts: np.ndarray) -> tuple:
    """(top, bottom) of the run of rows holding most of the figure; runs one empty row apart are one run,
    so specks above a frame line (or across a gap) are left out"""
    runs = []
    for start, end in _runs(counts > GAP_NOISE):
        if runs and start - runs[-1][1] <= 1:
            runs[-1] = (runs[-1][0], end)
        else:
            runs.append((start, end))
    return max(runs, key=lambda run: counts[run[0]:run[1]].sum())


SPLIT = 5                  # thinning (pixels) that parts two figures joined by a thin touch (a logo and a vine)
SPLIT_PART = .01           # a thinned shape this share of its run counts on its own; smaller bits join one


def _split_run(figure: np.ndarray, left: int, right: int) -> list:
    """the figures inside one run of columns that touch each other (Jungle Spirit: the title card touches the
    front view's vines): thin the run, take its connected shapes, join shapes stacked above one another (antlers
    over a head) and give every pixel to the nearest shape. Returns one full-size mask per figure, left to right."""
    sub = np.uint8(figure[:, left:right])
    thin = cv2.erode(sub, np.ones((SPLIT, SPLIT), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(thin, connectivity=8)
    if count < 3:
        return [figure & _columns(figure.shape, left, right)]
    big = [i for i in range(1, count) if stats[i, 4] >= SPLIT_PART * thin.sum()]
    if not big:
        return [figure & _columns(figure.shape, left, right)]
    span = {i: (stats[i, 0], stats[i, 0] + stats[i, 2]) for i in range(1, count)}

    def overlap(a, b):
        return max(0, min(span[a][1], span[b][1]) - max(span[a][0], span[b][0]))

    group = {i: i for i in big}
    for a in big:                                 # big shapes over half on top of each other are one figure
        for b in big:
            narrow = min(span[a][1] - span[a][0], span[b][1] - span[b][0])
            if a < b and overlap(a, b) >= .5 * narrow:
                old, new = group[b], group[a]
                group = {k: (new if v == old else v) for k, v in group.items()}
    for small in range(1, count):                 # small bits join the big shape they overlap most (or nearest)
        if small not in group:
            centre = sum(span[small]) / 2
            group[small] = group[max(big, key=lambda b: (overlap(small, b), -abs(sum(span[b]) / 2 - centre)))]
    # every figure pixel goes to the nearest thinned pixel's figure
    _, nearest = cv2.distanceTransformWithLabels(np.uint8(thin == 0), cv2.DIST_L2, 3,
                                                 labelType=cv2.DIST_LABEL_PIXEL)
    seeds = np.array([group[c] for c in labels[thin > 0]])
    owner = np.where(sub > 0, seeds[nearest - 1], 0)
    figures = []
    for g in sorted(set(group.values()), key=lambda g: span[g][0]):
        mask = np.zeros(figure.shape, bool)
        mask[:, left:right] = owner == g
        figures.append(mask)
    return figures


def _columns(shape: tuple, left: int, right: int) -> np.ndarray:
    keep = np.zeros(shape, bool)
    keep[:, left:right] = True
    return keep


def find_figures(sheet: np.ndarray, want: int = None) -> tuple:
    """(boxes, figure masks), one per figure, left to right. Figures are parted by empty columns; when that
    finds fewer than `want`, touching figures are parted by shape too (_split_run)."""
    figure, frame, _ = figure_masks(sheet)
    # a column with a stray pixel or two still parts two figures; runs narrower than 3 are specks
    columns = [run for run in _runs(figure.sum(axis=0) > GAP_NOISE) if run[1] - run[0] >= 3]
    masks = [figure & _columns(figure.shape, left, right) for left, right in columns]
    if want and len(columns) < want:
        masks = [mask for left, right in columns for mask in _split_run(figure, left, right)]
    return _boxes_of(sheet, figure, frame, masks), masks


def find_boxes(sheet: np.ndarray, want: int = None) -> list:
    """one [left, top, right, bottom] per figure, left to right: tight on the figure, then widened by PAD above
    and beside (never into a frame line or past half the gap to the next figure); never widened below, so a
    floor-shadow band is never added under the feet"""
    return find_figures(sheet, want)[0]


def _boxes_of(sheet: np.ndarray, figure: np.ndarray, frame: np.ndarray, masks: list) -> list:
    height, width = figure.shape
    colour = np.median(sheet[frame], axis=0).astype(np.float32) if frame.any() else None
    boxes = []
    for mask in masks:
        used = np.flatnonzero(mask.sum(axis=0) > 0)
        left, right = int(used[0]), int(used[-1]) + 1
        top, bottom = _main_rows(mask[:, left:right].sum(axis=1))
        line = floor_top(sheet, left, right)
        if line is not None and top < line < bottom:
            bottom = line
        boxes.append(_trim_frame(sheet, figure, [left, top, right, bottom], colour))
    padded = []
    for index, (box, cut) in enumerate(boxes):
        left, top, right, bottom = box
        gap_left = left - (boxes[index - 1][0][2] if index else 0)
        gap_right = (boxes[index + 1][0][0] if index + 1 < len(boxes) else width) - right
        pad_left = min(PAD, gap_left if not index else (gap_left - 1) // 2)
        pad_right = min(PAD, gap_right if index + 1 == len(boxes) else (gap_right - 1) // 2)
        pad_top = 0
        while pad_top < PAD and top - pad_top - 1 >= 0 and not frame[top - pad_top - 1, left:right].any() \
                and top - pad_top - 1 not in cut:
            pad_top += 1
        box = [max(0, left - max(pad_left, 0)), top - pad_top, min(width, right + max(pad_right, 0)), bottom]
        padded.append(_off_frame(frame, box))
    return padded


def _off_frame(frame: np.ndarray, box: list) -> list:
    """box with frame lines on its edges trimmed off: padding must never take in the sheet's own border line
    (Jungle Spirit: a grey line down the last column was traced as body)"""
    left, top, right, bottom = box
    while right - left > 2 and frame[top:bottom, left].mean() > .5:
        left += 1
    while right - left > 2 and frame[top:bottom, right - 1].mean() > .5:
        right -= 1
    while bottom - top > 2 and frame[top, left:right].mean() > .5:
        top += 1
    while bottom - top > 2 and frame[bottom - 1, left:right].mean() > .5:
        bottom -= 1
    return [left, top, right, bottom]


def clip_box(box, size: tuple, view: str, notes: list) -> list:
    """a box inside the sheet (a box one pixel past the edge crashed the head view, Sabretooth)"""
    width, height = size
    if not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) for v in box)):
        raise CallError(f'{view}: box {box!r} is not [left, top, right, bottom]',
                        'four whole sheet pixels, left < right, top < bottom', '"boxes": {"side": [286, 5, 590, 200]}')
    left, top, right, bottom = (int(round(v)) for v in box)
    clipped = [max(0, left), max(0, top), min(width, right), min(height, bottom)]
    if clipped != [left, top, right, bottom]:
        notes.append(f'{view}: box {box} reached past the {width}x{height} sheet; clipped to {clipped}')
    if clipped[2] - clipped[0] < 8 or clipped[3] - clipped[1] < 8:
        raise CallError(f'{view}: box {box} is (almost) empty inside the {width}x{height} sheet',
                        'a box around the figure in sheet pixels', '"boxes": {"side": [286, 5, 590, 200]}')
    return clipped


def view_boxes(job: dict, sheet: np.ndarray, others: dict = None) -> tuple:
    """{view: box} from the backdrop (job "boxes" override), and notes. others (optional dict) receives, per
    view whose box takes in pixels of another figure (a title card touching it), those pixels' mask."""
    notes = []
    layout = job['layout']
    found, masks = find_figures(sheet, len(layout))
    if len(found) != len(layout) and not all(v in job['boxes'] for v in layout if v):
        spans = ', '.join(f'{b[0]}-{b[2]}' for b in found)
        raise CallError(f'found {len(found)} figures on the sheet (x {spans}) but "layout" lists {len(layout)}',
                        'one layout entry per figure, left to right; null for a title card or logo',
                        '"layout": ' + json.dumps([None] + [f'view{i}' for i in range(1, len(found))]))
    size = (sheet.shape[1], sheet.shape[0])
    boxes = {}
    for index, view in enumerate(layout):
        if view is None:
            continue
        boxes[view] = clip_box(job['boxes'].get(view, found[index] if index < len(found) else None), size, view, notes)
    for view in job['boxes']:
        if view not in boxes:
            raise CallError(f'"boxes" names "{view}", which is not in "layout"', f'one of {list(boxes)}')
    if others is not None and len(masks) == len(layout):
        for index, view in enumerate(layout):
            if view is None:
                continue
            left, top, right, bottom = boxes[view]
            foreign = np.zeros(masks[0].shape, bool)
            for other, mask in enumerate(masks):
                if other != index:
                    foreign[top:bottom, left:right] |= mask[top:bottom, left:right]
            if foreign.any():
                others[view] = foreign
                notes.append(f'{view}: {int(foreign.sum())} pixels of a neighbouring figure inside the box are '
                             'painted backdrop colour before tracing')
    return boxes, notes


def box_problems(view: str, sheet: np.ndarray, box: list) -> list:
    """a crop edge that cuts through the figure (top or sides, not at the sheet edge), or a frame line on the
    crop's top or bottom row"""
    figure, frame, _ = figure_masks(sheet)
    left, top, right, bottom = box
    height, width = figure.shape
    problems = []
    colour = np.median(sheet[frame], axis=0).astype(np.float32) if frame.any() else None

    def crossing(inside, outside, outside_pixels):
        # more than a stray pixel or two of figure on both sides of the edge, and the outside line is not the
        # sheet's frame (art running under a panel border is not clipped fur)
        return int((inside & outside).sum()) > GAP_NOISE and not _framed(outside_pixels, colour)

    cuts = {'top': top > 0 and crossing(figure[top, left:right], figure[top - 1, left:right],
                                        sheet[top - 1, left:right]),
            'left': left > 0 and crossing(figure[top:bottom, left], figure[top:bottom, left - 1],
                                          sheet[top:bottom, left - 1]),
            'right': right < width and crossing(figure[top:bottom, right - 1], figure[top:bottom, right],
                                                sheet[top:bottom, right])}
    for side, cut in cuts.items():
        if cut:
            problems.append(f'{view}: the box cuts through the figure at its {side} edge; fur tips would be '
                            'clipped into a loose outline (widen the box there)')
    lines = [top + i for i, share in enumerate(frame[top:bottom, left:right].mean(axis=1)) if share > .5]
    if lines:
        problems.append(f'{view}: the box takes in a frame line of the sheet (rows {lines[0]}-{lines[-1]}); it '
                        'would be traced as body')
    return problems


# ---------------------------------------------------------------- one view

def hand_parts(job: dict, view: str, box: list) -> dict:
    """hand outlines in enlarged-crop pixels, renamed"""
    ox, oy, zoom, parts = read_parts(job['folder'] / job['parts'].format(view=view), view)
    left, top, right, bottom = box
    scale = max(1.0, LONG_SIDE / max(right - left, bottom - top))
    return {job['rename'].get(name, name): [[round((ox + x / zoom - left) * scale, 1),
                                             round((oy + y / zoom - top) * scale, 1)] for x, y in points]
            for name, points in parts.items()}


def inside_point(points: list) -> tuple:
    """the point deepest inside an outline (pole of inaccessibility on a raster)"""
    pts = np.array(points, np.float32)
    x0, y0 = pts.min(axis=0) - 2
    w, h = (pts.max(axis=0) - (x0, y0) + 4).astype(int)
    if w < 3 or h < 3:
        return None
    mask = np.zeros((h, w), np.uint8)
    cv2.fillPoly(mask, [np.int32(pts - (x0, y0))], 1)
    dist = cv2.distanceTransform(mask, cv2.DIST_L2, 3)
    y, x = np.unravel_index(int(np.argmax(dist)), dist.shape)
    return (float(x + x0), float(y + y0)) if dist[y, x] > 0 else None


def lock_marks(view: str, parts: dict, fur: set, pieces: list) -> list:
    """one short mark inside every first-pass face whose middle lies in a fur area, named "<area> <colour>" """
    areas = {k: np.array(v, np.float32) for k, v in parts.items() if k in fur}
    marks, count = [], {}
    for piece in pieces:
        if piece['view'] != view or piece['type'] in parts:      # hand-marked body masses keep their outline
            continue
        at = inside_point(piece['points'])
        if at is None:
            continue
        area = next((k for k, poly in areas.items() if cv2.pointPolygonTest(poly, at, False) >= 0), None)
        if area is None:
            continue                                            # a face outside every fur area stays fill
        name = f"{area} {piece['type'].split()[0]}"
        count[name] = count.get(name, 0) + 1
        marks.append([name, [[round(at[0] - MARK_HALF, 1), round(at[1], 1)],
                             [round(at[0] + MARK_HALF, 1), round(at[1], 1)]]])
    print(f'{view}: {len(marks)} lock marks in {len(count)} groups')
    return marks


def trace_one(folder: Path, view: str) -> int:
    """worker: both passes of one view from one set of faces; writes pieces.json, overlay, job.json and
    trace_check.json; exit 1 on any problem"""
    job = load_job(folder)
    plan = json.loads((folder / job['out'] / 'step1_plan.json').read_text(encoding='utf-8'))
    box = plan['boxes'][view]
    out = folder / job['out'] / view
    out.mkdir(parents=True, exist_ok=True)
    parts = hand_parts(job, view, box)
    fur = set(job['fur'])
    body = {k: v for k, v in parts.items() if k not in fur}
    source = plan.get('pictures', {}).get(view, job['picture'])     # the sheet, or a copy with a neighbour painted out
    picture_path = Path(os.path.relpath(folder / source, out)).as_posix()
    extra = [s for s in job['smooth'] if s not in facet_trace.SMOOTH]
    trace_job = {'picture': picture_path, 'snap': True, 'fill': True, 'skip': {},
                 'smooth': list(facet_trace.SMOOTH) + sorted(set(extra) | set(body)),
                 'views': {view: {'box': box, 'pieces': [[k, v, 'poly'] for k, v in body.items()]}},
                 'folder': out}
    picture = part_trace.enlarged(trace_job, view)
    holes = []
    prepared = (*facet_trace.prepare(picture, holes=holes), holes)
    smooth = tuple(trace_job['smooth'])
    first, _ = facet_trace.trace_view(view, picture, part_trace.strokes(trace_job['views'][view]),
                                      smooth=smooth, prepared=prepared, finish=False)
    trace_job['views'][view]['pieces'] += lock_marks(view, parts, fur, first)
    report = {}
    found, problems = facet_trace.trace_view(view, picture, part_trace.strokes(trace_job['views'][view]),
                                             smooth=smooth, prepared=prepared, report=report)
    problems = box_problems(view, part_trace.read(folder / source), box) + problems
    kinds = sorted({p[0] for p in trace_job['views'][view]['pieces']})
    part_trace.save(out / f'overlay_{view}.png', part_trace.overlay(picture, found, kinds))
    size = [picture.shape[1], picture.shape[0]]
    (out / 'pieces.json').write_text(json.dumps({'sizes': {view: size}, 'pieces': found}, indent=1),
                                     encoding='utf-8')
    saved = {k: v for k, v in trace_job.items() if k != 'folder'}
    (out / 'job.json').write_text(json.dumps(saved, indent=1), encoding='utf-8')
    part_trace.write_check(out, {view: report}, problems)
    for line in problems:
        print('CHECK', line)
    print(f'{view}: {len(found)} pieces, coverage {report.get("coverage", 0):.1%}, '
          f'{len(report.get("fixed", []))} auto-fixed, {len(problems)} problems')
    return 1 if problems else 0


GRID_ZOOM, GRID_STEP = 5, 50     # gridded close-ups: zoom, and a line every this many zoomed pixels


def grids(folder: Path, job: dict, sheet: np.ndarray, boxes: dict, others: dict) -> int:
    """one gridded close-up per view to read hand-outline points from; prints each view's OX, OY, Z line"""
    out = folder / job['out']
    out.mkdir(parents=True, exist_ok=True)
    for view, (left, top, right, bottom) in boxes.items():
        crop = sheet.copy()
        if view in others:
            crop[others[view]] = np.uint8(sheet_backdrop(sheet))
        crop = cv2.resize(crop[top:bottom, left:right], None, fx=GRID_ZOOM, fy=GRID_ZOOM,
                          interpolation=cv2.INTER_NEAREST)
        height, width = crop.shape[:2]
        for x in range(0, width, GRID_STEP):
            cv2.line(crop, (x, 0), (x, height), (255, 0, 255) if x % 100 == 0 else (150, 150, 150), 1)
            if x % 100 == 0:
                cv2.putText(crop, str(x), (x + 2, 12), cv2.FONT_HERSHEY_PLAIN, .9, (255, 0, 255), 1)
        for y in range(0, height, GRID_STEP):
            cv2.line(crop, (0, y), (width, y), (255, 0, 255) if y % 100 == 0 else (150, 150, 150), 1)
            if y % 100 == 0:
                cv2.putText(crop, str(y), (2, y - 2), cv2.FONT_HERSHEY_PLAIN, .9, (255, 0, 255), 1)
        part_trace.save(out / f'grid_{view}.png', crop)
        print(f'{view}: {out / f"grid_{view}.png"}  ->  OX, OY, Z = {left}, {top}, {GRID_ZOOM}')
    return 0


# ---------------------------------------------------------------- whole run

def run(cmd: list, log: Path) -> int:
    with open(log, 'w', encoding='utf-8') as out:
        try:
            return subprocess.run([str(c) for c in cmd], stdout=out, stderr=subprocess.STDOUT, env=ENV,
                                  timeout=STEP_LIMIT).returncode
        except subprocess.TimeoutExpired:
            out.write(f'\nSTOPPED after {STEP_LIMIT}s\n')
            return 124


def job_problems(job: dict, boxes: dict) -> list:
    """names in step1.json that match nothing (typos, renamed types)"""
    problems, seen = [], set()
    for view in boxes:
        seen |= set(read_parts(job['folder'] / job['parts'].format(view=view), view)[3])
    renamed = {job['rename'].get(n, n) for n in seen}
    for name in job['fur']:
        if name not in renamed:
            problems.append(f'fur area "{name}" is in no view\'s hand outlines (after rename): a typo or old name?')
    for old in job['rename']:
        if old not in seen:
            problems.append(f'rename "{old}" matches no hand outline')
    for name in job['smooth']:
        if name in job['fur'] or job['rename'].get(name, name) in job['fur']:
            problems.append(f'"{name}" is listed both smooth and fur')
    return problems


COST_MB = {'trace': 280, 'edges': 650, 'line map': 450}   # measured peaks (2026-12-01) plus headroom


def free_mb() -> float:
    """free physical memory in MB (Windows; 4000 elsewhere)"""
    try:
        import ctypes

        class Status(ctypes.Structure):
            _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong), ('total', ctypes.c_ulonglong),
                        ('free', ctypes.c_ulonglong), ('page_total', ctypes.c_ulonglong),
                        ('page_free', ctypes.c_ulonglong), ('virtual_total', ctypes.c_ulonglong),
                        ('virtual_free', ctypes.c_ulonglong), ('extended', ctypes.c_ulonglong)]
        status = Status()
        status.length = ctypes.sizeof(Status)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return status.free / 2 ** 20
    except (AttributeError, OSError):
        return 4000.0


HEAVY = 2                  # model jobs (TEED edges, Depth Anything line maps) running at once, at most
RESERVE_MB = 400           # free memory always left for the owner's other programs
OUT_OF_MEMORY = ('bad allocation', 'MemoryError', 'Unable to allocate', 'bad_alloc', 'out of memory',
                 'Failed to allocate')


def ran_out_of_memory(log: Path) -> bool:
    try:
        text = log.read_text(encoding='utf-8', errors='replace')
    except OSError:
        return False
    return any(marker in text for marker in OUT_OF_MEMORY)


class Budget:
    """Starts a job only when it fits: its estimated memory beside the running jobs, the memory the machine
    really has free right now (other programs change it during a run), and at most HEAVY model jobs at once.
    One job always runs. A job that dies out of memory runs once more, alone. (Sabretooth 2026-12-01: 15 jobs
    at once ran out of memory with 2.5 GB free; later a line map's GrabCut died the same way mid-run.)"""

    def __init__(self, limit_mb: float):
        self.limit, self.used, self.heavy, self.lock = limit_mb, 0.0, 0, threading.Condition()

    def _fits(self, cost: float, heavy: bool) -> bool:
        if self.used == 0:
            return True
        return (self.used + cost <= self.limit and (not heavy or self.heavy < HEAVY)
                and free_mb() >= cost + RESERVE_MB)

    def _once(self, cost: float, heavy: bool, alone: bool, cmd: list, log: Path) -> tuple:
        """(exit code, time it started running)"""
        with self.lock:
            while not (self.used == 0 if alone else self._fits(cost, heavy)):
                self.lock.wait(.5)
            self.used += cost
            self.heavy += heavy
        began = time.time()
        try:
            return run(cmd, log), began
        finally:
            with self.lock:
                self.used -= cost
                self.heavy -= heavy
                self.lock.notify_all()

    def run(self, name: str, cost: float, cmd: list, log: Path, start: float) -> tuple:
        """(exit code, timing record) of a job, retried once alone after running out of memory"""
        heavy = name != 'trace'
        code, began = self._once(cost, heavy, False, cmd, log)
        record = {'job': name, 'retried': False, 'started': round(began - start, 1)}
        if code and ran_out_of_memory(log):          # a crash, not a CHECK: CHECK logs hold no such words
            log.with_name(log.stem + '_out_of_memory.txt').write_bytes(log.read_bytes())
            code, _ = self._once(cost, heavy, True, cmd, log)
            record['retried'] = True
        record.update(exit=code, ended=round(time.time() - start, 1))
        return code, record


MODEL_LOGS = {'edges': 'log_edges.txt', 'lines': 'log_lines.txt'}
MODEL_JOBS = {'edges': 'edges', 'lines': 'line map'}


def _model_call(kind: str, folder: Path, job: dict, view: str, box: list, shared: dict) -> int:
    """one view's TEED edges or line map, in this process (the model is loaded once and shared)"""
    if kind == 'edges':
        sys.path.insert(0, str(FAST.parent))
        import argparse
        import fast_trace
        teed = job['teed']
        scale = int(teed.get('scale', 1))
        edges = folder / teed.get('out', 'fast/edges') / view
        edges.mkdir(parents=True, exist_ok=True)
        return fast_trace.cmd_edges(argparse.Namespace(
            image=str(folder / teed['picture']), out=str(edges), crop=tuple(v * scale for v in box),
            threshold=float(teed.get('threshold', .5)), max_side=1024, threads=2, no_gate=False))
    import facet_depth
    import line_map
    if 'estimate' not in shared:
        shared['estimate'] = facet_depth.model_estimator(
            Path(os.environ.get('REI_DEPTH_MODEL') or facet_depth.MODEL), facet_depth.DETAIL)
    return line_map.main([str(folder / job['line_map']), '--inked', '--view', view], shared['estimate'])


def run_models(folder: Path, kind: str, views: list) -> int:
    """worker: one kind of model job for several views in one process. Each view gets its own log and exit
    code (in <out>/models_<kind>.json); a view that runs out of memory is tried once more after freeing it."""
    import contextlib
    import gc
    import traceback
    job = load_job(folder)
    boxes = json.loads((folder / job['out'] / 'step1_plan.json').read_text(encoding='utf-8'))['boxes']
    shared, codes = {}, {}
    for view in views:
        log = folder / job['out'] / view / MODEL_LOGS[kind]
        for attempt in (1, 2):
            with open(log, 'w', encoding='utf-8') as out, contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(out):
                began = time.time()
                try:
                    codes[view] = _model_call(kind, folder, job, view, boxes[view], shared)
                except SystemExit as stop:
                    codes[view] = stop.code if isinstance(stop.code, int) else 1
                except Exception:                    # noqa: BLE001 - logged in full, judged below
                    traceback.print_exc()
                    codes[view] = 3
                print(f'\n{kind} {view}: exit {codes[view]} in {time.time() - began:.1f}s (attempt {attempt})')
            if codes[view] and attempt == 1 and ran_out_of_memory(log):
                log.with_name(log.stem + '_out_of_memory.txt').write_bytes(log.read_bytes())
                shared.clear()
                gc.collect()
                continue
            break
    (folder / job['out'] / f'models_{kind}.json').write_text(json.dumps(codes), encoding='utf-8')
    return 1 if any(codes.values()) else 0


def view_jobs(folder: Path, job: dict, views: list) -> list:
    """(view or None, name, cost, command, log) of every process: one trace per view, and one process per
    model kind for all views (its model loads once)"""
    jobs = []
    for view in views:
        out = folder / job['out'] / view
        out.mkdir(parents=True, exist_ok=True)
        jobs.append((view, 'trace', COST_MB['trace'], [sys.executable, KIT / 'step1.py', folder, '--view', view],
                     out / 'log_trace.txt'))
    for kind, wanted in (('edges', job.get('teed')), ('lines', job.get('line_map'))):
        if wanted:
            jobs.append((None, MODEL_JOBS[kind], COST_MB[MODEL_JOBS[kind]],
                         [sys.executable, KIT / 'step1.py', folder, '--models', kind, *views],
                         folder / job['out'] / f'log_models_{kind}.txt'))
    return jobs


def model_codes(folder: Path, job: dict, kind: str, views: list, process_code: int) -> dict:
    """each view's exit code from a model process (its own code for every view when it wrote none)"""
    path = folder / job['out'] / f'models_{kind}.json'
    found = json.loads(path.read_text(encoding='utf-8')) if path.is_file() else {}
    return {view: found.get(view, process_code or 5) for view in views}


def view_result(folder: Path, job: dict, view: str, codes: dict, seconds: float) -> dict:
    out = folder / job['out'] / view
    code = codes['trace']
    checks = sorted({line.strip() for line in open(out / 'log_trace.txt', encoding='utf-8')
                     if line.startswith(('CHECK', 'STEP1 ERROR', 'Traceback', 'MemoryError'))})
    if code not in (0, 1):
        checks.append(f'CHECK {view}: the trace stopped (exit {code}); see {out / "log_trace.txt"}')
    for name, side_code in codes.items():
        if name != 'trace' and side_code:
            checks.append(f'CHECK {view}: {name} failed (exit {side_code}); see its log in {out}')
    return {'view': view, 'seconds': round(seconds), 'trace_exit': code, 'checks': checks}


def gate(folder: Path, job: dict, view: str) -> tuple:
    cmd = [sys.executable, FAST, 'gate', '--pieces-json', folder / job['out'] / view / 'pieces.json']
    if job.get('teed'):
        cmd += ['--trace-dir', folder / job['teed'].get('out', 'fast/edges') / view]
    log = folder / job['out'] / view / 'log_gate.txt'
    return run(cmd, log), log


def main(argv: list) -> int:
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0 if argv else 2
    folder = Path(argv[0])
    if len(argv) == 3 and argv[1] == '--view':
        return trace_one(folder, argv[2])
    if len(argv) >= 4 and argv[1] == '--models' and argv[2] in MODEL_LOGS:
        return run_models(folder, argv[2], argv[3:])
    if len(argv) > 1 and argv[1:] not in (['--boxes'], ['--grid']):
        raise CallError(f'unknown arguments {argv[1:]}', 'python step1.py <folder> [--boxes | --grid]',
                        'python step1.py Sabretooth_Legendary')
    start = time.time()
    job = load_job(folder)
    sheet = part_trace.read(folder / job['picture'])
    others = {}
    boxes, notes = view_boxes(job, sheet, others)
    for note in notes:
        print('NOTE', note)
    for view, box in boxes.items():
        print(f'{view:8s} box {box}{"  (from step1.json)" if view in job["boxes"] else ""}')
    if argv[1:] == ['--boxes']:
        return 0
    if argv[1:] == ['--grid']:
        return grids(folder, job, sheet, boxes, others)
    early = job_problems(job, boxes)
    (folder / job['out']).mkdir(parents=True, exist_ok=True)
    pictures = {}
    for view, foreign in others.items():                # a neighbour's pixels inside the box: paint them out
        clean = sheet.copy()
        clean[cv2.dilate(np.uint8(foreign), np.ones((3, 3), np.uint8)) > 0] = np.uint8(sheet_backdrop(sheet))
        (folder / job['out'] / view).mkdir(parents=True, exist_ok=True)
        part_trace.save(folder / job['out'] / view / 'sheet_clean.png', clean)
        pictures[view] = f'{job["out"]}/{view}/sheet_clean.png'
    (folder / job['out'] / 'step1_plan.json').write_text(json.dumps({'boxes': boxes, 'pictures': pictures}, indent=1),
                                                       encoding='utf-8')
    budget = Budget(max(1000.0, free_mb() * .7))
    for kind in MODEL_LOGS:
        (folder / job['out'] / f'models_{kind}.json').unlink(missing_ok=True)
    tasks = view_jobs(folder, job, list(boxes))
    # the line maps (one process, about a minute) are the longest chain: start them first, the traces fill in
    tasks.sort(key=lambda task: {'line map': 0, 'trace': 1}.get(task[1], 2))
    codes, ended, timings = {view: {} for view in boxes}, {view: 0.0 for view in boxes}, []

    def go(task):
        view, name, cost, cmd, log = task
        code, record = budget.run(name, cost, cmd, log, start)
        timings.append({'view': view or 'all', **record})
        if view:
            codes[view][name] = code
            ended[view] = max(ended[view], time.time() - start)
            return
        kind = next(k for k, v in MODEL_JOBS.items() if v == name)
        for one, view_code in model_codes(folder, job, kind, list(boxes), code).items():
            codes[one][name] = view_code
            ended[one] = max(ended[one], time.time() - start)

    with ThreadPoolExecutor(len(tasks)) as pool:
        list(pool.map(go, tasks))
    results = [view_result(folder, job, view, codes[view], ended[view]) for view in boxes]
    with ThreadPoolExecutor(len(results)) as pool:              # gates are light: all at once
        gates = dict(zip([r['view'] for r in results], pool.map(lambda r: gate(folder, job, r['view']), results)))
    timings.sort(key=lambda t: t['started'])
    for t in timings:
        print(f'time  {t["job"]:8s} {t["view"]:7s} {t["started"]:5.0f}s to {t["ended"]:4.0f}s'
              + ('  (ran again alone after running out of memory)' if t['retried'] else ''))
    print(f'time  gates done at {time.time() - start:.0f}s')
    failed = bool(early)
    for line in early:
        print('CHECK', line)
    for r in results:
        code, log = gates[r['view']]
        if code:
            r['checks'].append(f'CHECK {r["view"]}: gate failed (exit {code}); see {log}')
        failed |= bool(r['checks']) or r['trace_exit'] != 0 or code != 0
        print(f"{r['view']:8s} {r['seconds']:4d}s  trace exit {r['trace_exit']}  gate exit {code}  "
              f"checks {len(r['checks'])}")
        for check in r['checks']:
            print('   ', check)
    seconds = round(time.time() - start)
    report = {'ok': not failed, 'seconds': seconds, 'boxes': boxes, 'job_checks': early, 'views': results,
              'timings': timings}
    (folder / job['out'] / 'step1_report.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(f'step 1 {"PASSED" if not failed else "FAILED"} in {seconds}s  ({folder / job["out"] / "step1_report.json"})')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
