"""Cancellation and near misses at the nested sum degree limit."""

from math import comb, factorial


def _power(base, exponent):
    product = base
    for _ in range(1, exponent):
        product = ("*", product, base)
    return product


def cases():
    a, b, c, d, e = (("var", i) for i in range(5))

    # (a+1)^3 and its expansion agree before multiplication by (a-1)^6.
    cube = _power(("+", a, 1), 3)
    expanded = (
        "+",
        ("+", _power(a, 3), ("*", 3, _power(a, 2))),
        ("+", ("*", 3, a), 1),
    )
    ninth = ("*", ("-", cube, expanded), _power(("-", a, 1), 6))

    # Two ways to compute the difference of two squares.
    conjugates = ("*", ("-", a, b), ("+", a, b))
    squares = ("-", ("*", a, a), ("*", b, b))
    eighth = ("*", ("-", conjugates, squares), _power(("+", a, ("*", 2, b)), 6))

    # Each mixed product in the cyclic sum occurs once with each sign.
    cycle = (
        "+",
        ("+", ("*", a, ("-", b, c)), ("*", b, ("-", c, a))),
        ("*", c, ("-", a, b)),
    )
    seventh = ("*", cycle, _power(("+", ("+", a, b), c), 5))

    # Reorder the factors when distributing (a+b)(c-d).
    rectangle = ("*", ("+", a, b), ("-", c, d))
    columns = (
        "-",
        ("+", ("*", c, b), ("*", a, c)),
        ("+", ("*", d, a), ("*", b, d)),
    )
    sixth = ("*", ("-", rectangle, columns), _power(("+", d, -1000000), 4))

    # The three pairings cancel. Each strictly decreasing choice of
    # five positions therefore contributes the same negative constant.
    pairings = (
        "+",
        ("+", ("*", ("-", a, b), ("-", c, d)), ("*", ("-", a, c), ("-", d, b))),
        ("*", ("-", a, d), ("-", b, c)),
    )
    residual = ("+", ("*", pairings, _power(("-", e, 1000000), 3)), -1000000)
    length = 10**15 - 17

    # Only a=8 survives. There are width+64 inner positions there.
    falling = a
    for j in range(1, 8):
        falling = ("*", falling, ("-", a, j))
    width = 10**13 + 43

    return (
        ("cube identity", ((10**15,),), ninth, 0),
        ("conjugates", ((10**12 + 31,), (0, 8)), eighth, 0),
        ("cyclic products", ((10**14 + 9,), (1, 2), (0, 1, 1)), seventh, 0),
        (
            "reordered rectangle",
            ((2,), (1, 1), (10**13 + 7, 0, 1), (0, 1, 2, 8)),
            sixth,
            0,
        ),
        (
            "negative remainder",
            ((length,), (0, 1), (0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 0, 1)),
            residual,
            -1000000 * comb(length, 5),
        ),
        ("eight initial roots", ((9,), (width, 8)), falling, factorial(8) * (width + 64)),
        (
            "odd mirror",
            ((10**12 + 1,), (0, 2), (0, 2, 0)),
            _power(("-", b, c), 7),
            0,
        ),
        (
            "forced empty third",
            ((10**15,), (1, 0), (0, 0, 8), (10**15, 1, 0, 0), (0, 8, 0, 0, 1)),
            _power(("+", e, 1000000), 5),
            0,
        ),
    )
