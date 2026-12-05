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
    found = []
    for a, b in ((labels[:, :-1], labels[:, 1:]), (labels[:-1], labels[1:])):
        keep = (a != b) & (a > 1) & (b > 1)
        found.append(np.stack([np.minimum(a[keep], b[keep]), np.maximum(a[keep], b[keep])], axis=1))
    every = np.concatenate(found)
    if not len(every):
        return np.zeros((0, 3), np.int64)
    pairs, counts = np.unique(every, axis=0, return_counts=True)
    return np.column_stack([pairs, counts])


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
    group[inside] = np.argmin(((samples[:, None, :] - centres[None]) ** 2).sum(axis=2), axis=1)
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
    for index, (_, points, drawn) in enumerate(pieces):
        mark = np.zeros(labels.shape, np.uint8)
        if drawn:
            cv2.fillPoly(mark, [np.int32(points)], 1)
        else:
            cv2.polylines(mark, [np.int32(points)], False, 1, STROKE)
        hits = np.bincount(labels[mark > 0], minlength=labels.max() + 1)
        for face in faces:
            share = hits[face] / max(area[face], 1)
            along = hits[face] / max(mark.sum(), 1)          # share of the stroke that lies in this face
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


def _corners(contour: np.ndarray) -> np.ndarray:
    allowed = min(EPSILON * 2, max(EPSILON, .006 * cv2.arcLength(contour, True)))   # grows with size
    return cv2.approxPolyDP(contour, allowed, True)[:, 0, :]


def _snug(points: np.ndarray, mask: np.ndarray) -> float:
    shape = np.zeros(mask.shape, np.uint8)
    cv2.fillPoly(shape, [np.int32(points)], 255)
    return ((shape > 0) & (mask > 0)).sum() / max(((shape > 0) | (mask > 0)).sum(), 1)


def outline(mask: np.ndarray) -> tuple:
    """the largest outline of a mask, hugging it, and the share of the mask it leaves out. Smoothed first
    (no stair-steps); a thin piece that smoothing would eat keeps its exact edge instead"""
    raw = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    if not raw:
        return None, 1.0
    smooth = np.uint8(cv2.GaussianBlur(mask, (0, 0), 2.0) > 127) * 255
    soft = cv2.findContours(smooth, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    corners = _corners(max(soft, key=cv2.contourArea)) if soft else None
    if corners is None or len(corners) < 3 or _snug(corners, mask) < SNUG:
        corners = _corners(max(raw, key=cv2.contourArea))
    count, parts, stats, _ = cv2.connectedComponentsWithStats(mask)
    largest = stats[1:, 4].max() if count > 1 else 0
    return corners, 1 - largest / max((mask > 0).sum(), 1)


def stacking(masks: list, picture: np.ndarray) -> tuple:
    """layer per piece (0 = bottom) and, per piece, the pieces it lies over, read from shading at borders"""
    value = cv2.cvtColor(picture, cv2.COLOR_BGR2HSV)[..., 2].astype(np.float32)
    owner = np.zeros(picture.shape[:2], np.int64)
    for i, mask in enumerate(masks, start=2):
        owner[mask > 0] = i
    over = [set() for _ in masks]
    ring = np.ones((2 * BAND + 1, 2 * BAND + 1), np.uint8)
    for a, b, length in _pairs(owner).tolist():
        if length < 3 * BAND:
            continue
        ia, ib = a - 2, b - 2
        shade = []
        for me, other in ((ia, ib), (ib, ia)):
            near = (masks[me] > 0) & (cv2.dilate(masks[other], ring) > 0)
            whole = value[masks[me] > 0].mean()
            shade.append((whole - value[near].mean()) / max(whole, 1) if near.any() else 0)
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


def audit(name: str, creature: np.ndarray, masks: list, outlines: list) -> list:
    """problems that must fail the trace: untraced body, loose outlines, crossing outlines"""
    problems = []
    covered = np.zeros(creature.shape, bool)
    for mask in masks:
        covered |= mask > 0
    body = creature > 0
    share = (covered & body).sum() / max(body.sum(), 1)
    if share < COVER:
        _, _, stats, _ = cv2.connectedComponentsWithStats(np.uint8(body & ~covered) * 255)
        big = sorted((s for s in stats[1:] if s[4] >= SPECK), key=lambda s: -s[4])[:6]
        where = ', '.join(f'{w}x{h} at ({x},{y})' for x, y, w, h, _ in big)
        problems.append(f'{name}: only {share:.0%} of the body is traced (need {COVER:.0%}); untraced: {where}')
    drawn = []
    for i, (mask, points) in enumerate(zip(masks, outlines)):
        filled = np.zeros(creature.shape, np.uint8)
        outer = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
        if outer:
            cv2.drawContours(filled, [max(outer, key=cv2.contourArea)], -1, 255, -1)
        mask = filled
        shape = np.zeros(creature.shape, np.uint8)
        if points is not None and len(points) >= 3:
            cv2.fillPoly(shape, [np.int32(points)], 255)
        union = ((shape > 0) | (mask > 0)).sum()
        snug = ((shape > 0) & (mask > 0)).sum() / max(union, 1)
        edge = cv2.arcLength(np.float32(points), True) if points is not None and len(points) >= 3 else 1
        stray = ((shape > 0) ^ (mask > 0)).sum() / max(edge, 1)      # average distance off the real edge
        if snug < SNUG and stray > STRAY:
            problems.append(f'{name} piece {i + 1}: outline is loose (overlap {snug:.0%} with its own pixels)')
        drawn.append(shape > 0)
    boxes = [cv2.boundingRect(np.uint8(d)) for d in drawn]
    for i, (shape, points) in enumerate(zip(drawn, outlines)):
        if not shape.any():
            continue
        overlap = np.zeros(shape.shape, bool)
        x, y, w, h = boxes[i]
        for j, other in enumerate(drawn):
            ox, oy, ow, oh = boxes[j]
            if j == i or ox > x + w or x > ox + ow or oy > y + h or y > oy + oh:
                continue
            both = shape & other
            if not both.any():
                continue
            # a piece set inside another (a stud on a plate, an eye in the head) lies on top of it: not a crossing
            if both.sum() >= .9 * other.sum() or both.sum() >= .9 * shape.sum():
                continue
            overlap |= both
        crossed = overlap.sum() / shape.sum()
        edge = cv2.arcLength(np.float32(points), True) if points is not None and len(points) >= 3 else 1
        if crossed > CROSS and overlap.sum() / edge > STRAY:     # more than a shared hairline along the border
            problems.append(f'{name} piece {i + 1}: outline crosses other pieces ({crossed:.0%} of it)')
    return problems


def surface(kind: str, smooth: tuple = SMOOTH) -> str:
    return 'smooth' if any(word in kind for word in smooth) else 'covered'


def trace_view(view: str, picture: np.ndarray, pieces: list, fill: bool = True, lines: np.ndarray = None,
               smooth: tuple = SMOOTH) -> tuple:
    """(found pieces for pieces.json, problems). pieces = [(type, points, drawn_by_hand), ...]"""
    creature = creature_mask(picture)
    labels = facets(picture, creature, lines)
    creature[labels == 1] = 0                       # edge halos given back to the backdrop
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
    for face in np.unique(labels[labels > 1]):
        if face in owner:
            continue
        if np.linalg.norm(mean[face] - backdrop) < BACKDROP_STEP:
            creature[labels == face] = 0                     # an enclosed see-through hole, not body
        elif fill:
            groups.append(([face], family(mean[face]), False))
    masks, kinds, marked = [], [], []
    for faces, kind, by_hand in groups:
        mask = cv2.morphologyEx(np.uint8(np.isin(labels, faces)) * 255, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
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
            masks.append(one)
            kinds.append(kind if main or not by_hand else family(picture[one > 0].mean(axis=0)))
            marked.append(main)
    shapes = [outline(mask) for mask in masks]
    for kind, by_hand, (points, lost) in zip(kinds, marked, shapes):
        if by_hand and points is not None and lost > .1:
            problems.append(f'{view}: a {kind} piece falls apart ({lost:.0%} outside its main outline); '
                            'mark it with a shorter stroke')
    layer, over = stacking(masks, picture)
    numbers, ids = {}, []
    for kind in kinds:
        numbers[kind] = numbers.get(kind, 0) + 1
        ids.append(f'{view}-{kind}-{numbers[kind]:02d}')
    body = max((creature > 0).sum(), 1)
    for i, kind in enumerate(kinds):
        share = (masks[i] > 0).sum() / body
        if surface(kind, smooth) == 'covered' and share > COVERED_MAX:
            problems.append(f'{ids[i]}: a covered area ({kind}) is traced as one piece over {share:.0%} of the body; '
                            'mark its feathers, scales or plates one by one')
    found = [{'id': ids[i], 'view': view, 'type': kind, 'surface': surface(kind, smooth),
              'points': points.tolist(), 'edge': 'snapped',
              'layer': layer[i], 'over': sorted(ids[j] for j in over[i]),
              'colour': [int(c) for c in picture[masks[i] > 0].mean(axis=0)]}
             for i, (kind, (points, _)) in enumerate(zip(kinds, shapes)) if points is not None]
    problems += audit(view, creature, masks, [p for p, _ in shapes])
    return found, problems
