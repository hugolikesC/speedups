"""Small exact sums where replacing a table by its distinct rows is wrong."""


def _product(factors):
    if len(factors) == 1:
        return factors[0]
    mid = len(factors) // 2
    return "*", _product(factors[:mid]), _product(factors[mid:])


def cases():
    # Different rows give opposite products. One occurs twice.
    base = ((2, 3, 0, -1), (-1, 6, 0, 7), (2, 3, 0, -1))
    yield "selective", (base,), ("*", ("col", 0, 0), ("col", 0, 1))

    # Replicate that bag five times, add seven unused choices and rewrite xy.
    blank = (0, 0, 0, 0)
    x, y = ("col", 1, 0), ("col", 1, 1)
    rotated = base[1:] + base[:1]
    yield "replicated", ((blank,) * 7, rotated * 5), ("-", ("*", ("+", x, 1), y), y)

    # A literal must account for all 4096 physical combinations.
    tables = tuple((blank,) * size for size in (8, 4, 4, 2, 2, 2, 2, 2))
    yield "constant", tables, -1_000_000

    # One tuple appears in two independent positions, each with its own draw.
    bag = ((0, 0, 0, 1),) * 3 + ((0, 0, 0, -2),)
    diff = ("-", ("col", 0, 3), ("col", 1, 3))
    yield "aliases", (bag, bag), ("*", diff, diff)

    # Two distinct records coincide after projection onto columns 1 and 2.
    projected = ((0, 7, 2, -3), (1, 7, 2, 9), (1, 7, 2, 9), (1, 2, 4, 9))
    x, y = ("col", 0, 1), ("col", 0, 2)
    yield "projection", (projected,), ("*", ("-", x, y), ("+", y, 1))

    # A zero factor still provides a choice in the additive branch.
    a = (blank,) * 3 + ((4, 0, 0, 0),)
    b = ((0, 5, 0, 0),) * 2 + ((0, -1, 0, 0),)
    x, y = ("col", 0, 0), ("col", 1, 1)
    yield "zerorows", (a, b), ("+", ("*", x, y), ("-", y, x))

    # Repeated monomials and repeated rows both have multiplicities.
    a = tuple((0, 0, v, 0) for v in (1, 1, -1))
    b = tuple((0, 0, v, 0) for v in (1, 1, 1, -1, -1))
    diff = ("-", ("col", 0, 2), ("col", 1, 2))
    yield "binomial", (a, b), _product((diff,) * 8)

    # A maximal tree computes x**63 times y. Cancellation leaves a unit offset.
    m = 1_000_000
    row = (-m, 5, 6, m)
    extreme = (row, (-m, 5, 6, -m), row, (1, 3, 0, 1))
    factors = (("col", 0, 3),) * 63 + (("col", 0, 0),)
    yield "extreme", (extreme,), _product(factors)
