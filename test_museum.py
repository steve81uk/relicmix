import math
import unittest

import chimera
import relicmix as rx


def load(name):
    with open(name, encoding='utf-8') as fh:
        return fh.read()


SIEVE, BABYLON, COLLATZ = load('sieve.rmx'), load('babylon.rmx'), load('collatz.rmx')


def run(src):
    out = []
    machine = rx.Machine(src, out=out.append)
    machine.run()
    return machine.env, out


def sieve_to(limit):
    src = (SIEVE.replace('(rep (list 1) 51)', '(rep (list 1) %d)' % (limit + 1))
           .replace('DO 20 P = 2, 7', 'DO 20 P = 2, %d' % max(2, math.isqrt(limit)))
           .replace('UNTIL 50 DO', 'UNTIL %d DO' % limit)
           .replace('DO 30 I = 2, 50', 'DO 30 I = 2, %d' % limit))
    return run(src)[0]


def primes_to(limit):
    return [n for n in range(2, limit + 1) if all(n % d for d in range(2, math.isqrt(n) + 1))]


def collatz_from(start):
    env, out = run(COLLATZ.replace('N := 27;', 'N := %d;' % start))
    return env['STEPS'], env['PEAK']


def collatz_reference(n):
    steps, peak = 0, n
    while n != 1:
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        peak = max(peak, n)
        steps += 1
    return steps, peak


class MuseumTests(unittest.TestCase):
    def test_sieve_finds_the_fifteen_primes_below_fifty_one(self):
        env, out = run(SIEVE)
        self.assertEqual(env['PRIMES'], primes_to(50))
        self.assertEqual(env['COUNT'], 15)
        self.assertEqual(out[-1], 'HOW MANY: 15')

    def test_sieve_matches_trial_division_at_other_sizes(self):
        for limit in (10, 30, 49, 97, 100, 150):
            env = sieve_to(limit)
            self.assertEqual(env['PRIMES'], primes_to(limit), limit)
            self.assertEqual(env['COUNT'], len(primes_to(limit)), limit)

    def test_babylonian_root_of_two(self):
        env, out = run(BABYLON)
        self.assertAlmostEqual(env['G'], math.sqrt(2), places=9)
        self.assertEqual(env['STEPS'], 4)

    def test_babylonian_roots_match_math_sqrt(self):
        for n in (2, 9, 144, 1000, 50000):
            env, _ = run(BABYLON.replace('N := 2;', 'N := %d;' % n))
            self.assertAlmostEqual(env['G'], math.sqrt(n), places=6, msg=n)

    def test_collatz_27_takes_111_steps_peaking_at_9232(self):
        self.assertEqual(collatz_from(27), (111, 9232))

    def test_collatz_matches_python_for_many_starts(self):
        for n in list(range(1, 40)) + [97, 871, 6171]:
            self.assertEqual(collatz_from(n), collatz_reference(n), n)

    def test_every_museum_piece_survives_chimera_mode(self):
        for name, src in (('sieve', SIEVE), ('babylon', BABYLON), ('collatz', COLLATZ)):
            for seed in range(25):
                self.assertTrue(chimera.verify(src, seed, 0.9), (name, seed))

    def test_the_sieve_chimera_mixes_many_eras(self):
        sizes = [len(chimera.era_mix(SIEVE, seed, 0.9)) for seed in range(20)]
        self.assertGreaterEqual(max(sizes), 5)


if __name__ == '__main__':
    unittest.main()
