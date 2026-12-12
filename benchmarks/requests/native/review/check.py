"""Exercise the package on shared questions, boundary batches and cyclic lifetimes."""
import argparse
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[3])]
from check_edges import exercise
from speedups.nested import NestedQueries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("checks require assertions")
    exercise(NestedQueries)
    if args.native:
        from speedups.fastqueries import build, load
        with TemporaryDirectory() as folder:
            make = load(build(folder))
            exercise(make)


if __name__ == "__main__":
    main()
