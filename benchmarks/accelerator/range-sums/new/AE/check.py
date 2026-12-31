"""Check the loop against expression evaluation and a second area calculation."""

import sys
from operator import add, mul, sub
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


OPERATIONS = {"+": add, "-": sub, "*": mul}


def value(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, left, right = expr
    return OPERATIONS[op](value(left, point), value(right, point))


def oracle(bounds, expr):
    assert bounds[0][0] <= 8

    def walk(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(c * p for c, p in zip(row[1:], prefix))
        return sum(walk(prefix + (i,)) for i in range(stop))

    return walk(())


def geometry(bounds, expr):
    # Work down each column, adding the finished face, edge strips and
    # four corner squares independently for each piece.
    rows = bounds[0][0]
    assert rows <= 8
    _, h, w = expr
    assert h[1][2] == w[1][2] and h[1][2][1] == 2
    seam = h[1][2][2]
    total = 0
    for column in range(rows):
        width = w[1][1] + column * w[2][1]
        for row in range(column, rows):
            height = h[1][1] + row * h[2][1]
            total += width * height
            total += 2 * seam * width + 2 * seam * height
            total += 4 * seam * seam
    return total


def inspect(expr):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 0, 1, 1, "literal"
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and expr[1] in (0, 1)
        return 1, 1, 1, expr
    op, left, right = expr
    assert op in OPERATIONS
    a, b, c, ltree = inspect(left)
    x, y, z, rtree = inspect(right)
    degree = a + x if op == "*" else max(a, x)
    return degree, b + y + 1, max(c, z) + 1, (op, ltree, rtree)


def schema(args, n):
    assert type(args) is tuple and len(args) == 2
    bounds, expr = args
    assert type(bounds) is tuple and bounds == ((n,), (1, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(v) is int for v in row)
    degree, nodes, depth, shape = inspect(expr)
    assert degree == 2 and nodes <= 63 and depth <= 24
    return shape


def main():
    # A 6 mm allowance on every edge turns finished heights of 45 and
    # 49 mm into 57 and 61 mm, and widths of 30 and 35 into 42 and 47.
    example = generate(0, 2)
    expected = 57 * 42 + 61 * 42 + 61 * 47
    assert direct(*example) == oracle(*example) == geometry(*example) == expected == 7823

    shape = schema(example, 2)
    rng = Random(99831)
    seeds = [0, 1, -1, -10**33, 2**160] + [rng.randrange(-10**15, 10**15) for _ in range(25)]
    patterns = set()
    for seed in seeds:
        expr = generate(seed, 0)[1]
        patterns.add(expr)
        for n in range(9):
            args = generate(seed, n)
            assert args == generate(seed, n) and args[1] == expr
            assert schema(args, n) == shape
            got = direct(*args)
            assert type(got) is int and got == oracle(*args) == geometry(*args)
            assert (got == 0) == (n == 0)
    assert len(patterns) > 1

    huge = generate(0, 10**12)
    assert schema(huge, 10**12) == shape and huge[1] == example[1]


if __name__ == "__main__":
    main()
