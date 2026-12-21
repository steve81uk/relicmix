import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'playground'))
import bridge  # noqa: E402  (lives in playground/, next to the browser page)


def load(name):
    with open(name, encoding='utf-8') as fh:
        return fh.read()


class PlaygroundBridgeTests(unittest.TestCase):
    def test_line_eras_match_the_interpreter(self):
        eras = json.loads(bridge.line_eras('C NOTE\nLDA 1.\nDISPLAY X.\n10 CONTINUE\n(set x 1)\nAPL V <- IOTA 3\nX := 1;\nMOVE 1 TO X.\nFOR I := 1 STEP 1 UNTIL 3 DO X := X + I;\nFROB X.'))
        self.assertEqual(eras, ['COMMENT', 'ASSEMBLY 1951', 'FLOW-MATIC 1955', 'FORTRAN 1957', 'LISP 1958',
                                'APL 1962', 'ALGOL 1960', 'COBOL 1960', 'ALGOL 1960', 'UNKNOWN'])

    def test_run_reports_errors_instead_of_raising(self):
        r = json.loads(bridge.run('MOVE NOPE + 1 TO X.', '[]', False))
        self.assertIn('source line 1', r['error'])

    def test_game_runs_with_inputs(self):
        r = json.loads(bridge.run(load('zelda1957.rmx'), json.dumps('S,D,D,D,D,W,A,A,W,W,D'.split(',')), False))
        self.assertIsNone(r['error'])
        self.assertTrue(any('TRIFORCE' in line for line in r['out']))

    def test_every_era_remix_verifies(self):
        src = load('loops_demo.rmx')
        for target in ('cobol', 'algol', 'assembly', 'lisp', 'fortran'):
            self.assertTrue(json.loads(bridge.transform(src, 'program', target, 0, 0.6, '[]'))['verified'], target)
        for target in ('cobol', 'algol', 'assembly', 'lisp'):
            self.assertTrue(json.loads(bridge.transform(src, 'statements', target, 0, 0.6, '[]'))['verified'], target)

    def test_chimera_and_chain_verify(self):
        src = load('euclid.rmx')
        for seed in range(10):
            self.assertTrue(json.loads(bridge.transform(src, 'chimera', '', seed, 0.9, '[]'))['verified'], seed)
        hops = json.loads(bridge.hops(src, json.dumps(['cobol', 'lisp', 'algol', 'assembly', 'fortran']), '[]'))
        self.assertTrue(all(h['verified'] for h in hops))

    def test_random_is_seeded_so_replay_is_stable(self):
        src = 'X := rand(1000000);'
        self.assertEqual(json.loads(bridge.run(src, '[]', False))['env'], json.loads(bridge.run(src, '[]', False))['env'])


if __name__ == '__main__':
    unittest.main()
