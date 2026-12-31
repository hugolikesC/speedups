"""Small exhaustive checks and an independent count of link traversals."""

from math import comb
from operator import add, mul, sub
from os.path import abspath, dirname
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import direct, generate


def value(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, left, right = expr
    f = {"+": add, "-": sub, "*": mul}[op]
    return f(value(left, point), value(right, point))


def exhaustive(bounds, expr):
    def descend(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(c * x for c, x in zip(row[1:], prefix))
        assert 0 <= stop <= 8
        return sum(descend(prefix + (i,)) for i in range(stop))

    return descend(())


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0, set()
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 3
        return 1, 1, 1, {node[1]}
    op, left, right = node
    assert op in ("+", "-", "*")
    n, depth, a, x = shape(left)
    m, height, b, y = shape(right)
    return n + m + 1, max(depth, height) + 1, a + b if op == "*" else max(a, b), x | y


def hand_example():
    train = ("*", 120, ("-", ("var", 1), ("var", 2)))
    bus = ("*", 180, ("-", ("var", 0), ("var", 1)))
    expr = ("+", ("+", train, bus), 300)
    bounds = ((4,), (0, 1), (0, 0, 1))
    # One journey ends at stop 2 and the other three end at stop 3.
    points = ((2, 1, 0), (3, 1, 0), (3, 2, 0), (3, 2, 1))
    assert tuple(value(expr, point) for point in points) == (600, 780, 720, 600)
    assert direct(bounds, expr) == exhaustive(bounds, expr) == 2700


def check():
    hand_example()
    seen = set()
    for seed in (-771, *range(32), 10**90 + 47):
        expected_tree = generate(seed, 0)[1]
        count, depth, degree, positions = shape(expected_tree)
        assert count <= 63 and depth <= 24 and degree == 1 and positions == {0, 1, 2}
        legs, change = expected_tree[1], expected_tree[2]
        rail, road = legs[1][1], legs[2][1]
        assert 0 < rail < road and change > 0
        assert value(expected_tree, (3, 1, 0)) == rail + change + 2 * road
        assert value(expected_tree, (3, 2, 0)) == 2 * rail + change + road
        for n in range(9):
            job = generate(seed, n)
            assert type(job) is tuple and generate(seed, n) == job
            bounds, expr = job
            assert type(bounds) is tuple and bounds == ((n,), (0, 1), (0, 0, 1))
            assert all(type(r) is tuple and all(type(k) is int for k in r) for r in bounds)
            assert expr == expected_tree
            actual = direct(*job)
            assert type(actual) is int and actual == exhaustive(*job)
            # Each triple has one link per leg. Each extra interior stop on
            # either chosen leg corresponds to one ordered set of four stops.
            journeys = comb(n, 3)
            links = journeys + comb(n, 4)
            assert actual == journeys * change + links * (rail + road)
            seen.add(job)
    assert len(seen) >= 150

    # Only inspect the inputs at the maximum size.
    bounds, expr = generate(207, 10**12)
    assert bounds == ((10**12,), (0, 1), (0, 0, 1))
    assert expr == generate(207, 1)[1]


if __name__ == "__main__":
    check()
