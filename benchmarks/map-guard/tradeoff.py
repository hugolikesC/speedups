"""Negative control for a hard key-size ceiling and identity-only fallback."""
import argparse
from hashlib import sha256
import json
from math import isqrt
from pathlib import Path
from platform import python_version
from random import Random
from runpy import run_path

from bench import measure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    parser.add_argument("source", type=Path, nargs="?",
                        default=here.parent.parent / "speedups" / "adaptive.py",
                        help="public policy (default ../../speedups/adaptive.py)")
    args = parser.parse_args()
    cls = run_path(str(args.source))["AdaptiveMap"]
    # Each integer has exactly the same value with a distinct live identity.
    value = b"\x80" + bytes(4095)
    items = [int.from_bytes(value, "big") for _ in range(128)]
    if len(set(map(id, items))) != len(items):
        raise RuntimeError("interpreter shares integer objects")
    result = measure("over_limit_equal_copies", isqrt, items, cls, 5, Random(8841), None)
    result.update(python=python_version(), source_sha256=sha256(args.source.read_bytes()).hexdigest())
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
