"""Compare recursive integer evaluation, ordered triples and the direct loops."""

from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(node, indices):
    if type(node) is int:
        return node
    if node[0] == "var":
        return indices[node[1]]
    op, left, right = node
    a, b = evaluate(left, indices), evaluate(right, indices)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def enumerate_sum(bounds, expr, prefix=()):
    if len(prefix) == len(bounds):
        return evaluate(expr, prefix)
    row = bounds[len(prefix)]
    stop = row[0] + sum(c * x for c, x in zip(row[1:], prefix))
    assert 0 <= stop <= 8
    return sum(enumerate_sum(bounds, expr, prefix + (j,)) for j in range(stop))


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0, set()
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 3
        return 1, 1, 1, {node[1]}
    op, x, y = node
    assert op in ("+", "-", "*")
    xn, xd, xp, xv = shape(x)
    yn, yd, yp, yv = shape(y)
    return xn + yn + 1, max(xd, yd) + 1, xp + yp if op == "*" else max(xp, yp), xv | yv


def job(seed, n):
    result = generate(seed, n)
    assert type(result) is tuple and result == generate(seed, n)
    bounds, expr = result
    assert type(bounds) is tuple and bounds == ((n,), (0, 1), (0, 0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(c) is int for c in row)
    count, depth, degree, indices = shape(expr)
    assert count <= 63 and depth <= 24 and degree == 2 and indices == {0, 1, 2}
    assert expr[0] == "*" and expr[1] == expr[2]
    return bounds, expr


def by_route(n, expr):
    # Choose the bays in spatial order and sum elapsed seconds for each group.
    pause = expr[1][1][1]
    eastward = expr[1][1][2][1]
    westward = expr[1][2][1]
    total = 0
    for west, middle, east in combinations(range(n), 3):
        first = pause + sum(eastward for _ in range(west, middle))
        second = sum(westward for _ in range(middle, east))
        total += abs(first - second) ** 2
    return total


def main():
    west_trip = ("*", 6, ("-", ("var", 1), ("var", 2)))
    east_trip = ("*", 8, ("-", ("var", 0), ("var", 1)))
    gap = ("-", ("+", 3, west_trip), east_trip)
    example = (((4,), (0, 1), (0, 0, 1)), ("*", gap, gap))
    # The four pairs of arrival times are (9,8), (9,16), (15,8) and (9,8).
    hand = 1 + 49 + 49 + 1
    assert enumerate_sum(*example) == direct(*example) == hand == 100

    variants = set()
    for seed in (*range(30), -927, 10**24 + 3):
        formula = generate(seed, 0)[1]
        variants.add(formula)
        for n in range(9):
            bounds, expr = job(seed, n)
            assert expr == formula
            actual = direct(bounds, expr)
            assert type(actual) is int
            assert actual == enumerate_sum(bounds, expr) == by_route(n, expr)
    assert len(variants) > 1
    assert job(17, 10**12)[1] == generate(17, 0)[1]
    print("OK")


if __name__ == "__main__":
    main()
