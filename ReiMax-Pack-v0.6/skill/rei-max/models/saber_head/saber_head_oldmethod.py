"""Saber-tooth lion HEAD built from the OLD-METHOD numbers (Rei Max session, 2026-12-04).

Callers: python -I -B tools/forma_kit.py models/saber_head/saber_head_oldmethod.py --out models/saber_head/oldmethod/round_N
Frame: same as saber_head.py. (dx, s, r) = sideways from the face centre (front col 444), side-view column, sheet row.

WHERE EVERY NUMBER CAME FROM (oldmethod/numbers.json = pieces.json converted to sheet pixels)
  F = front part-trace piece (dx range, rows)     S = side part-trace piece (s range, rows)
  D = depth.py feature depth, ruler nose 0 -> mane 1, s = 31 + 135 * depth      H = by hand / by eye
  part                  sideways+rows        front-to-back s             note
  eyes (cyan)           F colour mask dx 23..49, rows 178..196   S eye s 76..87 / D .28 -> 69   cyan found by HSV, tracing lost it
  brow plates           F brow_L rows 162..171   S brow s 58..85, rows 166..186 / D .20
  gem + frame           F gem_frame dx +-14 rows 97..177, cyan dx +-11 rows 136..163   S gem s 47..66 rows 123..165
  crown band            F crown_band dx 19..62 rows 118..153   S crown_band s 70..141 rows 116..153
  crown horns           S crown_horn_front s 62..84 rows 105..140; crown_horn_tall s 132..155 rows 66..113   H dx +-56
  forehead / nose bridge F forehead dx +-50 rows 162..207, nose_bridge dx +-39 rows 186..238   S muzzle_top s 38..102
  nose                  F dx +-10 rows 234..245   S muzzle_white s 31..55 rows 221..250
  whisker pads          F muzzle_white dx 3..47 rows 217..250
  fangs                 F fang dx 25..41 rows 254..316   S fang s 53..74 rows 252..316
  lower jaw             S lower_jaw s 73..116 rows 231..284   F chin rows 317..354 (lengthened by owner rule)   H rows
  mouth                 F mouth dx +-29 rows 255..335   H s and depth
  fur blades            F piece bbox dx/rows (mane_black_top, mane_black_wide, ruff_orange_up/mid/low, cheek_tuft,
                        collar_gold, mane_low)   S ruff / mane_dark / chin_tufts s ranges   blade direction by eye (H)
  skull + mane core     H (fitted to the traced widths), the tool gives outlines, not a solid
"""
import math

try:
    import bpy  # noqa: F401
    import kit
except ImportError:
    import forma_kit as kit

G = '04 head'
MANE = '06 mane'
GROUP = [G]
SCALE = 2
MID_S, TOP_ROW = 140, 330
NOTCH_TONES = {'O': ('orange_light', 'orange', 'orange_dark'), 'D': ('orange', 'orange_dark', 'orange_deep'),
               'K': ('charcoal', 'black', 'void'), 'C': ('ivory', 'cream', 'stone')}
HEAD_COLOURS = {
    'orange': 'f27a20', 'orange_light': 'fb9a3c', 'orange_dark': 'c85a16', 'orange_deep': '9a4012',
    'black': '2a252b', 'charcoal': '3c353d', 'cream': 'f4ead2', 'ivory': 'fffaf0', 'stone': 'd9d1c2',
    'gold': 'd5a638', 'gold_dark': '9a7020', 'red': 'a5263a', 'red_dark': '5a1220', 'cyan': '28dccb',
    'gem_light': '9ff7ec', 'nose': '3a1e26', 'void': '140d10',
}


def at(dx: float, s: float, r: float) -> tuple:
    return dx * SCALE, 700 + (s - MID_S) * SCALE, 995 - (TOP_ROW - r) * SCALE


def mass(name: str, points: list, colour: str, group: str = None) -> object:
    full = list(points) + [(-x, s, r) for x, s, r in points if x]
    return kit.hull(name, [at(*p) for p in full], colour, group or GROUP[0])[0]


def pair(name: str, points: list, colour: str) -> None:
    kit.hull(name, [at(*p) for p in points], colour, GROUP[0], both=True)


def ring(s: float, top: float, bot: float, half: float, tw: float = .5, bw: float = .5, shoulder: float = .88) -> list:
    mid = (top + bot) / 2
    pts = [(-half * tw, s, top), (half * tw, s, top), (half * shoulder, s, top + (mid - top) * .5),
           (half, s, mid), (half * shoulder, s, mid + (bot - mid) * .5), (half * bw, s, bot),
           (-half * bw, s, bot), (-half * shoulder, s, mid + (bot - mid) * .5), (-half, s, mid),
           (-half * shoulder, s, top + (mid - top) * .5)]
    return [at(*p) for p in pts]


def loft(name: str, stations: list, colour: str, **shape) -> object:
    return kit.skin(name, [ring(*st, **shape) for st in stations], lambda band, side: colour, GROUP[0], split=False)[0]


def spike(name: str, root: tuple, tip: tuple, width: float, thick: float, colour: str, belly: float = .32,
          normal: tuple = (0, -1, .15)) -> None:
    both = bool(root[0] or tip[0])
    kit.shard(name, at(*root), at(*tip), width * SCALE, thick * SCALE, colour, GROUP[0], normal=normal, both=both,
              belly=belly)


def blade(name: str, root: tuple, tip: tuple, width: float, tone: str, normal: tuple = (0, -1, .2),
          teeth: int = 1, lift: float = .08, droop: float = 0.0) -> None:
    both = bool(root[0] or tip[0])
    if hasattr(kit, 'leaf3'):
        kit.leaf3(name, at(*root), at(*tip), width * SCALE, NOTCH_TONES[tone], GROUP[0], normal=normal, both=both,
                  teeth=teeth, lift=lift, droop=droop)
    else:
        kit.leaf(name, at(*root), at(*tip), width * SCALE, NOTCH_TONES[tone][1], GROUP[0], normal=normal, both=both)


# ------------------------------------------------------------------ 1. mane core (behind the skull) and skull
def build_cores() -> object:
    GROUP[0] = MANE
    kit.hull('mane core', [at(*p) for p in (
        (-78, 122, 150), (78, 122, 150), (84, 150, 200), (70, 176, 262), (-70, 176, 262), (-84, 150, 200),
        (0, 140, 128), (0, 196, 150), (0, 204, 250), (-60, 196, 200), (60, 196, 200))], 'black', MANE)
    GROUP[0] = G
    return loft('skull', [(44, 212, 240, 24), (56, 190, 246, 44), (70, 166, 250, 62), (96, 156, 252, 72),
                          (128, 150, 250, 74), (160, 152, 240, 64)], 'orange', tw=.4, bw=.5, shoulder=.9)


# ------------------------------------------------------------------ 2. eyes deep, brow above
EYE_BOX = ((20, 56, 174), (53, 56, 174), (53, 98, 174), (20, 98, 174),
           (20, 56, 201), (53, 56, 201), (53, 98, 201), (20, 98, 201))


def build_eyes(skull: object) -> None:
    mask_pts = ((16, 60, 172), (54, 60, 172), (54, 84, 172), (16, 84, 172),
                (16, 60, 202), (54, 60, 202), (54, 84, 202), (16, 84, 202))
    for sx in (1, -1):
        pocket = [at(sx * x, s, r) for x, s, r in EYE_BOX]
        kit.cut(skull, pocket)
        mask = kit.hull('mask band' + (' R' if sx > 0 else ' L'), [at(sx * x, s, r) for x, s, r in mask_pts],
                        'black', G)
        kit.cut(mask[0], pocket)
    pair('eye', [(21, 74, 178), (51, 74, 176), (51, 88, 197), (21, 88, 199), (21, 70, 187), (51, 68, 186)], 'cyan')
    pair('eye shine', [(26, 74, 182), (46, 72, 181), (44, 74, 186), (28, 76, 187)], 'gem_light')
    pair('brow plate', [(16, 48, 154), (66, 52, 152), (68, 88, 162), (44, 86, 170), (18, 50, 168)], 'orange_light')
    pair('brow ridge', [(18, 50, 168), (60, 56, 166), (62, 84, 172), (22, 58, 172)], 'charcoal')
    mass('forehead', [(0, 52, 166), (34, 60, 160), (50, 90, 168), (46, 100, 200), (0, 60, 206), (0, 84, 150),
                      (24, 76, 158)], 'orange_light')


# ------------------------------------------------------------------ 3. muzzle, nose, pads, mouth, jaw, teeth, fangs
def build_face_front() -> None:
    mass('nose bridge', [(8, 30, 238), (22, 44, 214), (38, 62, 190), (30, 78, 188), (0, 76, 186), (0, 26, 240),
                         (18, 40, 230)], 'orange_light')
    mass('nose', [(0, 24, 232), (10, 26, 232), (10, 36, 244), (3, 32, 248), (0, 24, 248), (0, 38, 236),
                  (7, 40, 240)], 'nose')
    pair('whisker pad', [(3, 28, 218), (46, 44, 222), (47, 70, 238), (30, 76, 252), (4, 34, 252), (14, 56, 252),
                         (24, 40, 230)], 'ivory')
    pair('upper lip', [(4, 30, 250), (40, 44, 252), (46, 100, 254), (36, 104, 262), (4, 34, 262)], 'stone')
    for i, (root, tip) in enumerate((((44, 50, 232), (50, 52, 252)), ((38, 60, 240), (44, 62, 262)))):
        spike(f'pad fur {i}', root, tip, 12, 9, 'ivory' if i % 2 == 0 else 'cream', belly=.4)


def build_mouth() -> None:
    mass('mouth', [(0, 40, 256), (26, 46, 258), (28, 96, 266), (26, 100, 300), (18, 52, 306), (0, 46, 306),
                   (0, 100, 270)], 'red')
    mass('mouth roof', [(0, 46, 256), (24, 52, 258), (26, 100, 260), (0, 100, 258), (0, 50, 268),
                        (16, 56, 270)], 'red_dark')
    loft('jaw', [(34, 300, 330, 14), (60, 296, 342, 26), (96, 292, 344, 30), (130, 288, 332, 28)], 'cream',
         tw=.5, bw=.4, shoulder=.8)
    pair('lip wall', [(30, 62, 252), (60, 80, 252), (64, 132, 262), (56, 134, 300), (32, 70, 298)], 'orange_dark')
    pair('jaw wall', [(24, 60, 300), (50, 80, 300), (56, 132, 300), (50, 130, 334), (26, 66, 332)], 'cream')
    mass('chin', [(0, 34, 300), (14, 38, 298), (16, 50, 322), (8, 56, 328), (0, 56, 330), (0, 34, 318)], 'ivory')
    for i, dx in enumerate((6, 14, 22)):
        spike(f'lower tooth {i}', (dx, 52 + i * 6, 300), (dx, 50 + i * 6, 282), 8, 6, 'ivory', belly=.3,
              normal=(0, -1, 0))
        spike(f'upper tooth {i}', (dx, 56 + i * 6, 262), (dx, 54 + i * 6, 276), 7, 5, 'ivory', belly=.3,
              normal=(0, -1, 0))


def build_fangs() -> None:
    """F fang dx 25..41 rows 254..316; S fang s 53..74: root high and back, tip low and forward"""
    for sgn in (1, -1):
        x = 33 * sgn
        spike('sabre fang root' + ('' if sgn > 0 else ' L'), (x, 72, 242), (x, 64, 290), 24, 18, 'ivory', belly=.45,
              normal=(0, -1, 0))
        spike('sabre fang top' + ('' if sgn > 0 else ' L'), (x, 64, 276), (x, 54, 312), 19, 14, 'ivory', belly=.3,
              normal=(0, -1, 0))
        spike('sabre fang tip' + ('' if sgn > 0 else ' L'), (x, 55, 306), (x, 48, 336), 11, 8, 'ivory', belly=.2,
              normal=(0, -1, 0))


# ------------------------------------------------------------------ 4. crown
def build_crown() -> None:
    kit.rail('crown band', [at(*p) for p in (
        (-64, 128, 120), (-56, 108, 128), (-40, 90, 138), (-19, 76, 148), (0, 70, 152), (19, 76, 148),
        (40, 90, 138), (56, 108, 128), (64, 128, 120))], 7 * SCALE, 6 * SCALE, 'gold', G)
    kit.rail('crown back band', [at(*p) for p in (
        (64, 128, 120), (70, 150, 124), (62, 176, 130))], 4 * SCALE, 4 * SCALE, 'gold_dark', G, both=True)
    kit.hull('crown gem', [at(*p) for p in (
        (0, 46, 126), (14, 54, 146), (0, 62, 168), (-14, 54, 146), (0, 40, 146), (0, 66, 146))], 'cyan', G)
    kit.hull('crown gem frame', [at(*p) for p in (
        (0, 52, 104), (19, 58, 140), (0, 64, 178), (-19, 58, 140), (0, 46, 140), (0, 72, 140))], 'gold', G)
    for i, (root, tip, w) in enumerate((((52, 70, 140), (54, 92, 112), 12), ((58, 128, 120), (60, 160, 84), 14))):
        spike(f'crown horn {i}', root, tip, w, w * .8, 'gold', belly=.3, normal=(0, -1, .1))


# ------------------------------------------------------------------ 5. mane layers back to front
BLACK_FAR = (  # F mane_black_top (rows 35..105, dx to 87), S mane_dark s 160..268
    ((26, 150, 124), (70, 188, 36), 40), ((42, 150, 128), (86, 204, 62), 42), ((54, 150, 132), (98, 214, 98), 40),
    ((22, 150, 118), (24, 200, 22), 30))
BLACK_WIDE = (  # F mane_black_wide rows 127..194, dx 61..154
    ((62, 140, 186), (152, 184, 136), 52), ((64, 142, 176), (142, 192, 168), 50), ((58, 140, 150), (118, 176, 104), 44))
ORANGE_MID = (  # F ruff_orange_mid dx 76..163 rows 178..230
    ((78, 124, 206), (162, 214, 188), 56, 'O'), ((80, 126, 216), (152, 206, 226), 50, 'D'),
    ((80, 124, 196), (132, 190, 170), 40, 'O'))
ORANGE_UP = (  # F ruff_orange_up dx 57..104 rows 92..151
    ((58, 120, 150), (100, 196, 92), 46, 'O'), ((70, 122, 152), (106, 204, 124), 42, 'D'),
    ((50, 118, 146), (78, 176, 84), 34, 'O'))
ORANGE_LOW = (  # F ruff_orange_low dx 80..138 rows 230..283
    ((82, 130, 242), (136, 166, 282), 38, 'D'), ((86, 134, 236), (130, 160, 254), 32, 'O'))
CHEEK_TUFT = (  # F cheek_tuft dx 64..110 rows 185..251, white
    ((68, 100, 204), (108, 130, 188), 30, 'C'), ((66, 100, 226), (102, 126, 250), 32, 'C'),
    ((62, 102, 242), (88, 122, 264), 26, 'C'))
BLACK_LOW = (  # F mane_low dx 52..120 rows 260..354, S chin_tufts s 120..160 rows 261..320
    ((58, 130, 250), (104, 156, 352), 46), ((44, 130, 256), (60, 152, 354), 44), ((82, 132, 250), (122, 160, 340), 42),
    ((20, 130, 262), (24, 150, 354), 40))
CREST = (  # F crest_orange dx +-21 rows 38..112; crest_blade dx 20..34 rows 93..125
    ((0, 100, 120), (0, 150, 38), 42, 'O'), ((0, 118, 112), (0, 176, 62), 38, 'D'),
    ((22, 96, 126), (32, 120, 92), 18, 'O'), ((34, 100, 128), (60, 150, 100), 24, 'D'))
COLLAR = (  # F collar_gold dx 117..174 rows 267..346
    ((120, 150, 304), (170, 182, 268), 24), ((126, 152, 330), (174, 186, 322), 22), ((122, 150, 346), (150, 176, 352), 18))


BACK_RING = tuple(  # H: rooted ring behind the head so the core is never bare (S mane_dark s 166..268)
    ((60 * math.sin(math.radians(a)), 196, 200 - 60 * math.cos(math.radians(a))),
     (118 * math.sin(math.radians(a)), 236, 200 - 118 * math.cos(math.radians(a))), 46)
    for a in (0, 25, 50, 75, 100, 125, 150, 175))


def build_collar_band() -> None:
    for sx in (1, -1):
        kit.rail('collar band' + (' R' if sx > 0 else ' L'), [at(sx * x, s, r) for x, s, r in (
            (164, 150, 280), (140, 148, 306), (106, 146, 332), (74, 144, 348))], 6 * SCALE, 5 * SCALE, 'gold', G)
    pair('cheek plane', [(50, 92, 184), (78, 112, 196), (80, 140, 236), (58, 130, 262), (46, 96, 250),
                         (64, 110, 232)], 'orange_dark')


def build_mane() -> None:
    GROUP[0] = MANE
    for i, (root, tip, w) in enumerate(BACK_RING):
        blade(f'mane back ring {i}', root, tip, w, 'K', normal=(0, 1, .2))
    for i, (root, tip, w) in enumerate(BLACK_FAR):
        blade(f'mane black far {i}', root, tip, w, 'K', normal=(0, -1, .2))
    for i, (root, tip, w) in enumerate(BLACK_WIDE):
        blade(f'mane black wide {i}', root, tip, w, 'K')
    for i, (root, tip, w) in enumerate(BLACK_LOW):
        blade(f'mane black low {i}', root, tip, w, 'K')
    for i, (root, tip, w, t) in enumerate(ORANGE_MID):
        blade(f'ruff mid {i}', root, tip, w, t)
    for i, (root, tip, w, t) in enumerate(ORANGE_UP):
        blade(f'ruff up {i}', root, tip, w, t)
    for i, (root, tip, w, t) in enumerate(ORANGE_LOW):
        blade(f'ruff low {i}', root, tip, w, t)
    for i, (root, tip, w, t) in enumerate(CREST):
        blade(f'crest {i}', root, tip, w, t, normal=(0, -1, .1))
    GROUP[0] = G
    for i, (root, tip, w, t) in enumerate(CHEEK_TUFT):
        blade(f'cheek tuft {i}', root, tip, w, t)
    for i, (root, tip, w) in enumerate(COLLAR):
        spike(f'collar spike {i}', root, tip, w, w * .7, 'gold', belly=.3)


def build() -> None:
    kit.COLOURS.update(HEAD_COLOURS)
    skull = build_cores()
    build_eyes(skull)
    build_face_front()
    build_mouth()
    build_fangs()
    build_crown()
    build_collar_band()
    build_mane()


if __name__ == '__main__':
    build()
