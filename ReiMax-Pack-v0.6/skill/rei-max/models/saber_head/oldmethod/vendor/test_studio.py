"""Tests for studio.py on a small box creature with planted faults.

python test_studio.py              (starts Blender several times; needs OpenCV and numpy)
Files go to a temporary folder that is removed afterwards. Set STUDIO_TEST_OUT to keep them.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

import studio

HERE = Path(__file__).resolve().parent
FIXTURE = (HERE / 'studio_fixture.py').read_text(encoding='utf-8')
TEMPORARY = None if os.environ.get('STUDIO_TEST_OUT') else tempfile.TemporaryDirectory()
WORK = Path(os.environ.get('STUDIO_TEST_OUT') or TEMPORARY.name).resolve()


def model_file(name: str, text: str) -> Path:
    folder = WORK / name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f'{name}.py'
    path.write_text(text, encoding='utf-8')
    return path


def run(*args, **environment) -> tuple:
    done = subprocess.run([sys.executable, str(HERE / 'studio.py'), *map(str, args)], capture_output=True,
                          encoding='utf-8', errors='replace', env={**os.environ, **environment},
                          timeout=1000, check=False)
    return done.returncode, done.stdout + done.stderr


def report_of(out: Path) -> dict:
    return json.loads((out / 'report.json').read_text(encoding='utf-8'))


def tearDownModule() -> None:
    if TEMPORARY:
        TEMPORARY.cleanup()


class FaultyCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = model_file('faulty', FIXTURE)
        cls.out = WORK / 'faulty_check'
        refs = WORK / 'refs'
        studio.write_picture(refs / 'front.png', np.random.randint(0, 255, (300, 200, 3), np.uint8))
        cls.code, cls.text = run('check', cls.model, cls.out, '--keep-clear', 'eye', '--budget', '50',
                                 '--ref', refs, '--size', '400')
        print(cls.text)
        cls.report = report_of(cls.out)

    def test_run_fails_and_prints_time(self):
        self.assertEqual(self.code, 1)
        self.assertRegex(self.text, r'FAILED in \d+\.\d seconds')

    def test_floating_box_and_floating_island_are_loose(self):
        self.assertEqual(self.report['loose_parts'], ['floating', 'merged pair'])

    def test_box_missing_a_face_is_open(self):
        self.assertEqual(self.report['open_parts'], ['open box'])

    def test_scenery_and_hidden_objects_are_not_counted(self):
        self.assertEqual(self.report['parts'], 17)

    def test_modifier_on_a_part_switched_off_on_screen_is_counted(self):
        self.assertEqual(self.report['triangles'], 226)          # 18 boxes' worth, one face missing

    def test_lid_is_reported_as_covering_the_right_eye_only(self):
        front = self.report['covered']['eye']['views']['front']['each']
        self.assertGreater(front['eye R']['covered_share'], .3)
        self.assertEqual(front['eye R']['by'], ['lid R'])
        self.assertLess(front['eye L']['covered_share'], .05)

    def test_far_eye_is_left_out_of_side_views(self):
        views = self.report['covered']['eye']['views']
        self.assertEqual(list(views['side']['each']), ['eye L'])
        self.assertEqual(list(views['other_side']['each']), ['eye R'])

    def test_low_budget_fails(self):
        self.assertIn('over budget', self.text)

    def test_sheet_and_reference(self):
        self.assertIsNone(studio.picture_problem(self.out / 'sheet.png'))
        self.assertIn('references shown: front', self.text)

    def test_nothing_written_beside_the_model(self):
        self.assertEqual([p.name for p in self.model.parent.iterdir()], ['faulty.py'])


class GrayStage(unittest.TestCase):
    """what the owner sees before colour: a back view, head close-ups and black outlines"""

    @classmethod
    def setUpClass(cls):
        cls.model = model_file('gray', FIXTURE)
        cls.out = WORK / 'gray_check'
        refs = WORK / 'gray_refs'
        picture = np.full((300, 200, 3), 240, np.uint8)
        picture[60:260, 50:150] = (30, 90, 160)
        for name in ('front', 'back', 'head'):
            studio.write_picture(refs / f'{name}.png', picture)
        cls.code, cls.text = run('check', cls.model, cls.out, '--ref', refs, '--size', '300',
                                 '--close', 'head=eye', '--close', 'tail=nothing like this')
        print(cls.text)

    def test_a_back_reference_adds_a_back_view(self):
        self.assertIsNone(studio.picture_problem(self.out / 'views' / 'back.png'))
        self.assertIn('references shown: front, back', self.text)

    def test_close_ups_are_made_and_laid_beside_their_reference(self):
        self.assertIsNone(studio.picture_problem(self.out / 'close' / 'head_front.png'))
        self.assertIsNone(studio.picture_problem(self.out / 'close.png'))

    def test_a_close_up_with_no_matching_part_fails(self):
        self.assertIn('missing close-ups, no part names match: tail', self.text)

    def test_black_outlines_are_drawn_for_views_with_a_reference(self):
        outlines = studio.read_picture(self.out / 'outlines.png')
        self.assertIsNotNone(outlines)
        self.assertGreater(float((outlines[..., :3].max(axis=2) < 30).mean()), .05)


class FaultyFinal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = model_file('faulty', FIXTURE)
        cls.out = WORK / 'faulty_final'
        cls.code, cls.text = run('final', cls.model, cls.out, '--name', 'Faulty', '--close', 'head=head,eye',
                                 '--close', 'tail=tail', '--size', '400')
        print(cls.text)
        cls.report = report_of(cls.out)

    def test_parts_inside_the_torso_are_removed(self):
        self.assertGreater(self.report['hidden_removed'], 0)
        self.assertEqual(self.report['after_trim']['parts'], 15)     # gone: heart and one of the linked pegs

    def test_missing_close_up_fails(self):
        self.assertEqual(self.report['missing_close_ups'], ['tail'])
        self.assertIn('missing close-ups', self.text)
        self.assertEqual(self.code, 1)

    def test_exports_match_and_pictures_are_good(self):
        self.assertEqual(self.report['reopened_glb']['triangles'], self.report['after_trim']['triangles'])
        self.assertTrue((self.out / 'Faulty.blend').is_file() and (self.out / 'Faulty.glb').is_file())
        self.assertNotIn('FAIL: picture', self.text)
        self.assertTrue((self.out / 'close' / 'head_front.png').is_file())

    def test_trimming_leaves_no_see_through(self):
        self.assertNotIn('see-through after trimming', self.text)


class CleanCreature(unittest.TestCase):
    def test_check_and_final_pass(self):
        saved = WORK / 'clean' / 'untrimmed.blend'
        text = FIXTURE.replace('FAULTS = True', 'FAULTS = False')
        model = model_file('clean', text + f"    bpy.ops.wm.save_as_mainfile(filepath={str(saved)!r}, copy=True)\n")
        code, text = run('check', model, WORK / 'clean_check', '--colour', '--keep-clear', 'eye', '--size', '400')
        self.assertEqual(code, 0, text)
        code, text = run('check', saved, WORK / 'clean_blend_check', '--size', '400')       # a .blend loads too
        self.assertEqual(code, 0, text)
        out = WORK / 'clean_final'
        code, text = run('final', model, out, '--name', 'Clean', '--close', 'head=head', '--size', '400')
        self.assertEqual(code, 0, text)
        trimmed = out / 'Clean.blend'
        before = hashlib.sha256(trimmed.read_bytes()).hexdigest()
        code, text = run('check', trimmed, WORK / 'trimmed_check', '--size', '400')
        self.assertIn('open parts', text)                            # trimming opens parts: check before final
        code, text = run('final', trimmed, out, '--name', 'Clean', '--size', '400')
        self.assertEqual(code, 1, text)
        self.assertIn('write over the model', text)
        self.assertEqual(hashlib.sha256(trimmed.read_bytes()).hexdigest(), before)


class BlenderProblems(unittest.TestCase):
    def test_crash_shows_blender_output(self):
        model = model_file('crash', "def build():\n    raise RuntimeError('planted crash')\n")
        code, text = run('check', model, WORK / 'crash_check')
        self.assertEqual(code, 1)
        self.assertIn('planted crash', text)

    def test_missing_blender_is_explained(self):
        model = model_file('clean', FIXTURE)
        code, text = run('check', model, WORK / 'no_blender', BLENDER=str(WORK / 'nothing.exe'))
        self.assertEqual(code, 1)
        self.assertIn('could not start Blender', text)

    def test_output_the_console_cannot_show_does_not_crash(self):
        model = model_file('arrow', "def build():\n    raise RuntimeError('planted crash → here')\n")
        code, text = run('check', model, WORK / 'arrow_check', PYTHONIOENCODING='cp1252')
        self.assertEqual(code, 1)
        self.assertIn('planted crash', text)
        self.assertNotIn('UnicodeEncodeError', text)

    def test_a_tracing_job_in_the_output_folder_is_never_overwritten(self):
        model = model_file('clean', FIXTURE)
        out = WORK / 'creature_folder'
        out.mkdir(parents=True, exist_ok=True)
        tracing = json.dumps({'picture': 'ref/sheet.png', 'views': {'side': {'body': []}}})
        (out / 'job.json').write_text(tracing, encoding='utf-8')
        code, text = run('check', model, out)
        self.assertEqual(code, 1, text)
        self.assertIn('not a studio job', text)
        self.assertEqual((out / 'job.json').read_text(encoding='utf-8'), tracing)


class Pictures(unittest.TestCase):
    def problem(self, name: str, image, since: float = 0.0):
        path = WORK / 'pictures' / name
        studio.write_picture(path, image)
        return studio.picture_problem(path, since)

    def test_bad_pictures_are_rejected(self):
        clear = np.zeros((50, 50, 4), np.uint8)
        black = clear.copy()
        black[10:40, 10:40] = (0, 0, 0, 255)
        white = np.full((50, 50, 4), 255, np.uint8)
        self.assertIn('blank', self.problem('clear.png', clear))
        self.assertEqual(self.problem('black.png', black), 'black')
        self.assertIn('blank', self.problem('white.png', white))
        self.assertEqual(studio.picture_problem(WORK / 'pictures' / 'none.png'), 'missing')
        (WORK / 'pictures' / 'empty.png').write_bytes(b'')
        self.assertEqual(studio.picture_problem(WORK / 'pictures' / 'empty.png'), 'cannot be opened')

    def test_good_picture_passes_unless_old(self):
        good = np.zeros((50, 50, 4), np.uint8)
        good[10:40, 10:40] = (120, 130, 140, 255)
        self.assertIsNone(self.problem('good.png', good))
        self.assertIn('earlier run', self.problem('good.png', good, since=time.time() + 60))

    def test_see_through_after_trimming_is_found(self):
        out = WORK / 'see_through'
        whole = np.full((60, 60, 4), 150, np.uint8)
        whole[..., 3] = 255
        holed = whole.copy()
        holed[20:30, 20:30] = 0
        for view in studio.TURNAROUND:
            studio.write_picture(out / 'trim_before' / f'{view}.png', whole)
            studio.write_picture(out / 'trim_after' / f'{view}.png', holed if view == 'top' else whole)
        found = {view: gaps for view, _, gaps in studio.compare_trim(out)}
        self.assertEqual(found['top'], 100)
        self.assertEqual(sum(found.values()), 100)
        self.assertTrue((out / 'trim_diff' / 'top.png').is_file())


class Judging(unittest.TestCase):
    def test_glb_with_another_triangle_count_fails(self):
        report = {'triangles': 20, 'open_parts': [], 'loose_parts': [], 'missing_close_ups': [],
                  'after_trim': {'triangles': 12}, 'reopened_glb': {'triangles': 10}}
        self.assertEqual(len(studio.judge(report, 'final', 100)), 1)
        self.assertIn('.glb', studio.judge(report, 'final', 100)[0])
        self.assertEqual(studio.judge(report, 'check', 100), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
