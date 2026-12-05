import contextlib
import io
import os
import subprocess
import tempfile
import time
import unittest
from unittest import mock
from pathlib import Path

from PIL import Image

import quick

LOG = """parts 367, triangles 7576, lowest point 0.0
triangles by group: 08 armour 2200
keep clear 'eye' (eye L, eye R):
  front          eye R 15% by muzzle block; eye L 12% by muzzle block
  side           eye R 8% by muzzle block
hidden surfaces removed: 612 triangles, now 6964 in 367 parts
side: outlines overlap 79%
  mane: 22% missing
front: outlines overlap 80%
PASSED in 25.2 seconds
"""


class Summary(unittest.TestCase):
    def test_keeps_only_the_deciding_numbers(self):
        lines = quick.summarise(LOG)
        self.assertEqual(lines, ['PASSED in 25.2 seconds', 'triangles 7576, after trim 6964',
                                 'eyes hidden at most 15%', 'outline match: side 79%, front 80%'])

    def test_keeps_every_failure_line(self):
        lines = quick.summarise('FAIL: loose parts, 2: ear L, ear R\nFAILED in 9.0 seconds\n')
        self.assertEqual(lines, ['FAIL: loose parts, 2: ear L, ear R', 'FAILED in 9.0 seconds'])

    def test_says_so_when_nothing_was_reported(self):
        self.assertEqual(quick.summarise(''), ['no result: read the log'])


class Pairs(unittest.TestCase):
    """the picture's own crop beside a render, for judging inner shapes"""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)
        (self.folder / 'ref').mkdir()
        Image.new('RGB', (100, 80), (200, 40, 40)).save(self.folder / 'ref' / 'sheet.png')
        Image.new('RGBA', (60, 60), (0, 0, 0, 0)).save(self.folder / 'head.png')

    def run_quick(self, *arguments):
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = quick.main([str(self.folder), *arguments])
        return code, text.getvalue()

    def test_puts_each_crop_beside_its_render_on_a_light_backdrop(self):
        spec = 'face front=10,10,50,40=head.png'
        code, text = self.run_quick('--pair', spec, '--pair', spec)
        self.assertEqual(code, 0, text)
        page = Image.open(self.folder / 'out' / 'pairs.png').convert('RGB')
        self.assertEqual(page.size, (quick.PAIR[0] * 2 + 10, (quick.PAIR[1] + 24) * 2))
        self.assertEqual(page.getpixel((quick.PAIR[0] // 2, 24 + quick.PAIR[1] // 2)), (200, 40, 40))
        self.assertEqual(page.getpixel((quick.PAIR[0] + 10 + quick.PAIR[0] // 2, 24 + quick.PAIR[1] // 2)),
                         quick.BACKDROP)

    def test_a_bad_pair_says_what_is_wrong(self):
        code, text = self.run_quick('--pair', 'face=10,10=head.png')
        self.assertEqual(code, 1)
        self.assertIn('face=10,10=head.png', text)

    def test_a_jpg_sheet_from_creature_new_is_found(self):
        (self.folder / 'ref' / 'sheet.png').unlink()
        Image.new('RGB', (100, 80), (200, 40, 40)).save(self.folder / 'ref' / 'sheet.jpg', quality=95)
        code, text = self.run_quick('--pair', 'face front=10,10,50,40=head.png')
        self.assertEqual(code, 0, text)


class Sheet(unittest.TestCase):
    """the reference over the model, from this run's renders only"""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)
        self.out = self.folder / 'out'
        (self.folder / 'ref').mkdir()
        (self.out / 'views').mkdir(parents=True)
        for view in ('side', 'front'):
            Image.new('RGBA', (50, 50), (90, 90, 90, 255)).save(self.out / 'views' / f'{view}.png')

    def test_a_webp_reference_is_shown(self):
        Image.new('RGB', (60, 60), (10, 200, 10)).save(self.folder / 'ref' / 'side.webp', lossless=True)
        page = Image.open(quick.sheet(self.folder, self.out)).convert('RGB')
        self.assertEqual(page.getpixel((20, 40)), (10, 200, 10))

    def test_renders_left_from_an_earlier_run_are_not_shown(self):
        old = time.time() - 600
        os.utime(self.out / 'views' / 'side.png', (old, old))
        os.utime(self.out / 'views' / 'front.png', (old, old))
        self.assertIsNone(quick.sheet(self.folder, self.out, time.time()))


class Timeout(unittest.TestCase):
    def test_a_run_that_takes_too_long_fails_with_its_log(self):
        with tempfile.TemporaryDirectory() as holder:
            folder = Path(holder)
            (folder / 'model.py').write_text('def build():\n    pass\n', encoding='utf-8')

            def too_long(command, **options):
                raise subprocess.TimeoutExpired(command, options['timeout'], output=b'parts 3, triangles 12')

            text = io.StringIO()
            with mock.patch.object(quick.subprocess, 'run', too_long), contextlib.redirect_stdout(text):
                code = quick.main([str(folder)])
            log = (folder / 'out' / 'quick_check' / 'quick_log.txt').read_text(encoding='utf-8')
        self.assertEqual(code, 1)
        self.assertIn('FAIL: studio.py ran longer', text.getvalue())
        self.assertIn('triangles 12', log)
        self.assertGreater(quick.TIME_LIMIT, 900)                 # studio.py's own limit for final comes first


if __name__ == '__main__':
    unittest.main()
