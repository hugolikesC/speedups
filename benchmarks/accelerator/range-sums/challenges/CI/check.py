"""Verify small cases directly and huge cases by exact polynomial identities."""

import sys
from operator import add, mul, sub
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(node, dimensions):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple and len(node) in (2, 3) and type(node[0]) is str
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < dimensions
        return 1, 1, 1
    op, left, right = node
    assert op in ("+", "-", "*")
    a, b, c = shape(left, dimensions)
    d, e, f = shape(right, dimensions)
    return a + d + 1, 1 + max(b, e), c + f if op == "*" else max(c, f)


def validate(bounds, expr):
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(v) is int for v in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= v <= 8 for v in row[1:])
    assert any(any(row[1:-1]) and row[-1] == 0 for row in bounds[2:])
    nodes, depth, degree = shape(expr, len(bounds))
    assert nodes <= 63 and depth <= 24 and degree + len(bounds) <= 10
    return degree + len(bounds)


def literal(bounds, expr):
    assert max(row[0] for row in bounds) <= 32
    remaining = 4096
    operators = {"+": add, "-": sub, "*": mul}

    def value(node, indices):
        if type(node) is int:
            return node
        if node[0] == "var":
            return indices[node[1]]
        return operators[node[0]](value(node[1], indices), value(node[2], indices))

    def visit(indices):
        nonlocal remaining
        if len(indices) == len(bounds):
            return value(expr, indices)
        row = bounds[len(indices)]
        stop = row[0] + sum(c * x for c, x in zip(row[1:], indices))
        remaining -= stop
        assert remaining >= 0
        return sum(visit(indices + (i,)) for i in range(stop))

    return visit(())


def interpolate(values, target):
    # Exact Lagrange interpolation at consecutive integer nodes.
    answer = 0
    for i, sample in enumerate(values):
        numerator, denominator = sample, 1
        for j in range(len(values)):
            if i != j:
                numerator *= target - j
                denominator *= i - j
        contribution, remainder = divmod(numerator, denominator)
        assert remainder == 0
        answer += contribution
    return answer


def check_axis_alignment(bounds, expr, answer):
    # A solver that drops trailing zeros might read the nearest axis.
    # Move the last nonzero slope there and require a different result.
    last = list(bounds[-1])
    assert last[-1] == 0
    source = max(i for i in range(1, len(last)) if last[i])
    last[-1], last[source] = last[source], 0
    assert literal(bounds[:-1] + (tuple(last),), expr) != answer


def verify():
    data = cases()
    assert type(data) is tuple and len(data) == 8 and data == cases()
    labels, queries = set(), set()
    large = 0
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, bounds, expr, expected = case
        assert type(label) is str and label.isascii() and label.isprintable()
        assert 1 <= len(label) <= 24 and label not in labels
        labels.add(label)
        assert type(expected) is int
        degree = validate(bounds, expr)
        queries.add((bounds, expr))
        big = [row[0] for row in bounds if row[0] >= 10**12]
        if not big:
            assert expected == literal(bounds, expr), label
            check_axis_alignment(bounds, expr, expected)
            continue
        large += 1
        # Reduce all large constants together, keeping relative offsets.
        # Every stop stays affine in the scale and nonnegative for scale>=0.
        # Each summation raises total degree by at most one, so degree+1
        # distinct evaluations suffice. Reserve one extra point as a check.
        base = min(big)
        values = []
        for scale in range(degree + 2):
            reduced = tuple((row[0] - base + scale,) + row[1:] if row[0] >= 10**12
                            else row for row in bounds)
            validate(reduced, expr)
            values.append(literal(reduced, expr))
            if scale == 6:
                check_axis_alignment(reduced, expr, values[-1])
        assert interpolate(values[:-1], degree + 1) == values[-1], label
        assert interpolate(values[:-1], base) == expected, label
    assert len(queries) == 8 and large >= 3


if __name__ == "__main__":
    verify()
    print("Eight cases verified with bounded enumeration and exact interpolation.")
