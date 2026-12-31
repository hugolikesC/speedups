"""Compare tiny trips and check distant grid sizes by finite differences."""

import importlib.util
import os
import sys
from math import comb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from specialist import solve


def load_workload(path):
    spec = importlib.util.spec_from_file_location("tile_workload", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify(params, expected):
    before = params.copy()
    answer = solve(params)
    assert type(answer) is type(expected) is int
    assert answer == expected and params == before


def extrapolate(totals, size):
    # A linear step cost summed over three affine ranges has degree at most
    # four in the grid size. Five exact values determine every larger one.
    row = totals[:5]
    value = 0
    for order in range(5):
        value += comb(size, order) * row[0]
        row = [right-left for left, right in zip(row, row[1:])]
    return value


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Pass the assigned workload.py as the only argument")
    app = load_workload(sys.argv[1])
    # On a two-by-two grid three trips take a first move and one goes farther.
    p = app.generate(0, 2)
    first = 2*p["rolling"] + p["drag"]
    second = first + 2*p["drag"]
    verify(p, p["half_pitch"] * (3*first + second))

    small = large = 0
    for seed in (*range(-5, 16), 1009, 10**18 + 17):
        totals = []
        for n in range(11):
            params = app.generate(seed, n)
            expected = app.direct(params)
            verify(params, expected)
            totals.append(expected)
            small += 1
        assert totals[0] == totals[1] == 0
        assert all(extrapolate(totals, n) == totals[n] for n in range(5, 11))
        for n in (10**6+7, 10**12-2, 10**12-1, 10**12):
            params = app.generate(seed, n)
            assert params == dict(app.generate(seed, 0), n=n)
            verify(params, extrapolate(totals, n))
            large += 1
    print(small, "literal totals and", large, "large extrapolations verified")


if __name__ == "__main__":
    main()
