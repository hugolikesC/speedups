"""Schema, literal totals and independent large shift checks."""

from math import isqrt
from operator import eq, ge, gt, le, lt, ne
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workload import direct, generate


def shape(node, guards):
    if type(node) is int:
        assert abs(node) <= 10**6
        return 1, 1, 0
    if type(node) is str:
        assert node == "x"
        return 1, 1, 1
    assert type(node) is tuple and type(node[0]) is str
    if node[0] == "if":
        assert len(node) == 7 and type(node[1]) is str
        assert node[1] in ("<", "<=", "==", "!=", ">=", ">")
        assert all(type(v) is int and abs(v) <= 10**30 for v in node[2:5])
        guards.append(node[1:5])
    else:
        assert len(node) == 3 and node[0] in ("+", "-", "*")
    ln, ld, lp = shape(node[-2], guards)
    rn, rd, rp = shape(node[-1], guards)
    return ln + rn + 1, max(ld, rd) + 1, lp + rp if node[0] == "*" else max(lp, rp)


def literal(node, x):
    if type(node) is int:
        return node
    if node == "x":
        return x
    if node[0] == "if":
        _, op, a, b, c, yes, no = node
        compare = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}[op]
        selected = yes if compare(a * x * x + b * x + c, 0) else no
        return literal(selected, x)
    left, right = literal(node[1], x), literal(node[2], x)
    if node[0] == "+":
        return left + right
    if node[0] == "-":
        return left - right
    return left * right


def checked(seed, n):
    case = generate(seed, n)
    assert type(case) is tuple and len(case) == 2 and case == generate(seed, n)
    assert type(case[0]) is int and case[0] == n and 0 <= n <= 10**15
    expr = case[1]
    guards = []
    size, depth, degree = shape(expr, guards)
    assert size <= 95 and depth <= 24 and degree <= 8
    assert len(guards) == len(set(guards)) == 2
    assert all(a == -1 for _, a, b, c in guards)
    return expr, guards


def large(seed):
    n = 10**15
    expr, guards = checked(seed, n)
    # Recover the inputs independently. At this horizon the most even
    # split between workers and cartons per worker is always attainable.
    rng = Random(seed)
    opening = rng.randint(4, 11)
    last = rng.randint(5, 13)
    daily = 100 * rng.randint(110, 175)
    award = 100 * rng.randint(25, 90)
    extra = 50 * rng.randint(8, 24)
    combined = opening + last + n - 1
    peak = (combined // 2) * ((combined + 1) // 2)
    quota = peak * rng.randint(70, 82) // 100
    stretch = -((-peak * rng.randint(91, 97)) // 100)

    samples = {0, 1, n // 2, n - 2, n - 1}
    for _, a, b, c in guards:
        width = isqrt(b * b - 4 * a * c)
        for root in ((b - width) // 2, (b + width) // 2):
            samples.update(range(root - 2, root + 3))
    tiers = set()
    for x in samples:
        assert 0 <= x < n
        workers = opening + x
        cartons = workers * (last + n - 1 - x)
        earned = workers * daily
        if cartons > quota:
            earned += award
        if cartons >= stretch:
            earned += workers * extra
        tiers.add(int(cartons > quota) + int(cartons >= stretch))
        assert literal(expr, x) == earned, (seed, x, earned)
    assert tiers == {0, 1, 2}


def main():
    ties = set()
    sizes = tuple(range(21)) + (23, 31, 39, 47, 64)
    for seed in range(12):
        for n in sizes:
            expr, guards = checked(seed, n)
            expected = sum(literal(expr, x) for x in range(n))
            got = direct(n, expr)
            assert type(got) is int and got == expected, (seed, n, got, expected)
            for relation, a, b, c in guards:
                if any(a * x * x + b * x + c == 0 for x in range(n)):
                    ties.add(relation)
    assert ties == {">", ">="}
    for seed in (-41, 0, 1, 5, 99, 1000000000000000000001):
        large(seed)
    print("312 literal totals, both tie rules and six large boundary samples passed")


if __name__ == "__main__":
    main()
