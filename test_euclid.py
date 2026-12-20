import math
import unittest

import relicmix as rx
import remix as rm


def load(name):
    with open(name, encoding='utf-8') as fh:
        return fh.read()


EUCLID = load('euclid.rmx')
TARGETS = ('cobol', 'algol', 'assembly', 'lisp')


def with_numbers(src, a, b):
    return src.replace('A := 1071;', 'A := %d;' % a).replace('B := 462;', 'B := %d;' % b)


def gcd_of(src):
    out = []
    rx.Machine(src, out=out.append).run()
    return int(out[-1].split()[-1])


class EuclidTests(unittest.TestCase):
    def test_classic_pair(self):
        self.assertEqual(gcd_of(EUCLID), 21)

    def test_matches_math_gcd_on_many_pairs(self):
        for a, b in [(48, 18), (17, 5), (100, 75), (270, 192), (1, 1), (13, 0), (0, 9), (1000, 10)]:
            self.assertEqual(gcd_of(with_numbers(EUCLID, a, b)), math.gcd(a, b), (a, b))

    def test_every_remix_gives_the_same_answer(self):
        for target in TARGETS:
            self.assertTrue(rm.verify(EUCLID, target), target)
            self.assertEqual(gcd_of(rm.remix(EUCLID, target)), 21, target)

    def test_remix_changes_the_modulo_line(self):
        self.assertIn('(set b (mod a b))', rm.remix(EUCLID, 'lisp'))
        self.assertIn('LDA A % B.', rm.remix(EUCLID, 'assembly'))


if __name__ == '__main__':
    unittest.main()
