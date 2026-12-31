"""Constant zero predicates in exact totals over integer indices."""

from math import prod


def _zero(op, yes, no):
    return ("if", op, 0, 0, 0, yes, no)


def _choose(op, intended, alternative):
    if op in ("==", "<=", ">="):
        return _zero(op, intended, alternative)
    return _zero(op, alternative, intended)


def cases():
    n = 10**15
    x = "x"
    ops = ("<", "<=", "==", "!=", ">=", ">")
    square = ("*", x, x)

    empty = _zero("==", ("if", "<=", 1, -2 * n, n * n, -1, 1_000_000), -23)
    debit = _zero("!=", 1000, ("if", "<", 0, 0, -10**30, ("-", -1_000_000, 1), 0))

    # Independent bits distinguish every truth assignment.
    mask = 0
    for bit, op in enumerate(ops):
        mask = ("+", mask, _zero(op, 1 << bit, 0))

    # A 23-test path to x. The last three discarded arms add 16 nodes each.
    fourth = ("*", square, square)
    eighth = ("*", fourth, fourth)
    chain = x
    for i in range(23):
        decoy = -i - 1 if i < 20 else ("-", -i - 1, eighth)
        chain = _choose(ops[i % len(ops)], chain, decoy)

    # Zero everywhere minus zero in just one position.
    r = n - 2
    isolated = ("if", "==", 1, -2 * r, r * r, 1, 0)
    hole = ("*", ("-", _zero("==", 1, 0), isolated), ("+", ("*", 2, x), 1))

    # The open interval between consecutive integer roots contains no index.
    j = n - 4
    pair = (1, -2 * j - 1, j * (j + 1))
    endpoints = ("if", "<=", *pair, _zero(">", 0, square), _zero("<", 7, -7))
    twins = ("if", "<", *pair, -1_000_000, endpoints)

    # At k the first quadratic gives -1 and the second gives +1.
    k = n - 5
    band = (1, -2 * k, k * k - 1)
    sides = ("if", "==", *band, _zero("!=", 80, -5), 0)
    center = ("if", "<", *band, _zero("<=", 11, 80), sides)
    positive = ("if", "<=", 1, -2 * k, k * k + 1, 1000, 0)
    three = ("+", center, positive)

    # Eight independently selected offsets form a falling factorial.
    product = 1
    for i in range(8):
        offset = _choose(ops[i % len(ops)], i, -i - 1)
        product = ("*", product, ("-", x, offset))
    m = n - 5

    return (
        ("empty", 0, empty, 0),
        ("debit", 1, debit, -1_000_001),
        ("mask", n, mask, 22 * n),
        ("chain", n - 3, chain, (n - 3) * (n - 4) // 2),
        ("hole", n, hole, n * n - (2 * r + 1)),
        ("twins", n - 1, twins, j * j + (j + 1)**2 - 7 * (n - 3)),
        ("three", n - 2, three, 1),
        ("product", m, ("-", 0, product), -(prod(m - i for i in range(9)) // 9)),
    )
