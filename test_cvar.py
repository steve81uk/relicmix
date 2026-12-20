import unittest

import chain
import fuzz
import fuzz_loops
import loops
import relicmix as rx
import remix as rm


def load(name):
    with open(name, encoding='utf-8') as fh:
        return fh.read()


SNAKE = load('snake1958.rmx')
SNAKE_KEYS = 'D,D,D,D,S,S,A,A,A,A,A,W,W,W'.split(',')


def play(src):
    out = []
    machine = rx.Machine(src, list(SNAKE_KEYS), out=out.append)
    machine.run()
    return machine.env, out


class CommentQuirkTests(unittest.TestCase):
    def test_algol_assignment_to_c_is_not_swallowed_as_a_comment(self):
        text = rm.remix('MOVE 2 TO C.' + chr(10) + 'ADD 3 TO C.', 'algol')
        self.assertIn('C:= 2;', text)
        self.assertNotIn('C := ', text)
        self.assertTrue(rm.verify('MOVE 2 TO C.' + chr(10) + 'ADD 3 TO C.', 'algol'))

    def test_other_names_keep_the_normal_spacing(self):
        self.assertIn('D := 2;', rm.remix('MOVE 2 TO D.', 'algol'))

    def test_snake_survives_the_algol_remix(self):
        base_env, base_out = play(SNAKE)
        env, out = play(loops.remix_program(SNAKE, 'algol'))
        self.assertEqual(env, base_env)
        self.assertEqual(out, base_out)

    def test_chain_lifts_assignments_to_c_safely(self):
        src = 'MOVE 4 TO C.' + chr(10) + 'ADD 5 TO C.' + chr(10)
        hops = chain.round_trip(src, ('assembly', 'algol', 'lisp', 'algol'))
        self.assertTrue(all(ok for _, _, ok in hops))

    def test_the_fuzzers_now_use_c_as_a_variable(self):
        self.assertIn('C', fuzz.NAMES)
        self.assertIn('C', fuzz_loops.BODY_VARS)
        self.assertTrue(any('C:=' in fuzz_loops.program(s) or 'C:=' in fuzz.program(s) for s in range(400)))

    def test_fuzzer_would_catch_the_old_spacing_bug(self):
        real = rm.lhs
        rm.lhs = lambda var: var + ' :='
        try:
            caught = next((r for r in map(fuzz.check, range(300)) if r), None)
        finally:
            rm.lhs = real
        self.assertIsNotNone(caught)


if __name__ == '__main__':
    unittest.main()
