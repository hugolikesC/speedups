"""Check construction delivery charges by interpreting the original quote."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def shape(node, guards):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and node and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7
        _, test, a, b, c, yes, no = node
        assert type(test) is str and test in ("<=", ">=")
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert yes != no
        guards.append(node)
    else:
        assert len(node) == 3 and node[0] in ("+", "*")
    ln, ld, lk = shape(node[-2], guards)
    rn, rd, rk = shape(node[-1], guards)
    degree = lk + rk if node[0] == "*" else max(lk, rk)
    return 1 + ln + rn, 1 + max(ld, rd), degree


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, relation, a, b, c, yes, no = node
        q = a * x**2 + b * x + c
        hit = q <= 0 if relation == "<=" else q >= 0
        return literal(yes if hit else no, x)
    left = literal(node[1], x)
    right = literal(node[2], x)
    return left + right if node[0] == "+" else left * right


def inspect(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and len(result) == 2 and result == generate(seed, n)
    assert type(result[0]) is int and result[0] == n and 0 <= n <= 10**15
    expr = result[1]
    guards = []
    nodes, depth, degree = shape(expr, guards)
    assert nodes <= 95 and depth <= 24 and degree == 1
    assert len(guards) == len(set(guards)) == 2
    lift, traffic = guards
    assert lift[:3] == ("if", "<=", 1) and lift[6] == 0
    assert traffic[:4] == ("if", ">=", 0, 1) and traffic[6] == 0
    station = -lift[3] // 2
    assert lift[3] == -2 * station
    assert station in {max(n - 1, 0) * k // 10 for k in range(3, 8)}
    assert -traffic[4] in {(n * k + 9) // 10 for k in range(4, 9)}
    reach2 = station**2 - lift[4]
    assert reach2 in {r*r - h*h for h in range(3, 8) for r in range(8, 19)}
    dispatch, rate = expr[1][1], expr[1][2][1]
    assert expr == ("+", ("+", dispatch, ("*", rate, ("+", "x", 1))), ("+", lift, traffic))
    assert 12500 <= dispatch <= 18500 and 8 <= rate <= 22
    assert -6500 <= lift[5] <= -3000 and 900 <= traffic[5] <= 2500
    return expr


def check_large(seed, n):
    expr = inspect(seed, n)
    lift, traffic = expr[2][1:]
    middle = -lift[3] // 2
    half_width = isqrt(middle**2 - lift[4])
    first, last = middle - half_width, middle + half_width
    crossing = -traffic[4]
    assert 0 < first < last < n - 1 and 0 < crossing < n - 1
    points = {0, middle, n - 1}
    for edge in (first, last, crossing):
        points.update((edge - 1, edge, edge + 1))
    for x in points:
        expected = expr[1][1] + (x + 1) * expr[1][2][1]
        if first <= x <= last:
            expected += lift[5]
        if x >= crossing:
            expected += traffic[5]
        assert literal(expr, x) == expected
    return len(points)


def main():
    # Station 9, setback 6, reach 10. The 17 included bays run from 1 to 17.
    lift = ("if", "<=", 1, -18, 17, -4000, 0)
    traffic = ("if", ">=", 0, 1, -10, 1500, 0)
    expr = ("+", ("+", 15000, ("*", 10, ("+", "x", 1))), ("+", lift, traffic))
    assert direct(20, expr) == sum(literal(expr, x) for x in range(20)) == 249100
    assert [literal(expr, x) for x in (0, 1, 9, 10, 17, 18)] == [
        15010, 11020, 11100, 12610, 12680, 16690
    ]

    for n in range(100):
        for seed in (0, n + 10, -2 * n - 37, 10**30 + n):
            expr = inspect(seed, n)
            total = direct(n, expr)
            assert type(total) is int and total == sum(literal(expr, x) for x in range(n))
            assert generate(seed, n) == (n, expr)
    assert len({generate(seed, 200)[1] for seed in range(8)}) > 1
    sampled = sum(check_large(seed, n) for seed in range(-5, 10)
                  for n in (10**15 - 1, 10**15))
    print("Hand invoice, 400 literal comparisons and", sampled, "large point checks passed.")


if __name__ == "__main__":
    main()
