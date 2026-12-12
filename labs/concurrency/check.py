"""Run this folder's offline tests, from any working directory."""
import sys
import unittest
from pathlib import Path


def main():
    if not __debug__:
        raise SystemExit("Run the checks without -O")
    folder = Path(__file__).resolve().parent
    tests = unittest.defaultTestLoader.discover(
        str(folder), pattern="test_*.py", top_level_dir=str(folder.parent if __package__ else folder)
    )
    if not tests.countTestCases():
        raise SystemExit("No tests were discovered")
    summary = unittest.TextTestRunner(verbosity=2).run(tests)
    return 0 if summary.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
