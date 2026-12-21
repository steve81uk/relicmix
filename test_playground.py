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


class EarthTests(unittest.TestCase):
    FEED = 'window.SKOLL_DATA=' + json.dumps({
        'made': 1797816896,
        'space': {'kp': [['2026-12-20T21:00', 2.0, 'o'], ['2026-12-21T00:00', 4.33, 'e'], ['2026-12-21T03:00', 5.0, 'e'], ['2026-12-21T06:00', 6.0, 'p']],
                  'wind': [['t', 512.0, 3.5]], 'mag': [['t', 6.0, -7.5, 1.0]]},
        'quakes': [[4.5, 0, 0, 10, 0, 'Here', 0], [6.2, 0, 0, 10, 0, 'There', 0]],
        'sky': {'now': {'cloud_cover': 20, 'temperature_2m': 3.5}},
        'neo': [['FAR', 'd', 0.05, 1, 1], ['NEAR', 'd', 0.002, 1, 1]],
    }) + ';' + chr(10) + 'window.OTHER=1;'

    def test_earth_maps_feeds_to_variables(self):
        v = json.loads(bridge.earth(self.FEED))
        self.assertEqual(v['KP'], 4.33)  # the period in progress (estimated), not a later one or the forecast
        self.assertEqual((v['WIND'], v['BZ'], v['BIGGEST'], v['BIGPLACE']), (512.0, -7.5, 6.2, 'There'))
        self.assertEqual(v['QUAKES'], [6.2, 4.5])
        self.assertEqual(v['NEONAME'], 'NEAR')
        self.assertEqual(v['FEEDTIME'], '2026-12-21 01:34Z')
        self.assertNotIn('FLIGHTS', v)  # a missing feed leaves its variable unset

    def test_observatory_runs_on_the_saved_snapshot(self):
        with open('playground/earth_sample.json', encoding='utf-8') as fh:
            preset = fh.read()
        r = json.loads(bridge.run(load('observatory.rmx'), '[]', False, preset))
        self.assertIsNone(r['error'])
        self.assertEqual(len(r['eras']), 7)  # every era takes part
        self.assertEqual(len(r['played']), sum(r['eras'].values()))
        for target in ('cobol', 'algol', 'assembly', 'fortran'):
            self.assertTrue(json.loads(bridge.transform(load('observatory.rmx'), 'program', target, 0, 0.6, '[]', preset))['verified'])

    def test_lisp_limit_is_reported_not_raised(self):
        with open('playground/earth_sample.json', encoding='utf-8') as fh:
            preset = fh.read()
        r = json.loads(bridge.transform(load('observatory.rmx'), 'program', 'lisp', 0, 0.6, '[]', preset))
        self.assertIn('cannot remix', r['error'])

    def test_cli_env_option(self):
        import contextlib
        import io
        import relicmix as rx
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rx.main(['observatory.rmx', '--input', 'Q', '--env', 'playground/earth_sample.json'])
        self.assertIn('NEAREST ASTEROID', buf.getvalue())


if __name__ == '__main__':
    unittest.main()
