"""Tests for creature.py. Run: python -m unittest test_creature (needs Blender)."""
import contextlib
import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path

import cv2
import numpy as np

import creature


def run(*arguments) -> tuple:
    text = io.StringIO()
    with contextlib.redirect_stdout(text), contextlib.redirect_stderr(text):
        code = creature.main([str(a) for a in arguments])
    return code, text.getvalue()


class Starter(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name) / 'fox'
        self.picture = Path(holder.name) / 'sheet.png'
        cv2.imencode('.png', np.full((200, 300, 3), 200, np.uint8))[1].tofile(self.picture)

    def start(self):
        return run('new', self.folder, '--name', 'Fox', '--picture', self.picture)

    def traced(self, parts=True):
        """start a creature and leave the files a finished tracing leaves"""
        self.start()
        views = {name: {'box': [0, 0, 100, 100], 'body': [[[0, 0], [9, 0], [9, 9]]]} for name in ('side', 'front')}
        (self.folder / 'job.json').write_text(json.dumps({'picture': 'ref/sheet.png', 'views': views}),
                                              encoding='utf-8')
        for name in ('1_silhouette.png', 'trace_points.json'):
            (self.folder / name).write_text('x', encoding='utf-8')
        if parts:
            (self.folder / 'pieces.json').write_text(json.dumps(
                {'sizes': {}, 'pieces': [{'id': 'torso', 'view': 'side', 'type': 'body', 'points': []}]}),
                encoding='utf-8')

    def test_nothing_is_checked_before_the_tracing_exists(self):
        self.start()
        code, text = run('check', self.folder)
        self.assertEqual(code, 1, text)
        self.assertIn('FAIL  tracing', text)
        self.assertFalse((self.folder / 'out').exists())

    def test_an_outline_left_out_of_a_view_is_not_a_tracing(self):
        self.traced()
        job = json.loads((self.folder / 'job.json').read_text(encoding='utf-8'))
        del job['views']['front']['body']
        (self.folder / 'job.json').write_text(json.dumps(job), encoding='utf-8')
        code, text = run('check', self.folder)
        self.assertEqual(code, 1, text)
        self.assertIn('front', text)

    def test_final_fails_without_part_tracing(self):
        self.traced(parts=False)
        code, text = run('final', self.folder)
        self.assertEqual(code, 1, text)
        self.assertIn('FAIL  part tracing', text)

    def test_status_shows_which_stages_are_done(self):
        self.start()
        code, text = run('status', self.folder)
        self.assertEqual(code, 1, text)
        self.assertIn('MISSING  trace set', text)
        self.traced_files_only()
        code, text = run('status', self.folder)
        self.assertIn('done     trace set', text)

    def traced_files_only(self):
        (self.folder / 'creature.json').unlink()
        (self.folder / 'model.py').unlink()
        self.traced()

    def test_new_makes_everything_a_build_needs(self):
        code, text = self.start()
        self.assertEqual(code, 0, text)
        for name in ('model.py', 'job.json', 'parts_job.json', 'depth_job.json', 'creature.json', 'ref/sheet.png'):
            self.assertTrue((self.folder / name).is_file(), name)
        self.assertEqual(json.loads((self.folder / 'job.json').read_text(encoding='utf-8'))['picture'], 'ref/sheet.png')

    def test_new_never_overwrites(self):
        self.start()
        (self.folder / 'model.py').write_text('# mine', encoding='utf-8')
        code, text = self.start()
        self.assertEqual(code, 1)
        self.assertEqual((self.folder / 'model.py').read_text(encoding='utf-8'), '# mine')

    def test_the_starter_model_passes_check_and_final(self):
        self.traced()
        code, text = run('check', self.folder)
        self.assertEqual(code, 0, text)
        self.assertIn('PASS  eyes', text)
        self.assertIn('SKIP  depth', text)
        code, text = run('final', self.folder)
        self.assertEqual(code, 0, text)
        self.assertTrue((self.folder / 'out' / 'final' / 'Fox.glb').is_file())
        self.assertEqual(len((self.folder / 'times.txt').read_text(encoding='utf-8').splitlines()), 2)

    def test_a_covered_eye_fails(self):
        self.traced()
        model = self.folder / 'model.py'
        lid = "    kit.hull('lid', box(10, 40, 566, 573, 760, 790), 'black', HEAD, both=True)\n"
        source = model.read_text(encoding='utf-8')
        model.write_text(source.replace('    finish()\n', lid + '    finish()\n'), encoding='utf-8')
        code, text = run('check', self.folder)
        self.assertEqual(code, 1, text)
        self.assertIn('FAIL  eyes', text)

    def change_model(self, old, new):
        self.traced()
        model = self.folder / 'model.py'
        source = model.read_text(encoding='utf-8')
        self.assertIn(old, source)
        model.write_text(source.replace(old, new), encoding='utf-8')

    def assert_stopped_before_blender(self, expected):
        code, text = run('check', self.folder)
        self.assertEqual(code, 1, text)
        self.assertIn('FAIL  script', text)
        self.assertIn(expected, text)
        self.assertFalse((self.folder / 'out').exists())

    def test_a_syntax_mistake_is_caught_before_blender(self):
        self.change_model('def build():', 'def build(:')
        self.assert_stopped_before_blender('line')

    def test_a_misspelt_name_is_caught_before_blender(self):
        self.change_model("kit.hull('torso'", "kti.hull('torso'")
        self.assert_stopped_before_blender('kti')

    def test_a_tool_that_does_not_exist_is_caught_before_blender(self):
        self.change_model("kit.hull('torso'", "kit.hul('torso'")
        self.assert_stopped_before_blender('kit.hul')

    def test_eyes_of_different_sizes_fail(self):
        self.change_model("kit.hull('eye', box(15, 35, 572, 581, 765, 780), 'cyan', HEAD, both=True)",
                          "kit.hull('eye R', box(15, 35, 572, 581, 765, 780), 'cyan', HEAD)\n"
                          "    kit.hull('eye L', box(-35, -15, 572, 581, 757, 780), 'cyan', HEAD)")
        code, text = run('check', self.folder)
        self.assertEqual(code, 1, text)
        self.assertIn('FAIL  matching eyes', text)

    def test_the_build_guide_recipes_pass_the_gates(self):
        self.traced()
        recipes = Path(creature.__file__).with_name('example_creature.py')
        source = recipes.read_text(encoding='utf-8').replace(
            'str(Path(__file__).resolve().parent)', repr(str(recipes.parent)))
        (self.folder / 'model.py').write_text(source, encoding='utf-8')
        code, text = run('final', self.folder)
        self.assertEqual(code, 0, text)
        self.assertIn('PASS  matching eyes', text)

    def test_checking_a_folder_that_was_not_started_says_so(self):
        code, text = run('check', self.folder)
        self.assertEqual(code, 1)
        self.assertIn('creature.py new', text)

    def test_files_saved_with_a_byte_order_mark_and_no_depth_job_still_check(self):
        """PowerShell 5 and Notepad save UTF-8 with a byte order mark; depth_job.json may have been removed"""
        self.traced()
        for name in ('job.json', 'model.py', 'creature.json'):
            path = self.folder / name
            path.write_bytes(b'\xef\xbb\xbf' + path.read_bytes())
        (self.folder / 'depth_job.json').unlink()
        self.assertEqual(creature.tracing_problems(self.folder), [])
        self.assertEqual(creature.script_problems(self.folder / 'model.py'), [])
        code, text = run('check', self.folder)
        self.assertEqual(code, 0, text)
        self.assertIn('SKIP  depth', text)

    def test_names_made_by_except_and_match_and_module_dunders_are_known(self):
        self.change_model('    finish()\n', '    try:\n        pass\n    except ValueError as error:\n'
                          '        print(error, kit.__file__)\n    match BODY:\n        case [first, *rest]:\n'
                          '            print(first, rest)\n        case {"k": value, **others}:\n'
                          '            print(value, others)\n    finish()\n')
        self.assertEqual(creature.script_problems(self.folder / 'model.py'), [])

    def test_a_name_final_could_not_save_under_is_refused_before_anything_is_written(self):
        code, text = run('new', self.folder, '--name', 'Fox "Red"', '--picture', self.picture)
        self.assertEqual(code, 1, text)
        self.assertFalse(self.folder.exists())

    def test_a_picture_already_in_place_is_not_copied_onto_itself(self):
        (self.folder / 'ref').mkdir(parents=True)
        inside = self.folder / 'ref' / 'sheet.png'
        inside.write_bytes(self.picture.read_bytes())
        code, text = run('new', self.folder, '--name', 'Fox', '--picture', inside)
        self.assertEqual(code, 0, text)

    def test_a_glb_left_from_an_earlier_final_is_not_gated(self):
        self.change_model('def build():\n', "def build():\n    raise RuntimeError('planted')\n")
        old = self.folder / 'out' / 'final' / 'Fox.glb'
        old.parent.mkdir(parents=True)
        old.write_bytes(b'glTF')
        os.utime(old, (time.time() - 600, time.time() - 600))
        code, text = run('final', self.folder)
        self.assertEqual(code, 1, text)
        self.assertIn('FAIL  part tracing', text)
        self.assertIn('no new Fox.glb', text)


if __name__ == '__main__':
    unittest.main()
