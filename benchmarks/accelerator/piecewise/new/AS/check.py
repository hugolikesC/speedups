"""Check the input grammar, direct total and both sides of each tariff change."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from workload import direct, generate


def shape(node, conditions):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 0, 1, 1
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple
    if node[0] == "if":
        assert len(node) == 7 and node[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(c) is int and abs(c) <= 10**30 for c in node[2:5])
        assert node[5] != node[6]
        conditions.add(node)
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    a, h, m = shape(node[-2], conditions)
    b, k, p = shape(node[-1], conditions)
    degree = a + b if node[0] == "*" else max(a, b)
    return degree, 1 + max(h, k), 1 + m + p


def evaluate(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, relation, a, b, c, yes, no = node
        v = (a * x + b) * x + c
        tests = {"<": v < 0, "<=": v <= 0, "==": v == 0,
                 "!=": v != 0, ">=": v >= 0, ">": v > 0}
        return evaluate(yes if tests[relation] else no, x)
    left, right = evaluate(node[1], x), evaluate(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    assert node[0] == "*"
    return left * right


def validated(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and data == generate(seed, n)
    size, expr = data
    assert type(size) is int and size == n and 0 <= size <= 10**15
    tests = set()
    degree, depth, count = shape(expr, tests)
    assert degree <= 8 and depth <= 24 and count <= 95
    assert 2 <= len(tests) <= 6 and any(test[2] != 0 for test in tests)
    return expr


def check_large(seed):
    n = 10**15
    expr = validated(seed, n)
    _, opening, (_, (_, fee, rebate), (_, _, price)) = expr
    covered = -rebate[4]
    allowance = -price[4] // 2
    last = (isqrt(1 + 8 * allowance) - 1) // 2
    assert 0 < covered < n and 0 < last < n - 1
    assert last * (last + 1) // 2 <= allowance < (last + 1) * (last + 2) // 2
    for x in (0, 1, covered - 1, covered, last - 1, last, last + 1, n - 1):
        line = x + 1
        expected = fee + (opening[5] if line == 1 else 0)
        if line <= covered:
            expected += rebate[5]
        expected += (line - 1) * (price[5] if x <= last else price[6])
        assert evaluate(expr, x) == expected, (seed, x)


def check():
    small = 0
    for seed in range(-6, 6):
        for n in (*range(22), 31, 64, 159):
            expr = validated(seed, n)
            actual = direct(n, expr)
            expected = sum(evaluate(expr, x) for x in range(n))
            assert type(actual) is int and actual == expected, (seed, n)
            small += 1
        check_large(seed)
    assert generate(12, 90) != generate(13, 90)
    print(f"{small} small totals and 96 large point comparisons")


if __name__ == "__main__":
    check()
