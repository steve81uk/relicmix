import unittest

import loops
import relicmix as rx
import remix as rm


def load(name):
    with open(name, encoding='utf-8') as fh:
        return fh.read()


ZELDA = load('zelda1957.rmx')
DOOM = load('doom1962.rmx')
SNAKE = load('snake1958.rmx')
OXO = load('oxo1952.rmx')
SUMS = load('sums.rmx')


def play(src, keys):
    out = []
    m = rx.Machine(src, keys.split(','), out=out.append)
    eras = m.run()
    return out, eras


class Tests(unittest.TestCase):
    def test_apl_right_to_left(self):
        m = rx.Machine(chr(10).join(['APL A <- 10 * IOTA 5.', 'APL B <- +/ A.',
                                     'APL C <- 2 TAKE REV A.', 'APL D <- 1 2 3 + 10 20 30.']))
        m.run()
        self.assertEqual(m.env['A'], [10, 20, 30, 40, 50])
        self.assertEqual(m.env['B'], 150)
        self.assertEqual(m.env['C'], [50, 40])
        self.assertEqual(m.env['D'], [11, 22, 33])

    def test_lisp_and_cobol_share_variables(self):
        out = []
        m = rx.Machine(chr(10).join(['(set x (+ 1 2 3))', 'ADD 4 TO X.', 'DISPLAY x.']), out=out.append)
        m.run()
        self.assertEqual(out, ['10'])

    def test_fortran_labels_and_perform(self):
        out = []
        src = chr(10).join(['PERFORM 10.', 'DISPLAY ' + chr(39) + 'BACK' + chr(39) + '.', 'STOP.',
                            '10 DISPLAY ' + chr(39) + 'SUB' + chr(39) + '.', 'RETURN.'])
        rx.Machine(src, out=out.append).run()
        self.assertEqual(out, ['SUB', 'BACK'])

    def test_errors_name_the_source_line(self):
        with self.assertRaises(RuntimeError) as ctx:
            rx.Machine('MOVE 1 TO A.' + chr(10) + 'DISPLAY NOPE.', out=lambda s: None).run()
        self.assertIn('source line 2', str(ctx.exception))

    def test_unknown_statement(self):
        with self.assertRaises(RuntimeError) as ctx:
            rx.Machine('FROBNICATE 1.', out=lambda s: None).run()
        self.assertIn('unknown statement', str(ctx.exception))

    def test_do_loop_sums_one_to_ten(self):
        m = rx.Machine(chr(10).join(['MOVE 0 TO TOTAL.', 'DO 10 I = 1, 10', 'ADD I TO TOTAL.', '10 CONTINUE']))
        m.run()
        self.assertEqual(m.env['TOTAL'], 55)

    def test_do_loop_skips_when_start_exceeds_end(self):
        m = rx.Machine(chr(10).join(['MOVE 0 TO N.', 'DO 10 I = 5, 1', 'ADD 1 TO N.', '10 CONTINUE']))
        m.run()
        self.assertEqual(m.env['N'], 0)

    def test_nested_do_loops(self):
        m = rx.Machine(chr(10).join(['MOVE 0 TO N.', 'DO 20 I = 1, 3', 'DO 10 J = 1, 4', 'ADD 1 TO N.',
                                     '10 CONTINUE', '20 CONTINUE']))
        m.run()
        self.assertEqual(m.env['N'], 12)

    def test_perform_until(self):
        m = rx.Machine(chr(10).join(['MOVE 0 TO N.', 'PERFORM UNTIL N IS NOT LESS THAN 5.', 'ADD 2 TO N.',
                                     'END-PERFORM.']))
        m.run()
        self.assertEqual(m.env['N'], 6)

    def test_display_accepts_function_calls(self):
        out = []
        rx.Machine(chr(10).join(['(set xs (list 1 2 3))', 'DISPLAY len(XS) len(XS).']), out=out.append).run()
        self.assertEqual(out, ['3 3'])

    def test_snake_wins_after_three_foods(self):
        out, _ = play(SNAKE, 'D,D,D,D,S,S,A,A,A,A,A,W,W,W')
        self.assertIn('SNAKE WINS WITH LENGTH 5', out)

    def test_snake_dies_on_wall(self):
        out, _ = play(SNAKE, 'D,D,D,D,D,D,D,D,D')
        self.assertIn('SPLAT. THE SNAKE HAS MET ITS END.', out)

    def test_snake_dies_on_itself(self):
        out, _ = play(SNAKE, 'D,A')
        self.assertIn('SPLAT. THE SNAKE HAS MET ITS END.', out)

    def test_assembly_accumulator_and_jumps(self):
        m = rx.Machine(chr(10).join(['LDA 5.', 'ADA 7.', 'SBA 2.', 'STA R.', 'LDA 0.', 'JZ 10.',
                                     'MOVE 99 TO R.', '10 STOP.']))
        m.run()
        self.assertEqual(m.env['R'], 10)

    def test_algol_assignment_for_and_else(self):
        m = rx.Machine(chr(10).join(['S := 0;', 'FOR I := 1 STEP 2 UNTIL 9 DO S := S + I;', 'X := S * 2;',
                                     'IF X IS GREATER THAN 100 THEN Y := 1 ELSE Y := 2.']))
        eras = m.run()
        self.assertEqual((m.env['S'], m.env['X'], m.env['Y']), (25, 50, 2))
        self.assertIn('ALGOL 1960', eras)

    def test_oxo_machine_blocks_then_wins(self):
        out, _ = play(OXO, '1,2,4,9')
        self.assertIn('COMPUTER PLAYS 3', out)
        self.assertIn('THE MACHINE WINS.', out)

    def test_oxo_draw(self):
        out, _ = play(OXO, '5,1,9,2,3,4,8,7,6')
        self.assertTrue(any(x.startswith('A DRAW') for x in out))

    def test_oxo_uses_six_dialects(self):
        _, eras = play(OXO, '1,2,4,9')
        self.assertEqual(len(eras), 6)

    def test_remix_every_target_matches_the_original(self):
        for target in ('cobol', 'algol', 'assembly', 'lisp'):
            self.assertTrue(rm.verify(SUMS, target), target)

    def test_remix_rewrites_the_text(self):
        self.assertIn('LDA TOTAL.', rm.remix(SUMS, 'assembly'))
        self.assertIn('(set total (+ total i))', rm.remix(SUMS, 'lisp'))
        self.assertIn('TOTAL := TOTAL + (I);', rm.remix(SUMS, 'algol'))

    def test_remix_keeps_loops_and_labels(self):
        text = rm.remix(SUMS, 'assembly')
        self.assertIn('DO 10 I = 1, 10', text)
        self.assertIn('10 CONTINUE', text)

    def test_remix_label_lands_on_first_emitted_line(self):
        src = chr(10).join(['MOVE 0 TO N.', 'PERFORM 20.', 'STOP.', '20 ADD 3 TO N.', 'RETURN.'])
        self.assertIn('20 LDA N.', rm.remix(src, 'assembly'))
        self.assertTrue(rm.verify(src, 'assembly'))

    def test_remix_rejects_unknown_target_and_division_in_lisp(self):
        with self.assertRaises(ValueError):
            rm.remix('MOVE 1 TO A.', 'pascal')
        with self.assertRaises(ValueError):
            rm.remix('MOVE A / 2 TO B.', 'lisp')

    def test_zelda_win(self):
        out, eras = play(ZELDA, 'S,D,D,D,D,W,A,A,W,W,D')
        self.assertIn('TRIFORCE FOUND! BONUS 150 RUPEES 156', out)
        self.assertEqual(len(eras), 5)

    def test_zelda_death_without_sword(self):
        out, _ = play(ZELDA, 'D,D,D,D,D,D,D')
        self.assertIn('GAME OVER. LINK HAS FALLEN.', out)

    def test_doom_exit(self):
        out, _ = play(DOOM, 'W,W,W,W,W,W,D,W,W,W')
        self.assertTrue(any('E1M1 COMPLETE IN 8 STEPS' in x for x in out))

    def test_doom_walls_get_taller_when_closer(self):
        out, _ = play(DOOM, 'W,W,W,W,W,Q')
        frames = [out[1 + 12 * i:12 + 12 * i] for i in range(6)]

        def wall_rows(f):
            return sum(1 for r in f if r[0] not in (' ', '_'))

        self.assertLess(wall_rows(frames[0]), wall_rows(frames[-1]))

    def test_doom_remixes_with_identical_output(self):
        keys = 'W,W,W,W,W,W,D,W,W,W'
        base, _ = play(DOOM, keys)
        for target in ('fortran', 'cobol', 'algol', 'assembly'):
            out, _ = play(loops.remix_program(DOOM, target), keys)
            self.assertEqual(out, base, target)
            self.assertTrue(loops.verify_program(DOOM, target, keys.split(',')), target)

    def test_doom_cannot_be_remixed_to_lisp(self):
        with self.assertRaises(ValueError):
            loops.remix_program(DOOM, 'lisp')


if __name__ == '__main__':
    unittest.main()
