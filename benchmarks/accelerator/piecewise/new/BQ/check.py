"""Validate generated formulas, short runs and large monthly invoices."""

from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(node, guards):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert type(op) is str and op in (">=", ">", "<")
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert left != right
        guards.append((op, a, b, c))
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    a, h, i = validate(left, guards)
    b, k, j = validate(right, guards)
    return (a + b if node[0] == "*" else max(a, b)), 1 + max(h, k), 1 + i + j


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        score = a * x**2 + b * x + c
        hit = {">=": score >= 0, ">": score > 0, "<": score < 0}[op]
        return literal(yes if hit else no, x)
    op, left, right = node
    u, v = literal(left, x), literal(right, x)
    if op == "*":
        return u * v
    return u + v if op == "+" else u - v


def checked(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and args == generate(seed, n)
    count, expr = args
    assert type(count) is int and count == n and 0 <= n <= 10**15
    guards = []
    degree, depth, size = validate(expr, guards)
    assert degree == 2 and depth <= 24 and size <= 95
    assert len(guards) == len(set(guards)) == 3
    assert any(a != 0 for _, a, _, _ in guards)
    return expr


def check_large(seed):
    n = 10**15
    expr = checked(seed, n)
    rng = Random(seed)
    start, growth = rng.randint(80, 180), rng.randint(6, 24)
    price, step = 10 * rng.randint(120, 230), 10 * rng.randint(1, 4)
    guarantee = start * price // 10 + rng.randint(5000, 35000)
    limit, staffing = rng.randint(240, 500), rng.randint(8000, 25000)
    booking = rng.randint(20, 45)
    increase = rng.randint(10, 30)
    full_price = (n // 100) * rng.randint(20, 40)

    # Locate the first revenue-share month using gross cents alone.
    lo, hi = 0, n - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if (start + mid * growth) * (price + mid * step) >= 10 * guarantee:
            hi = mid
        else:
            lo = mid + 1
    second_desk = (limit - start) // growth + 1
    assert 0 < min(lo, second_desk) <= max(lo, second_desk) < full_price < n - 1
    months = {0, 1, n // 2, n - 1}
    for switch in (lo, second_desk, full_price):
        months.update((switch - 1, switch, switch + 1))
    for month in months:
        quantity = start + growth * month
        gross = quantity * (price + step * month)
        rent = max(guarantee, gross // 10)
        charges = quantity * booking
        if month >= full_price:
            charges += quantity * increase
        if month >= second_desk:
            charges += staffing
        assert literal(expr, month) == gross - rent - charges, (seed, month)


def check():
    for seed in range(8):
        for n in range(42):
            expr = checked(seed, n)
            actual = direct(n, expr)
            assert type(actual) is int
            assert actual == sum(literal(expr, x) for x in range(n)), (seed, n)
    assert len({generate(seed, 20) for seed in range(8)}) > 1
    for seed in (-101, 0, 1, 37, 2**72 + 1):
        check_large(seed)
    print("Passed 336 literal totals and five large invoice controls")


if __name__ == "__main__":
    check()
