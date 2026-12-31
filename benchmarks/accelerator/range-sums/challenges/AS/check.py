"""Validate the stress cases using literal loops and forward differences."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def shape(tree, dimensions):
    """Count every syntactic occurrence, including repeated subtrees."""
    if type(tree) is int:
        assert -1000000 <= tree <= 1000000
        return 1, 1, 0
    assert type(tree) is tuple and len(tree) in (2, 3)
    assert type(tree[0]) is str
    if len(tree) == 2:
        assert tree[0] == "var" and type(tree[1]) is int
        assert 0 <= tree[1] < dimensions
        return 1, 1, 1
    op, left, right = tree
    assert op in ("+", "-", "*")
    nl, hl, dl = shape(left, dimensions)
    nr, hr, dr = shape(right, dimensions)
    degree = dl + dr if op == "*" else max(dl, dr)
    return 1 + nl + nr, 1 + max(hl, hr), degree


def value(tree, positions):
    if type(tree) is int:
        return tree
    if tree[0] == "var":
        return positions[tree[1]]
    a, b = value(tree[1], positions), value(tree[2], positions)
    if tree[0] == "*":
        return a * b
    if tree[0] == "-":
        return a - b
    return a + b


def simulate(bounds, expr):
    assert all(row[0] <= 13 for row in bounds)
    positions = [0] * len(bounds)

    def visit(i):
        if i == len(bounds):
            return value(expr, positions)
        row = bounds[i]
        stop = row[0]
        for k in range(i):
            stop += row[k + 1] * positions[k]
        total = 0
        for pos in range(stop):
            positions[i] = pos
            total += visit(i + 1)
        return total

    return visit(0)


def from_small_loops(bounds, expr, target, degree_limit):
    # One summation over an affine stop raises total degree by at most
    # one. Sample two more complete sums than interpolation requires.
    samples = []
    for size in range(degree_limit + 3):
        small = tuple((size,) + row[1:] if row[0] == target else row
                      for row in bounds)
        samples.append(simulate(small, expr))

    # Newton's forward formula uses the first member of each difference
    # row, weighted by the corresponding binomial coefficient.
    result, weight = 0, 1
    for order in range(degree_limit + 1):
        result += weight * samples[0]
        samples = [b - a for a, b in zip(samples, samples[1:])]
        weight = weight * (target - order) // (order + 1)
    assert samples == [0, 0]
    return result


def main():
    collection = cases()
    assert type(collection) is tuple and len(collection) == 8
    assert collection == cases()
    labels, inputs = set(), set()
    huge_count = 0
    for index, item in enumerate(collection):
        assert type(item) is tuple and len(item) == 4
        label, bounds, expr, expected = item
        assert type(label) is str and 0 < len(label) <= 40
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert type(expected) is int
        assert type(bounds) is tuple and 1 <= len(bounds) <= 5
        for i, row in enumerate(bounds):
            assert type(row) is tuple and len(row) == i + 1
            assert all(type(x) is int for x in row)
            assert 0 <= row[0] <= 10**15
            assert all(0 <= x <= 8 for x in row[1:])
        nodes, depth, degree = shape(expr, len(bounds))
        assert nodes <= 63 and depth <= 24 and degree + len(bounds) == 10
        if index == 0:
            assert depth == 24
        if index == len(collection) - 1:
            assert nodes == 63
        assert (bounds, expr) not in inputs
        inputs.add((bounds, expr))

        large = {row[0] for row in bounds if row[0] >= 10**12}
        if large:
            huge_count += 1
            target, = large
            computed = from_small_loops(bounds, expr, target, degree + len(bounds))
        else:
            computed = simulate(bounds, expr)
        assert expected == computed, (label, expected, computed)
    assert huge_count >= 3


if __name__ == "__main__":
    main()
