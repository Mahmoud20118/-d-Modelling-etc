"""Five tail streamers from the rump (about s 640, r 445). Side view shows three curves (yellow upper, orange
middle, red lower); the back view shows yellow in the centre, the orange pair beside it and the red pair outside.
Each streamer is a flat faceted ribbon plus a spear tip. Paths are (s, r) read from trace/grid_side.png."""
from common import at, kit, spike

G = '10 tail'
HALF_H, HALF_T = 12, 4          # ribbon half width and half thickness, sheet px
TIP_REACH = .55                # spear tip length as a share of the last path segment
STREAMERS = {                  # name: (dx, colour, path)
    'yellow': (0, 'yellow', [(632, 444), (690, 470), (760, 500), (830, 512), (884, 500)]),
    'orange': (30, 'orange', [(630, 452), (676, 492), (740, 540), (812, 562), (884, 556)]),
    'red': (60, 'red', [(626, 460), (650, 520), (690, 584), (752, 622), (830, 634), (872, 630)]),
}


def build() -> None:
    for name, (dx, colour, path) in STREAMERS.items():
        kit.rail(f'{name} streamer', [at(dx, s, r) for s, r in path], HALF_H * 2, HALF_T * 2, colour, G,
                 both=bool(dx))
        (s0, r0), (s1, r1) = path[-2], path[-1]
        tip = (s1 + (s1 - s0) * TIP_REACH, r1 + (r1 - r0) * TIP_REACH)
        spike(f'{name} tip', (dx, s1 - 6, r1), (dx, tip[0], tip[1]), 30, 8, colour, G, normal=(1, 0, 0))
