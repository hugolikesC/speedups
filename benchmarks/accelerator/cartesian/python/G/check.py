"""Differential checks with a literal interpreter and tiny Cartesian products."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def evaluate(node, choice):
    if type(node) is int:
        return node
    op, a, b = node
    if op == "col":
        return choice[a][b]
    left = evaluate(a, choice)
    right = evaluate(b, choice)
    if op == "+":
        return left + right
    if op == "-":
        return left - right
    return left * right


def verify(tables, expr, expected):
    result = solve(tables, expr)
    assert type(result) is int and result == expected, (tables, expr, result, expected)


def compare(tables, expr):
    verify(tables, expr, sum(evaluate(expr, choice) for choice in product(*tables)))


def generate_tiny(seed):
    rng = Random(seed)
    tables = []
    for _ in range(rng.randint(1, 5)):
        rows = []
        for _ in range(rng.randint(1, 3)):
            if rows and rng.randrange(4) == 0:
                rows.append(rows[0])
            else:
                rows.append(tuple(rng.randint(-9, 9) for _ in range(4)))
        tables.append(tuple(rows))

    # At height four the maximum expansion is 256 terms.
    def formula(height):
        if not height or rng.randrange(6) == 0:
            if rng.randrange(4) == 0:
                return rng.randint(-5, 5)
            return "col", rng.randrange(len(tables)), rng.randrange(4)
        a = formula(height - 1)
        b = a if rng.randrange(6) == 0 else formula(height - 1)
        return rng.choice(("+", "-", "*", "*")), a, b

    return tuple(tables), formula(4)


def hand_checks():
    x, y, z = ("col", 0, 0), ("col", 0, 1), ("col", 1, 2)
    a = ((2, 5, 0, 0), (-2, -5, 0, 0), (2, 5, 0, 0))
    b = ((1, 0, -3, 0), (2, 0, 3, 0))
    verify((a, ()), x, 0)
    verify(((),), 9, 0)
    verify((a, b), -11, -66)
    verify((a, b), ("-", 3, 8), -30)
    verify((a, b), ("*", x, y), 60)
    verify((a, b), ("*", x, x), 24)
    verify((a, b), ("*", x, z), 0)
    verify((a, b), ("*", ("+", x, z), ("-", y, z)), 6)
    verify((a, b), ("-", ("+", x, z), ("+", z, x)), 0)
    verify((a, b), ("+", ("-", ("+", x, z), ("+", z, x)), 2), 12)
    verify((a, b), ("*", ("-", 9, 8), ("+", x, 0)), 4)

    # A shared calculation is both an output and an input to a later product.
    local = ("+", x, y)
    compare((a, b), ("*", ("+", local, z), ("+", local, 1)))
    compare((a, b), ("-", ("*", 0, ("+", x, z)), ("-", z, 4)))

    # 65,536 choices per table. The implicit product contains 2**128 rows.
    big = ((1_000_000, -1_000_000, 2, 0),) * 65536
    tables = (big,) * 8
    verify(tables, -7, -7 * 2 ** 128)
    verify(tables, ("*", ("*", x, y), z), -2 * 10 ** 12 * 2 ** 128)
    diff = ("-", x, y)
    verify(tables, ("*", diff, diff), 4 * 10 ** 12 * 2 ** 128)

    # Reuse L as both an output and a factor across unequal blocks.
    varied = ((1, 3, 0, 0),) * 32768 + ((2, -4, 0, 0),) * 173
    rates = ((0, 0, 3, 0), (0, 0, 4, 0))
    weighted = ("+", ("*", local, z), ("*", local, local))
    expected = 7 * (4 * 32768 - 2 * 173) + 2 * (16 * 32768 + 4 * 173)
    verify((varied, rates), weighted, expected)

    # A 127-node repeated product requires exact arithmetic well beyond 64 bits.
    power = ("*", x, z)
    for _ in range(5):
        power = ("*", power, power)
    verify((a, b), power, 6 * 6 ** 32)


def widest_expansion():
    tables = tuple(((i, -3, 1, 0), (1, i + 1, -2, 3)) for i in range(8))
    terms = tuple(("+", ("col", i, 0), ("col", (i + 1) % 8, 1))
                  for i in range(8))
    expr = terms[0]
    for term in terms[1:]:
        expr = ("*", expr, term)
    compare(tables, expr)


def main():
    hand_checks()
    widest_expansion()
    for seed in range(512):
        compare(*generate_tiny(seed))
    print("Passed hand checks, a 256-term expansion and 512 seeded comparisons.")


if __name__ == "__main__":
    main()
