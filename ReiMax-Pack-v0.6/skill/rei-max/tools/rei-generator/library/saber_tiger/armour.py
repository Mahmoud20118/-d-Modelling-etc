"""Layered shoulder lames, hip armour, leg cuffs, chest collar, torn cloth and back spikes."""
from kit import block, gem, hull, oct_v, plate, rail, shard, skin

G = '06 armour'


def spike(name, base, tip, width, colour='gold', normal=(0, -1, 0), both=True):
    shard(name, base, tip, width, width * .8, colour, G, normal=normal, both=both, belly=.26)


def lame(name, outline, thick, inset=True):
    """one angular armour plate: gold shell, raised darker edge and a slate panel set inside it"""
    plate(name + ' shell', outline, (thick, 0, 0), 'gold', G, both=True, bevel=.1)
    rail(name + ' edge', [(x + thick, u, v) for x, u, v in outline], 8, 9, 'gold_dark', G, both=True, closed=True)
    if inset:
        cx, cu, cv = (sum(p[i] for p in outline) / len(outline) for i in range(3))
        inner = [(x + (cx - x) * .34, u + (cu - u) * .34, v + (cv - v) * .34) for x, u, v in outline]
        plate(name + ' panel', [(x + thick * .7, u, v) for x, u, v in inner], (thick * .75, 0, 0), 'slate', G,
              both=True, bevel=.28)


def shoulders():
    plate('shoulder bed', [(210, 395, 500), (219, 440, 420), (204, 560, 372), (214, 668, 425), (226, 690, 505),
                           (242, 600, 600), (238, 470, 590)], (28, 0, 0), 'slate', G, both=True, bevel=.15)
    lame('top lame', [(196, 438, 385), (204, 520, 338), (210, 640, 345), (239, 695, 420), (252, 575, 408),
                      (239, 462, 432)], 26)
    lame('middle lame', [(229, 405, 470), (259, 500, 432), (269, 625, 438), (254, 712, 505), (276, 585, 505),
                         (262, 470, 522)], 24)
    lame('lower lame', [(236, 408, 540), (264, 500, 530), (276, 590, 548), (254, 668, 530), (264, 610, 612),
                        (252, 510, 640), (239, 440, 600)], 22)
    hull('shoulder fang', [(262, 500, 622), (290, 545, 628), (254, 590, 618), (276, 548, 712), (240, 540, 630)],
         'gold', G, both=True)
    hull('shoulder boss', [(282, 505, 475), (310, 555, 442), (306, 610, 480), (304, 555, 515), (332, 556, 478),
                           (264, 560, 478)], 'gold', G, both=True)
    gem('shoulder gem', 330, 556, 478, 8, 17, 11, 'cyan', G, both=True)
    spikes = (((214, 470, 370), (282, 428, 262), 52), ((222, 545, 345), (304, 560, 216), 64),
              ((228, 625, 355), (304, 708, 250), 58), ((250, 680, 420), (342, 778, 380), 50),
              ((286, 600, 440), (384, 642, 386), 38), ((232, 600, 560), (350, 740, 626), 38),
              ((276, 470, 445), (368, 428, 402), 34), ((264, 450, 575), (338, 402, 618), 32))
    for i, (base, tip, w) in enumerate(spikes):
        spike('shoulder spike %d' % i, base, tip, w)


def saddle():
    """slate saddle along the back with a ridge of big spikes"""
    back = [(652, 366), (748, 398), (852, 386)]
    for i, ((u0, v0), (u1, v1)) in enumerate(zip(back, back[1:])):
        block('saddle slate %d' % i, [(92, u0, v0 + 6), (124, u0, v0 + 32), (92, u1, v1 + 6), (124, u1, v1 + 32),
                                      (40, u0, v0 - 16), (40, u1, v1 - 16)], 'slate', G)
        block('saddle band %d' % i, [(96, u0 - 6, v0), (100, u0 + 18, v0 + 2), (44, u0 - 8, v0 - 24),
                                     (44, u0 + 16, v0 - 22), (124, u0 + 4, v0 + 26)], 'gold', G)
    rail('saddle edge', [(124, 648, 400), (120, 750, 434), (130, 852, 420), (140, 962, 432)], 11, 12, 'gold', G,
         both=True)
    ridge = (((0, 665, 376), (0, 770, 286), 62), ((0, 755, 402), (0, 862, 330), 52),
             ((0, 870, 396), (0, 995, 290), 72), ((0, 955, 402), (0, 1098, 328), 64),
             ((0, 1030, 424), (0, 1182, 402), 50))
    for i, (base, tip, w) in enumerate(ridge):
        spike('back spike %d' % i, base, tip, w, normal=(1, 0, 0), both=False)
    for i in (0, 2):
        base, tip, w = ridge[i]
        spike('back side spike %d' % i, (36, base[1] + 6, base[2] + 12), (96, tip[1] - 14, tip[2] + 30), w * .6)


def hips():
    lame('hip lame', [(160, 838, 410), (178, 940, 388), (200, 1036, 436), (208, 975, 496), (196, 868, 482)], 24)
    lame('rump lame', [(126, 985, 398), (150, 1058, 426), (160, 1086, 486), (170, 1030, 480), (158, 990, 448)], 18,
         inset=False)
    hull('hip fang', [(216, 880, 476), (240, 925, 482), (212, 975, 480), (226, 905, 566), (186, 925, 480)],
         'gold', G, both=True)
    side = (((184, 900, 404), (264, 945, 306), 44), ((188, 975, 408), (268, 1052, 326), 46),
            ((176, 1022, 458), (266, 1140, 408), 42))
    for i, (base, tip, w) in enumerate(side):
        spike('hip spike %d' % i, base, tip, w)


def cuffs(name, cx, upper, lower, hx):
    """one stepped band per ankle: gold rim, black middle, gold rim, with studs and three spikes.
    `upper` and `lower` are (u centre, half depth) at the top and bottom, so the band follows the ankle."""
    top, bottom = 794, 904

    def at(v):
        t = (v - top) / (bottom - top)
        return [a + (b - a) * t for a, b in zip(upper, lower)]

    profile = ((794, 8), (826, 15), (832, 5), (862, 5), (868, 18), (904, 12))
    rings = [oct_v(v, cx, at(v)[0], hx + grow, at(v)[1] + grow, .3) for v, grow in profile]
    skin(name + ' band', rings, lambda band, side: 'black' if band == 2 else 'gold', G, both=True, split=False)
    cu, hu = at(847)
    front, side = cu - hu - 6, cx + hx + 4
    gem(name + ' front gem plate', cx, front, 847, 26, 29, 14, 'gold', G, both=True)
    gem(name + ' side stud', side, cu, 847, 13, 20, 15, 'gold', G, both=True)
    for dx in (-48, 48):
        gem('%s front stud %d' % (name, dx), cx + dx, front + 3, 847, 11, 13, 10, 'gold', G, both=True)
    spike(name + ' outer spike', (side - 8, cu - 28, 845), (side + 70, cu - 52, 826), 34)
    spike(name + ' rear spike', (cx + 18, cu + hu, 845), (cx + 34, cu + hu + 72, 820), 32, normal=(1, 0, 0))
    spike(name + ' top spike', (side - 16, cu + 10, 806), (side + 30, cu + 42, 748), 26)


def collar():
    """chest piece: built in head space so it stays under the beard"""
    rail('collar upper', [(150, 335, 500), (105, 285, 565), (55, 245, 612), (14, 232, 640)], 14, 13, 'gold', G,
         both=True)
    rail('collar lower', [(180, 368, 565), (126, 312, 630), (64, 262, 668), (30, 228, 690)], 9, 9, 'gold_dark', G,
         both=True)
    spike('collar wing', (95, 270, 590), (205, 335, 485), 46, normal=(.4, -1, 0))
    spike('collar low wing', (92, 275, 640), (200, 345, 650), 38, normal=(.4, -1, 0))
    spike('collar drop', (50, 250, 650), (96, 232, 765), 34)
    plate('collar link', [(118, 296, 545), (150, 300, 575), (132, 290, 625), (100, 268, 590)], (0, -14, 0),
          'slate', G, both=True, bevel=.2)
    seat = [(0, 232, 582), (26, 228, 622), (46, 224, 662), (24, 228, 710), (0, 232, 750),
            (-24, 228, 710), (-46, 224, 662), (-26, 228, 622)]
    plate('collar gem frame', seat, (0, -14, 0), 'gold', G, bevel=.12)
    gem('collar gem', 0, 208, 662, 23, 55, 15, 'cyan', G)


def cloth():
    outline = [(180, 721, 402), (192, 765, 410), (196, 823, 402), (206, 828, 566), (214, 823, 710),
               (216, 812, 782), (212, 798, 728), (218, 782, 840), (212, 765, 718), (214, 746, 820),
               (208, 726, 732), (192, 722, 566)]
    plate('side banner', outline, (16, 0, 0), 'red', G, both=True, bevel=.06)
    plate('banner fold', [(200, 737, 415), (208, 754, 415), (234, 763, 694), (230, 749, 772), (226, 739, 645)],
          (12, 0, 0), 'red_dark', G, both=True, bevel=.2)
    plate('banner strap', [(182, 717, 408), (196, 825, 404), (200, 827, 446), (186, 720, 450)], (16, 0, 0),
          'gold', G, both=True, bevel=.15)
    hull('banner hanger', [(x, u, v) for x in (128, 192) for u in (736, 806) for v in (418, 442)],
         'gold_dark', G, both=True)                     # reaches into the body so the banner hangs from it
    for u in (730, 812):
        gem('banner buckle %d' % u, 212, u, 428, 10, 17, 13, 'gold_dark', G, both=True)
    for i, du in enumerate((0, 16, 32)):
        hull('claw mark %d' % i, [(212, 756 + du, 555), (212, 766 + du, 558), (228, 764 + du, 560),
                                  (212, 792 + du, 632), (212, 784 + du, 630), (228, 788 + du, 628),
                                  (232, 776 + du, 592)], 'cream', G, both=True)
    plate('chest banner', [(-72, 455, 640), (72, 455, 640), (60, 460, 815), (30, 460, 868), (0, 458, 945),
                           (-30, 460, 868), (-60, 460, 815)], (0, -20, 0), 'red', G, bevel=.12)
    shard('chest banner fold', (0, 436, 670), (0, 438, 905), 42, 18, 'red_dark', G, normal=(0, -1, 0))


def leg_cuffs():
    cuffs('front cuff', 192, (506, 70), (484, 56), 86)
    cuffs('rear cuff', 189, (1030, 62), (1038, 56), 86)
