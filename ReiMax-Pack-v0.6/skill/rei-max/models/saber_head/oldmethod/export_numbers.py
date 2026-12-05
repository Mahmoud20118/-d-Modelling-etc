"""Turn pieces.json (crop pixels) into sheet-pixel numbers for the build: prints a table, writes numbers.json.
Called by hand: python export_numbers.py.  Reads pieces.json + depth_out/depth.json; writes numbers.json
{id: {"view", "type", "poly": [[x, y]...], "bbox": [x0, y0, x1, y1]}} in sheet pixels (front: dx from col 444, row)."""
import json
import cv2
import numpy as np

S = 1600 / 350.0
BOX = {'side': (0, 4), 'front': (270, 4)}
d = json.load(open('pieces.json'))
out = {}
for p in d['pieces']:
    v = p['view']
    pts = np.float32(p['points'])
    sx = pts[:, 0] / S + BOX[v][0]
    sy = pts[:, 1] / S + BOX[v][1]
    if v == 'front':
        sx = sx - 444.0
    poly = [[round(float(a), 1), round(float(b), 1)] for a, b in zip(sx, sy)]
    out[p['id']] = {'view': v, 'type': p['type'], 'poly': poly,
                    'bbox': [round(float(sx.min()), 1), round(float(sy.min()), 1), round(float(sx.max()), 1), round(float(sy.max()), 1)],
                    'colour_bgr': p.get('colour')}
json.dump(out, open('numbers.json', 'w'))
for k, v in out.items():
    if not k.split('-')[1].startswith('pale') and v['type'] not in ('orange', 'dark'):
        print(k, v['bbox'])
