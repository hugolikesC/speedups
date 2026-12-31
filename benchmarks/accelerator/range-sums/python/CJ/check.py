"""Exhaustive small boxes and independent counting identities."""

from itertools import product
from math import comb, factorial, prod
from operator import add, mul, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _P, _SCALE, solve


OPS = {"+": add, "-": sub, "*": mul}


class TooLarge(Exception):
    pass


def literal(bounds, expr):
    """Limit the entire traversal, counting visits to incomplete prefixes too."""
    budget = 2048

    def value(node, prefix):
        if type(node) is int:
            return node
        if node[0] == "var":
            return prefix[node[1]]
        op, a, b = node
        return OPS[op](value(a, prefix), value(b, prefix))

    def walk(prefix):
        nonlocal budget
        i = len(prefix)
        if i == len(bounds):
            return value(expr, prefix)
        row = bounds[i]
        stop = row[0] + sum(row[k + 1] * prefix[k] for k in range(i))
        if stop > budget:
            raise TooLarge
        budget -= stop
        return sum(walk(prefix + (k,)) for k in range(stop))

    return walk(())


def verify(bounds, expr, expected):
    result = solve(bounds, expr)
    assert type(result) is int and result == expected, (bounds, expr, expected, result)


def power(i, exponent):
    term = 1
    for _ in range(exponent):
        term = "*", term, ("var", i)
    return term


def falling(i, count):
    term = 1
    for j in range(count):
        term = "*", term, ("-", ("var", i), j)
    return term


def random_expr(rng, d, degree, depth):
    if not degree:
        return rng.choice((-1_000_000, -4, -1, 0, 1, 3, 1_000_000))
    if not depth or rng.randrange(6) == 0:
        return "var", rng.randrange(d)
    op = rng.choice(("+", "-", "*", "*"))
    if op == "*":
        left = rng.randrange(degree + 1)
        right = degree - left
    else:
        left = right = degree
    a = random_expr(rng, d, left, depth - 1)
    b = random_expr(rng, d, right, depth - 1)
    return op, a, b


def random_checks():
    rng = Random(347519)
    checked = 0
    nonzero = 0
    for attempt in range(1500):
        d = rng.randrange(1, 6)
        rows = []
        for i in range(d):
            if attempt % 4 == 0:
                row = (rng.randint(1, 4),) + (0,) * i
            elif i and attempt % 4 == 1:
                pick = rng.randrange(i)
                row = (rng.randrange(3),) + tuple(int(j == pick) for j in range(i))
            else:
                slopes = tuple(rng.choice((0, 0, 0, 1, 1, 2, 3, 8)) for _ in range(i))
                row = (rng.randrange(4),) + slopes
            rows.append(row)
        bounds = tuple(rows)
        expr = random_expr(rng, d, 10 - d, 4)
        if attempt % 17 == 0:
            expr = "-", expr, expr
        elif attempt % 13 == 0:
            expr = power(rng.randrange(d), 10 - d)
        try:
            expected = literal(bounds, expr)
        except TooLarge:
            continue
        verify(bounds, expr, expected)
        checked += 1
        nonzero += expected != 0
        if checked == 720:
            break
    assert checked == 720 and nonzero >= 200
    return checked


def small_identities():
    # Verify the scaled polynomials before any integer division. The
    # difference is of degree at most p, so p+1 evaluations suffice.
    assert len(_P) == 10
    for p, rule in enumerate(_P):
        assert all(1 <= r <= p + 1 for r, _ in rule)
        for n in range(p + 1):
            difference = sum(c * ((n + 1)**r - n**r) for r, c in rule)
            assert difference == _SCALE * n**p
    for p in range(10):
        for n in range(p + 3):
            expr = power(0, p)
            verify(((n,),), expr, sum(j**p for j in range(n)))
    for p in range(9):
        for bias in (0, 1, 2, 7):
            for slope in (1, 3, 8):
                bounds = ((8,), (bias, slope))
                expr = power(1, p)
                verify(bounds, expr, literal(bounds, expr))
    for bounds in (((0,),), ((5,), (0, 0)), ((1,), (0, 1), (5, 7, 2))):
        verify(bounds, -8, 0)
    x, y = ("var", 0), ("var", 1)
    expr = ("-", ("*", ("+", x, y), ("-", x, y)), ("-", ("*", x, x), ("*", y, y)))
    verify(((5,), (1, 2)), expr, 0)


def large_identities():
    n = 10**15
    # A strictly decreasing d-tuple with r ordered, distinct lower elements
    # chooses d+r positions, then permutes the r lower ones. Weak chains
    # become strict after adding d-1, d-2, ..., 0 to the selected indices.
    for d in range(1, 6):
        r = 10 - d
        for bias in (0, 1):
            bounds = ((n,),) + tuple((bias,) + (0,) * (i - 1) + (1,) for i in range(1, d))
            expected = factorial(r) * comb(n + bias * (d - 1), d + r)
            verify(bounds, falling(d - 1, r), expected)

    # Summing a binomial coefficient over independent coordinates
    # telescopes to the alternating sum at the corners of the box.
    for d in (3, 4, 5):
        lengths = tuple(n - 311 * i for i in range(d - 1))
        bias = n - 13
        bounds = tuple((v,) + (0,) * i for i, v in enumerate(lengths))
        bounds += ((bias,) + (1,) * (d - 1),)
        r = 10 - d
        expected = 0
        for flags in product((0, 1), repeat=d - 1):
            endpoint = bias + sum(v for v, keep in zip(lengths, flags) if keep)
            expected += (-1)**flags.count(0) * comb(endpoint, r + d)
        verify(bounds, falling(d - 1, r), factorial(r) * expected)

    # The sum of the first m odd integers is m squared.
    b, a = n - 5, 8
    squares = n * (n - 1) * (2 * n - 1) // 6
    expected = n * b*b + b*a*n*(n - 1) + a*a*squares
    verify(((n,), (b, a)), ("+", ("*", 2, ("var", 1)), 1), expected)
    verify(((1,), (0, 8), (n, 8, 8)), power(2, 7), 0)
    verify(((n,), (n, 0), (n, 0, 0)), -1_000_000, -1_000_000 * n**3)

    # The odd-number sum gives the square of a weighted affine stop.
    # Its second moment is its squared mean plus independent variances.
    lengths = (n, n - 3, n - 10, n - 97)
    slopes = (1, 8, 3, 5)
    rows = tuple((m,) + (0,) * i for i, m in enumerate(lengths))
    twice_mean = 2 * b + sum(w * (m - 1) for w, m in zip(slopes, lengths))
    variance12 = sum(w*w * (m*m - 1) for w, m in zip(slopes, lengths))
    expected = prod(lengths) * (3 * twice_mean**2 + variance12) // 12
    verify(rows + ((b,) + slopes,), ("+", ("*", 2, ("var", 4)), 1), expected)

    # Exactly 32 leaves, 31 internal nodes and depth 24. The nonlinear
    # terms cancel, leaving 4*x - 14.
    x = ("var", 0)
    expr = x
    for _ in range(20):
        expr = "-", expr, 1
    block = ("*", ("+", x, 7), ("-", x, 3))
    expr = ("+", ("-", ("+", expr, block), block), ("*", 3, ("+", x, 2)))
    verify(((n,),), expr, 2 * n * (n - 1) - 14 * n)


if __name__ == "__main__":
    small_identities()
    count = random_checks()
    large_identities()
    print(count, "random cases, elementary power sums and 18 large identities passed")
