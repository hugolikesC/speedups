"""Check tiny plans using general range evaluation and frame-by-frame playback."""

import sys
from itertools import combinations_with_replacement
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect_tree(node):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 1, 1, 0, set()
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 3
        return 1, 1, 1, {node[1]}
    op, a, b = node
    assert op in ("+", "-", "*")
    na, ha, da, ia = inspect_tree(a)
    nb, hb, db, ib = inspect_tree(b)
    degree = da + db if op == "*" else max(da, db)
    return 1 + na + nb, 1 + max(ha, hb), degree, ia | ib


def validate(job, n):
    assert type(job) is tuple and len(job) == 2
    bounds, expr = job
    assert type(bounds) is tuple and bounds == ((n,), (1, 1), (1, 0, 1))
    for bound in bounds:
        assert type(bound) is tuple and all(type(x) is int for x in bound)
    nodes, depth, degree, variables = inspect_tree(expr)
    assert nodes <= 63 and depth <= 24 and degree == 1 and variables == {0, 1, 2}


def generic(bounds, expr):
    assert 0 <= bounds[0][0] <= 8

    def value(node, positions):
        if type(node) is int:
            return node
        if node[0] == "var":
            return positions[node[1]]
        op, x, y = node
        a, b = value(x, positions), value(y, positions)
        if op == "*":
            return a * b
        if op == "-":
            return a - b
        assert op == "+"
        return a + b

    def walk(positions):
        if len(positions) == len(bounds):
            return value(expr, positions)
        row = bounds[len(positions)]
        stop = row[0] + sum(c * v for c, v in zip(row[1:], positions))
        return sum(walk(positions + (i,)) for i in range(stop))

    return walk(())


def playback(bounds, expr):
    n = bounds[0][0]
    assert n <= 8
    lead, follow, hold = expr[1][1][1], expr[1][2][1], expr[2]
    assert 1 <= lead < follow < hold
    count = 0
    for first, marker, last in combinations_with_replacement(range(n), 3):
        for frame in range(first, last + 1):
            if frame == marker:
                count += hold
            else:
                count += lead if frame < marker else follow
    return count


def main():
    # Two single-frame trims each hold for 12 frames. The two full trims
    # hold the first or the second frame, contributing 14 and 13 frames.
    small = generate(0, 2)
    assert direct(*small) == generic(*small) == playback(*small) == 12 + 12 + 14 + 13
    for seed in (*range(-4, 23), 61, 80, 2**80 + 41, -(2**99)):
        formula = generate(seed, 0)[1]
        for n in range(9):
            job = generate(seed, n)
            validate(job, n)
            assert job == generate(seed, n) and job[1] == formula
            result = direct(*job)
            assert type(result) is int and result == generic(*job) == playback(*job)

    big = generate(0, 10**12)
    validate(big, 10**12)
    assert big[1] == small[1]


if __name__ == "__main__":
    main()
