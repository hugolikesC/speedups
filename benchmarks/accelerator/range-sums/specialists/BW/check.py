"""Compare the staircase formula with direct, geometric and difference sums."""

import importlib.util
import sys
from math import comb
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specialist import solve


def load_application(path):
    spec = importlib.util.spec_from_file_location("stair_panel_workload", path)
    assert spec is not None and spec.loader is not None
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    return app


def tile(expr, column, row):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return (column, row)[expr[1]]
    op, left, right = expr
    a = tile(left, column, row)
    b = tile(right, column, row)
    if op == "+":
        return a + b
    assert op == "*"
    return a * b


def geometry(expr, side):
    """Return travel and tile count by combining smaller copies and squares."""
    if side == 0:
        return 0, 0
    if side == 1:
        return tile(expr, 0, 0), 1

    k = side // 2
    travel, count = geometry(expr, k)
    # A triangle of side 2k contains two triangles of side k. The second
    # moves by (k,k). The remaining square has opposite corners below.
    shift = tile(expr, k, k) - tile(expr, 0, 0)
    corners = tile(expr, k, 0) + tile(expr, 2 * k - 1, k - 1)
    travel = 2 * travel + count * shift + k * k * corners // 2
    count = 2 * count + k * k
    if side > 2 * k:
        # One extra column, whose mean is the mean of its endpoints.
        last = side - 1
        endpoints = tile(expr, last, 0) + tile(expr, last, last)
        travel += side * endpoints // 2
        count += side
    return travel, count


def differences(app, seed, n, expr):
    # A new column has linearly many trips with an affine mean. Thus the
    # total is at most cubic in n when the physical pitches are fixed.
    values = []
    for side in range(6):
        bounds, current = app.generate(seed, side)
        assert bounds == ((side,), (1, 1)) and current == expr
        values.append(app.direct(bounds, current))
    answer = 0
    for order in range(4):
        answer += comb(n, order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0, 0]
    return answer


def check(app, seed, n, small):
    bounds, expr = app.generate(seed, n)
    assert bounds == ((n,), (1, 1))
    result = solve(bounds, expr)
    assert type(result) is int
    geometric, _ = geometry(expr, n)
    assert result == geometric, (seed, n)
    if small:
        assert result == app.direct(bounds, expr), (seed, n)
    else:
        assert result == differences(app, seed, n, expr), (seed, n)


def main():
    app = load_application(sys.argv[1])
    rng = Random(42076)
    for _ in range(240):
        seed = rng.randrange(-1000000, 1000001)
        check(app, seed, rng.randrange(33), True)
    for seed in (-91, 0, 1, 7, 1831, 812340):
        check(app, seed, 0, True)
        check(app, seed, 1, True)
    for seed, n in ((7, 2**49), (-91, 10**12 + 137),
                    (1831, 10**15 - 1), (812340, 10**15)):
        check(app, seed, n, False)


if __name__ == "__main__":
    main()
