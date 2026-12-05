"""The head, built part by part: every mass is its own faceted solid with its own tone.

The shapes are the first Jungle Spirit head, which the owner picked as well made. Its points stay in that
model's own units (x = sideways, u = side column, v = row) and `head()` carries them onto this sheet.
The chin beard is left out: the owner asked for it to go.
"""
import kit
from spirit_common import SCALE, at, hull, leaf, rail

G = '04 head'
OLD_NOSE, OLD_EYE_ROW = 189.2, 68          # old side column of the nose tip, old row of the eyes
NEW_NOSE, NEW_EYE_ROW = 420, 211           # the same two landmarks on this sheet
ALONG, ACROSS = 1.85, 2.0                  # sheet pixels per old pixel: side view, front view
EYE_OUT, EYE_FORWARD = .7, .6            # keeps both eyes clear of the nose from every view
EAR_SEAT = 1.2                             # pushes the inner ear back until it touches the ear
FACE = (0, 512, 215)                       # leaves on the head turn their faces away from here
HEAD_COLOURS = {
    'face': '74452c', 'face_light': '9a6341', 'muzzle': 'bd8a62', 'paw': 'cd9b74', 'wood_light': 'a0613a',
    'wood_deep': '382219', 'wood_tan': 'c4874f', 'void': '150f10', 'gold': 'd8bd2e', 'fang': 'e8d6b8',
}


def head(x: float, u: float, v: float) -> tuple:
    """old head point -> (dx, s, r) on this sheet"""
    return x * ACROSS, NEW_NOSE + (u - OLD_NOSE) * ALONG, NEW_EYE_ROW + (v - OLD_EYE_ROW) * ALONG


def moved(points: list) -> list:
    return [head(*p) for p in points]


def mass(name: str, points: list, colour: str) -> object:
    """a solid centred on the face: give the right half, the left is mirrored in"""
    full = list(points) + [(-x, u, v) for x, u, v in points if x]
    return hull(name, moved(full), colour, G)[0]


def pair(name: str, points: list, colour: str) -> None:
    hull(name, moved(points), colour, G, both=True)


def spike(name: str, base: tuple, tip: tuple, width: float, thick: float, colour: str, belly: float = .32,
          normal: tuple = (0, -1, 0)) -> None:
    kit.shard(name, kit_point(base), kit_point(tip), width * ALONG * SCALE, thick * ALONG * SCALE, colour, G,
              normal=normal, both=True, belly=belly)


def kit_point(old: tuple) -> tuple:
    return at(*head(*old))


def build_skull() -> None:
    core = mass('skull', [(10, 205, 63), (14, 215, 60), (15, 226, 64), (12, 235, 70), (16, 214, 74),
                          (15, 228, 82), (11, 232, 87), (9, 209, 84), (8, 204, 68), (13, 207, 70)], 'face')
    for sx in (1, -1):                                       # eye sockets are real pockets
        kit_cut(core, [(sx * x, u, v) for x, u, v in (
            (3.5, 198, 70), (14, 202, 65.5), (14.5, 204, 71), (5, 200, 75),
            (3.5, 211, 70), (14, 215, 65.5), (14.5, 216, 71), (5, 212, 75))])
    mass('nose bridge', [(2.8, 197, 72.5), (3.4, 207, 64), (5, 213, 63.5), (4.2, 199, 78), (5, 211, 76),
                         (2.6, 195.5, 74)], 'face_light')
    mass('forehead plate', [(5, 207, 64.5), (10, 210, 58.5), (11, 224, 57), (7, 227, 62), (3, 204, 59.5),
                            (9, 218, 66)], 'face_light')
    pair('angry brow', [(1.5, 205, 68), (3, 201.5, 69.5), (14.5, 205, 61), (17, 212, 62), (15, 220, 66),
                        (3, 213, 67), (13, 208, 66.5), (5, 204.5, 71)], 'wood_light')
    pair('brow shadow', [(3, 202.5, 69.8), (13.5, 205, 64), (14.5, 210, 66), (4.5, 207, 72)], 'wood_deep')
    pair('eye', [(x + EYE_OUT, u - EYE_FORWARD, v) for x, u, v in [(4.6, 204.2, 72), (12.6, 206.4, 66.8), (13, 208, 69.8), (6.2, 205.4, 74), (6, 210, 71),
                 (12, 212, 68)]], 'glow')
    pair('cheek block', [(9, 206, 74), (16, 213, 72), (17.5, 224, 76), (15, 231, 83), (10, 218, 86),
                         (8, 208, 81), (15, 214, 82)], 'face')
    pair('cheek ridge', [(11, 206, 75), (17, 212, 73.5), (18.5, 222, 78), (15, 214, 78.5)], 'wood_light')


def kit_cut(solid: object, old_points: list) -> None:
    kit.cut(solid, [kit_point(p) for p in old_points], 'void')


def build_muzzle() -> None:
    mass('muzzle block', [(5.5, 192.5, 75), (8, 196, 73.5), (10.5, 211, 74), (11.5, 214, 83), (8.5, 196, 84),
                          (6.2, 192, 82.5), (7, 205, 72)], 'face_light')
    pair('muzzle pad', [(.4, 190.8, 79), (5, 190.5, 78.5), (8.6, 193.5, 80), (8.4, 195, 85), (5, 191.5, 86),
                        (.6, 191.2, 85.2), (2, 200, 79.5), (8, 201, 80.5), (7.4, 201, 85), (1.5, 201, 85.6)],
         'muzzle')
    mass('nose', [(5, 189.6, 74.5), (3.6, 192, 72.8), (3.8, 194.5, 78.2), (1.4, 189.2, 79.6), (5.2, 193, 74.2),
                  (2, 196, 75)], 'wood_deep')
    mass('mouth line', [(5.5, 196, 83.2), (8, 214, 82.8), (5.2, 196, 86), (7.4, 214, 85.6), (3, 193.5, 85)],
         'void')
    mass('lower jaw', [(5.2, 193.6, 85.8), (6, 197, 85.4), (9.4, 222, 83), (8.6, 230, 85), (7.4, 224, 90.5),
                       (5.6, 200, 92), (4.4, 194.4, 90.6)], 'face')
    mass('chin plate', [(3.4, 193, 87), (3.8, 197, 92.6), (3, 194, 91.6), (4, 204, 92.4)], 'muzzle')
    spike('fang', (7.7, 196.4, 82.6), (8.4, 195.4, 93), 3.4, 3, 'fang', belly=.3)
    spike('small tooth', (8.2, 204, 83.4), (8.9, 204, 88.4), 2.6, 2.2, 'fang')


def build_ears() -> None:
    pair('ear', [(13, 219, 65.5), (14, 229, 62.5), (33, 237, 59.5), (21, 232, 72), (13.5, 224, 74),
                 (19, 222, 62.5)], 'muzzle')
    pair('ear inner', [(x, u + EAR_SEAT, v) for x, u, v in
                       ((16, 219.8, 66), (29, 232, 60.8), (19, 222.5, 71), (22, 227, 65))], 'paw')
    spike('brow horn', (12, 216, 62), (21, 224, 52), 5, 4, 'wood_tan', normal=None)


def build_crest() -> None:
    """gold diamond on the forehead with a green gem seated inside, then the crown and cheek leaves"""
    rail('crest frame', moved([(0, 207.5, 52.5), (5.6, 203, 60.5), (0, 199.5, 69), (-5.6, 203, 60.5)]),
         1.35 * ALONG, 1.6 * ALONG, 'gold', G, closed=True)
    mass('crest backing', [(0, 208, 53.5), (5, 204, 60.5), (0, 200.5, 68), (4, 213, 61), (0, 213, 55),
                           (0, 210, 66)], 'vine_dark')
    hull('crest gem', moved([(0, 205.4, 55.5), (3.2, 202.6, 60.5), (0, 200.8, 65), (-3.2, 202.6, 60.5),
                             (0, 200.3, 59), (0, 207, 62)]), 'glow', G)
    for i, (root, tip, width, tone) in enumerate((
            ((0, 214, 61), (0, 214, 36), 8.5, 'L'), ((4.5, 217, 61), (8, 221, 42), 7, 'L'),
            ((8, 222, 62), (14, 233, 49), 6.5, 'M'), ((0, 221, 60), (0, 237, 44), 9, 'M'),
            ((0, 226, 66), (0, 250, 55), 10, 'D'))):
        leaf(f'crest leaf {i}', head(*root), head(*tip), width * ACROSS, tone, G, FACE, both=bool(root[0]))
    for i, (root, tip, width, tone) in enumerate((
            ((13, 213, 74), (21, 211, 92), 7.5, 'L'), ((14, 220, 74), (28, 227, 87), 8, 'M'))):
        leaf(f'cheek leaf {i}', head(*root), head(*tip), width * ACROSS, tone, G, FACE)


def build() -> None:
    kit.COLOURS.update(HEAD_COLOURS)
    build_skull()
    build_muzzle()
    build_ears()
    build_crest()
