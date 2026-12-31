"""Verify the hand totals by bisection, vertex bounds and finite differences."""

from math import comb
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def validate(tree, gates):
    if type(tree) is int:
        assert abs(tree) <= 1000000
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        assert len(tree) == 7 and type(tree[1]) is str and tree[1] in TESTS
        assert all(type(v) is int and abs(v) <= 10**30 for v in tree[2:5])
        gates.add(tree[1:5])
    else:
        assert len(tree) == 3 and tree[0] in BINARY
    ln, lh, ld = validate(tree[-2], gates)
    rn, rh, rd = validate(tree[-1], gates)
    return ln+rn+1, max(lh, rh)+1, ld+rd if tree[0] == "*" else max(ld, rd)


def value(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        return value(yes if TESTS[op](a*x*x + b*x + c, 0) else no, x)
    op, left, right = tree
    return BINARY[op](value(left, x), value(right, x))


def fixed_sign(gates, first, last):
    # An integer extremum occurs at an endpoint or next to the real vertex.
    for _, a, b, c in gates:
        samples = [first, last]
        if a:
            v = -b // (2*a)
            if first <= v < last:
                samples.extend((v, v+1))
        heights = [(a*x+b)*x+c for x in samples]
        low, high = min(heights), max(heights)
        if low <= 0 <= high and low != high:
            return False
    return True


def total(tree, gates, degree, lo, hi):
    size = hi-lo
    if size <= 20:
        return sum(value(tree, x) for x in range(lo, hi))
    if not fixed_sign(gates, lo, hi-1):
        mid = (lo+hi)//2
        return total(tree, gates, degree, lo, mid) + total(tree, gates, degree, mid, hi)
    # Every gate has one truth value on this interval, so the cost is a
    # polynomial. The sum of C(i,k) for 0 <= i < size is C(size,k+1).
    column = [value(tree, lo+i) for i in range(degree+1)]
    answer = 0
    for k in range(degree+1):
        answer += comb(size, k+1)*column[0]
        column = [right-left for left, right in zip(column, column[1:])]
    return answer


def check():
    rows = cases()
    assert type(rows) is tuple and len(rows) == 8 and rows == cases()
    labels = set()
    ops = set()
    huge = mixed = tiny = 0
    for row in rows:
        assert type(row) is tuple and len(row) == 4
        label, n, tree, expected = row
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 32 and label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15 and type(expected) is int
        gates = set()
        count, depth, degree = validate(tree, gates)
        assert count <= 95 and depth <= 24 and degree <= 8
        ops.update(g[0] for g in gates)
        mixed += any(g[1] > 0 for g in gates) and any(g[1] < 0 for g in gates)
        huge += n >= 10**15-5
        tiny += n <= 1
        answer = total(tree, gates, degree, 0, n)
        assert answer == expected, (label, answer, expected)
    assert ops == set(TESTS) and mixed >= 3 and huge >= 3 and tiny >= 1


if __name__ == "__main__":
    check()
