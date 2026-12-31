"""Check the workload against literal expressions and independent job counts."""

from math import comb
from operator import eq, gt, lt
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


TESTS = {"==": eq, ">": gt, "<": lt}


def dimensions(node, conditions):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        assert type(op) is str and op in TESTS and yes != no
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        conditions.append((op, a, b, c))
    else:
        op, yes, no = node
        assert op in ("+", "-", "*")
    d1, h1, s1 = dimensions(yes, conditions)
    d2, h2, s2 = dimensions(no, conditions)
    degree = d1 + d2 if node[0] == "*" else max(d1, d2)
    return degree, 1 + max(h1, h2), 1 + s1 + s2


def literal(node, index):
    if type(node) is int:
        return node
    if node == "x":
        return index
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        take = TESTS[op](a * index**2 + b * index + c, 0)
        return literal(yes if take else no, index)
    op, left, right = node
    x, y = literal(left, index), literal(right, index)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def checked(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and result == generate(seed, n)
    count, expr = result
    assert type(count) is int and 0 <= count <= 10**15 and count == n
    conditions = []
    degree, depth, size = dimensions(expr, conditions)
    assert degree == 2 and depth <= 24 and size <= 95
    assert len(conditions) == len(set(conditions)) == 4
    assert any(a for _, a, _, _ in conditions)
    return expr


def check_large(seed):
    n = 10**15
    expr = checked(seed, n)
    rng = Random(seed)
    start_size, plan_size = rng.randint(3, 9), rng.randint(11, 19)
    install, regular = rng.randint(2, 5), rng.randint(5, 12)
    reduction, credit = rng.randint(1, 3), rng.randint(100, 400)
    # The maximum length is an exact multiple of 100.
    first = rng.randint(20, 40) * (n // 100)
    end = rng.randint(60, 85) * (n // 100)
    limit = plan_size - start_size
    assert 0 < limit < first < end < n
    indices = {0, 1, n - 1, n // 2}
    for event in (limit, first, end):
        indices.update((event - 1, event, event + 1))
    for index in indices:
        size = start_size + index
        amount = install * size
        if index == 0:
            amount -= credit
        if size > plan_size:
            # Two directions for every unordered pair beyond the plan.
            jobs = 2 * (comb(size, 2) - comb(plan_size, 2))
            amount += regular * jobs
            if first <= index < end:
                amount -= reduction * jobs
        assert literal(expr, index) == amount, (seed, index)


def check():
    for seed in range(10):
        for n in range(36):
            expr = checked(seed, n)
            total = direct(n, expr)
            assert type(total) is int
            assert total == sum(literal(expr, x) for x in range(n)), (seed, n)
            if n == 1:
                assert total < 0
    assert len({generate(seed, 24) for seed in range(10)}) > 1
    for seed in (-9, 0, 1, 34, 2**72 + 15):
        check_large(seed)
    print("Passed 360 short totals and five large boundary samples")


if __name__ == "__main__":
    check()
