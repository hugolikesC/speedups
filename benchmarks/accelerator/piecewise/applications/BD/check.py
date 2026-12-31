"""Check the expression contract, literal payouts and large tier boundaries."""

from pathlib import Path
import operator
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


TEST = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
        "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
MATH = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def dimensions(tree, rules):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        _, op, a, b, c, left, right = tree
        assert op in TEST and left != right
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        rules.append((op, a, b, c))
    else:
        op, left, right = tree
        assert op in MATH
    nl, hl, dl = dimensions(left, rules)
    nr, hr, dr = dimensions(right, rules)
    return 1 + nl + nr, 1 + max(hl, hr), dl + dr if op == "*" else max(dl, dr)


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        return literal(yes if TEST[op](a*x*x + b*x + c, 0) else no, x)
    op, left, right = tree
    return MATH[op](literal(left, x), literal(right, x))


def checked(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and args == generate(seed, n)
    length, tree = args
    assert type(length) is int and length == n and 0 <= n <= 10**15
    rules = []
    count, depth, degree = dimensions(tree, rules)
    assert count <= 95 and depth <= 24 and degree <= 8
    assert len(rules) == len(set(rules)) == 3
    assert all(a != 0 for _, a, _, _ in rules)
    return tree


def first_day(n, first, gain, target):
    # Sum previous shipments as a progression of daily counts.
    lo, hi = 0, n
    while lo < hi:
        day = (lo + hi) // 2
        shipped = day * (first + first + (day - 1)*gain) // 2
        if shipped < target:
            lo = day + 1
        else:
            hi = day
    return lo


def check_large(seed):
    n = 10**15
    tree = checked(seed, n)
    enhanced, ordinary = tree[5:]
    premium = enhanced[1][1]
    standard = ordinary[5][1]
    bonus = enhanced[2][5]
    parcels = enhanced[1][2]
    first, gain = parcels[1], parcels[2][1]
    start = first_day(n, first, gain, -ordinary[4])
    upgrade = first_day(n, first, gain, -tree[4])
    assert 0 < start < upgrade < n-1 and premium > standard > 0 and bonus > 0
    points = (0, start-1, start, start+1, (start+upgrade)//2,
              upgrade-1, upgrade, upgrade+1, n-1)
    for day in points:
        rate = premium if day >= upgrade else standard if day >= start else 0
        expected = rate * (first + day*gain) + (bonus if day == upgrade else 0)
        assert literal(tree, day) == expected, (seed, day)


def main():
    distinct = set()
    for seed in range(32):
        for n in (0, 1, 2, 3, 4, 5, 6, 7, 11, 23, 44, 84, 133):
            tree = checked(seed, n)
            expected = sum(literal(tree, day) for day in range(n))
            actual = direct(n, tree)
            assert type(actual) is int and actual == expected, (seed, n)
            if n == 44:
                distinct.add(tree)
        check_large(seed)
    assert len(distinct) > 1
    print("Passed 416 small campaign totals and sampled 32 large campaigns.")


if __name__ == "__main__":
    main()
