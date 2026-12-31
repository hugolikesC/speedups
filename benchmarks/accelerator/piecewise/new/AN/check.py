"""Check the report schema, the literal operation count and large inputs."""

from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def inspect(node, conditions):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple
    if node[0] == "if":
        assert len(node) == 7 and node[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(k) is int and abs(k) <= 10**30 for k in node[2:5])
        assert node[5] != node[6]
        conditions.add(node[:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    lc, lh, ld = inspect(node[-2], conditions)
    rc, rh, rd = inspect(node[-1], conditions)
    return 1 + lc + rc, 1 + max(lh, rh), ld + rd if node[0] == "*" else max(ld, rd)


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        v = a * x * x + b * x + c
        match = {"<": v < 0, "<=": v <= 0, "==": v == 0,
                 "!=": v != 0, ">=": v >= 0, ">": v > 0}[op]
        return literal(yes if match else no, x)
    u, v = literal(node[1], x), literal(node[2], x)
    if node[0] == "*":
        return u * v
    return u + v if node[0] == "+" else u - v


def checked(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and args == generate(seed, n)
    count, expr = args
    assert type(count) is int and count == n
    conditions = set()
    nodes, height, degree = inspect(expr, conditions)
    assert nodes <= 95 and height <= 24 and degree <= 8
    assert len(conditions) == 2 and any(test[2] for test in conditions)
    return expr


def main():
    for seed in range(16):
        for n in (0, 1, 2, 3, 4, 6, 9, 10, 11, 12, 13, 20, 34, 63, 95, 128, 132):
            expr = checked(seed, n)
            value = direct(n, expr)
            assert type(value) is int
            assert value == sum(literal(expr, x) for x in range(n)), (seed, n)

    # A workspace with exactly 300 slots holds all pairs of 25 frames.
    tied = ("if", "<", 0, 1, -2, 0,
            ("*", ("*", 12, ("*", "x", ("+", "x", 1))), ("if", "<=", 1, 1, -600, 1, 2)))
    assert direct(3, tied) == 3 * 24
    assert direct(25, tied) - direct(24, tied) == 300 * 24
    assert direct(26, tied) - direct(25, tied) == 325 * 48

    n = 10**15
    for seed in (-7, 0, 1, 51, 1003):
        expr = checked(seed, n)
        rng = Random(seed)
        points = rng.randint(4, 32)
        start = rng.randint(3, 12)
        slots = rng.randint(256, 8192)
        # Locate the last fitting group by adding one frame at a time.
        frames = 1
        pairs = 0
        while pairs + frames <= slots:
            pairs += frames
            frames += 1
        assert start < frames < n
        for size in (1, start - 1, start, frames - 1, frames, frames + 1, n // 2, n - 1, n):
            pairs = size * (size - 1) // 2
            calls = 0 if size < start else pairs if pairs <= slots else 2 * pairs
            assert literal(expr, size - 1) == calls * 6 * points


if __name__ == "__main__":
    main()
