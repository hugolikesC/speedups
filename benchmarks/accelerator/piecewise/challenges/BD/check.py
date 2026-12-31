"""Recover all exact roots and sum each polynomial interval independently."""

from math import comb, isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect_tree(node, pairs):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert type(op) is str and op in ("<", ">")
        assert a != 0 and all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        disc = b * b - 4 * a * c
        assert disc > 0
        root = isqrt(disc)
        assert root * root == disc
        first, last = sorted(((-b - root) // (2 * a), (-b + root) // (2 * a)))
        assert first < last
        assert all(a * x * x + b * x + c == 0 for x in (first, last))
        pairs.append((first, last))
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    dl, hl, nl = inspect_tree(left, pairs)
    dr, hr, nr = inspect_tree(right, pairs)
    degree = dl + dr if node[0] == "*" else max(dl, dr)
    return degree, 1 + max(hl, hr), 1 + nl + nr


def cost(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        test = (a * x + b) * x + c
        selected = test < 0 if op == "<" else test > 0
        return cost(yes if selected else no, x)
    a, b = cost(node[1], x), cost(node[2], x)
    if node[0] == "+":
        return a + b
    if node[0] == "-":
        return a - b
    assert node[0] == "*"
    return a * b


def segment(expr, lo, hi, degree):
    length = hi - lo
    if length <= degree + 1:
        return sum(cost(expr, x) for x in range(lo, hi))
    # No guard changes inside this segment. The sum of the kth binomial
    # basis function over length points is comb(length, k + 1).
    values = [cost(expr, lo + j) for j in range(degree + 1)]
    total = final = 0
    for k in range(degree + 1):
        total += values[0] * comb(length, k + 1)
        final += values[0] * comb(length - 1, k)
        values = [b - a for a, b in zip(values, values[1:])]
    assert final == cost(expr, hi - 1)
    return total


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    labels, gaps = set(), set()
    long_count = 0
    multiple = False
    for case in batch:
        assert type(case) is tuple and len(case) == 4
        label, n, expr, expected = case
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 40 and label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        pairs = []
        degree, depth, nodes = inspect_tree(expr, pairs)
        assert degree <= 8 and depth <= 24 and nodes <= 95 and pairs
        cuts = {0, n}
        for left, right in pairs:
            gaps.add(right - left)
            for x in (left, right):
                if 0 <= x < n:
                    cuts.update((x, x + 1))
        points = sorted(cuts)
        actual = sum(segment(expr, a, b, degree) for a, b in zip(points, points[1:]))
        assert actual == expected, (label, actual, expected)
        if n <= 16:
            assert sum(cost(expr, x) for x in range(n)) == expected
        long_count += n >= 10**15 - 11
        multiple |= len(pairs) >= 2
    assert long_count >= 3 and multiple and {1, 2} <= gaps
    assert any(n <= 1 for _, n, _, _ in batch)


if __name__ == "__main__":
    check()
