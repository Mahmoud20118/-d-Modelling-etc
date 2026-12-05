"""The default first step for any creature: the full trace set of its reference (system Python, OpenCV).

  python trace_set.py crops <job.json>   per view: an enlarged gridded crop and a part map (parts_map.py)
  python trace_set.py draw <job.json>    1_silhouette.png, 1b_shape_only.png, 2_decorations.png,
                                         3_everything.png and trace_points.json

job.json (paths relative to it):
  {"picture": "sheet.png",
   "edge": "backdrop",            or "warm" for warm colours on a grey backdrop (silhouette.py's own limits)
   "views": {"side": {"box": [left, top, right, bottom],        sheet pixels, tight round the creature
       "body": [[[x, y], ...]],   loose polygons holding the plain body; exact only where it meets another part
       "add": [], "cut": [],      shaded parts the edge finder drops, floor shadow it takes
       "wings": [],               wings or other large masses, traced apart
       "guess": [],               areas where the body is hidden: its edge is drawn dashed
       "masses": [],              torso lines: [{"name": "back line", "points": [[x, y], ...]}]
       "decorations": [], "detail": []}}}                       lines in the same form
Every point is a pixel of the view's crop enlarged four times (as in crops/<view>.png).
Plain body only: leave out thick fur, thick armour, big crystals and worn pieces.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

import silhouette

HERE = Path(__file__).resolve().parent
UP = silhouette.UP
GRID = 25                     # sheet pixels between grid lines
PANEL = 620                   # height of one view in a contact sheet
STYLE = {  # kind: (blue, green, red), width, halo
    'body': ((20, 15, 235), 6, (255, 255, 255)), 'wing': ((255, 150, 40), 4, (50, 15, 0)),
    'mass': ((40, 235, 255), 3, (0, 35, 50)), 'decorations': ((255, 235, 0), 4, (45, 30, 0)),
    'detail': ((60, 255, 150), 3, (0, 40, 10))}


def load(path: Path) -> dict:
    job = json.loads(path.read_text(encoding='utf-8'))
    job['folder'] = path.resolve().parent
    job['sheet'] = job['folder'] / job['picture']
    if not job['sheet'].is_file():
        raise SystemExit(f"no picture at {job['sheet']}")
    return job


def read(path: Path) -> np.ndarray:
    picture = cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_COLOR)
    if picture is None:
        raise SystemExit(f'{path} is not a picture OpenCV can read (png, jpg or webp)')
    return picture


def save(path: Path, picture: np.ndarray) -> None:
    cv2.imencode('.png', picture)[1].tofile(path)


def enlarged(job: dict, view: str) -> np.ndarray:
    left, top, right, bottom = job['views'][view]['box']
    return cv2.resize(read(job['sheet'])[top:bottom, left:right], None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)


def crops(job: dict) -> int:
    (job['folder'] / 'crops').mkdir(exist_ok=True)
    for view in job['views']:
        picture = enlarged(job, view)
        height, width = picture.shape[:2]
        for step in range(0, max(width, height), GRID * UP):
            for a, b, text in (((step, 0), (step, height), (step + 3, 14)), ((0, step), (width, step), (3, step - 3))):
                cv2.line(picture, a, b, (120, 120, 120), 1)
                cv2.putText(picture, str(step), text, cv2.FONT_HERSHEY_PLAIN, 1, (0, 120, 0), 2)
        save(job['folder'] / 'crops' / f'{view}.png', picture)
        print(f'{view}: crops/{view}.png {width}x{height}')
    boxes = [f"{view}={','.join(map(str, v['box']))}" for view, v in job['views'].items()]
    done = subprocess.run([sys.executable, str(HERE / 'parts_map.py'), str(job['sheet']),
                           str(job['folder'] / 'parts'), *boxes], timeout=600, env=os.environ.copy())
    print('part maps in parts/' if done.returncode == 0 else 'PART MAPS FAILED')
    return done.returncode


SHADED = 3.0        # an enclosed hole this far (mean Lab distance) from the backdrop is dark body, not see-through
WORK = 1000         # GrabCut runs with the longer side at most this many pixels; the mask is enlarged after


def by_backdrop(picture: np.ndarray) -> np.ndarray:
    """mask of the subject on any plain backdrop: seeded by colour distance from the border, then GrabCut.
    Large pictures are cut at a working size and the mask enlarged after (same edge, many times faster).
    Enclosed holes that are not backdrop-coloured (dark fur on a dark backdrop, shaded undersides) are
    filled; real see-through gaps keep the backdrop colour and stay open."""
    height, width = picture.shape[:2]
    shrink = max(1, max(height, width) // WORK)
    small = picture if shrink == 1 else cv2.resize(picture, (max(1, width // shrink), max(1, height // shrink)),
                                                   interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB).astype(float)
    inset = min(2, min(lab.shape[:2]) // 2)
    border = np.concatenate([lab[inset], lab[-1 - inset], lab[:, inset], lab[:, -1 - inset]])
    away = np.linalg.norm(lab - np.median(border, axis=0), axis=2)
    seed = np.full(away.shape, cv2.GC_PR_BGD, np.uint8)
    seed[away > 11] = cv2.GC_PR_FGD
    seed[away > 40] = cv2.GC_FGD
    seed[away < 4] = cv2.GC_BGD
    edge = max(1, 3 * UP // shrink)
    seed[:edge], seed[-edge:], seed[:, :edge], seed[:, -edge:] = (cv2.GC_BGD,) * 4
    if not ((seed == cv2.GC_FGD).any() and (seed == cv2.GC_BGD).any()):
        raise SystemExit('could not tell the creature from the backdrop; tighten the box or use "edge": "warm"')
    cv2.setRNGSeed(0)
    cv2.grabCut(small, seed, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
    mask = np.uint8((seed == cv2.GC_FGD) | (seed == cv2.GC_PR_FGD)) * 255
    mask = silhouette.fill_enclosed(mask, away, SHADED)
    if shrink > 1:
        mask = np.uint8(cv2.resize(mask, (width, height), interpolation=cv2.INTER_LINEAR) > 127) * 255
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    keep = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] > 600 * UP]
    return np.uint8(np.isin(labels, keep)) * 255


def masks_of(job: dict, view: str, picture: np.ndarray) -> dict:
    spec = job['views'][view]
    if job.get('edge') == 'warm':
        seen = silhouette.foreground(str(job['sheet']), tuple(spec['box']))
    else:
        seen = by_backdrop(picture)
    height, width = seen.shape
    whole = [[[0, 0], [width, 0], [width, height], [0, height]]]
    found = {'body': silhouette.shape(seen, spec.get('body') or whole, spec.get('add', []), spec.get('cut', []))}
    if spec.get('wings'):
        found['wing'] = silhouette.shape(seen, spec['wings'], spec.get('add', []), spec.get('cut', []), pieces=True)
    return found


def lines_of(spec: dict, masks: dict) -> dict:
    """every line of one view: {kind: [(name, hidden, points)]}; torso lines stay inside the body"""
    found = {'wing': [], 'mass': [], 'body': [], 'decorations': [], 'detail': []}
    for kind, mask in masks.items():
        found[kind] += [(kind, hidden, points) for hidden, points in silhouette.edges(mask, spec.get('guess', []))]
    inside = cv2.dilate(masks['body'], np.ones((9, 9), np.uint8))
    height, width = inside.shape
    for line in spec.get('masses', []):
        run = []
        for a, b in zip(line['points'], line['points'][1:]):
            for t in np.linspace(0, 1, 40):
                x, y = (int(a[i] + (b[i] - a[i]) * t) for i in (0, 1))
                if 0 <= x < width and 0 <= y < height and inside[y, x]:
                    run.append((x, y))
                elif run:
                    found['mass'].append((line['name'], False, run))
                    run = []
        if run:
            found['mass'].append((line['name'], False, run))
    for kind in ('decorations', 'detail'):
        found[kind] = [(line['name'], False, [tuple(p) for p in line['points']]) for line in spec.get(kind, [])]
    return found


def stroke(picture: np.ndarray, lines: list, kind: str) -> None:
    colour, width, halo = STYLE[kind]
    for ink, thick in ((halo, width + 3), (colour, width)):
        for _, hidden, points in lines:
            run = np.int32(points)
            if not hidden:
                cv2.polylines(picture, [run], False, ink, thick, cv2.LINE_AA)
                continue
            for start in range(0, len(run) - 1, 24):                # dashed: hidden, so estimated
                cv2.polylines(picture, [run[start:start + 14]], False, ink, thick, cv2.LINE_AA)


def contact(panels: list, title: str, path: Path) -> None:
    cells = []
    for view, picture in panels:
        scale = PANEL / picture.shape[0]
        small = cv2.resize(picture, (int(picture.shape[1] * scale), PANEL), interpolation=cv2.INTER_AREA)
        cell = np.full((PANEL + 40, small.shape[1] + 12, 3), 40, np.uint8)
        cell[40:, :small.shape[1]] = small
        cv2.putText(cell, view, (6, 28), cv2.FONT_HERSHEY_SIMPLEX, .8, (255, 255, 255), 2, cv2.LINE_AA)
        cells.append(cell)
    across = 3 if len(cells) > 4 else len(cells)
    rows = [np.hstack(cells[i:i + across]) for i in range(0, len(cells), across)]
    width = max(r.shape[1] for r in rows)
    head = np.full((60, width, 3), 25, np.uint8)
    cv2.putText(head, title, (10, 42), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 2, cv2.LINE_AA)
    save(path, np.vstack([head] + [np.pad(r, ((0, 0), (0, width - r.shape[1]), (0, 0)), constant_values=40)
                                   for r in rows]))


def draw(job: dict) -> int:
    layers = {'1_silhouette': (.8, ('wing', 'mass', 'body')), '2_decorations': (.6, ('decorations',)),
              '3_everything': (.48, ('detail', 'decorations', 'wing', 'mass', 'body'))}
    panels = {name: [] for name in (*layers, '1b_shape_only')}
    saved, empty = {}, []
    for view, spec in job['views'].items():
        picture = enlarged(job, view)
        masks = masks_of(job, view, picture)
        lines = lines_of(spec, masks)
        for name, (dim, kinds) in layers.items():
            canvas = (picture * dim).astype(np.uint8)
            for kind in kinds:
                stroke(canvas, lines[kind], kind)
            panels[name].append((view, canvas))
        shape = np.full(picture.shape, (44, 38, 38), np.uint8)
        for kind, colour in (('wing', (175, 125, 95)), ('body', (245, 245, 245))):
            if kind in masks:
                shape[masks[kind] > 0] = colour
        panels['1b_shape_only'].append((view, shape))
        left, top = spec['box'][:2]
        saved[view] = {kind: [{'name': n, 'hidden': h, 'points': [[round(left + x / UP, 1), round(top + y / UP, 1)]
                                                                 for x, y in p]} for n, h, p in found]
                       for kind, found in lines.items()}
        empty += [f'{view}: no {what}' for what in ('masses', 'decorations') if not spec.get(what)]
    titles = {'1_silhouette': '1. Silhouette (red body, blue wings, yellow torso, dashed = estimated)',
              '1b_shape_only': 'Shape only', '2_decorations': '2. Decorations', '3_everything': '3. Everything'}
    for name, found in panels.items():
        contact(found, titles[name], job['folder'] / f'{name}.png')
    (job['folder'] / 'trace_points.json').write_text(
        json.dumps({'units': 'sheet pixels, origin top left', 'views': saved}), encoding='utf-8')
    for line in empty:
        print('CHECK', line, 'lines yet')
    print(f'{len(job["views"])} views drawn: 1_silhouette, 1b_shape_only, 2_decorations, 3_everything. '
          'Open each, fix the outline, and show the owner before building.')
    return 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] in ('crops', 'draw'):
        return {'crops': crops, 'draw': draw}[argv[0]](load(Path(argv[1])))
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
