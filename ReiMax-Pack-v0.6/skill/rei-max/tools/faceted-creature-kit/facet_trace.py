"""Snug part tracing: every traced piece is built from the picture's own flat facets (system Python, OpenCV).

Why (owner, 2026-11-29, Fire Griffin): the old tracing grew each stroke over the picture and cut the result
down to 10 corners, so outlines were loose straight lines that crossed into neighbouring pieces; hand-drawn
pieces were kept exactly as drawn (crossed diamonds); and nothing noticed when most of the body was untraced.

How:
1. `facets` splits the creature into its flat faces: colours are flattened (mean shift), every colour step
   and drawn black line is an edge, the faces between edges are grown back over the edges (watershed), tiny
   faces are merged into their closest neighbour, and neighbours of the same colour become one face.
2. `claim` builds each marked piece from WHOLE faces only: a stroke takes the faces it runs through, a hand
   outline takes the faces that lie mostly inside it. A face belongs to one piece only, so no two outlines
   can cross, and every outline follows real edges.
3. With `fill`, every face nobody marked becomes its own piece, named by its colour family, so the whole
   body is traced (torso plates, breast feathers, ruff, thighs, shins, back scales).
4. `stacking` reads which of two touching pieces lies on top: the lower one is shaded where the upper one
   overlaps it. Each piece gets a `layer` (0 = bottom) and the ids it lies `over`.
5. `audit` fails on untraced body area, outlines that do not hug their piece, and outlines that cross.
6. Every piece is labelled `surface`: "smooth" where the picture draws it smooth (beak, talons, bands, gold
   plates; the `smooth` job list) or "covered" (feathers, scales, fur, armour-like plates). A covered piece
   that spreads over more than COVERED_MAX of the body fails: a covered area must be separate pieces.
Approved line maps (line_map.py --inked) can be given as extra edges, so faces never bleed across a drawn
part, ridge or valley line.
"""
import cv2
import numpy as np

MEAN_SHIFT = (4, 6)         # spatial and colour reach of the flattening, enlarged-crop pixels
EDGE = 12                   # Lab gradient (Sobel) that counts as a facet edge: low, so the soft
                            # shading crease between two same-coloured feathers still parts them
OUTLINE = 55                # darker than this (brightest channel) is a drawn black line
BACKDROP_STEP = 20          # colour distance from the border colour that still counts as backdrop
MIN_FACET = 150             # smaller faces are merged into their closest neighbour (enlarged-crop pixels)
MERGE = 2.0                 # neighbouring faces closer than this (Lab) are one face. Kept tiny: two
                            # feathers of the same orange are still two pieces when an edge parts them
STROKE = 7                  # width of a marked stroke
STROKE_HIT = 12             # pixels a stroke must cover in a face to take it...
STROKE_SHARE = .03          # ...and this share of it, so grazing a big face does not take it
TONES = 16                  # colour groups; a change of group is an edge (soft feather creases)
INSIDE = .5                 # share of a face that must lie inside a hand outline for the outline to take it
EPSILON = 2.0               # outline simplification, pixels: small, so outlines hug their edges
COVER = .97                 # share of the creature that must be traced
SNUG = .85                  # least overlap (IoU) between an outline and its own pixels...
STRAY = 1.5                 # ...unless it strays no more than this many pixels from the edge on average
CROSS = .03                 # most of a piece that another piece's outline may cover
BAND = 4                    # pixels beside a shared border used to read shading
SHADE = .03                 # least difference in border shading that decides which piece is on top
SPECK = 200                 # untraced areas smaller than this are not reported
COVERED_MAX = .05           # a covered piece (feathers, scales, fur) bigger than this share of the body was
                            # traced as one smooth patch: it must be split into its own feathers or scales
SMOOTH = ('beak', 'eye', 'talon', 'claw', 'band', 'gold plate', 'chest plate', 'pauldron', 'chevron', 'crest',
          'plume', 'horn', 'tusk', 'gem', 'tooth', 'fang')   # types drawn smooth; everything else is covered
HALO = 6.0                  # Lab distance from the backdrop-to-neighbour blend that still counts as a rim
SLIVER = 5.0                # a face whose area / border length is below this is an edge halo, not a face


def backdrop_colour(picture: np.ndarray) -> np.ndarray:
    border = np.concatenate([picture[0], picture[-1], picture[:, 0], picture[:, -1]]).astype(np.float32)
    return np.median(border, axis=0)


def creature_mask(picture: np.ndarray) -> np.ndarray:
    """255 on the creature: everything except backdrop-coloured pixels joined to the crop border"""
    near = np.uint8(np.linalg.norm(picture.astype(np.float32) - backdrop_colour(picture), axis=2)
                    < BACKDROP_STEP) * 255
    count, labels = cv2.connectedComponents(near)
    edge = np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))
    outside = np.isin(labels, edge[edge > 0])
    return np.uint8(~outside) * 255


def _pairs(labels: np.ndarray) -> np.ndarray:
    """rows of (a, b, shared border length) for every two touching labels above 1"""
    # each pair is packed into one number (low * span + high): a flat sort gives the same sorted rows as
    # np.unique(axis=0), many times faster (2026-12-01)
    span = int(labels.max()) + 1
    found = []
    for a, b in ((labels[:, :-1], labels[:, 1:]), (labels[:-1], labels[1:])):
        keep = (a != b) & (a > 1) & (b > 1)
        low = np.minimum(a[keep], b[keep]).astype(np.int64)
        found.append(low * span + np.maximum(a[keep], b[keep]))
    every = np.concatenate(found)
    if not len(every):
        return np.zeros((0, 3), np.int64)
    keys, counts = np.unique(every, return_counts=True)
    return np.column_stack([keys // span, keys % span, counts])


def _root(parent: dict, x: int) -> int:
    while parent.get(x, x) != x:
        x = parent[x]
    return x


def _relabel(labels: np.ndarray, parent: dict) -> np.ndarray:
    table = np.arange(labels.max() + 1)
    for x in range(2, labels.max() + 1):
        table[x] = _root(parent, x)
    out = table[np.maximum(labels, 0)]
    out[labels <= 1] = labels[labels <= 1]
    return out


def _means(values: np.ndarray, labels: np.ndarray) -> tuple:
    flat = np.maximum(labels.ravel(), 0)
    size = np.bincount(flat, minlength=labels.max() + 1).astype(np.float64)
    mean = np.stack([np.bincount(flat, values[..., c].ravel(), minlength=labels.max() + 1)
                     for c in range(3)], axis=1) / np.maximum(size, 1)[:, None]
    return size, mean


def tone_edges(lab: np.ndarray, creature: np.ndarray) -> np.ndarray:
    """True where the colour group changes: the creature's colours are split into TONES groups (k-means)"""
    inside = creature > 0
    if inside.sum() < TONES * 10:
        return np.zeros(inside.shape, bool)
    samples = lab[inside]
    pick = samples[np.random.default_rng(7).choice(len(samples), min(len(samples), 40000), replace=False)]
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, .5)
    cv2.setRNGSeed(7)
    _, _, centres = cv2.kmeans(pick, TONES, None, criteria, 2, cv2.KMEANS_PP_CENTERS)
    group = np.full(inside.shape, -1, np.int32)
    # nearest centre, one centre at a time (same sums and first-wins ties as one big argmin, without the
    # pixels x centres x 3 array)
    best = np.full(len(samples), np.inf, np.float32)
    nearest = np.zeros(len(samples), np.int64)
    for index, centre in enumerate(centres):
        distance = ((samples - centre) ** 2).sum(axis=1)
        closer = distance < best
        best[closer], nearest[closer] = distance[closer], index
    group[inside] = nearest
    edge = np.zeros(inside.shape, bool)
    edge[:, 1:] |= group[:, 1:] != group[:, :-1]
    edge[1:] |= group[1:] != group[:-1]
    return edge & inside


def facets(picture: np.ndarray, creature: np.ndarray, lines: np.ndarray = None) -> np.ndarray:
    """int labels: 1 backdrop, 2.. one per flat face of the creature; `lines` (255 = drawn line) are edges too"""
    flat = cv2.pyrMeanShiftFiltering(picture, *MEAN_SHIFT)
    lab = cv2.cvtColor(flat, cv2.COLOR_BGR2LAB).astype(np.float32)
    grad = np.sqrt(sum(cv2.Sobel(lab, cv2.CV_32F, dx, dy, ksize=3) ** 2 for dx, dy in ((1, 0), (0, 1))).sum(axis=2))
    edge = (grad > EDGE) | (picture.max(axis=2) < OUTLINE) | tone_edges(lab, creature)
    if lines is not None:
        edge |= lines > 0
    inner = cv2.erode(np.uint8((creature > 0) & ~edge) * 255, np.ones((3, 3), np.uint8))
    count, seeds = cv2.connectedComponents(inner)
    markers = np.where(seeds > 0, seeds + 1, 0).astype(np.int32)
    markers[creature == 0] = 1
    labels = cv2.watershed(flat, markers)
    grown = cv2.dilate(np.where(labels > 0, labels, 0).astype(np.float32), np.ones((3, 3), np.uint8))
    labels = np.where(labels == -1, grown, labels).astype(np.int64)
    labels[creature == 0] = 1
    labels[labels < 1] = 1
    lab_picture = cv2.cvtColor(picture, cv2.COLOR_BGR2LAB).astype(np.float32)
    for _ in range(8):                          # merge tiny faces, then same-coloured neighbours
        size, mean = _means(lab_picture, labels)
        pairs = _pairs(labels)
        if not len(pairs):
            break
        distance = np.linalg.norm(mean[pairs[:, 0]] - mean[pairs[:, 1]], axis=1)
        parent, changed = {}, False
        # a tiny face joins its ONE closest-coloured neighbour; joining every neighbour would glue two big
        # faces together through it (that merged whole wings and chests into one piece)
        closest = {}
        for (a, b, _), d in zip(pairs.tolist(), distance):
            for small, other in ((a, b), (b, a)):
                if size[small] < MIN_FACET and size[small] <= size[other] and d < closest.get(small, (1e9, 0))[0]:
                    closest[small] = (d, other)
        joins = [(small, other) for small, (_, other) in closest.items()]
        joins += [(a, b) for (a, b, _), d in zip(pairs.tolist(), distance)
                  if d < MERGE and min(size[a], size[b]) >= MIN_FACET]
        for a, b in joins:
            ra, rb = _root(parent, a), _root(parent, b)
            if ra != rb:
                parent[max(ra, rb)] = min(ra, rb)
                changed = True
        if not changed:
            break
        labels = _relabel(labels, parent)
    labels = _drop_halos(labels, lab_picture, cv2.cvtColor(np.uint8([[backdrop_colour(picture)]]),
                                                       cv2.COLOR_BGR2LAB)[0, 0].astype(np.float32))
    return _drop_slivers(labels)


def _drop_halos(labels: np.ndarray, lab: np.ndarray, backdrop: np.ndarray) -> np.ndarray:
    """a face on the outer rim whose colour is only a blend of the backdrop and one neighbour (the soft edge
    an enlarged picture gets) joins that neighbour"""
    size, mean = _means(lab, labels)
    rim = set()
    for a, b in ((labels[:, :-1], labels[:, 1:]), (labels[:-1], labels[1:])):
        rim |= set(np.unique(np.concatenate([a[b == 1], b[a == 1]])).tolist())
    rim.discard(1)
    pairs = _pairs(labels)
    table = np.arange(labels.max() + 1)
    for face in rim:
        best = None
        for a, b, _ in pairs[(pairs[:, 0] == face) | (pairs[:, 1] == face)].tolist():
            other = b if a == face else a
            if size[other] <= size[face]:
                continue
            line = backdrop - mean[other]
            t = float(np.dot(mean[face] - mean[other], line) / max(np.dot(line, line), 1e-6))
            miss = float(np.linalg.norm(mean[other] + line * t - mean[face]))
            if 0 < t < 1 and miss < HALO and (best is None or miss < best[0]):
                best = (miss, other)
        if best:
            table[face] = best[1]
    return table[labels]


def _drop_slivers(labels: np.ndarray) -> np.ndarray:
    """thin halo faces along edges join the neighbour they share most border with; alone, they are backdrop"""
    for _ in range(3):
        border = np.zeros(labels.shape, bool)
        border[:, :-1] |= labels[:, :-1] != labels[:, 1:]
        border[:, 1:] |= labels[:, :-1] != labels[:, 1:]
        border[:-1] |= labels[:-1] != labels[1:]
        border[1:] |= labels[:-1] != labels[1:]
        size = np.bincount(labels.ravel(), minlength=labels.max() + 1)
        edge = np.bincount(labels[border], minlength=labels.max() + 1)
        thin = [f for f in range(2, labels.max() + 1) if size[f] and size[f] / max(edge[f], 1) < SLIVER]
        if not thin:
            break
        pairs = _pairs(labels)
        parent = {}
        for face in thin:
            touching = pairs[(pairs[:, 0] == face) | (pairs[:, 1] == face)]
            touching = touching[~np.isin(np.where(touching[:, 0] == face, touching[:, 1], touching[:, 0]), thin)]
            if len(touching):
                a, b, _ = touching[np.argmax(touching[:, 2])]
                parent[face] = b if a == face else a
            else:
                parent[face] = 1
        table = np.arange(labels.max() + 1)
        for face, to in parent.items():
            table[face] = to
        labels = table[labels]
    return labels


def claim(labels: np.ndarray, pieces: list) -> dict:
    """face -> index of the piece that owns it (strokes take what they run through, outlines what lies inside)"""
    best = {}
    faces = np.unique(labels[labels > 1])
    area = np.bincount(labels.ravel(), minlength=labels.max() + 1)
    height, width = labels.shape
    for index, (_, points, drawn) in enumerate(pieces):
        # drawn inside the mark's own box (its points widened past the stroke width): the same pixels as
        # drawing on the whole picture, because a mark never reaches outside that box (2026-12-01)
        shape = np.int32(points)
        reach = STROKE + 2
        left, top = max(0, int(shape[:, 0].min()) - reach), max(0, int(shape[:, 1].min()) - reach)
        right = min(width, int(shape[:, 0].max()) + reach + 1)
        bottom = min(height, int(shape[:, 1].max()) + reach + 1)
        if right <= left or bottom <= top:
            continue                                       # a mark wholly outside the picture takes nothing
        mark = np.zeros((bottom - top, right - left), np.uint8)
        if drawn:
            cv2.fillPoly(mark, [shape - (left, top)], 1)
        else:
            cv2.polylines(mark, [shape - (left, top)], False, 1, STROKE)
        hits = np.bincount(labels[top:bottom, left:right][mark > 0], minlength=labels.max() + 1)
        marked = max(int(mark.sum()), 1)                   # once per piece, not once per face (2026-12-01)
        touched = faces[hits[faces] > 0]                   # a face the mark never touches can never be claimed
        for face in touched:
            share = hits[face] / max(area[face], 1)
            along = hits[face] / marked                      # share of the stroke that lies in this face
            stroke_takes = hits[face] >= STROKE_HIT and (share >= STROKE_SHARE or along >= .25)
            enough = share >= INSIDE if drawn else stroke_takes
            if enough and hits[face] > best.get(face, (0, -1))[0]:
                best[face] = (hits[face], index)
    return {face: index for face, (_, index) in best.items()}


FAMILIES = ('dark plate', 'pale plate', 'red feather', 'orange feather', 'yellow feather', 'gold plate', 'other')


def family(bgr: np.ndarray) -> str:
    """a colour family name for an unmarked face"""
    h, s, v = cv2.cvtColor(np.uint8([[bgr]]), cv2.COLOR_BGR2HSV)[0, 0]
    if s < 70:
        return 'dark plate' if v < 120 else 'pale plate'
    if h < 8 or h > 170:
        return 'red feather'
    if h < 16:
        return 'orange feather'
    if h < 34:
        return 'yellow feather' if s > 200 and v > 200 else 'gold plate'
    return 'other'


class Mask:
    """One piece's pixels (0/255) kept in the smallest box that holds them, inside a picture of `shape`.
    Every sum and outline below is worked inside these boxes: the same numbers as on whole-picture masks
    (everything outside a box is empty), without hundreds of full-size masks (2026-12-01)."""
    __slots__ = ('top', 'left', 'sub', 'shape')

    def __init__(self, top: int, left: int, sub: np.ndarray, shape: tuple):
        if sub.dtype != np.uint8:
            sub = np.uint8(sub > 0) * 255
        x, y, w, h = cv2.boundingRect(np.ascontiguousarray(sub))
        self.shape = tuple(shape[:2])
        if w == 0 or h == 0:
            self.top, self.left, self.sub = 0, 0, np.zeros((0, 0), np.uint8)
        else:
            self.top, self.left = top + y, left + x
            self.sub = np.ascontiguousarray(sub[y:y + h, x:x + w])

    def count(self) -> int:
        return int(np.count_nonzero(self.sub))

    def roi(self, pad: int, extra: np.ndarray = None) -> tuple:
        """(top, bottom, left, right) of the pixels (and extra points) widened by pad, clipped to the picture"""
        ys, xs = [], []
        if self.sub.size:
            ys += [self.top, self.top + self.sub.shape[0] - 1]
            xs += [self.left, self.left + self.sub.shape[1] - 1]
        if extra is not None and len(extra):
            extra = np.asarray(extra)
            xs += [int(extra[:, 0].astype(int).min()), int(extra[:, 0].astype(int).max())]
            ys += [int(extra[:, 1].astype(int).min()), int(extra[:, 1].astype(int).max())]
        if not xs:
            return None
        h, w = self.shape
        return max(0, min(ys) - pad), min(h, max(ys) + pad + 1), max(0, min(xs) - pad), min(w, max(xs) + pad + 1)

    def window(self, top: int, bottom: int, left: int, right: int) -> np.ndarray:
        """the piece's pixels inside a window of the picture (zeros elsewhere)"""
        out = np.zeros((bottom - top, right - left), np.uint8)
        if self.sub.size:
            t, b = max(top, self.top), min(bottom, self.top + self.sub.shape[0])
            l, r = max(left, self.left), min(right, self.left + self.sub.shape[1])
            if t < b and l < r:
                out[t - top:b - top, l - left:r - left] = \
                    self.sub[t - self.top:b - self.top, l - self.left:r - self.left]
        return out

    def of(self, picture: np.ndarray) -> np.ndarray:
        """the picture's values under the piece, in the same order as picture[full_mask > 0]"""
        if not self.sub.size:
            return picture[:0, 0]
        h, w = self.sub.shape
        return picture[self.top:self.top + h, self.left:self.left + w][self.sub > 0]

    def full(self) -> np.ndarray:
        return self.window(0, self.shape[0], 0, self.shape[1])


def _boxed(mask) -> Mask:
    return mask if isinstance(mask, Mask) else Mask(0, 0, mask, mask.shape)


def _roi(mask, pad: int, extra: np.ndarray = None) -> tuple:
    """(top, bottom, left, right) of the mask's pixels (and extra points) widened by pad, clipped to the image"""
    return _boxed(mask).roi(pad, extra)


def _corners(contour: np.ndarray) -> np.ndarray:
    allowed = min(EPSILON * 2, max(EPSILON, .006 * cv2.arcLength(contour, True)))   # grows with size
    return cv2.approxPolyDP(contour, allowed, True)[:, 0, :]


def _snug(points: np.ndarray, mask: np.ndarray) -> float:
    shape = np.zeros(mask.shape, np.uint8)
    cv2.fillPoly(shape, [np.int32(points)], 255)
    return ((shape > 0) & (mask > 0)).sum() / max(((shape > 0) | (mask > 0)).sum(), 1)


ROI_PAD = 10                # pixels round a piece's box: more than the outline blur reaches (sigma 2 = 6 px)
EXACT_STEPS = (1.0, .5)     # outline simplification of the auto-fix levels 1 and 2; level 3 keeps every corner
EXACT_LEVELS = len(EXACT_STEPS) + 1


def outline(mask, exact: int = 0) -> tuple:
    """the largest outline of a mask, hugging it, and the share of the mask it leaves out. Smoothed first
    (no stair-steps); a thin piece that smoothing would eat keeps its exact edge instead.
    exact 1..3 (used by the auto-fix for loose or crossing outlines): follow the pixel edge ever more closely,
    level 3 keeping every corner of the pixel outline.
    Worked inside the piece's own box: same result as the whole image, much faster (2026-12-01)."""
    piece = _boxed(mask)
    box = piece.roi(ROI_PAD)
    if box is None:
        return None, 1.0
    top, bottom, left, right = box
    mask = piece.window(top, bottom, left, right)
    raw = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    if not raw:
        return None, 1.0
    if exact <= 0:
        smooth = np.uint8(cv2.GaussianBlur(mask, (0, 0), 2.0) > 127) * 255
        soft = cv2.findContours(smooth, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
        corners = _corners(max(soft, key=cv2.contourArea)) if soft else None
        if corners is None or len(corners) < 3 or _snug(corners, mask) < SNUG:
            corners = _corners(max(raw, key=cv2.contourArea))
    elif exact < EXACT_LEVELS:
        corners = cv2.approxPolyDP(max(raw, key=cv2.contourArea), EXACT_STEPS[exact - 1], True)[:, 0, :]
    else:
        simple = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
        corners = max(simple, key=cv2.contourArea)[:, 0, :]
    corners = corners + np.array([left, top], corners.dtype)
    count, parts, stats, _ = cv2.connectedComponentsWithStats(mask)
    largest = stats[1:, 4].max() if count > 1 else 0
    return corners, 1 - largest / max((mask > 0).sum(), 1)


def stacking(masks: list, picture: np.ndarray) -> tuple:
    """layer per piece (0 = bottom) and, per piece, the pieces it lies over, read from shading at borders.
    Only touching pairs are compared, each inside its own small box."""
    masks = [_boxed(m) for m in masks]
    value = cv2.cvtColor(picture, cv2.COLOR_BGR2HSV)[..., 2].astype(np.float32)
    owner = np.zeros(picture.shape[:2], np.int64)
    for i, mask in enumerate(masks, start=2):
        if mask.sub.size:
            h, w = mask.sub.shape
            owner[mask.top:mask.top + h, mask.left:mask.left + w][mask.sub > 0] = i
    over = [set() for _ in masks]
    ring = np.ones((2 * BAND + 1, 2 * BAND + 1), np.uint8)
    # each piece's box widened by BAND (the ring's reach) and its whole-piece shading, worked out once
    boxes = [mask.roi(BAND) for mask in masks]
    wholes = [mask.of(value).mean() if box is not None else 0.0 for mask, box in zip(masks, boxes)]
    for a, b, length in _pairs(owner).tolist():
        if length < 3 * BAND:
            continue
        ia, ib = a - 2, b - 2
        shade = []
        for me, other in ((ia, ib), (ib, ia)):
            if boxes[me] is None:
                shade.append(0)
                continue
            top, bottom, left, right = boxes[me]
            near = (masks[me].window(top, bottom, left, right) > 0) & \
                (cv2.dilate(masks[other].window(top, bottom, left, right), ring) > 0)
            whole = wholes[me]
            shade.append((whole - value[top:bottom, left:right][near].mean()) / max(whole, 1)
                         if near.any() else 0)
        if abs(shade[0] - shade[1]) < SHADE:
            continue
        top, bottom = (ib, ia) if shade[0] > shade[1] else (ia, ib)
        over[top].add(bottom)
    layer = [0] * len(masks)
    for _ in range(len(masks)):                 # longest chain from the bottom; loops stop at the cap
        changed = False
        for top, unders in enumerate(over):
            want = max((layer[u] + 1 for u in unders), default=0)
            if layer[top] < want < len(masks):
                layer[top], changed = want, True
        if not changed:
            break
    return layer, over


CELL = 64                   # grid cell (pixels) of the spatial index the crossing check uses


def _crossings(name: str, drawn: list, outlines: list) -> tuple:
    """(problems, {piece: pieces whose outline covers it}) for outlines that cross other outlines.
    drawn[i] = (top, left, filled outline inside its box) or None. Only pieces whose boxes share a grid cell
    are compared (a spatial index): the same answer as comparing every pair, without n x n work."""
    grid = {}
    for j, other in enumerate(drawn):
        if other is None:
            continue
        top, left, shape = other
        for cy in range(top // CELL, (top + shape.shape[0] - 1) // CELL + 1):
            for cx in range(left // CELL, (left + shape.shape[1] - 1) // CELL + 1):
                grid.setdefault((cy, cx), []).append(j)
    sizes = [d[2].sum() if d is not None else 0 for d in drawn]
    problems, crossing = [], {}
    for i, points in enumerate(outlines):
        if drawn[i] is None or not sizes[i]:
            continue
        top, left, shape = drawn[i]
        bottom, right = top + shape.shape[0], left + shape.shape[1]
        near = set()
        for cy in range(top // CELL, (bottom - 1) // CELL + 1):
            for cx in range(left // CELL, (right - 1) // CELL + 1):
                near.update(grid.get((cy, cx), ()))
        near.discard(i)
        overlap = np.zeros(shape.shape, bool)
        crossers = set()
        for j in sorted(near):
            otop, oleft, oshape = drawn[j]
            t, b = max(top, otop), min(bottom, otop + oshape.shape[0])
            l, r = max(left, oleft), min(right, oleft + oshape.shape[1])
            if t >= b or l >= r:
                continue
            both = shape[t - top:b - top, l - left:r - left] & oshape[t - otop:b - otop, l - oleft:r - oleft]
            if not both.any():
                continue
            # a piece set inside another (a stud on a plate, an eye in the head) lies on top of it: not a crossing
            if both.sum() >= .9 * sizes[j] or both.sum() >= .9 * sizes[i]:
                continue
            overlap[t - top:b - top, l - left:r - left] |= both
            crossers.add(j)
        crossed = overlap.sum() / sizes[i]
        edge = cv2.arcLength(np.float32(points), True) if points is not None and len(points) >= 3 else 1
        if crossed > CROSS and overlap.sum() / edge > STRAY:     # more than a shared hairline along the border
            problems.append(f'{name} piece {i + 1}: outline crosses other pieces ({crossed:.0%} of it)')
            crossing[i] = crossers
    return problems, crossing


def audit(name: str, creature: np.ndarray, masks: list, outlines: list, details: dict = None) -> list:
    """problems that must fail the trace: untraced body, loose outlines, crossing outlines.
    details (optional dict) receives 'coverage', 'loose' (piece indexes) and 'crossing' ({piece: crossers})."""
    masks = [_boxed(m) for m in masks]
    problems = []
    covered = np.zeros(creature.shape, bool)
    for mask in masks:
        if mask.sub.size:
            h, w = mask.sub.shape
            covered[mask.top:mask.top + h, mask.left:mask.left + w] |= mask.sub > 0
    body = creature > 0
    share = (covered & body).sum() / max(body.sum(), 1)
    if share < COVER:
        _, _, stats, _ = cv2.connectedComponentsWithStats(np.uint8(body & ~covered) * 255)
        big = sorted((s for s in stats[1:] if s[4] >= SPECK), key=lambda s: -s[4])[:6]
        where = ', '.join(f'{w}x{h} at ({x},{y})' for x, y, w, h, _ in big)
        problems.append(f'{name}: only {share:.0%} of the body is traced (need {COVER:.0%}); untraced: {where}')
    # every piece is worked inside its own box (piece pixels and outline corners, widened by 1): the same
    # sums as on the whole image, because everything outside the box is empty (2026-12-01)
    drawn, loose = [], set()                    # (top, left, filled outline inside the box), or None
    for i, (mask, points) in enumerate(zip(masks, outlines)):
        has_points = points is not None and len(points) >= 3
        box = mask.roi(1, np.int32(points) if has_points else None)
        if box is None:
            drawn.append(None)
            continue
        top, bottom, left, right = box
        sub = mask.window(top, bottom, left, right)
        filled = np.zeros(sub.shape, np.uint8)
        outer = cv2.findContours(sub, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
        if outer:
            cv2.drawContours(filled, [max(outer, key=cv2.contourArea)], -1, 255, -1)
        shape = np.zeros(sub.shape, np.uint8)
        if has_points:
            cv2.fillPoly(shape, [np.int32(points) - (left, top)], 255)
        union = ((shape > 0) | (filled > 0)).sum()
        snug = ((shape > 0) & (filled > 0)).sum() / max(union, 1)
        edge = cv2.arcLength(np.float32(points), True) if has_points else 1
        stray = ((shape > 0) ^ (filled > 0)).sum() / max(edge, 1)      # average distance off the real edge
        if snug < SNUG and stray > STRAY:
            problems.append(f'{name} piece {i + 1}: outline is loose (overlap {snug:.0%} with its own pixels)')
            loose.add(i)
        drawn.append((top, left, shape > 0))
    crossed, crossing = _crossings(name, drawn, outlines)
    problems += crossed
    if details is not None:
        details.update(coverage=float(share), loose=loose, crossing=crossing)
    return problems


SIDE_TAGS = {'l', 'r', 'left', 'right'}


def _words(text: str) -> list:
    return text.lower().replace('_', ' ').split()


def _untagged(kind: str) -> str:
    """the type without a trailing side or number tag: "fang L" -> "fang", "plate 2" -> "plate" """
    words = _words(kind)
    while len(words) > 1 and (words[-1] in SIDE_TAGS or words[-1].isdigit()):
        words.pop()
    return ' '.join(words)


def _has_words(kind: str, entry: str) -> bool:
    """entry's words appear together, as whole words, in kind (the last may take a plural s)"""
    have, want = _words(kind), _words(entry)
    if not want:
        return False
    for start in range(len(have) - len(want) + 1):
        part = have[start:start + len(want)]
        if part[:-1] == want[:-1] and part[-1] in (want[-1], want[-1] + 's', want[-1] + 'es'):
            return True
    return False


def surface(kind: str, smooth: tuple = SMOOTH) -> str:
    """"smooth" when the type is listed smooth, else "covered". A listed name matches the whole type, or the
    type without a side or number tag ("fang L"); the kit's own generic words (SMOOTH) also match as whole words
    anywhere ("left talon", "claws"). Never part of a longer name: a job listing "chest" smooth must not make
    "chest tuft" smooth (the renamed-type trap, Sabretooth 2026-12-01)."""
    plain, base = ' '.join(_words(kind)), _untagged(kind)
    for entry in smooth:
        listed = ' '.join(_words(entry))
        if plain == listed or base == listed or (entry in SMOOTH and _has_words(kind, entry)):
            return 'smooth'
    return 'covered'


def smooth_name_problems(view: str, kinds: list, smooth: tuple) -> list:
    """a job smooth name that matches a covered type only in part ("chest" vs "chest tuft"): the
    renamed-type trap. It must be resolved by listing the exact name, so it fails the trace."""
    problems = []
    for entry in smooth:
        if entry in SMOOTH:
            continue
        listed = ' '.join(_words(entry))
        partial = sorted({k for k in kinds if surface(k, smooth) == 'covered'
                          and (_has_words(k, entry) or listed in ' '.join(_words(k)))})
        if partial:
            problems.append(f'{view}: smooth name "{entry}" matches {", ".join(partial[:4])} only in part; '
                            'list the exact type names that are smooth (a renamed type keeps its old smooth name?)')
    return problems


ENCLOSED_STEP = 2 * BACKDROP_STEP   # colour distance from the backdrop of a walled-off backdrop area...
ENCLOSED_GREY = 12                  # ...that is grey like it (largest channel difference)
ENCLOSED_SIZE = 2 * SPECK           # ...and big enough to matter (pixels)
FRAME = .9                          # an unmarked piece along a crop edge this long is the sheet's frame line


def enclosed_backdrop(colour, backdrop: np.ndarray) -> bool:
    """a grey area within ENCLOSED_STEP of the backdrop colour: backdrop walled off from the border (by a
    floor-shadow band or a tight box), which the tracer would otherwise count as body (Sabretooth, 199,199,201)"""
    colour = np.asarray(colour, np.float32)
    return float(np.linalg.norm(colour - np.asarray(backdrop, np.float32))) < ENCLOSED_STEP \
        and float(colour.max() - colour.min()) <= ENCLOSED_GREY


def backdrop_faces(picture: np.ndarray, labels: np.ndarray) -> list:
    """faces that are walled-off backdrop: grey, within ENCLOSED_STEP of the backdrop colour, at least
    MIN_FACET big. The backdrop darkens near a floor shadow (Sabretooth: 193-201 against 213), so the gaps
    between legs that a shadow line walls off miss the plain BACKDROP_STEP test and were traced as body."""
    size, mean = _means(picture.astype(np.float32), labels)
    backdrop = backdrop_colour(picture)
    return [int(face) for face in range(2, len(size)) if size[face] >= MIN_FACET
            and enclosed_backdrop(mean[face], backdrop)]


def prepare(picture: np.ndarray, lines: np.ndarray = None, holes: list = None) -> tuple:
    """(creature mask, face labels) of one crop: the slow part of a trace, worked out once per view.
    Walled-off backdrop faces become backdrop (label 1); holes (optional list) receives (pixels, colour) of each."""
    creature = creature_mask(picture)
    labels = facets(picture, creature, lines)
    walled = backdrop_faces(picture, labels)
    if walled:
        _, mean = _means(picture.astype(np.float32), labels)
        for face in walled:
            if holes is not None:
                holes.append((int((labels == face).sum()), [int(c) for c in mean[face]]))
        labels[np.isin(labels, walled)] = 1
    creature[labels == 1] = 0                       # edge halos (and walled-off backdrop) given back
    return creature, labels


def prepared_holes(prepared: tuple) -> list:
    """the walled-off backdrop areas a prepare() call left out, when it was given a holes list as third item"""
    return prepared[2] if len(prepared) > 2 else []


def _face_boxes(labels: np.ndarray) -> dict:
    """face -> (top, bottom, left, right) inclusive, for every label in the picture"""
    width = labels.shape[1]
    flat = labels.ravel()
    order = np.argsort(flat, kind='stable')
    ordered = flat[order]
    starts = np.flatnonzero(np.r_[True, ordered[1:] != ordered[:-1]])
    ys, xs = np.divmod(order, width)
    found = zip(ordered[starts].tolist(), np.minimum.reduceat(ys, starts).tolist(),
                np.maximum.reduceat(ys, starts).tolist(), np.minimum.reduceat(xs, starts).tolist(),
                np.maximum.reduceat(xs, starts).tolist())
    return {face: (t, b, l, r) for face, t, b, l, r in found}


def _group_masks(view: str, picture: np.ndarray, labels: np.ndarray, groups: list, boxes: dict) -> tuple:
    """one Mask per piece (a group that comes apart gives one piece per part), its type, and marked by hand"""
    height, width = labels.shape
    masks, kinds, marked = [], [], []
    for faces, kind, by_hand in groups:
        # the group's box widened by 2: closing (3x3) never reaches past its own box, so this equals
        # closing the whole picture
        top = max(0, min(boxes[f][0] for f in faces) - 2)
        bottom = min(height, max(boxes[f][1] for f in faces) + 3)
        left = max(0, min(boxes[f][2] for f in faces) - 2)
        right = min(width, max(boxes[f][3] for f in faces) + 3)
        inside = np.uint8(np.isin(labels[top:bottom, left:right], faces)) * 255
        mask = cv2.morphologyEx(inside, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        count, parts, stats, _ = cv2.connectedComponentsWithStats(mask)
        if count < 2:
            continue
        keep = [part for part in range(1, count) if stats[part, 4] >= MIN_FACET // 3] or \
            [1 + int(np.argmax(stats[1:, 4]))]
        keep.sort(key=lambda part: -stats[part, 4])
        if by_hand and len(keep) > 1:
            print(f'NOTE {view}: the marked {kind} also touched {len(keep) - 1} separate face(s); '
                  'they are traced on their own')
        for n, part in enumerate(keep):             # a piece that comes apart: one piece per part
            one = np.uint8(parts == part) * 255
            main = by_hand and n == 0
            masks.append(Mask(top, left, one, labels.shape))
            kinds.append(kind if main or not by_hand
                         else family(picture[top:bottom, left:right][one > 0].mean(axis=0)))
            marked.append(main)
    return masks, kinds, marked


def _neighbour(i: int, masks: list) -> int:
    """the piece sharing the longest border with piece i, or None"""
    top, bottom, left, right = masks[i].roi(2)
    owner = np.zeros((bottom - top, right - left), np.int64)
    for j, mask in enumerate(masks):
        if j != i and mask.sub.size:
            owner[mask.window(top, bottom, left, right) > 0] = j + 2
    mine = masks[i].window(top, bottom, left, right)
    near = (cv2.dilate(mine, np.ones((3, 3), np.uint8)) > 0) & (mine == 0)
    counts = np.bincount(owner[near].ravel(), minlength=2)
    counts[:2] = 0
    return int(np.argmax(counts)) - 2 if counts.max() > 0 else None


def _settle(view: str, creature: np.ndarray, masks: list, kinds: list, marked: list, shapes: list) -> list:
    """Auto-fix for loose or crossing outlines (no hand work): redraw the piece on its exact pixel edges, one
    level closer each round (then the pieces whose outlines cover it); a fill or lock piece that still fails
    joins the neighbour it shares most border with. The lists are changed in place; returns notes."""
    level = [0] * len(masks)
    notes = []
    for _ in range(4 * EXACT_LEVELS):
        details = {}
        audit(view, creature, masks, [p for p, _ in shapes], details)
        bad = sorted(details['loose'] | set(details['crossing']))
        if not bad:
            break
        raised = set()
        for i in bad:
            targets = [i] if level[i] < EXACT_LEVELS else sorted(details['crossing'].get(i, ()))
            for j in targets:
                if level[j] < EXACT_LEVELS and j not in raised:
                    level[j] += 1
                    raised.add(j)
                    shapes[j] = (outline(masks[j], level[j])[0], shapes[j][1])
        if raised:
            continue
        loners = [i for i in bad if not marked[i]]
        if not loners:
            break
        i = loners[0]
        j = _neighbour(i, masks)
        if j is None:
            break
        top, bottom, left, right = masks[i].roi(0)
        t2, b2, l2, r2 = masks[j].roi(0)
        top, bottom, left, right = min(top, t2), max(bottom, b2), min(left, l2), max(right, r2)
        both = masks[i].window(top, bottom, left, right) | masks[j].window(top, bottom, left, right)
        notes.append(f'{view}: a {kinds[i]} piece whose outline stayed loose or crossing was joined to the '
                     f'{kinds[j]} beside it')
        masks[j] = Mask(top, left, both, creature.shape)
        shapes[j] = outline(masks[j], level[j])
        for listed in (masks, kinds, marked, shapes, level):
            del listed[i]
    for kind, step in zip(kinds, level):
        if step:
            notes.append(f'{view}: a {kind} outline was redrawn closer to its pixel edges (auto-fix level {step})')
    return notes


def trace_view(view: str, picture: np.ndarray, pieces: list, fill: bool = True, lines: np.ndarray = None,
               smooth: tuple = SMOOTH, prepared: tuple = None, finish: bool = True, report: dict = None) -> tuple:
    """(found pieces for pieces.json, problems). pieces = [(type, points, drawn_by_hand), ...]
    prepared: prepare()'s result, to trace one crop several times without finding its faces again.
    finish False: only the pieces' types and outlines (no auto-fix, layers or audit), for a first pass.
    report (optional dict) receives coverage, piece count and the auto-fix notes."""
    holes = []
    creature, labels = prepared[:2] if prepared is not None else prepare(picture, lines, holes)
    creature = creature.copy()
    owner = claim(labels, pieces)
    groups = []                                     # (faces, type, marked by hand)
    for index, (kind, points, _) in enumerate(pieces):
        faces = [face for face, i in owner.items() if i == index]
        if faces:
            groups.append((faces, kind, True))
        else:
            print(f'NOTE {view}: the {kind} marked at {points[0]} took no face (a neighbouring mark owns them)')
    problems = []
    _, mean = _means(picture.astype(np.float32), labels)
    backdrop = backdrop_colour(picture)
    boxes = _face_boxes(labels)
    for face in sorted(f for f in boxes if f > 1):
        if face in owner:
            continue
        if np.linalg.norm(mean[face] - backdrop) < BACKDROP_STEP:
            top, bottom, left, right = boxes[face]           # an enclosed see-through hole, not body
            window = creature[top:bottom + 1, left:right + 1]
            window[labels[top:bottom + 1, left:right + 1] == face] = 0
        elif fill:
            groups.append(([face], family(mean[face]), False))
    masks, kinds, marked = _group_masks(view, picture, labels, groups, boxes)
    shapes = [outline(mask) for mask in masks]
    for kind, by_hand, (points, lost) in zip(kinds, marked, shapes):
        if by_hand and points is not None and lost > .1:
            problems.append(f'{view}: a {kind} piece falls apart ({lost:.0%} outside its main outline); '
                            'mark it with a shorter stroke')
    numbers, ids = {}, []
    if not finish:
        for kind in kinds:
            numbers[kind] = numbers.get(kind, 0) + 1
            ids.append(f'{view}-{kind}-{numbers[kind]:02d}')
        return [{'id': ids[i], 'view': view, 'type': kind, 'points': points.tolist()}
                for i, (kind, (points, _)) in enumerate(zip(kinds, shapes)) if points is not None], problems
    notes = [f'{view}: a walled-off backdrop area ({size} px, colour {", ".join(map(str, colour))}) was left '
             'out as see-through, not body' for size, colour in (holes if prepared is None else prepared_holes(prepared))]
    notes += _settle(view, creature, masks, kinds, marked, shapes)
    for note in notes:
        print('FIXED', note)
    layer, over = stacking(masks, picture)
    for kind in kinds:
        numbers[kind] = numbers.get(kind, 0) + 1
        ids.append(f'{view}-{kind}-{numbers[kind]:02d}')
    body = max((creature > 0).sum(), 1)
    colours = [mask.of(picture).mean(axis=0) if mask.sub.size else np.zeros(3) for mask in masks]
    for i, kind in enumerate(kinds):
        share = masks[i].count() / body
        if surface(kind, smooth) == 'covered' and share > COVERED_MAX:
            problems.append(f'{ids[i]}: a covered area ({kind}) is traced as one piece over {share:.0%} of the body; '
                            'mark its feathers, scales or plates one by one')
    for i, kind in enumerate(kinds):
        if not marked[i] and masks[i].count() >= ENCLOSED_SIZE and enclosed_backdrop(colours[i], backdrop):
            top, _, left, _ = masks[i].roi(0)
            problems.append(f'{ids[i]}: a backdrop-coloured area ({", ".join(str(int(c)) for c in colours[i])}) '
                            f'at ({left},{top}) is walled off and traced as body; the box probably takes in a '
                            'floor shadow or cuts the backdrop off from the border')
    height, width = creature.shape
    for i, kind in enumerate(kinds):
        box = masks[i].roi(0)
        if marked[i] or box is None:
            continue
        top, bottom, left, right = box
        if (right - left >= FRAME * width and (top == 0 or bottom == height)) or \
                (bottom - top >= FRAME * height and (left == 0 or right == width)):
            problems.append(f'{ids[i]}: a {kind} piece runs along the whole crop edge: a frame or rule line of '
                            'the sheet is traced as body; the box must stop inside the frame')
    problems += smooth_name_problems(view, kinds, smooth)
    found = [{'id': ids[i], 'view': view, 'type': kind, 'surface': surface(kind, smooth),
              'points': points.tolist(), 'edge': 'snapped',
              'layer': layer[i], 'over': sorted(ids[j] for j in over[i]),
              'colour': [int(c) for c in colours[i]]}
             for i, (kind, (points, _)) in enumerate(zip(kinds, shapes)) if points is not None]
    details = {}
    problems += audit(view, creature, masks, [p for p, _ in shapes], details)
    if report is not None:
        report.update(coverage=round(details['coverage'], 4), pieces=len(found), fixed=notes,
                      loose=len(details['loose']), crossing=len(details['crossing']))
    return found, problems


def polygon_checks(pieces: list, size: list) -> tuple:
    """(problems, numbers) worked out from one view of pieces.json alone (no picture needed), for a gate:
    outlines with fewer than 3 corners, outlines that cross (the same rule as audit), and covered pieces
    over COVERED_MAX of the traced area. size = [width, height] of the traced crop."""
    width, height = size
    problems, drawn, outlines = [], [], []
    union = np.zeros((height, width), bool)
    for piece in pieces:
        points = np.int32(piece['points'])
        box = None
        if len(points) >= 3:
            left, top = max(0, int(points[:, 0].min()) - 1), max(0, int(points[:, 1].min()) - 1)
            right, bottom = min(width, int(points[:, 0].max()) + 2), min(height, int(points[:, 1].max()) + 2)
            box = (top, bottom, left, right) if right > left and bottom > top else None
        if box is None:
            problems.append(f'{piece["id"]}: outline has fewer than 3 corners or lies outside the picture')
            drawn.append(None)
            outlines.append(None)
            continue
        top, bottom, left, right = box
        shape = np.zeros((bottom - top, right - left), np.uint8)
        cv2.fillPoly(shape, [points - (left, top)], 255)
        drawn.append((top, left, shape > 0))
        outlines.append(points)
        union[top:bottom, left:right] |= shape > 0
    _, crossing = _crossings('view', drawn, outlines)
    problems += [f'{pieces[i]["id"]}: outline crosses other pieces' for i in sorted(crossing)]
    area = max(int(union.sum()), 1)
    biggest = 0.0
    for piece, d in zip(pieces, drawn):
        if d is None or piece.get('surface') != 'covered':
            continue
        share = d[2].sum() / area
        biggest = max(biggest, share)
        if share > COVERED_MAX:
            problems.append(f'{piece["id"]}: a covered piece spreads over {share:.0%} of the traced area '
                            f'(most {COVERED_MAX:.0%})')
    return problems, {'pieces': len(pieces), 'largest_covered': round(biggest, 4)}
