"""Tests for facet_model.py. Run: python -m unittest test_facet_model (the last test needs Blender)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

import depth
import facet_model
import studio
from test_depth import write_job


class Head(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)
        picture = np.full((700, 800, 3), 200, np.uint8)
        picture[100:301, 200:401] = (30, 110, 220)                  # orange
        picture[100:301, 380:601] = (35, 30, 40)                    # near black
        cv2.imencode('.png', picture)[1].tofile(self.folder / 'front.png')
        self.job = write_job(self.folder, front_picture='front.png')
        (self.folder / 'facets').mkdir()
        square = lambda left, right: [[left, 100], [right, 100], [right, 300], [left, 300]]
        facets = [{'piece': 'F-nose', 'polygon': square(200, 400), 'plane': [0.001, 0.0, 0.0]},
                  {'piece': 'F-ear', 'polygon': square(390, 600), 'plane': [0.0, 0.0, 0.8]}]
        (self.folder / 'facets' / 'facets.json').write_text(json.dumps({'facets': facets}), encoding='utf-8')
        self.out = self.folder / 'head.py'

    def convert(self):
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = facet_model.main([str(self.job), str(self.folder / 'facets'), '--out', str(self.out)])
        self.assertEqual(code, 0, text.getvalue())
        return json.loads(self.out.with_suffix('.json').read_text(encoding='utf-8'))['solids']

    def test_each_facet_becomes_a_solid_at_its_plane_depth_and_colour(self):
        solids = self.convert()
        self.assertEqual([s['colour'] for s in solids], ['orange', 'black'])
        job = depth.load_job(self.job)
        _, length = depth.ruler(job, depth.load_pieces(job))
        for x, y, z in solids[1]['front']:
            self.assertAlmostEqual(y, .8 * length * facet_model.UNIT, places=3)
        leaning = [y for _, y, _ in solids[0]['front']]
        self.assertGreater(max(leaning) - min(leaning), .1)          # the plane's tilt survives

    def test_backs_sit_behind_every_front(self):
        solids = self.convert()
        deepest = max(y for s in solids for _, y, _ in s['front'])
        for solid in solids:
            self.assertEqual(len(solid['front']), len(solid['back']))
            self.assertTrue(all(y > deepest for _, y, _ in solid['back']))

    def test_the_model_is_closed_and_attached(self):
        self.convert()
        report = studio.main(['check', str(self.out), str(self.folder / 'check'), '--colour'])
        self.assertEqual(report, 0)


if __name__ == '__main__':
    unittest.main()
