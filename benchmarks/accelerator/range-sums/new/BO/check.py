"""Check the loop schema and reconstruct the two automation lanes independently."""

from operator import add, mul, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


OPS = {"+": add, "-": sub, "*": mul}


def describe(expr, dimensions):
    if type(expr) is int:
        assert abs(expr) <= 1_000_000
        return 1, 1, 0
    assert type(expr) is tuple
    if expr[0] == "var":
        assert len(expr) == 2 and type(expr[1]) is int and 0 <= expr[1] < dimensions
        return 1, 1, 1
    op, a, b = expr
    assert op in OPS
    size_a, depth_a, degree_a = describe(a, dimensions)
    size_b, depth_b, degree_b = describe(b, dimensions)
    degree = degree_a + degree_b if op == "*" else max(degree_a, degree_b)
    return 1 + size_a + size_b, 1 + max(depth_a, depth_b), degree


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (1, 1))
    for i, row in enumerate(bounds):
        assert type(row) is tuple and len(row) == i + 1
        assert all(type(c) is int for c in row)
        assert 0 <= row[0] <= 10**15 and all(0 <= c <= 8 for c in row[1:])
    nodes, depth, degree = describe(expr, len(bounds))
    assert nodes <= 63 and depth <= 24 and degree == 2


def evaluate(expr, point):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return point[expr[1]]
    op, a, b = expr
    return OPS[op](evaluate(a, point), evaluate(b, point))


def exhaustive(bounds, expr):
    assert bounds[0][0] <= 8

    def visit(prefix):
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[len(prefix)]
        stop = row[0] + sum(c*x for c, x in zip(row[1:], prefix))
        assert 0 <= stop <= 8
        return sum(visit(prefix + (i,)) for i in range(stop))

    return visit(())


def from_lanes(seed, n):
    # Recover both ramps by reading the seed as a series of small choices.
    # Walk the starts first so that the endpoint order differs from direct.
    assert 0 <= n <= 8
    seed, a = divmod(seed, 32)
    seed, b = divmod(seed, 32)
    seed, da = divmod(seed, 8)
    seed, db = divmod(seed, 8)
    seed, fall_a = divmod(seed, 2)
    _, fall_b = divmod(seed, 2)
    slope_a = (2 + da) * (1 - 2*fall_a)
    slope_b = (3 + db) * (1 - 2*fall_b)
    lane_a = [5*a - 120 + slope_a*t for t in range(n)]
    lane_b = [5*b - 100 + slope_b*t for t in range(n)]
    return sum((lane_a[i] - lane_b[j])**2 for i in range(n) for j in range(i, n))


def main():
    # Seed zero gives outgoing levels -120, -118, -116 and incoming
    # levels -100, -97, -94. There are six allowed endpoint pairs.
    assert direct(*generate(0, 3)) == 20**2 + 23**2 + 21**2 + 26**2 + 24**2 + 22**2 == 3106
    # Identical ramps make every instantaneous switch contribute zero.
    assert direct(*generate(1028, 3)) == 3**2 + 6**2 + 3**2
    rng = Random(13901)
    seeds = (0, 1, -1, 1028, 65536, 131072, 2**160 + 17, -2**180 - 69)
    seeds += tuple(rng.randrange(-2**75, 2**75) for _ in range(24))
    for seed in seeds:
        fixed = generate(seed, 0)[1]
        for n in range(9):
            job = generate(seed, n)
            validate(job, n)
            assert job == generate(seed, n) and job[1] == fixed
            result = direct(*job)
            assert type(result) is int
            assert result == exhaustive(*job) == from_lanes(seed, n), (seed, n)

    huge = generate(-59037, 10**12)
    validate(huge, 10**12)
    assert huge[1] == generate(-59037, 2)[1]


if __name__ == "__main__":
    main()
