"""Verify exact costs by integer extrema, bisection and finite differences."""

from math import comb
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


def inspect(node, tests):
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
        tests.append(node[2:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    count_a, depth_a, degree_a = inspect(node[-2], tests)
    count_b, depth_b, degree_b = inspect(node[-1], tests)
    degree = degree_a + degree_b if node[0] == "*" else max(degree_a, degree_b)
    return 1 + count_a + count_b, 1 + max(depth_a, depth_b), degree


def value(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    op = node[0]
    if op == "if":
        relation, a, b, c, yes, no = node[1:]
        compare = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}[relation]
        return value(yes if compare((a * x + b) * x + c, 0) else no, x)
    left, right = value(node[1], x), value(node[2], x)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def fixed_sign(a, b, c, start, last):
    # On integer points, the extreme values occur at endpoints or at one
    # of the two integers bracketing the vertex. Include exact zeros.
    points = [start, last]
    if a:
        v = (-b) // (2 * a)
        points.extend(k for k in (v, v + 1) if start <= k <= last)
    values = [(a * x + b) * x + c for x in points]
    low, high = min(values), max(values)
    return low > 0 or high < 0 or low == high == 0


def total(n, expr, tests, degree):
    if n <= 16:
        return sum(value(expr, x) for x in range(n))
    pending = [(0, n)]
    answer = 0
    while pending:
        lo, stop = pending.pop()
        if not all(fixed_sign(a, b, c, lo, stop - 1) for a, b, c in tests):
            mid = (lo + stop) // 2
            assert lo < mid < stop
            pending.extend(((lo, mid), (mid, stop)))
            continue
        # On this interval all branches are fixed. Sum the Newton series
        # using the binomial identity for a column of Pascal's triangle.
        length = stop - lo
        row = [value(expr, lo + k) for k in range(min(length, degree + 1))]
        order = 1
        while row:
            answer += row[0] * comb(length, order)
            row = [y - x for x, y in zip(row, row[1:])]
            order += 1
    return answer


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels = set()
    long_cases = 0
    small_cases = 0
    most_tests = 0
    for item in data:
        assert type(item) is tuple and len(item) == 4
        label, n, expr, expected = item
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 20 and label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15
        assert type(expected) is int
        tests = []
        count, depth, degree = inspect(expr, tests)
        assert count <= 95 and depth <= 24 and degree <= 8
        most_tests = max(most_tests, len(tests))
        long_cases += n >= 10**15 - 10
        small_cases += n <= 1
        actual = total(n, expr, tests, degree)
        assert actual == expected, (label, actual, expected)
        # A separate short prefix exercises the same summation rule
        # against direct enumeration, including mixed signed predicates.
        prefix = min(n, 37)
        assert total(prefix, expr, tests, degree) == sum(value(expr, x) for x in range(prefix))
    assert long_cases >= 3 and small_cases and most_tests >= 2
    print("Checked eight exact cases and their short prefixes")


if __name__ == "__main__":
    main()
