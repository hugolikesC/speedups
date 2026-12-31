"""Verify the schema, literal costs and integer staffing boundaries."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def dimensions(node, conditions):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7 and node[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(v) is int and abs(v) <= 10**30 for v in node[2:5])
        assert node[5] != node[6]
        conditions.add(node)
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    a, h, p = dimensions(node[-2], conditions)
    b, k, q = dimensions(node[-1], conditions)
    return (a + b if node[0] == "*" else max(a, b)), 1 + max(h, k), 1 + p + q


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, test, a, b, c, yes, no = node
        v = a * x * x + b * x + c
        truth = {"<": v < 0, "<=": v <= 0, "==": v == 0, "!=": v != 0,
                 ">=": v >= 0, ">": v > 0}
        return literal(yes if truth[test] else no, x)
    op, left, right = node
    a, b = literal(left, x), literal(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def validated(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and data == generate(seed, n)
    size, expr = data
    assert type(size) is int and size == n and 0 <= n <= 10**15
    conditions = set()
    degree, depth, count = dimensions(expr, conditions)
    assert degree <= 8 and depth <= 24 and count <= 95
    assert 2 <= len(conditions) <= 6 and any(c[2] != 0 for c in conditions)
    return expr


def staffing_interval(n, rule):
    # Four times the pressure equals span squared minus (2x-span) squared.
    span = n - 1
    radius = isqrt(span * span + 4 * rule[4])
    start = (span - radius + 1) // 2
    end = (span + radius) // 2
    return start, end


def check_large(seed):
    n = 10**15
    expr = validated(seed, n)
    _, windows, fee = expr
    lower = windows[6]
    lo, hi = staffing_interval(n, lower)
    first, last = staffing_interval(n, windows)
    change = -fee[4]
    assert 0 < lo < first < last < hi < n - 1
    assert 0 < change < n
    points = (0, lo - 1, lo, first - 1, first, n // 2, last, last + 1,
              hi, hi + 1, change - 1, change, n - 1)
    for x in points:
        desks = lower[6]
        if lo <= x <= hi:
            desks = lower[5]
        if first <= x <= last:
            desks = windows[5]
        rate = fee[6] if x >= change else fee[5]
        assert literal(expr, x) == desks * rate, (seed, x)


def check():
    comparisons = 0
    for seed in range(-7, 7):
        for n in (*range(20), 31, 48, 101, 250):
            expr = validated(seed, n)
            total = direct(n, expr)
            assert type(total) is int
            assert total == sum(literal(expr, x) for x in range(n)), (seed, n)
            comparisons += 1
        check_large(seed)
    assert generate(7, 1000) != generate(8, 1000)
    print(f"{comparisons} small totals and 182 long-session point checks")


if __name__ == "__main__":
    check()
