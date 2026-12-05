"""The true centre line of the front and back views, so left and right mirror correctly (system Python, OpenCV).

  python midline.py <job.json> [--views front back]

job.json is the trace-set or part-tracing job: {"picture": ..., "views": {name: {"box": [l, t, r, b]}}}.
Writes midline.json beside it and prints, per view, the centre in sheet pixels, in the 4x trace-set crop
("crop4_x"), in the part-tracing crop ("part_x") and how well the two halves match (1.0 = perfect mirror).
A low match means a turned head, a side-swept tail or a poor cutout: look before trusting it.
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

import part_trace
import silhouette
import trace_set

SEARCH = (.3, .7)        # the centre is looked for between these shares of the box width
WEAK = .85               # below this the halves do not mirror well
SHARE = (.02, .95)       # a cutout covering less or more of its box than this has failed


class Unseparated(Exception):
    """the creature could not be told apart from the backdrop"""


def creature_mask(job: dict, box: list) -> np.ndarray:
    """the same cutout the trace set uses, at the sheet's own size"""
    left, top, right, bottom = box
    sheet = job['folder'] / job['picture']
    try:
        picture = part_trace.read(sheet)
        part_trace.inside_box(box, picture, 'view')
        if job.get('edge') == 'warm':
            found = silhouette.foreground(str(sheet), tuple(box))
        else:
            crop = picture[top:bottom, left:right]
            found = trace_set.by_backdrop(cv2.resize(crop, None, fx=trace_set.UP, fy=trace_set.UP,
                                                     interpolation=cv2.INTER_CUBIC))
    except SystemExit as stop:
        raise Unseparated(str(stop)) from stop
    mask = cv2.resize(found, (right - left, bottom - top), interpolation=cv2.INTER_AREA) > 127
    if not SHARE[0] < mask.mean() < SHARE[1]:
        raise Unseparated(f'could not tell the creature from the backdrop: it fills {mask.mean():.0%} of the box')
    return mask


def mirror_match(mask: np.ndarray, twice_centre: int) -> float:
    """overlap of the shape with its own reflection about column twice_centre / 2"""
    width = mask.shape[1]
    columns = twice_centre - np.arange(width)
    inside = (columns >= 0) & (columns < width)
    flipped = np.zeros_like(mask)
    flipped[:, inside] = mask[:, columns[inside]]
    union = np.logical_or(mask, flipped).sum()
    return float(np.logical_and(mask, flipped).sum() / union) if union else 0.0


def centre_of(mask: np.ndarray) -> tuple:
    """(centre column, match), searched in half-pixel steps"""
    width = mask.shape[1]
    tries = range(int(width * SEARCH[0] * 2), int(width * SEARCH[1] * 2) + 1)
    best = max(tries, key=lambda t: mirror_match(mask, t))
    return best / 2, mirror_match(mask, best)


def find(job: dict, view: str) -> dict:
    left, top, right, bottom = job['views'][view]['box']
    column, match = centre_of(creature_mask(job, job['views'][view]['box']))
    scale = max(1.0, part_trace.LONG_SIDE / max(right - left, bottom - top))      # the part-tracing enlargement
    return {'sheet_x': round(left + column, 1), 'crop4_x': round(column * 4), 'part_x': round(column * scale),
            'off_box_middle': round(column - (right - left - 1) / 2, 1), 'match': round(match, 3)}


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('job', type=Path)
    parser.add_argument('--views', nargs='+')
    arguments = parser.parse_args(argv)
    job = part_trace.load_job(arguments.job)
    wanted = arguments.views or [v for v in job['views'] if v.lower().startswith(('front', 'back'))]
    missing = [v for v in wanted if v not in job['views']]
    if missing or not wanted:
        print('FAIL: no such view in the job:', ', '.join(missing) or 'it has no front or back view')
        return 1
    try:
        found = {view: find(job, view) for view in wanted}
    except Unseparated as error:
        print('FAIL:', error)
        return 1
    (job['folder'] / 'midline.json').write_text(json.dumps(found, indent=1), encoding='utf-8')
    for view, result in found.items():
        warning = '  WEAK: look before trusting it' if result['match'] < WEAK else ''
        print(f'{view}: centre at sheet x {result["sheet_x"]}, crop4 x {result["crop4_x"]}, '
              f'part x {result["part_x"]}, {result["off_box_middle"]:+} from the box middle, '
              f'match {result["match"]}{warning}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
