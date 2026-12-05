"""Saber-tooth lion HEAD in the style of the owner's faceted-creature-kit scripts (spirit_head.py and friends).

The same file runs under the real Blender kit (bpy present; smoke-tested headless in Blender 5.2.3) or through
tools/forma_kit.py, which answers the kit API with Forma solids:  python -I tools/forma_kit.py models/saber_head/saber_head.py

COORDINATES ARE ESTIMATES read by eye off reference.webp (top row, side view left, front view right; this
creature has no trace). Every point is (dx, s, r) in that image's own pixels:
  dx = sideways from the face centre line (front view centre is image column 445), s = side-view column
  (nose tip about 22, back of the skull about 190), r = image row from the top of the sheet.
"""
import math

try:
    import bpy  # noqa: F401  (present only inside Blender)
    import kit
except ImportError:
    import forma_kit as kit

G = '04 head'
MANE = '06 mane'
GROUP = [G]                        # group the next spike/blade lands in (the mane builder switches it)
SCALE = 2                          # kit pixels per sheet pixel
MID_S, TOP_ROW = 140, 330          # sheet column and row that map to world y = 0 and z = 0
NOTCH_TONES = {'O': ('orange_light', 'orange', 'orange_dark'), 'D': ('orange', 'orange_dark', 'orange_deep'),
               'K': ('charcoal', 'black', 'void')}
HEAD_COLOURS = {                   # sampled by eye from the sheet's top row
    'orange': 'f27a20', 'orange_light': 'fb9a3c', 'orange_dark': 'c85a16', 'orange_deep': '9a4012',
    'black': '2a252b', 'charcoal': '3c353d', 'cream': 'f4ead2', 'ivory': 'fffaf0', 'stone': 'd9d1c2',
    'gold': 'd5a638', 'gold_dark': '9a7020', 'red': 'a5263a', 'red_dark': '5a1220', 'cyan': '28dccb',
    'gem_light': '9ff7ec', 'nose': '3a1e26', 'void': '140d10',
}


def at(dx: float, s: float, r: float) -> tuple:
    """sheet pixels -> kit pixels (x, u, v)"""
    return dx * SCALE, 700 + (s - MID_S) * SCALE, 995 - (TOP_ROW - r) * SCALE


def mass(name: str, points: list, colour: str) -> object:
    """a solid centred on the face: give the right half, the left is mirrored in"""
    full = list(points) + [(-x, s, r) for x, s, r in points if x]
    return kit.hull(name, [at(*p) for p in full], colour, G)[0]


def pair(name: str, points: list, colour: str) -> None:
    kit.hull(name, [at(*p) for p in points], colour, G, both=True)


def ring(s: float, top: float, bot: float, half: float, tw: float = .5, bw: float = .5, shoulder: float = .88) -> list:
    """ten-point cross-section of the head at side column s: flat top and bottom, two shoulders, two sides"""
    mid = (top + bot) / 2
    pts = [(-half * tw, s, top), (half * tw, s, top), (half * shoulder, s, top + (mid - top) * .5),
           (half, s, mid), (half * shoulder, s, mid + (bot - mid) * .5), (half * bw, s, bot),
           (-half * bw, s, bot), (-half * shoulder, s, mid + (bot - mid) * .5), (-half, s, mid),
           (-half * shoulder, s, top + (mid - top) * .5)]
    return [at(*p) for p in pts]


def loft(name: str, stations: list, colour: str, **shape) -> object:
    return kit.skin(name, [ring(*st, **shape) for st in stations], lambda band, side: colour, G, split=False)[0]


def spike(name: str, root: tuple, tip: tuple, width: float, thick: float, colour: str, belly: float = .32,
          normal: tuple = (0, -1, .15)) -> None:
    both = bool(root[0] or tip[0])
    kit.shard(name, at(*root), at(*tip), width * SCALE, thick * SCALE, colour, GROUP[0], normal=normal, both=both,
              belly=belly)


def blade(name: str, root: tuple, tip: tuple, width: float, tone: str, normal: tuple = (0, -1, .2),
          teeth: int = 1, lift: float = .08, droop: float = 0.0) -> None:
    """notched, three-tone leaf; falls back to the kit's plain leaf where the kit has no leaf3 (real Blender kit)"""
    both = bool(root[0] or tip[0])
    if hasattr(kit, 'leaf3'):
        kit.leaf3(name, at(*root), at(*tip), width * SCALE, NOTCH_TONES[tone], GROUP[0], normal=normal, both=both,
                  teeth=teeth, lift=lift, droop=droop)
    else:
        kit.leaf(name, at(*root), at(*tip), width * SCALE, NOTCH_TONES[tone][1], GROUP[0], normal=normal, both=both)


# ------------------------------------------------------------------ skull, muzzle, cheeks
def build_skull() -> object:
    skull = loft('skull', [(50, 140, 192, 34), (66, 128, 212, 60), (84, 119, 230, 74), (106, 111, 243, 86),
                           (130, 106, 248, 90), (152, 106, 248, 88), (172, 111, 242, 80), (188, 122, 230, 66),
                           (200, 140, 214, 46)], 'orange', tw=.38, bw=.5, shoulder=.9)
    pair('brow ridge', [(14, 60, 172), (30, 54, 163), (66, 64, 158), (76, 90, 168), (64, 98, 178),
                        (26, 64, 182), (50, 76, 186)], 'charcoal')
    pair('brow plate', [(8, 52, 150), (34, 54, 142), (64, 70, 140), (72, 96, 150), (40, 78, 160),
                        (12, 58, 164)], 'orange_light')
    mass('forehead', [(10, 50, 144), (30, 56, 134), (30, 80, 124), (0, 70, 118), (0, 50, 148), (44, 74, 140)],
         'orange_light')
    pair('temple plate', [(70, 96, 152), (86, 112, 168), (92, 130, 200), (80, 120, 232), (62, 92, 214),
                          (74, 84, 184)], 'orange_dark')
    pair('cheek plane', [(62, 82, 205), (88, 102, 214), (98, 132, 240), (74, 112, 266), (52, 82, 262),
                         (80, 94, 240)], 'orange')
    pair('cheek ridge', [(60, 74, 200), (76, 90, 196), (94, 124, 222), (86, 112, 232), (64, 82, 226)],
         'orange_light')
    pair('jowl', [(46, 80, 250), (66, 100, 252), (72, 124, 260), (62, 118, 304), (40, 96, 316), (28, 70, 306),
                  (34, 70, 270)], 'orange_dark')
    pair('jowl fur', [(30, 70, 286), (56, 96, 290), (58, 116, 306), (40, 100, 322), (22, 66, 316)], 'cream')
    return skull


POCKET = ((14, 46, 196), (30, 44, 182), (64, 54, 172), (72, 62, 186), (36, 60, 203), (18, 56, 207),
          (14, 84, 196), (30, 82, 182), (64, 92, 172), (72, 98, 188), (36, 94, 203), (18, 92, 207))
MASK = ((16, 50, 190), (46, 54, 170), (70, 74, 166), (74, 90, 186), (52, 70, 206), (22, 56, 210))


def build_eyes(skull: object) -> None:
    for sx in (1, -1):                                       # real pockets (a Forma boolean) in skull and mask
        pocket = [at(sx * x, s, r) for x, s, r in POCKET]
        kit.cut(skull, pocket)
        mask = kit.hull('mask band' + (' R' if sx > 0 else ' L'), [at(sx * x, s, r) for x, s, r in MASK], 'black', G)
        kit.cut(mask[0], pocket)
    pair('eye', [(18, 66, 198), (28, 62, 188), (62, 72, 176), (68, 78, 188), (40, 72, 202), (22, 70, 206)],
         'cyan')
    pair('eye shine', [(32, 64, 190), (58, 70, 180), (62, 72, 186), (40, 68, 196)], 'gem_light')


def build_muzzle() -> None:
    loft('muzzle', [(24, 228, 264, 14), (38, 212, 270, 30), (58, 194, 274, 46), (80, 176, 270, 62)],
         'orange', tw=.5, bw=.5)
    mass('nose bridge', [(8, 28, 222), (14, 44, 204), (16, 62, 186), (6, 70, 176), (0, 66, 178), (0, 26, 224),
                         (4, 40, 214)], 'orange_light')
    mass('nose', [(0, 20, 232), (16, 24, 226), (20, 32, 238), (8, 30, 252), (0, 24, 254), (0, 36, 224),
                  (12, 38, 232)], 'nose')
    pair('whisker pad', [(4, 24, 244), (26, 22, 250), (52, 46, 244), (58, 70, 254), (46, 74, 268),
                         (24, 40, 268), (6, 26, 262), (30, 58, 270)], 'ivory')
    pair('upper lip', [(8, 30, 262), (34, 44, 264), (50, 80, 264), (50, 84, 270), (30, 50, 272),
                       (8, 30, 270)], 'stone')
    for i, (root, tip) in enumerate((((54, 52, 252), (62, 54, 288)), ((62, 62, 254), (74, 66, 290)),
                                     ((40, 44, 258), (44, 44, 282)), ((66, 72, 252), (82, 80, 284)))):
        spike(f'pad fur {i}', root, tip, 14, 11, 'ivory' if i % 2 == 0 else 'cream', belly=.4)


def build_mouth() -> None:
    mass('mouth', [(0, 36, 262), (24, 40, 264), (36, 78, 268), (36, 96, 300), (22, 44, 306), (0, 38, 308),
                   (0, 96, 270)], 'red')
    mass('mouth roof', [(0, 40, 262), (22, 44, 262), (34, 80, 266), (0, 80, 262), (0, 44, 272),
                        (18, 50, 276)], 'red_dark')
    loft('jaw', [(30, 300, 338, 18), (55, 298, 346, 30), (78, 290, 338, 40), (96, 272, 312, 46)], 'cream',
         tw=.5, bw=.3, shoulder=.8)
    mass('chin', [(0, 28, 322), (14, 30, 318), (18, 44, 336), (10, 52, 350), (0, 52, 352), (0, 28, 336)],
         'ivory')
    for i, dx in enumerate((8, 20, 33)):                     # lower teeth on the jaw
        spike(f'lower tooth {i}', (dx, 36 + i * 4, 304), (dx + 1, 34 + i * 4, 286), 8, 6, 'ivory', belly=.3,
              normal=(0, -1, 0))
    for i, dx in enumerate((10, 22, 34)):                    # small upper teeth
        spike(f'upper tooth {i}', (dx, 38 + i * 4, 268), (dx, 36 + i * 4, 284), 7, 5, 'ivory', belly=.3,
              normal=(0, -1, 0))


def build_fangs() -> None:
    """two long sabre fangs, stacked shards so the tip curves forward as the side view draws it"""
    spike('sabre fang root', (46, 70, 244), (47, 66, 282), 40, 32, 'ivory', belly=.45, normal=(0, -1, 0))
    spike('sabre fang top', (47, 66, 270), (48, 58, 320), 33, 26, 'ivory', belly=.3, normal=(0, -1, 0))
    spike('sabre fang tip', (48, 59, 310), (49, 50, 358), 17, 14, 'ivory', belly=.2, normal=(0, -1, 0))


# ------------------------------------------------------------------ crown
def build_crown() -> None:
    kit.rail('crown band', [at(*p) for p in (
        (-94, 118, 126), (-74, 92, 134), (-42, 66, 146), (-14, 52, 158), (0, 50, 160), (14, 52, 158),
        (42, 66, 146), (74, 92, 134), (94, 118, 126))], 6.5 * SCALE, 6 * SCALE, 'gold', G)
    kit.rail('crown back band', [at(*p) for p in (
        (94, 118, 126), (98, 146, 118), (90, 176, 124))], 4 * SCALE, 4 * SCALE, 'gold_dark', G, both=True)
    kit.hull('crown gem', [at(*p) for p in (
        (0, 44, 100), (16, 48, 138), (0, 52, 176), (-16, 48, 138), (0, 36, 138), (0, 60, 138))], 'cyan', G)
    kit.hull('crown gem frame', [at(*p) for p in (
        (0, 52, 90), (24, 56, 138), (0, 60, 186), (-24, 56, 138), (0, 46, 138), (0, 70, 138))], 'gold', G)
    for i, (root, tip, w) in enumerate((((88, 108, 128), (106, 120, 52), 18), ((66, 92, 134), (78, 100, 92), 13))):
        spike(f'crown horn {i}', root, tip, w, w * .8, 'gold', belly=.3, normal=(0, -1, .1))


# ------------------------------------------------------------------ mane, crest, ruffs
CENTRE_ROW = 178
CYCLE = (1.0, .8, 1.15, .88, 1.06, .74)


def fan(name: str, angles: list, root_ab: tuple, tip_ab: tuple, s_root: float, s_tip: float, width: float,
        colour: str, thick: float = 10, tone: str = '', drop: float = 0.0) -> None:
    """spikes radiating round the face: angle 0 is straight up, 90 straight out, 180 down (right half, mirrored)"""
    for i, ang in enumerate(angles):
        a = math.radians(ang)
        k = CYCLE[i % len(CYCLE)]
        root = (root_ab[0] * math.sin(a), s_root, CENTRE_ROW - root_ab[1] * math.cos(a))
        tip = (tip_ab[0] * k * math.sin(a), s_tip + 40 * (k - 1), CENTRE_ROW - tip_ab[1] * k * math.cos(a) + drop)
        if tone:
            blade(f'{name} {i}', root, tip, width * (.8 + .3 * k), tone)
        else:
            spike(f'{name} {i}', root, tip, width * (.8 + .3 * k), thick, colour, belly=.4)


def build_mane() -> None:
    GROUP[0] = MANE
    kit.hull('mane core', [at(*p) for p in (
        (-80, 118, 150), (80, 118, 150), (88, 150, 200), (76, 175, 262), (-76, 175, 262), (-88, 150, 200),
        (0, 140, 120), (0, 190, 150), (0, 200, 250), (-60, 190, 200), (60, 190, 200))], 'black', MANE)
    # outer ring: black on top and low, big orange ruffs out at the sides, shorter orange rings nearer the face
    fan('mane black far', [10, 30, 50, 70, 90, 110], (76, 68), (190, 184), 146, 226, 64, 'black', 30)
    fan('mane black low', [130, 150, 170], (70, 66), (126, 156), 132, 200, 50, 'black', 24)
    fan('mane black mid', [16, 38, 60, 82], (78, 70), (132, 122), 128, 176, 46, 'charcoal', 22)
    fan('mane orange ruff', [62, 80, 98, 116], (84, 70), (176, 138), 112, 150, 52, 'orange', 22, tone='O')
    fan('mane orange mid', [12, 34, 54], (80, 70), (116, 104), 114, 152, 46, 'orange_dark', 20, tone='D')
    fan('mane orange near', [10, 32, 54, 76, 98, 120, 142], (80, 66), (106, 98), 104, 126, 34, 'orange_light', 16,
        tone='O')
    # tall orange crest up the middle of the forehead and over the skull (big notched blades)
    for i, (root, tip, w) in enumerate((((0, 100, 112), (0, 150, 6), 46), ((0, 120, 108), (0, 176, 34), 40),
                                        ((14, 96, 116), (26, 140, 22), 34), ((32, 98, 122), (60, 156, 44), 34),
                                        ((52, 104, 130), (92, 164, 70), 32))):
        blade(f'crest {i}', root, tip, w, 'O' if i % 2 == 0 else 'D', normal=(0, -1, .1))
    # white cheek tufts beside the whisker pad, fat and short
    for i, (root, tip, w) in enumerate((((84, 92, 238), (100, 104, 308), 36), ((100, 108, 234), (126, 132, 314), 36),
                                        ((112, 124, 230), (142, 160, 300), 30))):
        spike(f'cheek tuft {i}', root, tip, w, 20, 'ivory' if i % 2 == 0 else 'cream', belly=.4)
    # black bib under the chin and the lower mane
    fan('mane bib', [140, 158, 176], (60, 60), (100, 150), 120, 168, 46, 'black', 22)


def build() -> None:
    kit.COLOURS.update(HEAD_COLOURS)
    skull = build_skull()
    build_muzzle()
    build_mouth()
    build_eyes(skull)
    build_fangs()
    build_crown()
    build_mane()


if __name__ == '__main__':
    build()
