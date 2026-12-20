import unittest

import fuzz
import remix as rm


class FuzzTests(unittest.TestCase):
    def test_generator_is_deterministic(self):
        self.assertEqual(fuzz.program(7), fuzz.program(7))
        self.assertNotEqual(fuzz.program(7), fuzz.program(8))

    def test_random_programs_agree_in_every_era(self):
        bad = fuzz.run(count=300)
        self.assertEqual(bad, [], bad[:1])

    def test_longer_programs_agree_too(self):
        bad = fuzz.run(count=60, start=10000, size=40)
        self.assertEqual(bad, [], bad[:1])

    def test_fuzzer_catches_a_deliberately_broken_remix(self):
        real = rm.emit

        def broken(kind, var, e, target):
            if kind == 'sub' and target == 'assembly':
                return ['LDA %s.' % var.upper(), 'ADA %s.' % e, 'STA %s.' % var.upper()]
            return real(kind, var, e, target)

        rm.emit = broken
        try:
            bad = fuzz.run(count=100)
        finally:
            rm.emit = real
        self.assertTrue(bad)
        self.assertEqual(bad[0][1], 'assembly')


if __name__ == '__main__':
    unittest.main()
