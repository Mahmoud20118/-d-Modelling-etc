"""Stone Lizard head (S2 grey shape): built back to front per anatomy.md. Numbers from build/landmarks.py and
the gridded crops trace/g_headside.png, g_front.png. Stations are (s, top_row, bottom_row, half_dx)."""
from common import at, fw, kit, ring, slab

G = '04 head'

SKULL = [(395, 232, 304, 70), (430, 224, 306, 86), (470, 226, 308, 90), (502, 236, 312, 86), (528, 250, 318, 84)]   # runs into the neck
SNOUT = [(316, 284, 296, 24), (340, 266, 300, 32), (372, 252, 302, 36), (402, 240, 304, 46)]   # narrow so eyes show
# owner round 7 mouth (measured on the sheet's side/front crops): a wide grin with a dark gap rows ~302-322,
# closing at the mouth corner (s ~390); a thick lower jaw (~20 px) reaching as far forward as the snout
LIP = [(318, 290, 302, 30), (380, 294, 305, 50), (452, 298, 312, 70)]
JAW = [(313, 322, 342, 40), (330, 320, 346, 44), (370, 320, 351, 48), (400, 309, 352, 54), (446, 311, 352, 64),
       (474, 316, 346, 68)]   # top rises behind the gap: the grin's upturned corner
MOUTH = [(324, 301, 322, 22), (390, 305, 316, 44)]   # dark inside, behind the teeth (S4: 2 rings)
# crest: overlapping tiles, front edge low, tip up and back (shingles); (s0, r0, tip_s, tip_r)
CREST_MID = [(398, 228, 444, 186), (446, 216, 498, 192), (490, 226, 530, 206)]
CREST_SIDE = [(404, 244, 452, 214), (450, 236, 504, 220)]          # one row each side, sloped outward
TEMPLE = [(396, 258), (430, 240), (486, 238), (490, 270), (420, 274)]   # outer step between crest and cheek
BROW = [(346, 264), (360, 234), (400, 216), (408, 250)]      # overhangs the eye
CHEEK = [(384, 272), (482, 262), (488, 300), (424, 307), (388, 299)]
EYE = [(362, 284), (370, 275), (385, 272), (389, 280), (379, 290), (365, 291)]      # almond, front face at s 362
PUPIL_FRONT = [(359, 275), (363, 275), (363, 289), (359, 289)]   # slit pupil on the eye's front face
PUPIL_SIDE = [(373, 274), (378, 274), (379, 289), (374, 289)]    # and on its outer face
SOCKET = [(366, 288), (372, 268), (394, 266), (396, 284), (384, 296), (368, 296)]   # dark ring, behind the eye
# teeth (dx, s, tip_row, half_width): short chunky upper row with big corner fangs, tall lower teeth pointing up,
# set on the mouth's U-shaped outline (narrow front, wide back) so they interlock in the gap
UPPER_TEETH = [(8, 322, 314, 6), (26, 332, 318, 7), (42, 349, 322, 8.5), (47, 367, 316, 6), (49, 382, 311, 4.5)]
LOWER_TEETH = [(18, 326, 303, 7.5), (36, 341, 306, 6.5), (46, 360, 309, 5)]
LOWER_MID = (0, 320, 306, 6)                     # one lower tooth on the centre line
UPPER_ROOT, LOWER_ROOT = 297, 325                # rows the teeth sink to, inside the lip and the jaw


def tile(name: str, s0: float, r0: float, ts: float, tr: float, half: float, colour: str, **kw) -> list:
    """one crest shingle seen from the side: low front edge, tip raised up and back"""
    poly = [(s0, r0), (ts - 12, tr), (ts, tr + 3), (ts - 6, r0 + 34), (s0 + 8, r0 + 40)]   # roots sink into the skull
    return slab(name, poly, half, colour, G, bevel=.2, **kw)


def stations(name: str, st: list, colour: str, **shape) -> list:
    pts = [p for row in st for p in ring(*row, **shape)]
    return kit.hull(name, pts, colour, G)


def fang(name: str, dx: float, s: float, root: float, tip: float, w: float = 6, both: bool = True) -> list:
    """chunky pyramid tooth: square-ish root sunk in the lip or jaw, a short blunt tip (not a needle)"""
    k = .3 * (1 if tip > root else -1)               # the tip keeps a little width: blocky tooth
    pts = [at(dx - w, s - w * .8, root), at(dx + w, s - w * .8, root), at(dx - w, s + w * .8, root),
           at(dx + w, s + w * .8, root), at(dx - w * .25, s, tip), at(dx + w * .25, s, tip),
           at(dx, s - w * .2, tip - k), at(dx, s + w * .2, tip - k)]
    return kit.hull(name, pts, 'bone', G, both=both)


def build() -> None:
    stations('skull', SKULL, 'stone')
    stations('snout', SNOUT, 'stone', top_w=.7)
    stations('lip', LIP, 'stone_dark', top_w=.9, bot_w=.9)
    stations('mouth', MOUTH, 'void', top_w=.9, bot_w=.9)
    stations('jaw', JAW, 'stone', top_w=.9, bot_w=.62)
    for i, t in enumerate(CREST_MID):
        tile(f'crest_mid{i}', *t, fw(24 - 3 * i), 'stone_light' if i == 0 else 'stone')
    for i, t in enumerate(CREST_SIDE):
        tile(f'crest_side{i}', *t, fw(22), 'stone', dx0=fw(48), both=True, drop=36)   # meets the middle row: one dome
    slab('temple', TEMPLE, fw(12), 'stone_dark', G, dx0=fw(90), both=True, drop=16, bevel=.25)
    slab('brow', BROW, fw(24), 'stone_light', G, dx0=fw(44), both=True, drop=-14)
    slab('cheek', CHEEK, fw(22), 'stone_light', G, dx0=fw(82), both=True, drop=10)
    slab('socket', SOCKET, fw(11), 'void', G, dx0=fw(45), both=True, bevel=.08)
    slab('eye', EYE, fw(10.5), 'orange', G, dx0=fw(46.5), both=True, bevel=.1, drop=-5)   # front width 21 px, slanted
    slab('pupil_f', PUPIL_FRONT, fw(2), 'void', G, dx0=fw(46.5), both=True, bevel=0)   # S4: crisp slit, half the tris
    slab('pupil_s', PUPIL_SIDE, fw(1.4), 'void', G, dx0=fw(56.5), both=True, bevel=0)
    for i, (dx, s, tip, w) in enumerate(UPPER_TEETH):
        fang(f'tooth_up{i}', fw(dx), s, UPPER_ROOT, tip, w=w)
    for i, (dx, s, tip, w) in enumerate(LOWER_TEETH):
        fang(f'tooth_low{i}', fw(dx), s, LOWER_ROOT, tip, w=w)
    dx, s, tip, w = LOWER_MID
    fang('tooth_low_mid', dx, s, LOWER_ROOT, tip, w=w, both=False)
