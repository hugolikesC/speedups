"""Separate the mixed cubic coefficients, then combine them across ties."""


def _terms(p, q):
    return (0, 0, 0, 0, 0, 0, 0, p, q, 0)


def _prefix(last, gap):
    # Sum gap*x*(x-gap) from zero through last, inclusive.
    return gap * last * (last + 1) * (2 * last + 1 - 3 * gap) // 6


def cases():
    # y runs through 1, 1, 0, -1, -2, -2, -3, -4.
    descending = (8, -3, 7, 4, _terms(1, 0))
    first = 1 - 9 - 32 - 50 - 108 - 196

    # y runs through -4, -2, -1, 1, 3, 4. The square removes its sign.
    ascending = (6, 5, -11, 3, _terms(0, -7))
    second = -7 * (4 + 2 + 3 + 36 + 80)

    # The gap x-y is one through the midpoint tie, then two.
    # The difference of the two cubics is gap*x*(x-gap).
    n = 10**15 - 2
    mid = n // 2
    crossing = (n, n - 1, -mid, n, _terms(1000000, -1000000))
    third = 1000000 * (_prefix(mid, 1) + _prefix(n - 1, 2) - _prefix(mid, 2))

    # At x = 3j-3, 3j-2 and 3j-1, y = -j for all three.
    # Their combined charge is -198j³ + 222j² - 70j.
    length = 10**15
    triples = (length, -1, -1, 3, _terms(5, -7))
    m = length // 3
    linear = m * (m + 1) // 2
    squares = m * (m + 1) * (2 * m + 1) // 6
    x, y = 3 * m, -m - 1  # One unpaired final index.
    fourth = -198 * linear**2 + 222 * squares - 70 * linear + x * y * (5 * x - 7 * y)

    return (
        ("descending", descending, first),
        ("ascending", ascending, second),
        ("crossing", crossing, third),
        ("triples", triples, fourth),
    )
