"""One command for a whole model check: runs the studio in headless Blender, keeps the long output in a log,
and prints only the deciding numbers plus the path of one small comparison picture.

    python quick.py <model folder>                      check (budget 7700 before trim)
    python quick.py <model folder> --final Name         final check and export
    anything after -- is passed to studio.py unchanged

    python quick.py <model folder> --pair "face front=171,110,351,240=out/step/close/head_front.png" ...
        no render: puts each box of <folder>/ref/sheet.png beside a picture already rendered, in out/pairs.png,
        to judge inner shapes (face, ornaments, fur) that outline numbers cannot
"""
import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

KIT = Path(__file__).resolve().parent
VIEWS = ('side', 'front', 'q_front', 'back')
PICTURE_TYPES = ('.png', '.jpg', '.jpeg', '.webp')   # the same reference types studio.py reads
SHEET_WIDTH, CELL = 900, 218
CHECK_BUDGET, RENDER_SIZE, TIME_LIMIT = '7700', '480', 960   # above studio.py's own 900 s limit for final
PAIR, BACKDROP = (560, 460), (232, 232, 232)      # one cell of a --pair row, and the colour behind renders
ONE_THREAD = {'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1', 'PYTHONDONTWRITEBYTECODE': '1',
              'PYTHONIOENCODING': 'utf-8'}


def summarise(log: str) -> list:
    """the few lines that decide what to do next"""
    kept = [line for line in log.splitlines() if re.match(r'(FAIL|PASS)', line)]
    before = re.search(r'^parts \d+, triangles (\d+)', log, re.M)
    after = re.search(r'hidden surfaces removed: .*now (\d+)', log)
    if before:
        kept.append(f'triangles {before[1]}' + (f', after trim {after[1]}' if after else ''))
    hidden = [int(n) for line in log.splitlines() if ' eye ' in line for n in re.findall(r'(\d+)% by', line)]
    if hidden:
        kept.append(f'eyes hidden at most {max(hidden)}%')
    overlap = re.findall(r'^(\w+): outlines overlap (\d+)%', log, re.M)
    if overlap:
        kept.append('outline match: ' + ', '.join(f'{view} {share}%' for view, share in overlap))
    return kept or ['no result: read the log']


def command(folder: Path, out: Path, final: str, extra: list) -> list:
    base = [sys.executable, str(KIT / 'studio.py'), 'final' if final else 'check', str(folder / 'model.py'),
            str(out), '--keep-clear', 'eye', '--size', RENDER_SIZE]
    if final:
        return base + ['--name', final] + extra
    base += ['--colour', '--budget', CHECK_BUDGET]
    for flag, path in (('--ref', folder / 'ref'), ('--parts', folder / 'lines_job.json')):
        if path.exists():
            base += [flag, str(path)]
    return base + extra


def picture_of(folder: Path, stem: str) -> Path:
    """folder/stem with whichever picture type is there; the .png name when none is"""
    return next((folder / f'{stem}{e}' for e in PICTURE_TYPES if (folder / f'{stem}{e}').is_file()),
                folder / f'{stem}.png')


def sheet(folder: Path, out: Path, since: float = 0.0):
    """reference above model, one column per view; renders older than `since` are left out"""
    from PIL import Image, ImageDraw

    columns = [v for v in VIEWS if (out / 'views' / f'{v}.png').exists()
               and (out / 'views' / f'{v}.png').stat().st_mtime >= since - 2]
    if not columns:
        return None
    page = Image.new('RGB', (SHEET_WIDTH, CELL * 2 + 24), (40, 40, 44))
    draw = ImageDraw.Draw(page)
    for i, view in enumerate(columns):
        x = 4 + i * (CELL + 6)
        draw.text((x, 6), view, fill='white')
        for row, path in enumerate((picture_of(folder / 'ref', view), out / 'views' / f'{view}.png')):
            if path.exists():
                picture = Image.open(path).convert('RGB')
                picture.thumbnail((CELL, CELL))
                page.paste(picture, (x, 22 + row * CELL))
    target = out / 'quick.png'
    page.save(target)
    return target


def pairs(folder: Path, specs: list) -> Path:
    """one row per "name=left,top,right,bottom=picture": the reference box beside that picture"""
    from PIL import Image, ImageDraw

    def fitted(picture):
        share = min(PAIR[0] / picture.width, PAIR[1] / picture.height)
        picture = picture.resize((round(picture.width * share), round(picture.height * share)), Image.LANCZOS)
        cell = Image.new('RGB', PAIR, BACKDROP)
        cell.paste(picture, ((PAIR[0] - picture.width) // 2, (PAIR[1] - picture.height) // 2))
        return cell

    reference = Image.open(picture_of(folder / 'ref', 'sheet')).convert('RGB')
    row = PAIR[1] + 24
    page = Image.new('RGB', (PAIR[0] * 2 + 10, row * len(specs)), (80, 80, 84))
    draw = ImageDraw.Draw(page)
    for i, spec in enumerate(specs):
        try:
            name, numbers, path = spec.split('=', 2)
            left, top, right, bottom = (int(n) for n in numbers.split(','))
            if not (0 <= left < right <= reference.width and 0 <= top < bottom <= reference.height):
                raise ValueError('the box does not fit the sheet')
            render = Image.open(folder / path).convert('RGBA')
        except (ValueError, OSError) as error:
            raise ValueError(f'bad --pair "{spec}" (name=left,top,right,bottom=picture): {error}') from error
        flat = Image.new('RGBA', render.size, BACKDROP + (255,))
        flat.alpha_composite(render)
        draw.rectangle((0, i * row, page.width, i * row + 23), fill='white')
        draw.text((8, i * row + 6), f'{name}: reference', fill='black')
        draw.text((PAIR[0] + 18, i * row + 6), f'{name}: model', fill='black')
        page.paste(fitted(reference.crop((left, top, right, bottom))), (0, i * row + 24))
        page.paste(fitted(flat.convert('RGB')), (PAIR[0] + 10, i * row + 24))
    target = folder / 'out' / 'pairs.png'
    target.parent.mkdir(parents=True, exist_ok=True)
    page.save(target)
    return target


def studio_output(text) -> str:
    """what a stopped run printed; Python hands it over as bytes after a timeout"""
    return text.decode('utf-8', 'replace') if isinstance(text, bytes) else (text or '')


def main(argv: list = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')      # a part name or path the console cannot show must not crash
    extra = argv[argv.index('--') + 1:] if '--' in argv else []
    argv = argv[:argv.index('--')] if '--' in argv else argv
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--final', metavar='NAME', help='export under this name')
    parser.add_argument('--pair', action='append', metavar='NAME=BOX=PICTURE', help='reference beside a render')
    args = parser.parse_args(argv)
    folder = args.folder.resolve()
    if args.pair:
        try:
            print(f'picture: {pairs(folder, args.pair)}')
        except (ValueError, OSError) as error:
            print('FAIL:', error)
            return 1
        return 0
    if not (folder / 'model.py').is_file():
        parser.error(f'no model.py in {folder}')
    out = folder / 'out' / ('quick_final' if args.final else 'quick_check')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'quick.png').unlink(missing_ok=True)
    started = time.time()
    try:
        run = subprocess.run(command(folder, out, args.final, extra), cwd=KIT, env={**os.environ, **ONE_THREAD},
                             capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=TIME_LIMIT)
    except subprocess.TimeoutExpired as error:
        log = studio_output(error.stdout) + studio_output(error.stderr)
        (out / 'quick_log.txt').write_text(log, encoding='utf-8')
        print(f'FAIL: studio.py ran longer than {TIME_LIMIT} seconds\nlog: {out / "quick_log.txt"}')
        return 1
    log = run.stdout + run.stderr
    (out / 'quick_log.txt').write_text(log, encoding='utf-8')
    print('\n'.join(summarise(log)))
    if 'Blender failed' in log:
        print('renderer stopped: check free memory, retry once, then ask the owner to close large apps')
    else:
        picture = sheet(folder, out, started)
        if picture:
            print(f'picture: {picture}')
    print(f'log: {out / "quick_log.txt"}')
    return run.returncode


if __name__ == '__main__':
    raise SystemExit(main())
