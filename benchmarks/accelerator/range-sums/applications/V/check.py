"""Validate the duration grid, format weights and literal three-loop sum."""

import sys
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def evaluate(node, point):
    if type(node) is int:
        return node
    if node[0] == "var":
        return point[node[1]]
    op, left, right = node
    x, y = evaluate(left, point), evaluate(right, point)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def tiny_sum(bounds, expr, prefix=()):
    if len(prefix) == len(bounds):
        return evaluate(expr, prefix)
    row = bounds[len(prefix)]
    stop = row[0] + sum(a * b for a, b in zip(row[1:], prefix))
    assert 0 <= stop <= 8
    return sum(tiny_sum(bounds, expr, prefix + (i,)) for i in range(stop))


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1_000_000
        return 1, 1, 0
    assert type(node) is tuple
    if node[0] == "var":
        assert len(node) == 2 and type(node[1]) is int and 0 <= node[1] < 3
        return 1, 1, 1
    op, left, right = node
    assert op in ("+", "-", "*")
    a, b, c = shape(left)
    x, y, z = shape(right)
    return 1 + a + x, 1 + max(b, y), c + z if op == "*" else max(c, z)


def check_schema(bounds, expr, n):
    assert type(bounds) is tuple and bounds == ((n,), (1, 1), (1, 1, 0))
    for row in bounds:
        assert type(row) is tuple and all(type(x) is int for x in row)
    nodes, depth, degree = shape(expr)
    assert nodes <= 63 and depth <= 24 and degree == 1


def check_profiles():
    # Enumerate the recording choices independently of the seed decoder.
    profiles = product((2, 6), (2, 3, 4), (2, 3, 4),
                       (20, 10, 50, 100), (48000, 44100, 32000, 96000))
    for seed, (channels, room_size, voice_size, grid, rate) in enumerate(profiles):
        _, expr = generate(seed, 2)
        frames = (rate // 100) * (grid // 10)
        assert evaluate(expr, (1, 0, 1)) == frames * voice_size
        assert evaluate(expr, (1, 1, 0)) == frames * room_size * channels
        assert evaluate(expr, (1, 1, 1)) == 0


def main():
    # A 20 ms block at 48 kHz is 960 frames. At 16 bits, mono padding
    # adds 1920 bytes and stereo padding adds 3840. The 20 ms reference
    # adds nothing. The 40 ms reference allows four ordered pairs.
    bounds, expr = generate(0, 2)
    expected = 0 + (1920 + 3840) + 1920 + 3840 + 0
    assert direct(bounds, expr) == tiny_sum(bounds, expr) == expected == 11520
    check_profiles()
    comparisons = 0
    for seed in (*range(0, 288, 11), -1, -71, 2**82 + 17):
        reference_expr = generate(seed, 0)[1]
        for n in range(9):
            bounds, expr = generate(seed, n)
            assert generate(seed, n) == (bounds, expr)
            assert expr == reference_expr
            check_schema(bounds, expr, n)
            actual = direct(bounds, expr)
            assert type(actual) is int and actual == tiny_sum(bounds, expr)
            comparisons += 1
    large = generate(287, 10**12)
    check_schema(*large, 10**12)
    assert large[1] == generate(287, 1)[1]
    print(f"Passed {comparisons} small sums, 288 profiles, hand and generation checks.")


if __name__ == "__main__":
    main()
