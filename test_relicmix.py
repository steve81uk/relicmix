import unittest

import relicmix as rx


def load(name):
    with open(name, encoding='utf-8') as fh:
        return fh.read()


ZELDA = load('zelda1957.rmx')
DOOM = load('doom1962.rmx')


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


if __name__ == '__main__':
    unittest.main()
