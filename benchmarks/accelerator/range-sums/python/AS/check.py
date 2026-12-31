"""Independent bounded enumeration and identities on enormous ranges."""

from math import comb, factorial
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def var(i):
    return ("var", i)


def times(items):
    if not items:
        return 1
    if len(items) == 1:
        return items[0]
    k = len(items) // 2
    return ("*", times(items[:k]), times(items[k:]))


def falling(i, p):
    return times([("-", var(i), j) for j in range(p)])


def evaluate(expr, pos):
    if type(expr) is int:
        return expr
    if expr[0] == "var":
        return pos[expr[1]]
    op, left, right = expr
    x, y = evaluate(left, pos), evaluate(right, pos)
    if op == "+":
        return x + y
    if op == "-":
        return x - y
    assert op == "*"
    return x * y


def exhaustive(bounds, expr):
    # Count every prefix, including iterations whose inner loop is empty.
    remaining = 512

    def visit(prefix):
        nonlocal remaining
        i = len(prefix)
        if i == len(bounds):
            return evaluate(expr, prefix)
        row = bounds[i]
        stop = row[0] + sum(row[j + 1] * x for j, x in enumerate(prefix))
        remaining -= stop
        if remaining < 0:
            raise ValueError("Oracle work cap exceeded")
        return sum(visit(prefix + (k,)) for k in range(stop))

    return visit(())


def verify(bounds, expr, expected):
    result = solve(bounds, expr)
    assert type(result) is int and result == expected, (bounds, expr, result, expected)


def small_enough(bounds):
    # Simultaneously widest prefix gives a conservative work bound.
    maxima = []
    width, work = 1, 0
    for row in bounds:
        n = row[0] + sum(a * x for a, x in zip(row[1:], maxima))
        if not n:
            return True
        width *= n
        work += width
        if work > 512:
            return False
        maxima.append(n - 1)
    return True


def random_bounds(rng, d, mode):
    rows = [(rng.randint(1, 4),)]
    for i in range(1, d):
        coefficients = [0] * i
        c = rng.randint(0, 2)
        if mode == 0:
            c += 1
        elif mode == 1:
            coefficients[rng.randrange(i)] = 1
        elif mode == 2:
            coefficients[rng.randrange(i)] = rng.randint(1, 8)
        elif mode == 3:
            coefficients = [rng.randint(0, 2) for _ in range(i)]
        elif mode == 4:
            coefficients = [rng.randrange(2) for _ in range(i)]
            c = rng.randint(1, 3)
        else:
            c = rng.randint(0, 5)
        rows.append((c, *coefficients))
    if mode == 5:
        i = rng.randrange(d)
        rows[i] = (0,) * (i + 1)
    return tuple(rows)


def random_expr(rng, d, mode):
    def tree(degree, height):
        if not height or not rng.randrange(5):
            if degree and rng.randrange(4):
                return var(rng.randrange(d))
            return rng.choice((-1_000_000, -17, -1, 0, 1, 3, 1_000_000))
        op = rng.choice(("+", "-", "*", "*"))
        if op == "*":
            k = rng.randrange(degree + 1)
            return (op, tree(k, height - 1), tree(degree - k, height - 1))
        return (op, tree(degree, height - 1), tree(degree, height - 1))

    degree = 10 - d
    x, y = var(rng.randrange(d)), var(d - 1)
    if mode == 0:
        return rng.randint(-100, 100)
    if mode == 1:
        return times([y] * degree)
    if mode == 2:
        return times([("-", x, rng.randint(-4, 3)) for _ in range(degree)])
    if mode == 3:
        return ("-", ("*", x, y), ("*", y, x))
    if mode == 4:
        term = tree(degree // 2, 3)
        return ("*", term, term)
    if mode == 5:
        return times([("+", var(rng.randrange(d)), var(rng.randrange(d))) for _ in range(degree)])
    return tree(degree, 4)


def randomized():
    rng = Random(350619)
    for d in range(1, 6):
        for mode in range(6):
            # Reject broad rectangles before asking the oracle to enumerate.
            seen = 0
            for _ in range(1000):
                bounds = random_bounds(rng, d, mode)
                if not small_enough(bounds):
                    continue
                expr = random_expr(rng, d, seen % 12)
                verify(bounds, expr, exhaustive(bounds, expr))
                seen += 1
                if seen == 24:
                    break
            assert seen == 24, (d, mode, seen)


def power_identities():
    for p in range(10):
        expr = times([var(0)] * p)
        for n in range(16):
            verify(((n,),), expr, sum(i**p for i in range(n)))
    # Consecutive outer sums isolate one inner sum at the specified stop.
    for p in range(9):
        expr = times([var(1)] * p)
        for c, slope in ((0, 1), (1, 1), (2, 1), (3, 1), (0, 8), (6, 5)):
            previous = 0
            for x in range(p + 3):
                total = solve(((x + 1,), (c, slope)), expr)
                assert type(total) is int
                assert total - previous == sum(y**p for y in range(c + slope*x))
                previous = total
    # Vary the existing exponent of the parent variable, including the
    # largest allowed total degree on each side of a skipped middle index.
    for p in range(8):
        for c in range(3):
            for bound in ((c, 1, 0), (c, 0, 1)):
                shape = ((4,), (3, 0), bound)
                expr = times([var(2)] * p + [var(0)] * (7 - p))
                verify(shape, expr, exhaustive(shape, expr))


def boundaries():
    # 32 leaves give 63 nodes and the asymmetric sum has depth 24.
    expr = times([var(1)] * 5 + [1_000_000, -1_000_000] * 4)
    for i in range(19):
        expr = ("+" if i % 2 else "-", expr, -1_000_000)
    bounds = ((3,), (1, 1), (2, 0, 0), (1, 1, 0, 0), (1, 0, 1, 1, 0))
    verify(bounds, expr, exhaustive(bounds, expr))
    # A singleton outer range can force a later range to be empty.
    verify(((1,), (0, 8), (10**15, 8, 8)), var(2), 0)
    verify(((2,), (0, 1), (2, 0, 1)), ("+", var(0), 1), 4)
    for bounds in (
        ((1,), (1, 8), (2, 3, 7), (2, 1, 2, 1)),
        ((1,), (1, 8), (1, 2, 3), (1, 3, 4, 7)),
        ((2,), (1, 0), (1, 1, 8), (0, 1, 6, 2)),
    ):
        expr = ("*", ("+", var(1), 7), ("-", ("*", var(2), var(3)), ("+", var(0), 4)))
        verify(bounds, expr, exhaustive(bounds, expr))


def huge():
    n = 10**15
    # An ordered set of nine positions below a tenth.
    verify(((n,),), falling(0, 9), factorial(9) * comb(n, 10))
    chain = ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1))
    verify(chain, 1, comb(n, 5))
    verify(chain, falling(4, 5), factorial(5) * comb(n, 10))
    for offset in range(3):
        verify(((n,), (offset, 1)), falling(1, 8), factorial(8) * comb(n + offset, 10))

    lengths = [n, n - 3, n - 27, n - 8, n - 2]
    box = tuple((v,) + (0,) * i for i, v in enumerate(lengths))
    answer = 1
    for v in lengths:
        answer *= v * (v - 1) // 2 - 2*v
    verify(box, times([("-", var(i), 2) for i in range(5)]), answer)

    # The first L odd integers total L squared, here L = n + 8*x + 7*y.
    first = n * (n - 1) // 2
    second = first * (2*n - 1) // 3
    answer = n**4 + 30*n*n*first + 113*n*second + 112*first**2
    verify(((n,), (n, 0), (n, 8, 7)), ("+", ("*", 2, var(2)), 1), answer)

    # A nonzero antisymmetric polynomial sums to zero on this symmetric domain.
    symmetric = ((n,), (n, 0), (n, 1, 1), (n, 2, 2, 3), (n, 8, 8, 6, 7))
    body = ("+", ("+", var(2), var(3)), var(4))
    verify(symmetric, ("*", ("-", var(0), var(1)), times([body] * 4)), 0)

    # Telescope at a huge inner limit with two independent outer coordinates.
    z = var(2)
    difference = ("-", times([("+", z, 1)] * 7), times([z] * 7))
    answer = sum((n + 8*x + 6*y)**7 for x in range(4) for y in range(5))
    verify(((4,), (5, 0), (n, 8, 6)), difference, answer)

    # At each x, the two unused indices contribute 2*x and 5*x choices.
    # The other two give 4*C(3*x, 2), for 180*x**4 - 60*x**3 in total.
    counts = ((n,), (0, 2), (0, 3, 0), (0, 0, 0, 4), (0, 5, 0, 0, 0))
    fourth = comb(n, 2) + 14*comb(n, 3) + 36*comb(n, 4) + 24*comb(n, 5)
    verify(counts, 1, 180*fourth - 60*comb(n, 2)**2)


if __name__ == "__main__":
    randomized()
    power_identities()
    boundaries()
    huge()
    print("Passed 720 random cases, power identities, input limits and eleven huge examples.")
