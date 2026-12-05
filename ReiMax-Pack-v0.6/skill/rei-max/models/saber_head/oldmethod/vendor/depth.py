"""Depth from the other view: how far forward each feature sits, read from the side picture, then checked on
the model (system Python with OpenCV).

  python depth.py <job.json> [model] [--out FOLDER]

Without a model: the reference depths and a gray depth picture, to build from.
With a model (.blend, or .py with build(); facing -Y, Z up): the same depths measured on the model and compared.
Gray: white is near the viewer, dark is far.

job.json (paths are relative to it):
  {"pieces": "pieces.json",                      traced pieces, as part_trace.py saves them
   "front": "front", "side": "side",             view names used in that file
   "side_faces": "left",                         which way the face points in the side picture
   "front_anchor": "nose",                       depth 0
   "back_anchor": "ear",                         depth 1
   "features": {"eye": {"side": ["S-EYE-01"],    its outline(s) in the side view
                        "front": ["F-EYE-01"],   optional: the front pieces that show it
                        "rows": [955, 995],      optional: only these side rows, for an outline that wraps around
                        "parts": ["eye"]}},      model part names without L, R or numbers; "tuft*" = starts with
   "in_front_of": [["brow", "eye"]],             first must be nearer than second
   "align": [[f1, f2], [s1, s2]],                optional: front rows f1, f2 are side rows s1, s2
   "front_picture": "sheet.png",                 optional: the front picture with no drawn grid; adds colour
   "front_box": [l, t, r, b],                    optional: cut the front view from that sheet (part_trace box)
   "colour": 0.08,                               optional: relief read from colours; 0 turns it off
   "tolerance": 0.12}                            allowed difference, in nose-to-ear lengths
A feature's depth is its front edge on every height row, then the middle value of those rows.
heightmap.png is that traced depth for every front piece; with a front picture, lit patches inside a piece come
forward and drawn lines and seams sink. Colour changes only the height map, never the measured feature depths.
Exit code: 0 passed, 1 something differs or is missing, 2 the command was typed wrong.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

import studio

TOLERANCE = .12
ORDER_GAP = .01          # two depths closer than this count as level
FAR = 2.0                # this many nose-to-ear lengths back is the darkest gray
NEAREST = -.2            # headroom in front of the front anchor, so relief there still shows
NEAR_SHADE, FAR_SHADE = 255, 40
COLOUR_RELIEF = .08      # most that a lit or shaded patch moves a pixel, in nose-to-ear lengths
GROOVE = .12             # how far drawn lines and gaps between pieces are pushed back
CONTRAST = 80            # brightness difference from the piece's usual shade that gives full relief
LINE = 55                # darker than this is a drawn black line
LIT_PIECE = 90           # only pieces usually brighter than this can show drawn lines
GAP_SIZE = 15            # gaps between pieces narrower than this many pixels are filled
SOFTEN = 31              # rows averaged to soften steps taken from the side outline
PANEL_HEIGHT = 700
TIMEOUT = 300            # seconds


class DepthError(Exception):
    """a job or model that cannot be measured"""


# ---------------------------------------------------------------- reading

def load_job(path: Path) -> dict:
    path = Path(path)
    try:
        job = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise DepthError(f'cannot read {path}: {error}') from error
    missing = [k for k in ('pieces', 'front', 'side', 'front_anchor', 'back_anchor', 'features') if k not in job]
    if missing:
        raise DepthError(f'job.json lacks: {", ".join(missing)}')
    named = [job['front_anchor'], job['back_anchor'], *(n for pair in job.get('in_front_of', []) for n in pair)]
    unknown = sorted({n for n in named if n not in job['features']})
    if unknown:
        raise DepthError(f'not listed under "features": {", ".join(unknown)}')
    if job.get('side_faces', 'left') not in ('left', 'right'):
        raise DepthError('"side_faces" must be "left" or "right"')
    no_side = sorted(n for n, f in job['features'].items() if not isinstance(f, dict) or 'side' not in f)
    if no_side:
        raise DepthError(f'these features need their "side" outline(s): {", ".join(no_side)}')
    if 'align' in job:
        try:
            (f1, f2), (s1, s2) = job['align']
        except (TypeError, ValueError) as error:
            raise DepthError('"align" must be [[f1, f2], [s1, s2]]') from error
        if f1 == f2:
            raise DepthError('"align" needs two different front rows')
    return {**job, 'folder': path.resolve().parent}


def load_pieces(job: dict) -> dict:
    path = job['folder'] / job['pieces']
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise DepthError(f'cannot read {path}: {error}') from error
    return {'sizes': data['sizes'], 'pieces': data['pieces']}


def chosen(traced: dict, view: str, ids: list) -> list:
    found = {p['id']: p for p in traced['pieces'] if p['view'] == view}
    unknown = [i for i in ids if i not in found]
    if unknown:
        raise DepthError(f'no piece in the {view} view called: {", ".join(unknown)}')
    return [found[i] for i in ids]


def filled(traced: dict, piece: dict) -> np.ndarray:
    width, height = traced['sizes'][piece['view']]
    mask = np.zeros((height, width), np.uint8)
    cv2.fillPoly(mask, [np.int32(piece['points'])], 1)
    return mask > 0


# ---------------------------------------------------------------- depth from the side view

def front_edge(job: dict, traced: dict, pieces: list) -> dict:
    """height row -> the front-most pixel of these side pieces, as a number that grows going backwards"""
    mirrored = job.get('side_faces', 'left') == 'right'
    edge = {}
    for piece in pieces:
        mask = filled(traced, piece)
        if mirrored:
            mask = mask[:, ::-1]
        rows = np.flatnonzero(mask.any(axis=1))
        for row, column in zip(rows.tolist(), mask[rows].argmax(axis=1).tolist()):
            edge[row] = min(column, edge.get(row, column))
    return edge


def feature_edge(job: dict, traced: dict, feature: str) -> dict:
    """the front edge of one feature, kept to its "rows" when the outline wraps around something else"""
    entry = job['features'][feature]
    edge = front_edge(job, traced, chosen(traced, job['side'], entry['side']))
    top, bottom = entry.get('rows', (-np.inf, np.inf))
    return {row: column for row, column in edge.items() if top <= row <= bottom}


def middle_edge(job: dict, traced: dict, feature: str) -> float:
    edge = feature_edge(job, traced, feature)
    if not edge:
        raise DepthError(f'{feature}: its side outline covers no pixels in the rows that count')
    return float(np.median(list(edge.values())))


def ruler(job: dict, traced: dict) -> tuple:
    """(where depth 0 is, how long one nose-to-ear length is) in side-view pixels"""
    start = middle_edge(job, traced, job['front_anchor'])
    length = middle_edge(job, traced, job['back_anchor']) - start
    if length <= 0:
        raise DepthError(f'{job["back_anchor"]} is not behind {job["front_anchor"]} in the side view; '
                         'check "side_faces"')
    return start, length


def reference_depths(job: dict, traced: dict) -> dict:
    start, length = ruler(job, traced)
    return {name: (middle_edge(job, traced, name) - start) / length for name in job['features']}


def side_rows(job: dict, rows: np.ndarray) -> np.ndarray:
    if 'align' not in job:
        return rows
    (f1, f2), (s1, s2) = job['align']
    return np.rint(s1 + (rows - f1) * (s2 - s1) / (f2 - f1)).astype(int)


def row_depths(job: dict, traced: dict) -> dict:
    """front piece id -> (its filled pixels, depth on each picture row), or None when the side view has no match"""
    start, length = ruler(job, traced)
    owner = {i: name for name, f in job['features'].items() for i in f.get('front', [])}
    chosen(traced, job['front'], list(owner))                   # a mistyped front id must not pass silently
    found, cache = {}, {}
    for piece in (p for p in traced['pieces'] if p['view'] == job['front']):
        feature = owner.get(piece['id'])
        key = ('feature', feature) if feature else ('type', piece['type'])
        if key not in cache:
            cache[key] = feature_edge(job, traced, feature) if feature else front_edge(job, traced, [
                p for p in traced['pieces'] if p['view'] == job['side'] and p['type'] == piece['type']])
        edge = cache[key]
        if not edge:
            found[piece['id']] = None
            continue
        known = np.array(sorted(edge))
        values = np.array([edge[r] for r in known.tolist()], float)
        mask = filled(traced, piece)
        wanted = side_rows(job, np.arange(mask.shape[0]))
        # rows the side outline does not reach take the nearest row it does reach
        depths = (np.interp(wanted, known, values) - start) / length
        found[piece['id']] = (mask, depths)
    return found


def typical(entry) -> float:
    mask, depths = entry
    return float(np.median(depths[mask.any(axis=1)]))


def piece_depths(job: dict, traced: dict) -> dict:
    return {i: (None if e is None or not e[0].any() else round(typical(e), 4))
            for i, e in row_depths(job, traced).items()}


# ---------------------------------------------------------------- pictures

def shade(depths: np.ndarray) -> np.ndarray:
    along = np.clip((depths - NEAREST) / (FAR - NEAREST), 0, 1)
    return np.uint8(NEAR_SHADE - along * (NEAR_SHADE - FAR_SHADE))


def front_colour(job: dict, size: tuple):
    """the clean front picture at the traced size, cut from a sheet when "front_box" is given, or None"""
    if not job.get('front_picture'):
        return None
    picture = studio.read_picture(job['folder'] / job['front_picture'])
    if picture is None:
        raise DepthError(f'cannot open {job["front_picture"]}')
    if 'front_box' in job:
        left, top, right, bottom = (int(round(v)) for v in job['front_box'])
        height, width = picture.shape[:2]
        # slicing past the edge would silently crop, wrap or empty the view, then stretch it to the traced size
        if not (0 <= left < right <= width and 0 <= top < bottom <= height):
            raise DepthError(f'"front_box" {list(job["front_box"])} lies outside the {width} x {height} picture')
        picture = picture[top:bottom, left:right]
    return cv2.resize(studio.on_paper(picture), tuple(size), interpolation=cv2.INTER_LANCZOS4)


def colour_relief(values: np.ndarray, strength: float) -> np.ndarray:
    """depth change for one piece's pixels: lit patches come forward, drawn lines sink.

    Everything is judged against the piece's own usual shade, so paint colour by itself moves nothing.
    """
    drawn = values < LINE
    usual = np.median(values[~drawn]) if (~drawn).any() else np.median(values)
    change = -np.clip((values - usual) / CONTRAST, -1, 1) * strength
    if usual >= LIT_PIECE:
        change[drawn] = GROOVE
    return change


def softened(depths: np.ndarray) -> np.ndarray:
    half = SOFTEN // 2
    return np.convolve(np.pad(depths, half, mode='edge'), np.ones(SOFTEN) / SOFTEN, mode='valid')


def reference_picture(job: dict, traced: dict) -> np.ndarray:
    """the front height map: traced depth per piece, plus small relief read from the picture's colours.

    Far pieces are painted first so near ones sit on top. Black is empty.
    """
    width, height = traced['sizes'][job['front']]
    picture = np.zeros((height, width), np.uint8)
    strength = job.get('colour', COLOUR_RELIEF)
    colour = front_colour(job, (width, height)) if strength else None
    value = None if colour is None else cv2.medianBlur(colour.max(axis=2), 5).astype(float)
    usable = [e for e in row_depths(job, traced).values() if e is not None and e[0].any()]
    for mask, depths in sorted(usable, key=typical, reverse=True):
        rows, columns = np.nonzero(mask)
        found = softened(depths)[rows]
        if value is not None:
            found = found + colour_relief(value[rows, columns], strength)
        picture[rows, columns] = shade(found)
    return fill_gaps(picture)


def sunk(shades):
    """these gray values pushed one groove back"""
    step = GROOVE / (FAR - NEAREST) * (NEAR_SHADE - FAR_SHADE)
    return np.clip(np.asarray(shades, float) - step, FAR_SHADE, NEAR_SHADE).astype(np.uint8)


def fill_gaps(picture: np.ndarray) -> np.ndarray:
    """narrow seams and enclosed holes between pieces become grooves, so the map reads as one surface"""
    closed = cv2.morphologyEx(picture, cv2.MORPH_CLOSE, np.ones((GAP_SIZE, GAP_SIZE), np.uint8))
    filled = np.where((picture == 0) & (closed > 0), sunk(closed), picture)
    height, width = filled.shape
    count, labels, boxes, _ = cv2.connectedComponentsWithStats(np.uint8(filled == 0), connectivity=4)
    for label in range(1, count):
        x, y, w, h = boxes[label, :4]
        if x == 0 or y == 0 or x + w == width or y + h == height:
            continue                                          # open to the edge: real background
        window = (slice(y - 1, y + h + 1), slice(x - 1, x + w + 1))
        hole = labels[window] == label
        ring = (cv2.dilate(hole.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~hole
        filled[window][hole] = sunk(np.median(filled[window][ring]))
    return filled


def marked_unmatched(job: dict, traced: dict, picture: np.ndarray) -> np.ndarray:
    """the height map with outlines round the front pieces that have no depth"""
    ids = [i for i, depth in piece_depths(job, traced).items() if depth is None]
    outlines = [np.int32(p['points']) for p in chosen(traced, job['front'], ids)]
    return cv2.polylines(picture.copy(), outlines, True, 128, 2)


def labelled(picture: np.ndarray, title: str) -> np.ndarray:
    if picture.ndim == 2:
        picture = cv2.cvtColor(picture, cv2.COLOR_GRAY2BGR)
    width = max(1, round(picture.shape[1] * PANEL_HEIGHT / picture.shape[0]))
    picture = cv2.resize(picture, (width, PANEL_HEIGHT), interpolation=cv2.INTER_AREA)
    picture = studio.pad(picture, max(width, 360) + 16, PANEL_HEIGHT + 16)
    bar = np.full((40, picture.shape[1], 3), 255, np.uint8)
    cv2.putText(bar, title, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, .8, studio.INK, 2, cv2.LINE_AA)
    return np.vstack([bar, picture])


# ---------------------------------------------------------------- the model

def measure_model(job: dict, model: Path, out: Path) -> dict:
    request = {'model': str(model.resolve()), 'out': str(out),
               'features': {n: f.get('parts', []) for n, f in job['features'].items()}}
    request_file, report_file = out / 'blender_job.json', out / 'blender_report.json'
    request_file.write_text(json.dumps(request, indent=1), encoding='utf-8')
    report_file.unlink(missing_ok=True)               # an old report must never pass for a new one
    blender = os.environ.get('BLENDER') or studio.BLENDER
    command = [blender, '-b', '--factory-startup', '--python-exit-code', '1',
               '--python', str(studio.HERE / 'depth_blender.py'), '--', str(request_file)]
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TIMEOUT,
                              encoding='utf-8', errors='replace', env=os.environ.copy(), check=False)
    except OSError as error:
        raise DepthError(f'could not start Blender at {blender} ({error}). Set BLENDER to blender.exe') from error
    except subprocess.TimeoutExpired as error:
        raise DepthError(f'Blender ran longer than {TIMEOUT} seconds:\n{studio.tail(error.output)}') from error
    if done.returncode or 'DEPTH_BLENDER_OK' not in done.stdout or not report_file.is_file():
        raise DepthError(f'Blender failed (exit code {done.returncode}):\n{studio.tail(done.stdout)}')
    return json.loads(report_file.read_text(encoding='utf-8'))


def model_picture(job: dict, measured: dict, out: Path) -> np.ndarray:
    """gray picture of the model's front surface, on the same scale as the reference picture"""
    hits = np.load(out / 'model_y.npy')
    start = measured[job['front_anchor']]
    length = measured[job['back_anchor']] - start
    picture = shade(np.nan_to_num((hits - start) / length, nan=FAR))
    return np.where(np.isnan(hits), 0, picture).astype(np.uint8)


# ---------------------------------------------------------------- judging

def compare(job: dict, reference: dict, model: dict) -> tuple:
    """(table lines, failures). `model` holds each feature's front-surface position in model units"""
    lines, failures = [], []
    for name in reference:
        if model.get(name) is None:
            failures.append(f'{name}: no model part matches it (check "parts" in the job)')
    anchors = (job['front_anchor'], job['back_anchor'])
    if any(model.get(a) is None for a in anchors):
        return lines, failures
    start, length = model[anchors[0]], model[anchors[1]] - model[anchors[0]]
    if length <= 0:
        return lines, failures + [f'{anchors[1]} is not behind {anchors[0]} on the model (it must face -Y)']
    depths = {n: (y - start) / length for n, y in model.items() if y is not None and n in reference}
    tolerance = job.get('tolerance', TOLERANCE)
    lines.append(f'{"feature":16}{"reference":>10}{"model":>8}   (0 = {anchors[0]}, 1 = {anchors[1]})')
    for name, value in depths.items():
        difference = value - reference[name]
        lines.append(f'{name:16}{reference[name]:10.2f}{value:8.2f}')
        if abs(difference) > tolerance:
            way, move = ('too far back', 'forward') if difference > 0 else ('too far forward', 'back')
            failures.append(f'{name} is {way}: move it {move} {abs(difference) * length:.2f} units')
    for first, second in job.get('in_front_of', []):
        if first not in depths or second not in depths:
            continue
        lines.append(f'step {first} to {second}: reference {reference[second] - reference[first]:.2f}, '
                     f'model {depths[second] - depths[first]:.2f}')
        if reference[second] - reference[first] <= ORDER_GAP:
            lines.append(f'note: the reference does not show {first} in front of {second}; not checked')
        elif depths[second] - depths[first] <= ORDER_GAP:
            failures.append(f'{first} should be in front of {second}')
    return lines, failures


# ---------------------------------------------------------------- command

def run(job_path: Path, model, out) -> int:
    job = load_job(job_path)
    traced = load_pieces(job)
    reference = reference_depths(job, traced)
    pieces = piece_depths(job, traced)
    out = (out or job['folder'] / 'depth').resolve()
    out.mkdir(parents=True, exist_ok=True)
    colour = front_colour(job, traced['sizes'][job['front']])
    panels = [] if colour is None else [labelled(colour, 'reference')]
    heightmap = reference_picture(job, traced)
    studio.write_picture(out / 'heightmap.png', heightmap)
    panels.append(labelled(marked_unmatched(job, traced, heightmap), 'reference depth'))
    measured, failures = {}, []
    if model is None:
        lines = [f'{"feature":16}{"reference":>10}'] + [f'{n:16}{v:10.2f}' for n, v in reference.items()]
    else:
        measured = measure_model(job, model, out)['features']
        lines, failures = compare(job, reference, measured)
        if lines:
            panels.append(labelled(model_picture(job, measured, out), 'model depth'))
    studio.write_picture(out / 'depth.png', np.hstack(panels))
    anchors = [measured.get(job[k]) for k in ('front_anchor', 'back_anchor')]
    values = {}
    for name, value in reference.items():
        entry = {'reference': round(value, 4), 'model': None}
        if measured.get(name) is not None and None not in anchors and anchors[1] > anchors[0]:
            entry['model'] = round((measured[name] - anchors[0]) / (anchors[1] - anchors[0]), 4)
        values[name] = entry
    (out / 'depth.json').write_text(
        json.dumps({'features': values, 'pieces': pieces, 'failures': failures}, indent=1), encoding='utf-8')
    unmatched = [i for i, v in pieces.items() if v is None]
    print('\n'.join(lines))
    if unmatched:
        print(f'{len(unmatched)} front pieces have no side-view match (outline only): {studio.listed(unmatched)}')
    for failure in failures:
        print('FAIL:', failure)
    print(f'look at: {out / "depth.png"}')
    if model is not None:
        print('depth FAILED' if failures else 'depth passed (feature positions only; judge the shapes by eye)')
    return 1 if failures else 0


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('job', type=Path)
    parser.add_argument('model', type=Path, nargs='?')
    parser.add_argument('--out', type=Path)
    try:
        arguments = parser.parse_args(argv)
    except SystemExit as stop:
        return int(stop.code or 0)
    try:
        return run(arguments.job, arguments.model, arguments.out)
    except DepthError as error:
        print('FAIL:', error)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
