"""Torso, neck and tail as flowing striped skins (melted together with the legs), plus the spine
ridge, a few belly tufts and the tail brush."""
import math

from kit import block, shard, skin, tube

G = '03 torso'
T = '05 tail'
SIDES = 12
# (u, v_top, v_bottom, half_x) from chest to rump. Back and belly lines follow the owner's red outline.
TORSO = ((330, 425, 565, 80), (382, 368, 650, 128), (465, 338, 698, 156), (578, 334, 708, 150),
         (660, 360, 710, 134), (722, 386, 712, 126), (790, 402, 710, 122), (865, 390, 704, 126),
         (955, 396, 688, 142), (1020, 412, 652, 128), (1068, 452, 600, 98), (1096, 502, 556, 62))
# (u, half-width, tilt): black bands; a plain ring is just (u, 0, 0)
TORSO_ROWS = ((330, 0, 0), (382, 0, 0), (440, 19, 28), (505, 0, 0), (578, 26, 42), (650, 0, 0), (712, 26, 42),
              (778, 0, 0), (838, 27, 42), (900, 0, 0), (960, 24, 38), (1025, 0, 0), (1070, 0, 0), (1096, 0, 0))
# (u, v_top, v_bottom, half_x) from the shoulders up into the back of the head
NECK = ((470, 352, 610, 118), (385, 312, 575, 104), (292, 245, 455, 74))
# (u, v, radius) along the tail
TAIL = ((1046, 492, 60), (1136, 500, 52), (1169, 538, 47), (1178, 578, 42), (1178, 614, 40), (1171, 650, 39),
        (1170, 676, 38), (1173, 708, 38), (1188, 752, 40), (1218, 806, 34))
TAIL_BLACK = (3, 5)


def at_u(u):
    for a, b in zip(TORSO, TORSO[1:]):
        if u <= b[0]:
            t = max((u - a[0]) / (b[0] - a[0]), 0)
            return [a[k] + (b[k] - a[k]) * t for k in range(1, 4)]
    return list(TORSO[-1][1:])


def section(u, v_top, v_bot, half, a):
    """point on a boxy cross-section at angle a (0 = back, 180 = belly)"""
    boxy = lambda t: math.copysign(abs(t) ** .75, t)
    mid, tall = (v_top + v_bot) / 2, (v_bot - v_top) / 2
    return boxy(math.sin(a)) * half, u, mid - boxy(math.cos(a)) * tall


def torso():
    angles = [math.tau * k / SIDES for k in range(SIDES)]
    rings, black, floor = [], [], [-1e9] * SIDES
    for u, half, tilt in TORSO_ROWS:
        edges = (-1, 1) if half else (0,)
        if half:
            black.append(len(rings))
        for edge in edges:
            ring, row = [], []
            for k, a in enumerate(angles):
                fold = math.acos(math.cos(a))                    # 0 on the back, pi on the belly
                wide = max(.14, 1 - fold / 2.7)                  # broad on the back, thin at the belly
                at = max(u + edge * half * wide + tilt * math.cos(fold), floor[k] + 5)
                at = min(max(at, TORSO[0][0]), TORSO[-1][0] + 4)
                row.append(at)
                ripple = 1 + .022 * math.cos(math.pi * (len(rings) + min(k, SIDES - k)))
                v_top, v_bot, wide_x = at_u(at)
                ring.append(section(at, v_top, v_bot, wide_x * ripple, a))
            rings.append(ring)
            floor = row

    def colour(band, side):
        if band in black:
            return 'black'
        if side in (4, 5, 6, 7):
            return 'orange_deep'                                 # shaded belly
        return 'orange_light' if side in (0, 11) else 'orange'

    return skin('torso core', rings, colour, G)


def neck():
    angles = [math.tau * k / 10 for k in range(10)]
    rings = [[section(u, top, bottom, half, a) for a in angles] for u, top, bottom, half in NECK]
    return skin('neck', rings, lambda band, side: 'orange_deep' if side in (4, 5) else 'orange', G)


def tail():
    """eight-sided tail with black rings, a gold collar and a spiked brush"""
    angles = [math.tau * (k + .5) / 8 for k in range(8)]
    rings = []
    for i, (u, v, r) in enumerate(TAIL):
        before, after = TAIL[max(i - 1, 0)], TAIL[min(i + 1, len(TAIL) - 1)]
        du, dv = after[0] - before[0], after[1] - before[1]
        long = math.hypot(du, dv)
        nu, nv = dv / long, -du / long                           # across the tail, in the side view
        rings.append([(math.sin(a) * r, u + math.cos(a) * r * nu, v + math.cos(a) * r * nv) for a in angles])
    return skin('tail', rings, lambda band, side: 'black' if band in TAIL_BLACK else 'orange', G)


def spine():
    """ridge plates where the back shows between mane and saddle"""
    for i, (u, v) in enumerate(((455, 340), (545, 337), (625, 352), (1035, 426))):
        block('spine plate %d' % i, [(34, u - 28, v + 18), (52, u + 24, v + 36), (14, u + 62, v - 4),
                                     (18, u - 6, v - 14), (20, u - 30, v + 34)], ('black', 'orange')[i % 2], G)


def tufts():
    """two small locks of fur on each side of the rump; the belly line stays clean"""
    for i, (base, tip, colour) in enumerate((((120, 1060, 515), (180, 1155, 500), 'orange'),
                                             ((76, 1085, 495), (104, 1180, 540), 'black'))):
        shard('flank tuft %d' % i, base, tip, 46, 28, colour, G, both=True)


def tail_brush():
    for i in range(4):
        u, v, r = TAIL[(1, 2, 4, 6)[i]]
        shard('tail spine %d' % i, (0, u + r * .35, v - r * .15), (0, u + r * 2.1, v - r * .3), r * .75, r * .5,
              ('black', 'orange_light')[i % 2], T, normal=(1, 0, 0))
    tube('tail gold ring', [((0, 1182, 736), 45), ((0, 1189, 752), 52), ((0, 1198, 768), 45)], 'gold', T, sides=8)
    shard('tail ring spike', (34, 1190, 752), (88, 1205, 728), 30, 26, 'gold', T, both=True)
    brush = (((0, 1215, 815), (0, 1252, 662), 98, 'orange_light'), ((0, 1205, 805), (0, 1330, 742), 94, 'orange'),
             ((0, 1208, 825), (0, 1342, 862), 102, 'black'), ((0, 1208, 820), (0, 1272, 968), 106, 'orange_dark'),
             ((0, 1210, 822), (0, 1170, 935), 76, 'orange'), ((0, 1210, 800), (0, 1170, 695), 54, 'black'))
    for i, (base, tip, w, colour) in enumerate(brush):
        shard('tail brush %d' % i, base, tip, w, w * .78, colour, T, normal=(1, 0, 0), belly=.5)
    shard('brush side low', (16, 1212, 820), (80, 1298, 892), 70, 50, 'orange', T, both=True, belly=.5)
    shard('brush side high', (16, 1210, 805), (74, 1285, 722), 60, 44, 'black', T, both=True, belly=.5)


def build():
    """returns the torso, neck and tail skins, ready to be melted together with the legs"""
    skins = torso() + neck() + tail()
    spine()
    tufts()
    tail_brush()
    return skins
