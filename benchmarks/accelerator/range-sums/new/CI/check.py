"""Check the nested expression and separately compare timestamp errors."""

from operator import add, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def literal(bounds, expr):
    operations = {"+": add, "-": sub, "*": mul}

    def evaluate(node, positions):
        if type(node) is int:
            return node
        if node[0] == "var":
            return positions[node[1]]
        op, left, right = node
        return operations[op](evaluate(left, positions), evaluate(right, positions))

    def descend(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(c * v for c, v in zip(row[1:], prefix))
        return sum(descend(prefix + (j,)) for j in range(stop))

    return descend(())


def timestamps(seed, n):
    # Restart playback at each possible position. For m errors e, the sum
    # of squared pair differences is m * sum(e**2) - sum(e)**2.
    a = (seed & 15) - 4
    b = 1 + ((seed >> 4) & 3)
    total = 0
    for origin in range(n):
        errors = [a * t + b * t * t for t in range(n - origin)]
        total += len(errors) * sum(e * e for e in errors) - sum(errors) ** 2
    return total


def dimensions(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 3
        return 1, 1, 1
    op, left, right = node
    assert op in ("+", "-", "*")
    nl, hl, dl = dimensions(left)
    nr, hr, dr = dimensions(right)
    return 1 + nl + nr, 1 + max(hl, hr), dl + dr if op == "*" else max(dl, dr)


def check():
    # At seed zero the three errors after a restart are 0, -3, -4.
    # Starting one position later contributes a second pair with gap -3.
    assert direct(*generate(0, 3)) == 9 + 16 + 1 + 9 == 35
    profiles = set()
    for seed in (-1, -203, 1 << 74, *range(64)):
        profile = generate(seed, 0)[1]
        profiles.add(profile)
        nodes, depth, degree = dimensions(profile)
        assert nodes <= 63 and depth <= 24 and degree == 4
        for n in range(9):
            bounds, expr = generate(seed, n)
            assert (bounds, expr) == generate(seed, n)
            assert type(bounds) is tuple and all(type(row) is tuple for row in bounds)
            assert all(type(v) is int for row in bounds for v in row)
            assert bounds == ((n,), (0, 1), (1, 0, 1)) and expr == profile
            result = direct(bounds, expr)
            assert type(result) is int
            assert result == literal(bounds, expr) == timestamps(seed, n)
    assert len(profiles) == 64
    # Only construct the largest input.
    bounds, expr = generate(27, 10**12)
    assert bounds == ((10**12,), (0, 1), (1, 0, 1))
    assert expr == generate(27, 1)[1]


if __name__ == "__main__":
    check()
