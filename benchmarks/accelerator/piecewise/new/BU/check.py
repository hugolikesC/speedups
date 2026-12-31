"""Check the series expression using a separate gross invoice and subsidy."""

import operator
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _contract, direct, generate


RELATIONS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
             "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def dimensions(tree, tests):
    if type(tree) is int:
        assert abs(tree) <= 1_000_000
        return 1, 1, 0
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and tree and type(tree[0]) is str
    op = tree[0]
    if op == "if":
        assert len(tree) == 7 and type(tree[1]) is str and tree[1] in RELATIONS
        assert all(type(c) is int and abs(c) <= 10**30 for c in tree[2:5])
        assert tree[5] != tree[6]
        tests.append(tree[1:5])
    else:
        assert op in ARITHMETIC and len(tree) == 3
    nl, hl, dl = dimensions(tree[-2], tests)
    nr, hr, dr = dimensions(tree[-1], tests)
    return 1 + nl + nr, 1 + max(hl, hr), dl + dr if op == "*" else max(dl, dr)


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2 and result == generate(seed, n)
    assert type(result[0]) is int and result[0] == n
    tests = []
    size, depth, degree = dimensions(result[1], tests)
    assert size <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(tests) == len(set(tests)) <= 6 and any(t[1] for t in tests)
    return result[1]


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        selected = yes if RELATIONS[op](a * x**2 + b * x + c, 0) else no
        return literal(selected, x)
    op, left, right = tree
    return ARITHMETIC[op](literal(left, x), literal(right, x))


def minutes(contract, x):
    chapters = contract[0] + x
    return contract[1] * chapters + comb(chapters, 2)


def invoice(contract, x, cap):
    rate, setup, reuse = contract[3:]
    work = minutes(contract, x)
    gross = rate * work + (reuse if x else setup)
    contribution = min(cap, work) * rate // 2
    return gross - contribution


def verify_point(expr, contract, n, seed, x, cap):
    # At equality the two prices agree. Check the eligibility decision too.
    _, op, a, b, c, _, _ = expr[1][2]
    matched = RELATIONS[op](a * x * x + b * x + c, 0)
    assert matched == (minutes(contract, x) <= cap), (seed, n, x)
    amount = literal(expr, x)
    assert amount == invoice(contract, x, cap), (seed, n, x)
    return amount


def small():
    equal = below = above = False
    for i in range(512):
        seed, n = 19 * i - 95, i % 96
        expr = checked(seed, n)
        contract = _contract(seed)
        cap = minutes(contract, n - 1) * contract[2] // 100 if n else 0
        total = 0
        for x in range(n):
            total += verify_point(expr, contract, n, seed, x, cap)
            time_needed = minutes(contract, x)
            equal |= time_needed == cap
            below |= time_needed < cap
            above |= time_needed > cap
        value = direct(n, expr)
        assert type(value) is int and value == total, (seed, n)
    assert equal and below and above


def large():
    for n in (10**4, 10**7, 10**10, 10**13, 10**15):
        for seed in (-94, 0, 1, 2, 163):
            expr = checked(seed, n)
            contract = _contract(seed)
            cap = minutes(contract, n - 1) * contract[2] // 100
            left, right = 0, n - 1
            while left + 1 < right:
                mid = (left + right) // 2
                if minutes(contract, mid) <= cap:
                    left = mid
                else:
                    right = mid
            assert minutes(contract, left) <= cap < minutes(contract, right)
            assert 1 < left < right < n - 2
            for x in (0, 1, left - 1, left, right, right + 1, n - 2, n - 1):
                verify_point(expr, contract, n, seed, x, cap)


if __name__ == "__main__":
    small()
    large()
    print("Verified 512 short series and boundary samples on 25 large inputs.")
