"""Tests for kit.leaf, the four-triangle diamond. Run: python -m unittest test_leaf (needs Blender)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import studio

MODEL = '''
import sys

sys.path.insert(0, r'{kit}')
import kit


def build():
    kit.hull('block', [(x, u, v) for x in (-50, 50) for u in (600, 800) for v in (800, 900)], 'orange', 'body')
    kit.leaf('back leaf', (20, 650, 806), (40, 760, 770), 50, 'red', 'fur', both=True)
    kit.leaf('side leaf', (46, 640, 840), (62, 720, 880), 46, 'gold', 'fur', both=True, normal=(1, 0, 0))
    kit.stud_uvs()
'''


SHAPES = '''
import json
import sys
from pathlib import Path

sys.path.insert(0, r'{kit}')
import bmesh
from mathutils.bvhtree import BVHTree
import kit
import traced
import traced_pieces


def crossings(ob):
    me = ob.data
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
    return sum(1 for a, b in tree.overlap(tree)
               if a < b and not set(me.polygons[a].vertices) & set(me.polygons[b].vertices))


def build():
    kit.hull('block', [(x, u, v) for x in (-50, 50) for u in (600, 800) for v in (800, 900)], 'orange', 'body')
    kit.hull('flat badge', [(50, 650, 820), (50, 700, 820), (50, 700, 860), (50, 650, 860)], 'gold', 'gear')
    gem = kit.gem('gem', 0, 600, 850, 9, 14, 8, 'cyan', 'gear')
    kit.COLOURS['moss'] = '#4f9a28'
    kit.hull('tag', [(x, u, v) for x in (-10, 10) for u in (700, 720) for v in (795, 805)], '#2e8b57', 'gear')
    kit.hull('moss', [(x, u, v) for x in (-10, 10) for u in (740, 760) for v in (795, 805)], 'moss', 'gear')
    rim = kit.rail('rim', [(50, 620, 810), (50, 780, 810), (50, 780, 890), (50, 620, 890)], 4, 4, 'gold', 'gear',
                   closed=True)[0]
    traced.relief('plate', [(720, 820), (760, 820), (760, 820), (760, 860), (720, 860)],
                  lambda a, b, level, sign: kit.P(sign * level, a, b), 'gold', 'gold_dark', 'gear', (44, 54, 58))
    piece = {{'id': 'P1', 'view': 'side', 'type': 'fur', 'points': [[0, 0], [100, 0], [100, 60], [0, 60]]}}
    traced_pieces.leaves([piece], traced_pieces.registered((0, 0), (-.5, 1.8), .005), lambda a, b: .5, .05,
                         {{'fur': '#d96a2b'}}, mirror=True)
    Path(__file__).with_name('shapes.json').write_text(json.dumps({{'gem': len(gem), 'rim': crossings(rim)}}))
    kit.stud_uvs()
'''


class Shapes(unittest.TestCase):
    def test_flat_hulls_hex_colours_gem_and_closed_vertical_rail(self):
        """regressions: coplanar hull was one open face, gem returned None, '#hex' and raw hex colours failed,
        a closed rail in an upright plane flipped over and crossed itself, a repeated relief corner divided by 0"""
        with tempfile.TemporaryDirectory() as holder:
            folder = Path(holder)
            model = folder / 'model.py'
            model.write_text(SHAPES.format(kit=Path(__file__).resolve().parent), encoding='utf-8')
            text = io.StringIO()
            with contextlib.redirect_stdout(text):
                code = studio.main(['check', str(model), str(folder / 'out'), '--colour'])
            done = folder / 'out' / 'report.json'
            report = json.loads(done.read_text(encoding='utf-8')) if done.is_file() else {}
            shapes = folder / 'shapes.json'
            found = json.loads(shapes.read_text(encoding='utf-8')) if shapes.is_file() else {}
        self.assertEqual(code, 0, text.getvalue())
        self.assertEqual(report['parts'], 9)
        self.assertEqual(found, {'gem': 1, 'rim': 0})


class Leaf(unittest.TestCase):
    def test_leaves_cost_four_triangles_and_are_closed_and_attached(self):
        with tempfile.TemporaryDirectory() as holder:
            folder = Path(holder)
            model = folder / 'model.py'
            model.write_text(MODEL.format(kit=Path(__file__).resolve().parent), encoding='utf-8')
            text = io.StringIO()
            with contextlib.redirect_stdout(text):
                code = studio.main(['check', str(model), str(folder / 'out'), '--colour'])
            report = json.loads((folder / 'out' / 'report.json').read_text(encoding='utf-8'))
        self.assertEqual(code, 0, text.getvalue())
        self.assertEqual(report['parts'], 5)
        self.assertEqual(report['triangles'], 12 + 4 * 4)


if __name__ == '__main__':
    unittest.main()
