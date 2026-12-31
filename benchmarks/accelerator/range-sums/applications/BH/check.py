"""Compare the range expression with both a general evaluator and text layout."""

from itertools import combinations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(expr, pos):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return pos[expr[1]]
    op, left, right = expr
    x = evaluate(left, pos)
    y = evaluate(right, pos)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    return x * y


def exhaustive(bounds, expr):
    def visit(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(a * x for a, x in zip(row[1:], prefix))
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def measure(expr, used):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < 3
        used.add(expr[1])
        return 1, 1, 1
    op, a, b = expr
    assert op in ("+", "-", "*")
    n, d, r = measure(a, used)
    m, e, s = measure(b, used)
    return n + m + 1, max(d, e) + 1, r + s if op == "*" else max(r, s)


def physical_layout(seed, n):
    # Construct three actual lines for each choice of exclusive endpoints.
    codes = ["X" * (4 + seed % 8)] * n
    label = "L" * (3 + (seed // 8) % 10) + " "
    total = 0
    for a, b, c in combinations(range(1, n + 1), 3):
        first = label + " ".join(codes[:a])
        second = " ".join(codes[a:b])
        third = " ".join(codes[b:c])
        total += (len(first) - len(second)) ** 2 + (len(second) - len(third)) ** 2
    return total


def main():
    seeds = tuple(range(-10, 12)) + (-2**90, 2**90 + 11)
    for seed in seeds:
        template = generate(seed, 0)[1]
        for n in range(9):
            bounds, expr = generate(seed, n)
            assert (bounds, expr) == generate(seed, n) and expr == template
            assert bounds == ((n,), (0, 1), (0, 0, 1))
            assert type(bounds) is tuple
            for i, row in enumerate(bounds):
                assert type(row) is tuple and len(row) == i + 1
                assert all(type(x) is int for x in row)
            used = set()
            nodes, depth, degree = measure(expr, used)
            assert nodes <= 63 and depth <= 24 and degree == 2 and used == {0, 1, 2}
            result = direct(bounds, expr)
            assert type(result) is int
            assert result == exhaustive(bounds, expr) == physical_layout(seed, n)

    # With a four-column label and four-column codes, the line widths are
    # (8,4,4), (8,4,9), (8,9,4) and (13,4,4) across the two eligible prefixes.
    assert direct(*generate(0, 4)) == 16 + 41 + 26 + 81 == 164
    bounds, expr = generate(37, 10**12)
    assert bounds == ((10**12,), (0, 1), (0, 0, 1))
    assert expr == generate(37, 4)[1]
    print("Passed 216 small inputs, a four-code example and maximum-size generation")


if __name__ == "__main__":
    main()
