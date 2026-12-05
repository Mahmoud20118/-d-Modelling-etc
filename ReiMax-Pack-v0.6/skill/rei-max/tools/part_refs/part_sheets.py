"""Cut the reference sheet into one sheet per body part (owner idea 2026-12-04): each part gets its front, side and back
crops side by side at the same zoom, with a labelled grid in SHEET px, so the part is measured and checked alone.
Usage: python build/part_sheets.py   (writes trace/parts/<part>.png)"""
from PIL import Image, ImageDraw

ZOOM, STEP = 3, 10
# part -> (front box, side box, back box) in sheet px (x0, y0, x1, y1); None = not visible in that view
PARTS = {
    'torso':     ((100, 190, 305, 440), (440, 190, 700, 440), (865, 190, 1075, 440)),
    'arm':       ((8, 95, 135, 345),    (485, 95, 665, 345),  (780, 95, 910, 345)),
    'leg_front': ((8, 325, 135, 515),   (430, 325, 600, 515), (780, 325, 910, 515)),
    'leg_hind':  ((112, 365, 200, 515), (590, 325, 765, 515), (880, 365, 975, 515)),
    'fist':      ((40, 90, 140, 180),   (485, 90, 575, 170),  (800, 90, 905, 175)),
    'foot':      ((20, 445, 135, 512),  (440, 445, 570, 512), (790, 445, 905, 512)),
}


def crop_grid(sheet: Image.Image, box: tuple, label: str) -> Image.Image:
    x0, y0, x1, y1 = box
    im = sheet.crop(box).resize(((x1 - x0) * ZOOM, (y1 - y0) * ZOOM), Image.NEAREST)
    d = ImageDraw.Draw(im)
    for x in range((x0 // STEP + 1) * STEP, x1, STEP):
        X = (x - x0) * ZOOM
        d.line([(X, 0), (X, im.height)], fill=(255, 0, 0) if x % 50 == 0 else (255, 170, 170), width=1)
        if x % 20 == 0:
            d.text((X + 2, 2), str(x), fill=(190, 0, 0))
    for y in range((y0 // STEP + 1) * STEP, y1, STEP):
        Y = (y - y0) * ZOOM
        d.line([(0, Y), (im.width, Y)], fill=(0, 0, 255) if y % 50 == 0 else (170, 170, 255), width=1)
        if y % 20 == 0:
            d.text((2, Y + 2), str(y), fill=(0, 0, 170))
    d.rectangle([0, 0, 52, 12], fill=(255, 255, 255))
    d.text((2, 0), label, fill=(0, 120, 0))
    return im


if __name__ == '__main__':
    sheet = Image.open('refs/sheet.png').convert('RGB')
    for name, boxes in PARTS.items():
        tiles = [crop_grid(sheet, b, v) for b, v in zip(boxes, ('front', 'side', 'back'))]
        H = max(t.height for t in tiles)
        out = Image.new('RGB', (sum(t.width for t in tiles) + 20, H), 'white')
        x = 0
        for t in tiles:
            out.paste(t, (x, 0)); x += t.width + 10
        out.save(f'trace/parts/{name}.png')
        print(name, out.size)
