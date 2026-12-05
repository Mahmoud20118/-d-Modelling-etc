"""Tests for relief.py: traced pieces become solids on the model. Run: python -m unittest test_relief (needs Blender)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import studio

# a block body: x -60..60, u 600..800, v 800..900. Picture pixels are twice the kit pixels.
MODEL = '''
import json
import sys
from pathlib import Path

sys.path.insert(0, r'{kit}')
import kit
import relief


def square(piece, view, kind, left, top, right, bottom):
    return {{'id': piece, 'view': view, 'type': kind,
             'points': [[left, top], [right, top], [right, bottom], [left, bottom]]}}


def build():
    body = kit.hull('body', [(x, u, v) for x in (-60, 60) for u in (600, 800) for v in (800, 900)], 'orange', 'body')
    place = relief.place([0, 0, 1000, 1000], [2000, 2000], units=1.0, zero=0, ground=995)
    front = relief.place([0, 0, 1000, 1000], [2000, 2000], units=1.0, zero=500, ground=995)
    pieces = [square('S-on', 'side', 'plate', 1300, 1640, 1400, 1720),
              square('S-hanging', 'side', 'leaf', 1560, 1620, 1760, 1700),
              square('S-ignored', 'side', 'face', 1200, 1640, 1240, 1680),
              square('F-gem', 'front', 'gem', 960, 1660, 1040, 1740)]
    styles = {{'plate': relief.Style('5a3210', lift=10, bevel=4), 'leaf': relief.Style('4f9a28', lift=8, ridge=6),
              'gem': relief.Style('a8ff2a', lift=6, ridge=14, glow=.6)}}
    made = relief.build([body[0]], pieces, 'side', place, styles)
    made += relief.build([body[0]], pieces, 'front', front, styles)
    out = {{o.name: [[min(v.co[i] for v in o.data.vertices) for i in range(3)],
                     [max(v.co[i] for v in o.data.vertices) for i in range(3)]] for o in made}}
    Path(__file__).with_name('boxes.json').write_text(json.dumps(out), encoding='utf-8')
    kit.stud_uvs()
'''


class Relief(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        holder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(holder.cleanup)
        folder = Path(holder.name)
        model = folder / 'model.py'
        model.write_text(MODEL.format(kit=Path(__file__).resolve().parent), encoding='utf-8')
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            cls.code = studio.main(['check', str(model), str(folder / 'out'), '--colour'])
        cls.text = text.getvalue()
        boxes = folder / 'boxes.json'
        cls.boxes = json.loads(boxes.read_text(encoding='utf-8')) if boxes.is_file() else {}

    def test_every_styled_piece_becomes_a_closed_attached_solid(self):
        self.assertEqual(self.code, 0, self.text)
        self.assertEqual(sorted(self.boxes), ['F-gem', 'S-hanging L', 'S-hanging R', 'S-on L', 'S-on R'])

    def test_the_traced_outline_is_kept(self):
        low, high = self.boxes['S-on R']
        # picture column 1300..1400 is kit u 650..700; rows 1640..1720 are v 820..860
        for found, wanted in ((low[1], (650 - 700) * .01), (high[1], (700 - 700) * .01),
                              (low[2], (995 - 860) * .01), (high[2], (995 - 820) * .01)):
            self.assertAlmostEqual(found, wanted, places=2)

    def test_pieces_stand_on_the_surface_and_mirror(self):
        right, left = self.boxes['S-on R'], self.boxes['S-on L']
        self.assertAlmostEqual(right[1][0], .74, places=2)            # side .60 plus lift .10 and bevel .04
        self.assertLess(right[0][0], .60)                             # rooted inside the body
        self.assertAlmostEqual(left[0][0], -right[1][0], places=3)

    def test_a_front_piece_stands_out_of_the_front(self):
        low, high = self.boxes['F-gem']
        self.assertLess(low[1], (600 - 700) * .01 - .15)              # beyond the front face, with its point
        self.assertGreater(high[1], (600 - 700) * .01)


if __name__ == '__main__':
    unittest.main()
