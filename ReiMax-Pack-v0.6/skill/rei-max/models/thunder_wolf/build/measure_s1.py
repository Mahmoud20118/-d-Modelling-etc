"""Thunder Wolf S1 measurements: silhouette of each view of refs/sheet.png (sheet px).
  python models/thunder_wolf/build/measure_s1.py
Prints: ground row, front/back centre line + half-width every STEP rows, side top/bottom edge every STEP columns."""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SHEET = os.path.join(HERE, '..', 'refs', 'sheet.png')
VIEWS = {'front': (50, 50, 330, 400), 'side': (375, 50, 915, 400), 'back': (945, 50, 1225, 400)}   # left, top, right, bottom
BACKDROP, TOL, STEP = 234, 28, 12


GROUND_ROW = 389          # sheet row where the ground line starts (feet end just above it); rows from here are dropped


def mask_of(img, box):
    """creature = everything not reachable from the crop border through backdrop-coloured pixels. The black outline walls the
    backdrop off, so white fur (close to the backdrop colour) still counts as creature."""
    import cv2
    l, t, r, b = box
    a = np.asarray(img.convert('RGB'), dtype=int)[t:min(b, GROUND_ROW), l:r]
    near = (np.abs(a - BACKDROP).max(axis=2) <= TOL).astype(np.uint8)
    n, lab = cv2.connectedComponents(near, connectivity=4)
    border = set(lab[0].tolist()) | set(lab[-1].tolist()) | set(lab[:, 0].tolist()) | set(lab[:, -1].tolist())
    bg = np.isin(lab, [k for k in border if k != 0 and near[lab == k][0] == 1])
    return ~bg


def strip_ground(m):
    return m


def main() -> None:
    img = Image.open(SHEET)
    for name, box in VIEWS.items():
        l, t, r, b = box
        m = strip_ground(mask_of(img, box))
        ys, xs = np.where(m)
        print(f'== {name}: x {xs.min() + l}..{xs.max() + l}, rows {ys.min() + t}..{ys.max() + t}')
        if name == 'side':
            for x in range(xs.min(), xs.max() + 1, STEP):
                col = np.where(m[:, x])[0]
                if len(col):
                    print(f'  x={x + l}: top {col.min() + t} bottom {col.max() + t}')
        else:
            cx = (xs.min() + xs.max()) / 2 + l
            print(f'  centre x = {cx:.1f}')
            for y in range(ys.min(), ys.max() + 1, STEP):
                row = np.where(m[y])[0]
                if len(row):
                    print(f'  row {y + t}: left {cx - (row.min() + l):.0f} right {row.max() + l - cx:.0f}')


if __name__ == '__main__':
    main()
