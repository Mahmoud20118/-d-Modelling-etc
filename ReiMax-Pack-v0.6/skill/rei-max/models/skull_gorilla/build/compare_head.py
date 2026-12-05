"""head review image: reference | model, front and side, matched on the bone parts' height. Usage: compare_head.py out_dir"""
import sys
import numpy as np
from PIL import Image, ImageDraw
out = sys.argv[1]
ref = Image.open('refs/sheet.png').convert('RGB')
modf = Image.open(f'{out}/closeup_front.png').convert('RGB')
mods = Image.open(f'{out}/closeup_side.png').convert('RGB')
def bone(im):
    a = np.asarray(im).astype(int)
    return (a[..., 0] > 90) & (a[..., 0] - a[..., 2] > 16) & (a[..., 0] >= a[..., 1]) & (a[..., 1] >= a[..., 2])
def fit(img, box, mask_fn, height, pad=14):
    c = img.crop(box); m = mask_fn(c)
    ys, xs = np.nonzero(m)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    c = c.crop((max(0, x0 - pad), max(0, y0 - pad), x1 + pad, y1 + pad))
    k = height / c.height
    return c.resize((int(c.width * k), height), Image.LANCZOS)
H = 520
refc = ref.crop((1170, 200, 1512, 440))
# reference bone: face close-up (front), side crop
rf = fit(ref, (1230, 205, 1480, 430), lambda c: bone(c), H)
rs = fit(ref, (412, 195, 500, 320), lambda c: bone(c), H)
mf = fit(modf, (0, 0, 1000, 1000), bone, H)
ms = fit(mods, (0, 0, 1000, 1000), bone, H)
W = rf.width + mf.width + rs.width + ms.width + 50
sheet = Image.new('RGB', (W, H + 30), 'white'); d = ImageDraw.Draw(sheet); x = 10
for lab, im in (('reference front (close-up)', rf), ('model front', mf), ('reference side', rs), ('model side', ms)):
    sheet.paste(im, (x, 24)); d.text((x, 4), lab, fill=(200, 0, 0)); x += im.width + 10
sheet.save(f'{out}/head_compare.png'); print(sheet.size)
