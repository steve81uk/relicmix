import unittest

import chain
import fuzz_chain


def load(name):
    with open(name, encoding='utf-8') as fh:
        return fh.read()


SUMS, EUCLID, DEMO = load('sums.rmx'), load('euclid.rmx'), load('loops_demo.rmx')


class ChainTests(unittest.TestCase):
    def test_default_chain_keeps_every_program_working(self):
        for src in (SUMS, EUCLID, DEMO):
            hops = chain.round_trip(src)
            self.assertEqual([t for t, _, _ in hops], list(chain.DEFAULT_PATH))
            self.assertTrue(all(ok for _, _, ok in hops))

    def test_each_hop_really_rewrites_the_program(self):
        texts = [SUMS] + [t for _, t, _ in chain.round_trip(SUMS)]
        for before, after in zip(texts, texts[1:]):
            self.assertNotEqual(before, after)

    def test_assembly_jumps_lift_back_into_a_loop(self):
        hops = chain.round_trip(SUMS, ('assembly', 'fortran'))
        self.assertIn('JMP', hops[0][1])
        self.assertIn('DO ', hops[1][1])
        self.assertNotIn('JMP', hops[1][1])
        self.assertTrue(all(ok for _, _, ok in hops))

    def test_stepped_loop_survives_the_trip_through_assembly(self):
        hops = chain.round_trip(DEMO, ('assembly', 'cobol'))
        self.assertIn('ADD 2 TO M.', hops[1][1])
        self.assertTrue(hops[1][2])

    def test_lisp_lifts_back_to_algol_assignments(self):
        hops = chain.round_trip(EUCLID, ('lisp', 'algol'))
        self.assertIn('(set b (mod a b))', hops[0][1])
        self.assertIn('B := (A % B);', hops[1][1])

    def test_random_chains_never_change_behaviour(self):
        bad = fuzz_chain.run(count=120)
        self.assertEqual(bad, [], bad[:1])

    def test_fuzzer_catches_a_broken_loop_lift(self):
        real = chain.lift_asm_loops
        import re

        def broken(lines):
            return [re.sub(r'(DO [0-9]+ [A-Z]+ = [^,]+, )(-?[0-9]+)', lambda m: m.group(1) + str(int(m.group(2)) + 1), l)
                    for l in real(lines)]

        chain.lift_asm_loops = broken
        try:
            caught = next((r for r in map(fuzz_chain.check, range(1, 80)) if r), None)
        finally:
            chain.lift_asm_loops = real
        self.assertIsNotNone(caught)


if __name__ == '__main__':
    unittest.main()
