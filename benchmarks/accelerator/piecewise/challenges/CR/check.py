"""Check the eight totals directly from the expanded expression trees."""

from math import comb
import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stress import cases


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
TESTS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
         "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def inspect(tree, guards):
    """Check all nodes, returning degree, depth and size without deduplication."""
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 0, 1, 1
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    op = tree[0]
    if op == "if":
        assert len(tree) == 7
        _, relation, a, b, c, left, right = tree
        assert type(relation) is str and relation in TESTS
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        # Squared root separation is (b*b - 4*a*c) / (a*a).
        assert 0 < b*b - 4*a*c < a*a
        guards.append((relation, (-b) // (2*a)))
    else:
        assert op in OPS and len(tree) == 3
        _, left, right = tree
    d, h, s = inspect(left, guards)
    e, j, t = inspect(right, guards)
    return (d+e if op == "*" else max(d, e)), 1+max(h, j), 1+s+t


def cost(tree, x, outside=False):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, relation, a, b, c, yes, no = tree
        # Beyond both roots the polynomial always has the sign of a.
        value = a if outside else a*x*x + b*x + c
        branch = yes if TESTS[relation](value, 0) else no
        return cost(branch, x, outside)
    op, left, right = tree
    return OPS[op](cost(left, x, outside), cost(right, x, outside))


def total(n, tree, degree, points):
    # The unrestricted outside expression is a polynomial. Sum its Newton
    # basis using sum(comb(x, j) for x in range(n)) == comb(n, j+1).
    values = [cost(tree, x, True) for x in range(degree+1)]
    result = 0
    for j in range(degree+1):
        result += comb(n, j+1) * values[0]
        values = [b-a for a, b in zip(values, values[1:])]
    for x in points:
        if 0 <= x < n:
            result += cost(tree, x) - cost(tree, x, True)
    return result


def check():
    batch = cases()
    assert type(batch) is tuple and len(batch) == 8
    labels = set()
    relations = set()
    long_count = 0
    short = multi = False
    for record in batch:
        assert type(record) is tuple and len(record) == 4
        label, n, tree, expected = record
        assert type(label) is str and label.isascii() and label.isalpha()
        assert label.islower() and len(label) <= 12 and label not in labels
        labels.add(label)
        assert type(n) is int and 0 <= n <= 10**15
        assert type(expected) is int
        long_count += n >= 10**15 - 100
        short |= n <= 1
        guards = []
        degree, depth, size = inspect(tree, guards)
        assert degree <= 8 and depth <= 24 and size <= 95 and guards
        multi |= len(guards) > 1
        relations.update(op for op, _ in guards)

        # Both roots are strictly within half a unit of their vertex.
        # Only the two bracketing integers need individual checks.
        points = {x for _, floor in guards for x in (floor, floor+1)}
        answer = total(n, tree, degree, points)
        assert answer == expected, (label, answer, expected)

        # Check the independent summation against literal windows at the
        # origin, every vertex and the last included and first excluded index.
        for center in points | {0, n}:
            lo, hi = max(0, center-4), max(0, center+5)
            window = total(hi, tree, degree, points) - total(lo, tree, degree, points)
            assert window == sum(cost(tree, x) for x in range(lo, hi)), label
    assert long_count >= 3 and short and multi and relations == set(TESTS)
    print("Eight totals, all six comparisons and local windows verified.")


if __name__ == "__main__":
    check()
