"""Gridded crops of the Stone Lizard sheet for hand measurement (sheet px labels)."""
import sys
from PIL import Image, ImageDraw
SHEET = sys.argv[1]
OUT = sys.argv[2]
im = Image.open(SHEET).convert('RGB')
def crop(name, box, sc, step=20):
    c = im.crop(box).resize(((box[2]-box[0])*sc, (box[3]-box[1])*sc), Image.LANCZOS)
    d = ImageDraw.Draw(c)
    x0, y0 = box[0], box[1]
    for x in range((x0//step+1)*step, box[2], step):
        d.line([((x-x0)*sc, 0), ((x-x0)*sc, c.size[1])], fill=(255, 0, 0) if x % 100 == 0 else (0, 120, 255), width=1)
        if x % (step*2) == 0: d.text(((x-x0)*sc+2, 2), str(x), fill=(255, 255, 0))
    for y in range((y0//step+1)*step, box[3], step):
        d.line([(0, (y-y0)*sc), (c.size[0], (y-y0)*sc)], fill=(255, 0, 0) if y % 100 == 0 else (0, 120, 255), width=1)
        if y % (step*2) == 0: d.text((2, (y-y0)*sc+2), str(y), fill=(255, 255, 0))
    c.save(f'{OUT}/{name}.png')
crop('g_side', (310, 170, 860, 495), 2, 20)
crop('g_front', (20, 145, 305, 495), 2, 20)
crop('g_back', (868, 145, 1152, 495), 2, 20)
crop('g_headside', (310, 175, 560, 360), 4, 10)
crop('g_head', (1640, 110, 1985, 470), 2, 20)
