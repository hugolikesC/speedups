"""Verify fixed answers by partitioning at roots and summing finite differences."""

from math import comb, isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stress import cases


def inspect_tree(node, tests):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7 and type(node[1]) is str
        assert node[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(v) is int and abs(v) <= 10**30 for v in node[2:5])
        tests.append(node[1:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    a, h, m = inspect_tree(node[-2], tests)
    b, k, p = inspect_tree(node[-1], tests)
    degree = a + b if node[0] == "*" else max(a, b)
    return degree, 1 + max(h, k), m + p + 1


def holds(test, x):
    op, a, b, c = test
    v = (a * x + b) * x + c
    return {"<": v < 0, "<=": v <= 0, "==": v == 0,
            "!=": v != 0, ">=": v >= 0, ">": v > 0}[op]


def point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        return point(node[5] if holds(node[1:5], x) else node[6], x)
    left = point(node[1], x)
    right = point(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    return left * right


def cuts(n, tests):
    edges = {0, n}
    for _, a, b, c in tests:
        if a:
            discriminant = b * b - 4 * a * c
            if discriminant < 0:
                continue
            root = isqrt(discriminant)
            estimates = ((-b - root) // (2 * a), (-b + root) // (2 * a))
        elif b:
            estimates = ((-c) // b,)
        else:
            continue
        # Rounding the square root changes each root by less than one.
        # Isolate all possible integer zeros and their successors.
        for estimate in estimates:
            edges.update(i for i in range(estimate - 1, estimate + 3) if 0 < i < n)
    return sorted(edges)


def reference(n, expr, degree, tests):
    if n < 100:
        return sum(point(expr, x) for x in range(n))
    edges = cuts(n, tests)
    total = 0
    for lo, hi in zip(edges, edges[1:]):
        assert all(holds(t, lo) == holds(t, (lo + hi) // 2) == holds(t, hi - 1)
                   for t in tests)
        length = hi - lo
        values = [point(expr, lo + j) for j in range(min(length, degree + 1))]
        # The jth Newton basis polynomial sums to choose(length, j+1).
        for order in range(len(values)):
            total += values[0] * comb(length, order + 1)
            values = [right - left for left, right in zip(values, values[1:])]
    return total


def check():
    entries = cases()
    assert type(entries) is tuple and len(entries) == 8
    labels = set()
    windows = 0
    for entry in entries:
        assert type(entry) is tuple and len(entry) == 4
        label, n, expr, expected = entry
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 40 and label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        tests = []
        degree, depth, count = inspect_tree(expr, tests)
        assert degree <= 8 and depth <= 24 and count <= 95 and len(tests) >= 2
        actual = reference(n, expr, degree, tests)
        assert actual == expected, (label, actual, expected)
        for edge in cuts(n, tests):
            lo, hi = max(0, edge - 3), min(n, edge + 4)
            delta = reference(hi, expr, degree, tests) - reference(lo, expr, degree, tests)
            assert delta == sum(point(expr, x) for x in range(lo, hi)), (label, edge)
            windows += 1
    assert sum(n >= 10**15 - 20 for _, n, _, _ in entries) >= 3
    assert any(n <= 1 for _, n, _, _ in entries)
    print(f"All eight expression shapes, totals and {windows} local windows verified")


if __name__ == "__main__":
    check()
