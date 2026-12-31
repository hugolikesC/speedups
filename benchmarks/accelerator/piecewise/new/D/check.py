"""Check the tree grammar, literal charges and capacity boundaries."""

import operator
import sys
from math import isqrt
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _contract, direct, generate


RELATIONS = {"<": operator.lt, "<=": operator.le, "==": operator.eq,
             "!=": operator.ne, ">=": operator.ge, ">": operator.gt}
ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul}


def shape(expr, conditions):
    if type(expr) is int:
        assert abs(expr) <= 1000000
        return 1, 1, 0
    if type(expr) is str:
        assert expr == "x"
        return 1, 1, 1
    assert type(expr) is tuple and type(expr[0]) is str
    if expr[0] == "if":
        assert len(expr) == 7 and expr[1] in RELATIONS
        assert all(type(k) is int and abs(k) <= 10**30 for k in expr[2:5])
        assert expr[5] != expr[6]
        conditions.add(expr)
    else:
        assert len(expr) == 3 and expr[0] in ARITHMETIC
    a, b, c = shape(expr[-2], conditions)
    d, e, f = shape(expr[-1], conditions)
    return 1 + a + d, 1 + max(b, e), c + f if expr[0] == "*" else max(c, f)


def checked(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and len(data) == 2 and data == generate(seed, n)
    assert type(data[0]) is int and data[0] == n
    conditions = set()
    size, depth, degree = shape(data[1], conditions)
    assert size <= 95 and depth <= 24 and degree <= 8
    assert 2 <= len(conditions) <= 6 and any(t[2] for t in conditions)
    return data[1], conditions


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        hit = RELATIONS[op](a * x * x + b * x + c, 0)
        return literal(yes if hit else no, x)
    op, left, right = tree
    return ARITHMETIC[op](literal(left, x), literal(right, x))


def invoice(contract, n, x):
    # Work in scaled slots. Count complete bags first and bill the two
    # carriers separately, without deriving thresholds from the tree.
    size, capacity, peak, standard, early, late = contract
    span = max(n - 1, 1)
    available = capacity * span**2 - 4 * peak * x * (span - x)
    booked = min(2, available // (size * span**2))
    assert 0 <= booked <= 2
    alternate = standard + (early if 2 * x < n else late)
    return size * (booked * standard + (2 - booked) * alternate), booked


def check():
    for i in range(256):
        n, seed = i % 64, i * 151 - 827
        expr, _ = checked(seed, n)
        contract = _contract(seed)
        charges = tuple(literal(expr, x) for x in range(n))
        assert charges == tuple(invoice(contract, n, x)[0] for x in range(n))
        result = direct(n, expr)
        assert type(result) is int and result == sum(charges), (seed, n)

    n = 10**15
    for seed in (-33, 0, 1, 2, 103):
        expr, conditions = checked(seed, n)
        contract = _contract(seed)
        points = {0, 1, n // 2 - 1, n // 2, n - 2, n - 1}
        for _, _, a, b, c, _, _ in conditions:
            if a:
                disc = isqrt(b * b - 4 * a * c)
                for root in ((-b - disc) // (2 * a), (-b + disc) // (2 * a)):
                    points.update(x for x in range(root - 2, root + 3) if 0 <= x < n)
        booked_counts = set()
        for x in points:
            expected, booked = invoice(contract, n, x)
            booked_counts.add(booked)
            assert literal(expr, x) == expected, (seed, x)
        assert booked_counts == {0, 1, 2}
    print("Passed 256 small totals and sampled boundary checks at five large inputs.")


if __name__ == "__main__":
    check()
