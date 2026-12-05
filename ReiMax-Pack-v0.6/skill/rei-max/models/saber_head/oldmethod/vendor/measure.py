"""How far the model's black outline is from the reference, in numbers (system Python with OpenCV).

  python measure.py <check folder> <reference folder> [--parts lines_job.json] [--skip "part name"]

Reads <check folder>/flat/<view>.png (made by studio.py check) and <reference folder>/<view>.png for the side,
front and back. Each model outline is scaled to the reference's height, stood on the same ground and slid
sideways to the best overlap, so overall height and where it stands are not judged. Everything else is.
With --parts (the traced "boxes" and "parts" of a line_map job) it names the part that differs.
Writes measure.png (red: only the reference has it, blue: only the model) and measure.json.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

import silhouette
import studio

DARK_HOLE = studio.BACKDROP_GAP / 3    # an enclosed hole whose mean distance from the backdrop is over this is body
VIEWS = ('side', 'front', 'back')
MARGIN = 60          # empty pixels added round the reference so nothing that spills over is cut off
BANDS = 10           # horizontal slices whose widths are compared
NOTE = 12            # percent from which a part or a slice is listed
SLIDE = .15          # how far sideways the model may be slid to fit, as a share of the picture width
PAPER, BOTH, ONLY_REFERENCE, ONLY_MODEL = (232, 232, 232), (120, 120, 120), (40, 40, 215), (215, 125, 35)


def reference_mask(image: np.ndarray) -> np.ndarray:
    edge = np.concatenate([image[0], image[:, 0], image[:, -1]])[:, :3].astype(int)
    away = np.abs(image[..., :3].astype(int) - np.median(edge, axis=0)).max(axis=2)
    found = (away > studio.BACKDROP_GAP) & (image[..., 3] > 8)
    # dark fur close to a dark backdrop drops out as holes: fill enclosed holes that are not backdrop-coloured,
    # keep real see-through gaps (they carry the backdrop colour)
    filled = silhouette.fill_enclosed(np.uint8(found) * 255, away.astype(float), DARK_HOLE)
    return (filled > 0) & (image[..., 3] > 8)


def extent(mask: np.ndarray) -> tuple:
    rows, columns = np.nonzero(mask)
    if not rows.size:
        raise ValueError('an outline is empty')
    return columns.min(), rows.min(), columns.max() + 1, rows.max() + 1


def align(reference: np.ndarray, model: np.ndarray) -> np.ndarray:
    """the model outline on the reference's canvas: same height, same ground, best sideways place"""
    left, top, right, bottom = extent(reference)
    a, b, c, d = extent(model)
    scale = (bottom - top) / (d - b)
    size = (max(1, round((c - a) * scale)), bottom - top)
    small = cv2.resize(model[b:d, a:c].astype(np.uint8), size, interpolation=cv2.INTER_NEAREST) > 0
    wide = reference.shape[1]
    middle = (left + right - size[0]) // 2
    reach = int(wide * SLIDE)

    def placed(x: int) -> np.ndarray:
        canvas = np.zeros(reference.shape, bool)
        start, stop = max(x, 0), min(x + size[0], wide)
        if stop > start:
            canvas[top:bottom, start:stop] = small[:, start - x:stop - x]
        return canvas

    def shared(x: int) -> int:
        return int((placed(x) & reference).sum())

    rough = max(range(middle - reach, middle + reach + 1, 4), key=shared)
    return placed(max(range(rough - 3, rough + 4), key=shared))


def overlap(one: np.ndarray, other: np.ndarray) -> float:
    joined = (one | other).sum()
    return float((one & other).sum() / joined) if joined else 0.0


def width_bands(reference: np.ndarray, model: np.ndarray, count: int = BANDS) -> list:
    """per horizontal slice of the reference: its filled width, the model's, and the change in percent"""
    _, top, _, bottom = extent(reference)
    edges = np.linspace(top, bottom, count + 1).round().astype(int)
    found = []
    for upper, lower in zip(edges, edges[1:]):
        wanted = reference[upper:lower].sum() / max(1, lower - upper)
        shown = model[upper:lower].sum() / max(1, lower - upper)
        found.append({'top': int(upper), 'bottom': int(lower), 'reference': float(wanted), 'model': float(shown),
                      'change': float(100 * (shown - wanted) / wanted) if wanted else 0.0})
    return found


def part_fit(reference: np.ndarray, model: np.ndarray, parts: dict) -> list:
    """per traced part: percent of it the model misses, and percent it spills past the outline beside it"""
    labels = np.zeros(reference.shape, np.int32)
    names = list(parts)
    for number, name in enumerate(names, start=1):
        area = np.zeros(reference.shape, np.uint8)
        cv2.fillPoly(area, [parts[name]], 1)
        labels[(area > 0) & reference] = number
    if not labels.any():
        return []
    _, index = cv2.distanceTransformWithLabels(np.uint8(labels == 0), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    known = np.zeros(int(index.max()) + 1, np.int32)
    known[index[labels > 0]] = labels[labels > 0]
    nearest = known[index]
    rows = []
    for number, name in enumerate(names, start=1):
        mine = labels == number
        size = int(mine.sum())
        if size:
            rows.append({'part': name, 'missing': float(100 * (mine & ~model).sum() / size),
                         'spill': float(100 * ((nearest == number) & model & ~reference).sum() / size)})
    return sorted(rows, key=lambda r: -(r['missing'] + r['spill']))


def plain(name: str) -> str:
    return name.removesuffix(' L').removesuffix(' R')


def traced_parts(job: dict, view: str, size=None) -> dict:
    """name -> polygon in reference-picture pixels (plus the margin); "... L" is mirrored to the other side.

    The reference picture is taken to be the view's box cut from the sheet. With its `size` (width, height),
    a copy of the box at another scale is scaled to fit, and a picture of another shape names no parts:
    its pixels cannot be matched to the sheet's."""
    box = job.get('boxes', {}).get(view)
    if not box:
        return {}
    scale = np.ones(2)
    if size is not None:
        scale = np.array(size, float) / (np.array(box[2:], float) - box[:2])
        if abs(scale[0] / scale[1] - 1) > .02:
            return {}
    centre = job.get('centre', {}).get(view)
    shift = np.array(box[:2], float)
    made = {}
    for name, polygon in job.get('parts', {}).get(view, {}).items():
        made[name] = np.int32(np.round((np.array(polygon, float) - shift) * scale + MARGIN))
        if centre is not None and name.endswith(' L'):
            mirrored = np.array([[2 * centre - x, y] for x, y in polygon], float)
            made[name[:-1] + 'R'] = np.int32(np.round((mirrored - shift) * scale + MARGIN))
    return made


def picture(reference: np.ndarray, model: np.ndarray) -> np.ndarray:
    shown = np.full((*reference.shape, 3), PAPER, np.uint8)
    shown[reference & model] = BOTH
    shown[reference & ~model] = ONLY_REFERENCE
    shown[model & ~reference] = ONLY_MODEL
    return shown


def measure_view(reference_file: Path, render_file: Path, parts: dict, skip: list) -> tuple:
    source, render = studio.read_picture(reference_file), studio.read_picture(render_file)
    if source is None or render is None:
        raise ValueError(f'cannot open {reference_file if source is None else render_file}')
    reference = np.pad(reference_mask(source), MARGIN)
    model = align(reference, render[..., 3] > 8)
    left_out = np.zeros(reference.shape, np.uint8)
    skipped = [n for n in parts if plain(n) in skip or n in skip]        # "ear" skips both ears, "ear L" one
    for name in skipped:
        cv2.fillPoly(left_out, [parts[name]], 1)
    keep = cv2.dilate(left_out, np.ones((7, 7), np.uint8)) == 0
    reference, model = reference & keep, model & keep
    judged = {n: p for n, p in parts.items() if n not in skipped}
    found = {'overlap': round(overlap(reference, model), 3), 'bands': width_bands(reference, model),
             'parts': part_fit(reference, model, judged)}
    return found, picture(reference, model)


def describe(view: str, found: dict) -> list:
    lines = [f"{view}: outlines overlap {found['overlap']:.0%}"]
    for row in found['parts']:
        said = [f"{row[k]:.0f}% {words}" for k, words in (('missing', 'missing'), ('spill', 'spills over'))
                if row[k] >= NOTE]
        if said:
            lines.append(f"  {row['part']}: {', '.join(said)}")
    for number, band in enumerate(found['bands'], start=1):
        if abs(band['change']) >= NOTE:
            word = 'wider' if band['change'] > 0 else 'narrower'
            lines.append(f"  slice {number} of {len(found['bands'])} from the top: "
                         f"{abs(band['change']):.0f}% {word} than the reference")
    return lines


def run(check: Path, reference: Path, job_path=None, skip=()) -> list:
    """measure every view that has both pictures. Returns the lines to show"""
    job = json.loads(Path(job_path).read_text(encoding='utf-8')) if job_path else {}
    report, sheets, lines = {}, [], []
    for view in VIEWS:
        wanted, shown = studio.find_reference(Path(reference), view), Path(check) / 'flat' / f'{view}.png'
        if not wanted or not shown.is_file():
            continue
        source = studio.read_picture(wanted)
        size = None if source is None else source.shape[1::-1]
        parts = traced_parts(job, view, size)
        report[view], drawn = measure_view(wanted, shown, parts, list(skip))
        lines += describe(view, report[view])
        if job.get('parts', {}).get(view) and job.get('boxes', {}).get(view) and not parts:
            lines.append(f'  parts not named: {wanted.name} is {size[0]} x {size[1]}, not the shape of the '
                         f'{view} box {job["boxes"][view]}')
        sheets.append(studio.tile(cv2.cvtColor(drawn, cv2.COLOR_BGR2BGRA),
                                  f"{view}: {report[view]['overlap']:.0%}  red missing, blue extra"))
    if not report:
        raise ValueError('nothing to measure: no view has both a reference and a flat render')
    studio.write_picture(Path(check) / 'measure.png', studio.grid(sheets))
    (Path(check) / 'measure.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    return lines


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('check', type=Path)
    parser.add_argument('reference', type=Path)
    parser.add_argument('--parts', type=Path)
    parser.add_argument('--skip', action='append', default=[])
    args = parser.parse_args(argv)
    try:
        print('\n'.join(run(args.check, args.reference, args.parts, args.skip)))
    except (OSError, ValueError) as error:
        print('FAIL:', error)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
