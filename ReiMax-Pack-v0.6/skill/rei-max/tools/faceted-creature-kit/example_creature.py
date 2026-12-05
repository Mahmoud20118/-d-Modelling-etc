"""Copy these recipes. A plain four-legged creature built the way the build guide asks; it passes every gate.

Points are (x, u, v): x from the centre line, u along the side view (nose = small u), v image row
(ground = 995, smaller is higher). 100 pixels = 1 unit. The creature faces -Y.
The proportions here are only an example: take yours from the new reference.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit  # noqa: E402

BODY, HEAD, FUR, GEAR = '01 body', '02 head', '03 fur', '04 armour'


def box(x0, x1, u0, u1, v0, v1):
    return [(x, u, v) for x in (x0, x1) for u in (u0, u1) for v in (v0, v1)]


def torso():
    """rings along the length: (u, top row, bottom row, half width, corner cut).
    Deep chest, a dip behind the shoulders, a hip hump, a belly that rises toward the back."""
    rows = [(575, 790, 850, 25, 12), (610, 750, 885, 48, 24), (655, 765, 888, 52, 26), (705, 782, 868, 40, 20),
            (755, 785, 855, 36, 18), (810, 768, 862, 48, 24), (850, 780, 850, 38, 19), (875, 800, 835, 18, 9)]
    rings = [kit.oct_u(u, top, bottom, half, cut) for u, top, bottom, half, cut in rows]
    return kit.skin('torso', rings, lambda band, side: 'orange', BODY)[0]


def neck():
    """grows out of the chest and rises to the back of the head"""
    rows = [(545, 735, 800, 24), (585, 745, 830, 34), (630, 765, 860, 40)]
    rings = [kit.oct_u(u, top, bottom, half, half * .5) for u, top, bottom, half in rows]
    return kit.skin('neck', rings, lambda band, side: 'black', BODY)[0]


def leg(name, table):
    """one surface from hip to paw: a faceted CYLINDER (cham .55 = near-equal sides), thick segments at
    different angles, bends spread over two rings, and the ankle flowing straight into the paw.
    Rows: (v, front u, back u, centre x, half width)."""
    made = []
    for sign, tag in ((1, ' R'), (-1, ' L')):
        rings = [[(sign * x, u, row) for x, u, row in
                  kit.oct_v(v, cx, (front + back) / 2, half, (back - front) / 2, cham=.55)]
                 for v, front, back, cx, half in table]
        made += kit.skin(name + tag, rings, lambda band, side: 'orange', BODY)
    return made


FORE = [(815, 610, 668, 38, 22), (870, 612, 664, 44, 24), (895, 620, 668, 45, 21), (940, 604, 646, 46, 18),
        (962, 598, 644, 46, 19), (975, 578, 646, 46, 24), (995, 578, 646, 46, 24)]
HIND = [(815, 780, 852, 36, 22), (868, 785, 862, 42, 23), (905, 815, 872, 43, 19), (945, 818, 856, 44, 17),
        (962, 806, 856, 44, 18), (975, 790, 858, 44, 23), (995, 790, 858, 44, 23)]


def toes(name, front, centre):
    """three short blocky toes, each its own stepped block, with a claw"""
    for number, offset in enumerate((-15, 0, 15)):
        x = centre + offset
        kit.hull(f'{name} toe {number}', box(x - 6, x + 6, front - 14, front + 10, 978, 995)
                 + box(x - 4, x + 4, front - 6, front + 10, 970, 980), 'cream', BODY, both=True)
        kit.shard(f'{name} claw {number}', (x, front - 10, 983), (x, front - 26, 995), 6, 5, 'charcoal', BODY,
                  both=True)


def wedge(name, rows, colour, group=HEAD):
    """a faceted tapering solid through rings (u, top, bottom, half width, corner cut): never a plain box"""
    rings = [kit.oct_u(u, top, bottom, half, cut) for u, top, bottom, half, cut in rows]
    return kit.skin(name, rings, lambda band, side: colour, group)[0]


def head():
    """an angled skull, a tapering muzzle, a SEPARATE long lower jaw with a mouth gap, then deep-set eyes.

    The eye sticks 8 pixels out of the skull face so the skull cannot swallow it. The slanted brow ends just
    above the eye (low in the middle, high outside) and the cheek starts below it; both reach further forward."""
    wedge('skull', [(492, 716, 774, 34, 14), (515, 697, 784, 45, 20), (550, 692, 786, 42, 18),
                    (588, 708, 772, 24, 10)], 'orange')
    wedge('muzzle', [(446, 754, 773, 12, 5), (462, 748, 778, 20, 8), (496, 739, 782, 27, 12)], 'cream')
    kit.hull('nose', [(sx * x, u, v) for sx in (-1, 1) for x, u, v in
                      ((10, 441, 752), (10, 451, 749), (3, 441, 764), (6, 452, 762))], 'void', HEAD)
    wedge('lower jaw', [(455, 802, 813, 11, 4), (475, 797, 819, 19, 7), (515, 787, 816, 23, 9),
                        (548, 765, 800, 24, 10)], 'cream')
    kit.hull('mouth', box(-13, 13, 478, 540, 772, 800), 'red_dark', HEAD)
    kit.shard('fang', (15, 468, 770), (15, 458, 809), 10, 9, 'ivory', HEAD, both=True)
    kit.hull('eye', [(x, u, v) for u in (484, 493) for x, v in ((12, 727), (31, 721), (31, 731), (16, 736))],
             'cyan', HEAD, both=True)
    kit.hull('brow', [(x, u, v) for x, v in ((5, 724), (6, 712), (40, 703), (42, 716)) for u in (478, 500)]
             + [(22, 472, 712)], 'orange_dark', HEAD, both=True)
    kit.hull('cheek', [(18, 486, 744), (40, 484, 739), (47, 505, 748), (40, 500, 762), (22, 482, 752),
                       (24, 506, 760)], 'orange_light', HEAD, both=True)
    kit.shard('ear', (28, 545, 707), (55, 560, 652), 38, 15, 'orange', HEAD, both=True)


def fur(body):
    """the house pelt: rows of four-triangle leaves over the neck and shoulders, tips falling back.

    Each leaf is rooted on the body's real surface, each row overlaps the next, and three tones are mixed.
    """
    tones = (('black', 'red_dark', 'black'), ('orange_dark', 'black', 'red'), ('gold', 'orange_dark', 'orange_light'),
             ('orange_light', 'red', 'gold'), ('orange_dark', 'gold', 'red'))        # neighbours always differ
    rows = ((552, 778, 56), (576, 790, 64), (602, 802, 72), (632, 812, 76), (664, 818, 70))   # station, row, length
    for row, (u, centre, length) in enumerate(rows):
        for place, turn in enumerate((0, 28, 56, 84, 112, 138)):
            turn = turn + (14 if row % 2 and 0 < turn < 130 else 0)
            found = kit.on_surface(body, u, centre, turn)
            if found is None:
                continue
            (x, at, v), out = found
            root = (x - 4 * out.x, at, v + 4 * out.z)
            tip = (x + 26 * out.x, at + length, v - 26 * out.z + 18)
            kit.leaf(f'mane {row} {place}', root, tip, 54, tones[row][place % 3], FUR,
                     normal=(out.x, 0, out.z), both=turn > 0)
    for number, (u0, v0, u1, v1) in enumerate(((522, 698, 600, 678), (556, 702, 648, 706))):
        kit.leaf(f'crest {number}', (0, u0, v0), (0, u1, v1), 56, tones[2][number * 2], FUR, normal=(0, 0, 1))


def tail_and_gear():
    kit.tube('tail', [((0, 862, 800), 16), ((0, 900, 815), 13), ((0, 915, 860), 10), ((0, 925, 895), 9)],
             'orange', BODY, sides=8)
    kit.shard('tail tuft', (0, 922, 885), (0, 945, 945), 30, 22, 'black', FUR)
    kit.rail('collar', [(0, 590, 856), (30, 596, 848), (46, 606, 815)], 7, 5, 'gold', GEAR, both=True)
    kit.gem('collar gem', 0, 583, 856, 9, 14, 8, 'cyan', GEAR)


def build():
    base = torso()
    body = kit.union('torso', [base, neck()] + leg('fore leg', FORE) + leg('hind leg', HIND))
    toes('fore', 578, 46)
    toes('hind', 790, 44)
    head()
    fur(body)
    tail_and_gear()
    kit.clean_up()               # merge leftover flat faces: do this before the stud texture
    kit.stud_uvs()
