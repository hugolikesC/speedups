"""Compare every small contribution with an independent boundary selection."""

from itertools import combinations
from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect_shape(node, dimensions):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < dimensions
        return 1, 1, 1
    op, a, b = node
    assert op in ("+", "-", "*")
    count_a, height_a, degree_a = inspect_shape(a, dimensions)
    count_b, height_b, degree_b = inspect_shape(b, dimensions)
    degree = degree_a + degree_b if op == "*" else max(degree_a, degree_b)
    return 1 + count_a + count_b, 1 + max(height_a, height_b), degree


def value(node, prefix):
    if type(node) is int:
        return node
    if node[0] == "var":
        return prefix[node[1]]
    op, a, b = node
    left, right = value(a, prefix), value(b, prefix)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def interpret(bounds, expr):
    """Evaluate arbitrary tiny affine ranges and retain the index tuples."""
    entries = {}
    budget = 128

    def walk(prefix):
        nonlocal budget
        if len(prefix) == len(bounds):
            entries[prefix] = value(expr, prefix)
            return
        row = bounds[len(prefix)]
        stop = row[0] + sum(c * index for c, index in zip(row[1:], prefix))
        budget -= stop
        if budget < 0:
            raise ValueError("Tiny enumeration limit exceeded")
        for i in range(stop):
            walk(prefix + (i,))

    walk(())
    return entries


def boundary_costs(n, expr):
    """Choose three distinct boundaries and measure both slices directly."""
    assert 0 <= n <= 8
    left, right = expr[1][1:]
    title = left[1]
    wide = [left[2][1]] * n
    narrow = [right[1]] * n
    expected = {}
    for begin, split, end in combinations(range(n + 1), 3):
        a = title + sum(wide[begin:split])
        b = sum(narrow[split:end])
        expected[(end - 1, split - 1, begin)] = abs(a - b)**2
    assert len(expected) == comb(n + 1, 3)
    return expected


def hand_example():
    # A 19-pixel title and paragraph pitches of 40 and 74 pixels give
    # two one-against-one gaps of -15. The whole excerpt gives -89 or 25.
    bounds, expr = generate(1, 3)
    expected = {(1, 0, 0): 225, (2, 1, 1): 225, (2, 0, 0): 7921, (2, 1, 0): 625}
    assert interpret(bounds, expr) == boundary_costs(3, expr) == expected
    assert direct(bounds, expr) == sum(expected.values()) == 8996


def main():
    hand_example()
    styles = set()
    for seed in (*range(21), -123, 1 << 120, -(1 << 75) - 1):
        style = generate(seed, 0)[1]
        styles.add(style)
        size, depth, degree = inspect_shape(style, 3)
        assert size <= 63 and depth <= 24 and degree == 2
        for n in range(9):
            args = generate(seed, n)
            assert type(args) is tuple and args == generate(seed, n)
            bounds, expr = args
            assert type(bounds) is tuple and bounds == ((n,), (0, 1), (1, 0, 1))
            assert all(type(row) is tuple and all(type(k) is int for k in row) for row in bounds)
            assert expr == style
            amounts = interpret(bounds, expr)
            assert amounts == boundary_costs(n, expr)
            total = direct(bounds, expr)
            assert type(total) is int and total == sum(amounts.values()), (seed, n)
    assert len(styles) >= 10
    # Only inspect the generated description at the upper endpoint.
    large_bounds, large_expr = generate(1, 10**12)
    assert large_bounds == ((10**12,), (0, 1), (1, 0, 1))
    assert large_expr == generate(1, 0)[1]
    print("Checks passed.")


if __name__ == "__main__":
    main()
