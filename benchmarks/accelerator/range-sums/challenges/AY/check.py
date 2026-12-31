"""Cross-check the closed forms by literal loops on small integer scales."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def expression_shape(expr, dimensions, used):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and len(expr) in (2, 3)
    op = expr[0]
    assert type(op) is str
    if op == "var":
        assert len(expr) == 2 and type(expr[1]) is int
        assert 0 <= expr[1] < dimensions
        used.add(expr[1])
        return 1, 1, 1
    assert len(expr) == 3 and op in ("+", "-", "*")
    ln, lh, ld = expression_shape(expr[1], dimensions, used)
    rn, rh, rd = expression_shape(expr[2], dimensions, used)
    degree = ld + rd if op == "*" else max(ld, rd)
    return ln + rn + 1, max(lh, rh) + 1, degree


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, bounds, expr, expected = case
    assert type(label) is str and 0 < len(label) <= 32
    assert label.isascii() and label.isprintable()
    assert type(expected) is int
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(item) is int for item in row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= coefficient <= 8 for coefficient in row[1:])
    used = set()
    nodes, depth, degree = expression_shape(expr, len(bounds), used)
    assert nodes <= 63 and depth <= 24 and degree + len(bounds) <= 10
    return degree + len(bounds), used


def value(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    left = value(expr[1], point)
    right = value(expr[2], point)
    if expr[0] == "+":
        return left + right
    if expr[0] == "-":
        return left - right
    return left * right


def literal(bounds, expr, varying):
    def visit(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0]
        for j, position in enumerate(prefix):
            stop += row[j + 1] * position
        if stop > 1:
            varying.add(len(prefix))
        total = 0
        for position in range(stop):
            total += visit(prefix + (position,))
        return total

    return visit(())


def from_samples(bounds, expr, limit, scale, varying):
    # Each summation raises total degree by at most one because the
    # endpoint is affine in the common scale and the remaining coordinates.
    samples = []
    for size in range(limit + 2):
        reduced = tuple((size,) + row[1:] if row[0] == scale else row for row in bounds)
        samples.append(literal(reduced, expr, varying))

    # Newton interpolation at integer nodes, with one extra check point.
    result = 0
    choose = 1
    for k in range(limit + 1):
        result += choose * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
        choose = choose * (scale - k) // (k + 1)
    assert samples == [0]
    return result


def check():
    suite = cases()
    assert len(suite) == 8 and suite == cases()
    labels = set()
    problems = set()
    huge = 0
    for case in suite:
        limit, used = validate(case)
        varying = set()
        label, bounds, expr, expected = case
        assert label not in labels and (bounds, expr) not in problems
        labels.add(label)
        problems.add((bounds, expr))
        scales = {row[0] for row in bounds if row[0] >= 10**12}
        if scales:
            assert len(scales) == 1
            huge += 1
            actual = from_samples(bounds, expr, limit, next(iter(scales)), varying)
        else:
            actual = literal(bounds, expr, varying)
        assert varying - used, label
        assert actual == expected, (label, actual, expected)
    assert huge >= 3


if __name__ == "__main__":
    check()
