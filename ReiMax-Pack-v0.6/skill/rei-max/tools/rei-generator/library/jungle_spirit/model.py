"""Layered gray Jungle Spirit anatomy from the traced turnaround."""

import sys

import bpy

sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[3] / 'faceted-creature-kit'))
import kit


CLAY = 'Neutral gray'
BODY = 'Jungle Spirit'
HEAD = 'Head'
DARK = 'Recess gray'
EYE = 'Eye gray'
# Keep the trace's image coordinates while placing the paws at Blender Z=0.
U_OFFSET = 420
V_OFFSET = 763

# Length, upper row, lower row, and half width in the source image scale.
TORSO = (
    (209, 124, 137, 11), (214, 111, 146, 22), (224, 103, 154, 31),
    (237, 98, 161, 39), (251, 102, 161, 42), (268, 109, 162, 39),
    (287, 115, 160, 33), (307, 115, 157, 31), (323, 114, 155, 39),
    (339, 119, 151, 44), (350, 124, 146, 36), (358, 130, 137, 14),
)
SKULL = (
    (211, 65, 83, 9), (218, 62, 89, 14.5), (226, 63, 89, 15),
    (234, 65, 85, 13.5), (239, 69, 83, 9),
)
JAW = (
    (199, 84.4, 86.8, 5.1), (204, 83.6, 89.5, 7.9),
    (212, 82.5, 90, 9), (222, 77, 88.5, 10.5),
)

# Height row, front and back positions, transverse centre, and half width.
NECK = (
    (74, 215, 234, 0, 12), (83, 213, 235, 0, 14), (93, 215, 241, 0, 16),
    (103, 213, 249, 0, 21), (115, 210, 261, 0, 27),
    (128, 209, 269, 0, 32), (140, 214, 265, 0, 30),
)
FORELEG = (
    (116, 239, 257, 24, 10), (133, 231, 264, 26, 14.5),
    (154, 228, 268, 28, 17.5), (169, 231, 266, 27.5, 17),
    (180, 229.5, 265, 27.5, 17.5), (194, 229, 262, 28, 16),
    (208, 228, 261, 29, 16), (216, 225, 258, 30, 17.5),
    (222, 219, 258, 31, 21), (232, 218, 257, 31, 22),
)
HINDLEG = (
    (129, 326, 346, 23, 10), (139, 321, 351, 25, 13),
    (149, 314, 354, 27, 16.5),
    (159, 309, 355, 29, 17), (173, 315, 363, 31, 17),
    (182, 323, 367, 33, 16), (190, 331, 367, 34, 15),
    (201, 330, 366, 34, 15), (215, 328, 367, 34, 16.5),
    (222, 320, 366, 34, 20), (232, 319, 366, 34, 21),
)


def lengthwise(name, sections, group=BODY, color=CLAY):
    rings = [
        kit.oct_u(u + U_OFFSET, top + V_OFFSET, bottom + V_OFFSET,
                  half, min(half * .16, (bottom - top) * .21, 3.3))
        for u, top, bottom, half in sections
    ]
    return kit.loft(name, rings, color, group)[0]


def vertical(name, sections, paired=False):
    rings = [
        kit.oct_v(v + V_OFFSET, x, (front + back) / 2 + U_OFFSET,
                  half, (back - front) / 2, cham=.16 if paired else .24)
        for v, front, back, x, half in sections
    ]
    return kit.loft(name, rings, CLAY, BODY, both=paired)


def toe_pair(name, x, tip, width, crown):
    rings = [kit.oct_u(u + U_OFFSET, top + V_OFFSET, 995, half, cut, cx=x)
             for u, top, half, cut in (
                 (tip, crown + 3.0, width * .88, .40),
                 (tip + 4, crown, width, .55),
                 (tip + 13, crown - 1.0, width * .99, .55),
             )]
    return kit.loft(name, rings, CLAY, BODY, both=True)


def baked(points):
    return [(x, u + U_OFFSET, v + V_OFFSET) for x, u, v in points]


def relief(name, face, seat, group=BODY, both=True, color=CLAY):
    dx, du, dv = seat
    points = list(face) + [(x + dx, u + du, v + dv) for x, u, v in face]
    return kit.hull(name, baked(points), color, group, both=both)


def body_layers():
    # Each outer edge is supported by a deeper companion surface inside the anatomy.
    layers = (
        ('Shoulder shelf', ((34, 223, 130), (41, 237, 113), (45, 254, 113),
          (45, 269, 123), (45, 265, 145), (43, 246, 159), (39, 231, 147))),
        ('Shoulder step', ((38, 230, 137), (45, 243, 124), (47, 254, 123),
          (47, 263, 131), (47, 259, 145), (45, 247, 152), (41, 238, 146))),
        ('Front edge of ribs', ((39, 265, 123), (39, 276, 119), (37, 284, 126),
          (37, 282, 145), (39, 274, 157), (40, 266, 153))),
        ('Middle rib', ((35, 282, 125), (34, 292, 122), (33, 301, 127),
          (33, 300, 144), (34, 294, 154), (35, 285, 154))),
        ('Flank step', ((33, 299, 127), (35, 312, 121), (39, 325, 125),
          (37, 323, 143), (35, 318, 150), (33, 301, 151))),
        ('Haunch shelf', ((39, 316, 145), (45, 328, 128), (46, 343, 127),
          (46, 352, 135), (46, 353, 153), (44, 344, 171),
          (42, 334, 175), (41, 324, 165))),
        ('Haunch step', ((43, 327, 148), (47, 336, 137), (48, 347, 136),
          (48, 351, 141), (47, 350, 153), (44, 340, 165), (43, 332, 161))),
        ('Fore shin overlap', ((43, 230, 185), (46, 254, 172), (45, 262, 169),
          (46, 259, 178), (46, 239, 191), (44, 229, 195))),
        ('Fore ankle step', ((44, 228, 208), (46, 231, 201), (47, 241, 206),
          (47, 254, 209), (47, 258, 216), (44, 232, 216))),
        ('Hind hock overlap', ((45, 331, 192), (49, 351, 181), (49, 363, 174),
          (50, 366, 182), (50, 356, 191), (49, 342, 200), (47, 333, 200))),
        ('Hind ankle step', ((48, 329, 209), (50, 346, 205), (51, 363, 205),
          (52, 365, 212), (51, 356, 217), (49, 331, 216))),
    )
    for name, face in layers:
        outer = max(x for x, _, _ in face)
        outline = baked([(outer - 13, u, v) for _, u, v in face])
        kit.plate(name, outline, (13, 0, 0), CLAY, BODY, both=True, bevel=0, chamfer=False)
    for name, outline, front_u, slope in (
        ('Upper breast plane', ((-15, 118), (-25, 124), (-24, 142), (-16, 153),
          (16, 153), (24, 142), (25, 124), (15, 118)), 208, .23),
        ('Lower breast step', ((-19, 145), (-18, 153), (-10, 162), (0, 165),
          (10, 162), (18, 153), (19, 145), (0, 150)), 211.5, .34),
    ):
        back = [(x, front_u + 16 + (v - 118) * slope, v) for x, v in outline]
        kit.plate(name, baked(back), (0, -16, 0), CLAY, BODY, bevel=0, chamfer=False)
    for name, rows in (
        ('Nape step', ((229, 78, 97, 13), (240, 88, 109, 17), (249, 96, 115, 22))),
        ('Withers terrace', ((237, 95, 113, 20), (247, 99, 115, 28), (263, 106, 121, 25))),
        ('Back terrace', ((260, 105, 120, 22), (275, 110, 124, 23), (293, 112, 123, 20),
                          (310, 111, 122, 21), (325, 112, 126, 23))),
        ('Rump terrace', ((318, 112, 126, 20), (332, 113, 128, 27), (348, 120, 134, 23))),
    ):
        lengthwise(name, rows)


def head():
    skull = lengthwise('Skull', SKULL, HEAD)
    sockets = ((3.8, 202, 70.5), (13.5, 209, 65.5), (17.3, 209, 67.4),
               (16.3, 209, 72.1), (12.5, 208, 74.8), (4.3, 202.7, 77.4))
    rims = ((2.6, 209, 67), (11.2, 214, 64), (15.3, 215, 66),
            (16.3, 218, 74), (13.8, 217, 79), (4, 208, 77))
    orbit = relief('Temple rim', rims, (0, 12, 0), HEAD)
    skull = kit.union('Skull and temples', [skull, *orbit])
    for sign in (1, -1):
        pocket = [(sign * x, u + du, v) for x, u, v in sockets for du in (0, 9)]
        kit.cut(skull, baked(pocket), DARK)
    relief('Brow ledge', ((2.5, 206, 69.2), (7.5, 207.6, 67.5), (12, 210.4, 64),
           (16, 215, 63.2), (15.1, 213, 67), (11.4, 210.1, 68),
           (5.2, 206.9, 71.2)), (0, 6.5, 0), HEAD)
    relief('Crown step', ((2.4, 208.8, 66), (8, 211, 63), (13, 215, 60.8),
           (17, 220, 60), (17, 222, 63.2), (11.2, 215, 66.5),
           (5, 210, 69)), (0, 8, 0), HEAD)
    relief('eye', ((4.55, 208.2, 72.4), (7.7, 209.7, 71.4), (13.7, 214.6, 68.5),
           (12.5, 213.6, 71.35), (7.2, 209.8, 74.25), (4.65, 208.3, 74.7)),
           (0, 4.4, 0), HEAD, color=EYE)
    lengthwise('Nose bridge', ((194.6, 77.4, 82.1, 3.7), (199, 73.5, 83, 3.75),
               (205, 68.4, 82, 3.9), (212.4, 64.7, 79, 3.8), (221, 63.4, 77, 4.1)), HEAD)
    relief('Nose tip', ((-3.6, 194.3, 78.2), (3.6, 194.3, 78.2),
           (3.4, 194.5, 81.2), (0, 194.6, 83.15), (-3.4, 194.5, 81.2)),
           (0, 2.8, 0), HEAD, both=False, color=DARK)
    relief('Muzzle pad', ((2.3, 197.6, 79.1), (5.9, 199.6, 76.25),
           (9.8, 203.2, 76.4), (10.1, 203.9, 82), (7.2, 201.7, 85.8),
           (4.2, 198.9, 85.2), (1.8, 197.1, 83.2)), (0, 9, 0), HEAD)
    relief('Cheek plane', ((6, 209.4, 75.65), (11.8, 213.2, 73.9),
           (15.9, 222, 72.8), (16.4, 224, 77.7), (13.1, 217, 84.7),
           (9, 208, 84.1)), (0, 8, 0), HEAD)
    relief('Cheek lower step', ((8.7, 203.8, 82), (12.2, 212.6, 78.7),
           (14.1, 216.5, 80.3), (12.5, 215.5, 85.4), (9.3, 209, 88)),
           (0, 6, 0), HEAD)
    lengthwise('Lower jaw', JAW, HEAD)
    lengthwise('Chin step', ((202, 86, 91, 4.5), (208, 86.4, 93, 5.8),
               (215, 85.3, 91.8, 7.3)), HEAD)
    throat = ((-4.8, 205, 89), (4.8, 205, 89), (6, 216, 87.5), (-6, 216, 87.5),
              (-3.0, 205.7, 94), (3.0, 205.7, 94), (-.6, 208.6, 99),
              (.6, 208.6, 99), (0, 212, 98.1), (0, 219, 92))
    kit.hull('Throat point', baked(throat), DARK, HEAD)
    for name, points in (
        ('Ear shell', ((11, 219, 66), (14, 224, 62.5), (22, 229, 62.2),
                       (29, 240, 61), (26, 238, 65.5), (21, 232, 69),
                       (16.2, 228, 72), (11.5, 222.5, 71.7), (15.6, 233, 68.4))),
        ('Ear inner plane', ((14, 223, 68), (17, 225, 65), (24, 231, 64.6),
                             (26.5, 236.5, 63.3), (22.4, 232, 66.7), (17, 226, 69.8))),
    ):
        kit.hull(name, baked(points), DARK if name == 'Ear inner plane' else CLAY, HEAD, both=True)


def antlers():
    branch_paths = (
        ('Beam', ((9, 215, 64, 5.3), (14, 224, 54.5, 6), (23, 238, 48, 5.6),
                  (34, 245, 46.5, 4.6), (47, 251, 46.4, 4.25), (57, 254, 46.0, 4.3),
                  (64, 258, 42, 4.1), (64, 258, 31, 3.8))),
        ('High fork', ((34, 247, 47, 4.7), (36.5, 256, 38, 4.5), (36, 256, 27, 4),
                       (32, 253, 19, 3.4), (23, 242, 10.3, 1.65))),
        ('Inner fork', ((24, 238, 50, 4.5), (19, 232, 43, 3.5), (17, 230, 36, 3.4),
                        (11.2, 222, 29.2, 1.8))),
        ('Outer fork', ((43, 249, 46, 4.25), (47, 277, 34, 4.1),
                        (54, 284, 22, 3.7), (48, 278, 12.4, 2.1))),
        ('Rear tine', ((49, 283, 33, 3.5), (53, 290, 25, 2.6), (55.3, 298, 17.4, 1.45))),
        ('Rear sweep', ((40, 252, 47, 4.5), (46, 270, 45, 4.1), (47, 290, 45.5, 4.3),
                        (53, 308, 43, 3.8), (57, 317, 30, 3.2))),
        ('Outer tine', ((48, 292, 45, 3.65), (48, 298, 38, 3.3), (45, 296, 32, 1.9))),
    )
    for name, rows in branch_paths:
        path = [(p, row[3]) for p, row in zip(baked([row[:3] for row in rows]), rows)]
        kit.tube(name, path, CLAY, HEAD, sides=4, both=True)


def build():
    for name, level in ((CLAY, .31), (DARK, .10), (EYE, .63)):
        material = bpy.data.materials.new(name)
        material.diffuse_color = (level, level, level, 1)
    parts = [lengthwise('Torso', TORSO)]
    parts += vertical('Neck', NECK)
    parts += vertical('Foreleg', FORELEG, paired=True)
    parts += vertical('Hind leg', HINDLEG, paired=True)
    tail_path = (
        (341, 133, 10.5), (356, 136, 8.4), (369, 145, 7.4),
        (380, 159, 6.5), (387, 176, 5.1), (392, 191, 4.0),
        (395, 204, 2.5), (395, 210, 1.2),
    )
    parts += kit.tube('Tail core', [((0, u + U_OFFSET, v + V_OFFSET), radius)
                                   for u, v, radius in tail_path], CLAY, BODY, sides=8)
    for digit, (x, tip, width, crown) in enumerate(
        ((16, 217, 4.4, 225), (26, 213.3, 4.8, 221.5), (36, 213, 4.7, 220.5),
         (46, 215, 4.2, 222)), 1
    ):
        parts += toe_pair(f'Fore toe {digit}', x, tip, width, crown)
    for digit, (x, tip, width, crown) in enumerate(
        ((19.5, 318, 4.2, 225), (29, 314.5, 4.7, 222.5),
         (39, 314, 4.7, 221.3), (48.5, 316, 4.0, 222.5)), 1
    ):
        parts += toe_pair(f'Hind toe {digit}', x, tip, width, crown)
    body = kit.union('Jungle Spirit | connected anatomy', parts)
    body_layers()
    head()
    antlers()
    kit.clean_up(flat=.4)
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
