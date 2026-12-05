"""Tests for line_map.py. Run: python -m unittest test_line_map (the depth model is not needed)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

import line_map


class Lines(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)
        picture = np.full((200, 200, 3), 200, np.uint8)
        picture[40:161, 40:100] = (40, 120, 230)
        picture[40:161, 100:161] = (20, 60, 120)
        cv2.imencode('.png', picture)[1].tofile(self.folder / 'front.png')
        self.write(self.piece('F-one', 40, 160))

    @staticmethod
    def piece(piece_id, left, right):
        return {'id': piece_id, 'view': 'front', 'type': 'fur', 'side': 'C',
                'points': [[left, 40], [right, 40], [right, 160], [left, 160]]}

    def write(self, *pieces):
        (self.folder / 'pieces.json').write_text(
            json.dumps({'sizes': {'front': [200, 200]}, 'pieces': list(pieces)}), encoding='utf-8')
        job = {'pieces': 'pieces.json', 'front': 'front', 'side': 'side', 'front_anchor': 'a', 'back_anchor': 'a',
               'features': {'a': {'side': []}}, 'front_picture': 'front.png'}
        self.job = self.folder / 'job.json'
        self.job.write_text(json.dumps(job), encoding='utf-8')

    def kinds(self, shape, *arguments):
        """kinds of the lines inside the creature, for a depth model that answers with shape(x)"""
        def estimate(picture):
            xs = np.tile(np.arange(picture.shape[1], dtype=np.float32), (picture.shape[0], 1))
            return shape(xs).astype(np.float32)
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = line_map.main([str(self.job), '--out', str(self.folder / 'out'), *arguments], estimate)
        self.assertEqual(code, 0, text.getvalue())
        edges = json.loads((self.folder / 'out' / 'front_lines.json').read_text(encoding='utf-8'))['edges']
        return {e['kind'] for e in edges if e['kind'] != 'silhouette'}, edges

    def test_surfaces_leaning_away_from_a_line_make_a_ridge(self):
        found, _ = self.kinds(lambda x: -np.abs(x - 100))
        self.assertEqual(found, {'ridge'})

    def test_surfaces_leaning_into_a_line_make_a_valley(self):
        found, _ = self.kinds(lambda x: np.abs(x - 100))
        self.assertEqual(found, {'valley'})

    def test_a_colour_change_on_one_flat_surface_is_not_geometry(self):
        found, edges = self.kinds(lambda x: x * .5)
        self.assertEqual(found, {'material'})
        self.assertTrue(any(e['kind'] == 'silhouette' for e in edges))

    def test_a_jump_in_depth_is_a_part_edge(self):
        found, _ = self.kinds(lambda x: np.where(x < 100, 0.0, 80.0) + x * .01)
        self.assertEqual(found, {'part'})

    def test_two_traced_pieces_meet_at_a_part_edge(self):
        self.write(self.piece('F-left', 40, 99), self.piece('F-right', 100, 160))
        found, _ = self.kinds(lambda x: x * .5)
        self.assertEqual(found, {'part'})

    def test_both_pictures_are_saved(self):
        self.kinds(lambda x: x * .5)
        self.assertTrue((self.folder / 'out' / 'front_lines.png').is_file())

    def test_a_fresh_creature_folder_works_with_boxes_from_the_part_job(self):
        sheet = np.full((300, 300, 3), 200, np.uint8)
        sheet[50:250, 60:260] = cv2.imdecode(np.fromfile(self.folder / 'front.png', np.uint8), cv2.IMREAD_COLOR)
        cv2.imencode('.png', sheet)[1].tofile(self.folder / 'sheet.png')
        (self.folder / 'parts_job.json').write_text(
            json.dumps({'picture': 'sheet.png', 'views': {'front': {'box': [60, 50, 260, 250]}}}), encoding='utf-8')
        self.job.write_text(json.dumps({'pieces': 'pieces.json', 'front': 'front', 'front_picture': 'sheet.png',
                                        'front_anchor': 'nose', 'back_anchor': 'ear', 'features': {}}),
                            encoding='utf-8')
        found, _ = self.kinds(lambda x: x * .5)
        self.assertEqual(found, {'material'})

    def test_a_whole_sheet_without_a_box_is_refused(self):
        cv2.imencode('.png', np.full((200, 600, 3), 200, np.uint8))[1].tofile(self.folder / 'front.png')
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = line_map.main([str(self.job)], lambda p: np.zeros(p.shape[:2]))
        self.assertEqual(code, 1)
        self.assertIn('boxes', text.getvalue())

    def test_a_view_without_pieces_is_named(self):
        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = line_map.main([str(self.job), '--view', 'back'], lambda p: np.zeros(p.shape[:2]))
        self.assertEqual(code, 1)
        self.assertIn('back', text.getvalue())


class Inked(unittest.TestCase):
    """the whole creature traced from its own drawn lines, with no traced pieces"""

    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.folder = Path(holder.name)
        sheet = np.full((200, 300, 3), 238, np.uint8)
        sheet[40:161, 40:100] = (40, 120, 230)
        sheet[40:161, 100:160] = (30, 90, 200)
        sheet[40:161, 130:160] = (20, 170, 60)
        sheet[40:161, 98:102] = (12, 12, 12)                    # a drawn line
        sheet[50:100, 230:285] = (30, 30, 200)                  # a label that is not the creature
        cv2.imencode('.png', sheet)[1].tofile(self.folder / 'sheet.png')
        self.job = {'front': 'front', 'front_picture': 'sheet.png', 'boxes': {'front': [0, 0, 300, 200]},
                    'ignore': {'front': [[220, 40, 295, 110]]}}

    def run_job(self, **extra):
        path = self.folder / 'job.json'
        path.write_text(json.dumps({**self.job, **extra}), encoding='utf-8')

        def sloping(picture):
            return np.tile(np.arange(picture.shape[1], dtype=np.float32) * .5, (picture.shape[0], 1))

        text = io.StringIO()
        with contextlib.redirect_stdout(text):
            code = line_map.main([str(path), '--inked', '--out', str(self.folder / 'out')], sloping)
        return code, text.getvalue()

    def edges(self, **extra):
        code, text = self.run_job(**extra)
        self.assertEqual(code, 0, text)
        return json.loads((self.folder / 'out' / 'front_lines.json').read_text(encoding='utf-8'))['edges']

    @staticmethod
    def along(edges, column):
        """kinds of the lines that run down this sheet column"""
        found = set()
        for edge in edges:
            xs = np.array(edge['points'])[:, 0] / line_map.UPSCALE
            if np.mean(np.abs(xs - column) < 4) > .8:
                found.add(edge['kind'])
        return found

    def dark_sheet(self):
        """a near-black creature: both fills and the line between them are under the usual line limit"""
        sheet = np.full((200, 300, 3), 238, np.uint8)
        sheet[37:164, 37:163] = (8, 8, 8)                       # the drawn outline round the creature
        sheet[40:161, 40:100] = (30, 28, 34)
        sheet[40:161, 100:160] = (46, 42, 44)
        sheet[40:161, 98:102] = (8, 8, 8)
        cv2.imencode('.png', sheet)[1].tofile(self.folder / 'sheet.png')

    def test_brightening_finds_the_line_between_two_near_black_parts(self):
        self.dark_sheet()
        self.assertEqual(self.along(self.edges(brighten=20), 100), {'part'})

    def test_brightening_can_differ_by_view_and_leaves_pale_pixels_alone(self):
        self.dark_sheet()
        self.assertEqual(self.along(self.edges(brighten={'front': 20}), 100), {'part'})
        picture = np.array([[[238, 236, 240], [200, 120, 40], [8, 8, 8]]], np.uint8)
        made = line_map.brightened(picture, 20)
        self.assertEqual(made[0, :2].tolist(), picture[0, :2].tolist())
        self.assertLess(int(made[0, 2].max()), line_map.BLACK)
        self.assertEqual(picture[0, 2].tolist(), [8, 8, 8])                    # the reference is not changed

    def test_a_brighten_level_out_of_range_fails_with_a_message(self):
        code, text = self.run_job(brighten=80)
        self.assertEqual(code, 1)
        self.assertIn('brighten', text)

    def test_gold_edges_turns_a_brown_groove_on_gold_into_a_part_edge(self):
        sheet = np.full((200, 300, 3), 238, np.uint8)
        sheet[37:164, 37:163] = (8, 8, 8)
        sheet[40:161, 40:160] = (30, 185, 240)                  # gold, blue-green-red
        sheet[40:161, 99:101] = (20, 120, 180)                  # a thin brown groove, too pale to count as ink
        cv2.imencode('.png', sheet)[1].tofile(self.folder / 'sheet.png')
        self.assertNotEqual(self.along(self.edges(), 100), {'part'})    # not one clean edge without the option
        self.assertEqual(self.along(self.edges(gold_edges=True), 100), {'part'})

    def test_hand_lines_are_added_with_their_kind(self):
        edges = self.edges(hand_lines={'front': {'sunk': [[[50, 60], [80, 60]]], 'part': [[[50, 90], [80, 90]]]}})
        hand = {e['kind']: np.array(e['points']) / line_map.UPSCALE for e in edges if e.get('by') == 'hand'}
        self.assertEqual(set(hand), {'valley', 'part'})
        self.assertTrue(np.allclose(hand['valley'][:, 1], 60, atol=1))
        self.assertEqual((round(hand['valley'][:, 0].min()), round(hand['valley'][:, 0].max())), (50, 80))

    def test_an_unknown_hand_line_kind_fails_with_a_message(self):
        code, text = self.run_job(hand_lines={'front': {'wiggly': [[[1, 1], [5, 5]]]}})
        self.assertEqual(code, 1)
        self.assertIn('wiggly', text)

    def test_grid_writes_the_enlarged_box_without_the_depth_model(self):
        path = self.folder / 'job.json'
        path.write_text(json.dumps(self.job), encoding='utf-8')
        with contextlib.redirect_stdout(io.StringIO()):
            code = line_map.main([str(path), '--grid', '20', '30', '120', '90', '--zoom', '5',
                                  '--out', str(self.folder / 'out')])
        self.assertEqual(code, 0)
        made = cv2.imread(str(self.folder / 'out' / 'front_grid.png'))
        self.assertEqual(made.shape[:2], (60 * 5, 100 * 5))

    def test_a_drawn_line_is_a_part_edge(self):
        self.assertEqual(self.along(self.edges(), 100), {'part'})

    def test_a_colour_change_without_a_drawn_line_is_not_geometry(self):
        self.assertEqual(self.along(self.edges(), 130), {'material'})

    def test_the_creature_is_outlined_and_the_ignored_area_left_out(self):
        edges = self.edges()
        self.assertTrue(any(e['kind'] == 'silhouette' for e in edges))
        self.assertLess(max(x for e in edges for x, _ in e['points']) / line_map.UPSCALE, 200)

    def test_a_part_behind_is_outlined_apart_from_the_near_one(self):
        edges = self.edges(behind={'front': [[[130, 30], [175, 30], [175, 175], [130, 175]]]})
        self.assertIn('silhouette', self.along(edges, 130))
        self.assertTrue(any(e['kind'] == 'behind' for e in edges))

    def test_named_parts_report_what_is_still_blank(self):
        code, text = self.run_job(parts={'front': {'left half': [[40, 40], [100, 40], [100, 160], [40, 160]]}})
        self.assertEqual(code, 0, text)
        covered = int(text.split('parts cover ')[1].split('%')[0])
        self.assertTrue(40 <= covered <= 60, text)
        self.assertTrue((self.folder / 'out' / 'front_parts.png').is_file())

    def test_a_part_named_for_one_side_is_mirrored(self):
        code, text = self.run_job(centre={'front': 100},
                                  parts={'front': {'half L': [[40, 40], [100, 40], [100, 160], [40, 160]]}})
        self.assertEqual(code, 0, text)
        self.assertGreater(int(text.split('parts cover ')[1].split('%')[0]), 95, text)

    def test_a_part_traced_a_little_inside_reaches_the_drawn_edge(self):
        code, text = self.run_job(parts={'front': {'all': [[45, 45], [155, 45], [155, 155], [45, 155]]}})
        self.assertEqual(code, 0, text)
        self.assertGreaterEqual(int(text.split('parts cover ')[1].split('%')[0]), 99, text)

    def test_a_painted_highlight_is_filled_but_a_real_gap_stays_open(self):
        picture = np.full((100, 200, 3), 238, np.uint8)
        picture[10:90, 10:190] = (40, 120, 230)
        picture[30:50, 40:60] = (222, 252, 236)                 # a pale highlight taken for backdrop
        picture[30:50, 120:140] = 238                           # a gap you can see through
        mask = np.zeros(picture.shape[:2], bool)
        mask[10:90, 10:190] = True
        mask[30:50, 40:60] = mask[30:50, 120:140] = False
        filled = line_map.fill_painted_holes(picture, mask)
        self.assertTrue(filled[40, 50])
        self.assertFalse(filled[40, 130])
        self.assertFalse(filled[5, 5])

    def test_the_outer_edge_is_drawn_on_the_creature_on_every_side(self):
        labels = np.zeros((40, 40), np.int32)
        labels[10:30, 10:30] = 1
        edges = line_map.sort_borders(line_map.borders(labels, np.zeros((2, 3))), np.array([0, 1]), 40)
        spots = np.array(edges[0]['points'])
        self.assertEqual(edges[0]['kind'], 'silhouette')
        self.assertTrue((labels[spots[:, 1], spots[:, 0]] > 0).all())                # right and bottom too
        self.assertEqual((spots.min(axis=0).tolist(), spots.max(axis=0).tolist()), ([10, 10], [29, 29]))

    def test_a_box_in_whole_numbers_written_as_decimals_works(self):
        self.job['boxes'] = {'front': [0.0, 0.0, 300.0, 200.0]}
        self.job['ignore'] = {'front': [[220.0, 40.0, 295.0, 110.0]]}
        self.assertEqual(self.along(self.edges(), 100), {'part'})

    def test_a_box_past_the_sheet_fails_with_a_message(self):
        self.job['boxes'] = {'front': [-10, 0, 300, 200]}
        code, text = self.run_job()
        self.assertEqual(code, 1)
        self.assertIn('does not fit', text)

    def test_the_view_needs_a_box(self):
        self.job['boxes'] = {}
        code, text = self.run_job()
        self.assertEqual(code, 1)
        self.assertIn('boxes', text)


if __name__ == '__main__':
    unittest.main()
