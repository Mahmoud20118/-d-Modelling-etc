"""Layered fur: hidden root core, hero crest shards, filler rows, cheek ruff, beard and chest locks."""
import math

from kit import block, flow

G = '02 mane'
FULL = 1.32          # lock width/thickness multiplier: the sheet's fur is chunky, not needle-thin

# (x, u, v) root, (x, u, v) tip, width, thickness, colour
CENTRE = [
    ((0, 215, 205), (0, 300, 46), 66, 46, 'orange_light'),
    ((0, 300, 190), (0, 520, 62), 84, 56, 'orange'),
    ((0, 390, 205), (0, 650, 112), 92, 60, 'black'),
    ((0, 470, 235), (0, 765, 168), 90, 60, 'orange_dark'),
    ((0, 540, 290), (0, 868, 258), 80, 54, 'black'),
]
PAIRS = [
    # crest
    ((26, 200, 212), (40, 235, 108), 42, 30, 'orange'),
    ((36, 240, 205), (52, 428, 44), 62, 46, 'black'),
    ((66, 215, 215), (112, 355, 70), 70, 48, 'black'),
    ((52, 300, 200), (76, 560, 74), 70, 46, 'orange_light'),
    ((86, 268, 215), (142, 478, 92), 70, 44, 'orange'),
    ((40, 400, 220), (62, 700, 148), 76, 48, 'orange'),
    ((60, 480, 260), (74, 810, 232), 68, 44, 'black'),
    # upper sides
    ((108, 305, 222), (196, 548, 130), 78, 46, 'black'),
    ((118, 335, 262), (236, 620, 192), 90, 50, 'orange'),
    ((124, 318, 290), (270, 505, 224), 76, 42, 'orange_light'),
    ((140, 420, 295), (222, 762, 250), 82, 44, 'black'),
    ((146, 490, 335), (196, 815, 326), 70, 40, 'orange'),
    # middle
    ((126, 300, 322), (262, 468, 312), 70, 38, 'black'),
    ((146, 360, 352), (252, 662, 330), 90, 46, 'orange'),
    ((156, 450, 392), (222, 722, 402), 74, 40, 'black'),
    ((152, 520, 405), (198, 700, 470), 62, 34, 'orange_dark'),
    # lower
    ((118, 288, 378), (228, 438, 418), 66, 36, 'orange_light'),
    ((136, 340, 412), (214, 560, 478), 80, 40, 'orange'),
    ((124, 300, 450), (192, 488, 548), 70, 38, 'black'),
    ((104, 258, 302), (214, 352, 268), 44, 30, 'orange'),
    # lower back sweep that closes the gap above the saddle
    ((132, 440, 380), (178, 690, 408), 76, 40, 'black'),
    ((100, 520, 330), (130, 780, 345), 70, 40, 'orange'),
]
BEARD = [
    ((90, 225, 398), (112, 214, 532), 36, 26, 'fur_pale'),
    ((112, 248, 402), (140, 248, 562), 46, 30, 'fur_grey'),
    ((80, 262, 440), (100, 262, 600), 42, 28, 'fur_pale'),
    ((130, 285, 418), (164, 280, 580), 46, 30, 'fur_grey'),
    ((38, 288, 475), (48, 268, 662), 50, 34, 'black'),
    ((92, 310, 465), (108, 292, 690), 56, 36, 'charcoal'),
    ((142, 325, 432), (176, 318, 650), 60, 36, 'black'),
    ((160, 365, 415), (206, 372, 604), 62, 36, 'charcoal'),
    ((112, 355, 520), (132, 346, 732), 54, 34, 'black'),
    ((150, 372, 360), (222, 405, 505), 56, 32, 'orange'),
    ((142, 400, 470), (180, 440, 640), 60, 34, 'black'),
    ((74, 345, 560), (78, 328, 745), 46, 30, 'charcoal'),
]


def core():
    block('mane root core', [(70, 250, 200), (112, 330, 200), (130, 430, 215), (120, 560, 285), (90, 660, 360),
                             (138, 330, 330), (160, 430, 400), (140, 560, 440), (110, 300, 450),
                             (130, 380, 560), (80, 300, 600), (90, 560, 520)], 'black', G)
    block('neck bridge', [(70, 215, 410), (95, 330, 430), (105, 300, 580), (65, 250, 590), (50, 330, 660),
                          (90, 440, 600)], 'black', G)


def heroes():
    """the big locks that make the silhouette: they hang, then every end hooks back up"""
    for i, (base, tip, w, t, colour) in enumerate(CENTRE):
        flow('crest centre %d' % i, base, tip, w * FULL * .95, t * FULL * .95, colour, G, normal=(0, 0, 1),
             droop=.24, flick=.2, rings=4)
    for i, (base, tip, w, t, colour) in enumerate(PAIRS):
        # higher locks stand up a little before they fall; lower ones hang sooner
        high = base[2] < 270
        flow('mane lock %02d' % i, base, tip, w * FULL * 1.04, t * FULL, colour, G, both=True,
             droop=.24 if high else .34, lift=.06 if high else .03, flick=.2 if high else .24,
             rings=4)
    for i, (base, tip, w, t, colour) in enumerate(BEARD):
        flow('beard lock %02d' % i, base, (tip[0] * 1.08, tip[1] + 34, tip[2]), w * 1.06, t, colour, G,
             normal=(.35, -1, 0), both=True, droop=.12, lift=.05, flick=.13)
    flow('chin tuft', (0, 240, 520), (0, 232, 640), 46, 30, 'fur_grey', G, normal=(0, -1, 0), lift=.06, flick=.1)
    flow('chest tuft', (0, 290, 545), (0, 272, 752), 64, 38, 'black', G, normal=(0, -1, 0), lift=.05, flick=.1)


def filler():
    """short staggered locks that close the gaps between hero locks over the root core"""
    colours = ('black', 'orange_dark', 'charcoal', 'orange', 'black')
    sections = ((300, 112, 200, 460), (370, 138, 205, 560), (445, 148, 220, 560),
                (520, 135, 265, 520), (585, 108, 320, 500))        # u, half width, top, bottom
    for row, (u, rx, top, bottom) in enumerate(sections):
        mid, half = (top + bottom) / 2, (bottom - top) / 2
        for k, deg in enumerate((22, 54, 92, 128)):
            a = math.radians(deg + (18 if row % 2 else 0))
            base = (rx * math.sin(a) * .93, u + 8 * (k % 2), mid - half * math.cos(a) * .93)
            length = 160 + 24 * ((row + k) % 3)
            tip = (base[0] * 1.16 + 16, base[1] + length, base[2] + 50 - 30 * math.cos(a))
            flow('filler %d-%d' % (row, k), base, tip, 82 * FULL, 40 * FULL, colours[(row + 2 * k) % len(colours)],
                 G, both=True, droop=.28, flick=.22)


def undercoat():
    """a few short locks between the hero locks so the mane reads dense and layered"""
    tufts = (((96, 262, 215), (150, 392, 150), 'black'), ((128, 330, 262), (205, 445, 245), 'black'),
             ((150, 445, 330), (232, 585, 300), 'orange_light'), ((150, 470, 442), (215, 620, 455), 'orange'),
             ((118, 560, 300), (160, 735, 290), 'orange'), ((86, 625, 330), (110, 800, 385), 'black'),
             ((110, 372, 235), (190, 522, 200), 'orange_dark'), ((140, 390, 400), (230, 515, 405), 'black'),
             ((40, 600, 300), (52, 790, 300), 'orange_dark'))
    for i, (base, tip, colour) in enumerate(tufts):
        flow('undercoat %02d' % i, base, tip, 58, 32, colour, G, both=True, droop=.32, flick=.22)


def build():
    undercoat()
    core()
    heroes()
    filler()
