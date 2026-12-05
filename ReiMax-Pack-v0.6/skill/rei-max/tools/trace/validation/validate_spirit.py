"""Validation of trace_step.py against the Jungle Spirit's APPROVED hand numbers (spirit_head.py).

  python validate_spirit.py

The approved head is read by running spirit_head.py against a stub `kit` that only records points (no Blender).
Approved coordinates are (dx, s, r) in the approved sheet's pixels. That sheet (jungle_spirit_v2) could not be found,
so the approved front-view points (dx, r) are laid onto Jungle_Spirit_Blowout_Reference.png with ONE shift per axis:
dx from the head's mirror centre (measured, x=672), r from the ear rows (the approved ear row = the measured ear row).
Scale is NOT fitted: the ears' dx match without it, which is the evidence the two sheets share a scale.
Measured regions were matched to approved parts by eye on overlay.png (the choice is listed in MATCH).
"""
import json
import sys
import types
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SPIRIT = Path(r'%USERPROFILE%\.claude\skills\rei-test\toolkits\faceted-creature-kit\examples\jungle_spirit')
CENTRE_X = 672.0                       # mirror line of the front head, measured on the sheet (midline_lite)
# approved part -> measured region(s) that show the same plate (matched by eye on overlay.png)
MATCH = {'ear': ['head2-orange-14', 'head2-orange-10'], 'forehead plate': ['head2-orange-15'],
         'nose bridge': ['head2-orange-19']}


def approved() -> dict:
    """{part name: [(dx, s, r)...]} recorded from spirit_head.py"""
    found = {}
    stub = types.ModuleType('kit')
    stub.__dict__.update({'COLOURS': {}, 'GLOWING': {}, 'cut': lambda *a, **k: None, 'shard': lambda *a, **k: None})
    common = types.ModuleType('spirit_common')

    def record(name, points, *a, **k):
        found.setdefault(name, []).extend(points)
        return [None]
    common.SCALE, common.at, common.hull, common.leaf = 2, (lambda *p: p), record, (lambda *a, **k: None)
    common.rail = lambda name, points, *a, **k: record(name, points)
    sys.modules.update({'kit': stub, 'spirit_common': common})
    sys.path.insert(0, str(SPIRIT))
    import spirit_head
    spirit_head.build()
    return found


def box(points) -> tuple:
    p = np.array(points, float)
    return tuple(float(v) for v in np.concatenate([p.min(0), p.max(0)]).round(1))


def main() -> None:
    parts = approved()
    regions = {r['id']: r for r in json.loads((HERE / 'regions.json').read_text())['regions']}
    rows = {name: np.array([p for i in ids for p in regions[i]['polygon']]) for name, ids in MATCH.items()}
    ear_shift = float(np.mean(rows['ear'][:, 1]) - np.mean([r for _, _, r in parts['ear']]))
    print(f'row shift from ears: {ear_shift:+.1f} px; approved parts found: {len(parts)}')
    report = []
    for name in MATCH:
        both = [(CENTRE_X + sign * abs(x), r + ear_shift) for x, _, r in parts[name] for sign in (-1, 1)]
        a, m = box(both), box(rows[name])
        edges = {'left': a[0] - m[0], 'top': a[1] - m[1], 'right': a[2] - m[2], 'bottom': a[3] - m[3]}
        report.append((name, a, m, edges))
        print(f'{name:14s} approved box {a}  measured box {m}  diff '
              + ' '.join(f'{k} {v:+.1f}' for k, v in edges.items()))
    mean = float(np.mean([abs(v) for r in report for v in r[3].values()]))
    print(f'mean absolute edge difference: {mean:.1f} sheet px over {len(report) * 4} box edges')
    (HERE / 'validation.json').write_text(json.dumps({'row_shift': ear_shift, 'mean_abs_edge_px': mean, 'parts': {
        n: {'approved': a, 'measured': m, 'diff': e} for n, a, m, e in report}}, indent=1))


if __name__ == '__main__':
    main()
