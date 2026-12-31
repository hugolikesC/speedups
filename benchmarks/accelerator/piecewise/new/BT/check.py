"""Structural checks, a literal interpreter and independent boundary probes."""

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
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7 and node[1] in (">=", "<=")
        assert all(type(k) is int and abs(k) <= 10**30 for k in node[2:5])
        assert node[5] != node[6]
        conditions.append(node[1:5])
    else:
        assert node[0] in ("+", "-", "*") and len(node) == 3
    d1, h1, n1 = shape(node[-2], conditions)
    d2, h2, n2 = shape(node[-1], conditions)
    degree = d1 + d2 if node[0] == "*" else max(d1, d2)
    return degree, 1 + max(h1, h2), 1 + n1 + n2


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, relation, a, b, c, yes, no = node
        value = (a * x + b) * x + c
        take = value >= 0 if relation == ">=" else value <= 0
        return literal(yes if take else no, x)
    left, right = literal(node[1], x), literal(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    return left * right


def sample(seed, n):
    pair = generate(seed, n)
    assert type(pair) is tuple and len(pair) == 2 and pair == generate(seed, n)
    size, expr = pair
    assert type(size) is int and size == n
    conditions = []
    degree, depth, nodes = shape(expr, conditions)
    assert degree <= 8 and depth <= 24 and nodes <= 95
    assert len(conditions) == len(set(conditions)) == 3
    assert any(a != 0 for _, a, _, _ in conditions)
    return expr


def large_probes(seed):
    n = 10**15
    expr = sample(seed, n)
    _, rebate, delay = expr
    assert rebate[1:4] == (">=", -1, n)
    # Complete the square to find inclusive integer endpoints without
    # traversing the queue. The admission test becomes (2*x-n)^2 <= D.
    radius = isqrt(n*n + 4*rebate[4])
    first = (n - radius + 1) // 2
    last = (n + radius) // 2
    assert 0 < first < last < n-1
    basic, elevated = rebate[6], rebate[5]
    ordinary, extended = delay[6][5:]
    grace, escalation = ordinary[2][2], extended[2][2][2]
    rate, premium = ordinary[1], extended[2][1]
    assert 0 < grace < escalation < first
    points = {0, n//2, n-1}
    for edge in (grace, escalation, first, last):
        points.update((edge-1, edge, edge+1))
    for x in points:
        expected = elevated if first <= x <= last else basic
        expected += rate * max(0, min(x, escalation) - grace)
        expected += premium * max(0, x - escalation)
        assert literal(expr, x) == expected, (seed, x)
    return len(points)


def main():
    small = probes = 0
    for seed in range(-15, 17):
        for n in (0, 1, 2, 11, 23, 41, 67, 96):
            expr = sample(seed, n)
            got = direct(n, expr)
            assert type(got) is int
            assert got == sum(literal(expr, x) for x in range(n)), (seed, n)
            small += 1
        probes += large_probes(seed)
    print(f"Matched {small} small cases and {probes} large point probes.")


if __name__ == "__main__":
    main()
