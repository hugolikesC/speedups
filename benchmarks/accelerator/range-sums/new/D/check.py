"""Compare the literal loop with both the general syntax and timestamps."""

from itertools import combinations
from operator import add, mul, sub
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import _score, direct, generate


def interpreter(bounds, expr):
    ops = {"+": add, "-": sub, "*": mul}

    def evaluate(node, prefix):
        if type(node) is int:
            return node
        if node[0] == "var":
            return prefix[node[1]]
        op, left, right = node
        return ops[op](evaluate(left, prefix), evaluate(right, prefix))

    def visit(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(x * y for x, y in zip(row[1:], prefix))
        assert 0 <= stop <= 8
        return sum(visit(prefix + (j,)) for j in range(stop))

    return visit(())


def from_timestamps(n, interval, lead, follow):
    assert 0 <= n <= 8
    times = tuple(i * interval for i in range(n))
    return sum((a - (b - lead))**2 + (c - (b + follow))**2
               for a, b, c in combinations(times, 3))


def main():
    # Frame times 0, 20, 40 and 60 ms. The four strips in chronological
    # combination order score 400, 0, 800 and 400 square milliseconds.
    example = ((4,), (0, 1), (0, 0, 1)), _score(20, 20, 40)
    assert direct(*example) == interpreter(*example) == from_timestamps(4, 20, 20, 40) == 1600

    settings = set()
    for seed in (*range(25), -579, 2**100 + 1):
        initial = generate(seed, 0)[1]
        interval = initial[1][1][1][1]
        lead, follow = initial[1][1][2], initial[2][1][2]
        assert initial == _score(interval, lead, follow)
        assert all(type(t) is int and 0 < t <= 10**6 for t in (interval, lead, follow))
        settings.add((interval, lead, follow))
        for n in range(9):
            job = generate(seed, n)
            assert job == generate(seed, n)
            assert job == (((n,), (0, 1), (0, 0, 1)), initial)
            result = direct(*job)
            assert type(result) is int
            assert result == interpreter(*job) == from_timestamps(n, interval, lead, follow)
    assert len(settings) > 1

    # Only generation and structure checks at the maximum size.
    bounds, expr = generate(0, 10**12)
    assert bounds == ((10**12,), (0, 1), (0, 0, 1)) and expr == generate(0, 0)[1]
    print("Hand calculation, 243 small cases and maximum-size generation passed")


if __name__ == "__main__":
    main()
