"""Literal differential tests and closed totals near the maximum length."""

from itertools import product
from math import comb
from operator import lt, le, eq, ne, ge, gt
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


COMPARE = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
OPS = tuple(COMPARE)


def point(e, x):
    if type(e) is int:
        return e
    if e == "x":
        return x
    if e[0] == "if":
        _, op, a, b, c, yes, no = e
        selected = yes if COMPARE[op](a * x**2 + b * x + c, 0) else no
        return point(selected, x)
    u, v = point(e[1], x), point(e[2], x)
    if e[0] == "*":
        return u * v
    return u + v if e[0] == "+" else u - v


def shape(e):
    if type(e) is int:
        assert abs(e) <= 10**6
        return 1, 1, 0
    if e == "x":
        return 1, 1, 1
    assert type(e) is tuple
    if e[0] == "if":
        assert len(e) == 7 and e[1] in OPS
        assert all(type(a) is int and abs(a) <= 10**30 for a in e[2:5])
    else:
        assert len(e) == 3 and e[0] in ("+", "-", "*")
    nl, dl, kl = shape(e[-2])
    nr, dr, kr = shape(e[-1])
    return nl + nr + 1, max(dl, dr) + 1, kl + kr if e[0] == "*" else max(kl, kr)


def check(n, expr, expected=None):
    size, depth, degree = shape(expr)
    assert 0 <= n <= 10**15 and size <= 95 and depth <= 24 and degree <= 8
    if expected is None:
        assert n < 100
        expected = sum(point(expr, i) for i in range(n))
    actual = solve(n, expr)
    assert type(actual) is int and actual == expected, (n, expr, expected, actual)


def power(base, exponent):
    result = base
    for _ in range(1, exponent):
        result = ("*", result, base)
    return result


def random_tree(rng, depth, degree):
    if not depth or rng.randrange(6) == 0:
        if degree and rng.randrange(2):
            return "x"
        return rng.choice((0, -1, 1, 1000000, -1000000, rng.randrange(-25, 26)))
    if rng.randrange(3) == 0:
        op = rng.choice(("+", "-", "*"))
        dl = rng.randrange(degree + 1) if op == "*" else degree
        dr = degree - dl if op == "*" else degree
        return (op, random_tree(rng, depth - 1, dl), random_tree(rng, depth - 1, dr))

    u, v = rng.randrange(-4, 28), rng.randrange(-4, 28)
    scale = rng.choice((-10**25, -5, -1, 1, 4, 10**25))
    a, b, c = rng.choice((
        (0, 0, rng.randrange(-1, 2)),
        (0, scale, -scale * u + rng.randrange(-1, 2)),
        (scale, -scale * (u + v), scale * u * v),
        (scale, -2 * scale * u, scale * u * u + rng.randrange(-2, 3)),
        (rng.randrange(-5, 6), rng.randrange(-50, 51), rng.randrange(-100, 101)),
    ))
    return ("if", rng.choice(OPS), a, b, c,
            random_tree(rng, depth - 1, degree), random_tree(rng, depth - 1, degree))


def small():
    count = 0
    # Distinct positive and negative costs expose a wrong choice even at x=0.
    for op, a, b, c in product(OPS, range(-2, 3), range(-4, 5), range(-3, 4)):
        check(11, ("if", op, a, b, c, ("+", 1, "x"), ("-", -3, "x")))
        count += 1
    for op, a, u, v in product(OPS, (-3, 2), (-1, 0, 2, 9), (0, 2, 3, 9, 10)):
        check(10, ("if", op, a, -a * (u + v), a * u * v, 19, -11))
        count += 1

    square = ("*", "x", "x")
    gate = ("if", "!=", 1, -12, 27, ("-", 7, "x"), -3)
    mask = ("if", "<", 1, -15, 44, gate, ("if", "==", 0, 1, -2, 9, square))
    expressions = [
        0, -1000000, "x", ("if", "<", 0, 1, -10, ("*", 2, "x"), 25),
        ("-", mask, mask), ("*", mask, ("+", mask, 3)),
        ("if", "==", 1, -12, 27, mask, ("*", -2, gate)),
        ("if", "!=", 2, -11, 5, mask, gate),
        ("*", ("-", square, square), mask), ("-", 2, mask),
        ("if", "<=", 4, -12, 9, 1, 0),
        ("if", ">=", -1, 18, -81, ("-", 12, square), -3),
    ]
    expressions.extend(power(("-", "x", 3), k) for k in range(1, 9))
    for expr in expressions:
        for n in range(16):
            check(n, expr)
            count += 1

    # A nested guard chain simultaneously reaches the three schema limits.
    deep = power(("-", "x", 2), 8)
    other = ("+", ("*", 3, power(("+", "x", 1), 8)), 1)
    for k in range(10, 24):
        deep = ("if", "!=", 1, -2 * k, k * k, deep, -k)
    full = ("if", ">=", -1, 60, -500, deep, other)
    assert shape(full) == (95, 24, 8)
    for n in (0, 1, 10, 11, 24, 25, 50, 51, 64):
        check(n, full)
        count += 1

    # Many distinct switches, including one at the origin.
    pieces = [("if", "==", 1, -96, i * (96 - i), i + 1, -1) for i in range(24)]
    while len(pieces) > 1:
        pieces = [("+", pieces[i], pieces[i+1]) for i in range(0, len(pieces) - 1, 2)] + (
            pieces[-1:] if len(pieces) % 2 else []
        )
    check(97, pieces[0])
    count += 1

    rng = Random(62819)
    for _ in range(480):
        expr = random_tree(rng, 5, 8)
        check(rng.randrange(41), expr)
        count += 1
    return count


def large():
    limit = 10**15
    n = limit
    t = n - 1
    eighth = power("x", 8)
    # A single costly point and a large cancellation in its guard.
    check(n, ("if", "==", 1, -2 * t, t * t, ("*", 5, eighth), -2), 5 * t**8 - 2 * t)

    # Consecutive roots and a discriminant of one.
    n -= 1
    u = n - 3
    check(n, ("if", "<=", 1, -2 * u - 1, u * (u + 1), ("-", "x", 1), 0), 2 * u - 1)

    # A negative square with its only root halfway between integers.
    odd = ("+", ("*", 2, "x"), 1)
    k = n - 2
    check(n, ("if", "<", -4, 4 * k, -k * k, odd, -999999), n * n)

    # Sum of odd numbers on a closed interval, omitting two interior spikes.
    n = limit - 13
    lo, hi = n // 4, 3 * n // 4
    u, v = lo + 3, hi - 1
    keep = ("if", ">=", -1, lo + hi, -lo * hi, 1, 0)
    holes = ("if", "!=", 1, -u - v, u * v, odd, 0)
    check(n, ("*", keep, holes), (hi + 1)**2 - lo**2 - 2 * (u + v + 1))

    # The linear threshold is just below t. Successive powers telescope.
    t = n // 3
    increment = ("-", power(("+", "x", 1), 8), eighth)
    check(n, ("if", ">", 0, limit, 1 - limit * t, increment, -7),
          n**8 - t**8 - 7 * t)

    # A nonsquare discriminant admits exactly t-1, t and t+1.
    check(n, ("if", "<=", 1, -2 * t, t * t - 3, ("-", 2, "x"),
              ("if", "==", 0, 0, 0, 4, -1)), 4 * (n - 3) + 6 - 3 * t)

    # The roots of (2x-1)(x-t) are one half and t.
    check(n, ("if", "==", 2, -2 * t - 1, t, odd, 0), 2 * t + 1)
    check(n, ("if", "!=", 2, -2 * t - 1, t, 0, odd), 2 * t + 1)

    # An integer root at zero and one just beyond the final position.
    check(limit, ("if", "==", 1, -limit, 0, 81, -2), 81 - 2 * (limit - 1))
    # Recover all nine moments independently by telescoping differences
    # of (x+1)**(k+1) and x**(k+1), then applying the binomial theorem.
    count = 9
    for n in (limit - 1, limit):
        moments = []
        for k in range(9):
            lower = sum(comb(k + 1, i) * moments[i] for i in range(k))
            value, remainder = divmod(n**(k + 1) - lower, k + 1)
            assert not remainder
            moments.append(value)
            check(n, power("x", k) if k else 1, value)
            count += 1
    return count


if __name__ == "__main__":
    print(small(), "literal comparisons and", large(), "analytic checks passed.")
