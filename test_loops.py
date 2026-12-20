import unittest

import fuzz_loops
import loops
import remix as rm

with open('loops_demo.rmx', encoding='utf-8') as fh:
    DEMO = fh.read()


class LoopTests(unittest.TestCase):
    def test_demo_agrees_in_every_form(self):
        for target in fuzz_loops.TARGETS:
            self.assertTrue(loops.verify_program(DEMO, target), target)

    def test_do_becomes_perform_until(self):
        out = loops.remix_program('MOVE 0 TO T.\nDO 10 I = 1, 3\nADD I TO T.\n10 CONTINUE\n', 'cobol')
        self.assertIn('PERFORM UNTIL I IS GREATER THAN 3.', out)
        self.assertNotIn('DO 10', out)

    def test_perform_until_becomes_algol_for(self):
        src = 'MOVE 0 TO T.\nMOVE 1 TO I.\nPERFORM UNTIL I IS GREATER THAN 4.\nT := T + I;\nADD 1 TO I.\nEND-PERFORM.\n'
        self.assertIn('FOR I := 1 STEP 1 UNTIL 4 DO T := T + I;', loops.remix_program(src, 'algol'))

    def test_loop_becomes_assembly_jumps(self):
        out = loops.remix_program('MOVE 0 TO T.\nDO 10 I = 1, 3\nADD I TO T.\n10 CONTINUE\n', 'assembly')
        self.assertIn('JZ', out)
        self.assertIn('JMP', out)
        self.assertTrue(loops.verify_program('MOVE 0 TO T.\nDO 10 I = 1, 3\nADD I TO T.\n10 CONTINUE\n', 'assembly'))

    def test_skipped_loop_stays_skipped(self):
        src = 'MOVE 7 TO T.\nDO 10 I = 5, 1\nADD 1 TO T.\n10 CONTINUE\n'
        for target in fuzz_loops.TARGETS:
            self.assertTrue(loops.verify_program(src, target), target)

    def test_end_that_the_body_changes_is_not_converted_to_perform(self):
        src = 'MOVE 3 TO K.\nDO 10 I = 1, K\nADD 1 TO K.\n10 CONTINUE\n'
        self.assertNotIn('PERFORM UNTIL', loops.remix_program(src, 'cobol'))
        self.assertTrue(loops.verify_program(src, 'cobol'))

    def test_random_nested_loops_agree_in_every_era(self):
        bad = fuzz_loops.run(count=150)
        self.assertEqual(bad, [], bad[:1])

    def test_fuzzer_catches_a_broken_stop_value(self):
        real = loops.stop_value
        loops.stop_value = lambda n: real(n) + 1
        try:
            caught = next((r for r in map(fuzz_loops.check, range(60)) if r), None)
        finally:
            loops.stop_value = real
        self.assertIsNotNone(caught)
        self.assertEqual(caught[1], 'assembly')


if __name__ == '__main__':
    unittest.main()
