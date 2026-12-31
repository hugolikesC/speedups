"""Validate all answers independently using small literal loop nests."""

from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(expr, dimension):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and len(expr) in (2, 3)
    assert type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2
        assert type(expr[1]) is int and 0 <= expr[1] < dimension
        return 1, 1, 1
    assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    a, h, p = shape(expr[1], dimension)
    b, k, q = shape(expr[2], dimension)
    degree = p + q if expr[0] == "*" else max(p, q)
    return 1 + a + b, 1 + max(h, k), degree


def validate(bounds, expr):
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(value) is int for value in row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= value <= 8 for value in row[1:])
    nodes, height, degree = shape(expr, len(bounds))
    assert nodes <= 63 and height <= 24 and degree + len(bounds) <= 10
    return degree + len(bounds)


def value(expr, positions):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return positions[expr[1]]
    op, left, right = expr
    a = value(left, positions)
    b = value(right, positions)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def literal(bounds, expr):
    positions = [0] * len(bounds)

    def visit(i):
        if i == len(bounds):
            return value(expr, positions)
        row = bounds[i]
        stop = row[0]
        for j in range(i):
            stop += row[j + 1] * positions[j]
        subtotal = 0
        for index in range(stop):
            positions[i] = index
            subtotal += visit(i + 1)
        return subtotal

    return visit(0)


def reconstruct(bounds, expr, limit):
    # Replace the common large size by t, preserving offsets of one.
    # Every stop stays affine and nonnegative for all t >= 0. Summing
    # each power of a loop index up to an affine stop raises total
    # polynomial degree by at most one, including when that stop is zero.
    large = [row[0] for row in bounds if row[0] >= 10**12]
    if not large:
        assert all(row[0] <= 10 for row in bounds)
        return literal(bounds, expr)
    size = min(large)
    assert max(large) <= size + 1
    assert all(row[0] <= 10 or row[0] >= size for row in bounds)
    differences = []
    for t in range(limit + 2):
        tiny = tuple(
            (t + row[0] - size,) + row[1:] if row[0] >= size else row
            for row in bounds
        )
        differences.append(literal(tiny, expr))

    # Newton's formula uses successive leading differences multiplied
    # by binomial coefficients. One extra sample checks the degree bound.
    answer = 0
    weight = 1
    for order in range(limit + 1):
        answer += differences[0] * weight
        weight = weight * (size - order) // (order + 1)
        differences = [b - a for a, b in zip(differences, differences[1:])]
    assert differences == [0]
    return answer


def main():
    records = cases()
    assert len(records) == 8 and records == cases()
    labels = set()
    queries = set()
    huge = 0
    for record in records:
        assert type(record) is tuple and len(record) == 4
        label, bounds, expr, expected = record
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        assert type(expected) is int
        labels.add(label)
        limit = validate(bounds, expr)
        assert (bounds, expr) not in queries
        queries.add((bounds, expr))
        if any(row[0] >= 10**12 for row in bounds):
            huge += 1
        actual = reconstruct(bounds, expr, limit)
        assert actual == expected, (label, actual, expected)
    assert huge >= 3


if __name__ == "__main__":
    main()
