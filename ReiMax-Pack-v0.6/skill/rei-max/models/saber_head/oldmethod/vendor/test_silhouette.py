"""Tests for the backdrop silhouette: dark parts on a dark backdrop are body, backdrop-coloured gaps stay open.

python test_silhouette.py      (system Python with OpenCV)
"""
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

import silhouette
import trace_set

BACKDROP = (38, 28, 25)        # near-black navy, as on the Shadow Wolf sheet (BGR)
NAVY = (47, 34, 31)            # dark fur 8 Lab steps from the backdrop: the old finder dropped it as holes
WHITE = (235, 228, 230)


def dark_creature(up: int = trace_set.UP) -> np.ndarray:
    """a pale body with a dark navy saddle, a real see-through gap and two legs, at 4x size"""
    picture = np.full((240, 320, 3), BACKDROP, np.uint8)
    cv2.rectangle(picture, (60, 60), (260, 150), WHITE, -1)            # torso
    for k in range(4):                                                  # dark fur stripes inside the body
        cv2.rectangle(picture, (75 + k * 36, 72), (100 + k * 36, 135), NAVY, -1)
    cv2.rectangle(picture, (225, 95), (245, 130), BACKDROP, -1)        # see-through hole in the body
    cv2.rectangle(picture, (70, 150), (100, 230), WHITE, -1)           # legs
    cv2.rectangle(picture, (220, 150), (250, 230), WHITE, -1)
    return cv2.resize(picture, None, fx=up, fy=up, interpolation=cv2.INTER_NEAREST)


class FillEnclosed(unittest.TestCase):
    def test_dark_hole_filled_backdrop_hole_kept(self):
        mask = np.zeros((50, 50), np.uint8)
        mask[5:45, 5:45] = 255
        mask[10:20, 10:20] = 0          # dark fur dropped by the edge finder
        mask[30:40, 30:40] = 0          # true see-through gap
        away = np.zeros((50, 50))
        away[10:20, 10:20] = 7.0
        away[30:40, 30:40] = 1.2
        out = silhouette.fill_enclosed(mask, away, 3.0)
        self.assertTrue((out[10:20, 10:20] == 255).all())
        self.assertTrue((out[30:40, 30:40] == 0).all())

    def test_hole_touching_edge_kept(self):
        mask = np.full((20, 20), 255, np.uint8)
        mask[:, :5] = 0
        out = silhouette.fill_enclosed(mask, np.full((20, 20), 9.0), 3.0)
        self.assertTrue((out[:, :5] == 0).all())


class ByBackdrop(unittest.TestCase):
    def test_dark_saddle_is_body(self):
        mask = trace_set.by_backdrop(dark_creature())
        u = trace_set.UP
        for k in range(4):
            self.assertEqual(mask[100 * u, (87 + k * 36) * u], 255, f'dark stripe {k} dropped as a hole')
        self.assertEqual(mask[112 * u, 235 * u], 0, 'see-through gap filled')
        self.assertEqual(mask[200 * u, 160 * u], 0, 'gap between the legs filled')
        self.assertEqual(mask[200 * u, 85 * u], 255, 'leg lost')
        self.assertEqual(mask.shape, dark_creature().shape[:2])

    def test_small_picture_keeps_size(self):
        picture = dark_creature(1)
        self.assertEqual(trace_set.by_backdrop(picture).shape, picture.shape[:2])


class Reading(unittest.TestCase):
    def test_non_ascii_path_and_bad_box(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'wölf sheet.png'
            cv2.imencode('.png', dark_creature(1))[1].tofile(str(path))
            self.assertEqual(silhouette.read(str(path)).shape, (240, 320, 3))
            with self.assertRaises(ValueError):
                silhouette.foreground(str(path), (400, 400, 500, 500))
            with self.assertRaises(FileNotFoundError):
                silhouette.read(str(Path(folder) / 'missing.png'))


if __name__ == '__main__':
    unittest.main()
