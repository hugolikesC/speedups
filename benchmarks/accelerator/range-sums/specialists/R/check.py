"""Check the wall specialist against direct loops and two large-size identities."""

from importlib.util import module_from_spec, spec_from_file_location
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialist import solve


def forward_sum(workload, seed, n, expr):
    # A bilinear polynomial summed over two nested ranges has degree at
    # most four in n. Use six exact samples to check the fifth difference.
    values = []
    for size in range(6):
        bounds, tree = workload.generate(seed, size)
        assert tree == expr and bounds == ((size,), (1, 1))
        values.append(workload.direct(bounds, tree))
    total = 0
    for order in range(5):
        total += comb(n, order) * values[0]
        values = [b - a for a, b in zip(values, values[1:])]
    assert values == [0]
    return total


def panel(tree, point):
    if type(tree) is int:
        return tree
    if tree[0] == "var":
        return point[tree[1]]
    op, lhs, rhs = tree
    x, y = panel(lhs, point), panel(rhs, point)
    if op == "+":
        return x + y
    assert op == "*"
    return x * y


def gap_sum(n, expr):
    # Recover the bilinear polynomial by evaluating four corners.
    base = panel(expr, (0, 0))
    x = panel(expr, (1, 0)) - base
    y = panel(expr, (0, 1)) - base
    mixed = panel(expr, (1, 1)) - base - x - y

    # The gaps u=tier, v=bay-tier, w=n-1-bay sum to n-1. Splitting
    # a gap at a marked unit gives sum(u)=sum(v)=C(n+1,3). Mark two
    # units to get sum(u*v)=C(n+1,4) and sum(u*(u-1))=2*C(n+1,4).
    # Hence sum(bay*tier)=sum(u + u*(u-1) + u*v).
    one = comb(n + 1, 3)
    two = comb(n + 1, 4)
    return base * comb(n + 1, 2) + (2 * x + y) * one + mixed * (one + 3 * two)


def main():
    spec = spec_from_file_location("wall_application", sys.argv[1])
    workload = module_from_spec(spec)
    spec.loader.exec_module(workload)

    rng = Random(72319)
    sizes = [0, 1] * 16 + [rng.randrange(2, 46) for _ in range(256)]
    for n in sizes:
        seed = rng.randrange(1 << 60)
        bounds, expr = workload.generate(seed, n)
        assert bounds == ((n,), (1, 1))
        actual = solve(bounds, expr)
        assert type(actual) is int
        assert actual == workload.direct(bounds, expr) == gap_sum(n, expr), (seed, n)

    huge = ((0, 10**15), (11, 10**15 - 1), (647, 2**49), (1938, 10**12 + 37))
    for seed, n in huge:
        bounds, expr = workload.generate(seed, n)
        assert bounds == ((n,), (1, 1))
        actual = solve(bounds, expr)
        forward = forward_sum(workload, seed, n, expr)
        gaps = gap_sum(n, expr)
        assert type(actual) is int and actual == forward == gaps, (seed, n, actual, forward, gaps)

    print("Verified", len(sizes), "small walls and", len(huge), "large walls")


if __name__ == "__main__":
    main()
