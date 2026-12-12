"""Run all examples, differential tests, CSV fixtures and benchmark checks."""
import doctest
from pathlib import Path
import sys
import unittest

import bitplanes
import incremental
import ranks
import textscore


def main():
    root = Path(__file__).resolve().parent
    suite = unittest.defaultTestLoader.discover(str(root), pattern="test_*.py")
    for module in (bitplanes, incremental, ranks, textscore):
        suite.addTests(doctest.DocTestSuite(module))
    result = unittest.TextTestRunner(verbosity=2 if "-v" in sys.argv else 1).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    main()
