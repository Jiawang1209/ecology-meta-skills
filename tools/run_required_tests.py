#!/usr/bin/env python3
"""Run explicit unittest selections as required checks: empty or skipped is failure."""
import argparse
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
# Do not depend on the caller's cwd or an implicit PYTHONPATH=tests.
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]


def run_required(names, stream=None):
    stream = sys.stderr if stream is None else stream
    if not names:
        print('Required test selection is empty: no tests selected.', file=stream)
        return 1
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    empty = []
    for name in names:
        selected = loader.loadTestsFromName(name)
        if selected.countTestCases() == 0:
            empty.append(name)
        suite.addTests(selected)
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    for name in empty:
        print(f'Required selection {name!r} contains no tests.', file=stream)
    if result.testsRun == 0:
        print('Required suite ran no tests.', file=stream)
    for test, reason in result.skipped:
        print(f'Required test skipped: {test.id()}: {reason}', file=stream)
    return int(bool(loader.errors or empty or not result.testsRun or
                    result.skipped or not result.wasSuccessful()))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('names', nargs='+', help='Explicit unittest module or dotted test names')
    return run_required(parser.parse_args(argv).names)


if __name__ == '__main__':
    sys.exit(main())
