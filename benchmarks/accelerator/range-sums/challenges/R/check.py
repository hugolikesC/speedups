"""Independently reconstruct large answers using scaled literal loops."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def shape(tree, dimensions):
    """Return node count, tree depth and total degree."""
    if type(tree) is int:
        assert -1000000 <= tree <= 1000000
        return 1, 1, 0
    assert type(tree) is tuple and len(tree) in (2, 3) and type(tree[0]) is str
    if tree[0] == "var":
        assert len(tree) == 2 and type(tree[1]) is int and 0 <= tree[1] < dimensions
        return 1, 1, 1
    assert len(tree) == 3 and tree[0] in ("+", "-", "*")
    left, lh, ld = shape(tree[1], dimensions)
    right, rh, rd = shape(tree[2], dimensions)
    degree = ld + rd if tree[0] == "*" else max(ld, rd)
    return left + right + 1, max(lh, rh) + 1, degree


def evaluate(tree, coordinates):
    if type(tree) is int:
        return tree
    op = tree[0]
    if op == "var":
        return coordinates[tree[1]]
    x = evaluate(tree[1], coordinates)
    y = evaluate(tree[2], coordinates)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def simulate(bounds, expr):
    # A guard against accidentally enumerating the original large ranges.
    assert all(row[0] <= 12 for row in bounds)
    stack = []

    def visit():
        if len(stack) == len(bounds):
            return evaluate(expr, stack)
        row = bounds[len(stack)]
        stop = row[0]
        for k, coordinate in enumerate(stack):
            stop += row[k + 1] * coordinate
        total = 0
        for position in range(stop):
            stack.append(position)
            total += visit()
            stack.pop()
        return total

    return visit()


def extrapolate(values, target):
    # Newton forward differences at 0, with exact binomial weights.
    total = 0
    weight = 1
    for order in range(len(values)):
        total += values[0] * weight
        values = [b - a for a, b in zip(values, values[1:])]
        numerator = weight * (target - order)
        weight = numerator // (order + 1)
        assert weight * (order + 1) == numerator
    return total


def validate(bounds, expr):
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(x) is int for x in row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= x <= 8 for x in row[1:])
    nodes, height, degree = shape(expr, len(bounds))
    assert nodes <= 63 and height <= 24
    assert degree + len(bounds) <= 10
    return degree + len(bounds)


def main():
    records = cases()
    assert len(records) == 8 and records == cases()
    labels, problems = set(), set()
    large = 0
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, bounds, expr, expected = record
        assert type(label) is str and 1 <= len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        assert type(expected) is int
        limit = validate(bounds, expr)
        assert (bounds, expr) not in problems
        labels.add(label)
        problems.add((bounds, expr))

        stops = [row[0] for row in bounds if row[0] >= 10**12]
        if stops:
            large += 1
            target = min(stops)
            assert max(stops) - target <= 1
            samples = []
            # All large constants translate together. Summation up to
            # an affine bound raises polynomial degree by at most one.
            for t in range(limit + 1):
                small = tuple(
                    (t + row[0] - target,) + row[1:] if row[0] >= target else row
                    for row in bounds
                )
                validate(small, expr)
                samples.append(simulate(small, expr))
            got = extrapolate(samples, target)
        else:
            got = simulate(bounds, expr)
        assert got == expected, (label, got, expected)
    assert large >= 3
    print("Verified eight exact sums including", large, "scaled families")


if __name__ == "__main__":
    main()
