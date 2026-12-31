"""Compare the fleet invoice with literal evaluation and an odometer ledger."""

import operator
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _terms, direct, generate


ARITH = {"+": operator.add, "-": operator.sub, "*": operator.mul}
REL = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
       "!=": operator.ne, ">=": operator.ge, ">": operator.gt}


def structure(expr, conditions):
    if type(expr) is int:
        assert abs(expr) <= 10**6
        return 1, 1, 0
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and expr and type(expr[0]) is str
    op = expr[0]
    if op == "if":
        assert len(expr) == 7 and type(expr[1]) is str and expr[1] in REL
        assert all(type(c) is int and abs(c) <= 10**30 for c in expr[2:5])
        assert expr[5] != expr[6]
        conditions.append(expr)
    else:
        assert len(expr) == 3 and op in ARITH
    left, lh, ld = structure(expr[-2], conditions)
    right, rh, rd = structure(expr[-1], conditions)
    return left + right + 1, max(lh, rh) + 1, ld + rd if op == "*" else max(ld, rd)


def literal(expr, x):
    if type(expr) is int:
        return expr
    if expr == "x":
        return x
    if expr[0] == "if":
        _, op, a, b, c, yes, no = expr
        return literal(yes if REL[op](a * x**2 + b * x + c, 0) else no, x)
    op, left, right = expr
    return ARITH[op](literal(left, x), literal(right, x))


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2
    assert type(result[0]) is int and result[0] == n
    assert result == generate(seed, n)
    conditions = []
    nodes, depth, degree = structure(result[1], conditions)
    assert nodes <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(conditions) == len(set(conditions)) <= 6
    assert any(test[2] != 0 for test in conditions)
    return result[1]


def small_cases():
    exact = overshoot = negative = False
    for i in range(288):
        seed, n = 73 * i - 292, i % 72
        expr = checked(seed, n)
        first, fee, usual, lower, credit, fraction = _terms(seed)
        trips = [2 * site for site in range(first, first + n)]
        goal = -(-(sum(trips) * fraction) // 100)
        covered = 0
        earned = False
        billed = []
        for x, km in enumerate(trips):
            price = fee + km * (lower if earned else usual)
            covered += km
            if not earned and covered >= goal:
                price -= credit
                earned = True
                exact |= covered == goal
                overshoot |= covered > goal
            negative |= price < 0
            assert literal(expr, x) == price, (seed, n, x)
            billed.append(price)
        assert earned == bool(n)
        result = direct(n, expr)
        assert type(result) is int and result == sum(literal(expr, x) for x in range(n))
        assert result == sum(billed)
    assert exact and overshoot and negative


def large_cases():
    n = 10**15
    for seed in (-100, -1, 0, 1, 2, 917):
        expr = checked(seed, n)
        first, fee, usual, lower, credit, fraction = _terms(seed)

        def covered(k):
            # Average of the first and last return distances, times trip count.
            return k * (2 * first + 2 * (first + k - 1)) // 2

        target_percent_km = fraction * covered(n)
        lo, hi = 0, n
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if 100 * covered(mid) >= target_percent_km:
                hi = mid
            else:
                lo = mid
        assert 1 < hi < n - 1
        assert 100 * covered(hi - 1) < target_percent_km <= 100 * covered(hi)
        for x in (0, 1, n // 2, hi - 2, hi - 1, hi, hi + 1, n - 2, n - 1):
            price = fee + 2 * (first + x) * (usual if x < hi else lower)
            if x == hi - 1:
                price -= credit
            assert literal(expr, x) == price, (seed, x)


if __name__ == "__main__":
    small_cases()
    large_cases()
    print("Passed 288 small invoices and sampled charges on six large fleets.")
