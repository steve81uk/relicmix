import os
import tempfile
import unittest

import unused


def write(path, text):
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(text)


class UnusedTests(unittest.TestCase):
    def test_cross_module_constant_not_flagged(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, 'chain.py'), os.path.join(d, 'fuzz_chain.py')
            write(a, 'TARGETS = (1,)\nDEAD = 2\n')
            write(b, 'import chain\nprint(chain.TARGETS)\n')
            names = [x[3] for x in unused.scan([a, b])]
            self.assertEqual(names, ['DEAD'])

    def test_unused_import(self):
        with tempfile.TemporaryDirectory() as d:
            a = os.path.join(d, 'm.py')
            write(a, 'import os\nimport sys\nprint(sys)\n')
            self.assertEqual([x[3] for x in unused.scan([a])], ['os'])


if __name__ == '__main__':
    unittest.main()
