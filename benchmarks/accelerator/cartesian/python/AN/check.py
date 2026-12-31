"""Independent exhaustive checks for small inputs and closed forms for large ones."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _counts, solve


def evaluate(node, choice):
    if type(node) is int:
        return node
    op, x, y = node
    if op == "col":
        return choice[x][y]
    a, b = evaluate(x, choice), evaluate(y, choice)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    assert op == "*"
    return a * b


def check(tables, expr, expected=None):
    if expected is None:
        expected = sum(evaluate(expr, choice) for choice in product(*tables))
    actual = solve(tables, expr)
    assert type(actual) is int and actual == expected, (expr, actual, expected)


def hand_examples():
    x, y = ("col", 0, 0), ("col", 0, 1)
    rows = ((2, 3, 9, -3), (-2, -3, 8, 3), (2, 3, 9, -3))
    idle = ((0, 0, 0, 0),) * 5
    check((rows,), ("*", x, y), 18)
    check((rows, idle), ("-", ("*", x, y), ("*", x, x)), 30)
    check((rows, idle), -7, -105)
    check((rows, ()), x, 0)
    check(((),), 5, 0)
    check((rows,), ("*", ("-", x, x), 9), 0)
    lhs = ("*", ("+", x, y), ("-", x, y))
    rhs = ("-", ("*", x, x), ("*", y, y))
    check((rows,), ("-", lhs, rhs), 0)
    check((rows, rows), ("*", ("+", x, ("col", 1, 1)), ("-", y, ("col", 1, 0))))


def differential():
    for seed in range(256):
        rng = Random(seed)
        m = rng.randrange(1, 5)
        pool = (-1000000, -3, -1, 0, 1, 2, 1000000)
        tables = tuple(
            tuple(tuple(rng.choice(pool) for _ in range(4))
                  for _ in range(rng.randrange(1, 4)))
            for _ in range(m)
        )

        def tree(depth):
            if not depth or rng.randrange(5) == 0:
                if rng.randrange(4) == 0:
                    return rng.choice(pool)
                return "col", rng.randrange(m), rng.randrange(4)
            op = rng.choice(("+", "-", "*", "*"))
            return op, tree(depth - 1), tree(depth - 1)

        check(tables, tree(4))


def projections():
    x, y, z, w = (("col", 0, i) for i in range(4))
    p = ("*", ("*", x, y), ("+", x, y))
    q = ("+", ("*", ("*", x, x), x), z)
    r = ("*", ("*", x, y), ("*", z, w))
    expr = ("-", ("+", p, q), r)

    # An unrelated unique serial number must not suppress reuse of (x, y).
    repeated = tuple((i % 3 - 1, 2 - i % 4, i, i % 5 - 2) for i in range(384))
    assert _counts(repeated, (0, 1)) == {
        (x, y): 32 for x in (-1, 0, 1) for y in (-1, 0, 1, 2)
    }
    assert _counts(repeated, (0, 1, 2, 3)) is None
    check((repeated,), expr)
    check((repeated[:12] * 20,), expr)
    check((tuple((i, i - 5, -i, 3) for i in range(400)),), expr)

    # Unequal frequencies exercise the pairing of projected values and counts.
    skew = ((2, 3, 1, -4),) * 79 + ((3, -2, 1, 6),) * 46 + ((0, 7, -4, 3),) * 3
    assert _counts(skew, (0,)) == {2: 79, 3: 46, 0: 3}
    check((skew,), expr)
    check((skew[::-1],), expr)
    check((skew, repeated[:2]), ("*", expr, ("-", ("col", 1, 0), z)))

    # The sampled regions repeat but most of the full projection is unique.
    misleading = tuple(
        (1, 1, 1, 1) if i % 800 < 24 or i >= 2370 else (i, -i, i + 1, 3)
        for i in range(2400)
    )
    assert _counts(misleading, (0, 1)) is None
    check((misleading,), expr)
    check((repeated,), expr)


def large_products():
    # 127 nodes and one exponent of 64 in the most significant byte.
    big = ((1000000, -1000000, 2, -1000000),) * 65536
    power = ("col", 7, 3)
    for _ in range(6):
        power = ("*", power, power)
    check((big,) * 8, power, (1 << 128) * 1000000**64)
    check((big,) * 8, -1, -(1 << 128))

    # 256 terms before collection. Each table sums x + 1 to exactly 128.
    small = ((2, 0, 0, 0), (-2, 0, 0, 0)) * 64
    expr = ("+", ("col", 0, 0), 1)
    for i in range(1, 8):
        expr = ("*", expr, ("+", ("col", i, 0), 1))
    check((small,) * 8, expr, 128**8)


if __name__ == "__main__":
    hand_examples()
    differential()
    projections()
    large_products()
    print("Hand cases, 256 seeded comparisons, projections and large products passed")
