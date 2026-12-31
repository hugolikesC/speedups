"""Verify the wall calculation with a generic recursive loop evaluator."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def value(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, x, y = expr
    left = value(x, point)
    right = value(y, point)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def literal(bounds, expr, prefix=()):
    if len(prefix) == len(bounds):
        return value(expr, prefix)
    row = bounds[len(prefix)]
    stop = row[0] + sum(row[i + 1] * x for i, x in enumerate(prefix))
    return sum(literal(bounds, expr, prefix + (i,)) for i in range(stop))


def inspect(expr):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 0, set()
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and expr[1] in (0, 1)
        return 1, 1, 1, {expr[1]}
    op, a, b = expr
    assert op in ("+", "-", "*")
    na, ha, da, va = inspect(a)
    nb, hb, db, vb = inspect(b)
    degree = da + db if op == "*" else max(da, db)
    return 1 + na + nb, 1 + max(ha, hb), degree, va | vb


def schema(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (1, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
    size, depth, degree, variables = inspect(expr)
    assert size <= 63 and depth <= 24 and degree == 2 and variables == {0, 1}


def main():
    # Each tile is 500 g. The upper centre is 150 mm below the pivot.
    # The two lower centres are 350 mm down and 100 mm to either side.
    example = generate(0, 2)
    expected = 500 * (150**2 + 2 * (350**2 + 100**2))
    assert expected == direct(*example) == literal(*example) == 143_750_000

    designs = set()
    for seed in (*range(-10, 11), 2**90 + 3, -(2**120 + 43)):
        previous = 0
        for n in range(9):
            job = generate(seed, n)
            assert job == generate(seed, n)
            schema(job, n)
            bounds, expr = job
            if not n:
                design = expr
                designs.add(design)
            assert expr == design
            actual = direct(bounds, expr)
            assert type(actual) is int and actual == literal(bounds, expr)
            if n:
                assert actual > previous
                for j in range(n):
                    assert value(expr, (n - 1, j)) == value(expr, (n - 1, n - 1 - j))
            previous = actual
    assert len(designs) > 1

    large = generate(0, 10**12)
    schema(large, 10**12)
    assert large[1] == example[1]


if __name__ == "__main__":
    main()
