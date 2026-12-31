"""Check the expression grammar, hourly tariff and boundary conventions."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect(node, conditions):
    """Return expression size, depth and degree."""
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        _, op, a, b, c, left, right = node
        assert op in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert left != right
        conditions.add((op, a, b, c))
    else:
        op, left, right = node
        assert op in ("+", "-", "*")
    count_a, depth_a, degree_a = inspect(left, conditions)
    count_b, depth_b, degree_b = inspect(right, conditions)
    degree = degree_a + degree_b if node[0] == "*" else max(degree_a, degree_b)
    return 1 + count_a + count_b, 1 + max(depth_a, depth_b), degree


def tariff(seed, n):
    sample = generate(seed, n)
    assert type(sample) is tuple and sample == generate(seed, n)
    size, expr = sample
    assert type(size) is int and size == n
    conditions = set()
    count, depth, degree = inspect(expr, conditions)
    assert count <= 95 and depth <= 24 and degree <= 8
    assert len(conditions) == 3 and any(a != 0 for _, a, _, _ in conditions)
    return expr


def cost(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        value = (a * x + b) * x + c
        take = {"<": value < 0, "<=": value <= 0, "==": value == 0,
                "!=": value != 0, ">=": value >= 0, ">": value > 0}[op]
        return cost(yes if take else no, x)
    op, left, right = node
    a, b = cost(left, x), cost(right, x)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def large(seed):
    n = 10**15
    expr = tariff(seed, n)
    base, price = expr[1][1], expr[1][2][2]
    rebate, visit = expr[2][1:]
    last = -rebate[4]
    assert 1 - visit[4] == last and rebate[5] < 0 < visit[5]
    assert price[5] > price[6] > 0

    # Find the first hour reaching half of total wear using an integer root.
    points = n * (n + 1) // 2
    first = (isqrt(1 + 4 * points) - 1) // 2
    if first * (first + 1) < points:
        first += 1
    assert 1 < last < first < n
    assert (first - 1) * first < points <= first * (first + 1)
    hours = (1, last - 1, last, last + 1, n // 2, first - 1, first, first + 1, n - 1, n)
    for hour in hours:
        expected = base + hour * (price[5] if hour >= first else price[6])
        if hour <= last:
            expected += rebate[5]
        if hour == last:
            expected += visit[5]
        assert cost(expr, hour - 1) == expected, (seed, hour)


def main():
    sizes = (0, 1, 2, 3, 19, 20, 24, 25, 26, 49, 50, 51,
             74, 75, 76, 99, 100, 101, 119, 120, 177)
    seeds = (-101, *range(15))
    for seed in seeds:
        for n in sizes:
            expr = tariff(seed, n)
            expected = sum(cost(expr, x) for x in range(n))
            result = direct(n, expr)
            assert type(result) is int and result == expected, (seed, n)
        large(seed)
    # Exactly half the wear for a twenty-hour lease occurs at hour 14.
    rate = tariff(1, 20)[1][2][2]
    assert cost(rate, 12) == rate[6] and cost(rate, 13) == rate[5]
    assert len({generate(s, 100) for s in seeds}) == len(seeds)
    print(f"Matched {len(seeds) * len(sizes)} short leases and {10 * len(seeds)} large-input hours.")


if __name__ == "__main__":
    main()
