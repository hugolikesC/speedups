"""Run all local checks, from any working directory, with the standard library."""
import argparse
from pathlib import Path
import sys
import unittest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    sys.dont_write_bytecode = True
    here = str(Path(__file__).resolve().parent)
    suite = unittest.defaultTestLoader.discover(here, pattern="test_*.py", top_level_dir=here)
    if not suite.countTestCases():
        raise RuntimeError("no dependency checks were discovered")
    outcome = unittest.TextTestRunner(verbosity=2 if args.verbose else 1).run(suite)
    return 0 if outcome.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
