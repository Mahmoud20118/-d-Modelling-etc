"""Look at the reference closely, and compare the model with it. Run with the system Python (Pillow, numpy).

    python reference.py grid <views.json> <out folder>
    python reference.py compare <views.json> <render folder> <out.jpg> <view> [<view> ...]

views.json:
    {"sheet": "ref/sheet.png", "background": [167, 166, 171], "ground_row": 575,
     "views": {"side": [x0, y0, x1, y1, scale]},
     "drawing": {"file": "ref/owner_lines.png", "scale": 1.0, "offset": [0, 0]}}

Paths are relative to views.json. For `compare`, render each view to <render folder>/<view>.png with a
transparent background, framed exactly like its crop and `scale` times its size.
`drawing` is optional: the owner's red lines, where sheet pixel = drawing pixel * scale + offset. Its red
pixels are laid over the model, so check the result lines up before trusting it. Red parts of the
creature itself are picked up too.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

PAPER = (238, 239, 242)
RED = (235, 15, 20)


def beside(config_path, name):
    return os.path.join(os.path.dirname(os.path.abspath(config_path)), name)


def load(path):
    with open(path, encoding='utf-8') as f:
        config = json.load(f)
    if 'drawing' in config:
        config['drawing']['file'] = beside(path, config['drawing']['file'])
    return config, Image.open(beside(path, config['sheet'])).convert('RGB')


def crop(sheet, box):
    x0, y0, x1, y1, scale = box
    return sheet.crop((x0, y0, x1, y1)).resize((round((x1 - x0) * scale), round((y1 - y0) * scale)), Image.BICUBIC)


def grid(config, sheet, out, step=20):
    """enlarged crops with lines labelled in original sheet pixels, for reading off coordinates"""
    os.makedirs(out, exist_ok=True)
    for name, box in config['views'].items():
        x0, y0, x1, y1, scale = box
        image = crop(sheet, box)
        pen = ImageDraw.Draw(image)
        for x in range((x0 // step + 1) * step, x1, step):
            pen.line([((x - x0) * scale, 0), ((x - x0) * scale, image.height)], fill=(120, 120, 128))
            pen.text(((x - x0) * scale + 2, 2), str(x), fill=(0, 0, 0))
        for y in range((y0 // step + 1) * step, y1, step):
            pen.line([(0, (y - y0) * scale), (image.width, (y - y0) * scale)], fill=(120, 120, 128))
            pen.text((2, (y - y0) * scale + 2), str(y), fill=(0, 0, 0))
        image.save(os.path.join(out, f'grid_{name}.png'))
        print('grid', name, image.size)


def edge(mask):
    inner = mask.copy()
    for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
        inner &= np.roll(mask, step, axis=axis)
    line = mask & ~inner
    for axis in (0, 1):
        line |= np.roll(line, 1, axis=axis)
    return line


def with_drawing(model, drawing, box):
    """the owner's red pixels laid over the model render for this view"""
    source = np.array(Image.open(drawing['file']).convert('RGB')).astype(int)
    red = (source[..., 0] > 175) & (source[..., 1] < 75) & (source[..., 2] < 75)
    x0, y0, _, _, scale = box
    k, (dx, dy) = drawing.get('scale', 1.0), drawing.get('offset', (0, 0))
    out = model.copy()
    pen = ImageDraw.Draw(out)
    radius = max(k * scale / 2, 1)
    for y, x in zip(*np.nonzero(red)):
        px, py = ((x + .5) * k + dx - x0) * scale, ((y + .5) * k + dy - y0) * scale      # pixel centre, not corner
        if 0 <= px < out.width and 0 <= py < out.height:
            pen.ellipse((px - radius, py - radius, px + radius, py + radius), fill=RED)
    return out


def labelled(image, text):
    out = Image.new('RGB', (image.width, image.height + 24), PAPER)
    out.paste(image, (0, 24))
    ImageDraw.Draw(out).text((8, 6), text, fill=(20, 20, 26))
    return out


def row_for(config, sheet, renders, view):
    """reference | model | model edge on the reference (| model + drawing), plus a rough overlap score"""
    box = config['views'][view]
    ref = crop(sheet, box)
    rgba = Image.open(os.path.join(renders, view + '.png')).convert('RGBA')
    if rgba.size != ref.size:
        raise SystemExit(f'size mismatch for {view}: model {rgba.size}, crop {ref.size}')
    background = tuple(config['background'])
    base = Image.new('RGBA', rgba.size, background + (255,))
    base.alpha_composite(rgba)
    model = base.convert('RGB')
    model_mask = np.array(rgba)[..., 3] > 127
    pixels = np.array(ref).astype(int)
    tint = max(background) - min(background)                    # a coloured backdrop is not itself creature
    ref_mask = (np.abs(pixels - np.array(background)).max(axis=2) > 17) | (
        pixels.max(axis=2) - pixels.min(axis=2) > 24 + tint)
    overlay = np.array(ref)
    overlay[edge(model_mask)] = (0, 255, 70)
    a, b = ref_mask, model_mask
    if 'ground_row' in config:                                   # leave the ground shadow out of the score
        cut = int((config['ground_row'] + .5 - box[1]) * box[4])
        if 0 < cut < a.shape[0]:
            a, b = a[:cut], b[:cut]
    score = (a & b).sum() / max((a | b).sum(), 1)
    cells = [labelled(ref, 'Reference - ' + view), labelled(model, 'Model - ' + view),
             labelled(Image.fromarray(overlay), 'Model edge (green) on reference')]
    if 'drawing' in config:
        cells.append(labelled(with_drawing(model, config['drawing'], box), 'Model + owner drawing'))
    return cells, score


def compare(config, sheet, renders, out, views):
    rows = []
    for view in views:
        cells, score = row_for(config, sheet, renders, view)
        print(f'silhouette overlap {view}: {score:.3f}')
        row = Image.new('RGB', (sum(c.width + 12 for c in cells) - 12, cells[0].height), PAPER)
        x = 0
        for cell in cells:
            row.paste(cell, (x, 0))
            x += cell.width + 12
        rows.append(row)
    page = Image.new('RGB', (max(r.width for r in rows), sum(r.height + 12 for r in rows)), PAPER)
    y = 0
    for row in rows:
        page.paste(row, (0, y))
        y += row.height + 12
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    page.save(out, quality=92)
    print('saved', out, page.size)


def main(argv):
    if len(argv) >= 3 and argv[0] == 'grid':
        grid(*load(argv[1]), argv[2])
    elif len(argv) >= 5 and argv[0] == 'compare':
        compare(*load(argv[1]), argv[2], argv[3], argv[4:])
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
