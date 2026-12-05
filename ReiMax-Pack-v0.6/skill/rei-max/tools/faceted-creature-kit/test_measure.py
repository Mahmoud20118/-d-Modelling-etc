"""Tests for measure.py. Run: python -m unittest test_measure (no Blender needed)."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

import measure
import studio

BODY = (100, 40, 300, 120)                    # left, top, right, bottom
LEGS = ((120, 120, 160, 280), (240, 120, 280, 280))


def shape(boxes, size=(400, 340)):
    mask = np.zeros((size[1], size[0]), bool)
    for left, top, right, bottom in boxes:
        mask[top:bottom, left:right] = True
    return mask


def corners(box):
    left, top, right, bottom = box
    return np.int32([[left, top], [right, top], [right, bottom], [left, bottom]])


class Outlines(unittest.TestCase):
    def setUp(self):
        self.reference = shape((BODY, *LEGS))

    def test_a_copy_at_another_size_and_place_matches(self):
        moved = [(a * 2 + 30, b * 2 + 10, c * 2 + 30, d * 2 + 10) for a, b, c, d in (BODY, *LEGS)]
        placed = measure.align(self.reference, shape(moved, (800, 680)))
        self.assertGreater(measure.overlap(self.reference, placed), .97)

    def test_thinner_legs_show_in_the_lower_bands_only(self):
        thin = shape((BODY, (130, 120, 150, 280), (250, 120, 270, 280)))
        found = measure.width_bands(self.reference, measure.align(self.reference, thin), 6)
        self.assertTrue(all(b['change'] < -40 for b in found if b['top'] >= 120), found)
        self.assertTrue(all(abs(b['change']) < 5 for b in found if b['bottom'] <= 120), found)

    def test_each_part_reports_what_is_missing_and_what_spills_over(self):
        parts = {'body': corners(BODY), 'left leg': corners(LEGS[0]), 'right leg': corners(LEGS[1])}
        model = shape((BODY, LEGS[0], (240, 120, 260, 280), (300, 60, 330, 100)))
        rows = {r['part']: r for r in measure.part_fit(self.reference, measure.align(self.reference, model), parts)}
        self.assertAlmostEqual(rows['right leg']['missing'], 50, delta=4)
        self.assertLess(rows['left leg']['missing'], 4)
        self.assertGreater(rows['body']['spill'], 5)


class WholeRun(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)
        picture = np.full((340, 400, 3), 240, np.uint8)
        picture[shape((BODY, *LEGS))] = (30, 90, 160)
        studio.write_picture(self.folder / 'ref/side.png', picture)
        render = np.zeros((340, 400, 4), np.uint8)
        render[shape((BODY, LEGS[0], (240, 120, 260, 280)))] = (120, 120, 120, 255)
        studio.write_picture(self.folder / 'out/flat/side.png', render)
        parts = {name: corners(box).tolist() for name, box in (('body', BODY), ('right leg', LEGS[1]))}
        (self.folder / 'job.json').write_text(
            json.dumps({'boxes': {'side': [0, 0, 400, 340]}, 'parts': {'side': parts}}), encoding='utf-8')

    def test_it_names_the_part_that_differs_and_saves_the_picture(self):
        lines = measure.run(self.folder / 'out', self.folder / 'ref', self.folder / 'job.json')
        self.assertTrue(any('right leg' in line and 'missing' in line for line in lines), lines)
        self.assertTrue((self.folder / 'out/measure.png').is_file())
        saved = json.loads((self.folder / 'out/measure.json').read_text(encoding='utf-8'))
        self.assertIn('side', saved)

    def test_a_skipped_part_is_not_judged(self):
        lines = measure.run(self.folder / 'out', self.folder / 'ref', self.folder / 'job.json', skip=['right leg'])
        self.assertFalse(any('right leg' in line for line in lines), lines)

    def test_one_side_of_a_mirrored_part_can_be_skipped_by_its_full_name(self):
        job = json.loads((self.folder / 'job.json').read_text(encoding='utf-8'))
        job['parts']['side'] = {'leg L': corners(LEGS[0]).tolist()}
        job['centre'] = {'side': 200}                           # mirrors "leg L" onto the right leg
        (self.folder / 'job.json').write_text(json.dumps(job), encoding='utf-8')
        lines = measure.run(self.folder / 'out', self.folder / 'ref', self.folder / 'job.json')
        self.assertTrue(any('leg R' in line and 'missing' in line for line in lines), lines)
        lines = measure.run(self.folder / 'out', self.folder / 'ref', self.folder / 'job.json', skip=['leg R'])
        self.assertFalse(any('leg R' in line for line in lines), lines)

    def test_a_reference_saved_larger_than_its_box_still_names_the_part(self):
        picture = np.full((680, 800, 3), 240, np.uint8)
        picture[shape([(a * 2, b * 2, c * 2, d * 2) for a, b, c, d in (BODY, *LEGS)], (800, 680))] = (30, 90, 160)
        studio.write_picture(self.folder / 'ref/side.png', picture)
        lines = measure.run(self.folder / 'out', self.folder / 'ref', self.folder / 'job.json')
        self.assertTrue(any('right leg' in line and 'missing' in line for line in lines), lines)
        self.assertFalse(any(line.startswith('  body') for line in lines), lines)

    def test_a_reference_of_another_shape_says_the_parts_are_not_named(self):
        picture = np.full((340, 400, 3), 240, np.uint8)
        picture[shape((BODY, *LEGS))] = (30, 90, 160)
        studio.write_picture(self.folder / 'ref/side.png', picture[:, 50:350])     # cut tighter than the box
        lines = measure.run(self.folder / 'out', self.folder / 'ref', self.folder / 'job.json')
        self.assertTrue(any('parts not named' in line for line in lines), lines)


if __name__ == '__main__':
    unittest.main()
