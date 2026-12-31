"""General nested-loop oracle and independent geometric checks."""

from operator import add, mul, sub
from os.path import abspath, dirname
from random import Random
import sys

sys.path.insert(0, dirname(abspath(__file__)))
from workload import direct, generate


def exhaustive(bounds, expr):
    """Expand only tiny inputs, without assuming any particular expression."""
    operations = {"+": add, "-": sub, "*": mul}

    def value(node, point):
        if type(node) is int:
            return node
        if node[0] == "var":
            return point[node[1]]
        op, left, right = node
        return operations[op](value(left, point), value(right, point))

    def visit(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        base, *weights = bounds[len(prefix)]
        stop = base + sum(k * x for k, x in zip(weights, prefix))
        assert 0 <= stop <= 8
        return sum(visit(prefix + (x,)) for x in range(stop))

    return visit(())


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0, set()
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and node[1] in (0, 1)
        return 1, 1, 1, {node[1]}
    op, left, right = node
    assert op in ("+", "-", "*")
    n, height, d, axes = shape(left)
    m, depth, e, other = shape(right)
    degree = d + e if op == "*" else max(d, e)
    return 1 + n + m, 1 + max(height, depth), degree, axes | other


def doubled_score(seed, n):
    # A quarter turn forms a right isosceles triangle about the pivot.
    # Squared radii in half-pixel units sum to twice the pixel-squared score.
    rng = Random(seed)
    u = 2 * (rng.getrandbits(6) - 16)
    v = 2 * (rng.getrandbits(6) - 16)
    return sum((2*x + 1 - u)**2 + (2*y + 1 - v)**2
               for y in range(n) for x in range(y + 1))


def hand_check():
    # Around pivot (1, 1), the three rows contribute 1, 1+1 and 5+5+9.
    bounds = ((3,), (1, 1))
    dx = ("-", 1, ("+", ("var", 0), ("var", 1)))
    dy = ("+", 0, ("-", ("var", 1), ("var", 0)))
    expr = ("+", ("*", dx, dx), ("*", dy, dy))
    assert exhaustive(bounds, expr) == direct(bounds, expr) == 22


def check():
    hand_check()
    seen = set()
    for seed in (-347, *range(32), 10**100 + 13):
        reference = generate(seed, 0)[1]
        size, depth, degree, axes = shape(reference)
        assert size <= 63 and depth <= 24 and degree == 2 and axes == {0, 1}
        for n in range(9):
            job = generate(seed, n)
            assert type(job) is tuple and job == generate(seed, n)
            bounds, expr = job
            assert bounds == ((n,), (1, 1)) and expr == reference
            assert type(bounds) is tuple and all(type(row) is tuple for row in bounds)
            assert all(type(k) is int for row in bounds for k in row)
            result = direct(bounds, expr)
            assert type(result) is int and result == exhaustive(bounds, expr)
            assert 2 * result == doubled_score(seed, n)
            seen.add(job)
    assert len(seen) >= 150

    # Generation only. Neither arithmetic evaluator sees this size.
    bounds, expr = generate(81, 10**12)
    assert bounds == ((10**12,), (1, 1)) and expr == generate(81, 1)[1]
    print("Passed", len(seen), "distinct tiny jobs, hand calculation and generation at the size limit.")


if __name__ == "__main__":
    check()
