"""Validate the crop model against a general interpreter on tiny inputs."""

import operator
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(node, point):
    if type(node) is int:
        return node
    if node[0] == "var":
        return point[node[1]]
    op, left, right = node
    operation = {"+": operator.add, "-": operator.sub, "*": operator.mul}[op]
    return operation(evaluate(left, point), evaluate(right, point))


def reference(bounds, expr):
    def visit(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        intercept, *weights = bounds[len(prefix)]
        assert len(weights) == len(prefix)
        stop = intercept + sum(a * b for a, b in zip(weights, prefix))
        assert 0 <= stop <= 8
        return sum(visit(prefix + (pos,)) for pos in range(stop))

    return visit(())


def check_schema(bounds, expr, n):
    assert type(bounds) is tuple and bounds == ((n,), (0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)

    def inspect(node):
        if type(node) is int:
            assert -1000000 <= node <= 1000000
            return 1, 1, 0, set()
        assert type(node) is tuple
        if node[0] == "var":
            assert len(node) == 2 and type(node[1]) is int and node[1] in (0, 1)
            return 1, 1, 1, {node[1]}
        op, x, y = node
        assert op in ("+", "-", "*")
        nx, hx, dx, vx = inspect(x)
        ny, hy, dy, vy = inspect(y)
        degree = dx + dy if op == "*" else max(dx, dy)
        return nx + ny + 1, max(hx, hy) + 1, degree, vx | vy

    nodes, depth, degree, variables = inspect(expr)
    assert nodes <= 63 and depth <= 24 and degree == 2 and variables == {0, 1}


def main():
    # One pixel between the crops, three bytes per pixel. The radii (1,0),
    # (2,0) and (2,1) require canvases of 3 by 5, 5 by 7 and 5 by 9.
    hand = generate(4, 3)
    assert direct(*hand) == reference(*hand) == 3 * (15 + 35 + 45) == 285

    formats = set()
    gaps = set()
    for seed in range(-5, 27):
        sample = generate(seed, 0)[1]
        for n in range(9):
            bounds, expr = generate(seed, n)
            assert generate(seed, n) == (bounds, expr)
            assert expr == sample
            check_schema(bounds, expr, n)
            actual = direct(bounds, expr)
            assert type(actual) is int and actual == reference(bounds, expr)
            assert (actual == 0) == (n < 2)
            formats.add(expr[1])
            gaps.add(expr[2][2][2])
    assert formats == {3, 4, 6, 8} and gaps == {1, 2, 4, 8}

    bounds, expr = generate(4, 10**12)
    check_schema(bounds, expr, 10**12)
    assert expr == hand[1]


if __name__ == "__main__":
    main()
