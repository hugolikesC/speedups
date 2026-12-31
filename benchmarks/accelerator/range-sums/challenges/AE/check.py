"""Independent literal checks and bounded interpolation of tiny instances."""

import sys
from math import comb
from operator import add, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {"+": add, "-": sub, "*": mul}


def inspect(expr, d):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 0, 1, 1
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < d
        return 1, 1, 1
    op, left, right = expr
    assert op in OPS
    a, h, s = inspect(left, d)
    b, k, t = inspect(right, d)
    return (a + b if op == "*" else max(a, b)), max(h, k) + 1, s + t + 1


def validate(record):
    assert type(record) is tuple and len(record) == 4
    label, bounds, expr, expected = record
    assert type(label) is str and label.isascii() and label.isprintable()
    assert 0 < len(label) <= 16 and type(expected) is int
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert type(row[0]) is int and 0 <= row[0] <= 10**15
        assert all(type(a) is int and 0 <= a <= 8 for a in row[1:])
    degree, depth, nodes = inspect(expr, len(bounds))
    assert degree + len(bounds) <= 10 and depth <= 24 and nodes <= 63
    return degree + len(bounds)


def evaluate(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, x, y = expr
    return OPS[op](evaluate(x, point), evaluate(y, point))


def simulate(bounds, expr):
    assert max(row[0] for row in bounds) <= 11
    visits = 0
    signs = set()

    def walk(prefix):
        nonlocal visits
        visits += 1
        if visits > 5000:
            raise ValueError("literal check exceeded its visit limit")
        if len(prefix) == len(bounds):
            term = evaluate(expr, prefix)
            signs.add((term > 0) - (term < 0))
            return term
        row = bounds[len(prefix)]
        stop = row[0]
        for j, x in enumerate(prefix):
            stop += x * row[j + 1]
        return sum(walk(prefix + (x,)) for x in range(stop))

    return walk(()), signs


def verify_large(bounds, expr, degree):
    constants = {row[0] for row in bounds if row[0] >= 10**12}
    assert len(constants) == 1
    target = constants.pop()
    # Treat the large stops as a single parameter t. Keep all expression
    # coefficients fixed. Each affine range sum adds at most one degree
    # in the remaining variables and t together.
    values = []
    for t in range(degree + 2):
        scaled = tuple((t if row[0] == target else row[0],) + row[1:] for row in bounds)
        values.append(simulate(scaled, expr)[0])
    result = 0
    for order in range(degree + 1):
        result += comb(target, order) * values[0]
        values = [y - x for x, y in zip(values, values[1:])]
    # One extra small instance is outside the interpolation sample.
    assert values == [0]
    return result


def main():
    records = cases()
    assert len(records) == 8 and records == cases()
    assert len({case[0] for case in records}) == 8
    signs = set()
    large = 0
    for case in records:
        degree = validate(case)
        label, bounds, expr, expected = case
        if any(row[0] >= 10**12 for row in bounds):
            actual = verify_large(bounds, expr, degree)
            large += 1
        else:
            actual, observed = simulate(bounds, expr)
            if label == "mirror":
                assert observed == {-1, 0, 1}
            if label == "empty":
                assert not observed
        assert type(actual) is int and actual == expected, (label, actual, expected)
        signs.add((actual > 0) - (actual < 0))
    assert signs == {-1, 0, 1} and large >= 3

    # Also shrink the coefficient and the bound together in the case
    # where a large constant in the formula equals a loop length.
    for m in (1, 4, 9):
        assert sum((1 - 2*x) * (1 + (m - y)**7)
                   for x in range(2) for y in range(m + x)) == -1
    print("Verified eight exact answers including", large, "large families.")


if __name__ == "__main__":
    main()
