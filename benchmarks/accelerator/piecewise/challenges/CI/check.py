"""Certify short bills literally and long bills by polynomial differences."""

from math import comb
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = ("<", "<=", "==", "!=", ">=", ">")


def shape(expr, tests):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 1, 1, 0
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "if":
        assert len(expr) == 7 and type(expr[1]) is str and expr[1] in OPS
        assert all(type(k) is int and abs(k) <= 10**30 for k in expr[2:5])
        tests.add(expr[1:5])
    else:
        assert len(expr) == 3 and expr[0] in ("+", "-", "*")
    ca, ha, da = shape(expr[-2], tests)
    cb, hb, db = shape(expr[-1], tests)
    return 1 + ca + cb, 1 + max(ha, hb), da + db if expr[0] == "*" else max(da, db)


def charge(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        value = (a*x + b)*x + c
        truth = (value < 0, value <= 0, value == 0, value != 0, value >= 0, value > 0)
        return charge(yes if truth[OPS.index(op)] else no, x)
    op, left, right = expr
    a, b = charge(left, x), charge(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def certify(tests, first, last):
    # A quadratic has integer extrema at endpoints or next to its vertex.
    for _, a, b, c in tests:
        probes = [first, last]
        if a:
            floor = -b // (2*a)
            probes.extend(x for x in (floor, floor+1) if first <= x <= last)
        values = [(a*x+b)*x+c for x in probes]
        low, high = min(values), max(values)
        assert low > 0 or high < 0 or low == high == 0, (first, last, a, b, c)


def independent(label, n, expr, degree, tests):
    if n <= 18:
        return sum(charge(expr, x) for x in range(n))
    h = 10**15
    markers = {
        "thin": (h-11,),
        "twins": (h-5, h-4, h-3),
        "inset": (h//6, h//3, 2*h//3, h-5),
        "crossed": (h//9, h//3, 4*h//5, h-15),
        "residual": (h//4+1, h//4+2, h-2),
    }
    edges = {0, n}
    for point in markers[label]:
        assert 0 <= point < n
        edges.update((point, point+1))
    cuts = sorted(edges)
    total = 0
    for lo, hi in zip(cuts, cuts[1:]):
        certify(tests, lo, hi-1)
        width = hi-lo
        row = [charge(expr, lo+i) for i in range(min(degree+1, width))]
        # The sum of the k-th Newton basis function is C(width, k+1).
        for k in range(len(row)):
            total += row[0] * comb(width, k+1)
            row = [b-a for a, b in zip(row, row[1:])]
    return total


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    labels, operations = set(), set()
    for case in data:
        assert type(case) is tuple and len(case) == 4
        label, n, expr, expected = case
        assert type(label) is str and label.isascii() and label.islower() and label.isalpha()
        assert label not in labels and len(label) <= 20
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        tests = set()
        count, height, degree = shape(expr, tests)
        assert count <= 95 and height <= 24 and degree <= 8
        operations.update(test[0] for test in tests)
        actual = independent(label, n, expr, degree, tests)
        assert actual == expected, (label, actual, expected)
    assert operations == set(OPS)
    print("All eight totals and input constraints passed, including five long cases.")


if __name__ == "__main__":
    main()
