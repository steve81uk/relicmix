import contextlib
import csv
import io
import os
import shutil
import tempfile
import unittest
from unittest import mock

import bench

HERE = os.path.dirname(os.path.abspath(__file__))
SMALL = (('sums', 'sums.rmx', None), ('euclid', 'euclid.rmx', None))
COLS = ['program', 'statements', 'ms', 'stmts_per_sec'] + list(bench.TARGETS) + ['chimera']


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.old = os.getcwd()
        self.tmp = tempfile.mkdtemp()
        for _, path, _ in SMALL:
            shutil.copy(os.path.join(HERE, path), self.tmp)
        os.chdir(self.tmp)
        patch = mock.patch.object(bench, 'PROGRAMS', SMALL)
        patch.start()
        self.addCleanup(patch.stop)

    def tearDown(self):
        os.chdir(self.old)
        shutil.rmtree(self.tmp)


class MeasureTests(unittest.TestCase):
    def test_counts_executed_statements_and_returns_a_time(self):
        count, best = bench.measure('MOVE 1 TO A.' + chr(10) + 'ADD 2 TO A.' + chr(10), None, 3)
        self.assertEqual(count, 2)
        self.assertGreaterEqual(best, 0)

    def test_feeds_keys_to_programs_that_ask_for_them(self):
        src = 'ACCEPT K.' + chr(10) + 'DISPLAY K.' + chr(10)
        self.assertEqual(bench.measure(src, 'x', 1)[0], 2)


class TableTests(Sandbox):
    def test_one_row_per_program_with_every_column(self):
        rows = bench.table(repeats=1)
        self.assertEqual([r['program'] for r in rows], ['sums', 'euclid'])
        for row in rows:
            self.assertEqual(list(row), COLS)

    def test_remix_ratios_are_deterministic(self):
        first = [{k: v for k, v in r.items() if k in COLS[4:] + ['statements']} for r in bench.table(repeats=1)]
        second = [{k: v for k, v in r.items() if k in COLS[4:] + ['statements']} for r in bench.table(repeats=1)]
        self.assertEqual(first, second)

    def test_same_era_remixes_cost_no_extra_statements(self):
        euclid = next(r for r in bench.table(repeats=1) if r['program'] == 'euclid')
        for era in ('fortran', 'cobol', 'algol', 'lisp'):
            self.assertEqual(euclid[era], 1.0)
        self.assertGreater(euclid['assembly'], 1.0)

    def test_a_declined_remix_leaves_a_blank_cell(self):
        with mock.patch.object(bench.loops, 'remix_program', side_effect=ValueError('no')):
            rows = bench.table(repeats=1)
        for row in rows:
            for era in bench.TARGETS:
                self.assertEqual(row[era], '')


class MainTests(Sandbox):
    def run_main(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bench.main()
        return buf.getvalue()

    def test_writes_a_csv_with_the_expected_header(self):
        self.run_main()
        with open('bench.csv', newline='') as fh:
            rows = list(csv.DictReader(fh))
        self.assertEqual(list(rows[0]), COLS)
        self.assertEqual(len(rows), 2)

    def test_prints_a_table_and_shows_n_a_for_blanks(self):
        with mock.patch.object(bench.loops, 'remix_program', side_effect=KeyError('x')):
            out = self.run_main()
        self.assertIn('program', out.splitlines()[0])
        self.assertIn('n/a', out)


class ProgramListTests(unittest.TestCase):
    def test_every_listed_program_exists_in_the_repo(self):
        for _, path, _ in bench.PROGRAMS:
            self.assertTrue(os.path.exists(os.path.join(HERE, path)), path)

    def test_program_names_are_unique(self):
        names = [name for name, _, _ in bench.PROGRAMS]
        self.assertEqual(len(names), len(set(names)))


if __name__ == '__main__':
    unittest.main()
