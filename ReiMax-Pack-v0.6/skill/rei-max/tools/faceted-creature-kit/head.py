"""Face: skull planes, scowling brow, slit eyes, snarling muzzle, roaring jaw, sabres, ears, crown."""
from kit import block, cut, flow, gem, hull, loft, oct_u, plate, rail, shard, tube

G = '01 head'


def part(name, pts, colour):
    return hull(name, pts, colour, G, both=True)


def blade(name, base, tip, width, colour, normal=None):
    shard(name, base, tip, width, width * .6, colour, G, normal=normal, both=True)


def tooth(name, x, u, v_root, v_tip, width, lean=0):
    shard(name, (x, u, v_root), (x + 1, u + lean, v_tip), width, width * .85, 'ivory', G, normal=(0, -1, 0),
          both=True, belly=.2)


def skull():
    block('skull chassis', [(40, 178, 235), (88, 222, 228), (112, 262, 225), (115, 335, 245),
                            (52, 168, 330), (104, 228, 330), (116, 270, 390), (105, 335, 420),
                            (60, 235, 402), (85, 335, 190), (45, 215, 192)], 'orange', G)
    # lit square between the eyes, then the sloped wedge of the nose bridge
    block('between-eyes square', [(22, 138, 264), (26, 134, 300), (30, 185, 258), (30, 185, 302)], 'orange_light', G)
    block('nose bridge wedge', [(18, 136, 298), (31, 84, 342), (35, 86, 366), (28, 175, 298), (44, 180, 365),
                                (22, 118, 306)], 'orange_light', G)
    block('forehead plate', [(36, 150, 228), (58, 168, 205), (20, 142, 262), (45, 190, 195), (62, 200, 235)],
          'orange', G)
    # snarl wrinkles stacked up the bridge
    for i, (u, v, half) in enumerate(((94, 331, 30), (108, 318, 28), (123, 308, 24))):
        block('snarl wrinkle %d' % i, [(half, u + 14, v + 12), (6, u - 4, v - 2), (6, u + 6, v - 9),
                                       (half - 4, u + 24, v + 5), (3, u + 6, v + 6)], 'orange_deep', G)
    part('forehead stripe long', [(10, 141, 268), (16, 150, 236), (34, 175, 205), (24, 160, 238), (18, 148, 270),
                                  (22, 166, 232)], 'black')
    part('forehead stripe side', [(48, 156, 238), (70, 182, 212), (90, 215, 206), (72, 190, 232), (52, 162, 246),
                                  (74, 196, 220)], 'black')


def brows():
    part('angry brow', [(18, 126, 306), (28, 136, 286), (102, 176, 256), (126, 212, 244), (124, 222, 270),
                        (100, 180, 284), (30, 132, 316), (36, 180, 292), (106, 228, 262)], 'orange')
    part('brow overhang', [(24, 124, 300), (46, 134, 290), (104, 170, 272), (96, 168, 284), (40, 138, 308),
                           (50, 160, 290), (98, 190, 272)], 'orange_dark')
    part('brow mask', [(26, 148, 276), (34, 142, 252), (108, 186, 226), (132, 222, 214), (128, 238, 248),
                       (104, 190, 254), (38, 165, 278), (100, 240, 238)], 'black')
    part('upper brow ridge', [(44, 152, 240), (92, 180, 216), (128, 214, 192), (116, 224, 222), (88, 206, 228),
                              (54, 178, 236)], 'orange_deep')
    blade('brow horn lock', (108, 205, 232), (168, 262, 178), 34, 'orange_light')
    blade('brow dark lock', (112, 222, 252), (180, 296, 228), 30, 'black')


def cheeks():
    part('cheek block', [(52, 150, 334), (96, 188, 330), (122, 232, 326), (128, 272, 340), (110, 275, 396),
                         (90, 215, 388), (62, 160, 354), (80, 240, 340)], 'orange')
    part('cheekbone', [(74, 156, 336), (112, 196, 332), (134, 245, 346), (116, 235, 366), (80, 168, 352),
                       (96, 215, 322)], 'orange_light')
    part('jowl plate', [(88, 220, 380), (122, 262, 384), (112, 300, 430), (78, 250, 420), (96, 305, 382)],
         'orange_deep')
    part('temple stripe', [(108, 210, 258), (130, 228, 262), (136, 258, 300), (134, 250, 345), (118, 222, 340),
                           (108, 212, 300), (104, 245, 300)], 'black')
    part('cheek stripe', [(128, 240, 338), (136, 258, 345), (104, 194, 392), (92, 188, 384), (118, 232, 366),
                          (96, 215, 396)], 'black')
    part('jaw stripe', [(122, 268, 372), (134, 290, 392), (108, 262, 426), (100, 245, 414), (116, 280, 372)],
         'black')
    ivory = (((100, 245, 348), (186, 330, 328), 42), ((100, 232, 376), (196, 336, 406), 52),
             ((92, 226, 398), (168, 318, 474), 46), ((76, 214, 408), (124, 272, 502), 36),
             ((106, 260, 360), (168, 352, 366), 28), ((96, 252, 416), (152, 340, 452), 28))
    for i, (base, tip, w) in enumerate(ivory):
        flow('ivory cheek wedge %d' % i, base, (tip[0] * .96, tip[1] + 8, tip[2] + 20), w, w * .6,
             ('cream', 'fur_pale')[i % 2], G, both=True, droop=.26, flick=.14)
    for i, (base, tip, w, colour) in enumerate((((112, 270, 336), (205, 372, 300), 40, 'orange'),
                                                ((110, 280, 392), (202, 392, 404), 44, 'black'),
                                                ((96, 276, 424), (176, 370, 500), 40, 'orange_dark'))):
        flow('cheek ruff %d' % i, base, tip, w, w * .6, colour, G, both=True, droop=.32, flick=.22)


def eyes():
    hull('eye socket', [(28, 138, 298), (106, 188, 272), (112, 202, 320), (38, 146, 334),
                        (34, 172, 298), (102, 216, 278), (102, 216, 320), (40, 172, 332)], 'void', G, both=True)
    hull('eye glow', [(40, 138, 315), (60, 148, 309), (100, 178, 284), (96, 180, 302), (62, 150, 322),
                      (46, 160, 312), (94, 194, 286), (94, 194, 302), (60, 162, 322)], 'cyan', G, both=True)
    part('eye lower lid', [(32, 138, 326), (52, 144, 324), (98, 180, 307), (114, 202, 314), (106, 200, 332),
                           (44, 148, 338), (92, 205, 318)], 'orange_dark')


def muzzle():
    block('muzzle block', [(46, 90, 350), (72, 104, 346), (90, 160, 342), (92, 215, 354), (84, 215, 396),
                           (78, 112, 402), (56, 92, 400), (40, 150, 406)], 'cream', G)
    part('muzzle pad', [(8, 76, 376), (50, 74, 368), (78, 90, 374), (82, 98, 398), (56, 80, 410), (12, 76, 408),
                        (14, 120, 374), (72, 128, 372), (70, 126, 402), (14, 120, 410)], 'cream')
    part('muzzle pad ridge', [(24, 72, 374), (58, 74, 372), (70, 86, 384), (40, 70, 390), (46, 96, 366)],
         'ivory')
    part('muzzle brow strip', [(34, 100, 342), (68, 108, 334), (96, 165, 324), (102, 215, 340), (90, 214, 360),
                               (82, 150, 348), (60, 104, 354), (40, 140, 326)], 'orange')
    nose = block('nose', [(34, 68, 344), (38, 88, 336), (31, 64, 360), (9, 66, 388), (28, 100, 366),
                          (11, 93, 390), (32, 106, 346)], 'red_dark', G)
    for sx in (1, -1):          # nostrils are real pockets
        cut(nose, [(sx * x, u, v) for x in (11, 24) for u in (54, 80) for v in (351, 364)])
    block('nose ridge', [(22, 70, 340), (28, 94, 332), (6, 66, 343), (6, 92, 330)], 'red_dark', G)
    block('philtrum cleft', [(3, 72, 386), (3, 90, 386), (3, 73, 410), (3, 90, 410)], 'void', G)
    for x, v in ((30, 386), (48, 392), (40, 400), (62, 388)):
        gem('whisker pit %d %d' % (x, v), x, 79 if x > 55 else 74, v, 4, 3, 4, 'fur_grey', G, both=True)
    # curled snarl lip: lifted over the side teeth so they show
    rail('snarl lip', [(60, 94, 406), (82, 120, 396), (90, 158, 388), (90, 200, 398), (92, 238, 418)], 5, 6,
         'black', G, both=True)
    rail('snarl gum', [(58, 100, 414), (76, 122, 405), (82, 158, 397), (82, 200, 407), (82, 232, 424)], 5, 6,
         'red_dark', G, both=True)


def mouth():
    block('throat back', [(36, 215, 402), (50, 268, 402), (30, 215, 502), (50, 268, 476)], 'red_dark', G)
    hull('inner cheek', [(44, 160, 404), (56, 160, 404), (66, 258, 404), (54, 258, 404), (50, 240, 478),
                         (64, 240, 478)], 'red_dark', G, both=True)
    block('palate ridge', [(20, 104, 404), (34, 215, 404), (10, 115, 414), (24, 215, 418)], 'red', G)
    # one continuous lower jaw, long and square-fronted, dropped open into a roar
    loft('long lower jaw', [oct_u(118, 504, 546, 30, 9), oct_u(136, 494, 556, 42, 13),
                            oct_u(190, 484, 546, 46, 14), oct_u(250, 446, 508, 60, 17),
                            oct_u(308, 394, 454, 72, 18)], 'cream', G)
    block('chin plate', [(30, 116, 528), (40, 132, 556), (22, 128, 564), (34, 180, 556), (24, 112, 544)],
          'fur_pale', G)
    part('jaw side plate', [(38, 150, 505), (60, 196, 498), (72, 252, 466), (64, 245, 502), (46, 180, 540),
                            (50, 160, 508)], 'fur_pale')
    for i, (base, tip) in enumerate((((40, 168, 540), (62, 196, 592)), ((52, 214, 520), (82, 252, 570)),
                                     ((24, 130, 548), (30, 134, 600)))):
        blade('chin spike %d' % i, base, tip, 26, ('cream', 'fur_grey', 'cream')[i])
    block('lower gum', [(32, 128, 492), (38, 190, 480), (48, 245, 444), (30, 130, 500), (36, 192, 490),
                        (46, 245, 456)], 'red_dark', G)
    block('tongue', [(18, 146, 482), (24, 195, 470), (14, 236, 442), (10, 148, 490), (16, 200, 481),
                     (10, 238, 452), (6, 130, 486)], 'red', G)
    for x, u, top in ((8, 128, 470), (22, 132, 468)):
        tooth('lower tooth %d' % x, x, u + 2, 498, top, 13)
    tooth('lower canine', 36, 144, 500, 446, 20, -6)
    for i, (x, u, root, top) in enumerate(((40, 170, 488, 464), (44, 192, 480, 456), (48, 214, 468, 446))):
        tooth('lower side tooth %d' % i, x, u, root, top, 15)
    for x, u, tip in ((7, 90, 434), (20, 92, 430), (33, 94, 446)):
        tooth('upper tooth %d' % x, x, u, 404, tip, 14)
    for i, (x, u, root, tip) in enumerate(((76, 130, 400, 436), (80, 152, 394, 426), (81, 176, 394, 432),
                                           (80, 200, 402, 428))):
        tooth('upper side tooth %d' % i, x, u, root, tip, 15)
    # sabres leave the gum UNDER the lip and stay behind the front of the muzzle pad
    tube('saber fang', [((55, 116, 398), 17), ((63, 106, 432), 20), ((65, 104, 470), 17), ((61, 117, 508), 12),
                        ((54, 142, 542), 6.5), ((48, 176, 568), 1)], 'ivory', G, both=True)
    tube('saber gum collar', [((55, 117, 394), 21), ((57, 114, 408), 20)], 'red_dark', G, both=True)


def ears():
    outer = [(86, 268, 232), (94, 280, 180), (130, 306, 150), (172, 344, 160), (154, 314, 236), (122, 292, 254)]
    ear = plate('ear', outer, (0, 34, 0), 'orange', G, both=True, bevel=.14)
    for ob, sx in zip(ear, (1, -1)):
        cut(ob, [(sx * x, u, v) for x, v in ((105, 226), (112, 188), (130, 172), (150, 176), (138, 224))
                 for u in (248, 322)], 'black')
    part('ear lining', [(110, 318, 220), (116, 320, 190), (130, 324, 176), (146, 330, 180), (134, 322, 216),
                        (124, 330, 204)], 'red_dark')


def crown():
    band = [(0, 136, 238), (44, 144, 226), (90, 170, 210), (122, 214, 200), (132, 270, 194), (122, 325, 190)]
    rail('crown band', band, 14, 10, 'gold', G, both=True)
    rail('crown lower trim', [(x * 1.03, u - 4, v + 15) for x, u, v in band[1:]], 3.5, 6, 'gold_dark', G, both=True)
    for i in (1, 2, 3):
        x, u, v = band[i]
        gem('crown rivet %d' % i, x + 6, u - 11, v, 8, 8, 7, 'gold_dark', G, both=True)
    part('crown brow guard', [(34, 134, 228), (76, 160, 222), (66, 150, 250), (50, 146, 214), (60, 172, 220)],
         'gold')
    part('crown temple guard', [(118, 206, 206), (140, 246, 214), (132, 232, 252), (120, 216, 224),
                                (126, 262, 200)], 'gold_dark')
    horns = (('front horn', (68, 158, 218), (100, 150, 118), 36, (.4, -1, 0)),
             ('middle horn', (102, 188, 204), (152, 222, 106), 34, (1, -.5, 0)),
             ('swept horn', (122, 245, 192), (176, 350, 78), 52, (1, -.2, 0)),
             ('side horn', (128, 285, 196), (204, 372, 168), 30, (0, -1, .3)))
    for name, base, tip, w, normal in horns:
        shard(name, base, tip, w, w * .65, 'gold', G, normal=normal, both=True)
    frame = [(0, 132, 138), (26, 128, 186), (46, 124, 226), (22, 128, 268), (0, 130, 304),
             (-22, 128, 268), (-46, 124, 226), (-26, 128, 186)]
    seat = plate('gem frame', frame, (0, -14, 0), 'gold', G, bevel=.12)[0]
    cut(seat, [(x, u, v) for x, v in ((0, 164), (30, 226), (0, 280), (-30, 226)) for u in (102, 122)], 'gold_dark')
    gem('crown gem', 0, 116, 224, 26, 52, 16, 'cyan', G)
    hull('gem highlight', [(-3, 98.5, 224), (-22, 112, 222), (-3, 110, 182), (-8, 110, 212)], 'gem_light', G)


def build():
    skull()
    brows()
    cheeks()
    eyes()
    muzzle()
    mouth()
    ears()
    crown()
