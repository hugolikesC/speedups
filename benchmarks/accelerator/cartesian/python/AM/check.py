"""Independent enumeration for tiny cases and closed forms for large ones."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def evaluate(tree, choice):
    if type(tree) is int:
        return tree
    op, left, right = tree
    if op == "col":
        return choice[left][right]
    a = evaluate(left, choice)
    b = evaluate(right, choice)
    if op == "+":
        return a + b
    if op == "-":
        return a - b
    return a * b


def shape(tree):
    if type(tree) is int or tree[0] == "col":
        return (1, 1, 1)
    a, b, c = shape(tree[1])
    d, e, f = shape(tree[2])
    return (1 + a + d, 1 + max(b, e), c * f if tree[0] == "*" else c + f)


def check(tables, tree, expected=None):
    nodes, depth, terms = shape(tree)
    assert nodes <= 127 and depth <= 32 and terms <= 256
    if expected is None:
        expected = sum(evaluate(tree, choice) for choice in product(*tables))
    result = solve(tables, tree)
    assert type(result) is int and result == expected, (tree, result, expected)


def square_n_times(x, n):
    for _ in range(n):
        x = ("*", x, x)
    return x


def examples():
    x, y, z = (("col", 0, k) for k in range(3))
    a, b = ("col", 1, 0), ("col", 1, 1)
    first = ((1, 10, 4, -1), (2, -3, 8, 0), (1, 10, 4, -1))
    second = ((5, 6, 0, 9), (-5, -6, 3, 1), (1, 0, 0, 1))
    tables = first, second, ((-3, 6, 2, 4),) * 11

    check((first,), ("*", x, y), 14)
    check((first,), ("*", ("*", x, x), y), 8)
    check(tables, ("*", ("*", x, a), y), 154)
    check(tables, ("*", y, b), 0)
    # Eliminating the first source cancels its term and leaves a different
    # source in the remaining product. Both omitted cardinalities still count.
    residual = ("-", ("*", 3, y), 17)
    check(tables, ("+", ("*", residual, ("*", a, a)), a), 33)
    check(tables, ("-", ("*", x, a), ("*", a, x)), 0)
    check(tables, -13, -13 * 3 * 3 * 11)
    check(tables, ("*", ("-", 2, 2), ("+", x, a)), 0)
    check((first, ()), x, 0)
    check(((),), 17, 0)
    check((second[:1], first), ("-", ("*", x, y), a), 86)
    check((first, second), ("-", 0, ("+", a, ("*", y, x))))
    check((first, second), square_n_times(("+", x, a), 3))
    check((first,), square_n_times(("-", ("*", x, y), 4), 3))

    # Shared local power, distinct other factors and independent terms.
    p = square_n_times(("+", x, 3), 2)
    check(tables, ("+", ("*", p, ("*", y, a)), ("*", p, ("*", z, b))))
    check(tables, ("*", ("+", x, a), ("-", ("*", b, x), ("+", y, z))))
    check(tables, ("*", ("+", ("*", 7, ("*", y, z)), 3), ("-", 1, a)))

    deep = x
    for _ in range(31):
        deep = ("*", deep, x)
    check((first,), deep, 2 + 2**32)


def expansion_limits():
    tables = tuple(
        ((i + 2, 3, -2, 5), (-i - 3, 6, 1, -4))
        for i in range(8)
    )
    # Choosing either side independently gives 256 distinct global terms.
    tree = 1
    for i in range(8):
        choice = ("-", ("col", i, 0), ("col", (i + 1) % 8, 1))
        tree = ("*", tree, choice)
    check(tables, tree)
    # Every local exponent ranges from zero to three, with more reusable
    # powers than the vector cache can hold at once.
    tree = 1
    for j in range(4):
        x = ("col", 0, j)
        for power in (x, ("*", x, x)):
            tree = ("*", tree, ("+", power, ("col", 1, j)))
    check(tables[:2], tree)
    # Different parenthesizations of a shared row product cancel exactly.
    a, b, c = (("col", i, 2) for i in range(3))
    check(tables, ("-", ("*", ("*", a, b), c), ("*", b, ("*", c, a))), 0)


def seeded(seed):
    rng = Random(seed)
    count = rng.randint(1, 4)
    tables = []
    for _ in range(count):
        rows = []
        for _ in range(rng.randint(1, 4)):
            if rows and rng.randrange(5) == 0:
                rows.append(rng.choice(rows))
            else:
                a, b = rng.randint(-7, 7), rng.randint(-7, 7)
                rows.append((a, b, a - b, rng.choice((0, 1, -1, 10**6, -(10**6)))))
        tables.append(tuple(rows))
    if seed % 31 == 0:
        tables[rng.randrange(count)] = ()

    def build(leaves):
        if leaves == 1:
            if rng.randrange(5) == 0:
                return rng.choice((0, 1, -1, 2, -3, 10**6))
            return ("col", rng.randrange(count), rng.randrange(4))
        split = rng.randrange(1, leaves)
        left = build(split)
        right = left if 2 * split == leaves and rng.randrange(3) == 0 else build(leaves - split)
        return rng.choice(("+", "-", "*", "*")), left, right

    check(tuple(tables), build(rng.randint(1, 15)))


def large():
    # One paired set contributes 2*3 - 2*4. There are 1024**8 choices.
    source = ((2, 3, 0, 0), (-2, 4, 0, 0)) * 512
    tables = (source,) * 8
    tree = 1
    for i in range(8):
        tree = ("*", tree, ("*", ("col", i, 0), ("col", i, 1)))
    check(tables, tree, (-1024)**8)
    check(tables, -7, -7 * 1024**8)
    check(tables, ("col", 0, 1), 3584 * 1024**7)
    check(tables, square_n_times(10**6, 6), 10**384 * 1024**8)
    extremes = ((-(10**6), 0, 0, 0), (10**6, 0, 0, 0))
    check((extremes,), square_n_times(("col", 0, 0), 6), 2 * 10**384)


if __name__ == "__main__":
    examples()
    expansion_limits()
    for seed in range(512):
        seeded(seed)
    large()
    print("Hand examples, 512 exhaustive comparisons and large identities passed.")
