"""facet_parts: reference view -> line trace, part trace (facets) and depth per part.

For dark faceted art where colour grouping fails: facets differ by brightness steps and dark seams, so parts are cut
along edges (watershed on the colour gradient), then merged by colour, seam strength and size into readable plates.
Depth comes from Depth Anything V2 (median per part, ranked into 8 plateaus). Per view it writes `trace3_<view>.png`:
reference | line trace (outline thick, part seams thin) | parts map (shade = depth, light = near, numbered) | depth.
Plus `facets.json` (polygons in SHEET px).

  python tools\\trace\\facet_parts.py SHEET.png --view side=l,t,r,b [--view ...] --out DIR
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent / 'vendor'))
WORK = 1100            # long side of the working image, px
BG_TOL = 22            # max colour distance from the backdrop
BG_BRIGHT = 11         # or brighter / darker than the backdrop by this much
SEED_GRAD = 9          # gradient below this is 'inside a facet' (seed area)
SEED_MIN = 25          # smallest seed, working px
MERGE_LAB = 9.0        # merge touching parts whose mean Lab differs less than this ...
MERGE_SEAM = 26        # ... and whose shared seam is weaker than this (mean gradient on the seam)
MAX_SHARE = .08        # a merge may not make a part bigger than this share (dark art has faint seams)
MIN_SHARE = .0022      # parts smaller than this share of the creature join their longest-border neighbour
LEVELS = 8
HOLE_MAX = .002        # enclosed backdrop bigger than this share is a gap, not a hole
CLAHE_CLIP = 3.0       # local contrast boost before seams are found
DEPTH_MODEL = str(Path.home() / 'rei-briefs/models/depth-anything-v2-small/model.onnx')


def creature_mask(img):
    corners = np.concatenate([img[:6, :6].reshape(-1, 3), img[:6, -6:].reshape(-1, 3)])
    bg = np.median(corners, 0)
    far = np.linalg.norm(img.astype(float) - bg, axis=2) > BG_TOL
    far |= np.abs(img.astype(float).mean(2) - bg.mean()) > BG_BRIGHT     # pale claws / teeth on a pale backdrop
    far = cv2.morphologyEx(far.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)) > 0
    far = cv2.morphologyEx(far.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(far)
    keep = np.zeros_like(far)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] > far.size * .01:
            keep[lab == i] = 1
    foot = int(keep.shape[0] * .88)                      # claws end at the crop edge: close their gaps there
    keep[foot:] = cv2.morphologyEx(keep[foot:], cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    keep[-1] = np.maximum(keep[-1], keep[-6])
    filled = keep.copy()
    contours, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(filled, contours, -1, 1, -1)
    holes = (filled > 0) & (keep == 0)                   # enclosed backdrop (under a curled tail) stays open
    n, lab, stats, _ = cv2.connectedComponentsWithStats(holes.astype(np.uint8))
    dist = np.linalg.norm(img.astype(float) - bg, axis=2)
    for i in range(1, n):
        part = lab == i
        if stats[i, cv2.CC_STAT_AREA] > keep.size * HOLE_MAX and np.median(dist[part]) < BG_TOL:
            filled[part] = 0
    return filled


def gradient(lab):
    g = np.zeros(lab.shape[:2], np.float32)
    for c, w in zip(cv2.split(lab.astype(np.float32)), (1.0, .7, .7)):
        gx = cv2.Sobel(c, cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(c, cv2.CV_32F, 0, 1, ksize=3)
        g = np.maximum(g, w * np.hypot(gx, gy) / 4)
    return g


def watershed(flat, grad, mask):
    seeds = ((grad < SEED_GRAD) & (mask > 0)).astype(np.uint8)
    seeds = cv2.erode(seeds, np.ones((3, 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(seeds)
    markers = np.zeros(lab.shape, np.int32)
    big = np.nonzero(stats[:, cv2.CC_STAT_AREA] >= SEED_MIN)[0]
    big = big[big > 0]
    lut = np.zeros(n, np.int32)
    lut[big] = np.arange(2, 2 + len(big))
    markers = lut[lab]
    markers[mask == 0] = 1
    cv2.watershed(flat, markers)
    markers[mask == 0] = 0
    markers[markers < 0] = 0
    grown = cv2.dilate(markers.astype(np.float32), np.ones((3, 3), np.uint8)).astype(np.int32)
    markers[markers == 0] = grown[markers == 0]          # watershed lines join a neighbour
    return markers * (mask > 0)


def pair_table(lab, grad):
    """touching label pairs -> (border length, summed gradient on the border)"""
    keys, gs = [], []
    for a, b, g in ((lab[:, :-1], lab[:, 1:], grad[:, 1:]), (lab[:-1, :], lab[1:, :], grad[1:, :])):
        d = (a != b) & (a > 0) & (b > 0)
        lo, hi = np.minimum(a[d], b[d]).astype(np.int64), np.maximum(a[d], b[d]).astype(np.int64)
        keys.append(lo * 1_000_000 + hi)
        gs.append(g[d])
    keys, gs = np.concatenate(keys), np.concatenate(gs)
    uniq, inv = np.unique(keys, return_inverse=True)
    return uniq // 1_000_000, uniq % 1_000_000, np.bincount(inv), np.bincount(inv, gs)


def merge(lab, labimg, grad, total):
    """batched greedy merge: weak, similar seams first, tiny parts into their longest-border neighbour"""
    for _ in range(200):
        n = int(lab.max()) + 1
        flat = lab.ravel()
        size = np.bincount(flat, minlength=n).astype(float)
        mean = np.stack([np.bincount(flat, labimg[..., c].ravel(), n) for c in range(3)], 1) / np.maximum(size, 1)[:, None]
        a, b, length, gsum = pair_table(lab, grad)
        if len(a) == 0:
            break
        diff = np.linalg.norm(mean[a] - mean[b], axis=1)
        seam = gsum / length
        tiny = np.minimum(size[a], size[b]) < total * MIN_SHARE
        ok = tiny | ((diff < MERGE_LAB) & (seam < MERGE_SEAM) & (size[a] + size[b] < total * MAX_SHARE))
        if not ok.any():
            break
        cost = np.where(tiny, -length, diff)
        lut = np.arange(n)
        used = set()
        for k in np.argsort(cost):
            if not ok[k]:
                continue
            x, y = int(a[k]), int(b[k])
            if x in used or y in used:
                continue
            used.update((x, y))
            lut[y] = x
        lab = lut[lab]
    return lab


def depth_near(img):
    try:
        import depth_estimate
        near = depth_estimate.model_estimator(Path(DEPTH_MODEL), 518)(img)
        return (near - near.min()) / max(float(np.ptp(near)), 1e-6)
    except Exception as error:      # noqa: BLE001  depth is optional; say so plainly
        print(f'NOTE depth model not used: {error}')
        return None


def trace_view(sheet, box):
    l, t, r, b = box
    crop = sheet[t:b, l:r]
    sc = WORK / max(crop.shape[:2])
    img = cv2.resize(crop, None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
    mask = creature_mask(img)
    lab0 = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)          # lift faint seams between dark plates (local contrast)
    lab0[..., 0] = cv2.createCLAHE(CLAHE_CLIP, (8, 8)).apply(lab0[..., 0])
    boosted = cv2.cvtColor(lab0, cv2.COLOR_LAB2BGR)
    flat = cv2.pyrMeanShiftFiltering(boosted, 6, 12)
    labimg = cv2.cvtColor(flat, cv2.COLOR_BGR2LAB).astype(np.float32)
    grad = gradient(cv2.cvtColor(cv2.GaussianBlur(boosted, (3, 3), 0), cv2.COLOR_BGR2LAB))   # seams from the real picture
    lab = merge(watershed(flat, grad, mask), labimg, grad, int(mask.sum()))
    near = depth_near(img)
    ids = [int(i) for i in np.unique(lab) if i > 0]
    nears = [float(np.median(near[lab == i])) if near is not None else .5 for i in ids]
    ranks = np.argsort(np.argsort(nears))
    facets = []
    for k, i in enumerate(ids):
        m = (lab == i).astype(np.uint8)
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        poly = cv2.approxPolyDP(max(cs, key=cv2.contourArea), 2.0, True)[:, 0]
        facets.append({'n': k + 1, 'id': i, 'area_share': round(float(m.sum()) / float(mask.sum()), 4),
                       'rgb': [int(v) for v in img[m > 0].mean(0)[::-1]], 'near': round(nears[k], 3),
                       'level': int(ranks[k] * LEVELS // len(ids)),
                       'polygon': [[round(l + x / sc, 1), round(t + y / sc, 1)] for x, y in poly]})
    return img, mask, lab, near, facets


def pictures(img, mask, lab, near, facets, out):
    h, w = lab.shape
    seam = np.zeros((h, w), bool)
    seam[:, 1:] |= lab[:, 1:] != lab[:, :-1]
    seam[1:, :] |= lab[1:, :] != lab[:-1, :]
    outline = cv2.morphologyEx(mask, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8)) > 0
    line = np.full((h, w, 3), 255, np.uint8)
    line[seam & (mask > 0)] = (90, 90, 90)
    line[outline] = 0
    parts = np.full((h, w, 3), 30, np.uint8)
    for f in facets:
        g = 70 + 170 * f['level'] / (LEVELS - 1)
        tint = np.array(f['rgb'][::-1], float)
        colour = tint * .55 + g * .45 if tint.max() - tint.min() > 60 else np.array([g, g, g])
        parts[lab == f['id']] = colour.astype(np.uint8)       # orange / white accents stay readable
    thick = cv2.dilate(seam.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    parts[(thick & (mask > 0)) | outline] = 0
    for f in facets:
        ys, xs = np.nonzero(lab == f['id'])
        if len(xs) > 150:
            cv2.putText(parts, str(f['n']), (int(xs.mean()) - 7, int(ys.mean()) + 5), cv2.FONT_HERSHEY_SIMPLEX, .42,
                        (0, 0, 255), 1, cv2.LINE_AA)
    dep = np.full((h, w, 3), 30, np.uint8)
    if near is not None:
        dep = cv2.applyColorMap((near * 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
        dep[mask == 0] = 30
    row = np.concatenate([img, line, parts, dep], 1)
    for i, label in enumerate(('reference', 'line trace', 'parts (shade = depth, light = near)', 'depth')):
        cv2.putText(row, label, (i * w + 8, 22), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 255), 2, cv2.LINE_AA)
    cv2.imwrite(str(out), row)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('sheet')
    p.add_argument('--view', action='append', required=True, help='name=left,top,right,bottom')
    p.add_argument('--out', required=True)
    a = p.parse_args()
    sheet = cv2.imread(a.sheet)
    if sheet is None:
        sys.exit(f'cannot read {a.sheet}')
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    result = {'views': {}}
    for spec in a.view:
        name, box = spec.split('=')
        box = [int(v) for v in box.split(',')]
        img, mask, lab, near, facets = trace_view(sheet, box)
        pictures(img, mask, lab, near, facets, out / f'trace3_{name}.png')
        result['views'][name] = {'box': box, 'facets': facets}
        print(f'{name}: {len(facets)} parts')
    (out / 'facets.json').write_text(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
