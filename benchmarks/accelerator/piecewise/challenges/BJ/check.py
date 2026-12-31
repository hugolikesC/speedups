"""Certify a polynomial prefix and inspect its last sixteen neighbors directly."""

from math import comb
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases

REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def inspect(tree, prefix, relations):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        _, op, a, b, c, left, right = tree
        assert type(op) is str and op in REL
        relations.add(op)
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        if prefix:
            # A quadratic reaches its integer extrema at endpoints or at
            # one of the two integers bracketing the continuous vertex.
            points = [0, prefix-1]
            if a:
                pivot = (-b) // (2*a)
                points.extend(x for x in (pivot, pivot+1) if 0 <= x < prefix)
            values = [a*x*x + b*x + c for x in points]
            assert min(values) > 0 or max(values) < 0
    else:
        op, left, right = tree
        assert op in OPS
    nl, hl, dl = inspect(left, prefix, relations)
    nr, hr, dr = inspect(right, prefix, relations)
    degree = dl + dr if tree[0] == "*" else max(dl, dr)
    return nl + nr + 1, max(hl, hr) + 1, degree


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, left, right = tree
        return literal(left if REL[op](a*x*x + b*x + c, 0) else right, x)
    op, left, right = tree
    return OPS[op](literal(left, x), literal(right, x))


def verify(n, tree, relations):
    stop = max(0, n-16)
    nodes, depth, degree = inspect(tree, stop, relations)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    if not stop:
        return sum(literal(tree, i) for i in range(n))
    assert stop > degree
    # Newton coefficients for the single polynomial on the certified prefix.
    values = [literal(tree, i) for i in range(degree+1)]
    diffs = []
    while values:
        diffs.append(values[0])
        values = [b - a for a, b in zip(values, values[1:])]
    total = sum(d * comb(stop, j+1) for j, d in enumerate(diffs))

    # Extrapolate the ordinary charge to verify the single-exclusion premise.
    changes = 0
    for i in range(stop, n):
        observed = literal(tree, i)
        ordinary = sum(d * comb(i, j) for j, d in enumerate(diffs))
        if observed != ordinary:
            assert observed == 0
            changes += 1
        total += observed
    assert changes == 1
    return total


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(item) is tuple and len(item) == 4 for item in data)
    assert len({item[0] for item in data}) == len(data)
    assert any(n in (0, 1) for _, n, _, _ in data)
    assert sum(n >= 10**15 - 9 for _, n, _, _ in data) == 7
    relations = set()
    for label, n, tree, answer in data:
        assert type(label) is str and label.isascii() and label.islower() and label.isalpha()
        assert len(label) <= 20 and type(n) is type(answer) is int and 0 <= n <= 10**15
        result = verify(n, tree, relations)
        assert result == answer, (label, result, answer)
    assert relations == set(REL)
    print("Verified all eight totals and exactly one excluded charge in each long case.")


if __name__ == "__main__":
    main()
