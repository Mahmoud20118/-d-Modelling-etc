"""Tests for facet_depth.py. Run: python -m unittest test_facet_depth (the depth model is not needed)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

import facet_depth
from test_depth import square, write_job


class Pieces(unittest.TestCase):
    def test_a_plane_is_recovered_despite_stray_points(self):
        ys, xs = np.mgrid[0:60, 0:80]
        values = .02 * xs - .01 * ys + 3
        values[5:12, 5:12] = 40                                   # bleed from a neighbour
        found = facet_depth.fit_plane(xs.ravel(), ys.ravel(), values.ravel())
        np.testing.assert_allclose(found, (.02, -.01, 3), atol=1e-3)

    def test_too_few_points_give_a_flat_plane(self):
        self.assertEqual(facet_depth.fit_plane(np.array([1, 2]), np.array([1, 2]), np.array([4.0, 6.0])),
                         (0.0, 0.0, 5.0))

    def test_a_piece_splits_into_its_flat_colours(self):
        picture = np.full((100, 100, 3), 200, np.uint8)
        picture[20:80, 20:50] = (40, 120, 230)
        picture[20:80, 50:80] = (20, 60, 120)
        owner = np.zeros((100, 100), np.int32)
        owner[20:80, 20:80] = 1
        labels = facet_depth.split_facets(picture, owner)
        self.assertNotEqual(labels[50, 30], labels[50, 70])
        self.assertEqual(len(np.unique(labels[owner == 1])), 2)
        self.assertTrue((labels[owner == 0] == 0).all())

    def test_the_scale_ignores_one_wrong_piece(self):
        nearness = np.array([9.0, 7.0, 5.0, 3.0, 8.0])
        depths = -.2 * nearness + 2.0
        depths[4] = 3.0
        slope, offset, match = facet_depth.fit_scale(nearness, depths)
        self.assertAlmostEqual(slope, -.2, places=2)
        self.assertAlmostEqual(offset, 2.0, places=1)
        self.assertGreater(match, .9)


class Whole(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)
        picture = np.full((700, 800, 3), 200, np.uint8)
        picture[100:161, 100:151] = (40, 120, 230)
        cv2.imencode('.png', picture)[1].tofile(self.folder / 'front.png')
        self.job = write_job(self.folder, front_picture='front.png')

    def nearness(self, picture):
        """stands in for the model: nearer on higher rows, with the first piece leaning toward its right side"""
        ys, xs = np.mgrid[0:picture.shape[0], 0:picture.shape[1]]
        found = 10 - ys / 100.0
        found[90:175, 90:160] += (xs[90:175, 90:160] - 125) / 50.0
        return found.astype(np.float32)

    def run_tool(self, estimate=None):
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = facet_depth.main([str(self.job), '--out', str(self.folder / 'out')], estimate or self.nearness)
        return code, text.getvalue()

    def test_pieces_keep_their_traced_depth_and_gain_the_models_tilt(self):
        code, text = self.run_tool()
        self.assertEqual(code, 0, text)
        depth_map = np.load(self.folder / 'out' / 'facet_depth.npy')
        self.assertAlmostEqual(float(np.nanmedian(depth_map[100:160, 100:150])), 0.0, delta=.08)     # nose
        self.assertAlmostEqual(float(np.nanmedian(depth_map[400:460, 400:450])), 1.0, delta=.08)     # ear
        self.assertLess(depth_map[130, 145], depth_map[130, 105] - .02)          # its right side is nearer
        saved = json.loads((self.folder / 'out' / 'facets.json').read_text(encoding='utf-8'))
        self.assertGreaterEqual(len(saved['facets']), 5)
        for name in ('facet_compare.png', 'facet_heightmap.png', 'facet_shaded.png'):
            self.assertTrue((self.folder / 'out' / name).is_file(), name)

    def test_a_piece_no_feature_names_is_placed_by_the_model(self):
        def bumped(picture):
            found = self.nearness(picture)
            found[490:570, 510:580] += 2                       # the model sees the far fur much nearer
            return found
        code, text = self.run_tool(bumped)
        self.assertEqual(code, 0, text)
        depth_map = np.load(self.folder / 'out' / 'facet_depth.npy')
        self.assertLess(float(np.nanmedian(depth_map[505:555, 525:565])), 1.0)     # the side outline said 1.2

    def test_thin_rings_do_not_become_facets(self):
        picture = np.full((200, 200, 3), 200, np.uint8)
        picture[20:180, 20:180] = (40, 120, 230)
        cv2.rectangle(picture, (50, 50), (150, 150), (20, 60, 120), 3)          # a drawn line, not a surface
        owner = np.zeros((200, 200), np.int32)
        owner[20:180, 20:180] = 1
        labels = facet_depth.split_facets(picture, owner)
        self.assertEqual(labels[51, 100], labels[40, 100] if labels[51, 100] == labels[40, 100] else labels[60, 100])
        self.assertLessEqual(len(np.unique(labels[owner == 1])), 2)

    def test_seams_between_pieces_leave_no_holes(self):
        pieces = json.loads((self.folder / 'pieces.json').read_text(encoding='utf-8'))
        pieces['pieces'] += [square('F-a', 'front', 'fur', 300, 600), square('F-b', 'front', 'fur', 356, 600)]
        (self.folder / 'pieces.json').write_text(json.dumps(pieces), encoding='utf-8')
        code, text = self.run_tool()
        self.assertEqual(code, 0, text)
        depth_map = np.load(self.folder / 'out' / 'facet_depth.npy')
        self.assertFalse(np.isnan(depth_map[630, 353]))
        self.assertTrue(np.isnan(depth_map[30, 700]))                            # open background

    def test_a_missing_model_is_named(self):
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = facet_depth.main([str(self.job), '--model', str(self.folder / 'none.onnx')])
        self.assertEqual(code, 1)
        self.assertIn('none.onnx', text.getvalue())


if __name__ == '__main__':
    unittest.main()
