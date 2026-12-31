"""Check the generic range expression and compare two explicit cue lists."""

from itertools import combinations
from operator import add, mul, sub
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from workload import direct, generate


def literal(bounds, expr):
    operations = {"+": add, "-": sub, "*": mul}

    def evaluate(node, prefix):
        if type(node) is int:
            return node
        if node[0] == "var":
            return prefix[node[1]]
        op, a, b = node
        return operations[op](evaluate(a, prefix), evaluate(b, prefix))

    def visit(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        base, *weights = bounds[len(prefix)]
        stop = base + sum(w * x for w, x in zip(weights, prefix))
        assert 0 <= stop <= 8
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def from_timestamps(count, drift):
    # Different time origins must cancel when calculating clip durations.
    assert count <= 8
    cues = [(i * 1000000, 314159 + i * (1000000 + drift)) for i in range(count)]
    total = 0
    for (old_start, new_start), (old_end, new_end) in combinations(cues, 2):
        old_duration = old_end - old_start
        new_duration = new_end - new_start
        total += (new_duration - old_duration) ** 2
    return total


def main():
    seeds = tuple(range(-12, 13)) + (-49, 49, 50, 10**18 + 7)
    drifts = set()
    for seed in seeds:
        for count in range(9):
            bounds, expr = generate(seed, count)
            assert (bounds, expr) == generate(seed, count)
            assert bounds == ((count,), (0, 1))
            assert expr[0] == "*" and expr[1] == expr[2]
            op, drift, gap = expr[1]
            assert op == "*" and type(drift) is int and 1 <= abs(drift) <= 50
            assert gap == ("-", ("var", 0), ("var", 1))
            drifts.add(drift)
            result = direct(bounds, expr)
            assert type(result) is int
            assert result == literal(bounds, expr) == from_timestamps(count, drift)
    assert len(drifts) >= 20 and min(drifts) == -50 and max(drifts) == 50

    # Four marks give three 2 us errors, two 4 us errors and one 6 us error.
    assert direct(*generate(1, 4)) == 3 * 4 + 2 * 16 + 36 == 80
    bounds, expr = generate(1, 10**12)
    assert bounds == ((10**12,), (0, 1)) and expr == generate(1, 4)[1]
    print(f"Passed {9 * len(seeds)} small cases, hand example and large generation")


if __name__ == "__main__":
    main()
