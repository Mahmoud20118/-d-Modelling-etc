"""Thick tree-trunk legs that grow out of the body: each is one smooth-flowing skin with only a faint
bark ridge below the shoulder, tiger stripes built into its own edges, and a wide paw with three toes."""
import math

from kit import hull, skin

G = '03 torso'            # leg skins are melted into the body
PAWS = '04 legs'
PAW_WIDE = 1.28
PAW_LONG = 1.2            # how far the paw steps forward of the ankle
PAW_FLAT = .84
SIDES = 10
RIDGE = .05               # how deep the trunk ridges are (share of the leg radius)
TWIST = .35               # how far the ridges wind around the leg from top to bottom (radians)
# (v, |x| centre, u front edge, u back edge, half_x) from deep inside the body down into the paw.
# The two edges follow the owner's second red outline over the side view (25 Nov 2026): thick at the top,
# tapering smoothly to a slim ankle, with no single row jutting out.
FRONT = ((372, 70, 445, 575, 42), (455, 140, 422, 622, 78), (520, 168, 418, 632, 96), (590, 184, 421, 630, 106),
         (655, 192, 426, 618, 102), (718, 193, 433, 600, 94), (775, 193, 443, 578, 88), (835, 190, 438, 556, 82),
         (885, 190, 432, 542, 80), (945, 190, 418, 530, 80))
REAR = ((378, 60, 885, 1040, 45), (455, 128, 838, 1070, 76), (522, 168, 815, 1090, 96), (582, 184, 824, 1097, 106),
        (642, 188, 868, 1096, 102), (695, 188, 902, 1093, 96), (748, 186, 936, 1088, 90),
        (800, 186, 972, 1086, 82), (852, 188, 982, 1090, 80), (900, 190, 983, 1092, 80), (945, 190, 968, 1100, 82))
# (row, half-width, tilt): black bands; a plain row is just (row, 0, 0)
FRONT_ROWS = ((372, 0, 0), (455, 0, 0), (532, 24, 30), (600, 0, 0), (652, 23, -24), (712, 0, 0), (766, 17, 18),
              (822, 0, 0), (880, 0, 0), (945, 0, 0))
REAR_ROWS = ((378, 0, 0), (455, 0, 0), (535, 25, -34), (606, 0, 0), (650, 21, -22), (702, 0, 0), (750, 18, 22),
             (800, 0, 0), (855, 0, 0), (900, 0, 0), (945, 0, 0))
OUTER = math.radians(100)             # stripes are widest on the outer side of the leg


def at_row(stations, v):
    """(centre x, centre u, half x, half u) of the leg at row v"""
    row = stations[-1]
    for a, b in zip(stations, stations[1:]):
        if v <= b[0]:
            t = max((v - a[0]) / (b[0] - a[0]), 0)
            row = [a[k] + (b[k] - a[k]) * t for k in range(5)]
            break
    _, cx, front, back, hx = row
    return cx, (front + back) / 2, hx, (back - front) / 2


def surface(stations, a, v):
    """point on the leg skin at angle a (0 = front, 90 = outer side) and row v"""
    cx, cu, hx, hu = at_row(stations, v)
    grown = min(max((v - 490) / 150, 0), 1)                 # ridges fade out where the leg meets the body
    k = round(a / math.tau * SIDES)
    turn = TWIST * (v - 600) / 300
    swell = 1 + RIDGE * grown * math.cos(math.pi * k + turn * 4)
    boxy = lambda t: math.copysign(abs(t) ** .8, t)
    return cx + boxy(math.sin(a)) * hx * swell, cu - boxy(math.cos(a)) * hu * swell, v


def rows(stripe_rows):
    """expand stripes into ring height functions of the angle, and note which bands are black"""
    rings, black = [], []
    for v, half, tilt in stripe_rows:
        def height(a, edge, v=v, half=half, tilt=tilt):
            wide = .28 + .72 * max(0, math.cos(a - OUTER))      # pinched on the inside, broad outside
            return v + edge * half * wide + tilt * math.cos(a)

        if half:
            black.append(len(rings))
            rings += [lambda a, h=height: h(a, -1), lambda a, h=height: h(a, 1)]
        else:
            rings.append(lambda a, h=height: h(a, 0))
    return rings, black


def trunk(name, stations, stripe_rows):
    heights, black = rows(stripe_rows)
    angles = [math.tau * k / SIDES for k in range(SIDES)]
    rings, floor = [], [-1e9] * SIDES
    for height in heights:
        row = [max(height(a), floor[k] + 6) for k, a in enumerate(angles)]      # rings never cross
        floor = row
        rings.append([surface(stations, a, v) for a, v in zip(angles, row)])

    def colour(band, side):
        if band in black:
            return 'black'
        return 'orange_deep' if side in (4, 5) else 'orange'                    # shaded back face

    return skin(name, rings, colour, G, both=True)


def paw(name, cx, cu):
    """square palm, three short block toes with sloped tops, dark wedges on the claws"""
    w = PAW_WIDE

    def at(x, u, v):
        """stretch the paw forward and flatten it toward the ground"""
        return x, cu + u * PAW_LONG, 995 - (995 - v) * PAW_FLAT

    palm = [(sx * x, u, v) for x, u, v in ((98, -18, 922), (86, 10, 894), (86, 96, 900), (98, 118, 940),
                                           (98, -18, 995), (98, 118, 995)) for sx in (1, -1)]
    hull(name + ' palm', [at(cx + x * w, u, v) for x, u, v in palm], 'stone', PAWS, both=True)
    hull(name + ' toe backing', [at(cx + sx * 90 * w, u, v) for sx in (1, -1) for u, v in
                                 ((-34, 958), (-8, 938), (-34, 994), (-8, 994))], 'void', PAWS, both=True)
    for i, offset in enumerate((-64, 0, 64)):
        x, lead = cx + offset * w, -10 if offset == 0 else 0
        side = ((-66, 953), (-48, 922), (-12, 908), (-6, 995), (-62, 995))          # (u, v) toe profile
        pts = [at(x + sx * (27 if u < -40 else 29) * w, u + lead, v) for sx in (1, -1) for u, v in side]
        hull('%s toe %d' % (name, i), pts, 'stone', PAWS, both=True)
        claw = [at(x - 14, -69 + lead, 995), at(x + 14, -69 + lead, 995), at(x, -69 + lead, 954),
                at(x, -56 + lead, 960), at(x, -82 + lead, 995)]
        hull('%s claw %d' % (name, i), claw, 'charcoal', PAWS, both=True)


def build():
    """returns the four leg skins, ready to be melted into the body"""
    skins = trunk('front leg', FRONT, FRONT_ROWS) + trunk('rear leg', REAR, REAR_ROWS)
    paw('front paw', 192, 405)
    paw('rear paw', 192, 976)
    return skins
