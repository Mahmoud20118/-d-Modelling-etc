"""Stone Lizard legs (S2 grey shape). Owner round 3 ("legs wrong": plain posts): each leg is stacked rounded
blocks: a bulging shoulder or thigh sunk into the body, a narrower forearm or shin, a wide dark ankle band, and a
broad foot pad, plus 4 pale claws across the front of each foot. Rows are (row, s_centre, s_half, dx_half)."""
from common import column, fw

G = '06 legs'
LEG_DX = fw(79)                       # leg centre, front and back views
FRONT = {'shoulder': ('stone_dark', [(352, 476, 42, 38), (390, 478, 50, 45), (424, 476, 44, 41)]),
         'forearm': ('stone_dark', [(418, 474, 40, 37), (442, 472, 38, 35)]),
         'cuff': ('stone_dark', [(436, 472, 47, 46), (462, 472, 49, 47)]),
         'foot': ('stone', [(458, 470, 56, 48), (486, 468, 61, 50)])}
HIND = {'thigh': ('stone_dark', [(338, 668, 46, 42), (382, 668, 58, 50), (424, 668, 50, 46)]),
        'shin': ('stone_dark', [(420, 668, 42, 38), (442, 668, 40, 37)]),
        'cuff': ('stone_dark', [(436, 668, 45, 44), (464, 668, 47, 45)]),
        'foot': ('stone', [(460, 666, 54, 47), (486, 664, 58, 48)])}
LEG_NARROW = 12                       # owner round 7 ("narrow the body"): leg blocks this much thinner sideways
FRONT = {k: (c, [(r, sc, sl, xh - LEG_NARROW) for r, sc, sl, xh in rows]) for k, (c, rows) in FRONT.items()}
HIND = {k: (c, [(r, sc, sl, xh - LEG_NARROW) for r, sc, sl, xh in rows]) for k, (c, rows) in HIND.items()}
TOE_FRONT = 406                       # side column of a front toe's centre (pokes ~20 px past the foot pad)
TOE_HIND = 618
TOE_ROWS = [(461, 10, 6), (470, 15, 9.5), (488, 17, 10)]   # (row, s_half, dx_half): domed pale toe cap
TOES = ((-38, .62, 'bone_dark'), (-14, 1.0, 'bone'), (11, 1.0, 'bone'), (36, 1.0, 'bone'))   # (dx offset, size, colour):
# hard rule (rules.md 2): three big pale domed toes + one small shaded inner toe, and a darker heel
TOE_SIDES = 6                         # S4 trim: hexagonal domed toes (16 toes: 44 -> 32 tris each)
HEEL = (12, 40)                       # (s_half, dx_half) of the heel block at the back of each foot


def leg(tag: str, parts: dict, toe_s: float) -> None:
    for part, (colour, rows) in parts.items():
        column(f'{tag}_{part}', [(r, sc, sl, fw(xh)) for r, sc, sl, xh in rows], LEG_DX, colour, G)
    for i, (off, k, colour) in enumerate(TOES):
        rows = [(r if k == 1 else 488 - (488 - r) * k, toe_s + (sl - TOE_ROWS[-1][1]) * .5 * k + (1 - k) * 10, sl * k, xh * k)
                for r, sl, xh in TOE_ROWS]
        column(f'{tag}_claw{i}', rows, LEG_DX + fw(off), colour, G, p=.75, sides=TOE_SIDES)
    fr0, fr1 = parts['foot'][1][0], parts['foot'][1][-1]
    back = fr1[1] + fr1[2] - HEEL[0]
    column(f'{tag}_heel', [(fr0[0] + 2, back, HEEL[0], HEEL[1]), (486, back + 2, HEEL[0] + 1, HEEL[1] + 1)],
           LEG_DX, 'void', G, sides=TOE_SIDES)


def build() -> None:
    leg('f', FRONT, TOE_FRONT)
    leg('h', HIND, TOE_HIND)
