"""Check the schema and reconstruct each large answer from small literal runs."""

from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def shape(tree, dimensions):
    if type(tree) is int:
        assert -1000000 <= tree <= 1000000
        return 1, 1, 0, set()
    assert type(tree) is tuple and tree and type(tree[0]) is str
    if tree[0] == "var":
        assert len(tree) == 2 and type(tree[1]) is int
        assert 0 <= tree[1] < dimensions
        return 1, 1, 1, {tree[1]}
    assert len(tree) == 3 and tree[0] in ("+", "-", "*")
    na, da, pa, va = shape(tree[1], dimensions)
    nb, db, pb, vb = shape(tree[2], dimensions)
    power = pa + pb if tree[0] == "*" else max(pa, pb)
    return 1 + na + nb, 1 + max(da, db), power, va | vb


def literal(bounds, expr):
    # No full-size bounds may reach the loop interpreter.
    assert all(row[0] <= 12 for row in bounds)
    position = [0] * len(bounds)

    def value(node):
        if type(node) is int:
            return node
        if node[0] == "var":
            return position[node[1]]
        left = value(node[1])
        right = value(node[2])
        if node[0] == "+":
            return left + right
        if node[0] == "-":
            return left - right
        return left * right

    def visit(depth):
        if depth == len(bounds):
            return value(expr)
        row = bounds[depth]
        stop = row[0]
        for axis in range(depth):
            stop += row[axis + 1] * position[axis]
        total = 0
        for index in range(stop):
            position[depth] = index
            total += visit(depth + 1)
        return total

    return visit(0)


def reconstruct(bounds, expr, n, degree):
    # A sum of a variable's p-th powers through stop-1 has degree p+1
    # in stop. Substitution of affine stops adds at most one total degree
    # per loop. All stops stay nonnegative for every sampled n.
    def sample(size):
        reduced = tuple((size,) + row[1:] if row[0] == n else row for row in bounds)
        return literal(reduced, expr)

    limit = degree + len(bounds)
    values = [sample(size) for size in range(limit + 1)]
    firsts = []
    while values:
        firsts.append(values[0])
        values = [v - u for u, v in zip(values, values[1:])]

    def polynomial(size):
        return sum(c * comb(size, k) for k, c in enumerate(firsts))

    assert polynomial(limit + 1) == sample(limit + 1)
    return polynomial(n)


def main():
    examples = cases()
    assert len(examples) == 8 and examples == cases()
    labels, inputs = set(), set()
    huge = 0
    largest = 0
    for item in examples:
        assert type(item) is tuple and len(item) == 4
        label, bounds, expr, expected = item
        assert type(label) is str and 0 < len(label) <= 36
        assert label.isascii() and label.isprintable() and label not in labels
        labels.add(label)
        assert type(bounds) is tuple and len(bounds) == 5
        for axis, row in enumerate(bounds):
            assert type(row) is tuple and len(row) == axis + 1
            assert all(type(v) is int for v in row)
            assert 0 <= row[0] <= 10**15
            assert all(0 <= v <= 8 for v in row[1:])
        count, depth, degree, used = shape(expr, len(bounds))
        assert count <= 63 and depth <= 24 and degree + len(bounds) == 10
        assert used == set(range(5))
        largest = max(largest, count)
        assert (bounds, expr) not in inputs
        inputs.add((bounds, expr))
        assert type(expected) is int
        scales = {row[0] for row in bounds if row[0] >= 10**12}
        if scales:
            assert len(scales) == 1
            huge += 1
            actual = reconstruct(bounds, expr, scales.pop(), degree)
        else:
            actual = literal(bounds, expr)
        assert actual == expected, (label, actual, expected)
    assert huge == 7 and largest == 63
    assert {(-1 if answer < 0 else int(answer > 0)) for _, _, _, answer in examples} == {-1, 0, 1}
    print("Verified", len(examples), "cases including", huge, "large inputs.")


if __name__ == "__main__":
    main()
