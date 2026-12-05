"""Ready-made cameras, pictures and checks for a faceted creature. Run with ordinary Python (OpenCV, numpy).

python studio.py check <model> <out> [--ref FOLDER] [--colour] [--keep-clear eye] [--close head=skull,jaw]
    4 pictures (side, front, q_front, q_back; back too when FOLDER has one) on one labelled sheet.png, each
    beside FOLDER\\<view>.png|jpg|webp. outlines.png: side, front and back filled black beside the reference.
    close.png: each --close in 3 views beside FOLDER\\<label>.png. Without --colour the pictures are plain gray
    measure.png and numbers: how the outlines differ from the reference; --parts names the part (measure.py)
python studio.py final <model> <out> --name Creature [--close head=skull,jaw] [--keep-clear eye]
    hidden surfaces removed and compared, full photo set, close-ups, <out>\\Creature.blend and .glb reopened

<model> is a .blend, or a .py file with a build() function. The creature faces -Y with Z up.
Both commands take --budget (triangles, default 7000) and --size (picture pixels, default 800).
Blender runs on its own, headless; set the BLENDER environment variable to use another copy.
Exit code: 0 passed, 1 something failed, 2 the command was typed wrong.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
import os, shutil
BLENDER = os.environ.get('REI_BLENDER') or shutil.which('blender') or 'blender'   # set REI_BLENDER to blender.exe
CHECK_VIEWS = ('side', 'front', 'q_front', 'q_back')
TURNAROUND = CHECK_VIEWS + ('back', 'other_side', 'top', 'underside')
CLOSE_VIEWS = ('front', 'side', 'q_front')
TIMEOUT = {'check': 300, 'final': 900}          # seconds
REFERENCE_TYPES = ('.png', '.jpg', '.jpeg', '.webp')
TILE_HEIGHT = 480
NAMES_SHOWN = 12
PAPER, INK = (232, 232, 232), (30, 30, 30)
BACKDROP_GAP = 14           # a reference pixel further than this from the border colour is the creature


class StudioError(Exception):
    """a run that could not produce a report"""


# ---------------------------------------------------------------- running Blender

def tail(output, lines: int = 30) -> str:
    if isinstance(output, bytes):
        output = output.decode('utf-8', 'replace')
    return '\n'.join((output or '(no output)').strip().splitlines()[-lines:])


def studio_job(path: Path) -> bool:
    """was this job.json written by studio.py, so it may be replaced"""
    try:
        old = json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return False
    return isinstance(old, dict) and 'mode' in old and 'out' in old


def run_blender(job: dict, timeout: int) -> dict:
    out = Path(job['out'])
    out.mkdir(parents=True, exist_ok=True)
    job_file, report_file = out / 'job.json', out / 'report.json'
    if job_file.is_file() and not studio_job(job_file):
        raise StudioError(f'{job_file} is not a studio job (a tracing job?); give an output folder such as out/check')
    job_file.write_text(json.dumps(job, indent=1), encoding='utf-8')
    report_file.unlink(missing_ok=True)         # an old report must never pass for a new one
    blender = os.environ.get('BLENDER') or BLENDER
    command = [blender, '-b', '--factory-startup', '--python-exit-code', '1',
               '--python', str(HERE / 'studio_blender.py'), '--', str(job_file)]
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout,
                              encoding='utf-8', errors='replace', env=os.environ.copy(), check=False)
    except OSError as error:
        raise StudioError(f'could not start Blender at {blender} ({error}). Set BLENDER to blender.exe') from error
    except subprocess.TimeoutExpired as error:
        raise StudioError(f'Blender ran longer than {timeout} seconds. Last output:\n{tail(error.output)}') from error
    (out / 'blender_log.txt').write_text(done.stdout, encoding='utf-8')
    if done.returncode or 'STUDIO_BLENDER_OK' not in done.stdout or not report_file.is_file():
        raise StudioError(f'Blender failed (exit code {done.returncode}). Last output:\n{tail(done.stdout)}')
    return json.loads(report_file.read_text(encoding='utf-8'))


# ---------------------------------------------------------------- pictures

def read_picture(path: Path):
    """the picture as 8-bit blue, green, red, alpha, or None. Works with any folder name"""
    try:
        data = np.fromfile(path, np.uint8)
    except OSError:
        return None
    image = cv2.imdecode(data, cv2.IMREAD_UNCHANGED) if data.size else None
    if image is None:
        return None
    if image.dtype == np.uint16:
        image = (image // 257).astype(np.uint8)
    if image.ndim == 2:
        return cv2.cvtColor(image, cv2.COLOR_GRAY2BGRA)
    return image if image.shape[2] == 4 else cv2.cvtColor(image, cv2.COLOR_BGR2BGRA)


def write_picture(path: Path, image) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imencode('.png', image)[1].tofile(path)


def picture_problem(path: Path, since: float = 0.0):
    """why this rendered picture cannot be trusted, or None"""
    if not path.is_file():
        return 'missing'
    if path.stat().st_mtime < since - 2:
        return 'left over from an earlier run'
    image = read_picture(path)
    if image is None:
        return 'cannot be opened'
    seen = image[..., 3] > 8
    if seen.sum() < max(1, seen.size * .0005):
        return 'blank (nothing in it)'
    if np.percentile(image[..., :3][seen].max(axis=1), 99) < 16:
        return 'black'
    if not np.ptp(image.reshape(-1, 4), axis=0).any():
        return 'blank (one flat colour)'
    return None


def expected_pictures(job: dict, report: dict) -> list:
    """every picture this run owes, worked out here and not taken on Blender's word"""
    out = Path(job['out'])
    if job['mode'] == 'check':
        wanted = [out / 'views' / f'{v}.png' for v in job['views']]
    else:
        wanted = [out / folder / f'{v}.png' for folder in ('trim_before', 'trim_after', 'views') for v in TURNAROUND]
    shown = [label for label in job['close'] if label not in report.get('missing_close_ups', [])]
    return wanted + [out / 'close' / f'{label}_{v}.png' for label in shown for v in CLOSE_VIEWS]


def picture_failures(job: dict, report: dict, since: float) -> list:
    found = []
    for path in expected_pictures(job, report):
        problem = picture_problem(path, since)
        if problem:
            found.append(f'picture {path.parent.name}\\{path.name} is {problem}')
    return found


def compare_trim(out: Path) -> list:
    """for each view: (name, changed pixels, see-through pixels). See-through spots are marked in trim_diff"""
    results = []
    for view in TURNAROUND:
        before, after = (read_picture(out / f / f'{view}.png') for f in ('trim_before', 'trim_after'))
        if before is None or after is None or before.shape != after.shape:
            continue                                  # already reported as a bad picture
        changed = int((cv2.absdiff(before, after).max(axis=2) > 40).sum())
        gaps = (before[..., 3] > 200) & (after[..., 3] < 60)
        if gaps.any():
            marked = on_paper(after)
            spots = cv2.dilate(gaps.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
            marked[spots] = (0, 0, 255)
            write_picture(out / 'trim_diff' / f'{view}.png', marked)
        results.append((view, changed, int(gaps.sum())))
    return results


# ---------------------------------------------------------------- comparison sheet

def on_paper(image):
    """flatten transparency onto light gray"""
    alpha = image[..., 3:].astype(np.float32) / 255
    return (image[..., :3] * alpha + np.array(PAPER, np.float32) * (1 - alpha)).astype(np.uint8)


def cut_out(image):
    """crop to what is not transparent"""
    rows, columns = np.nonzero(image[..., 3] > 8)
    if not rows.size:
        return image
    return image[rows.min():rows.max() + 1, columns.min():columns.max() + 1]


def tile(image, title: str):
    """one picture at the shared height, with its title above it"""
    if image is None:
        picture = np.full((TILE_HEIGHT, TILE_HEIGHT, 3), PAPER, np.uint8)
        cv2.putText(picture, 'no usable picture', (110, TILE_HEIGHT // 2), cv2.FONT_HERSHEY_SIMPLEX, .8, INK, 2)
    else:
        flat = on_paper(cut_out(image))
        width = max(1, round(flat.shape[1] * TILE_HEIGHT / flat.shape[0]))
        method = cv2.INTER_AREA if flat.shape[0] > TILE_HEIGHT else cv2.INTER_CUBIC
        picture = cv2.resize(flat, (width, TILE_HEIGHT), interpolation=method)
    picture = pad(picture, max(picture.shape[1], 260) + 24, TILE_HEIGHT + 24)
    bar = np.full((40, picture.shape[1], 3), 255, np.uint8)
    cv2.putText(bar, title, (12, 28), cv2.FONT_HERSHEY_SIMPLEX, .8, INK, 2, cv2.LINE_AA)
    return np.vstack([bar, picture])


def pad(image, width: int, height: int):
    """centre a picture on a larger paper-coloured field"""
    extra_x, extra_y = width - image.shape[1], height - image.shape[0]
    return cv2.copyMakeBorder(image, extra_y // 2, extra_y - extra_y // 2, extra_x // 2, extra_x - extra_x // 2,
                              cv2.BORDER_CONSTANT, value=PAPER)


def find_reference(folder, view: str):
    if folder is None:
        return None
    return next((folder / f'{view}{e}' for e in REFERENCE_TYPES if (folder / f'{view}{e}').is_file()), None)


def check_views(reference) -> list:
    """the four check views, and the back too when there is a picture of the back to hold it against"""
    return list(CHECK_VIEWS) + (['back'] if find_reference(reference, 'back') else [])


def grid(blocks: list, across: int = 2):
    """equal cells with a border, `across` to a row; a short last row is padded with paper"""
    width = max(b.shape[1] for b in blocks) + 16
    height = max(b.shape[0] for b in blocks) + 16
    cells = [pad(b, width, height) for b in blocks]
    for cell in cells:
        cv2.rectangle(cell, (0, 0), (width - 1, height - 1), (120, 120, 120), 2)
    cells += [np.full(cells[0].shape, PAPER, np.uint8)] * (-len(cells) % across)
    return np.vstack([np.hstack(cells[i:i + across]) for i in range(0, len(cells), across)])


def make_close_sheet(out: Path, reference, labels: list) -> None:
    """each close-up's three views in a row, after the reference of the same name"""
    rows = []
    for label in labels:
        row = [tile(read_picture(out / 'close' / f'{label}_{v}.png'), f'{label} {v}: model') for v in CLOSE_VIEWS]
        source = find_reference(reference, label)
        if source:
            row.insert(0, tile(read_picture(source), f'{label}: reference'))
        rows.append(np.hstack(row))
    width = max(r.shape[1] for r in rows)
    write_picture(out / 'close.png', np.vstack([pad(r, width, r.shape[0]) for r in rows]))


def black_shape(image, mask):
    """the picture filled solid black where the creature is, white elsewhere"""
    flat = np.full(image.shape, 255, np.uint8)
    flat[mask] = (0, 0, 0, 255)
    return flat


def make_outlines(out: Path, reference, views: list) -> bool:
    """side, front and back filled black, reference beside model. True when something was drawn"""
    blocks = []
    for view in (v for v in views if v in ('side', 'front', 'back')):
        source = find_reference(reference, view)
        wanted = read_picture(source) if source else None
        shown = read_picture(out / 'views' / f'{view}.png')
        if wanted is None or shown is None:
            continue
        edge = np.concatenate([wanted[0], wanted[:, 0], wanted[:, -1]])[:, :3].astype(int)
        apart = np.abs(wanted[..., :3].astype(int) - np.median(edge, axis=0)).max(axis=2) > BACKDROP_GAP
        blocks.append(np.hstack([tile(black_shape(wanted, apart & (wanted[..., 3] > 8)), f'{view}: reference'),
                                 tile(black_shape(shown, shown[..., 3] > 8), f'{view}: model')]))
    if blocks:
        write_picture(out / 'outlines.png', grid(blocks))
    return bool(blocks)


def make_sheet(out: Path, reference, views: list) -> tuple:
    """the check views, two to a row, each beside its reference when there is one"""
    blocks, failures, matched = [], [], []
    for view in views:
        pair = [tile(read_picture(out / 'views' / f'{view}.png'), f'{view}: model')]
        source = find_reference(reference, view)
        if source:
            picture = read_picture(source)
            if picture is None:
                failures.append(f'reference {source.name} cannot be opened')
            else:
                matched.append(view)
            pair.insert(0, tile(picture, f'{view}: reference'))
        blocks.append(np.hstack(pair))
    write_picture(out / 'sheet.png', grid(blocks))
    return matched, failures


def measured_lines(out: Path, args: argparse.Namespace) -> tuple:
    """the outline differences in numbers (measure.py). Reported, not judged"""
    import measure                                  # measure.py builds on this module, so it is loaded here
    try:
        found = measure.run(out, args.ref, args.parts, args.skip)
    except (OSError, ValueError) as error:
        return [], [f'measuring: {error}']
    return ['measured against the reference:'] + found + [f"differences drawn: {out / 'measure.png'}"], []


# ---------------------------------------------------------------- judging and reporting

def listed(names: list) -> str:
    """a readable list: the first few names, then how many more"""
    more = len(names) - NAMES_SHOWN
    return ', '.join(names[:NAMES_SHOWN]) + (f' and {more} more (all in report.json)' if more > 0 else '')


def judge(report: dict, mode: str, budget: int) -> list:
    """failures that come from the meshes and the export"""
    failures = []
    count = report['after_trim']['triangles'] if mode == 'final' else report['triangles']
    if count > budget:
        note = '' if mode == 'final' else ' (counted before hidden surfaces are removed)'
        failures.append(f'over budget: {count} triangles, limit {budget}{note}')
    for key, meaning in (('open_parts', 'open parts (holes in the surface)'),
                         ('loose_parts', 'loose parts (not touching the creature)')):
        if report[key]:
            failures.append(f'{meaning}, {len(report[key])}: {listed(report[key])}')
    if report.get('missing_close_ups'):
        failures.append(f"missing close-ups, no part names match: {', '.join(report['missing_close_ups'])}")
    if mode == 'final':
        reopened = report['reopened_glb']['triangles']
        if reopened != report['after_trim']['triangles']:
            failures.append(f"reopened .glb has {reopened} triangles, model has {report['after_trim']['triangles']}")
    return failures


def cover_lines(covered: dict) -> list:
    """what hides the parts that must stay clear. Reported, not judged"""
    lines = []
    for stem, result in covered.items():
        if result.get('missing'):
            lines.append(f"keep clear '{stem}': WARNING, no part name starts with this, nothing was checked")
            continue
        lines.append(f"keep clear '{stem}' ({', '.join(result['parts'])}):")
        for view, found in result['views'].items():
            each = [f"{part} {v['covered_share']:.0%}" + (f" by {', '.join(v['by'])}" if v['by'] else '')
                    for part, v in found['each'].items()]
            lines.append(f"  {view:<14} " + '; '.join(each))
    return lines


def summary(report: dict) -> list:
    groups = ', '.join(f'{k} {v}' for k, v in sorted(report['triangles_by_group'].items(), key=lambda g: -g[1]))
    lines = [f"parts {report['parts']}, triangles {report['triangles']}, lowest point {report['lowest_point']}",
             f'triangles by group: {groups}']
    if report['not_meshes']:
        lines.append(f"WARNING, left out because they are not meshes: {', '.join(report['not_meshes'])}")
    return lines + cover_lines(report['covered'])


def final_lines(report: dict, trim: list) -> list:
    glb, after = report['reopened_glb'], report['after_trim']
    lines = [f"hidden surfaces removed: {report['hidden_removed']} triangles, now {after['triangles']} "
             f"in {after['parts']} parts",
             'trim comparison (changed / see-through pixels): '
             + ', '.join(f'{v} {c}/{g}' for v, c, g in trim),
             f"reopened .glb: {glb['triangles']} triangles, {glb['materials']} materials"]
    if glb['untextured']:
        lines.append(f"materials without a picture texture in the .glb: {', '.join(glb['untextured'])}")
    return lines


# ---------------------------------------------------------------- command line

def positive(text: str) -> int:
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError('must be above 0')
    return value


def close_spec(text: str) -> tuple:
    label, _, stems = text.partition('=')
    names = [s.strip() for s in stems.split(',') if s.strip()]
    if not re.fullmatch(r'[A-Za-z0-9_-]+', label) or not names:
        raise argparse.ArgumentTypeError('use label=name start,name start  (for example head=skull,jaw)')
    return label, names


def file_name(text: str) -> str:
    if not re.fullmatch(r'[A-Za-z0-9_ -]+', text) or not text.strip():
        raise argparse.ArgumentTypeError('use letters, numbers, spaces, - and _ only')
    return text


def parse(argv: list) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog='studio.py', description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='mode', required=True)
    for mode in ('check', 'final'):
        sub = commands.add_parser(mode)
        sub.add_argument('model', type=Path)
        sub.add_argument('out', type=Path)
        sub.add_argument('--budget', type=positive, default=7000)
        sub.add_argument('--size', type=positive, default=800)
        sub.add_argument('--keep-clear', action='append', default=[], metavar='NAME START')
    commands.choices['check'].add_argument('--ref', type=Path, help='folder of reference crops named by view')
    commands.choices['check'].add_argument('--colour', action='store_true')
    commands.choices['check'].add_argument('--parts', type=Path, help='traced parts job: names what differs')
    commands.choices['check'].add_argument('--skip', action='append', default=[], metavar='PART',
                                           help='a traced part not to judge yet')
    commands.choices['final'].add_argument('--name', type=file_name, required=True)
    for sub in commands.choices.values():
        sub.add_argument('--close', action='append', type=close_spec, default=[])
    args = parser.parse_args(argv)
    if not args.model.is_file() or args.model.suffix.lower() not in ('.blend', '.py'):
        parser.error(f'model must be an existing .blend or .py file: {args.model}')
    if args.mode == 'check' and args.ref and not args.ref.is_dir():
        parser.error(f'reference folder not found: {args.ref}')
    return args


def make_job(args: argparse.Namespace) -> dict:
    stems = [s.strip() for item in args.keep_clear for s in item.split(',') if s.strip()]
    return {'mode': args.mode, 'model': str(args.model.resolve()), 'out': str(args.out.resolve()),
            'size': args.size, 'colour': getattr(args, 'colour', False), 'keep_clear': stems,
            'close': dict(getattr(args, 'close', [])), 'name': getattr(args, 'name', ''),
            'views': check_views(getattr(args, 'ref', None)),
            'flat': [v for v in ('side', 'front', 'back') if find_reference(getattr(args, 'ref', None), v)]}


def studio(args: argparse.Namespace) -> tuple:
    """run one command. Returns the lines to show and the failures"""
    started = time.time()
    job = make_job(args)
    out = Path(job['out'])
    report = run_blender(job, TIMEOUT[args.mode])
    failures = judge(report, args.mode, args.budget) + picture_failures(job, report, started)
    lines = summary(report)
    if args.mode == 'check':
        matched, bad = make_sheet(out, args.ref, job['views'])
        failures += bad
        if args.ref:
            lines.append(f"references shown: {', '.join(matched) or 'NONE, name them side, front, q_front, q_back'}")
        problem = picture_problem(out / 'sheet.png', started)
        failures += [f'sheet.png is {problem}'] if problem else []
        lines.append(f"look at: {out / 'sheet.png'}")
        shown = [label for label in job['close'] if label not in report['missing_close_ups']]
        if shown:
            make_close_sheet(out, args.ref, shown)
            lines.append(f"close-ups: {out / 'close.png'}")
        if args.ref and make_outlines(out, args.ref, job['views']):
            lines.append(f"black outlines: {out / 'outlines.png'}")
        if job['flat']:
            measured, bad = measured_lines(out, args)
            lines += measured
            failures += bad
    else:
        trim = compare_trim(out)
        failures += [f'see-through after trimming: {v}, {g} pixels (see trim_diff)' for v, _, g in trim if g]
        lines += final_lines(report, trim) + [f'files in: {out}']
    return lines, failures


def main(argv: list) -> int:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')      # a part name or path the console cannot show must not crash
    args = parse(argv)
    started = time.time()
    try:
        lines, failures = studio(args)
    except StudioError as error:
        lines, failures = [], [str(error)]
    print('\n'.join(lines + [f'FAIL: {f}' for f in failures]))
    print(f"{'FAILED' if failures else 'PASSED'} in {time.time() - started:.1f} seconds")
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
