"""Check exact totals and independently count the consecutive rising steps."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def inspect(tree, centers):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1, 0
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        _, rel, a, b, c, left, right = tree
        assert type(rel) is str and rel in REL
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert a or b
        centers.append((-b)//(2*a) if a else (-c)//b)
    else:
        op, left, right = tree
        assert op in OPS
    nl, hl, dl, tl = inspect(left, centers)
    nr, hr, dr, tr = inspect(right, centers)
    degree = dl + dr if tree[0] == "*" else max(dl, dr)
    return nl + nr + 1, max(hl, hr) + 1, degree, tl + tr + (tree[0] == "if")


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, rel, a, b, c, left, right = tree
        return literal(left if REL[rel](a*x*x + b*x + c, 0) else right, x)
    op, left, right = tree
    return OPS[op](literal(left, x), literal(right, x))


def fixed_degree(tree, first, last):
    """Certify the selected branch throughout a closed integer interval."""
    if type(tree) is int:
        return 0
    if tree == "x":
        return 1
    if tree[0] == "if":
        _, rel, a, b, c, yes, no = tree
        # Integer extrema occur at endpoints or next to the vertex.
        points = [first, last]
        if a:
            pivot = (-b) // (2*a)
            points.extend(j for j in (pivot, pivot+1) if first <= j <= last)
        values = [a*j*j + b*j + c for j in points]
        assert max(values) < 0 or min(values) > 0
        return fixed_degree(yes if REL[rel](values[0], 0) else no, first, last)
    op, left, right = tree
    p, q = fixed_degree(left, first, last), fixed_degree(right, first, last)
    return p + q if op == "*" else max(p, q)


def flank(tree, lo, hi):
    if hi <= lo:
        return 0
    assert fixed_degree(tree, lo, hi-1) <= 1
    first, last = literal(tree, lo), literal(tree, hi-1)
    assert first >= last
    return (hi-lo) * (first+last) // 2


def verify(n, expr):
    centers = []
    nodes, depth, degree, tests = inspect(expr, centers)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    lo, hi = max(0, min(centers)-10), min(n, max(centers)+11)
    assert 0 <= lo <= hi <= n and hi-lo <= 32
    total = flank(expr, 0, lo) + flank(expr, hi, n)
    total += sum(literal(expr, x) for x in range(lo, hi))
    if n > 1:
        # Include both joins with the certified nonincreasing flanks.
        rises = [x for x in range(max(1, lo), min(n, hi+1))
                 if literal(expr, x-1) < literal(expr, x)]
        assert 1 <= len(rises) <= 5 and rises[-1] - rises[0] + 1 == len(rises)
    return total, tests


def main():
    data = cases()
    assert type(data) is tuple and len(data) == 8
    assert all(type(item) is tuple and len(item) == 4 for item in data)
    assert len({item[0] for item in data}) == 8
    assert any(n <= 1 for _, n, _, _ in data)
    assert sum(n >= 10**15 - 8 for _, n, _, _ in data) == 7
    largest = 0
    for label, n, expr, expected in data:
        assert type(label) is str and label.isascii() and label.islower() and label.isalpha()
        assert len(label) <= 20 and type(n) is type(expected) is int and 0 <= n <= 10**15
        actual, tests = verify(n, expr)
        largest = max(largest, tests)
        assert actual == expected, (label, actual, expected)
    assert largest >= 2
    print("Verified eight totals and one short increasing run in each of seven long cases.")


if __name__ == "__main__":
    main()
