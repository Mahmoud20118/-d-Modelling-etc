"""Part-by-part tracing a builder can do on its own (system Python with OpenCV).

  python part_trace.py crops <job.json>               enlarged gridded crop of every view, to read points from
  python part_trace.py trace <job.json>               one named outline per marked piece, edges found from
                                                      the picture: pieces.json, overlay_<view>.png
  python part_trace.py gate <job.json> <model.glb>    fails unless every traced piece is in the model

job.json (paths are relative to it):
  {"picture": "sheet.png",
   "views": {"mantle": {"box": [left, top, right, bottom],          sheet pixels
                        "pieces": [["fur_orange", [[x, y], [x, y]]],      a short stroke inside the piece
                                   ["fur_cream", [[x, y], ...], "poly"]], or its outline drawn by hand
                        "centre": null,      crop x of the mirror line, to mark one half only
                        "outside": []}},     extra strokes on things that are not pieces
   "dark": ["marking"],      types meant to be nearly black
   "corners": 10,            most corners an outline keeps (only with "snap": false)
   "snap": true,             build every piece from the picture's own flat faces (facet_trace.py); default
   "fill": true,             every face nobody marked becomes its own piece, named by colour; default
   "line_maps": {view: {"file": "stage1/side_lines.json", "box": [l, t, r, b]}}   approved line maps as edges
                             (box = the line job's sheet box for that view; drawn 4x enlarged)
   "smooth": ["beak", ...],  types drawn smooth; every other piece is "covered" (feathers, scales, fur,
                             plates) and fails when one piece spreads over more than 5% of the body
   "skip": {}}               {"ID": "why it is not built"}, read by gate
All points are pixels of the enlarged crop. The plain backdrop is found by itself.

With "snap" (the default since 2026-11-29) outlines follow real edges and never cross, the whole body is
traced, and each piece gets a "layer" and the ids it lies "over". trace FAILS (exit 1) when less than 97% of
the body is traced, an outline is loose, or two outlines cross. Hand outlines ("poly") are snapped too: a
loose hand shape takes the faces that lie mostly inside it, so it ends on real edges.
"""
import json
import struct
import sys
from pathlib import Path

import cv2
import numpy as np

import facet_trace

LONG_SIDE = 1600              # enlarged crops are about this many pixels on their longer side
GRID = 100
STROKE = 7
OUTLINE = 55                  # darker than this (brightest channel) is a drawn black line
BACKDROP_STEP = 20            # colour distance from the border colour that still counts as backdrop
LEAK = .35                    # a piece covering more of the crop than this has almost certainly leaked
PALETTE = [(0, 140, 255), (210, 120, 200), (0, 215, 255), (255, 0, 255), (255, 255, 255), (60, 255, 255),
           (255, 255, 0), (0, 255, 0), (180, 105, 255), (0, 0, 255), (80, 60, 220), (255, 160, 60)]


def load_job(path: Path) -> dict:
    job = json.loads(path.read_text(encoding='utf-8'))
    job['folder'] = path.resolve().parent
    return job


def read(path: Path, flags: int = cv2.IMREAD_COLOR) -> np.ndarray:
    if not Path(path).is_file():
        raise SystemExit(f'cannot open {path}: no such file')
    picture = cv2.imdecode(np.fromfile(path, np.uint8), flags)
    if picture is None:
        raise SystemExit(f'cannot open {path}')
    return picture


def save(path: Path, picture: np.ndarray) -> None:
    cv2.imencode('.png', picture)[1].tofile(path)


def enlarged(job: dict, view: str) -> np.ndarray:
    left, top, right, bottom = job['views'][view]['box']
    sheet = read(job['folder'] / job['picture'])
    inside_box(job['views'][view]['box'], sheet, view)
    scale = max(1.0, LONG_SIDE / max(right - left, bottom - top))
    return cv2.resize(sheet[top:bottom, left:right], None, fx=scale, fy=scale, interpolation=cv2.INTER_LANCZOS4)


def inside_box(box: list, sheet: np.ndarray, view: str) -> None:
    """stop on a box that reaches past the picture: slicing would silently crop, wrap or empty it"""
    left, top, right, bottom = box
    height, width = sheet.shape[:2]
    if not (0 <= left < right <= width and 0 <= top < bottom <= height):
        raise SystemExit(f'{view}: box {list(box)} is not inside the {width}x{height} picture')


def crops(job: dict) -> int:
    out = job['folder'] / 'crops'
    out.mkdir(exist_ok=True)
    for view in job['views']:
        picture = enlarged(job, view)
        height, width = picture.shape[:2]
        for x in range(0, width, GRID):
            cv2.line(picture, (x, 0), (x, height), (110, 110, 110), 1)
            cv2.putText(picture, str(x), (x + 3, 14), cv2.FONT_HERSHEY_PLAIN, 1, (0, 120, 0), 2)
        for y in range(GRID, height, GRID):
            cv2.line(picture, (0, y), (width, y), (110, 110, 110), 1)
            cv2.putText(picture, str(y), (3, y - 3), cv2.FONT_HERSHEY_PLAIN, 1, (0, 120, 0), 2)
        save(out / f'{view}.png', picture)
        print(f'{view}: crops/{view}.png {width}x{height}')
    return 0


def backdrop(picture: np.ndarray) -> np.ndarray:
    """pixels clearly belonging to the plain background around the pieces"""
    border = np.concatenate([picture[0], picture[-1], picture[:, 0], picture[:, -1]]).astype(float)
    colour = np.median(border, axis=0)
    near = np.uint8(np.linalg.norm(picture.astype(float) - colour, axis=2) < BACKDROP_STEP) * 255
    count, labels = cv2.connectedComponents(near)
    edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    outside = np.uint8(np.isin(labels, edge[edge > 0])) * 255
    return cv2.erode(outside, np.ones((9, 9), np.uint8))


def strokes(entry: dict) -> list:
    """(type, points, drawn_by_hand) for every piece, mirrored across `centre` when one is given"""
    found, centre = [], entry.get('centre')
    for kind, points, *drawn in entry.get('pieces', []):
        found.append((kind, points, bool(drawn)))
        crosses = centre is not None and min(x for x, _ in points) <= centre <= max(x for x, _ in points)
        if centre is not None and not crosses:
            found.append((kind, [[2 * centre - x, y] for x, y in points], bool(drawn)))
    return found


def segment(picture: np.ndarray, entry: dict, pieces: list) -> np.ndarray:
    """grow every stroke out to the picture's own edges (watershed)"""
    markers = np.zeros(picture.shape[:2], np.int32)
    markers[backdrop(picture) > 0] = 1
    for line in entry.get('outside', []):
        cv2.polylines(markers, [np.int32(line)], False, 1, STROKE)
    for label, (_, points, drawn) in enumerate(pieces, start=2):
        if drawn:
            cv2.fillPoly(markers, [np.int32(points)], label)
        else:
            cv2.polylines(markers, [np.int32(points)], False, label, STROKE)
    return cv2.watershed(cv2.bilateralFilter(picture, 9, 40, 7), markers)


def simplified(contour: np.ndarray, most: int) -> np.ndarray:
    """the closest outline with no more than `most` corners"""
    allowed = 1.5
    corners = cv2.approxPolyDP(contour, allowed, True)
    while len(corners) > most:
        allowed *= 1.25
        corners = cv2.approxPolyDP(contour, allowed, True)
    return corners[:, 0, :]


def masks(picture: np.ndarray, labels: np.ndarray, pieces: list, dark: set) -> list:
    """the pixels of every piece: black lines removed from coloured ones, hand outlines kept as drawn"""
    bright = np.uint8(picture.max(axis=2) >= OUTLINE) * 255
    square = np.ones((3, 3), np.uint8)
    made = []
    for label, (kind, points, drawn) in enumerate(pieces, start=2):
        if drawn:
            mask = np.zeros(labels.shape, np.uint8)
            cv2.fillPoly(mask, [np.int32(points)], 255)
        else:
            mask = cv2.dilate(np.uint8(labels == label) * 255, square)
            if kind not in dark:
                mask = cv2.morphologyEx(mask & bright, cv2.MORPH_OPEN, square)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))     # no hairline notches
        made.append(mask)
    return made


LINE_KINDS = ('silhouette', 'part', 'ridge', 'valley', 'behind')    # colour-only lines are not edges


def line_edges(job: dict, view: str, size: tuple):
    """the view's approved line map (line_map.py --inked) as edges in this crop, or None"""
    entry = job.get('line_maps', {}).get(view)
    if not entry:
        return None
    path = job['folder'] / entry['file']
    if not path.is_file():
        raise SystemExit(f'no line map at {path}')
    edges = json.loads(path.read_text(encoding='utf-8-sig'))['edges']
    lines_box, up = entry['box'], entry.get('upscale', 4)
    left, top, right, bottom = job['views'][view]['box']
    scale = size[0] / (bottom - top)
    canvas = np.zeros(size, np.uint8)
    for edge in edges:
        if edge['kind'] not in LINE_KINDS:
            continue
        pts = np.float32(edge['points']) / up + np.float32(lines_box[:2]) - np.float32([left, top])
        pts = np.int32(np.round(pts * scale))
        keep = (pts[:, 0] >= 0) & (pts[:, 1] >= 0) & (pts[:, 0] < size[1]) & (pts[:, 1] < size[0])
        canvas[pts[keep, 1], pts[keep, 0]] = 255
    return cv2.dilate(canvas, np.ones((2, 2), np.uint8))


def write_check(folder: Path, reports: dict, problems: list) -> None:
    """trace_check.json beside pieces.json: what fast_trace.py gate reads to know the trace itself passed"""
    (folder / 'trace_check.json').write_text(json.dumps(
        {'exit': 1 if problems else 0, 'problems': problems, 'views': reports}, indent=1), encoding='utf-8')


def outlines(view: str, picture: np.ndarray, entry: dict, job: dict, report: dict = None) -> tuple:
    pieces = strokes(entry)
    if job.get('snap', True):
        return facet_trace.trace_view(view, picture, pieces, fill=job.get('fill', True),
                                      lines=line_edges(job, view, picture.shape[:2]),
                                      smooth=tuple(job.get('smooth', facet_trace.SMOOTH)), report=report)
    labels = segment(picture, entry, pieces)
    found, problems, numbers = [], [], {}
    for (kind, points, drawn), mask in zip(pieces, masks(picture, labels, pieces, set(job.get('dark', [])))):
        numbers[kind] = numbers.get(kind, 0) + 1
        name = f'{view}-{kind}-{numbers[kind]:02d}'
        contours = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
        biggest = max(contours, key=cv2.contourArea) if contours else None
        if biggest is None or cv2.contourArea(biggest) < 60:
            problems.append(f'{name}: found almost nothing at {points[0]}; move its stroke')
            continue
        area = cv2.contourArea(biggest)
        if area > LEAK * mask.size:
            problems.append(f'{name}: covers {area / mask.size:.0%} of the crop; it leaked, draw it as "poly"')
        corners = simplified(biggest, job.get('corners', 10))
        found.append({'id': name, 'view': view, 'type': kind, 'points': corners.tolist(),
                      'edge': 'drawn' if drawn else 'found'})
    return found, problems


def overlay(picture: np.ndarray, found: list, kinds: list) -> np.ndarray:
    base = (picture * .6).astype(np.uint8)
    # biggest first, so a piece set inside another (a plate on the body) is never painted over by the outline
    # of the one around it (Jungle Spirit 2026-12-01: the body hid both shoulder plates); then by layer
    for piece in sorted(found, key=lambda p: (-cv2.contourArea(np.int32(p['points'])), p.get('layer', 0))):
        shape = np.int32(piece['points'])
        if 'colour' in piece:                    # snapped: each piece in its own colour, thin dark outline
            cv2.fillPoly(base, [shape], piece['colour'])
            cv2.polylines(base, [shape], True, (25, 25, 25), 1, cv2.LINE_AA)
            if piece['type'] not in kinds:
                continue
            colour = (255, 255, 255)
        else:
            colour = PALETTE[kinds.index(piece['type']) % len(PALETTE)]
            cv2.polylines(base, [shape], True, colour, 2, cv2.LINE_AA)
        x, y = shape.mean(axis=0).astype(int)
        text = piece['id'].split('-', 1)[1]
        for ink, weight in (((0, 0, 0), 3), ((255, 255, 255), 1)):
            cv2.putText(base, text, (int(x) - 30, int(y)), cv2.FONT_HERSHEY_PLAIN, .8, ink, weight, cv2.LINE_AA)
    return np.hstack([picture, base])


def trace(job: dict) -> int:
    every, problems, sizes, reports = [], [], {}, {}
    kinds = sorted({p[0] for v in job['views'].values() for p in v.get('pieces', [])})
    for view, entry in job['views'].items():
        picture = enlarged(job, view)
        reports[view] = {}
        found, trouble = outlines(view, picture, entry, job, reports[view])
        save(job['folder'] / f'overlay_{view}.png', overlay(picture, found, kinds))
        every += found
        problems += trouble
        sizes[view] = [picture.shape[1], picture.shape[0]]
        print(f'{view}: {len(found)} pieces, overlay_{view}.png (picture | tracing)')
    (job['folder'] / 'pieces.json').write_text(json.dumps({'sizes': sizes, 'pieces': every}, indent=1),
                                               encoding='utf-8')
    write_check(job['folder'], reports, problems)
    for line in problems:
        print('CHECK', line)
    print(f'{len(every)} pieces saved to pieces.json. Open every overlay and fix wrong outlines.')
    return 1 if problems else 0


def glb_names(path: Path) -> list[str]:
    """node names from a .glb's own header, so no Blender is needed"""
    if not path.exists():
        raise SystemExit(f'GATE failed: no model at {path}')
    data = path.read_bytes()
    if data[:4] != b'glTF':
        raise SystemExit(f'{path} is not a .glb file')
    length = struct.unpack_from('<I', data, 12)[0]
    document = json.loads(data[20:20 + length])
    return [node.get('name', '') for node in document.get('nodes', []) if 'mesh' in node]


def gate(job: dict, model: Path) -> int:
    traced = json.loads((job['folder'] / 'pieces.json').read_text(encoding='utf-8'))['pieces']
    names = glb_names(model)
    skipped = job.get('skip', {})
    missing = [p['id'] for p in traced if p['id'] not in skipped
               and not any(n == p['id'] or n.startswith(p['id'] + ' ') for n in names)]
    built = len(traced) - len(missing) - len(set(skipped) & {p['id'] for p in traced})
    print(f'traced {len(traced)}   in the model {built}   skipped with a reason {len(skipped)}')
    for name, why in skipped.items():
        print(f'  skipped {name}: {why}')
    if missing:
        print('FAIL not in the model:', ', '.join(missing[:40]))
    if not traced:
        print('FAIL nothing was traced')
    ok = bool(traced) and not missing
    print('GATE', 'passed' if ok else 'failed',
          '(names show each piece was built; look at the pictures to judge its shape)')
    return 0 if ok else 1


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] in ('crops', 'trace'):
        return {'crops': crops, 'trace': trace}[argv[0]](load_job(Path(argv[1])))
    if len(argv) == 3 and argv[0] == 'gate':
        return gate(load_job(Path(argv[1])), Path(argv[2]))
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
