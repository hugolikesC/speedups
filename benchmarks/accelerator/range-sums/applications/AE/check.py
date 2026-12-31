"""Compare the direct loop with tree evaluation and a record layout."""

import sys
from itertools import combinations
from operator import add, sub, mul
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


OPERATIONS = {"+": add, "-": sub, "*": mul}


def inspect(node):
    if type(node) is int:
        assert -1_000_000 <= node <= 1_000_000
        return 0, 1, 1, "int"
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 3
        return 1, 1, 1, node
    op, a, b = node
    assert op in OPERATIONS
    da, na, ha, left = inspect(a)
    db, nb, hb, right = inspect(b)
    degree = da + db if op == "*" else max(da, db)
    return degree, 1 + na + nb, 1 + max(ha, hb), (op, left, right)


def evaluate(node, values):
    if type(node) is int:
        return node
    if node[0] == "var":
        return values[node[1]]
    op, left, right = node
    return OPERATIONS[op](evaluate(left, values), evaluate(right, values))


def exhaustive(bounds, expr):
    assert bounds[0][0] <= 8

    def descend(values):
        if len(values) == len(bounds):
            return evaluate(expr, values)
        row = bounds[len(values)]
        stop = row[0] + sum(a * b for a, b in zip(row[1:], values))
        return sum(descend(values + (i,)) for i in range(stop))

    return descend(())


def records(n, expr):
    # Enumerate triples in chronological order. Lay out both timestamp
    # arrays, then reserve one score for every comparison across the cut.
    assert n <= 8
    _, header, (_, stamps, grid) = expr
    left, right = stamps[2][1:]
    assert left[1] == right[1] and grid[2][1:] == (left, right)
    assert header in (32, 48, 64, 96) and stamps[1] in (4, 8) and grid[1] in (2, 4)
    stride = left[1]
    assert stride in (3, 4, 6, 8, 10, 12, 15, 24)
    used = 0
    for start, cut, end in combinations(range(n), 3):
        before = range(start * stride, cut * stride)
        after = range(cut * stride, end * stride)
        used += header + len(before) * stamps[1] + len(after) * stamps[1]
        for _ in before:
            used += len(after) * grid[1]
    return used


def schema(args, n):
    assert type(args) is tuple and len(args) == 2
    bounds, expr = args
    assert type(bounds) is tuple and bounds == ((n,), (0, 1), (0, 0, 1))
    assert all(type(row) is tuple and all(type(x) is int for x in row) for row in bounds)
    degree, nodes, depth, tree = inspect(expr)
    assert degree == 2 and nodes <= 63 and depth <= 24
    return tree


def main():
    # Four frames per block, an eight-byte timestamp per frame, four bytes
    # per score and a 96-byte header. Two records compare four frames with
    # four and two compare four with eight, in opposite directions.
    hand = generate(1, 4)
    assert direct(*hand) == exhaustive(*hand) == records(4, hand[1]) == 1088
    assert 2 * (96 + 8 * 8 + 4 * 16) + 2 * (96 + 8 * 12 + 4 * 32) == 1088

    structure = schema(hand, 4)
    rng = Random(61487)
    seeds = [0, 1, -1, 2**140 + 23] + [rng.randrange(-10**18, 10**18) for _ in range(32)]
    formats = set()
    for seed in seeds:
        reference = generate(seed, 0)[1]
        formats.add(reference)
        for n in range(9):
            args = generate(seed, n)
            assert args == generate(seed, n) and args[1] == reference
            assert schema(args, n) == structure
            actual = direct(*args)
            assert type(actual) is int and actual == exhaustive(*args) == records(n, args[1])
            assert (actual == 0) == (n < 3)
    assert len(formats) > 1

    large = generate(1, 10**12)
    assert schema(large, 10**12) == structure and large[1] == hand[1]
    print("Passed 324 tiny queries, a hand-worked example and a generation-only boundary check.")


if __name__ == "__main__":
    main()
