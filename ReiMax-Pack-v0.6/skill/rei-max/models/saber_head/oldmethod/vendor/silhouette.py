"""Trace a creature's silhouette from the picture itself (system Python with OpenCV and NumPy).

Never hand-place the outer edge: let the computer find it against a plain backdrop, and hand-draw only the
borders it cannot know (body against wing, armour, tail spikes or a worn piece).

    seen = foreground('ref/sheet.png', (730, 196, 988, 440))        # one view: left, top, right, bottom
    body = shape(seen, inside=[polygon, ...], add=[...], cut=[...])  # points in four-times crop pixels
    for hidden, points in edges(body, guess=[polygon, ...]):         # hidden stretches: draw dashed
    flat([(body, (245, 245, 245))], 'shape_only.png')                # judge the shape with no picture behind it

Draw each polygon loosely where it faces the backdrop and exactly where it meets another part. Close one
outline for the main body; give wings and other large masses their own. Keep real see-through gaps.
Made on the Carnival Dragon sheet (plain grey backdrop, warm colours): on another backdrop or palette,
look at the found edge first and adjust the colour limits in foreground().
"""
import os

import cv2
import numpy as np

UP = 4                 # work at four times picture size so edges stay smooth
PINHOLE = 1500          # holes smaller than this (four-times pixels) are tooth gaps, not see-through


def foreground(picture: str, box: tuple) -> np.ndarray:
    """mask (255 = the subject and whatever it wears) of one view"""
    source = read(picture)
    left, top, right, bottom = _clamp(box, source.shape)
    big = cv2.resize(source[top:bottom, left:right], None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    hsv = cv2.cvtColor(big, cv2.COLOR_BGR2HSV)
    sat, val = hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    seed = np.full(big.shape[:2], cv2.GC_PR_BGD, np.uint8)
    seed[(sat > 105) & (val > 45)] = cv2.GC_PR_FGD          # strong colours, shaded undersides too
    seed[val > 175] = cv2.GC_PR_FGD                         # lit pale parts
    seed[(sat > 170) & (val > 140)] = cv2.GC_FGD
    seed[(sat < 45) & (val < 120)] = cv2.GC_BGD             # plain grey backdrop
    edge = 3 * UP
    seed[:edge], seed[-edge:], seed[:, :edge], seed[:, -edge:] = (cv2.GC_BGD,) * 4
    cv2.setRNGSeed(0)                                       # same picture, same edge, every run
    cv2.grabCut(big, seed, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    mask = np.where((seed == cv2.GC_FGD) | (seed == cv2.GC_PR_FGD), 255, 0).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    keep = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] > 600 * UP]
    return np.where(np.isin(labels, keep), 255, 0).astype(np.uint8)


def read(picture: str) -> np.ndarray:
    """cv2.imread that also opens paths with non-ASCII characters on Windows"""
    data = np.fromfile(picture, np.uint8) if os.path.isfile(picture) else None
    source = cv2.imdecode(data, cv2.IMREAD_COLOR) if data is not None and data.size else None
    if source is None:
        raise FileNotFoundError(picture)
    return source


def fill_enclosed(mask: np.ndarray, away: np.ndarray, limit: float) -> np.ndarray:
    """fill holes that do not reach the picture edge and whose mean colour distance from the backdrop is over
    `limit`: shaded or dark parts of the body that the edge finder dropped. Holes of backdrop colour (real
    see-through gaps between legs, under a tail) stay open. `away` must have the mask's size."""
    count, labels, stats, _ = cv2.connectedComponentsWithStats(cv2.bitwise_not(mask), connectivity=4)
    height, width = mask.shape
    left, top, wide, high, area = (stats[:, i] for i in range(5))
    touches = (left == 0) | (top == 0) | (left + wide == width) | (top + high == height)
    mean = np.bincount(labels.ravel(), np.minimum(away, 4 * limit).ravel(), count) / np.maximum(area, 1)
    fill = ~touches & (mean > limit)
    fill[0] = False                                   # label 0 is the mask itself
    out = mask.copy()
    out[fill[labels]] = 255
    return out


def _fill(size: tuple, polygons: list) -> np.ndarray:
    mask = np.zeros(size, np.uint8)
    for polygon in polygons:                      # one at a time, so overlaps add up
        cv2.fillPoly(mask, [np.array(polygon, np.int32)], 255)
    return mask


def shape(seen: np.ndarray, inside: list, add: list = (), cut: list = (), pieces: bool = False) -> np.ndarray:
    """one mass: the part of `seen` within `inside`. add = shaded parts the edge finder dropped,
    cut = floor shadow, pieces = keep every large piece (a pair of wings) instead of only the largest"""
    solid = cv2.bitwise_or(seen, _fill(seen.shape, list(add)))
    solid = cv2.bitwise_and(solid, cv2.bitwise_not(_fill(seen.shape, list(cut))))
    mask = cv2.bitwise_and(solid, _fill(seen.shape, inside))
    mask = cv2.threshold(cv2.GaussianBlur(mask, (7, 7), 0), 127, 255, cv2.THRESH_BINARY)[1]
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    areas = stats[1:, cv2.CC_STAT_AREA]
    if not len(areas):
        raise ValueError('empty shape: check the polygon against the picture')
    smallest = PINHOLE if pieces else areas.max()
    kept = np.where(np.isin(labels, [i + 1 for i, a in enumerate(areas) if a >= smallest]), 255, 0).astype(np.uint8)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(cv2.bitwise_not(kept), connectivity=4)
    kept[np.isin(labels, [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] < PINHOLE])] = 255
    return kept


def edges(mask: np.ndarray, guess: list = ()) -> list:
    """(hidden, points) stretches of every outline; hidden = inside a `guess` polygon, so estimated"""
    covered = _fill(mask.shape, list(guess))
    found, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    out = []
    for contour in (c for c in found if cv2.contourArea(c) > 700):
        loop = [tuple(int(v) for v in p[0]) for p in contour]
        flags = [bool(covered[y, x]) for x, y in loop]
        if len(set(flags)) == 1:
            out.append((flags[0], loop + loop[:1]))
            continue
        start = next(i for i in range(len(flags)) if flags[i] != flags[i - 1])
        loop, flags = loop[start:] + loop[:start], flags[start:] + flags[:start]
        piece = [loop[0]]
        for i in range(1, len(loop)):
            piece.append(loop[i])
            if flags[i] != flags[i - 1]:
                out.append((flags[i - 1], piece))
                piece = [loop[i]]
        out.append((flags[-1], piece + loop[:1]))
    return out


def flat(masses: list, path: str) -> None:
    """masses = [(mask, (blue, green, red)), ...], drawn in order as flat shapes on a dark ground"""
    sheet = np.full((*masses[0][0].shape, 3), (44, 38, 38), np.uint8)
    for mask, colour in masses:
        sheet[mask > 0] = colour
    ok, data = cv2.imencode('.png', sheet)
    if not ok:
        raise OSError('could not write ' + path)
    data.tofile(path)                                 # also works for non-ASCII Windows paths


def _clamp(box: tuple, size: tuple) -> tuple:
    """a view box kept inside the picture; fails clearly instead of cropping nothing"""
    height, width = size[:2]
    left, top, right, bottom = (int(round(v)) for v in box)
    left, right = max(0, min(left, width)), max(0, min(right, width))
    top, bottom = max(0, min(top, height)), max(0, min(bottom, height))
    if right - left < 2 or bottom - top < 2:
        raise ValueError(f'box {box} lies outside the {width}x{height} picture')
    return left, top, right, bottom
