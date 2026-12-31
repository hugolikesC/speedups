"""Check expression totals and sample the exact boundaries of large views."""

from math import isqrt
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def validate(tree, guards):
    if type(tree) is int:
        assert abs(tree) <= 1000000
        return 0, 1, 1
    if type(tree) is str:
        assert tree == "x"
        return 1, 1, 1
    assert type(tree) is tuple and type(tree[0]) is str
    if tree[0] == "if":
        _, op, a, b, c, left, right = tree
        assert type(op) is str and op in ("<", "<=")
        assert all(type(k) is int and abs(k) <= 10**30 for k in (a, b, c))
        assert a != 0 and left != right
        guards.append((op, a, b, c))
    else:
        op, left, right = tree
        assert op in ("+", "-", "*")
    p, h, count1 = validate(left, guards)
    q, k, count2 = validate(right, guards)
    degree = p + q if tree[0] == "*" else max(p, q)
    return degree, max(h, k) + 1, count1 + count2 + 1


def literal(tree, x):
    if type(tree) is int:
        return tree
    if tree == "x":
        return x
    if tree[0] == "if":
        _, op, a, b, c, yes, no = tree
        value = (a * x + b) * x + c
        take = value < 0 if op == "<" else value <= 0
        return literal(yes if take else no, x)
    left = literal(tree[1], x)
    right = literal(tree[2], x)
    if tree[0] == "*":
        return left * right
    return left + right if tree[0] == "+" else left - right


def checked(seed, n):
    args = generate(seed, n)
    assert type(args) is tuple and args == generate(seed, n)
    size, tree = args
    assert type(size) is int and size == n and 0 <= n <= 10**15
    guards = []
    degree, depth, count = validate(tree, guards)
    assert degree <= 8 and depth <= 24 and count <= 95
    assert len(guards) == len(set(guards)) == 3
    return tree


def check_large(seed):
    n = 10**15
    tree = checked(seed, n)
    # Reconstruct the two-dimensional geometry from the seed. Work with
    # inclusive horizontal extents, independently of polynomial evaluation.
    rng = Random(seed)
    span = n - 1
    focus = span * rng.randint(43, 57) // 100
    light = span * rng.randint(61, 78) // 100
    maps = rng.randint(2, 4)
    taps = rng.choice((4, 9, 16))
    inner = isqrt((span // 8)**2 - (span // 20)**2)
    outer = isqrt((span // 3)**2 - (span // 20)**2)
    lit = isqrt((span // 6)**2 - (span // 13)**2 - 1)
    positions = {0, 1, span // 2, span - 1, span}
    for center, extent in ((focus, inner), (focus, outer), (light, lit)):
        assert 0 < center - extent < center + extent < span
        positions.add(center)
        for end in (center - extent, center + extent):
            positions.update((end - 1, end, end + 1))
    rates = set()
    shadows = set()
    for x in positions:
        samples = 1 + int(abs(x - focus) <= outer) + 2 * int(abs(x - focus) <= inner)
        shadowed = abs(x - light) <= lit
        rates.add(samples)
        shadows.add(shadowed)
        want = maps * samples + (taps * samples if shadowed else 0)
        assert literal(tree, x) == want, (seed, x)
    assert rates == {1, 2, 4} and shadows == {False, True}


def check():
    for seed in range(10):
        for n in range(36):
            expr = checked(seed, n)
            result = direct(n, expr)
            assert type(result) is int
            assert result == sum(literal(expr, x) for x in range(n)), (seed, n)
    assert len({generate(seed, 100)[1] for seed in range(10)}) > 1
    for seed in (-13, 0, 1, 32, 2**70 + 1):
        check_large(seed)
    print("Passed 360 small totals and boundary checks on five maximum-width rows")


if __name__ == "__main__":
    check()
