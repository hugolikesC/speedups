"""Test the nested sum against a generic interpreter and exposed face areas."""

from itertools import combinations_with_replacement
from operator import add, mul, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def tiny_sum(bounds, expr):
    functions = {"+": add, "-": sub, "*": mul}

    def value(node, positions):
        if type(node) is int:
            return node
        if node[0] == "var":
            return positions[node[1]]
        op, a, b = node
        return functions[op](value(a, positions), value(b, positions))

    def walk(prefix):
        if len(prefix) == len(bounds):
            return value(expr, prefix)
        constant, *weights = bounds[len(prefix)]
        assert len(weights) == len(prefix)
        stop = constant + sum(c * x for c, x in zip(weights, prefix))
        assert 0 <= stop <= 8
        return sum(walk(prefix + (pos,)) for pos in range(stop))

    return walk(())


def exposed_faces(seed, n):
    """List actual widths and account for the covered patch at each joint."""
    assert 0 <= n <= 8
    rng = Random(seed)
    unit = 2 + rng.getrandbits(2)
    height = 1 + rng.getrandbits(1)
    rate = 8 + rng.getrandbits(2)
    area = 0
    widths = range(unit, unit * (n + 1), unit)
    for top, middle, bottom in combinations_with_replacement(widths, 3):
        area += 2 * (bottom**2 - middle**2)
        area += 2 * (middle**2 - top**2)
        area += 2 * top**2
        for width in (top, middle, bottom):
            area += 4 * width * height
    return area * rate


def schema(bounds, expr, n):
    assert type(bounds) is tuple and bounds == ((n,), (1, 1), (1, 0, 1))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)

    def shape(node):
        if type(node) is int:
            assert abs(node) <= 1000000
            return 1, 1, 0, set()
        assert type(node) is tuple
        if node[0] == "var":
            assert len(node) == 2 and type(node[1]) is int
            return 1, 1, 1, {node[1]}
        op, left, right = node
        assert op in ("+", "-", "*")
        a, h, p, u = shape(left)
        b, k, q, v = shape(right)
        return a + b + 1, max(h, k) + 1, p + q if op == "*" else max(p, q), u | v

    count, depth, degree, variables = shape(expr)
    assert count <= 63 and depth <= 24 and degree == 2 and variables == {0, 1, 2}


def main():
    # Seed 3 gives widths 2 and 4 cm, height 2 cm and 10 microlitres per
    # square centimetre. Four stacks have top areas 4, 16, 16, 16 and
    # lateral areas 48, 64, 80, 96 square centimetres respectively.
    hand = generate(3, 2)
    expected = 10 * (2 * (4 + 16 + 16 + 16) + 48 + 64 + 80 + 96)
    assert direct(*hand) == tiny_sum(*hand) == exposed_faces(3, 2) == expected == 3920

    settings = set()
    for seed in range(-3, 25):
        reference = generate(seed, 0)[1]
        settings.add(reference)
        for n in range(9):
            bounds, expr = generate(seed, n)
            assert (bounds, expr) == generate(seed, n)
            assert expr == reference
            schema(bounds, expr, n)
            answer = direct(bounds, expr)
            assert type(answer) is int and answer == tiny_sum(bounds, expr)
            assert answer == exposed_faces(seed, n)
    assert len(settings) > 1

    bounds, expr = generate(3, 10**12)
    schema(bounds, expr, 10**12)
    assert expr == hand[1]


if __name__ == "__main__":
    main()
