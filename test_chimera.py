import random
import unittest

import chimera
import fuzz
import fuzz_loops
import loops

with open('loops_demo.rmx', encoding='utf-8') as fh:
    DEMO = fh.read()
with open('euclid.rmx', encoding='utf-8') as fh:
    EUCLID = fh.read()


class ChimeraTests(unittest.TestCase):
    def test_same_seed_gives_same_chimera(self):
        self.assertEqual(chimera.chimera(DEMO, 4), chimera.chimera(DEMO, 4))

    def test_different_seeds_give_different_chimeras(self):
        self.assertGreater(len({chimera.chimera(DEMO, s, 0.9) for s in range(20)}), 5)

    def test_rate_zero_changes_nothing(self):
        self.assertEqual(chimera.chimera(DEMO, 1, 0.0), DEMO)

    def test_every_chimera_of_the_demo_behaves_the_same(self):
        for seed in range(60):
            self.assertTrue(chimera.verify(DEMO, seed, 0.9), seed)

    def test_euclid_still_finds_the_gcd(self):
        for seed in range(30):
            env, out, _ = chimera.run(chimera.chimera(EUCLID, seed, 0.9))
            self.assertEqual(out, ['GCD IS 21'], seed)

    def test_high_rate_mixes_at_least_four_eras(self):
        sizes = [len(chimera.era_mix(DEMO, s, 0.9)) for s in range(40)]
        self.assertGreaterEqual(max(sizes), 4)
        self.assertGreaterEqual(sum(1 for n in sizes if n >= 3), 20)

    def test_random_programs_survive_becoming_chimeras(self):
        for seed in range(150):
            src = fuzz_loops.program(seed) if seed % 2 else fuzz.program(seed, 14)
            self.assertTrue(chimera.verify(src, seed, 0.3 + (seed % 7) / 10), seed)

    def test_explicit_policy_matches_the_default(self):
        for src in (DEMO, EUCLID):
            lines = src.split(chimera.NL)
            for seed in range(20):
                a = chimera.patch(loops.parse(lines), random.Random(seed), 0.6, iter(range(10, 10000, 10)).__next__)
                policy = chimera.RandomPolicy(random.Random(seed), 0.6)
                b = chimera.patch(loops.parse(lines), None, 0.6, iter(range(10, 10000, 10)).__next__, policy)
                self.assertEqual(a, b, seed)

    def test_a_broken_loop_rewrite_is_caught(self):
        real = loops.stop_value
        loops.stop_value = lambda n: real(n) + 1
        try:
            caught = False
            for seed in range(60):
                try:
                    if not chimera.verify(fuzz_loops.program(seed), seed, 0.9):
                        caught = True
                        break
                except RuntimeError:
                    caught = True
                    break
        finally:
            loops.stop_value = real
        self.assertTrue(caught)


if __name__ == '__main__':
    unittest.main()
