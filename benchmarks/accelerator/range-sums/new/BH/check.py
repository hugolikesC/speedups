"""Validate each range expression and reconstruct the calibration marks."""

from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(node, prefix):
    if type(node) is int:
        return node
    if node[0] == "var":
        return prefix[node[1]]
    op, left, right = node
    a = evaluate(left, prefix)
    b = evaluate(right, prefix)
    if op == "*":
        return a * b
    if op == "+":
        return a + b
    return a - b


def exhaustive(bounds, expr):
    def visit(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(row[j + 1] * x for j, x in enumerate(prefix))
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def inspect_node(node, variables):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and node[1] in (0, 1)
        variables.add(node[1])
        return 1, 1, 1
    op, a, b = node
    assert op in ("+", "-", "*")
    n, d, p = inspect_node(a, variables)
    m, e, q = inspect_node(b, variables)
    return n + m + 1, max(d, e) + 1, p + q if op == "*" else max(p, q)


def from_marks(seed, n):
    along = 3 + (seed // 36) % 6
    sideways = 4 - (seed // 4) % 9
    change = (2, -2, 4, -4)[seed % 4]
    x, y = 0, 0
    marks = []
    for _ in range(n):
        marks.append((x, y))
        x += along
        y += sideways
        sideways += change
    return sum((u - x)**2 + (v - y)**2 for (x, y), (u, v) in combinations(marks, 2))


def main():
    seeds = tuple(range(-10, 11)) + (-10**20, 34, 61, 100, 124, 172, 201, 10**20)
    for seed in seeds:
        baseline = generate(seed, 0)[1]
        for n in range(9):
            bounds, expr = generate(seed, n)
            assert generate(seed, n) == (bounds, expr) and expr == baseline
            assert type(bounds) is tuple and bounds == ((n,), (0, 1))
            for row in bounds:
                assert type(row) is tuple and all(type(k) is int for k in row)
            variables = set()
            nodes, depth, degree = inspect_node(expr, variables)
            assert nodes <= 63 and depth <= 24 and degree == 4 and variables == {0, 1}
            answer = direct(bounds, expr)
            assert type(answer) is int
            assert answer == exhaustive(bounds, expr) == from_marks(seed, n)

    # For seed zero the marks are (0,0), (3,4), (6,10) and (9,18).
    assert direct(*generate(0, 4)) == 25 + 136 + 45 + 405 + 232 + 73 == 916
    bounds, expr = generate(-19, 10**12)
    assert bounds == ((10**12,), (0, 1)) and expr == generate(-19, 3)[1]


if __name__ == "__main__":
    main()
