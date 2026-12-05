"""Split a reference picture into its parts: one flat colour and one dark outline per part.
System Python with OpenCV and NumPy.

    python parts_map.py <picture> <out folder> <name>=left,top,right,bottom [...]

Give one box per view, tight around the subject, leaving out panel frames and labels. Each view writes
<name>_parts.png (picture beside parts) and <name>_parts.json (hex colour and outline points of every part,
in picture pixels). The backdrop must be plain; its colour is read from the edge of the box.

Look at the result before relying on it. The split follows colour changes, so lighting turns one paint into
several shades, soft edges merge faces, pale parts close to the backdrop colour can drop out, and small views
come out muddy. Parts are not named. The picture stays the authority.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

UP = 4              # work at four times picture size
PAPER = (247, 246, 246)
INK = (30, 20, 24)
EDGE = 20.0         # colour change (Lab, per pixel step) that counts as a part edge
MERGE = 9.0         # neighbouring parts closer in colour than this, across a soft edge, are one part
SMALLEST = 260      # four-times pixels; anything smaller joins its closest neighbour
SEE_THROUGH = 8     # a gap this close (Lab) to the backdrop colour is a real gap, not pale paint


def foreground(image: np.ndarray) -> np.ndarray:
    """mask (255 = subject): everything that differs from the backdrop colour at the edge of the crop"""
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(np.float32)
    rim = 3 * UP
    frame = np.concatenate([lab[:rim].reshape(-1, 3), lab[:, :rim].reshape(-1, 3), lab[:, -rim:].reshape(-1, 3)])
    away = np.linalg.norm(lab - np.median(frame, axis=0), axis=2)
    seed = np.full(image.shape[:2], cv2.GC_PR_BGD, np.uint8)
    seed[away > 14] = cv2.GC_PR_FGD
    seed[away > 40] = cv2.GC_FGD
    seed[away < 5] = cv2.GC_BGD
    seed[:rim], seed[-rim:], seed[:, :rim], seed[:, -rim:] = (cv2.GC_BGD,) * 4
    if not ((seed == cv2.GC_FGD) | (seed == cv2.GC_PR_FGD)).any():          # nothing but backdrop: grabCut would crash
        return np.zeros(image.shape[:2], np.uint8)
    cv2.setRNGSeed(0)
    cv2.grabCut(image, seed, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    mask = np.where((seed == cv2.GC_FGD) | (seed == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    keep = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] > 600 * UP]
    mask = np.where(np.isin(labels, keep), 255, 0).astype(np.uint8)
    return fill_pale(mask, away)


def fill_pale(mask: np.ndarray, away: np.ndarray) -> np.ndarray:
    """a hole whose colour is not really the backdrop's is pale paint the edge finder lost, so give it back"""
    count, holes = cv2.connectedComponents((mask == 0).astype(np.uint8), connectivity=4)
    outside = set(np.concatenate([holes[0], holes[-1], holes[:, 0], holes[:, -1]]).tolist())
    filled = mask.copy()
    for hole in (h for h in range(1, count) if h not in outside):
        if np.median(away[holes == hole]) > SEE_THROUGH:
            filled[holes == hole] = 255
    return filled


def seeds(image: np.ndarray, mask: np.ndarray) -> tuple:
    """label every calm patch of colour; watershed then grows each patch to the nearest edges"""
    calm = cv2.pyrMeanShiftFiltering(image, 9, 18)
    lab = cv2.cvtColor(calm, cv2.COLOR_BGR2LAB).astype(np.float32)
    change = np.max(np.abs(cv2.Scharr(lab, cv2.CV_32F, 1, 0)) + np.abs(cv2.Scharr(lab, cv2.CV_32F, 0, 1)), axis=2)
    change /= 16.0
    quiet = ((change < EDGE / 4) & (mask > 0)).astype(np.uint8)
    quiet = cv2.morphologyEx(quiet, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(quiet, connectivity=4)
    labels[np.isin(labels, [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] < 40])] = 0
    labels[cv2.erode((mask == 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0] = count
    cv2.watershed(calm, labels)
    labels[labels == count] = 0
    return labels, change


def close_gaps(labels: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """give watershed's boundary pixels to a neighbouring part, so every pixel of the subject belongs to one"""
    labels = labels.copy()
    labels[(labels < 0) | (mask == 0)] = 0
    kernel = np.ones((3, 3), np.uint8)
    for _ in range(12):
        empty = (labels == 0) & (mask > 0)
        if not empty.any():
            break
        grown = cv2.dilate(labels.astype(np.float32), kernel).astype(np.int32)
        labels[empty] = grown[empty]
    return labels


def links_between(labels: np.ndarray, change: np.ndarray) -> list:
    """(part, neighbour, edge strength) for every pair of touching parts"""
    size = labels.max() + 1
    steps = []
    for dy, dx in ((0, 1), (1, 0)):
        a, b = labels[:labels.shape[0] - dy, :labels.shape[1] - dx], labels[dy:, dx:]
        ys, xs = np.nonzero((a != b) & (a > 0) & (b > 0))
        steps.append(np.stack([a[ys, xs], b[ys, xs], ys, xs], axis=1))
    pairs = np.concatenate(steps).astype(np.int64)
    keys = np.minimum(pairs[:, 0], pairs[:, 1]) * size + np.maximum(pairs[:, 0], pairs[:, 1])
    found, index = np.unique(keys, return_inverse=True)
    hard = np.bincount(index, weights=change[pairs[:, 2], pairs[:, 3]]) / np.maximum(np.bincount(index), 1)
    return [(int(k // size), int(k % size), float(h)) for k, h in zip(found, hard)]


def merge(labels: np.ndarray, image: np.ndarray, change: np.ndarray) -> np.ndarray:
    """join neighbours that are the same colour with no real edge between them, and swallow crumbs"""
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB).astype(np.float64)
    size = labels.max() + 1
    area = np.bincount(labels.ravel(), minlength=size).astype(np.float64)
    total = np.stack([np.bincount(labels.ravel(), weights=lab[..., c].ravel(), minlength=size) for c in range(3)], 1)
    links = links_between(labels, change)
    parent = np.arange(size)

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def distance(a: int, b: int) -> float:
        return float(np.linalg.norm((total[a] / area[a] - total[b] / area[b]) * (0.55, 1.0, 1.0)))

    def join(a: int, b: int) -> None:
        parent[b] = a
        area[a] += area[b]
        total[a] += total[b]

    for a, b, strength in sorted(links, key=lambda link: link[2]):
        a, b = root(a), root(b)
        if a != b and strength < EDGE and distance(a, b) < MERGE:
            join(a, b)
    changed = True
    while changed:
        changed = False
        near = {}
        for a, b, _ in links:
            a, b = root(a), root(b)
            if a != b:
                near.setdefault(a, set()).add(b)
                near.setdefault(b, set()).add(a)
        for part in sorted(near, key=lambda p: area[p]):
            part = root(part)
            options = {root(o) for o in near.get(part, ())} - {part}
            if area[part] < SMALLEST and options:
                join(min(options, key=lambda o: distance(part, o)), part)
                changed = True
    return np.array([root(i) for i in range(size)])[labels]


def smooth(labels: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """round off ragged borders: each pixel goes to the part that is strongest around it"""
    best = np.zeros(labels.shape, np.float32)
    out = np.zeros_like(labels)
    for part in np.unique(labels[labels > 0]):
        x, y, width, height = cv2.boundingRect((labels == part).astype(np.uint8))
        window = (slice(max(y - 8, 0), y + height + 8), slice(max(x - 8, 0), x + width + 8))
        weight = cv2.GaussianBlur((labels[window] == part).astype(np.float32), (0, 0), 2.2)
        wins = weight > best[window]
        best[window][wins] = weight[wins]
        out[window][wins] = part
    out[mask == 0] = 0
    return out


def part_map(picture: str, box: tuple) -> tuple:
    """(enlarged crop, flat part picture, parts in picture pixels) for one view"""
    source = cv2.imdecode(np.fromfile(picture, np.uint8), cv2.IMREAD_COLOR) if Path(picture).is_file() else None
    if source is None:                                   # imdecode, unlike imread, opens non-ASCII Windows paths
        raise FileNotFoundError(picture)
    left, top, right, bottom = box
    if not (0 <= left < right <= source.shape[1] and 0 <= top < bottom <= source.shape[0]):
        raise SystemExit(f'box {list(box)} is not inside the {source.shape[1]}x{source.shape[0]} picture')
    image = cv2.resize(source[top:bottom, left:right], None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    mask = foreground(image)
    labels, change = seeds(image, mask)
    labels = smooth(merge(close_gaps(labels, mask), image, change), mask)
    flat = np.full_like(image, PAPER)
    found = []
    for part in np.unique(labels[labels > 0]):
        region = (labels == part).astype(np.uint8)
        colour = np.median(image[region > 0], axis=0).astype(np.uint8)
        flat[region > 0] = colour
        outlines, _ = cv2.findContours(region, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        for outline in (o for o in outlines if cv2.contourArea(o) >= 30):
            shape = cv2.approxPolyDP(outline, 1.6, True)
            found.append({'colour': '#%02x%02x%02x' % tuple(int(v) for v in colour[::-1]),
                          'points': [[round(left + float(p[0][0]) / UP, 1), round(top + float(p[0][1]) / UP, 1)]
                                     for p in shape]})
            cv2.polylines(flat, [shape], True, INK, 2, cv2.LINE_AA)
    outer, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(flat, outer, -1, INK, 3, cv2.LINE_AA)
    return image, flat, found


def main(args: list) -> None:
    if len(args) < 3 or not all('=' in view for view in args[2:]):
        raise SystemExit(__doc__)
    picture, folder = args[0], Path(args[1])
    folder.mkdir(parents=True, exist_ok=True)
    for view in args[2:]:
        name, numbers = view.split('=', 1)
        box = tuple(int(v) for v in numbers.split(','))
        if len(box) != 4:
            raise SystemExit(f'{view}: give left,top,right,bottom')
        image, flat, found = part_map(picture, box)
        divider = np.full((image.shape[0], 12, 3), INK, np.uint8)
        done, encoded = cv2.imencode('.png', np.hstack([image, divider, flat]))
        if not done:
            raise OSError(f'could not write into {folder}')
        encoded.tofile(folder / f'{name}_parts.png')
        (folder / f'{name}_parts.json').write_text(
            json.dumps({'units': 'picture pixels', 'parts': found}), encoding='utf-8')
        print(name, len(found), 'parts')


if __name__ == '__main__':
    main(sys.argv[1:])
