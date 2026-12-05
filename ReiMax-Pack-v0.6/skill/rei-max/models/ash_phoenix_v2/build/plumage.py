"""Body plumage (S3): neck ruff, head feathers, cheek spikes, breast chevrons, torso shingles, thigh feathers.
Every blade roots on an approved S2 surface (covering.py). Rows are named layers; tips point down and back.
Read from the sheet: dark layered plates on head back and neck (side s 500-580, r 150-300; back view chevron rows),
spiky dark cheek ruff in front (dx 50-60, r 150-235), orange V band under the chest plate (r 390-405),
dark chevrons on the breast to r 470, orange and dark thigh feathers r 420-520."""
from body import HIPS
from common import wing_pose
from covering import (chunk, coat_points, tuft, head_down_surf, head_surf, hips_cap_surf, hips_surf, quad_surf,
                      inside_upright, jitter, neck_surf, rump_surf, thigh_surf, torso_surf)
from wings import ROOT_BODY, ROOT_WING

G = '07 plumage'
# owner 2026-12-04 ('Fur tuft lab' picture): 'tuft' = dense evenly spaced locks (covering.tuft, about 8 tris each)
# instead of the big wrapping plates; 'plate' = the earlier covering.chunk brick grid. Head and breast keep plates.
COAT_STYLE = 'tuft'
TUFT_SCALE = 1.12       # tuft spacing as a share of the plate cell (smaller = more, smaller tufts)
TUFT_SEED = 20261205
# owner 2026-12-04 (red circle on the side view): belly tufts dangled below the body line like a ragged beard.
# Under the body they lie short and flat: (reach as a share of the cell, lift px)
BELLY_TUFT = (1.3, 6.0)    # owner 'belly still not covered': (1.1, 4.5) lay so flat it read as bare skin
FLANK_BELLY_A = 125     # flank rows further down than this angle count as belly
THIGH_FRONT_B = 60      # thigh tufts facing forward (angle from the inner front below this) are short too (owner, same pass)
THIGH_FRONT_TUFT = (1.5, 7.0)   # coverage pass: (1.3, 6.0) left the thigh front bare from above; still shorter than (1.7, 9)
G_HEAD = '04 head'          # head plates belong to the head group (close-ups, and the head moves as one bone)
# Owner correction 2026-12-04: the plumage is BIG CHUNKY PLATES WRAPPING THE WHOLE BODY, not small hanging blades.
# Each surface is tiled with a brick-pattern grid of surface-hugging plates (covering.chunk), cells overlapping.
# grid = (first a, last a, step a, first b, last b, step b); a runs down the surface, b across it
NECK_GRID = (194, 304, 22, 12, 180, 28)          # rows 194-304, angle from the throat (12) round to the nape (180)
TORSO_GRID = (10, 170, 20, 452, 660, 28)         # angle from the spine down to the belly, columns s 452-660
TORSO_HIDDEN = ((64, 104), (540, 690))           # tightened 2026-12-04 for the smaller tufts (the leaned wing shows its edges)           # under the folded wing: not seen in any view, left plain
THIGH_GRID = (400, 516, 24, -50, 300, 40)        # rows 400-505, from the inner front round the outside and back to the inner back (coverage pass: the inner back showed between the legs from behind and below); tufts inside the hip block are skipped
RUMP_GRID = (306, 450, 26, 6, 56, 25)            # the rear face: rows 306-450, dx 6-56 from the centre line
HIPS_GRID = (404, 470, 22, 20, 180, 32)          # the hip block under the belly, between and behind the thighs
NECK_TONES = ('plume', 'plume_light')
TORSO_TONES = ('plume', 'plume_light')
TORSO_ORANGE = ((88, 150), (452, 505))           # the orange chevron rows on the chest sides (front and side views)
THIGH_TONES = ('plume', 'plume_light', 'plume', 'orange', 'orange_light')   # by row: dark above, orange fringe


# coverage pass 2026-12-04: tufts that NO view sees (scratch visibility test: 42 views round and above/below the bird;
# every pixel of these is under other tufts, the hip block, the thighs or the breast) are dropped after placement to
# pay for the new patches. (a, b) in each coat's own grid units.
HIDDEN_TUFTS = {
    'flank': lambda a, b: ((a > 125 and 515 < b < 625) or (a > 152 and 452 < b < 515)   # belly under the hips
                           or (a < 36 and b < 540) or (100 < a < 126 and 540 < b < 605)),  # in the neck, under the wing
    'hips': lambda a, b: a < 420 or (a < 472 and b > 75) or (a < 440 and b < 35),        # inside torso and thighs
    'ruff': lambda a, b: (a > 245 and b > 125) or (a > 295 and b > 90),                   # nape under the wing roots
    'thigh': lambda a, b: a < 440 and (b < 12 or b > 200),                                # inner top, in the hips
    'hipcap': lambda a, b: a > 544 and abs(b) > 11,                                       # behind the thighs
    'rootfront': lambda a, b: b > .4,                                                     # under the wing
    'rootback': lambda a, b: (b < .1 and a > .3) or (a > .8 and b > .9),                  # against body and wing
}


def frange(first: float, last: float, step: float) -> list:
    n = int(round((last - first) / step))
    return [first + i * step for i in range(n + 1)]


def tile(prefix: str, surf, grid: tuple, tone_of, skip=None, coat: bool = False, tuft_skip='same') -> None:
    """brick-pattern grid of wrapping plates on both sides; odd rows shift half a cell across.
    coat=True with COAT_STYLE 'tuft' lays the tuft coat instead (the grid's random draws are still taken in the same
    order, so later parts such as the wing feathers keep their approved layout)."""
    a0, a1, da, b0, b1, db = grid
    tufts = coat and COAT_STYLE == 'tuft'
    for side in (1, -1):
        tag = 'R' if side > 0 else 'L'
        for row, a in enumerate(frange(a0, a1, da)):
            shift = db / 2 if row % 2 else 0
            for col, b in enumerate(frange(b0 + shift, b1, db)):
                if skip and skip(a, b):
                    continue
                ja, jb, jda, jdb = jitter(da * .12), jitter(db * .12), jitter(.08), jitter(.08)
                if not tufts:
                    chunk(f'{prefix} {tag}{row}_{col}', surf, a + ja, b + jb, da * (1 + jda), db * (1 + jdb), side,
                          tone_of(row, a, b), G)
        if tufts:
            sa, sb = da * TUFT_SCALE, db * TUFT_SCALE
            seed = TUFT_SEED + sum(map(ord, prefix)) + (0 if side > 0 else 7)
            # start half a cell early so the left and right coats meet over the spine and throat (plates overlapped
            # there by their size; tufts are smaller)
            rng_a, rng_b = (a0 - da * .5, a1), (b0 - db * .5, b1)
            unseen = HIDDEN_TUFTS.get(prefix)
            for i, (a, b, _) in enumerate(coat_points(rng_a, rng_b, sa, sb, seed, skip if tuft_skip == 'same' else tuft_skip)):
                if unseen and unseen(a, b):
                    continue             # dropped after placement, so the visible tufts keep their places
                row = max(0, int((a - a0) / da))
                belly = prefix == 'flank' and a > FLANK_BELLY_A
                front = prefix == 'thigh' and b < THIGH_FRONT_B
                reach, lift = BELLY_TUFT if belly else THIGH_FRONT_TUFT if front else (1.7, 9.0)
                tuft(f'{prefix} {tag}{i}', surf, a, b, sa, sb, side, tone_of(row, a, b), G, reach=reach, lift=lift)


HEAD_GRID = (14, 150, 22, 0, 168, 28)            # head_down_surf: crown to jaw, back of the head round to the face
HEAD_FACE = (125, 118)                           # skip cells with a < 125 and b > 118: the face stays as built
HEAD_RUFF_GRID = (66, 110, 22, 92, 170, 26)      # head_surf: cheek and jaw ring, angle from the face, around
HEAD_TIP, HEAD_RUFF_TIP = (1.5, 11.0), (1.9, 22.0)   # (tip reach as a share of the cell, tip lift in px): pointed
HEAD_TONES = ('plume', 'plume_light', 'plume_dark')
# coverage pass 2026-12-04 (budget): plates no view sees (42-view visibility test: under the jaw, inside the neck ruff).
# Their jitter() draws are still taken, so every other plate and the wing feathers keep their places.
HEAD_UNSEEN_ROWS = (5, 6)
HEAD_UNSEEN = ((4, 2), (4, 3))     # 1-2 px in the visibility test (tucked under the jaw ruff)
RUFF_UNSEEN = ((0, 2), (0, 3), (1, 2))
BREAST_GRID = (394, 462, 22, -60, 60, 26)        # rows under the plate, signed dx across the breast
BREAST_TONES = ('orange', 'plume_light', 'plume', 'plume_light')
BELLY_CURVE_R = 405                              # rows below this curve back under the body
BELLY_CURVE_K = .014                             # how fast they curve back (s px per row squared)
BREAST_FRONT_S = 436                             # breast surface column at the centre line


CHIN_V = (214, 258, 44, .6)    # S4: orange V under the chin (sheet front): rows, angle width at the top, narrowing


def neck() -> None:
    def tone(row, a, b):
        top, bottom, width, narrow = CHIN_V
        if top <= a <= bottom and b < width - (a - top) * narrow:
            return 'orange'
        return NECK_TONES[row % 2]
    tile('ruff', neck_surf, NECK_GRID, tone, coat=True)


def head() -> None:
    """the skull wrapped in plates flowing AWAY from the face (head close-up and side head of the sheet):
    back along the skull in the side view, fanning outward around the face in the front view. The face itself
    (a below HEAD_GRID's first row: beak, brows, eyes, crest plate) stays as built in head.py.
    Cheek and jaw cells get longer, more lifted tips: the spiky ruff that widens the front view to dx 69."""
    for side in (1, -1):
        tag = 'R' if side > 0 else 'L'
        # top, back and sides: pointed plates flowing down like the neck (the reference's stacked pointed tiers)
        a0, a1, da, b0, b1, db = HEAD_GRID
        for row, a in enumerate(frange(a0, a1, da)):
            shift = db / 2 if row % 2 else 0
            for col, b in enumerate(frange(b0 + shift, b1, db)):
                if b > HEAD_FACE[1] and a < HEAD_FACE[0]:
                    continue                                  # the face: beak, eyes, brows, crest plate
                ja, jb, jda, jdb = jitter(3), jitter(4), jitter(.08), jitter(.08)   # drawn even when skipped
                if row in HEAD_UNSEEN_ROWS or (row, col) in HEAD_UNSEEN:
                    continue
                chunk(f'head plate {tag}{row}_{col}', head_down_surf, a + ja, b + jb,
                      da * (1 + jda), db * (1 + jdb), side, HEAD_TONES[(row + col) % 3], G_HEAD,
                      reach=HEAD_TIP[0], tip_lift=HEAD_TIP[1])
        # cheeks and jaw: big spikes radiating out from the face in tiers (front view ruff to dx 69)
        a0, a1, da, b0, b1, db = HEAD_RUFF_GRID
        for row, a in enumerate(frange(a0, a1, da)):
            for col, b in enumerate(frange(b0 + (db / 2 if row % 2 else 0), b1, db)):
                ja, jb = jitter(3), jitter(4)
                if (row, col) in RUFF_UNSEEN:
                    continue
                chunk(f'ruff spike {tag}{row}_{col}', head_surf, a + ja, b + jb, da, db, side,
                      HEAD_TONES[(row + col + 1) % 3], G_HEAD, reach=HEAD_RUFF_TIP[0], tip_lift=HEAD_RUFF_TIP[1])


def breast_surf(a: float, b: float, side: int) -> tuple:
    """the breast under the gold plate: a = row, b = signed dx; it curves back at the sides and lower down"""
    # owner 2026-12-04 (red circle): the lower breast hung like a curtain in front of the belly, which curves back
    # under the body (torso bottom: s 456 at row 430, s 484 at row 450). Below BELLY_CURVE_R the surface now sweeps
    # back and its normal turns down, so the tufts lie ON the belly.
    under = max(0, a - BELLY_CURVE_R)
    s = BREAST_FRONT_S + (abs(b) / 70) ** 2 * 20 + max(0, a - 400) * .25 + under * under * BELLY_CURVE_K
    n = (b / 70 * .6, -1, .15 + under * under * BELLY_CURVE_K * .05)
    norm = (n[0] ** 2 + n[1] ** 2 + n[2] ** 2) ** .5
    return (b, s, a), (n[0] / norm, n[1] / norm, n[2] / norm)


def breast() -> None:
    """chevron rows of wrapping plates under the gold plate: the first row is the orange V band"""
    a0, a1, da, b0, b1, db = BREAST_GRID
    for row, a in enumerate(frange(a0, a1, da)):
        shift = db / 2 if row % 2 else 0
        for col, b in enumerate(frange(b0 + shift, b1, db)):
            ja, jb = jitter(2), jitter(2)          # drawn in tuft mode too, so later parts keep their layout
            if COAT_STYLE != 'tuft':
                chunk(f'breast {row}_{col}', breast_surf, a + ja, b + jb, da, db, 1,
                      BREAST_TONES[min(row, len(BREAST_TONES) - 1)], G)
    if COAT_STYLE == 'tuft':   # owner 2026-12-04: 'the fur in the tummy looks bad' (plate band among the tufts)
        sa, sb = da * TUFT_SCALE, db * TUFT_SCALE
        for i, (a, b, _) in enumerate(coat_points((a0 - da * .5, a1), (b0, b1), sa, sb, TUFT_SEED + 99)):
            row = max(0, int((a - a0) / da))
            tuft(f'breast {i}', breast_surf, a, b, sa, sb, 1, BREAST_TONES[min(row, len(BREAST_TONES) - 1)], G,
                 reach=BELLY_TUFT[0], lift=BELLY_TUFT[1])


def inside(value: float, rng: tuple) -> bool:
    return rng[0] <= value <= rng[1]


def torso() -> None:
    def hidden(a, b):
        return inside(a, TORSO_HIDDEN[0]) and inside(b, TORSO_HIDDEN[1])

    def tone(row, a, b):
        orange = inside(a, TORSO_ORANGE[0]) and inside(b, TORSO_ORANGE[1])
        return 'orange' if orange else TORSO_TONES[row % 2]
    # owner 2026-12-04 ('the belly is still not covered'): the leaned wing shows the old under-wing gap, so tufts cover it
    tile('flank', torso_surf, TORSO_GRID, tone, skip=hidden, coat=True, tuft_skip=None)
    tile('rump', rump_surf, RUMP_GRID, lambda row, a, b: TORSO_TONES[row % 2], coat=True)
    tile('hips', hips_surf, HIPS_GRID, lambda row, a, b: TORSO_TONES[(row + 1) % 2], coat=True)


def thighs() -> None:
    def in_hips(a, b):           # inner thigh tufts buried in the hip block: hidden, not worth their tris
        p, _ = thigh_surf(a, b, 1)
        return b > 180 and inside_upright(HIPS, p[0], p[1], p[2], margin=4)
    tile('thigh', thigh_surf, THIGH_GRID, lambda row, a, b: THIGH_TONES[min(row, len(THIGH_TONES) - 1)], coat=True,
         tuft_skip=in_hips)


# ---------------------------------------------------------------- coverage pass 2026-12-04 (owner: 'there are still
# some naked parts on the phoenix make sure everything is covered'). Each patch has its own seed (coat_points uses
# its own random.Random), so the shared jitter() stream and the wing feather layout are untouched.
CHEST_GRID = (296, 396, 22, -66, 66, 26)    # the torso's flat front face around the gold plate: rows, signed dx
PLATE_DIAMOND = (334, 46, 33)               # plate centre row, half height, half width (body.py chest plate)
CHEST_BAND = (300, 1.75)                    # S4: orange frame round the plate: first row, outer diamond distance
HIPS_CAP_GRID = (520, 606, 22, -16, 16, 16)  # the hip block's bottom between the thighs: s range, signed dx
# wing root faces seen from the front/top (inner face, from the wing's top edge down to the body) and from the back:
# (name, corner indexes into ROOT_BODY + posed ROOT_WING (+ 8, a point on the 5-7 edge) as c00 c01 c10 c11, rows,
# columns); the front face is the one above the guard in the front and 3/4 views
ROOT_FACES = (('rootin', (5, 6, 0, 2), 2, 3), ('rootback', (6, 2, 7, 3), 4, 2), ('rootfront', (5, 8, 0, 7), 3, 2))
ROOT_TONES = ('plume', 'plume_light')


def patch(prefix: str, surf, grid: tuple, seed: int, tone_of, side: int = 1, skip=None, belly: bool = False) -> None:
    """one tuft coat patch on one side (a signed b range crosses the centre line on its own)"""
    a0, a1, sa, b0, b1, sb = grid
    tag = 'R' if side > 0 else 'L'
    reach, lift = BELLY_TUFT if belly else (1.7, 9.0)
    unseen = HIDDEN_TUFTS.get(prefix)
    for i, (a, b, _) in enumerate(coat_points((a0, a1), (b0, b1), sa, sb, seed, skip)):
        if unseen and unseen(a, b):
            continue
        tuft(f'{prefix} {tag}{i}', surf, a, b, sa, sb, side, tone_of(a, b), G, reach=reach, lift=lift)


def chest() -> None:
    """the torso front face beside the gold plate showed bare in the front view (red/plate gap)"""
    pr, ph, pw = PLATE_DIAMOND

    def on_plate(a, b):
        return abs(a - pr) / ph + abs(b) / pw < 1

    def skip(a, b):              # the root or the middle of the tuft would lie on the gold plate
        return on_plate(a, b) or on_plate(a + CHEST_GRID[2] * .6, b)

    def tone(a, b):              # S4: orange band framing the plate from the shoulders down (sheet front)
        d = abs(a - pr) / ph + abs(b) / pw
        return 'orange' if a > CHEST_BAND[0] and d < CHEST_BAND[1] else TORSO_TONES[int(a // 22) % 2]
    patch('chest', breast_surf, CHEST_GRID, TUFT_SEED + 31, tone, skip=skip, belly=True)


SHOULDER_GRID = (18, 48, 24, 528, 640, 32)  # torso_surf strip beside the spine between the wing roots (top views)


def shoulders() -> None:
    """the back between the wing roots stayed bare from above: the flank tufts there sit inside the root solids"""
    for side in (1, -1):
        patch('shoulder', torso_surf, SHOULDER_GRID, TUFT_SEED + 61 + (side < 0),
              lambda a, b: TORSO_TONES[int(b // 24) % 2], side)


def hips_cap() -> None:
    patch('hipcap', hips_cap_surf, HIPS_CAP_GRID, TUFT_SEED + 41, lambda a, b: 'plume_dark', belly=True)


def wing_root() -> None:
    """the shoulder root (wings.py) is a smooth core between body and wing: seen from the front, back and top"""
    pts = ROOT_BODY + [wing_pose(*p) for p in ROOT_WING]
    inside = tuple(sum(q[k] for q in pts) / len(pts) for k in range(3))
    pts.append(tuple(p + (q - p) * .3 for p, q in zip(pts[5], pts[7])))   # 8: on the 5-7 edge (front face top)
    for name, (i00, i01, i10, i11), rows, cols in ROOT_FACES:
        surf = quad_surf(pts[i00], pts[i01], pts[i10], pts[i11], inside)
        grid = (0, 1, 1 / rows, 0, 1, 1 / cols)
        for side in (1, -1):
            patch(name, surf, grid, TUFT_SEED + 51 + rows * 3 + cols + (side < 0), lambda a, b: ROOT_TONES[int(a * rows) % 2],
                  side)


def build() -> None:
    neck()
    head()
    breast()
    torso()
    thighs()
    chest()
    shoulders()
    hips_cap()
    wing_root()
