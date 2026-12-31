"""Verify the full-size answers from independent, small literal simulations."""

import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def shape(expr, depth):
    """Return the number of nodes, height and formal polynomial degree."""
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and len(expr) in (2, 3)
    op = expr[0]
    assert type(op) is str
    if op == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < depth
        return 1, 1, 1
    assert len(expr) == 3 and op in ("+", "-", "*")
    a, h, p = shape(expr[1], depth)
    b, k, q = shape(expr[2], depth)
    degree = p + q if op == "*" else max(p, q)
    return a + b + 1, max(h, k) + 1, degree


def validate(bounds, expr):
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for level, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == level + 1
        assert all(type(item) is int for item in row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= factor <= 8 for factor in row[1:])
    nodes, height, degree = shape(expr, len(bounds))
    assert nodes <= 63 and height <= 24 and degree + len(bounds) <= 10
    return degree + len(bounds)


def value(expr, positions):
    if type(expr) is int:
        return expr
    op = expr[0]
    if op == "var":
        return positions[expr[1]]
    left = value(expr[1], positions)
    right = value(expr[2], positions)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def simulate(bounds, expr):
    positions = []

    def visit():
        if len(positions) == len(bounds):
            return value(expr, positions)
        row = bounds[len(positions)]
        stop = row[0]
        for factor, index in zip(row[1:], positions):
            stop += factor * index
        subtotal = 0
        for position in range(stop):
            positions.append(position)
            subtotal += visit()
            positions.pop()
        return subtotal

    return visit()


def scaled(bounds, size):
    # Each large constant is the first stop plus a fixed small offset.
    base = bounds[0][0]
    rows = []
    for row in bounds:
        constant = row[0]
        if constant >= 10**12:
            assert 0 <= constant - base <= 3
            constant = size + (constant - base)
        assert 0 <= constant <= size + 3
        rows.append((constant,) + row[1:])
    return tuple(rows)


def independently_sum(bounds, expr, degree_bound):
    # Each summation with an affine stop raises degree by at most one.
    # The Newton coefficients are the first entries in the successive
    # forward differences. One extra sample checks the degree bound.
    target = bounds[0][0]
    assert target >= 10**12
    assert scaled(bounds, target) == bounds
    values = [
        simulate(scaled(bounds, size), expr)
        for size in range(degree_bound + 2)
    ]
    answer = 0
    for order in range(degree_bound + 1):
        answer += comb(target, order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return answer


def main():
    items = cases()
    assert len(items) == 8 and items == cases()
    labels = set()
    inputs = set()
    for item in items:
        assert type(item) is tuple and len(item) == 4
        label, bounds, expr, expected = item
        assert type(label) is str and 1 <= len(label) <= 32
        assert label.isascii() and label.isprintable() and label.strip()
        assert label not in labels and type(expected) is int
        labels.add(label)
        degree_bound = validate(bounds, expr)
        assert (bounds, expr) not in inputs
        inputs.add((bounds, expr))
        verified = independently_sum(bounds, expr, degree_bound)
        assert type(verified) is int and verified == expected, label


if __name__ == "__main__":
    main()
