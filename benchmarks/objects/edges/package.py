"""Exercise the optional object writer as exposed by the installed API."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2])]
from check import exercise
from speedups.fastobjects import build, load


def main():
    if not __debug__:
        raise RuntimeError("enable assertions")
    with TemporaryDirectory() as tmp:
        print("Packaged flat writer", exercise(load(build(tmp))))


if __name__ == "__main__":
    main()
