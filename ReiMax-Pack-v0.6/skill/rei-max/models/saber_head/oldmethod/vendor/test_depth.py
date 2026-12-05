"""Tests for depth.py. Run: python -m unittest test_depth (the last class needs Blender)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

import depth

# feature: front edge in side-view pixels, so depth is (edge - 100) / 500 with the nose at 0 and the ear at 1
EDGES = {'nose': 100, 'brow': 200, 'eye': 250, 'ear': 600}
EXPECTED = {'nose': 0.0, 'brow': .2, 'eye': .3, 'ear': 1.0}

MODEL = """
import bpy

FRONT = {fronts!r}
FACES = ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5))


def box(name, x, front, z):
    size = (.3, .2, .3)
    centre = (x, front + size[1] / 2, z)
    verts = [tuple(c + (s / 2 if n >> a & 1 else -s / 2) for a, (c, s) in enumerate(zip(centre, size)))
             for n in range(8)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], FACES)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, mesh))


def build():
    box('nose', 0, FRONT['nose'], 1.0)
    box('nose bridge', 0, 3.0, 1.4)              # a different part that starts with the same word
    for side, x in (('L', .5), ('R', -.5)):
        box('eye ' + side, x, FRONT['eye'], 1.8)
        box('brow ' + side, x, FRONT['brow'], 2.2)
        box('ear ' + side, x * 1.6, FRONT['ear'], 2.8)
"""


def square(piece_id, view, kind, left, top, width=50, height=60):
    points = [[left, top], [left + width, top], [left + width, top + height], [left, top + height]]
    return {'id': piece_id, 'view': view, 'type': kind, 'side': 'C', 'points': points}


def traced(faces='left') -> list:
    pieces = []
    for row, (name, edge) in enumerate(EDGES.items()):
        left = edge if faces == 'left' else 800 - edge - 50
        pieces.append(square(f'S-{name}', 'side', name, left, 100 + row * 100))
        pieces.append(square(f'F-{name}', 'front', name, 100 + row * 100, 100 + row * 100))
    pieces.append(square('S-far fur', 'side', 'fur', 700 if faces == 'left' else 50, 500))
    pieces.append(square('F-far fur', 'front', 'fur', 520, 500))        # in no feature: matched by type
    pieces.append(square('F-lonely', 'front', 'horn', 620, 500))        # nothing like it in the side view
    return pieces


def write_job(folder: Path, faces='left', **changes) -> Path:
    (folder / 'pieces.json').write_text(
        json.dumps({'sizes': {'front': [800, 700], 'side': [800, 700]}, 'pieces': traced(faces)}), encoding='utf-8')
    job = {'pieces': 'pieces.json', 'front': 'front', 'side': 'side', 'side_faces': faces,
           'front_anchor': 'nose', 'back_anchor': 'ear',
           'features': {n: {'side': [f'S-{n}'], 'front': [f'F-{n}'], 'parts': [n]} for n in EDGES},
           'in_front_of': [['brow', 'eye']], **changes}
    path = folder / 'depth_job.json'
    path.write_text(json.dumps(job), encoding='utf-8')
    return path


def run(*arguments) -> tuple:
    text = io.StringIO()
    with contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
        code = depth.main([str(a) for a in arguments])
    return code, text.getvalue()


class Folder(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)


class Reference(Folder):
    def measure(self, faces):
        job = depth.load_job(write_job(self.folder, faces))
        return job, depth.reference_depths(job, depth.load_pieces(job))

    def test_depth_comes_from_the_side_view(self):
        for faces in ('left', 'right'):
            _, found = self.measure(faces)
            for name, value in EXPECTED.items():
                self.assertAlmostEqual(found[name], value, places=2, msg=f'{name} facing {faces}')

    def test_only_the_chosen_rows_of_a_wrapping_outline_count(self):
        wrapped = {'side': ['S-brow', 'S-eye'], 'rows': [195, 265], 'parts': ['eye']}
        features = {'nose': {'side': ['S-nose'], 'parts': ['nose']}, 'ear': {'side': ['S-ear'], 'parts': ['ear']},
                    'wrapped': wrapped}
        job = depth.load_job(write_job(self.folder, features=features, in_front_of=[]))
        self.assertAlmostEqual(depth.reference_depths(job, depth.load_pieces(job))['wrapped'], .2, places=2)
        wrapped['rows'] = [0, 20]
        code, text = run(write_job(self.folder, features=features, in_front_of=[]))
        self.assertEqual(code, 1)
        self.assertIn('wrapped', text)

    def test_front_pieces_get_a_depth(self):
        job, _ = self.measure('left')
        found = depth.piece_depths(job, depth.load_pieces(job))
        self.assertAlmostEqual(found['F-eye'], .3, places=2)
        self.assertAlmostEqual(found['F-far fur'], 1.2, places=2)
        self.assertIsNone(found['F-lonely'])

    def test_nearer_pieces_are_lighter(self):
        job, _ = self.measure('left')
        picture = depth.reference_picture(job, depth.load_pieces(job))
        middle = lambda row: int(picture[130 + row * 100, 125 + row * 100])
        self.assertGreater(middle(0), middle(2))             # nose is lighter than eye
        self.assertGreater(middle(2), middle(3))             # eye is lighter than ear

    def test_unknown_piece_id_is_named(self):
        path = write_job(self.folder, features={'nose': {'side': ['S-typo'], 'parts': ['nose']},
                                                'ear': {'side': ['S-ear'], 'parts': ['ear']}}, in_front_of=[])
        code, text = run(path)
        self.assertEqual(code, 1)
        self.assertIn('S-typo', text)

    def test_a_feature_without_a_side_outline_is_named_not_a_crash(self):
        features = {n: {'side': [f'S-{n}']} for n in ('nose', 'ear')}
        code, text = run(write_job(self.folder, features={**features, 'eye': {'front': ['F-eye']}}, in_front_of=[]))
        self.assertEqual(code, 1)
        self.assertIn('eye', text)

    def test_align_with_one_front_row_twice_is_refused(self):
        code, text = run(write_job(self.folder, align=[[100, 100], [100, 200]]))
        self.assertEqual(code, 1)
        self.assertIn('align', text)

    def test_a_front_box_past_the_picture_is_refused_not_stretched(self):
        cv2.imencode('.png', np.full((700, 800, 3), 200, np.uint8))[1].tofile(self.folder / 'sheet.png')
        code, text = run(write_job(self.folder, front_picture='sheet.png', front_box=[-20, 0, 800, 700]))
        self.assertEqual(code, 1)
        self.assertIn('front_box', text)
        job = depth.load_job(write_job(self.folder, front_picture='sheet.png', front_box=[0.0, 0.0, 800.0, 700.0]))
        self.assertEqual(depth.front_colour(job, (800, 700)).shape, (700, 800, 3))     # whole numbers as floats

    def test_without_a_model_the_table_and_picture_are_written(self):
        code, text = run(write_job(self.folder), '--out', self.folder / 'out')
        self.assertEqual(code, 0, text)
        self.assertTrue((self.folder / 'out' / 'depth.png').is_file())
        values = json.loads((self.folder / 'out' / 'depth.json').read_text(encoding='utf-8'))
        self.assertAlmostEqual(values['features']['eye']['reference'], .3, places=2)


class Colour(Folder):
    """the front picture adds small relief on top of the traced depth, and never replaces it"""

    def heightmap(self, paint, extra=(), **changes):
        picture = np.full((700, 800, 3), 200, np.uint8)
        paint(picture)
        cv2.imencode('.png', picture)[1].tofile(self.folder / 'front.png')
        pieces = traced() + list(extra)
        path = write_job(self.folder, **{'front_picture': 'front.png', **changes})
        (self.folder / 'pieces.json').write_text(
            json.dumps({'sizes': {'front': [800, 700], 'side': [800, 700]}, 'pieces': pieces}), encoding='utf-8')
        job = depth.load_job(path)
        return depth.reference_picture(job, depth.load_pieces(job)).astype(int)

    # the front "eye" square covers columns 300..350 and rows 300..360
    @staticmethod
    def two_tone(picture):
        picture[300:361, 300:325] = (60, 130, 240)
        picture[300:361, 325:351] = (30, 65, 120)

    def test_the_lit_side_of_a_piece_stands_forward(self):
        found = self.heightmap(self.two_tone)
        self.assertGreater(found[330, 312], found[330, 338] + 3)

    def test_colour_can_be_switched_off(self):
        found = self.heightmap(self.two_tone, colour=0)
        self.assertEqual(found[330, 312], found[330, 338])

    def test_paint_colour_alone_does_not_move_a_piece(self):
        def paint(picture):
            picture[300:361, 300:351] = (20, 20, 70)          # a dark painted eye
            picture[500:561, 520:571] = (245, 245, 245)       # white fur
        found = self.heightmap(paint)
        plain = self.heightmap(paint, colour=0)
        self.assertEqual(found[330, 325], plain[330, 325])
        self.assertEqual(found[530, 545], plain[530, 545])

    def test_colour_never_reorders_traced_depth(self):
        def paint(picture):
            picture[100:161, 100:151] = (10, 10, 10)          # black nose, white everywhere else
        found = self.heightmap(paint)
        self.assertGreater(found[130, 125], found[330, 325])
        self.assertGreater(found[330, 325], found[430, 425])

    def test_a_drawn_line_inside_a_piece_is_a_groove(self):
        def paint(picture):
            picture[300:361, 322:327] = (0, 0, 0)
        found = self.heightmap(paint)
        self.assertLess(found[330, 324], found[330, 310] - 5)

    def test_a_small_gap_between_pieces_is_filled_and_recessed(self):
        piece = lambda i, left: square(i, 'front', 'fur', left, 600)
        found = self.heightmap(lambda picture: None, extra=[piece('F-left', 300), piece('F-right', 356)])
        self.assertGreater(found[630, 353], 0)
        self.assertLess(found[630, 353], found[630, 325])
        self.assertEqual(found[30, 700], 0)                   # open background stays empty

    def test_an_enclosed_hole_is_filled_and_recessed(self):
        frame = [square(f'F-frame {n}', 'front', 'fur', *box) for n, box in enumerate(
            [(600, 580, 160, 30), (600, 660, 160, 30), (600, 605, 30, 60), (730, 605, 30, 60)])]
        found = self.heightmap(lambda picture: None, extra=frame)
        self.assertGreater(found[637, 680], 0)
        self.assertLess(found[637, 680], found[595, 680])
        self.assertEqual(found[30, 700], 0)

    def test_steps_in_the_side_outline_are_softened(self):
        steps = [square('F-step', 'front', 'step', 600, 580, height=110),
                 square('S-step near', 'side', 'step', 200, 580, height=54),
                 square('S-step far', 'side', 'step', 500, 635, height=55)]
        found = self.heightmap(lambda picture: None, extra=steps)
        self.assertGreater(found[590, 625], found[680, 625] + 30)
        self.assertLess(abs(found[633, 625] - found[637, 625]), 15)

    def test_the_height_map_is_saved_at_the_traced_size(self):
        self.heightmap(self.two_tone)
        code, text = run(self.folder / 'depth_job.json', '--out', self.folder / 'out')
        self.assertEqual(code, 0, text)
        saved = cv2.imdecode(np.fromfile(self.folder / 'out' / 'heightmap.png', np.uint8), cv2.IMREAD_UNCHANGED)
        self.assertEqual(saved.shape, (700, 800))

    def test_the_picture_can_be_cut_from_a_sheet(self):
        sheet = np.full((900, 1000, 3), 200, np.uint8)
        sheet[100:800, 100:900] = 0
        sheet[400:461, 400:425] = (60, 130, 240)
        sheet[400:461, 425:451] = (30, 65, 120)
        cv2.imencode('.png', sheet)[1].tofile(self.folder / 'sheet.png')
        job = depth.load_job(write_job(self.folder, front_picture='sheet.png', front_box=[100, 100, 900, 800]))
        found = depth.reference_picture(job, depth.load_pieces(job)).astype(int)
        self.assertGreater(found[330, 312], found[330, 338] + 3)


class Judging(unittest.TestCase):
    JOB = {'front_anchor': 'nose', 'back_anchor': 'ear', 'in_front_of': [['brow', 'eye']]}

    def judge(self, model, reference=EXPECTED):
        return depth.compare(self.JOB, reference, model)

    def test_a_matching_model_passes(self):
        _, failures = self.judge({'nose': 10.0, 'brow': 10.4, 'eye': 10.6, 'ear': 12.0})
        self.assertEqual(failures, [])

    def test_the_step_between_two_features_is_shown(self):
        lines, _ = self.judge({'nose': 0.0, 'brow': .5, 'eye': .6, 'ear': 2.0})
        self.assertIn('step brow to eye: reference 0.10, model 0.05', '\n'.join(lines))

    def test_an_eye_pushed_forward_fails(self):
        _, failures = self.judge({'nose': 0.0, 'brow': .4, 'eye': .1, 'ear': 2.0})
        text = '\n'.join(failures)
        self.assertIn('eye is too far forward', text)
        self.assertIn('0.50', text)                          # model units to move it back
        self.assertIn('brow should be in front of eye', text)

    def test_a_missing_part_fails(self):
        _, failures = self.judge({'nose': 0.0, 'brow': .4, 'eye': None, 'ear': 2.0})
        self.assertIn('eye: no model part', '\n'.join(failures))

    def test_an_order_the_reference_does_not_show_is_not_a_failure(self):
        flat = {**EXPECTED, 'brow': .3}
        lines, failures = self.judge({'nose': 0.0, 'brow': .6, 'eye': .6, 'ear': 2.0}, flat)
        self.assertEqual(failures, [])
        self.assertIn('reference does not show', '\n'.join(lines))


class WithBlender(Folder):
    def build(self, eye):
        model = self.folder / 'model.py'
        model.write_text(MODEL.format(fronts={'nose': 0.0, 'brow': .4, 'eye': eye, 'ear': 2.0}), encoding='utf-8')
        return run(write_job(self.folder), model, '--out', self.folder / 'out')

    def test_a_model_built_to_the_reference_passes(self):
        code, text = self.build(eye=.6)
        self.assertEqual(code, 0, text)
        values = json.loads((self.folder / 'out' / 'depth.json').read_text(encoding='utf-8'))
        self.assertAlmostEqual(values['features']['eye']['model'], .3, places=2)
        self.assertGreater((self.folder / 'out' / 'depth.png').stat().st_size, 0)

    def test_a_flat_face_fails(self):
        code, text = self.build(eye=.1)
        self.assertEqual(code, 1, text)
        self.assertIn('eye is too far forward', text)


if __name__ == '__main__':
    unittest.main()
