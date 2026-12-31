"""Check nightly invoices and both edges of the volume discount."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def dimensions(node, guards):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and node and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7
        _, test, a, b, c, left, right = node
        assert type(test) is str and test in ("<", ">", ">=")
        assert all(type(z) is int and abs(z) <= 10**30 for z in (a, b, c))
        assert left != right
        guards.append(node)
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
        _, left, right = node
    n1, d1, k1 = dimensions(left, guards)
    n2, d2, k2 = dimensions(right, guards)
    k = k1 + k2 if node[0] == "*" else max(k1, k2)
    return 1 + n1 + n2, 1 + max(d1, d2), k


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, test, a, b, c, yes, no = node
        value = a * x**2 + b * x + c
        hit = {"<": value < 0, ">": value > 0, ">=": value >= 0}[test]
        return literal(yes if hit else no, x)
    a, b = literal(node[1], x), literal(node[2], x)
    if node[0] == "*":
        return a * b
    if node[0] == "+":
        return a + b
    return a - b


def inspect(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and len(args) == 2 and args == generate(seed, n)
    assert type(args[0]) is int and args[0] == n and 0 <= n <= 10**15
    expr = args[1]
    guards = []
    size, depth, degree = dimensions(expr, guards)
    assert size <= 95 and depth <= 24 and degree <= 8
    assert len(guards) == len(set(guards)) == 3
    minimum_rule, rate, overflow = guards
    assert expr == ("+", ("*", minimum_rule, rate), overflow)
    minimum = minimum_rule[5]
    capacity = 1 - overflow[4]
    extra = overflow[5][1]
    reduced, ordinary = rate[5:]
    target = n - rate[4]
    stock = ("+", "x", 1)
    assert minimum_rule == ("if", "<", 0, 1, 1 - minimum, minimum, stock)
    assert overflow == ("if", ">", 0, 1, 1 - capacity, ("*", extra, ("-", stock, capacity)), 0)
    assert rate[:4] == ("if", ">=", -1, n - 1)
    assert 2 <= minimum <= 5 and 12 <= capacity <= 28 and 6 <= extra <= 20
    assert 70 <= ordinary <= 140 and 15 <= ordinary - reduced <= 35
    peak = (n // 2 + 1) * ((n + 1) // 2)
    assert any(target == max(30, -(-peak * p // 100)) for p in range(40, 81))
    return expr, minimum, capacity, extra, reduced, ordinary, target


def large(seed):
    n = 10**15
    expr, minimum, capacity, extra, reduced, ordinary, target = inspect(seed, n)
    # Solve k*(n+1-k) >= target exactly for the closed interval of crate counts.
    span = n + 1
    first = (span - isqrt(span * span - 4 * target) + 1) // 2
    last = span - first
    assert capacity < first < last < n
    points = {1, n, n // 2}
    for center in (minimum, capacity, first, last):
        points.update((center - 1, center, center + 1))
    for k in points:
        price = reduced if first <= k <= last else ordinary
        expected = max(k, minimum) * price + max(0, k - capacity) * extra
        assert literal(expr, k - 1) == expected
    return len(points)


def main():
    for seed in range(320):
        n = seed // 2
        expr = inspect(seed, n)[0]
        total = direct(n, expr)
        assert type(total) is int and total == sum(literal(expr, x) for x in range(n))
        assert generate(seed, n) == (n, expr)

    # At ten nights only the two central inventories meet the target of 30.
    samples = 0
    for seed in (-10**50, -47, 0, 1, 19, 222, 10**50):
        expr, minimum, _, _, reduced, ordinary, target = inspect(seed, 10)
        assert target == 30
        base = 55 + minimum * (minimum - 1) // 2
        assert direct(10, expr) == ordinary * base - 11 * (ordinary - reduced)
        samples += large(seed)
    assert len({generate(seed, 50)[1] for seed in range(8)}) > 1
    print("Passed 320 small invoices, 7 tie checks and", samples, "large samples.")


if __name__ == "__main__":
    main()
