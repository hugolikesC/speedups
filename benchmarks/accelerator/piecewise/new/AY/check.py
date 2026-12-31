"""Check the expression against the direct loop and a two-block energy bill."""

import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _tariff, direct, generate


OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}
REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def shape(tree, tests):
    if type(tree) is int:
        assert abs(tree) <= 10**6
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and tree and type(tree[0]) is str
    op = tree[0]
    if op == "if":
        assert len(tree) == 7 and type(tree[1]) is str and tree[1] in REL
        assert all(type(v) is int and abs(v) <= 10**30 for v in tree[2:5])
        assert tree[5] != tree[6]
        tests.append(tree[1:5])
    else:
        assert op in OPS and len(tree) == 3
    nl, hl, dl = shape(tree[-2], tests)
    nr, hr, dr = shape(tree[-1], tests)
    return nl + nr + 1, max(hl, hr) + 1, dl + dr if op == "*" else max(dl, dr)


def checked(seed, n):
    pair = generate(seed, n)
    assert type(pair) is tuple and len(pair) == 2 and pair == generate(seed, n)
    assert type(pair[0]) is int and pair[0] == n
    tests = []
    size, depth, degree = shape(pair[1], tests)
    assert size <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(tests) == len(set(tests)) <= 6
    assert any(a != 0 for _, a, _, _ in tests)
    return pair[1]


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        selected = yes if REL[op](a * x**2 + b * x + c, 0) else no
        return literal(selected, x)
    op, left, right = tree
    return OPS[op](literal(left, x), literal(right, x))


def meter(plan, n, x):
    low, reserved, base, extra, watch, critical, moderate, severe = plan
    delivered = low + x
    standard = min(delivered, reserved)
    energy = standard * base + (delivered - standard) * (base + extra)
    rated = max(reserved, low + n - 1)
    level = sum(100 * delivered**2 > t * rated**2 for t in (watch, critical))
    return energy + (0, moderate, severe)[level]


def small():
    ties = set()
    for i in range(384):
        seed, n = 47 * i - 235, i % 128
        expr = checked(seed, n)
        plan = _tariff(seed)
        low, reserved = plan[:2]
        rated = max(reserved, low + n - 1)
        total = 0
        for x in range(n):
            cost = literal(expr, x)
            assert cost == meter(plan, n, x), (seed, n, x)
            total += cost
            for j in (4, 5):
                if 100 * (low + x)**2 == plan[j] * rated**2:
                    ties.add(j)
        value = direct(n, expr)
        assert type(value) is int and value == total, (seed, n)
    assert ties == {4, 5}


def large():
    n = 10**15
    for seed in (-83, -1, 0, 1, 2, 95, 364):
        expr = checked(seed, n)
        plan = _tariff(seed)
        low, reserved = plan[:2]
        rated = low + n - 1
        cuts = [reserved - low + 1]
        # Locate the first billed hour using unrounded percentages.
        for share in plan[4:6]:
            left, right = 0, n - 1
            while left + 1 < right:
                mid = (left + right) // 2
                if 100 * (low + mid)**2 > share * rated**2:
                    right = mid
                else:
                    left = mid
            assert 100 * (low + left)**2 <= share * rated**2 < 100 * (low + right)**2
            cuts.append(right)
        assert 1 < cuts[0] < cuts[1] < cuts[2] < n - 2
        points = {0, 1, n // 2, n - 2, n - 1}
        for cut in cuts:
            points.update(range(cut - 2, cut + 3))
        for x in points:
            assert literal(expr, x) == meter(plan, n, x), (seed, n, x)


if __name__ == "__main__":
    small()
    large()
    print("Verified 384 small bills, both exact ties and seven sampled large schedules.")
