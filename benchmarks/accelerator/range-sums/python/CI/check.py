"""Independent bounded enumeration and combinatorial checks."""

from math import comb
from operator import add, mul, sub
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


class TooManyPositions(Exception):
    pass


def exhaustive(bounds, expr):
    remaining = 600
    operators = {"+": add, "-": sub, "*": mul}

    def evaluate(node, positions):
        if type(node) is int:
            return node
        if node[0] == "var":
            return positions[node[1]]
        return operators[node[0]](evaluate(node[1], positions), evaluate(node[2], positions))

    def visit(prefix):
        nonlocal remaining
        if len(prefix) == len(bounds):
            return evaluate(expr, prefix)
        spec = bounds[len(prefix)]
        stop = spec[0] + sum(c * x for c, x in zip(spec[1:], prefix))
        # Charge all children before entering their range, even on empty branches.
        if stop > remaining:
            raise TooManyPositions
        remaining -= stop
        total = 0
        for x in range(stop):
            total += visit(prefix + (x,))
        return total

    return visit(())


def verify(bounds, expr, expected=None):
    if expected is None:
        expected = exhaustive(bounds, expr)
    answer = solve(bounds, expr)
    assert type(answer) is int and answer == expected, (bounds, expr, answer, expected)


def var(i):
    return ("var", i)


def power(x, k):
    if not k:
        return 1
    value = x
    for _ in range(k - 1):
        value = ("*", value, x)
    return value


def random_expr(rng, d, degree, depth, favorite):
    if not degree:
        return rng.choice((-1_000_000, -8, -1, 0, 1, 2, 9, 1_000_000))
    if not depth or rng.randrange(5) == 0:
        if rng.randrange(4) == 0:
            return rng.randint(-4, 4)
        return var(favorite if rng.randrange(2) else rng.randrange(d))
    op = rng.choice(("+", "-", "*", "*"))
    if op == "*":
        left = rng.randint(0, degree)
        right = degree - left
    else:
        left = right = degree
    return (op, random_expr(rng, d, left, depth - 1, favorite),
            random_expr(rng, d, right, depth - 1, favorite))


def randomized():
    rng = Random(907151)
    count = 0
    for attempt in range(1600):
        d = rng.randint(1, 5)
        mode = attempt % 5
        rows = [(rng.randint(0 if mode == 0 else 1, 5),)]
        for i in range(1, d):
            c = rng.randint(0, 3)
            if mode == 0:
                slopes = (0,) * i
            elif mode == 1:
                index = rng.randrange(i)
                slopes = tuple(int(j == index) for j in range(i))
                c = rng.randrange(3)
            elif mode == 2:
                slopes = tuple(rng.randint(0, 2) for _ in range(i))
            elif mode == 3:
                slopes = tuple(rng.choice((0, 0, 0, 1, 2, 4, 8)) for _ in range(i))
            else:
                slopes = (0,) * (i - 1) + (rng.choice((0, 1)),)
            rows.append((c,) + slopes)
        bounds = tuple(rows)
        expr = random_expr(rng, d, 10 - d, rng.randint(1, 5), rng.randrange(d))
        try:
            expected = exhaustive(bounds, expr)
        except TooManyPositions:
            continue
        verify(bounds, expr, expected)
        count += 1
        if count == 600:
            return
    raise AssertionError("Too few small cases")


def powers_and_boundaries():
    x, y = var(0), var(1)
    for p in range(10):
        for n in range(12):
            verify(((n,),), power(x, p), sum(i ** p for i in range(n)))
            if p < 9:
                for row in ((0, 1), (1, 1), (2, 1), (3, 2)):
                    verify(((n,), row), power(y, p))
    for p in range(9):
        mixed = ("*", power(x, 8 - p), power(y, p))
        for row in ((0, 1), (1, 1), (2, 1), (1, 8), (3, 0)):
            verify(((7,), row), mixed)
    for p in range(8):
        mixed = ("*", power(y, 7 - p), power(var(2), p))
        for row in ((0, 1, 0), (1, 0, 1), (0, 0, 1), (1, 1, 0), (2, 2, 3)):
            verify(((4,), (1, 1), row), mixed)
    verify(((3,), (0, 0)), -4)
    verify(((4,), (0, 2), (1, 0, 0)), 0)
    verify(((2,), (3, 1), (1, 1, 2)), ("-", ("*", x, y), ("*", y, x)))
    verify(((5,), (1, 0)), ("-", ("*", x, x), ("+", x, -3)))
    verify(((4,), (2, 1)), ("-", ("*", ("+", x, y), ("-", x, y)), ("*", x, x)))
    deep = x
    for i in range(23):
        deep = ("-", -i, deep)
    verify(((6,),), deep)


def huge():
    n = 10**15
    first = n * (n - 1) // 2
    second = n * (n - 1) * (2 * n - 1) // 6
    x, y, z = map(var, range(3))
    verify(((n,),), power(x, 3), first * first)
    verify(((n,), (n, 0), (n, 0, 0)), ("*", power(("-", x, y), 2), z),
           first * n * n * (n * n - 1) // 6)

    # Each strict chain represents a five-element subset exactly once.
    strict = ((n,),) + tuple((0,) * i + (1,) for i in range(1, 5))
    verify(strict, -17, -17 * comb(n, 5))

    # Repeated summation of C(j,5) over inclusive chains raises the lower
    # binomial index once per loop by the hockey-stick identity.
    weak = ((n,),) + tuple((1,) + (0,) * (i - 1) + (1,) for i in range(1, 5))
    falling = var(4)
    for i in range(1, 5):
        falling = ("*", falling, ("-", var(4), i))
    verify(weak, falling, 120 * comb(n + 4, 10))

    # For L = n + 8x + 3y, use twice the triangle number L*L - L.
    twice = n * (n - 1) * n * n + (2 * n - 1) * 11 * n * first
    twice += 73 * n * second + 48 * first * first
    verify(((n,), (n, 0), (n, 8, 3)), z, twice // 2)
    verify(((n,), (2, 1)), ("-", x, y), (second + first - 2 * n) // 2)
    verify(((n,), (1, 0), (0, 0, 8), (n, 8, 8, 8)), -1_000_000, 0)
    # Swapping the first and third indices negates the contribution
    # without changing the region, even at the maximum total degree.
    symmetric = ((n,), (n, 0), (n, 0, 0), (n, 0, 0, 0), (n, 8, 3, 8, 3))
    verify(symmetric, ("*", ("-", x, z), power(var(4), 4)), 0)
    ninth = x
    eighth = y
    for i in range(1, 9):
        ninth = ("*", ninth, ("-", x, i))
        if i < 8:
            eighth = ("*", eighth, ("-", y, i))
    verify(((n,),), ninth, 362880 * comb(n, 10))
    verify(((n,), (2, 1)), eighth, 40320 * comb(n + 2, 10))


if __name__ == "__main__":
    randomized()
    powers_and_boundaries()
    huge()
    print("Passed 600 random cases, power and boundary checks, and ten huge cases.")
