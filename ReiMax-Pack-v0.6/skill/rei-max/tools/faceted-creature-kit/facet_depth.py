"""A tilt for every facet: a depth model reads which way surfaces lean, the tracing says where they sit
(system Python with OpenCV and onnxruntime; runs on this PC, sends nothing anywhere).

  python facet_depth.py <depth_job.json> [--out FOLDER] [--model model.onnx] [--detail 518]

Uses the same job as depth.py, which must name a clean "front_picture" (plus "front_box" for a sheet).
1. The depth model estimates relative nearness for the front picture.
2. Every traced front piece is split into its flat colour facets.
3. The estimate is scaled onto the nose-to-ear ruler using the pieces the side view measures.
4. Each piece keeps its traced depth; each facet gets one flat plane tilted as the model sees it.
5. Seams and holes take the nearest facet's plane.
Writes facet_depth.npy (depth per pixel, NaN outside), facet_heightmap.png, facet_shaded.png,
facet_compare.png and facets.json (outline and plane a, b, c per facet: depth = a*x + b*y + c in front pixels).
Model: Depth Anything V2 Small, ONNX (Apache 2.0). Default path below, or set REI_DEPTH_MODEL.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np

import depth
import studio

MODEL = Path.home() / 'rei-briefs' / 'models' / 'depth-anything-v2-small' / 'model.onnx'
MEAN, SPREAD = (.485, .456, .406), (.229, .224, .225)
PATCH = 14                   # the model works in squares of this many pixels
DETAIL = 518                 # the picture's short side inside the model
SHADES = 3                   # most flat colours one traced piece is split into
SHADE_GAP = 18               # Lab distance under which two shades count as one
SMALL = .0007                # facets under this share of the picture join a neighbour
THIN = 9                     # shapes narrower than this many pixels are lines, not surfaces
TILT = .25                   # most a facet may lean away from its piece's depth, in ruler lengths
LIGHT = (-.30, -.45, .84)    # from the upper left, mostly from the viewer


class FacetError(Exception):
    """a job or model that cannot be used"""


# ---------------------------------------------------------------- the model

def model_estimator(path: Path, detail: int):
    if not path.is_file():
        raise FacetError(f'no depth model at {path}')
    import onnxruntime
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 2
    session = onnxruntime.InferenceSession(str(path), options, providers=['CPUExecutionProvider'])

    def estimate(picture: np.ndarray) -> np.ndarray:
        height, width = picture.shape[:2]
        scale = detail / min(height, width)
        size = [max(PATCH, round(v * scale / PATCH) * PATCH) for v in (width, height)]
        small = cv2.resize(picture, tuple(size), interpolation=cv2.INTER_CUBIC)[..., ::-1] / 255.0
        feed = ((small - MEAN) / SPREAD).transpose(2, 0, 1)[None].astype(np.float32)
        found = session.run(None, {'pixel_values': feed})[0][0]
        return cv2.resize(found, (width, height), interpolation=cv2.INTER_LINEAR)

    return estimate


# ---------------------------------------------------------------- facets and planes

def piece_owner(traced: dict, view: str, order: list) -> np.ndarray:
    """which traced piece each pixel belongs to (0 = none). `order` lists piece ids from far to near"""
    width, height = traced['sizes'][view]
    owner = np.zeros((height, width), np.int32)
    for number, piece in enumerate(depth.chosen(traced, view, order), start=1):
        cv2.fillPoly(owner, [np.int32(piece['points'])], number)
    return owner


def split_facets(picture: np.ndarray, owner: np.ndarray, smallest: int = 0) -> np.ndarray:
    """label map of flat-colour facets, each inside one piece (0 = outside every piece).

    `smallest` is the least pixels a facet keeps; 0 takes the usual share of the picture."""
    smooth = cv2.medianBlur(cv2.bilateralFilter(picture, 9, 40, 9), 7)
    lab = cv2.cvtColor(smooth, cv2.COLOR_BGR2LAB).astype(np.float32)
    smallest = smallest or max(12, int(owner.size * SMALL))
    labels = np.zeros(owner.shape, np.int32)
    count = 0
    cv2.setRNGSeed(0)
    for piece in range(1, int(owner.max()) + 1):
        mask = owner == piece
        pixels = lab[mask]
        if not len(pixels):
            continue
        groups = np.zeros(len(pixels), np.int32)
        if len(pixels) > smallest * 2:
            rule = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
            _, found, centres = cv2.kmeans(pixels, SHADES, None, rule, 3, cv2.KMEANS_PP_CENTERS)
            alias = list(range(SHADES))
            for i in range(SHADES):
                for j in range(i):
                    if np.linalg.norm(centres[i] - centres[j]) < SHADE_GAP:
                        alias[i] = alias[j]
                        break
            groups = np.array(alias, np.int32)[found.ravel()]
        shade_map = np.full(owner.shape, -1, np.int32)
        shade_map[mask] = groups
        mine = np.zeros(owner.shape, np.int32)
        for group in np.unique(groups):
            solid = cv2.morphologyEx(np.uint8(shade_map == group), cv2.MORPH_OPEN,
                                     cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (THIN, THIN)))
            number, parts = cv2.connectedComponents(solid, connectivity=4)
            for part in range(1, number):
                region = parts == part
                if region.sum() >= smallest:
                    count += 1
                    mine[region] = count
        if not mine.any():
            count += 1
            mine[mask] = count
        stray = mask & (mine == 0)
        if stray.any():
            mine[stray] = nearest_label(mine)[stray]
        labels[mask] = mine[mask]
    return labels


def nearest_label(labels: np.ndarray) -> np.ndarray:
    """every pixel takes the label of the closest labelled pixel"""
    _, index = cv2.distanceTransformWithLabels(np.uint8(labels == 0), cv2.DIST_L2, 5,
                                               labelType=cv2.DIST_LABEL_PIXEL)
    known = np.zeros(int(index.max()) + 1, np.int32)
    known[index[labels > 0]] = labels[labels > 0]
    return known[index]


def fit_plane(xs: np.ndarray, ys: np.ndarray, values: np.ndarray) -> tuple:
    """(a, b, c) of value = a*x + b*y + c, refitted without the points that disagree most"""
    if len(values) < 3:
        return 0.0, 0.0, float(np.mean(values))
    table = np.column_stack([xs, ys, np.ones(len(values))]).astype(float)
    keep = np.ones(len(values), bool)
    for _ in range(4):
        plane = np.linalg.lstsq(table[keep], values[keep], rcond=None)[0]
        off = np.abs(table @ plane - values)
        keep = off <= max(2.5 * np.median(off), 1e-6)
        if keep.sum() < 3:
            break
    return tuple(float(v) for v in plane)


def fit_scale(nearness: np.ndarray, depths: np.ndarray) -> tuple:
    """(slope, offset, how well they agree) for depth = slope*nearness + offset, ignoring stray pieces"""
    table = np.column_stack([nearness, np.ones(len(nearness))]).astype(float)
    keep = np.ones(len(nearness), bool)
    for _ in range(4):
        slope, offset = np.linalg.lstsq(table[keep], depths[keep], rcond=None)[0]
        off = np.abs(table @ (slope, offset) - depths)
        keep = off <= max(2.5 * np.median(off), 1e-6)
        if keep.sum() < 3:
            keep[:] = True
            break
    match = abs(np.corrcoef(nearness[keep], depths[keep])[0, 1]) if np.ptp(nearness[keep]) else 0.0
    return float(slope), float(offset), float(np.nan_to_num(match))


# ---------------------------------------------------------------- the whole map

def solve(job: dict, traced: dict, picture: np.ndarray, estimate) -> dict:
    nearness = estimate(picture)
    entries = depth.row_depths(job, traced)
    ids = [p['id'] for p in traced['pieces'] if p['view'] == job['front']]
    traced_depth = {i: depth.typical(entries[i]) for i in ids if entries[i] is not None and entries[i][0].any()}
    if len(traced_depth) < 2:
        raise FacetError('fewer than two front pieces have a side-view depth')
    order = sorted(ids, key=lambda i: traced_depth.get(i, np.inf), reverse=True)
    owner = piece_owner(traced, job['front'], order)
    seen = {i: float(np.median(nearness[owner == n])) for n, i in enumerate(order, start=1) if (owner == n).any()}
    named = {i for f in job['features'].values() for i in f.get('front', [])}
    both = [i for i in seen if i in traced_depth and i in named]
    if len(both) < 3:
        both = [i for i in seen if i in traced_depth]
    else:                       # only named features are measured well enough to place a piece
        traced_depth = {i: v for i, v in traced_depth.items() if i in named}
    slope, offset, match = fit_scale(np.array([seen[i] for i in both]), np.array([traced_depth[i] for i in both]))
    if slope >= 0:
        raise FacetError('the depth model and the side view disagree about which pieces are near; '
                         'check the anchors, "side_faces" and the picture')
    labels = split_facets(picture, owner)
    ys, xs = np.indices(labels.shape)
    facets, planes = [], np.zeros((int(labels.max()) + 1, 3))
    for label in range(1, int(labels.max()) + 1):
        region = labels == label
        if not region.any():
            continue
        piece = order[int(np.bincount(owner[region]).argmax()) - 1]
        inner = cv2.erode(region.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0     # edges bleed
        use = inner if inner.sum() >= 12 else region
        level = traced_depth.get(piece, slope * seen[piece] + offset)
        lean = np.clip(slope * (nearness[use] - seen[piece]), -TILT, TILT)
        planes[label] = fit_plane(xs[use], ys[use], level + lean)
        outline = max(cv2.findContours(region.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0],
                      key=cv2.contourArea)
        corners = cv2.approxPolyDP(outline, 2.0, True)[:, 0, :].tolist()
        facets.append({'piece': piece, 'polygon': corners, 'plane': [round(float(v), 7) for v in planes[label]]})
    painted = np.uint8(np.where(labels > 0, 255, 0))
    inside = depth.fill_gaps(painted) > 0
    full = np.where(inside, nearest_label(labels), 0)
    found = planes[full, 0] * xs + planes[full, 1] * ys + planes[full, 2]
    levels = {f['piece']: traced_depth.get(f['piece'], slope * seen[f['piece']] + offset) for f in facets}
    centre = np.zeros(len(planes))
    for label in np.unique(labels[labels > 0]):
        piece = order[int(np.bincount(owner[labels == label]).argmax()) - 1]
        centre[label] = levels[piece]
    found = np.clip(found, centre[full] - TILT, centre[full] + TILT)       # a stretched plane must not fly off
    found[~inside] = np.nan
    return {'nearness': nearness, 'depth': found, 'labels': full, 'planes': planes, 'facets': facets,
            'match': match}


# ---------------------------------------------------------------- pictures

def shaded(job: dict, traced: dict, result: dict) -> np.ndarray:
    """each facet lit from the upper left by its own tilt"""
    _, length = depth.ruler(job, traced)
    towards = np.column_stack([result['planes'][:, 0] * length, result['planes'][:, 1] * length,
                               np.ones(len(result['planes']))])
    towards /= np.linalg.norm(towards, axis=1, keepdims=True)
    light = np.array(LIGHT) / np.linalg.norm(LIGHT)
    tone = np.uint8(40 + 205 * np.clip(towards @ light, 0, 1))
    picture = tone[result['labels']]
    edge = cv2.morphologyEx(result['labels'].astype(np.float32), cv2.MORPH_GRADIENT, np.ones((3, 3))) > 0
    picture[edge] = (picture[edge] * .55).astype(np.uint8)
    picture[result['labels'] == 0] = 232
    return picture


def gray_depth(values: np.ndarray) -> np.ndarray:
    """white near, dark far, stretched over the depths that are present; black outside"""
    known = values[~np.isnan(values)]
    low, high = np.percentile(known, (1, 99))
    tone = 255 - np.clip((np.nan_to_num(values, nan=high) - low) / max(high - low, 1e-6), 0, 1) * 215
    return np.where(np.isnan(values), 0, tone).astype(np.uint8)


def run(job_path: Path, out, estimate) -> int:
    job = depth.load_job(job_path)
    traced = depth.load_pieces(job)
    picture = depth.front_colour(job, traced['sizes'][job['front']])
    if picture is None:
        raise FacetError('the job needs a "front_picture" (and "front_box" for a sheet)')
    result = solve(job, traced, picture, estimate)
    out = (out or job['folder'] / 'facet_depth').resolve()
    out.mkdir(parents=True, exist_ok=True)
    np.save(out / 'facet_depth.npy', result['depth'].astype(np.float32))
    heightmap, lit = gray_depth(result['depth']), shaded(job, traced, result)
    raw = np.where(result['labels'] > 0, cv2.normalize(result['nearness'], None, 40, 255, cv2.NORM_MINMAX), 0)
    studio.write_picture(out / 'facet_heightmap.png', heightmap)
    studio.write_picture(out / 'facet_shaded.png', lit)
    studio.write_picture(out / 'facet_compare.png', np.hstack([
        depth.labelled(picture, 'reference'), depth.labelled(raw.astype(np.uint8), 'model estimate'),
        depth.labelled(heightmap, 'facet planes'), depth.labelled(lit, 'planes shaded')]))
    (out / 'facets.json').write_text(json.dumps({'facets': result['facets']}), encoding='utf-8')
    print(f'{len(result["facets"])} facets; the model and the side view agree at {result["match"]:.2f} '
          '(1.00 is perfect)')
    if result['match'] < .5:
        print('WEAK agreement: trust the tilts less and look at the pictures')
    print(f'look at: {out / "facet_compare.png"}')
    return 0


def main(argv: list, estimate=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('job', type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--model', type=Path, default=Path(os.environ.get('REI_DEPTH_MODEL') or MODEL))
    parser.add_argument('--detail', type=int, default=DETAIL)
    arguments = parser.parse_args(argv)
    try:
        estimate = estimate or model_estimator(arguments.model, arguments.detail)
        return run(arguments.job, arguments.out, estimate)
    except (FacetError, depth.DepthError) as error:
        print('FAIL:', error)
        return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
