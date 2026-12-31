"""Verify the schema and reconstruct totals from literal small loops."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect_tree(expr, dimensions):
    if type(expr) is int:
        assert -1000000 <= expr <= 1000000
        return 1, 1, 0
    assert type(expr) is tuple and len(expr) in (2, 3)
    assert type(expr[0]) is str
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < dimensions
        return 1, 1, 1
    assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    nl, hl, dl = inspect_tree(expr[1], dimensions)
    nr, hr, dr = inspect_tree(expr[2], dimensions)
    degree = dl + dr if expr[0] == "*" else max(dl, dr)
    return 1 + nl + nr, 1 + max(hl, hr), degree


def validate(case):
    assert type(case) is tuple and len(case) == 4
    label, bounds, expr, expected = case
    assert type(label) is str and 0 < len(label) <= 48
    assert label.isascii() and label.isprintable()
    assert type(bounds) is tuple and 1 <= len(bounds) <= 5
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(x) is int for x in row)
        assert 0 <= row[0] <= 10**15
        assert all(0 <= x <= 8 for x in row[1:])
    nodes, height, degree = inspect_tree(expr, len(bounds))
    assert nodes <= 63 and height <= 24 and degree + len(bounds) <= 10
    assert type(expected) is int
    return degree + len(bounds)


def value(expr, prefix):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return prefix[expr[1]]
    a, b = value(expr[1], prefix), value(expr[2], prefix)
    if expr[0] == "+":
        return a + b
    if expr[0] == "-":
        return a - b
    return a * b


def simulate(bounds, expr):
    def visit(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0]
        for k, coordinate in enumerate(prefix):
            stop += row[k + 1] * coordinate
        assert 0 <= stop <= 128
        subtotal = 0
        for i in range(stop):
            subtotal += visit(prefix + (i,))
        return subtotal

    return visit(())


def extrapolate(bounds, expr, order, target, slopes):
    # Replace the large constants by affine functions of a single parameter.
    # Each sum of a polynomial through an affine stop raises total degree by
    # at most one. Thus order+1 sample values suffice, with two to spare.
    assert len(slopes) == len(bounds) and all(step >= 0 for step in slopes)
    origins = [row[0] - step * target for row, step in zip(bounds, slopes)]
    assert all(0 <= c <= 16 for c in origins)
    samples = []
    for t in range(order + 3):
        scaled = tuple((c + t * step,) + row[1:]
                       for c, step, row in zip(origins, slopes, bounds))
        samples.append(simulate(scaled, expr))

    # Newton's forward formula. Integer division here is exact because
    # weight is the binomial coefficient for the current order.
    result, weight = 0, 1
    for k in range(order + 1):
        result += weight * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
        weight = weight * (target - k) // (k + 1)
    assert samples == [0, 0]
    return result


def main():
    paths = {
        "Translated eighth factorial": (10**14 + 29, (2, 1)),
        "Tilted negative moment": (10**15, (1, 0)),
        "Two translated stops": (10**12 + 37, (1, 2, 1)),
        "Marked gaps in a staircase": (10**15 - 7, (1, 0, 0, 0, 0)),
        "Independent translated triangles": (10**13 + 9, (1, 1, 1, 0)),
        "One extra column": (10**15 - 1, (0, 1, 1)),
        "Hidden empty level": (10**15, (0, 1, 0, 0)),
    }
    suite = cases()
    assert len(suite) == 8 and suite == cases()
    assert len({c[0] for c in suite}) == len({c[1:3] for c in suite}) == 8
    huge = set()
    for case in suite:
        order = validate(case)
        label, bounds, expr, expected = case
        if any(row[0] >= 10**12 for row in bounds):
            huge.add(label)
            actual = extrapolate(bounds, expr, order, *paths[label])
        else:
            actual = simulate(bounds, expr)
        assert actual == expected, (label, actual, expected)
    assert huge == set(paths) and len(huge) >= 3


if __name__ == "__main__":
    main()
