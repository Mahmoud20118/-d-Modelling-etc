"""Stone Lizard neck, torso, armour, 6 spine plates and the curled tail (S2 grey shape).
Torso stations (s, top_row, bottom_row, half_dx) from the side outline and the front/back widths."""
import math

from common import at, chunk, fw, kit, loft, mass, slab

G = '02 body'
T = '08 tail'
NECK = [(470, 244, 362, 80), (530, 254, 374, 94)]   # reaches into the skull: head connected (round 5)
# torso = three rounded masses (owner round 3: "body too boxy"); stations (s, top_row, bottom_row, half_dx)
CHEST = [(462, 274, 396, 86), (500, 270, 414, 104), (556, 278, 420, 110), (592, 286, 414, 104)]
MIDDLE = [(580, 288, 410, 98), (640, 294, 406, 96), (684, 296, 410, 100)]
# owner round 7: the hips end over the hind leg and taper into the tail root (was: torso stretched to the curl)
HIPS = [(668, 292, 410, 102), (728, 294, 414, 106), (764, 302, 402, 92), (790, 322, 382, 66)]
# owner round 7 ("narrow the body"): the plates stand out ~ARMOUR_ALLOW px, so the core is that much narrower and the
# armoured outline lands on the sheet's width (round 6 was 13% wider from the front and back)
ARMOUR_ALLOW = 16


def _narrow(stations: list, by: float = ARMOUR_ALLOW) -> list:
    return [(s, top, bot, half - by) for s, top, bot, half in stations]


CHEST, MIDDLE, HIPS = _narrow(CHEST), _narrow(MIDDLE), _narrow(HIPS)
BELLY_F = [(488, 396), (582, 400), (578, 426), (494, 424)]      # stepped belly plates under chest and hips
BELLY_H = [(664, 398), (762, 396), (756, 420), (668, 424)]
FLANK = [(566, 318), (642, 322), (644, 374), (570, 378)]         # big plate on each flank, between the armour
PAULDRON = [(480, 300), (556, 290), (560, 330), (530, 376), (474, 366)]
PAULDRON_LOW = [(486, 352), (552, 346), (548, 398), (492, 402)]   # rounds the shoulder's lower outline
HIP = [(626, 312), (700, 302), (710, 350), (690, 390), (626, 386)]
CHEST_V = [(84, 348), (64, 398), (30, 426)]     # (half_dx front px, row): narrows downward like the sheet
CHEST_S = (468, 510)                             # front and back side columns of the chest core (round 7: pushed in)
CHEST_SIDE = [(458, 340), (512, 336), (514, 398), (462, 402)]
SPINE = [(505, 226, 552, 268), (558, 240, 602, 280), (608, 252, 652, 290),       # (s0, top, s1, bottom) each
         (656, 262, 698, 298), (702, 272, 742, 306), (746, 284, 786, 316)]
SPINE_SINK = 22        # rows a plate's base goes into the back
SPINE_HALF = 36        # half-width of the first spine link (back view: links ~70 px wide)
# owner round 7: one thick tail growing out of the hips (root inside them), measured on the sheet's side view:
# root ~90 px tall at s 740, curl over s 830-845, down to the spike at s ~795
TAIL = [(738, 346, 46), (784, 338, 42), (822, 358, 37), (840, 396, 32), (826, 430, 27), (800, 450, 22)]   # (s, r, half-thickness)
TAIL_DX = [0, -4, -18, -44, -64, -72]   # swings aside low down, behind the hind leg: hidden from the front
TIP_DX = -92                      # toward the back view's right, as the sheet draws it
TAIL_FLATS = [1.3, 1.25, 1.15, 1.05, 1.0, 1.0]   # sideways radius / in-plane radius per station: wide root, rounder tip
TAIL_TIP = (722, 474)
TAIL_OVER = .18        # round 7: links overlap so the tail reads as one piece (owner: "the tail runs seamlessly")
CURL_CENTRE = (790, 400)
TAIL_RIDGE = False
RIDGE_LIFT, RIDGE_R = .62, .34   # tail ridge band: offset and size as shares of the link radius


def spine_plate(i: int, s0: float, top: float, s1: float, bot: float) -> None:
    """one link of the spine chain (owner round 5): a wide dark block that overlaps its neighbours, an orange
    panel over its whole top face and an orange window on each side, like the sheet's side and back views"""
    rim = [(s0 - 5, top + 4), (s1 + 5, top), (s1 + 7, bot + SPINE_SINK), (s0 - 7, bot + SPINE_SINK)]
    slab(f'spine{i}_rim', rim, SPINE_HALF - i * 1.6, 'stone_dark', G, bevel=.12)
    side = [(s0 + 5, top + 9), (s1 - 5, top + 6), (s1 - 5, bot - 4), (s0 + 5, bot - 2)]
    slab(f'spine{i}_side', side, SPINE_HALF + 1.5 - i * 1.6, 'orange', G, bevel=0)   # S4: crisp box, half the tris
    cap = [(s0 + 4, top - 2), (s1 - 4, top - 6), (s1 - 4, top + 7), (s0 + 4, top + 10)]
    slab(f'spine{i}_cap', cap, SPINE_HALF - 8 - i * 1.6, 'orange', G, bevel=0)


def _out_normal(a: tuple, b: tuple) -> tuple:
    """in-plane unit normal of segment a->b that points away from the tail curl's centre"""
    ds, dr = b[1] - a[1], b[2] - a[2]
    ln = math.hypot(ds, dr) or 1
    ns, nr = -dr / ln, ds / ln
    ms, mr = (a[1] + b[1]) / 2, (a[2] + b[2]) / 2
    if (ms + ns - CURL_CENTRE[0]) ** 2 + (mr + nr - CURL_CENTRE[1]) ** 2 < (ms - CURL_CENTRE[0]) ** 2 + (mr - CURL_CENTRE[1]) ** 2:
        ns, nr = -ns, -nr
    return ns, nr


def tail() -> None:
    """blocky tail links that shrink toward the tip, each with a dark ridge block on the outer edge of the curl,
    continuing the spine chain down the tail (owner round 5: the tail did not look like the sheet)"""
    for i in range(len(TAIL) - 1):
        (sa, ra, wa), (sb, rb, wb) = TAIL[i], TAIL[i + 1]
        xa, xb = TAIL_DX[i], TAIL_DX[i + 1]
        a = (xa - (xb - xa) * TAIL_OVER, sa - (sb - sa) * TAIL_OVER, ra - (rb - ra) * TAIL_OVER)
        b = (xb, sb, rb)
        chunk(f'seg{i}', a, b, wa, wb, 'stone', T, flat=TAIL_FLATS[i])   # round 7: each link ends at the next one's size: no steps
        ns, nr = _out_normal(a, b)
        lift = wa * RIDGE_LIFT                 # a low raised band on the outer edge, not a fin
        ra_, rb_ = (a[0], a[1] + ns * lift, a[2] + nr * lift), (b[0], b[1] + ns * lift * .9, b[2] + nr * lift * .9)
        if TAIL_RIDGE:                         # off: the sheet's tail is plain stacked links (ridge read as stuck-on boxes)
            chunk(f'ridge{i}', ra_, rb_, wa * RIDGE_R, wb * RIDGE_R * .9, 'stone_dark', T, flat=1.3)
    s, r, w = TAIL[-1]
    x = TAIL_DX[-1]
    base = [at(x + dx, s + ds, r + dr) for dx in (-w * .95, w * .95) for ds, dr in ((10, -22), (18, 12), (-8, 20), (0, -20))]
    base += [at(x, s - 14, r + 2)]               # chunky faceted crystal, as the sheet draws it
    kit.hull('spike', base + [at(TIP_DX, *TAIL_TIP)], 'orange', T)


def chest() -> None:
    """V-shaped lower chest under the jaw (front view): a block narrowing downward plus angled side plates"""
    pts = []
    for k, s in enumerate(CHEST_S):
        for half, r in CHEST_V:
            lean = 6 if r > 400 and k == 0 else 0          # the V's point juts slightly forward
            pts += [at(fw(half), s - lean, r), at(-fw(half), s - lean, r)]
    kit.hull('chest_v', pts, 'stone_dark', G)                # dark core: the front plates cover it
    slab('chest_side', CHEST_SIDE, fw(18), 'stone_light', G, dx0=fw(72), both=True, drop=-20, bevel=.25)


def build() -> None:
    loft('neck', NECK, 'stone', G)
    mass('chest', CHEST, 'stone_dark', G)          # dark core: plates.py covers it
    mass('middle', MIDDLE, 'stone_dark', G)
    mass('hips', HIPS, 'stone_dark', G)
    slab('belly_f', BELLY_F, fw(70), 'stone_dark', G, bevel=.3)
    slab('belly_h', BELLY_H, fw(68), 'stone_dark', G, bevel=.3)
    # round-4 armour (owner: 'make the armor like this'): traced plates replace this block
    # slab('pauldron', PAULDRON, 18, 'stone_light', G, dx0=fw(112), both=True, inner=36, drop=30, bevel=.14)
    # round-4 armour (owner: 'make the armor like this'): traced plates replace this block
    # slab('pauldron_low', PAULDRON_LOW, 14, 'stone', G, dx0=fw(106), both=True, inner=26, drop=-14, bevel=.14)
    chest()
    # round-4 armour (owner: 'make the armor like this'): traced plates replace this block
    # slab('hip', HIP, 16, 'stone_light', G, dx0=fw(104), both=True, inner=30, drop=20, bevel=.14)
    for i, box in enumerate(SPINE):
        spine_plate(i + 1, *box)
    tail()
