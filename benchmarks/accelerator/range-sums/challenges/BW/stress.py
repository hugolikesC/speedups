"""Exact sums with zeros at different stages of an affine loop nest."""


def _power(value, exponent):
    product = value
    for _ in range(1, exponent):
        product = ("*", product, value)
    return product


def cases():
    x, y, z, w, v = (("var", i) for i in range(5))

    # Nine copies of x and twenty coefficient factors. The final zero
    # kills the whole product and leaves the arithmetic series 7 - x.
    n = 10**15
    giant = _power(x, 9)
    for _ in range(7):
        giant = ("*", giant, ("*", 1000000, 1000000))
    for _ in range(6):
        giant = ("*", giant, -1000000)
    tail = (
        "last factor zero",
        ((n,),),
        ("+", ("*", giant, 0), ("-", 7, x)),
        7 * n - n * (n - 1) // 2,
    )

    # Two different degree-eight trees agree at every point.
    expanded = ("-", ("*", x, x), ("*", y, y))
    factored = ("*", ("-", x, y), ("+", x, y))
    identity = (
        "fourth power identity",
        ((10**12 + 39,), (0, 8)),
        ("-", _power(expanded, 4), _power(factored, 4)),
        0,
    )

    # Pair y with 2*x-1-y. Both see the same values of z. Only the
    # constant survives, contributing 5 * 2*x * (3+8*x) for each x.
    n = 10**14 + 17
    odd = ("-", ("+", ("*", 2, y), 1), ("*", 2, x))
    middle = (
        "reflected middle index",
        ((n,), (0, 2), (3, 8, 0)),
        ("+", ("*", odd, ("*", 1000000, _power(z, 6))), 5),
        30 * (n * (n - 1) // 2) + 80 * (n * (n - 1) * (2 * n - 1) // 6),
    )

    # The fourth stop has a nonzero coefficient, but y can only be 0.
    n = 10**15
    blocked = (
        "hidden empty level",
        ((n,), (1, 0), (n, 8, 0), (0, 0, 8, 0), (n, 8, 8, 8, 8)),
        ("*", -1000000, _power(("+", z, v), 5)),
        0,
    )

    # Every visited tuple has z = 0. For each x,y the innermost loop
    # runs a total of (x+1)*y + x*(x+1)/2 times over all w.
    n = 10**15 - 3
    m = n + 3
    visits = (n * (n + 1) // 2) * (m * (m - 1) // 2)
    visits += m * ((n - 1) * n * (n + 1) // 6)
    singleton = (
        "singleton zero factor",
        ((n,), (m, 0), (1, 0, 0), (1, 1, 0, 0), (0, 0, 1, 8, 1)),
        ("-", ("*", ("*", 1000000, _power(v, 4)), z), 1),
        -visits,
    )

    # The differences add to x^8 and the x copies of x^7 remove it.
    n = 10**13 + 7
    change = ("-", _power(("+", y, 1), 8), _power(y, 8))
    telescoping = (
        "eighth power boundary",
        ((n,), (0, 1)),
        ("-", ("-", change, _power(x, 7)), 1),
        -(n * (n - 1) // 2),
    )

    # Swapping x and y preserves both inner ranges and negates the term.
    n = 10**12 + 1
    swap = (
        "outer index exchange",
        ((n,), (n, 0), (0, 1, 1), (1, 0, 0, 1)),
        ("*", ("*", 1000000, ("-", x, y)), _power(("+", z, w), 5)),
        0,
    )

    # Each choice of five distinct positions has one descending ordering.
    n = 10**15 - 73
    decreasing = (
        "descending five",
        ((n,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1)),
        -1000000,
        -1000000 * (n * (n - 1) * (n - 2) * (n - 3) * (n - 4) // 120),
    )

    return tail, identity, middle, blocked, singleton, telescoping, swap, decreasing
