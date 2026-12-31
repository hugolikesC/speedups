"""Tiny checks of the loop contract and the trail distances."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(bounds, expr):
    """Interpret an arbitrary valid expression at every leaf of the loop nest."""
    def value(node, positions):
        if type(node) is int:
            return node
        op = node[0]
        if op == "var":
            return positions[node[1]]
        left = value(node[1], positions)
        right = value(node[2], positions)
        if op == "+":
            return left + right
        if op == "-":
            return left - right
        assert op == "*"
        return left * right

    def visit(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(c * x for c, x in zip(row[1:], prefix))
        return sum(visit(prefix + (x,)) for x in range(stop))

    return visit(())


def walked_distance(n, first_gap, half_growth):
    """Walk each trail from each start, extending it one gap at a time."""
    total = 0
    for start in range(n):
        distance = 0
        for gap in range(start, n - 1):
            distance += first_gap + 2 * half_growth * gap
            total += distance
    return total


def check():
    # Positions 0, 300, 610, 930 give six distances in metres.
    i, j = ("var", 0), ("var", 1)
    bounds = ((4,), (0, 1))
    expr = ("*", ("-", i, j), ("+", 300, ("*", 5, ("-", ("+", i, j), 1))))
    expected = 300 + 610 + 310 + 930 + 630 + 320
    assert evaluate(bounds, expr) == direct(bounds, expr) == expected == 3100

    weights = set()
    for seed in range(24):
        reference = generate(seed, 0)[1]
        first_gap = reference[2][1]
        half_growth = reference[2][2][1]
        assert type(first_gap) is int and 250 <= first_gap <= 750
        assert type(half_growth) is int and 1 <= half_growth <= 12
        weights.add((first_gap, half_growth))
        for n in range(9):
            bounds, expr = generate(seed, n)
            assert (bounds, expr) == generate(seed, n)
            assert bounds == ((n,), (0, 1)) and expr == reference
            result = direct(bounds, expr)
            assert type(result) is int
            assert result == evaluate(bounds, expr)
            assert result == walked_distance(n, first_gap, half_growth)
    assert len(weights) > 1

    # Only construct and inspect this input.
    bounds, expr = generate(2, 10**12)
    assert bounds == ((10**12,), (0, 1))
    assert expr == generate(2, 4)[1]


if __name__ == "__main__":
    check()
