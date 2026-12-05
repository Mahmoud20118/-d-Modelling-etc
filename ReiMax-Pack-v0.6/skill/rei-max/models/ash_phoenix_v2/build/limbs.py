"""Legs and feet. Front view: shin x 145-185 (centre dx 40, half 20), feet x 130-200, claws to the ground.
Side view: thigh s 520-625 r 410-515, shin s 560-615 r 505-615, gold bands near rows 548 and 612, toes forward to s 500."""
from common import limb_skin, pair, spike

G = '06 legs'
LEG_DX = 40
# (dx centre, s centre, row, half width, half depth); widths alternate wide and pinched so the leg is not a post
THIGH = [(LEG_DX + 6, 566, 404, 34, 46), (LEG_DX + 8, 572, 440, 40, 52), (LEG_DX + 6, 578, 480, 38, 46),
         (LEG_DX + 2, 594, 512, 28, 32)]
# Owner 2026-12-04 (limbs.md bent-limb check, measured from trace/grid_side_leg.png): the bird leg zigzags. Hock
# (the backward joint) sits behind the thigh at rows 500-540 (s about 600), then the tarsus slants DOWN AND FORWARD
# to the ankle at s about 578. The old shin was a post leaning slightly back.
SHIN = [(LEG_DX, 598, 506, 24, 30), (LEG_DX, 602, 534, 22, 27), (LEG_DX - 1, 594, 566, 18, 22),
        (LEG_DX, 585, 598, 20, 23), (LEG_DX, 578, 624, 22, 26)]
# row top, row bottom, half x, half s, side column of the cuff centre (each cuff sits on the slanted tarsus)
BANDS = {'band upper': (546, 564, 27, 31, 597), 'band lower': (600, 618, 27, 30, 582)}
FOOT_SHIFT = -12                                   # whole foot moves forward under the slanted tarsus (ankle s about 578)
TOES = [(-24, 520), (0, 506), (22, 518)]          # toe dx offset from the leg centre, toe tip column (claw root)
BAND_TILT = -10                                    # front edge this many rows HIGHER than the back: square to the forward-slanting tarsus (sheet)
BAND_V = 7                                         # extra drop of the pointed V at the front centre


def band(name: str, top: float, bot: float, hx: float, hs: float, cs: float) -> None:
    """tilted cuff with a pointed V at the front, as on the sheet's front view (anatomy: no level closed rings)"""
    def row(base: float, y: float) -> float:            # y = +1 back, -1 front
        return base + BAND_TILT * (1 - y) / 2
    corners = ((1, 1), (1, -1), (-1, 1), (-1, -1))
    pts = [(LEG_DX + x * hx, cs + y * hs, row(top, y)) for x, y in corners]
    pts += [(LEG_DX + x * hx, cs + y * hs, row(bot, y)) for x, y in corners]
    pts += [(LEG_DX, cs - hs * 1.08, row(bot, -1) + BAND_V), (LEG_DX, cs - hs * 1.08, row(top, -1) + BAND_V / 2)]
    pair(name, pts, 'gold', G)


def foot() -> None:
    f = FOOT_SHIFT
    # owner 2026-12-04: 'the feet isn't connected properly to the leg'. The foot is one ankle-to-sole mass: its top
    # ring matches the shin's last ring (inside the lower cuff), then widens to the sole, heel back, toes forward
    # (trace/grid_side_leg.png: ankle s 553-603 at row 630, heel about s 612 at the ground).
    sx, top_r = SHIN[-1][1], SHIN[-1][2]
    pts = []
    for x in (-1, 1):
        pts += [(LEG_DX + x * 20, sx - 14, top_r - 18), (LEG_DX + x * 20, sx + 14, top_r - 18),   # inside the cuff
                (LEG_DX + x * 27, sx - 24, 636), (LEG_DX + x * 26, sx + 24, 634),                 # ankle block
                (LEG_DX + x * 32, sx - 30, 667), (LEG_DX + x * 24, sx + 34, 667)]                 # sole
    pair('foot', pts, 'plume', G)
    for i, (off, tip_s) in enumerate(TOES):
        x = LEG_DX + off
        pair(f'toe {i}', [(x, 568 + f, 634), (x - 10, 566 + f, 667), (x + 10, 566 + f, 667),
                          (x - 7, tip_s + 6 + f, 650), (x + 7, tip_s + 6 + f, 650), (x - 7, tip_s + 6 + f, 667),
                          (x + 7, tip_s + 6 + f, 667)], 'plume_dark', G)
        spike(f'claw {i}', (x, tip_s + 10 + f, 652), (x, tip_s - 14 + f, 667), 14, 10, 'gold', G, normal=(0, 0, 1))
    # heel claw removed 2026-12-04: the sheet's side view shows a plain dark heel (and it pays for the leg bend)


def build() -> None:
    limb_skin('thigh', THIGH, 'plume', G)
    limb_skin('shin', SHIN, 'plume_dark', G)
    for name, (top, bot, hx, hs, cs) in BANDS.items():
        band(name, top, bot, hx, hs, cs)
    foot()
