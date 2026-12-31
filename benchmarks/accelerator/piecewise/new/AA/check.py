"""Validate the tariff with literal trees and exact rounded block counts."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def inspect(expr, tests):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 1, 1, 0
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "if":
        _, op, a, b, c, left, right = expr
        assert op in REL and left != right
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        tests.append((op, a, b, c))
    else:
        op, left, right = expr
        assert op in OPS
    nl, hl, dl = inspect(left, tests)
    nr, hr, dr = inspect(right, tests)
    return 1 + nl + nr, 1 + max(hl, hr), dl + dr if op == "*" else max(dl, dr)


def checked(seed, n):
    pair = generate(seed, n)
    assert type(pair) is tuple and pair == generate(seed, n)
    length, expr = pair
    assert type(length) is int and length == n and 0 <= length <= 10**15
    tests = []
    nodes, depth, degree = inspect(expr, tests)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert len(tests) == len(set(tests)) == 3
    assert sum(a != 0 for _, a, _, _ in tests) == 2
    return expr


def literal(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        return literal(yes if REL[op](a*x*x + b*x + c, 0) else no, x)
    op, left, right = expr
    return OPS[op](literal(left, x), literal(right, x))


def rounded_blocks(expr, span, x):
    # Round total forecast MW upward before deducting the included block.
    numerator = -expr[1][2] * x * (span - x)
    denominator = span * span
    return max(0, (numerator + denominator - 1) // denominator - 1)


def check_large(seed):
    n = 10**15
    span = n - 1
    expr = checked(seed, n)
    _, base, adjustment = expr[2]
    switch = -adjustment[4]
    points = {0, 1, switch - 1, switch, switch + 1, span // 2, span - 1, span}
    for level in (1, 2):
        lo, hi = 0, span // 2
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if rounded_blocks(expr, span, mid) >= level:
                hi = mid
            else:
                lo = mid
        points.update((lo, hi, span - lo, span - hi))
    counts = set()
    for x in points:
        blocks = rounded_blocks(expr, span, x)
        counts.add(blocks)
        rate = base + (adjustment[5] if x < switch else adjustment[6])
        assert literal(expr, x) == blocks * rate
    assert counts == {0, 1, 2}


def main():
    variants = set()
    for seed in range(-12, 12):
        for n in (0, 1, 2, 3, 4, 5, 8, 13, 20, 41, 64, 101):
            expr = checked(seed, n)
            expected = sum(literal(expr, x) for x in range(n))
            actual = direct(n, expr)
            assert type(actual) is int and actual == expected, (seed, n)
            if n == 101:
                variants.add(expr)
        check_large(seed)
    assert len(variants) > 1
    print("Passed 288 short totals and sampled boundary checks on 24 large inputs.")


if __name__ == "__main__":
    main()
