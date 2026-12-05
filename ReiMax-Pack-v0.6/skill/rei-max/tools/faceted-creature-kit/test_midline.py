"""Tests for midline.py. Run: python -m unittest test_midline"""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

import midline

CENTRE = 137          # the drawn creature mirrors around this column of its box, not the box middle (150)


class Midline(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)
        sheet = np.full((300, 500, 3), 215, np.uint8)
        for left, top, right, bottom in ((-60, 60, 60, 200), (-30, 30, 30, 60), (-55, 200, -25, 260),
                                         (25, 200, 55, 260)):
            cv2.rectangle(sheet, (100 + CENTRE + left, top), (100 + CENTRE + right, bottom), (30, 110, 220), -1)
        cv2.imencode('.png', sheet)[1].tofile(self.folder / 'sheet.png')
        job = {'picture': 'sheet.png', 'views': {'front': {'box': [100, 0, 400, 290]},
                                                  'side': {'box': [0, 0, 90, 290]}}}
        self.job = self.folder / 'job.json'
        self.job.write_text(json.dumps(job), encoding='utf-8')

    def run_tool(self, *arguments):
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = midline.main([str(a) for a in arguments])
        return code, text.getvalue()

    def test_finds_the_true_centre_of_the_front_view(self):
        code, text = self.run_tool(self.job)
        self.assertEqual(code, 0, text)
        found = json.loads((self.folder / 'midline.json').read_text(encoding='utf-8'))
        self.assertAlmostEqual(found['front']['sheet_x'], 100 + CENTRE, delta=1)
        self.assertAlmostEqual(found['front']['crop4_x'], CENTRE * 4, delta=4)
        self.assertGreater(found['front']['match'], .95)
        self.assertNotIn('side', found)                       # a side view has no mirror line

    def test_a_grid_drawn_on_the_backdrop_does_not_fool_it(self):
        sheet = cv2.imdecode(np.fromfile(self.folder / 'sheet.png', np.uint8), cv2.IMREAD_COLOR)
        backdrop = (sheet == 215).all(axis=2)
        for x in range(0, 500, 23):
            sheet[:, x][backdrop[:, x]] = (200, 170, 170)
        for y in range(0, 300, 23):
            sheet[y][backdrop[y]] = (170, 170, 215)
        cv2.imencode('.png', sheet)[1].tofile(self.folder / 'sheet.png')
        code, text = self.run_tool(self.job)
        self.assertEqual(code, 0, text)
        found = json.loads((self.folder / 'midline.json').read_text(encoding='utf-8'))
        self.assertAlmostEqual(found['front']['sheet_x'], 100 + CENTRE, delta=2)

    def test_a_creature_that_cannot_be_separated_is_reported_not_guessed(self):
        cv2.imencode('.png', np.full((300, 500, 3), 215, np.uint8))[1].tofile(self.folder / 'sheet.png')
        code, text = self.run_tool(self.job)
        self.assertEqual(code, 1, text)
        self.assertIn('could not', text)

    def test_a_creature_centred_in_its_box_is_zero_off_the_middle(self):
        job = json.loads(self.job.read_text(encoding='utf-8'))
        job['views']['front']['box'] = [100 + CENTRE - 150, 0, 100 + CENTRE + 151, 290]     # 301 wide, middle pixel 150
        self.job.write_text(json.dumps(job), encoding='utf-8')
        code, text = self.run_tool(self.job)
        self.assertEqual(code, 0, text)
        found = json.loads((self.folder / 'midline.json').read_text(encoding='utf-8'))
        self.assertEqual(found['front']['off_box_middle'], 0)

    def test_a_box_past_the_picture_is_reported_not_stretched(self):
        job = json.loads(self.job.read_text(encoding='utf-8'))
        job['views']['front']['box'] = [100, 0, 560, 290]
        self.job.write_text(json.dumps(job), encoding='utf-8')
        code, text = self.run_tool(self.job)
        self.assertEqual(code, 1, text)
        self.assertIn('not inside', text)

    def test_a_missing_picture_is_reported(self):
        (self.folder / 'sheet.png').unlink()
        code, text = self.run_tool(self.job)
        self.assertEqual(code, 1, text)
        self.assertIn('cannot open', text)

    def test_a_view_that_is_not_there_is_named(self):
        code, text = self.run_tool(self.job, '--views', 'back')
        self.assertEqual(code, 1)
        self.assertIn('back', text)


if __name__ == '__main__':
    unittest.main()
