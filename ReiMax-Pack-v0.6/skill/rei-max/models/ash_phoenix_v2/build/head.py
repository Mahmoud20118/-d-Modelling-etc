"""Head: skull with deep almond eye sockets, almond eyes with slit pupils, brows, lids, a shaped hooked beak, crest.
Measured from trace/grid_side_head.png, grid_front_head.png and grid_headview.png (head close-up, scale 1.96).
Owner request 2026-12-04: actual deep eye sockets, an actual eye shape, a shaped beak."""
import math

from common import at, kit, mass, pair, spike

G = '04 head'
EYE = (24, 458, 172)                    # eye centre (owner 2026-12-04: 'eyes so far apart'): dx 30 -> 24, s 462 -> 458 keeps it on the skull
BROW_SHIFT = (-6, -4, -6)               # the brow follows the moved, bigger eye (in, forward, up) so it does not cover it
EYE_PUPILS = False                      # owner 2026-12-04 (voice): 'remove the pupils' (overrides the pet vault's pupil rule)
EYE_SCALE = 1.2                         # owner same day: eyes bigger (almond, pupil and socket all scale)
EYE_FACE = (.55, -.83, 0)               # direction the eye looks (out and forward), per side
SOCKET_DEPTH, SOCKET_GROW = 18, 1.35    # socket cut reaches this far out, and is this much bigger than the eye
EYE_SINK = 4                            # the eye surface sits this far inside the skull surface
# almond outline in the eye plane (u along the face toward the back, v up): inner corner low, outer corner high
ALMOND = [(u * EYE_SCALE, v * EYE_SCALE) for u, v in
          [(-9, -2), (-5, 3), (0, 5), (5, 5.5), (9, 3), (6, -1.5), (1, -3.5), (-4, -3)]]
PUPIL = [(u * EYE_SCALE, v * EYE_SCALE) for u, v in [(-1, 3.5), (1, 3.5), (1.2, -3), (-1.2, -3)]]
# upper beak as overlapping sections along the curved ridge: (s, ridge row, edge row, half width)
BEAK_SECTIONS = [[(458, 172, 208, 20), (432, 180, 208, 13)],
                 [(436, 179, 208, 14), (414, 190, 212, 7)],
                 [(418, 188, 212, 8), (404, 198, 218, 4)]]
HOOK_TIP = (0, 400, 234)
# owner 2026-12-04: 'a random floating part under the beak'. The lower bill now overlaps the upper beak's edge (row 208)
# and roots inside the skull (s 472), so it is attached, not a loose slab.
LOWER_BEAK = [(472, 205, 226, 15), (452, 206, 226, 13), (434, 207, 222, 9), (418, 208, 219, 4)]
NOSTRIL = (8, 444, 185)


def _eye_frame(side: int) -> tuple:
    f = (EYE_FACE[0] * side, EYE_FACE[1], EYE_FACE[2])
    u = (EYE_FACE[1] * -side, EYE_FACE[0], 0)                     # horizontal, perpendicular to f, toward the back
    return f, u, (0, 0, -1)                                       # v = up (rows grow down)


def _eye_point(side: int, du: float, dv: float, out: float) -> tuple:
    f, u, v = _eye_frame(side)
    c = (EYE[0] * side, EYE[1], EYE[2])
    return tuple(c[i] + u[i] * du + v[i] * dv + f[i] * out for i in range(3))


def skull() -> object:
    head = mass('skull', [(0, 470, 140), (28, 482, 143), (0, 536, 142), (30, 530, 148), (50, 482, 178),
                          (50, 528, 176), (44, 548, 196), (24, 452, 164), (26, 452, 196), (30, 470, 224),
                          (0, 466, 228), (26, 534, 222), (0, 540, 226), (0, 552, 182)], 'plume', G)
    for side in (1, -1):                # deep almond sockets: the eye's outline grown, cut from behind the eye outward
        pocket = [_eye_point(side, du * SOCKET_GROW, dv * SOCKET_GROW, out)
                  for du, dv in ALMOND for out in (-EYE_SINK - 4, SOCKET_DEPTH)]
        kit.cut(head, [at(*p) for p in pocket])
    return head


def eyes() -> None:
    for side, tag in ((1, 'R'), (-1, 'L')):
        dome = [_eye_point(side, du, dv, -EYE_SINK) for du, dv in ALMOND]
        dome += [_eye_point(side, du * .7, dv * .7, -EYE_SINK + 2) for du, dv in ALMOND]
        dome += [_eye_point(side, 0, 0.5, -EYE_SINK - 5)]
        kit.hull(f'eye {tag}', [at(*p) for p in dome], 'eye', G)
        if EYE_PUPILS:
            slit = [_eye_point(side, du, dv, -EYE_SINK + 2.6) for du, dv in PUPIL]
            slit += [_eye_point(side, du, dv, -EYE_SINK + 1.2) for du, dv in PUPIL]
            kit.hull(f'pupil {tag}', [at(*p) for p in slit], 'void', G)
        lid = [_eye_point(side, du, -5.5 + dv, out) for du, dv in ((-10, 0), (0, -1.5), (10, 2)) for out in (2, -4)]
        lid += [_eye_point(side, du, -8.5 + dv, out) for du, dv in ((-8, 0), (8, 2)) for out in (0, -5)]
        kit.hull(f'lower lid {tag}', [at(*p) for p in lid], 'plume_light', G)


def beak() -> None:
    uppers = []
    for i, sections in enumerate(BEAK_SECTIONS):
        pts = []
        for s, ridge, edge, half in sections:
            pts += [(0, s, ridge - 2), (half * .55, s, ridge + 3), (half, s, (ridge + edge) / 2 + 3),
                    (half * .8, s, edge), (0, s, edge + 1)]
        uppers.append(mass(f'upper beak {i}', pts, 'beak', G))
    mass('beak hook', [(0, 406, 196), (4, 406, 204), (5, 404, 216), (0, 402, 214), HOOK_TIP, (2, 403, 228)],
         'beak', G)
    pts = []
    for s, top, bot, half in LOWER_BEAK:
        pts += [(half, s, top), (half * .8, s, bot), (0, s, bot + 2), (0, s, top)]
    mass('lower beak', pts, 'gold_dark', G)
    dx, s, r = NOSTRIL
    for side in (1, -1):                # nostrils: small slots cut near the base of the bill
        kit.cut(uppers[0], [at(side * (dx + x), s + ds, r + dr)
                            for x in (-2, 10) for ds in (-4, 4) for dr in (-1.6, 1.6)])


def build() -> None:
    skull()
    eyes()
    # angry brow overhanging the socket: inner end low and forward, outer end high and back
    brow = [(8, 448, 168), (46, 466, 152), (52, 484, 158), (14, 456, 176), (30, 452, 160), (42, 476, 165), (26, 452, 166)]
    pair('brow', [(max(4, x + BROW_SHIFT[0]), s + BROW_SHIFT[1], r + BROW_SHIFT[2]) for x, s, r in brow], 'plume_dark', G)
    pair('cheek', [(34, 474, 188), (50, 490, 190), (48, 506, 214), (30, 486, 222), (38, 474, 204)], 'plume_light', G)
    beak()
    pair('beak wing', [(12, 458, 186), (34, 466, 192), (30, 470, 204), (14, 464, 206)], 'beak', G)
    mass('cere', [(0, 440, 166), (16, 450, 170), (18, 458, 180), (0, 452, 184), (0, 434, 176)], 'gold', G)
    mass('crest plate', [(0, 432, 172), (18, 446, 150), (0, 452, 116), (14, 470, 132), (0, 476, 148),
                         (12, 462, 160)], 'orange_light', G)
    spike('crest centre', (0, 486, 146), (0, 578, 40), 38, 16, 'orange', G, normal=(1, 0, 0))
    spike('crest side', (14, 492, 150), (58, 590, 84), 34, 12, 'orange', G, normal=(1, 0, .3))
