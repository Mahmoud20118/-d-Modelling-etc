"""Tests for kit.gray_stage, the plain-tone look for judging shapes. Run: python -m unittest test_gray (needs Blender)."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import studio

MODEL = '''
import sys

sys.path.insert(0, r'{kit}')
import kit


def build():
    kit.COLOURS.update({{'night': '14121c', 'sand': 'd9c4b4', 'ruby': 'e3261f'}})
    kit.GLOWING['ruby'] = .5
    kit.gray_stage({{'ruby': '8a8a8e'}})
    tones = {{name: bytes.fromhex(kit.COLOURS[name]) for name in ('night', 'sand')}}
    for name, (r, g, b) in tones.items():
        assert r == g == b, f'{{name}} is not gray: {{r}} {{g}} {{b}}'
    assert tones['sand'][0] - tones['night'][0] > 80, 'dark and pale parts must stay clearly apart'
    assert kit.COLOURS['ruby'] == '8a8a8e', 'a named override must win'
    assert kit.STUD_STRENGTH == 0 and not kit.GLOWING, 'no studs and no glow in the gray stage'
    kit.hull('block', [(x, u, v) for x in (-50, 50) for u in (600, 800) for v in (800, 995)], 'night', 'body')
    kit.stud_uvs()
'''


class Gray(unittest.TestCase):
    def test_tones_follow_lightness_without_studs_or_glow(self):
        with tempfile.TemporaryDirectory() as holder:
            folder = Path(holder)
            model = folder / 'model.py'
            model.write_text(MODEL.format(kit=Path(__file__).resolve().parent), encoding='utf-8')
            text = io.StringIO()
            with contextlib.redirect_stdout(text):
                code = studio.main(['check', str(model), str(folder / 'out'), '--colour', '--size', '200'])
            log = folder / 'out' / 'blender_log.txt'
            told = text.getvalue() + (log.read_text(encoding='utf-8', errors='replace')[-1500:] if code else '')
        self.assertEqual(code, 0, told)


if __name__ == '__main__':
    unittest.main()
