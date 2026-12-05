"""One command to start a creature and one to check it (system Python).

  python creature.py new <folder> --name Fox --picture sheet.png    starter model, job files, reference copy
  python creature.py check <folder>                                  4 pictures, mesh checks, eyes, depth
  python creature.py final <folder>                                  the same, plus export and part-tracing gate
  python creature.py status <folder>                                 which stages are done and which are MISSING

check and final refuse to run until the trace set exists; final also fails when no pieces were traced.

Every run adds a line to <folder>/times.txt. Exit code: 0 passed, 1 something failed, 2 typed wrong.
"""
import argparse
import ast
import builtins
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EYE_LIMIT = {'front': .05}        # most of an eye that may be hidden in a view
EYE_LIMIT_ELSE = .15
EYE_MATCH = .1                    # most that left and right eyes may differ, as a share of their size
SIDE = re.compile(r'[ _.]([LRlr])$')
NAME = re.compile(r'[A-Za-z0-9_ -]+')   # what studio.py final --name accepts
TIMEOUT = 1000                    # seconds for one tool

MODEL = '''"""{name}. Replace these starter shapes with the creature.

Points are (x, u, v) in reference pixels: x from the centre line, u side-view column (nose left),
v image row (ground 995). The creature faces -Y. Keep eye parts named "eye ...".
"""
import sys

sys.path.insert(0, r'{kit}')
import kit  # noqa: E402

BODY, HEAD = '01 body', '02 head'


def box(x0, x1, u0, u1, v0, v1):
    return [(x, u, v) for x in (x0, x1) for u in (u0, u1) for v in (v0, v1)]


def finish():
    kit.clean_up()
    kit.stud_uvs()


def build():
    kit.hull('torso', box(-60, 60, 640, 860, 800, 900), 'orange', BODY)
    kit.hull('head', box(-45, 45, 580, 650, 740, 830), 'orange', HEAD)
    kit.hull('eye', box(15, 35, 572, 581, 765, 780), 'cyan', HEAD, both=True)
    for name, front in (('fore leg', 650), ('hind leg', 810)):
        kit.hull(name, box(25, 55, front, front + 40, 890, 995), 'orange', BODY, both=True)
    finish()
'''


class CreatureError(Exception):
    """something that stops the command before the checks run"""


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=1), encoding='utf-8')


def new(folder: Path, name: str, picture: Path) -> int:
    if (folder / 'creature.json').exists() or (folder / 'model.py').exists():
        raise CreatureError(f'{folder} already holds a creature; nothing was changed')
    if not picture.is_file():
        raise CreatureError(f'no picture at {picture}')
    if not NAME.fullmatch(name) or not name.strip():
        raise CreatureError(f'name {name!r}: use letters, numbers, spaces, - and _ only (final saves files under it)')
    (folder / 'ref').mkdir(parents=True, exist_ok=True)
    copy = f'ref/sheet{picture.suffix.lower()}'
    if picture.resolve() != (folder / copy).resolve():   # the picture may already be in place
        shutil.copy2(picture, folder / copy)
    write_json(folder / 'creature.json', {'name': name})
    write_json(folder / 'job.json', {'picture': copy, 'edge': 'backdrop', 'views': {}})
    write_json(folder / 'parts_job.json', {'picture': copy, 'views': {}, 'skip': {}})
    write_json(folder / 'depth_job.json', {
        'pieces': 'pieces.json', 'front': 'front', 'side': 'side', 'side_faces': 'left', 'front_picture': copy,
        'front_anchor': 'nose', 'back_anchor': 'ear', 'features': {}, 'in_front_of': []})
    (folder / 'model.py').write_text(MODEL.format(name=name, kit=HERE), encoding='utf-8')
    print(f'started {name} in {folder}\nnext: mark the views in job.json, then trace_set.py crops and draw')
    return 0


def tool(script: str, *arguments) -> tuple:
    command = [sys.executable, str(HERE / script), *map(str, arguments)]
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=TIMEOUT,
                              encoding='utf-8', errors='replace', check=False,
                              env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1'})
    except subprocess.TimeoutExpired:
        return False, f'{script} ran longer than {TIMEOUT} seconds'
    return done.returncode == 0, done.stdout.strip()


def eye_problems(report_file: Path) -> list:
    try:
        eyes = json.loads(report_file.read_text(encoding='utf-8'))['covered']['eye']
    except (OSError, ValueError, KeyError):
        return ['no eye report; see the mesh check above']
    if eyes.get('missing'):
        return ['no part name starts with "eye"']
    return [f'{view}: {data["covered_share"]:.0%} hidden by {", ".join(data["by"])}'
            for view, data in eyes['views'].items()
            if data['covered_share'] > EYE_LIMIT.get(view, EYE_LIMIT_ELSE)]


def defined_names(tree: ast.Module) -> set:
    """every name a module makes at its top level"""
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            found.update((a.asname or a.name).split('.')[0] for a in node.names)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            found.add(node.id)
        elif isinstance(node, ast.arg):
            found.add(node.arg)
        elif isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and node.name:
            found.add(node.name)                              # except E as name, case [name, *name]
        elif isinstance(node, ast.MatchMapping) and node.rest:
            found.add(node.rest)
    return found


def script_problems(model: Path) -> list:
    """mistakes that can be seen without starting Blender: bad syntax, unknown names, unknown kit tools"""
    try:
        tree = ast.parse(model.read_text(encoding='utf-8-sig'))     # Notepad and PowerShell 5 add a BOM
        compile(tree, str(model), 'exec')
    except (SyntaxError, ValueError) as error:
        return [f'line {getattr(error, "lineno", "?")}: {getattr(error, "msg", error)}']
    except OSError as error:
        return [f'cannot read {model}: {error}']
    if any(isinstance(n, ast.ImportFrom) and any(a.name == '*' for a in n.names) for n in ast.walk(tree)):
        return []                                             # a star import hides which names exist
    known = defined_names(tree) | set(dir(builtins)) | {'__file__', '__name__', '__doc__'}
    modules = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                source = HERE / f'{alias.name}.py'
                if source.is_file():
                    modules[alias.asname or alias.name] = defined_names(
                        ast.parse(source.read_text(encoding='utf-8-sig')))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load) and node.id not in known:
            found.append(f'line {node.lineno}: unknown name {node.id}')
        elif (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in modules
              and isinstance(node.ctx, ast.Load) and node.attr not in modules[node.value.id]
              and not (node.attr.startswith('__') and node.attr.endswith('__'))):   # kit.__file__ exists
            found.append(f'line {node.lineno}: {node.value.id}.{node.attr} does not exist')
    return found


def unmatched_eyes(report_file: Path) -> tuple:
    """(result, detail): left and right eyes must have the same size, height and depth"""
    try:
        boxes = json.loads(report_file.read_text(encoding='utf-8'))['covered']['eye']['boxes']
    except (OSError, ValueError, KeyError):
        return 'SKIP', 'no eye report'
    pairs = {}
    for name, box in boxes.items():
        side = SIDE.search(name)
        if side:
            pairs.setdefault(name[:side.start()], {})[side.group(1).upper()] = box
    whole = {stem: sides for stem, sides in pairs.items() if len(sides) == 2}
    if not whole:
        return 'SKIP', 'no left and right eye pair (names ending L and R)'
    found = []
    for stem, sides in whole.items():
        (low_l, high_l), (low_r, high_r) = sides['L'], sides['R']
        for axis, word in enumerate(('width', 'depth', 'height')):
            size_l, size_r = high_l[axis] - low_l[axis], high_r[axis] - low_r[axis]
            allowed = max(size_l, size_r) * EYE_MATCH
            if abs(size_l - size_r) > allowed:
                found.append(f'{stem}: {word} differs, left {size_l:.3f} and right {size_r:.3f}')
            elif axis and abs((low_l[axis] + high_l[axis]) - (low_r[axis] + high_r[axis])) / 2 > allowed:
                found.append(f'{stem}: left and right sit at different {"depths" if axis == 1 else "heights"}')
    return ('FAIL' if found else 'PASS'), '\n'.join(found)


def read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding='utf-8-sig'))      # a hand-edited file may start with a BOM
    except (OSError, ValueError):
        return {}


def tracing_problems(folder: Path) -> list:
    """what is still missing from the trace set; nothing is built or checked until this list is empty"""
    views = read_json(folder / 'job.json').get('views') or {}
    found = []
    if len(views) < 2:
        found.append('job.json needs at least the side and front views')
    bare = [name for name, view in views.items() if not view.get('body')]
    if bare:
        found.append(f'no body outline marked for: {", ".join(bare)}')
    missing = [n for n in ('1_silhouette.png', 'trace_points.json') if not (folder / n).is_file()]
    if missing:
        found.append(f'not drawn yet: {", ".join(missing)}')
    if found:
        found.append('run midline.py job.json, trace_set.py crops job.json, mark the views, trace_set.py draw '
                     'job.json, then show the owner and wait')
    return found


def traced_pieces(folder: Path) -> int:
    return len(read_json(folder / 'pieces.json').get('pieces') or [])


def status(folder: Path) -> int:
    """which stages have left their files behind; for the owner to check a builder"""
    stages = [('trace set', not tracing_problems(folder)),
              ('gray body or later check', (folder / 'out' / 'check' / 'report.json').is_file()),
              ('part tracing', traced_pieces(folder) > 0),
              ('depth features', bool(read_json(folder / 'depth_job.json').get('features'))),
              ('final', (folder / 'out' / 'final' / 'report.json').is_file())]
    for name, done in stages:
        print(f'{"done" if done else "MISSING":8} {name}')
    return 0 if all(done for _, done in stages) else 1


def gates(folder: Path, mode: str) -> list:
    """(name, 'PASS' | 'FAIL' | 'SKIP', detail) for every gate"""
    name = read_json(folder / 'creature.json').get('name') or ''
    model, out = folder / 'model.py', folder / 'out' / mode
    problems = tracing_problems(folder)
    if problems:
        return [('tracing', 'FAIL', '\n'.join(problems))]     # no tracing, no model
    problems = script_problems(model)
    if problems:
        return [('script', 'FAIL', '\n'.join(problems))]      # no point starting Blender
    options = ['--keep-clear', 'eye']
    if mode == 'final':
        options += ['--name', name]
    else:
        options += ['--colour']
        if (folder / 'ref' / 'views').is_dir():
            options += ['--ref', folder / 'ref' / 'views']
    (out / 'report.json').unlink(missing_ok=True)             # an old report must never pass for a new one
    started = time.time()
    passed, text = tool('studio.py', mode, model, out, *options)
    found = [('meshes, budget and pictures', 'PASS' if passed else 'FAIL', text)]
    problems = eye_problems(out / 'report.json')
    found.append(('eyes', 'FAIL' if problems else 'PASS', '\n'.join(problems)))
    found.append(('matching eyes', *unmatched_eyes(out / 'report.json')))
    depth_job = folder / 'depth_job.json'
    if read_json(depth_job).get('features'):
        passed, text = tool('depth.py', depth_job, model, '--out', folder / 'out' / 'depth')
        found.append(('depth', 'PASS' if passed else 'FAIL', text))
    else:
        found.append(('depth', 'SKIP', 'no features listed in depth_job.json'))
    if mode == 'final':
        glb = out / f'{name}.glb'
        if traced_pieces(folder) and not (glb.is_file() and glb.stat().st_mtime >= started - 2):
            found.append(('part tracing', 'FAIL', f'no new {glb.name} from this run; see the mesh check above'))
        elif traced_pieces(folder):
            passed, text = tool('part_trace.py', 'gate', folder / 'parts_job.json', glb)
            found.append(('part tracing', 'PASS' if passed else 'FAIL', text))
        else:
            found.append(('part tracing', 'FAIL', 'nothing traced: run part_trace.py crops and trace on parts_job.json'))
    return found


def check(folder: Path, mode: str) -> int:
    if not (folder / 'creature.json').is_file():
        raise CreatureError(f'{folder} was not started; use: python creature.py new <folder> --name ... --picture ...')
    started = time.time()
    found = gates(folder, mode)
    failed = [name for name, result, _ in found if result == 'FAIL']
    for name, result, detail in found:
        if detail and result != 'PASS':
            print(f'--- {name}\n{detail}')
    for name, result, _ in found:
        print(f'{result:5} {name}')
    seconds = time.time() - started
    print(f'pictures: {folder / "out" / mode}   ({seconds:.0f} s)')
    with open(folder / 'times.txt', 'a', encoding='utf-8') as log:
        log.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {mode} {seconds:.0f}s '
                  f'{"failed: " + ", ".join(failed) if failed else "passed"}\n')
    return 1 if failed else 0


def main(argv: list) -> int:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')      # a part name or path the console cannot show must not crash
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='mode', required=True)
    for mode in ('new', 'check', 'final', 'status'):
        sub = commands.add_parser(mode)
        sub.add_argument('folder', type=Path)
        if mode == 'new':
            sub.add_argument('--name', required=True)
            sub.add_argument('--picture', type=Path, required=True)
    try:
        arguments = parser.parse_args(argv)
    except SystemExit as stop:
        return int(stop.code or 0)
    try:
        folder = arguments.folder.resolve()
        if arguments.mode == 'new':
            return new(folder, arguments.name, arguments.picture)
        if arguments.mode == 'status':
            return status(folder)
        return check(folder, arguments.mode)
    except CreatureError as error:
        print('FAIL:', error)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
