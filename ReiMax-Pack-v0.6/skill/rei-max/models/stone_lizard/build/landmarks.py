"""Stone Lizard S1: hand-measured part outlines in SHEET pixels (from gridded crops g_*.png).

Side view faces left (snout at low x). Front view mirror centre FRONT_CX.
World mapping for S2 (lessons.md 5 style): x = dx*K, y = (s - S0)*K, z = (GROUND - r)*K.
Run:  python landmarks.py <sheet.png> <outdir>   -> line_map_side.png, line_map_front.png
"""
import sys
from PIL import Image, ImageDraw

K = 0.02            # sheet px -> studs/world units
GROUND = 488        # ground row (side and front)
S0 = 560            # side column used as world y = 0 (mid torso)
FRONT_CX = 162.5    # front view mirror line
SIDE_BOX = (305, 170, 865, 495)
FRONT_BOX = (20, 145, 305, 495)

# (name, family, polygon) in side-view sheet px
SIDE = [
    ('head_snout',   'head',  [(315, 285), (335, 262), (400, 236), (470, 226), (478, 255), (400, 272), (345, 292)]),
    ('head_brow',    'head',  [(352, 255), (362, 232), (398, 216), (402, 240)]),
    ('head_crest1',  'head',  [(405, 222), (440, 186), (468, 190), (466, 214), (425, 228)]),
    ('head_crest2',  'head',  [(458, 204), (512, 196), (506, 226), (462, 228)]),
    ('head_eye',     'eye',   [(357, 284), (372, 271), (388, 272), (382, 290), (362, 291)]),
    ('head_cheek',   'head',  [(384, 272), (482, 262), (486, 300), (424, 306), (388, 298)]),
    ('head_lip',     'head',  [(318, 293), (400, 300), (452, 300), (452, 311), (340, 313)]),
    ('head_teeth',   'tooth', [(336, 305), (382, 306), (380, 326), (340, 324)]),
    ('head_jaw',     'head',  [(330, 322), (446, 315), (472, 330), (452, 350), (346, 348)]),
    ('neck',         'body',  [(470, 255), (515, 250), (520, 360), (466, 352)]),
    ('spine_1',      'spine', [(505, 232), (550, 226), (552, 262), (508, 268)]),
    ('spine_2',      'spine', [(558, 246), (600, 240), (602, 276), (560, 280)]),
    ('spine_3',      'spine', [(608, 256), (650, 252), (652, 286), (610, 290)]),
    ('spine_4',      'spine', [(656, 266), (696, 262), (698, 296), (658, 298)]),
    ('spine_5',      'spine', [(702, 276), (740, 272), (742, 304), (704, 306)]),
    ('spine_6',      'spine', [(746, 288), (782, 284), (786, 314), (750, 316)]),
    ('torso',        'body',  [(470, 280), (800, 300), (835, 360), (800, 400), (480, 405), (452, 360)]),
    ('pauldron',     'armour',[(480, 300), (556, 290), (560, 330), (530, 376), (474, 366)]),
    ('hip_plate',    'armour',[(626, 312), (700, 302), (710, 350), (690, 390), (626, 386)]),
    ('belly_band',   'armour',[(520, 372), (620, 372), (622, 404), (520, 406)]),
    ('leg_f_upper',  'leg',   [(432, 372), (520, 376), (522, 422), (430, 420)]),
    ('leg_f_lower',  'leg',   [(424, 420), (520, 422), (520, 462), (424, 462)]),
    ('leg_f_foot',   'leg',   [(410, 460), (530, 460), (532, 486), (410, 486)]),
    ('leg_f_claws',  'tooth', [(386, 468), (512, 468), (514, 488), (384, 488)]),
    ('leg_h_thigh',  'leg',   [(620, 360), (712, 356), (716, 428), (626, 430)]),
    ('leg_h_shin',   'leg',   [(632, 426), (706, 426), (706, 464), (632, 464)]),
    ('leg_h_foot',   'leg',   [(616, 460), (720, 460), (720, 486), (616, 486)]),
    ('leg_h_claws',  'tooth', [(608, 468), (718, 468), (720, 488), (606, 488)]),
    ('tail_1',       'tail',  [(790, 300), (835, 318), (850, 360), (820, 372), (795, 340)]),
    ('tail_2',       'tail',  [(822, 368), (852, 362), (852, 410), (824, 412)]),
    ('tail_3',       'tail',  [(812, 410), (850, 410), (838, 446), (806, 446)]),
    ('tail_4',       'tail',  [(780, 430), (812, 424), (810, 458), (786, 460)]),
    ('tail_spike',   'spine', [(786, 426), (760, 446), (722, 472), (770, 458), (790, 452)]),
]

# (name, family, polygon) in front-view sheet px
FRONT = [
    ('head_crown',   'head',  [(140, 155), (185, 155), (192, 195), (162, 215), (133, 195)]),
    ('head_skull',   'head',  [(85, 172), (240, 172), (270, 240), (250, 292), (75, 292), (55, 240)]),
    ('head_eye_R',   'eye',   [(105, 262), (126, 264), (124, 282), (108, 278)]),
    ('head_eye_L',   'eye',   [(199, 264), (220, 262), (217, 278), (201, 282)]),
    ('head_teeth',   'tooth', [(117, 300), (208, 300), (200, 326), (124, 326)]),
    ('head_jaw',     'head',  [(100, 312), (225, 312), (215, 348), (110, 348)]),
    ('shoulder_R',   'armour',[(30, 300), (95, 290), (100, 380), (60, 400), (27, 370)]),
    ('shoulder_L',   'armour',[(230, 290), (295, 300), (298, 370), (265, 400), (225, 380)]),
    ('chest',        'body',  [(95, 345), (230, 345), (225, 412), (162, 422), (100, 412)]),
    ('leg_R',        'leg',   [(40, 395), (127, 395), (127, 470), (40, 470)]),
    ('leg_L',        'leg',   [(198, 395), (285, 395), (285, 470), (198, 470)]),
    ('claws_R',      'tooth', [(36, 462), (125, 462), (125, 488), (36, 488)]),
    ('claws_L',      'tooth', [(200, 462), (289, 462), (289, 488), (200, 488)]),
]

COLOURS = {'head': (80, 170, 255), 'eye': (255, 160, 0), 'tooth': (255, 255, 255), 'body': (120, 255, 120),
           'spine': (255, 120, 0), 'armour': (255, 80, 200), 'leg': (0, 230, 230), 'tail': (200, 200, 60)}


def draw_map(sheet, box, parts, out, scale=2):
    ref = sheet.crop(box).resize(((box[2]-box[0])*scale, (box[3]-box[1])*scale), Image.LANCZOS)
    lines = ref.convert('L').point(lambda v: 60 + v // 3).convert('RGB')
    d = ImageDraw.Draw(lines)
    for i, (name, fam, poly) in enumerate(parts, 1):
        pts = [((x-box[0])*scale, (y-box[1])*scale) for x, y in poly]
        d.line(pts + [pts[0]], fill=COLOURS[fam], width=3)
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        d.text((cx-6, cy-6), str(i), fill=(255, 255, 0))
    key = Image.new('RGB', (230, lines.size[1]), (30, 30, 30))
    dk = ImageDraw.Draw(key)
    for i, (name, fam, _) in enumerate(parts, 1):
        dk.text((6, 6 + i*17), f'{i:2d} {name}', fill=COLOURS[fam])
    canvas = Image.new('RGB', (ref.size[0]*2 + key.size[0], ref.size[1]), (0, 0, 0))
    canvas.paste(ref, (0, 0)); canvas.paste(lines, (ref.size[0], 0)); canvas.paste(key, (ref.size[0]*2, 0))
    canvas.save(out)


if __name__ == '__main__':
    sheet = Image.open(sys.argv[1]).convert('RGB')
    draw_map(sheet, SIDE_BOX, SIDE, f'{sys.argv[2]}/line_map_side.png')
    draw_map(sheet, FRONT_BOX, FRONT, f'{sys.argv[2]}/line_map_front.png')
