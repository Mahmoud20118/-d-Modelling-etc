"""Tests for part_trace.py on a drawn picture with two known shapes. Run: python test_part_trace.py"""
import json
import struct
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

import facet_trace
import part_trace
import parts_map

LEAF = np.int32([[40, 60], [120, 30], [200, 70], [130, 110]])
SCALE = part_trace.LONG_SIDE / 260


def fake_glb(path: Path, names: list) -> None:
    document = json.dumps({'nodes': [{'name': n, 'mesh': 0} for n in names]}).encode()
    document += b' ' * (-len(document) % 4)
    path.write_bytes(b'glTF' + struct.pack('<IIII', 2, 20 + len(document), len(document), 0x4E4F534A) + document)


def stroke(points: list) -> list:
    return [[int(x * SCALE), int(y * SCALE)] for x, y in points]


class PartTraceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        picture = np.full((200, 260, 3), 214, np.uint8)
        cv2.fillPoly(picture, [LEAF], (40, 110, 220))
        cv2.fillPoly(picture, [LEAF + np.int32([20, 80])], (150, 200, 180))
        part_trace.save(self.folder / 'sheet.png', picture)
        job = {'picture': 'sheet.png', 'views': {'group': {'box': [0, 0, 260, 200], 'pieces': [
            ['orange', stroke([(70, 63), (170, 70)])], ['cream', stroke([(90, 143), (190, 150)])]]}},
            'smooth': ['orange', 'cream']}            # two big flat shapes, drawn smooth
        (self.folder / 'job.json').write_text(json.dumps(job), encoding='utf-8')
        self.job = part_trace.load_job(self.folder / 'job.json')

    def pieces(self) -> list:
        return json.loads((self.folder / 'pieces.json').read_text(encoding='utf-8'))['pieces']

    def test_each_stroke_gives_one_snug_outline(self) -> None:
        self.assertEqual(part_trace.trace(self.job), 0)
        pieces = self.pieces()
        self.assertEqual([p['id'] for p in pieces], ['group-orange-01', 'group-cream-01'])
        for piece, offset in zip(pieces, ([0, 0], [20, 80])):
            self.assertLessEqual(len(piece['points']), 40)
            self.assertEqual(piece['edge'], 'snapped')
            wanted = cv2.contourArea(np.float32((LEAF + np.int32(offset)) * SCALE))
            self.assertAlmostEqual(cv2.contourArea(np.int32(piece['points'])) / wanted, 1.0, delta=.1)

    def test_a_loose_hand_outline_snaps_to_the_real_edges(self) -> None:
        loose = [[10, 20], [230, 20], [230, 125], [10, 125]]          # far bigger than the leaf inside it
        self.job['views']['group']['pieces'][0] = ['orange', stroke(loose), 'poly']
        self.assertEqual(part_trace.trace(self.job), 0)
        orange = self.pieces()[0]
        wanted = cv2.contourArea(np.float32(LEAF * SCALE))
        self.assertAlmostEqual(cv2.contourArea(np.int32(orange['points'])) / wanted, 1.0, delta=.1)

    def test_the_old_method_is_kept_behind_snap_false(self) -> None:
        self.job['snap'] = False
        self.assertEqual(part_trace.trace(self.job), 0)
        self.assertTrue(all(len(p['points']) <= 10 for p in self.pieces()))


    def test_gate_fails_when_a_piece_is_missing(self) -> None:
        part_trace.trace(self.job)
        fake_glb(self.folder / 'half.glb', ['group-orange-01'])
        fake_glb(self.folder / 'full.glb', ['group-orange-01', 'group-cream-01 L'])
        self.assertEqual(part_trace.gate(self.job, self.folder / 'half.glb'), 1)
        self.assertEqual(part_trace.gate(self.job, self.folder / 'full.glb'), 0)

    def test_gate_accepts_a_skip_with_a_reason(self) -> None:
        part_trace.trace(self.job)
        fake_glb(self.folder / 'half.glb', ['group-orange-01'])
        self.job['skip'] = {'group-cream-01': 'hidden under the saddle'}
        self.assertEqual(part_trace.gate(self.job, self.folder / 'half.glb'), 0)

    def test_a_view_without_pieces_is_still_traced_whole(self) -> None:
        self.job['views']['empty'] = {'box': [0, 0, 260, 200]}
        self.job['smooth'] += ['orange feather', 'pale plate']
        self.assertEqual(part_trace.trace(self.job), 0)
        self.assertTrue(any(p['view'] == 'empty' for p in self.pieces()))

    def test_a_box_past_the_picture_is_refused(self) -> None:
        self.job['views']['group']['box'] = [-20, 0, 260, 200]
        with self.assertRaises(SystemExit) as stop:
            part_trace.enlarged(self.job, 'group')
        self.assertIn('not inside', str(stop.exception))

    def test_a_missing_picture_is_a_clear_stop(self) -> None:
        (self.folder / 'sheet.png').unlink()
        with self.assertRaises(SystemExit) as stop:
            part_trace.enlarged(self.job, 'group')
        self.assertIn('cannot open', str(stop.exception))


class CoverageTest(unittest.TestCase):
    """an unmarked plate must never pass quietly"""

    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp())
        picture = np.full((200, 260, 3), 214, np.uint8)
        cv2.fillPoly(picture, [LEAF], (40, 110, 220))
        cv2.rectangle(picture, (40, 130), (200, 185), (60, 58, 62), -1)       # a dark body plate, unmarked
        part_trace.save(self.folder / 'sheet.png', picture)
        job = {'picture': 'sheet.png', 'views': {'body': {'box': [0, 0, 260, 200], 'pieces': [
            ['orange', stroke([(70, 63), (170, 70)])]]}}, 'smooth': ['orange', 'dark plate']}
        (self.folder / 'job.json').write_text(json.dumps(job), encoding='utf-8')
        self.job = part_trace.load_job(self.folder / 'job.json')

    def test_untraced_body_fails_without_fill(self) -> None:
        self.job['fill'] = False
        self.assertEqual(part_trace.trace(self.job), 1)

    def test_a_covered_area_traced_as_one_big_piece_fails(self) -> None:
        self.job['smooth'] = ['orange']                 # the dark plate is now covered (feathers, scales)
        self.assertEqual(part_trace.trace(self.job), 1)
        pieces = json.loads((self.folder / 'pieces.json').read_text(encoding='utf-8'))['pieces']
        self.assertEqual({p['type']: p['surface'] for p in pieces}, {'orange': 'smooth', 'dark plate': 'covered'})

    def test_fill_traces_every_unmarked_plate(self) -> None:
        self.assertEqual(part_trace.trace(self.job), 0)
        pieces = json.loads((self.folder / 'pieces.json').read_text(encoding='utf-8'))['pieces']
        self.assertEqual(sorted(p['type'] for p in pieces), ['dark plate', 'orange'])


class AuditAndStackingTest(unittest.TestCase):
    def test_crossing_and_loose_outlines_are_failures(self) -> None:
        creature = np.zeros((100, 100), np.uint8)
        creature[10:90, 10:90] = 255
        a, b = np.zeros_like(creature), np.zeros_like(creature)
        a[10:90, 10:50], b[10:90, 50:90] = 255, 255
        snug = [np.int32([[10, 10], [49, 10], [49, 89], [10, 89]]), np.int32([[50, 10], [89, 10], [89, 89], [50, 89]])]
        self.assertEqual(facet_trace.audit('t', creature, [a, b], snug), [])
        crossing = [np.int32([[10, 10], [80, 10], [80, 89], [10, 89]]), snug[1]]
        found = ' '.join(facet_trace.audit('t', creature, [a, b], crossing))
        self.assertIn('loose', found)
        self.assertIn('crosses', found)

    def test_the_shaded_piece_lies_underneath(self) -> None:
        picture = np.full((120, 200, 3), 214, np.uint8)
        cv2.rectangle(picture, (20, 20), (100, 100), (90, 150, 230), -1)          # lower piece
        cv2.rectangle(picture, (88, 20), (100, 100), (45, 75, 115), -1)           # shaded where the upper one lies
        cv2.rectangle(picture, (101, 20), (180, 100), (60, 200, 240), -1)         # upper piece
        lower, upper = np.zeros(picture.shape[:2], np.uint8), np.zeros(picture.shape[:2], np.uint8)
        lower[20:101, 20:101], upper[20:101, 101:181] = 255, 255
        layer, over = facet_trace.stacking([lower, upper], picture)
        self.assertEqual(layer, [0, 1])
        self.assertEqual(over, [set(), {0}])


class PartsMapTest(unittest.TestCase):
    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp()) / 'dossier été x'          # spaces and non-ASCII
        self.folder.mkdir()
        picture = np.full((120, 150, 3), 214, np.uint8)
        cv2.fillPoly(picture, [LEAF // 2 + np.int32([20, 20])], (40, 110, 220))
        self.picture = self.folder / 'sheet.webp'
        cv2.imencode('.webp', picture, [cv2.IMWRITE_WEBP_QUALITY, 101])[1].tofile(self.picture)

    def test_a_non_ascii_path_and_a_blank_view_both_work(self) -> None:
        parts_map.main([str(self.picture), str(self.folder / 'out'), 'leaf=0,0,150,120', 'blank=0,100,40,120'])
        leaf = json.loads((self.folder / 'out' / 'leaf_parts.json').read_text(encoding='utf-8'))['parts']
        blank = json.loads((self.folder / 'out' / 'blank_parts.json').read_text(encoding='utf-8'))['parts']
        self.assertEqual(len(leaf), 1)
        self.assertEqual(blank, [])
        self.assertTrue((self.folder / 'out' / 'leaf_parts.png').is_file())

    def test_a_box_past_the_picture_is_refused(self) -> None:
        with self.assertRaises(SystemExit):
            parts_map.part_map(str(self.picture), (100, 0, 200, 120))


if __name__ == '__main__':
    unittest.main()
