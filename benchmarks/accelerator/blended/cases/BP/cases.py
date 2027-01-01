"""Coincident strict and inclusive tests in ordinary and rounded coordinates."""


def _sum(stop):
    """Sum the indices below stop."""
    return stop * (stop - 1) // 2


def _squares(stop):
    return stop * (stop - 1) * (2 * stop - 1) // 6


def cases():
    limit = 10**15
    xx = ("*", "x", "x")
    yy = ("*", "y", "y")

    # The rounded line increases strictly. Both tests reach equality at
    # t, so subtracting their indicators retains exactly one cube.
    t = limit - 3
    k = (3*t - 1) // 2
    entered = ("if", "x", ">=", 0, 1, -t, 1, 0)
    passed = ("if", "y", ">", 0, 1, -k, 1, 0)
    isolate = ("*", ("-", entered, passed), ("*", "x", xx))
    single = ("single-cube", limit, 3, -1, 2, isolate, t**3)

    # The declining line is zero at t-10 through t. Earlier positions
    # contribute five and later ones contribute minus three.
    t = 10**13 - 4
    n = 3*t + 2
    after = ("if", "x", ">", 0, 1, -t, -3, xx)
    plateau = ("if", "y", "<=", 0, 1, 0, after, 5)
    eleven = ("eleven-squares", n, -1, t, 11, plateau,
              5*(t-10) + _squares(t+1) - _squares(t-10) - 3*(n-t-1))

    # Reflect the open x interval in y=limit-x and include both endpoints
    # in the reflection. The interior cancels, leaving two signed products.
    p, q = limit - 1_000_003, limit - 3
    r, s = limit - q, limit - p
    interior = ("if", "x", "<", 1, -p-q, p*q, 1, 0)
    closed = ("if", "y", ">=", -1, r+s, -r*s, 1, 0)
    weight = ("*", ("*", "x", "y"), ("-", "x", "y"))
    ends = ("*", ("-", closed, interior), weight)
    mirrored = ("reflected-roots", limit-1, -1, limit, 1, ends,
                p*s*(p-s) + q*r*(q-r))

    # The last sample is the first to reach the maximum threshold.
    # Both factors change together, from 2 times 3 to x times y squared.
    last, top = limit - 1, limit**2
    scale = ("if", "x", ">=", 0, 1, -last, ("*", "x", "y"), 2)
    price = ("if", "y", "<", 0, 1, -top, 3, "y")
    cap = ("last-at-cap", limit, limit, limit, 1, ("*", scale, price),
           6*last + last*top**2)

    # At x=7m both terms change. In each later block j there are three
    # copies of 2j and four of 2j+1. Their squares sum to 28j²+16j+4.
    m = 10**13 + 9
    t = 7*m
    first = ("if", "x", "<", 0, 1, -t, xx, -7)
    second = ("if", "y", ">=", 0, 1, -2*m, yy, 13)
    tail = 28*(_squares(2*m)-_squares(m)) + 16*(_sum(2*m)-_sum(m)) + 4*m
    blocks = ("shared-block-edge", 2*t, 2, 1, 7, ("+", first, second),
              _squares(t) + 6*t + tail)

    # Two double roots meet at x=12. Replacing x with -3 for x=12..15
    # removes 54 and subtracts another 12. Only x=12 receives the bonus.
    bonus = ("if", "x", "<=", 1, -24, 144, 100, 0)
    usual = ("if", "y", ">", 1, -2, 1, "x", -3)
    short = ("double-root-entry", 39, -2, 37, 7, ("+", bonus, usual),
             _sum(39) - 54 - 12 + 100)
    return single, eleven, mirrored, cap, blocks, short
