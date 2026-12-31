"""Verify the stress inputs with literal loops and independent interpolation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def measure(expr, dimensions):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and len(expr) in (2, 3)
    assert type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < dimensions
        return 1, 1, 1
    assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    a, h, p = measure(expr[1], dimensions)
    b, k, q = measure(expr[2], dimensions)
    return 1 + a + b, 1 + max(h, k), p + q if expr[0] == "*" else max(p, q)


def validate(label, bounds, expr, expected):
    assert type(label) is str and 0 < len(label) <= 40
    assert label.isascii() and label.isprintable()
    assert type(expected) is int
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(x) is int for x in row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= x <= 8 for x in row[1:])
    nodes, depth, degree = measure(expr, len(bounds))
    assert nodes <= 63 and depth <= 24 and degree + len(bounds) <= 10
    if label == "reflected rows":
        assert nodes == 63 and degree + len(bounds) == 10
    if label == "single lost unit":
        assert depth == 24
    return degree + len(bounds)


def literal(bounds, expr):
    assert max(row[0] for row in bounds) <= 16
    point = [0] * len(bounds)
    total = visits = 0
    low = high = 0

    def value(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return point[node[1]]
        left = value(node[1])
        right = value(node[2])
        if node[0] == "+":
            return left + right
        if node[0] == "-":
            return left - right
        return left * right

    def loop(i):
        nonlocal total, visits, low, high
        if i == len(bounds):
            term = value(expr)
            total += term
            visits += 1
            low, high = min(low, term), max(high, term)
            return
        row = bounds[i]
        stop = row[0] + sum(point[k] * row[k + 1] for k in range(i))
        for position in range(stop):
            point[i] = position
            loop(i + 1)

    loop(0)
    return total, visits, low, high


def reconstruct(bounds, expr, shifts, degree):
    # Each varying constant is n plus a fixed offset. One summation of
    # a polynomial up to an affine stop increases total degree by at most
    # one, so the degree supplied by validate suffices even for empty ranges.
    def scaled(n):
        return tuple((n + shifts[i],) + row[1:] if i in shifts else row
                     for i, row in enumerate(bounds))

    target = bounds[min(shifts)][0]
    assert scaled(target) == bounds
    samples = [literal(scaled(n), expr) for n in range(degree + 2)]
    assert any(visits for _, visits, _, _ in samples)
    if len(bounds) > 1:
        assert any(lo < 0 < hi for _, _, lo, hi in samples)

    # Newton's formula with one extra literal sample to verify the cutoff.
    values = [sample[0] for sample in samples]
    total, choose = 0, 1
    for k in range(degree + 1):
        total += choose * values[0]
        choose = choose * (target - k) // (k + 1)
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return total


def main():
    families = {
        "swapped branches": {0: 0, 1: 0},
        "extra column": {0: 0, 1: 1},
        "reflected rows": {0: 0},
        "fourth difference": {1: 0},
        "single lost unit": {2: 0, 3: 0},
        "ninth powers": {0: 0},
    }
    records = cases()
    assert type(records) is tuple and len(records) == 8 and records == cases()
    assert all(type(record) is tuple and len(record) == 4 for record in records)
    assert len({record[0] for record in records}) == 8
    assert len({record[1:3] for record in records}) == 8
    huge = set()
    for label, bounds, expr, expected in records:
        degree = validate(label, bounds, expr, expected)
        if any(row[0] >= 10**12 for row in bounds):
            huge.add(label)
            actual = reconstruct(bounds, expr, families[label], degree)
        else:
            actual, visits, low, high = literal(bounds, expr)
            if label == "unreachable tail":
                assert visits == 0
            else:
                assert visits > 0 and low < 0 < high
        assert actual == expected, (label, actual, expected)
    assert huge == set(families) and len(huge) >= 3


if __name__ == "__main__":
    main()
