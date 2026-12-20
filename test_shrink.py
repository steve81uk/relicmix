import unittest

import fuzz
import remix as rm
import shrink


class ShrinkTests(unittest.TestCase):
    def test_rejects_a_program_that_does_not_fail(self):
        with self.assertRaises(ValueError):
            shrink.shrink('MOVE 1 TO A.' + chr(10), 'algol')

    def test_broken_candidates_are_not_counted_as_failures(self):
        self.assertFalse(shrink.disagrees('ADD 1 TO A.' + chr(10), 'algol'))

    def test_ddmin_keeps_only_the_culprit_line(self):
        lines = ['MOVE %d TO V%d.' % (i, i) for i in range(8)] + ['MOVE 5 TO C.']
        out = shrink.ddmin(lines, lambda s: 'TO C.' in s)
        self.assertEqual(out, ['MOVE 5 TO C.'])

    def test_simplify_lowers_numbers_that_do_not_matter(self):
        out = shrink.simplify(['MOVE 9 TO C.'], lambda s: 'TO C.' in s)
        self.assertEqual(out, ['MOVE 0 TO C.'])

    def test_shrinks_the_old_spacing_bug_to_one_line(self):
        real = rm.lhs
        rm.lhs = lambda var: var + ' :='
        try:
            _, target, _, src = next(r for r in map(fuzz.check, range(300)) if r)
            out = shrink.shrink(src, target)
        finally:
            rm.lhs = real
        self.assertEqual(len(out.splitlines()), 1)
        self.assertTrue(' C.' in out or out.startswith('C '))


if __name__ == '__main__':
    unittest.main()
