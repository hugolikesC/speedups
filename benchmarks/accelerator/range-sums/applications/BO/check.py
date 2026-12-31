"""Verify the nested ranges, the expression tree and the physical packing model."""

from itertools import combinations
from math import comb
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def describe(expr, d):
    if type(expr) is int:
        assert -1_000_000 <= expr <= 1_000_000
        return 1, 1, 0
    assert type(expr) is tuple
    op = expr[0]
    if op == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < d
        return 1, 1, 1
    assert len(expr) == 3 and op in ("+", "-", "*")
    na, ha, da = describe(expr[1], d)
    nb, hb, db = describe(expr[2], d)
    return 1 + na + nb, 1 + max(ha, hb), da + db if op == "*" else max(da, db)


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (0, 1), (0, 0, 1))
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(x) is int for x in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= x <= 8 for x in row[1:])
    nodes, depth, degree = describe(expr, len(bounds))
    assert nodes <= 63 and depth <= 24 and degree == 3


def value(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, left, right = expr
    x, y = value(left, point), value(right, point)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def exhaustive(bounds, expr):
    assert bounds[0][0] <= 8
    count = 0

    def visit(point):
        nonlocal count
        if len(point) == len(bounds):
            count += 1
            return value(expr, point)
        row = bounds[len(point)]
        stop = row[0] + sum(a*x for a, x in zip(row[1:], point))
        assert 0 <= stop <= 8
        return sum(visit(point + (i,)) for i in range(stop))

    result = visit(())
    assert count == comb(bounds[0][0], 3)
    return result


def physical_volume(seed, n):
    # Construct individual trays, then choose unordered sets from the catalogue.
    assert 0 <= n <= 8
    seed, width = divmod(seed, 8)
    seed, length = divmod(seed, 8)
    seed, pitch = divmod(seed, 4)
    seed, depth = divmod(seed, 8)
    seed, thickness = divmod(seed, 4)
    _, rise = divmod(seed, 2)
    width, length = 140 + 5 * width, 220 + 10 * length
    thickness += 6
    trays = []
    for _ in range(n):
        trays.append((width, length, thickness))
        width += 16 + 2 * pitch
        length += 16 + 2 * pitch
        thickness += 1 + rise
    total = 0
    for small, medium, big in combinations(trays, 3):
        # Each wall takes six millimetres from its side of the opening.
        for axis in (0, 1):
            assert small[axis] < medium[axis] - 12
            assert medium[axis] < big[axis] - 12
        top_rim = big[2] + medium[2] + small[2] + (32 + 2 * depth)
        total += big[0] * big[1] * top_rim
    return total


def main():
    # At seed zero, the only triple from three sizes has a 252 by 172
    # footprint, a 32 mm cavity and bases measuring 8, 7 and 6 mm.
    assert direct(*generate(0, 3)) == 252 * 172 * 53 == 2_297_232
    # A fourth size adds three stacks with the same 268 by 188 footprint.
    assert direct(*generate(0, 4)) == 2_297_232 + 268 * 188 * (54 + 55 + 56)

    rng = Random(33403)
    seeds = (0, 1, -1, 8192, 16383, -2**140 + 91, 2**120 - 107, 42)
    seeds += tuple(rng.randrange(-2**64, 2**64) for _ in range(24))
    for seed in seeds:
        fixed_expr = generate(seed, 0)[1]
        for n in range(9):
            job = generate(seed, n)
            validate(job, n)
            assert job == generate(seed, n) and job[1] == fixed_expr
            result = direct(*job)
            assert type(result) is int
            assert result == exhaustive(*job) == physical_volume(seed, n), (seed, n)

    large = generate(42, 10**12)
    validate(large, 10**12)
    assert large[1] == generate(42, 4)[1]
    print("Passed 288 tiny cases, hand calculations and large generation only.")


if __name__ == "__main__":
    main()
