"""Check exact totals and sample speed and load transitions on long sweeps."""

from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def shape(node):
    if type(node) is int:
        assert abs(node) <= 1000000
        return 0, 1, 1, ()
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1, ()
    assert type(node) is tuple and type(node[0]) is str
    op = node[0]
    if op == "if":
        _, relation, a, b, c, left, right = node
        assert type(relation) is str and relation in ("<", "<=", "==", "!=", ">", ">=")
        assert all(type(v) is int and abs(v) <= 10**30 for v in (a, b, c))
        assert left != right
        tests = (node[1:5],)
    else:
        assert op in ("+", "-", "*")
        _, left, right = node
        tests = ()
    dl, hl, nl, tl = shape(left)
    dr, hr, nr, tr = shape(right)
    degree = dl + dr if op == "*" else max(dl, dr)
    return degree, 1 + max(hl, hr), 1 + nl + nr, tests + tl + tr


def checked(seed, n):
    data = generate(seed, n)
    assert type(data) is tuple and data == generate(seed, n)
    steps, expr = data
    assert type(steps) is int and steps == n
    degree, depth, size, tests = shape(expr)
    assert degree <= 8 and depth <= 24 and size <= 95
    assert 2 <= len(tests) == len(set(tests)) <= 6
    assert any(a != 0 for _, a, _, _ in tests)
    return expr


def point(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    op = node[0]
    if op == "if":
        _, test, a, b, c, yes, no = node
        value = (a * x + b) * x + c
        passes = {"<": value < 0, "<=": value <= 0, "==": value == 0,
                  "!=": value != 0, ">": value > 0, ">=": value >= 0}
        return point(yes if passes[test] else no, x)
    left, right = point(node[1], x), point(node[2], x)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    assert op == "*"
    return left * right


def check_long(seed):
    n = 10**15
    expr = checked(seed, n)
    last = n - 1
    _, movement, edge = expr
    _, pitch, difference = movement
    _, product, allowance = difference
    _, load, speeds = product
    _, preload, spring = load
    neutral = spring[5][1]
    high, low = -speeds[4], -speeds[6][4]
    fast, medium, slow = speeds[5], speeds[6][5], speeds[6][6]

    # Completing the square gives the first integer in each speed band.
    def first(threshold):
        radius = isqrt(last * last - 4 * threshold)
        return (last - radius + 1) // 2

    middle = first(low)
    top = first(high)
    assert 0 < middle < top < last // 2
    centres = (0, last, middle, top, last - top, last - middle,
               last // 2, neutral // pitch)
    sample = {x + delta for x in centres for delta in range(-2, 3)
              if 0 <= x + delta < n}
    for x in sample:
        nearest_end = min(x, last - x)
        factor = slow if nearest_end < middle else medium if nearest_end < top else fast
        rate = (preload + abs(neutral - pitch * x)) * factor
        expected = pitch * (rate - allowance)
        if nearest_end == 0:
            expected += edge[5]
        assert point(expr, x) == expected, (seed, x, expected)
    return len(sample)


def check():
    count = 0
    signs = set()
    for seed in range(-4, 16):
        for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 13, 17, 26, 35, 57, 85, 128):
            expr = checked(seed, n)
            expected = sum(point(expr, x) for x in range(n))
            result = direct(n, expr)
            assert type(result) is int and result == expected, (seed, n, expected, result)
            signs.add((result > 0) - (result < 0))
            count += 1
    assert signs == {-1, 0, 1}
    probes = sum(check_long(s) for s in (-13, 0, 5, 117, 10**19))
    print(count, "small totals and", probes, "long-sweep positions passed")


if __name__ == "__main__":
    check()
