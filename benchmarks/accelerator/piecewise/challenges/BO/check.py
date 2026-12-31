"""Verify the closed answers by interval bisection and finite differences."""

from math import comb
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def validate(node, predicates):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7 and type(node[1]) is str
        assert node[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(v) is int and abs(v) <= 10**30 for v in node[2:5])
        predicates.append(node[2:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    nl, hl, dl = validate(node[-2], predicates)
    nr, hr, dr = validate(node[-1], predicates)
    return 1 + nl + nr, 1 + max(hl, hr), dl + dr if node[0] == "*" else max(dl, dr)


def point_value(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        v = a*x*x + b*x + c
        match = {"<": v < 0, "<=": v <= 0, "==": v == 0,
                 "!=": v != 0, ">=": v >= 0, ">": v > 0}[op]
        return point_value(yes if match else no, x)
    u, v = point_value(node[1], x), point_value(node[2], x)
    if node[0] == "*":
        return u * v
    return u + v if node[0] == "+" else u - v


def one_sign(test, lo, hi):
    # Integer extrema occur at endpoints or either neighbour of the vertex.
    a, b, c = test
    points = [lo, hi - 1]
    if a:
        vertex = -b // (2*a)
        points.extend(x for x in (vertex, vertex + 1) if lo <= x < hi)
    values = [a*x*x + b*x + c for x in points]
    return min(values) > 0 or max(values) < 0 or min(values) == max(values) == 0


def independent_total(node, tests, degree, lo, hi):
    length = hi - lo
    if length <= degree + 1:
        return sum(point_value(node, x) for x in range(lo, hi))
    if not all(one_sign(test, lo, hi) for test in tests):
        middle = (lo + hi) // 2
        return (independent_total(node, tests, degree, lo, middle)
                + independent_total(node, tests, degree, middle, hi))
    values = [point_value(node, lo + i) for i in range(degree + 1)]
    total = 0
    for order in range(degree + 1):
        total += comb(length, order + 1) * values[0]
        values = [v - u for u, v in zip(values, values[1:])]
    return total


def main():
    examples = cases()
    assert type(examples) is tuple and len(examples) == 8
    labels = set()
    for example in examples:
        assert type(example) is tuple and len(example) == 4
        label, n, expr, expected = example
        assert type(label) is str and label.isascii() and label.isalpha() and label.islower()
        assert len(label) <= 20 and label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        tests = []
        nodes, depth, degree = validate(expr, tests)
        assert nodes <= 95 and depth <= 24 and degree <= 8
        if n == 0:
            assert abs(tests[0][2]) == 10**30
            assert abs(point_value(expr, 0)) == 10**48
        answer = independent_total(expr, tests, degree, 0, n)
        assert answer == expected, (label, answer, expected)


if __name__ == "__main__":
    main()
