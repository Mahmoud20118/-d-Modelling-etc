"""Tests for step 1's self-checks: every failure found on the Sabretooth (2026-12-01) must fail the run.

  python -m unittest test_step1
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

import facet_trace
import part_trace
import step1

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'fast-tracer'))
import fast_trace  # noqa: E402

BACKDROP = (213, 213, 214)
WHITE = (253, 253, 253)
ORANGE, BROWN, CREAM, RED, INK = (40, 110, 220), (30, 60, 110), (170, 215, 235), (40, 40, 170), (20, 20, 20)
GAP = (199, 199, 201)              # backdrop darkened near the floor (the Sabretooth's 199,199,201)
SHADOW = (150, 150, 150)


def creature(sheet: np.ndarray, x: int, legs: bool = True) -> None:
    """a body, a crown of three fur locks with ink outlines, two legs, a floor shadow and a dark gap"""
    cv2.rectangle(sheet, (x, 40), (x + 140, 100), ORANGE, -1)
    for i, colour in enumerate((RED, CREAM, RED)):
        tip = np.int32([[x + 10 + 40 * i, 40], [x + 30 + 40 * i, 14], [x + 50 + 40 * i, 40]])
        cv2.fillPoly(sheet, [tip], colour)
        cv2.polylines(sheet, [tip], True, INK, 1)
    if legs:
        cv2.rectangle(sheet, (x + 22, 100), (x + 118, 124), GAP, -1)
        cv2.rectangle(sheet, (x + 5, 100), (x + 22, 124), BROWN, -1)
        cv2.rectangle(sheet, (x + 118, 100), (x + 135, 124), BROWN, -1)
        cv2.rectangle(sheet, (x - 2, 125), (x + 142, 128), SHADOW, -1)


def sheet_picture() -> np.ndarray:
    sheet = np.full((140, 420, 3), BACKDROP, np.uint8)
    sheet[1:4] = WHITE                                              # the sheet's frame line
    cv2.rectangle(sheet, (6, 30), (40, 90), (40, 20, 90), -1)       # a title card
    creature(sheet, 70)
    creature(sheet, 260)
    return sheet


def parts_file(folder: Path, view: str, x: int) -> None:
    parts = {'body': [[x, 40], [x + 140, 40], [x + 140, 100], [x, 100]],
             'leg L': [[x + 5, 100], [x + 22, 100], [x + 22, 124], [x + 5, 124]],
             'leg R': [[x + 118, 100], [x + 135, 100], [x + 135, 124], [x + 118, 124]],
             'crown fur': [[x + 5, 41], [x + 30, 10], [x + 135, 10], [x + 135, 41]]}
    (folder / f'{view}_parts.json').write_text(json.dumps({'origin': [0, 0], 'zoom': 1, 'parts': parts}),
                                               encoding='utf-8')


def make_job(folder: Path, **change) -> dict:
    part_trace.save(folder / 'sheet.png', sheet_picture())
    parts_file(folder, 'side', 70)
    parts_file(folder, 'side_r', 260)
    job = {'picture': 'sheet.png', 'layout': [None, 'side', 'side_r'], 'parts': '{view}_parts.json',
           'fur': ['crown fur'], 'rename': {}, 'smooth': [], 'out': 'out'} | change
    (folder / 'step1.json').write_text(json.dumps(job), encoding='utf-8')
    return job


def quiet(call, *args):
    """(result or SystemExit code, printed text) of a call"""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            result = call(*args)
        except SystemExit as stop:
            result = stop.code
    return result, out.getvalue()


class ViewBoxTest(unittest.TestCase):
    """(c) pad top and sides, never into a floor shadow or a frame line; (d) clip to the sheet"""

    def setUp(self) -> None:
        self.sheet = sheet_picture()

    def test_boxes_are_found_from_the_backdrop(self) -> None:
        boxes = step1.find_boxes(self.sheet)
        self.assertEqual(len(boxes), 3)                             # title card + two figures
        title, side, side_r = boxes
        self.assertGreater(side[1], 3)                              # below the frame line (rows 1-3)
        self.assertLessEqual(side[1], 14)                           # ...but above the fur tips (row 14)
        self.assertEqual(side[3], 125)                              # stops at the feet, not in the shadow
        self.assertLessEqual(side[0], 68)                           # padded beside the shadow-free figure
        self.assertEqual(step1.box_problems('side', self.sheet, side), [])

    def test_a_tight_top_cutting_through_fur_fails(self) -> None:
        found = ' '.join(step1.box_problems('side', self.sheet, [66, 20, 214, 125]))
        self.assertIn('cuts through the figure at its top edge', found)

    def test_a_box_holding_the_frame_line_fails(self) -> None:
        found = ' '.join(step1.box_problems('side', self.sheet, [66, 0, 214, 125]))
        self.assertIn('frame line', found)

    def test_a_box_past_the_sheet_is_clipped(self) -> None:
        notes = []
        self.assertEqual(step1.clip_box([400, 5, 421, 140], (420, 140), 'head', notes), [400, 5, 420, 140])
        self.assertIn('clipped', notes[0])

    def test_a_malformed_box_explains_itself(self) -> None:
        code, text = quiet(step1.clip_box, [1, 2, 3], (420, 140), 'head', [])
        self.assertEqual(code, 2)
        self.assertIn('expected', text)
        self.assertIn('example', text)


class WalledBackdropTest(unittest.TestCase):
    """(c) a floor-shadow band walls off the backdrop between the legs: never traced as body"""

    def setUp(self) -> None:
        sheet = sheet_picture()
        self.picture = cv2.resize(sheet[8:134, 64:216], None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)
        self.pieces = [('body', [[24, 128], [584, 128], [584, 368], [24, 368]], True)]

    def test_the_walled_off_gap_is_left_out(self) -> None:
        report = {}
        found, problems = quiet(facet_trace.trace_view, 'v', self.picture, self.pieces, True, None,
                                facet_trace.SMOOTH + ('body',), None, True, report)[0]
        self.assertFalse(any('walled off' in p for p in problems), problems)
        self.assertTrue(any('walled-off backdrop' in note for note in report['fixed']))
        self.assertFalse(any(facet_trace.enclosed_backdrop(p['colour'], np.float32(BACKDROP)) for p in found))

    def test_without_the_fix_the_check_fails_the_trace(self) -> None:
        keep = facet_trace.backdrop_faces
        facet_trace.backdrop_faces = lambda *a: []
        try:
            _, problems = quiet(facet_trace.trace_view, 'v', self.picture, self.pieces, True, None,
                                facet_trace.SMOOTH + ('body',))[0]
        finally:
            facet_trace.backdrop_faces = keep
        self.assertTrue(any('walled off' in p for p in problems), problems)


class FramePieceTest(unittest.TestCase):
    def test_a_frame_line_traced_as_body_fails(self) -> None:
        picture = np.full((300, 400, 3), BACKDROP, np.uint8)
        picture[0:12] = WHITE
        cv2.rectangle(picture, (100, 80), (300, 250), ORANGE, -1)
        pieces = [('body', [[100, 80], [300, 80], [300, 250], [100, 250]], True)]
        _, problems = quiet(facet_trace.trace_view, 'v', picture, pieces, True, None,
                            facet_trace.SMOOTH + ('body',))[0]
        self.assertTrue(any('frame or rule line' in p for p in problems), problems)


class SmoothNameTest(unittest.TestCase):
    """(e) the renamed-type trap: smooth names match whole names, never part of a longer one"""

    def test_chest_does_not_make_chest_tuft_smooth(self) -> None:
        self.assertEqual(facet_trace.surface('chest tuft', ('chest',)), 'covered')
        self.assertEqual(facet_trace.surface('chest', ('chest',)), 'smooth')

    def test_side_tags_and_kit_words_still_match(self) -> None:
        self.assertEqual(facet_trace.surface('fang L', ('fang L',)), 'smooth')
        self.assertEqual(facet_trace.surface('shoulder L', ('shoulder',)), 'smooth')
        self.assertEqual(facet_trace.surface('front claws', facet_trace.SMOOTH), 'smooth')
        self.assertEqual(facet_trace.surface('headband', facet_trace.SMOOTH), 'covered')

    def test_a_partial_smooth_name_fails(self) -> None:
        found = facet_trace.smooth_name_problems('v', ['chest tuft', 'body'], ('chest', 'body'))
        self.assertEqual(len(found), 1)
        self.assertIn('chest tuft', found[0])


class AutoFixTest(unittest.TestCase):
    """loose or crossing lock outlines are redrawn on their pixel edges without hand work"""

    def test_a_loose_outline_is_redrawn(self) -> None:
        creature = np.zeros((120, 120), np.uint8)
        comb = np.zeros_like(creature)
        for x in range(20, 100, 12):
            comb[20:100, x:x + 5] = 255
        comb[90:100, 20:97] = 255
        creature[comb > 0] = 255
        masks = [facet_trace.Mask(0, 0, comb, comb.shape)]
        shapes = [(np.int32([[20, 20], [96, 20], [96, 99], [20, 99]]), 0.0)]     # a box round the comb
        self.assertTrue(facet_trace.audit('t', creature, masks, [shapes[0][0]]))
        notes = facet_trace._settle('t', creature, masks, ['fur red'], [True], shapes)
        self.assertEqual(facet_trace.audit('t', creature, masks, [shapes[0][0]]), [])
        self.assertIn('auto-fix', notes[-1])


class SameAnswerTest(unittest.TestCase):
    """the speed-ups give the same numbers as the plain all-pairs work they replace"""

    def test_pairs_match_the_plain_count(self) -> None:
        labels = np.random.default_rng(3).integers(0, 40, (60, 70))
        found = []
        for a, b in ((labels[:, :-1], labels[:, 1:]), (labels[:-1], labels[1:])):
            keep = (a != b) & (a > 1) & (b > 1)
            found.append(np.stack([np.minimum(a[keep], b[keep]), np.maximum(a[keep], b[keep])], axis=1))
        pairs, counts = np.unique(np.concatenate(found), axis=0, return_counts=True)
        self.assertTrue(np.array_equal(facet_trace._pairs(labels), np.column_stack([pairs, counts])))

    def test_grid_crossing_matches_all_pairs(self) -> None:
        rng = np.random.default_rng(5)
        outlines = []
        for _ in range(60):
            x, y = rng.integers(0, 400, 2)
            w, h = rng.integers(10, 90, 2)
            outlines.append(np.int32([[x, y], [x + w, y], [x + w, y + h], [x, y + h]]))
        drawn = []
        for points in outlines:
            left, top = points.min(axis=0) - 1
            shape = np.zeros((points[:, 1].max() - top + 2, points[:, 0].max() - left + 2), np.uint8)
            cv2.fillPoly(shape, [points - (left, top)], 255)
            drawn.append((int(top), int(left), shape > 0))
        grid = facet_trace._crossings('t', drawn, outlines)
        keep = facet_trace.CELL
        facet_trace.CELL = 10 ** 6                                   # one cell: every pair is compared
        try:
            every = facet_trace._crossings('t', drawn, outlines)
        finally:
            facet_trace.CELL = keep
        self.assertEqual(grid, every)
        self.assertTrue(grid[0])


class FastTraceGateTest(unittest.TestCase):
    """(a) parts and (b) gate in fast_trace.py fail on what passed before"""

    def setUp(self) -> None:
        self.fg = np.zeros((100, 100), bool)
        self.fg[10:60, 10:90] = True                                 # body
        self.fg[60:95, 10:25] = self.fg[60:95, 75:90] = True         # two legs, backdrop between

    def test_one_part_holding_most_of_the_creature_fails(self) -> None:
        part = {'id': 'part_01', 'area_px': int(self.fg.sum() * .9), 'polygon': [[10, 10], [89, 10], [89, 59], [10, 59]]}
        self.assertIn('PART_TOO_BIG', [f['code'] for f in fast_trace.part_failures([part], self.fg)])

    def test_a_part_outline_across_the_backdrop_fails(self) -> None:
        part = {'id': 'part_01', 'area_px': 900, 'polygon': [[10, 60], [89, 60], [89, 94], [10, 94]]}
        self.assertIn('PART_COVERS_BACKDROP', [f['code'] for f in fast_trace.part_failures([part], self.fg)])

    def test_good_parts_pass(self) -> None:
        part = {'id': 'part_01', 'area_px': 525, 'polygon': [[10, 60], [24, 60], [24, 94], [10, 94]]}
        self.assertEqual(fast_trace.part_failures([part], self.fg), [])

    def write(self, pieces: list, check) -> Path:
        folder = Path(tempfile.mkdtemp())
        (folder / 'pieces.json').write_text(json.dumps({'sizes': {'v': [200, 200]}, 'pieces': pieces}))
        if check is not None:
            (folder / 'trace_check.json').write_text(json.dumps(check))
        return folder / 'pieces.json'

    def piece(self, name: str, points: list, surface: str = 'smooth') -> dict:
        return {'id': name, 'view': 'v', 'type': name, 'surface': surface, 'points': points}

    def test_the_gate_needs_a_passed_trace(self) -> None:
        good = [self.piece('a', [[10, 10], [90, 10], [90, 90], [10, 90]]),
                self.piece('b', [[100, 10], [190, 10], [190, 90], [100, 90]])]
        ok = {'exit': 0, 'problems': [], 'views': {'v': {'coverage': 1.0, 'loose': 0, 'crossing': 0}}}
        self.assertEqual(fast_trace.pieces_failures(self.write(good, ok))[0], [])
        codes = lambda path: [f['code'] for f in fast_trace.pieces_failures(path)[0]]      # noqa: E731
        self.assertIn('MISSING_TRACE_CHECK', codes(self.write(good, None)))
        self.assertIn('TRACE_FAILED', codes(self.write(good, {'exit': 1, 'problems': ['x'], 'views': {}})))
        low = {'exit': 0, 'problems': [], 'views': {'v': {'coverage': .5, 'loose': 0, 'crossing': 0}}}
        self.assertIn('LOW_COVERAGE', codes(self.write(good, low)))
        self.assertIn('EMPTY_PIECES', codes(self.write([], ok)))

    def test_the_gate_rechecks_the_outlines(self) -> None:
        ok = {'exit': 0, 'problems': [], 'views': {'v': {'coverage': 1.0, 'loose': 0, 'crossing': 0}}}
        crossing = [self.piece('a', [[10, 10], [120, 10], [120, 90], [10, 90]]),
                    self.piece('b', [[60, 10], [190, 10], [190, 90], [60, 90]])]
        found = fast_trace.pieces_failures(self.write(crossing, ok))[0]
        self.assertIn('BAD_OUTLINES', [f['code'] for f in found])
        big = [self.piece('fur', [[10, 10], [190, 10], [190, 190], [10, 190]], 'covered'),
               self.piece('stud', [[20, 20], [30, 20], [30, 30], [20, 30]])]
        found = fast_trace.pieces_failures(self.write(big, ok))[0]
        self.assertTrue(any('covered piece' in d for f in found for d in f.get('details', [])))


class MemoryRetryTest(unittest.TestCase):
    """a job that dies out of memory runs once more, alone; a plain failure is not retried"""

    def job(self, folder: Path, words: str) -> list:
        flag = folder / 'ran_once'
        script = (f'import pathlib,sys\nf=pathlib.Path(r"{flag}")\n'
                  f'if not f.exists():\n    f.write_text("x")\n    print("{words}")\n    sys.exit(1)\nprint("ok")')
        return [sys.executable, '-c', script]

    def test_an_out_of_memory_crash_runs_again_alone(self) -> None:
        folder = Path(tempfile.mkdtemp())
        budget = step1.Budget(1000)
        code, record = budget.run('line map', 450, self.job(folder, 'cv2.error: bad allocation'), folder / 'log.txt', 0)
        self.assertEqual((code, record['retried']), (0, True))
        self.assertIn('bad allocation', (folder / 'log_out_of_memory.txt').read_text(encoding='utf-8'))

    def test_a_plain_failure_is_reported_not_retried(self) -> None:
        folder = Path(tempfile.mkdtemp())
        code, record = step1.Budget(1000).run('trace', 280, self.job(folder, 'CHECK side: loose'), folder / 'log.txt', 0)
        self.assertEqual((code, record['retried']), (1, False))


class Step1RunTest(unittest.TestCase):
    """one command, end to end, on a small made-up sheet"""

    def setUp(self) -> None:
        self.folder = Path(tempfile.mkdtemp()) / 'dossier été'
        self.folder.mkdir()

    def test_a_clean_sheet_passes_with_exit_0(self) -> None:
        make_job(self.folder)
        code, text = quiet(step1.main, [str(self.folder)])
        self.assertEqual(code, 0, text)
        check = json.loads((self.folder / 'out' / 'side' / 'trace_check.json').read_text(encoding='utf-8'))
        self.assertEqual(check['exit'], 0)
        pieces = json.loads((self.folder / 'out' / 'side' / 'pieces.json').read_text(encoding='utf-8'))['pieces']
        self.assertTrue(any(p['type'].startswith('crown fur') for p in pieces))      # each lock its own piece
        self.assertIn('PASSED', text)

    def test_a_fur_name_typo_fails_the_run(self) -> None:
        make_job(self.folder, fur=['crown furr'])
        code, text = quiet(step1.main, [str(self.folder)])
        self.assertEqual(code, 1)
        self.assertIn('fur area "crown furr" is in no view', text)

    def test_a_missing_job_file_explains_itself(self) -> None:
        code, text = quiet(step1.main, [str(self.folder)])
        self.assertEqual(code, 2)
        self.assertIn('no step1.json', text)
        self.assertIn('"layout"', text)                              # the example job is printed

    def test_a_wrong_layout_count_explains_itself(self) -> None:
        make_job(self.folder, layout=['side', 'side_r'])
        code, text = quiet(step1.main, [str(self.folder), '--boxes'])
        self.assertEqual(code, 2)
        self.assertIn('found 3 figures', text)
        self.assertIn('null', text)


if __name__ == '__main__':
    unittest.main()
