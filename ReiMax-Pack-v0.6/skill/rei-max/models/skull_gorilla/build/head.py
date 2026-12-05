"""Skull Gorilla head, S2 grey-shape stage. Outlines are read off trace/g_head_face.png (head close-up, CU px) and
trace/g_side_head.png (profile). Order per anatomy.md: skull and eye pockets, nose, brow, cheeks, muzzle with teeth,
fangs, jaw. Side profile (sheet px): muzzle front s 421, brow front s 437, forehead s ~445, cheek back s ~484."""
from common import at, blk, cu, kit, lerp, pocket, shrink

G = '02 head'

# --- depth planes (side view, sheet px; small s = toward the nose)
S_MUZZLE, S_TEETH, S_JAW = 421, 419, 424
S_NOSE, S_BROW, S_FACE_TOP, S_FACE_BOT = 429, 431, 448, 424
S_BACK = 478                       # back of the face plates, buried in the fur core
S_SOCKET_FRONT, S_SOCKET_BACK = 424, 462     # eye pocket: 38 px deep from its front opening to the back wall
SOCKET_PLUG_FRONT = 452            # black back wall: its front face, so the pocket reads as a real hollow

# --- close-up outlines, creature's right half (mirrored with both=True); the centre line is X 1355
def half(points):
    """close-up polygon on the left of the picture -> mirrored to the right half (dx > 0)"""
    return [cu(2 * 1355 - x, r) for x, r in points]

FACE = half([(1262, 238), (1300, 226), (1355, 236), (1355, 330), (1290, 322), (1250, 300)])      # whole skull plate
BROW = half([(1262, 240), (1298, 220), (1350, 226), (1355, 256), (1336, 268), (1318, 254), (1282, 252), (1264, 254)])
CHEEK = half([(1250, 300), (1270, 282), (1335, 300), (1318, 322), (1292, 320)])
SOCKET = half([(1280, 256), (1318, 258), (1334, 270), (1334, 296), (1300, 300), (1278, 285)])
NOSTRIL = half([(1337, 293), (1352, 291), (1352, 316), (1340, 322), (1330, 308)])
NOSE_BLOCK = [cu(x, r) for x, r in [(1345, 262), (1365, 262), (1363, 289), (1347, 289)]]       # slim bridge above the nostrils
MAXILLA = [cu(x, r) for x, r in [(1318, 322), (1392, 322), (1398, 364), (1312, 364)]]
MOUTH = [cu(x, r) for x, r in [(1314, 358), (1396, 358), (1396, 368), (1314, 368)]]
JAW = [cu(x, r) for x, r in [(1318, 366), (1392, 366), (1396, 390), (1376, 399), (1334, 399), (1314, 390)]]
TOOTH_ROWS = (341, 361)            # close-up rows of the square upper teeth
TOOTH_CENTRES = (9, 27)           # close-up px from the centre line; width 16
TOOTH_W = 8
# (fangs hang IN FRONT of the jaw corners, as the front view draws them; the side view puts them ~12 px further back)
# fang: segments (left-picture close-up polygons), root at the maxilla corner, curving out then in to the tip
FANG = [[(1296, 322), (1328, 322), (1324, 355), (1278, 352)],
        [(1278, 352), (1324, 355), (1322, 390), (1280, 388)],
        [(1280, 388), (1322, 390), (1313, 421), (1297, 418)],
        [(1297, 418), (1313, 421), (1306, 440)]]
# dark cranium under the mane: an egg (ellipsoid) built from rings. centre (row, s), half axes (dx, s, row), ring rows
CORE_CENTRE, CORE_AXES = (238, 498), (58, 36, 52)
CORE_ROWS = (188, 196, 210, 238, 266, 280, 288)     # rings top to bottom; each ring is scaled by the ellipse at its row
CORE_ROUND, CORE_N = 1.0, 14      # superellipse exponent (1 = ellipse, below 1 = boxy) and points per ring
S_FANG = (414, 432)                # front, back of the fang slabs (it hangs beside the jaw, outside the muzzle)


def circle_pocket(obj, poly, front, back):
    kit.cut(obj, pocket(poly, front, back))


def build() -> None:
    face = blk('skull', FACE, (S_FACE_TOP, S_FACE_BOT), S_BACK, 'bone', G, both=True)
    brow = blk('brow', BROW, S_BROW, S_BACK - 14, 'bone_light', G, bevel=.1, both=True)
    cheek = blk('cheek', CHEEK, (S_FACE_BOT + 12, S_FACE_BOT + 6), S_BACK - 14, 'bone_dark', G, both=True)
    for side in (0, 1):                                   # eye pockets are real hollows through skull, brow, cheek
        for part in (face, brow, cheek):
            circle_pocket(part[side], [(x * (1 if side == 0 else -1), r) for x, r in SOCKET], S_SOCKET_FRONT, S_SOCKET_BACK)
        circle_pocket(face[side], [(x * (1 if side == 0 else -1), r) for x, r in NOSTRIL], S_NOSE - 6, 456)
    blk('socket_dark', [(x, r) for x, r in shrink(SOCKET, .1)], SOCKET_PLUG_FRONT, S_SOCKET_BACK + 5, 'void', G,
        bevel=0, both=True)
    blk('nostril_dark', shrink(NOSTRIL, .12), 448, 458, 'void', G, bevel=0, both=True)
    blk('nose', NOSE_BLOCK, (S_NOSE + 4, S_NOSE), S_BACK - 20, 'bone', G, bevel=.12)
    blk('maxilla', MAXILLA, S_MUZZLE, 470, 'bone', G, bevel=.1)
    blk('mouth_line', MOUTH, S_MUZZLE + 1, 462, 'void', G, bevel=0)
    for i, c in enumerate(TOOTH_CENTRES):
        r0, r1 = TOOTH_ROWS
        poly = [cu(1355 + c - 8, r0), cu(1355 + c + 8, r0), cu(1355 + c + 8, r1), cu(1355 + c - 8, r1)]
        blk(f'tooth_up{i}', poly, S_TEETH, S_TEETH + 14, 'bone_light', G, bevel=.12, bevel_depth=2)
        if c:
            blk(f'tooth_up{i}', [(-x, r) for x, r in poly], S_TEETH, S_TEETH + 14, 'bone_light', G, bevel=.12,
                bevel_depth=2)
    blk('jaw', JAW, S_JAW, 476, 'bone_dark', G, bevel=.1)
    for k, seg in enumerate(FANG):
        poly = [cu(x, r) for x, r in seg]
        blk(f'fang{k}', poly, S_FANG[0] + k * 1.5, S_FANG[1], 'bone_light', G, bevel=.08, both=False, bevel_depth=2)
        blk(f'fang{k}', [(-x, r) for x, r in poly], S_FANG[0] + k * 1.5, S_FANG[1], 'bone_light', G, bevel=.08,
            bevel_depth=2)


def build_core() -> None:
    """dark head and throat core under the future mane (grey shape: fur core, no tufts yet)"""
    from common import mass
    from common import ring_h
    import math
    pts = []
    for row in CORE_ROWS:
        k = math.sqrt(max(0.0, 1 - ((row - CORE_CENTRE[0]) / CORE_AXES[2]) ** 2))      # ellipse height factor at this row
        pts += ring_h(row, CORE_AXES[0] * k, CORE_CENTRE[1] - CORE_AXES[1] * k, CORE_CENTRE[1] + CORE_AXES[1] * k, CORE_ROUND, CORE_N)
    kit.hull('fur_core', pts, 'fur_core', G)
    kit.hull('throat', [at(x, s, r) for x in (-24, 24) for s, r in
                        [(434, 296), (480, 296), (440, 336), (488, 340)]], 'slate', G)
