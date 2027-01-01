"""Integer control points for quadratic cuts just off perfect squares."""


def _tri(m):
    """Sum of integers from 1 through m."""
    return m * (m + 1) // 2


def _squares(m):
    """Sum of squares from 1 through m."""
    return m * (m + 1) * (2 * m + 1) // 6


def cases():
    """Derive each active set by exact signs at integer arguments."""
    limit = 10**15
    p = limit**2

    # Discriminant m^2 - 4. At both endpoints the polynomial is +1.
    # All interior x have x*(m-x) >= m-1, so only those use the cube.
    m = limit - 1
    expr = ("if", "x", "<=", 1, -m, 1,
            ("*", "x", ("*", "x", "x")), ("+", "y", 17))
    ends = 16 + (7 * m - 3) // 11 + 17
    interior = ("two-excluded-ends", limit, 7, -3, 11, expr,
                _tri(m - 1)**2 + ends)

    # (y+high)*(y+low)-1 has discriminant (high-low)^2 + 4. The strict cut
    # includes both -high and -low. Each y=-j covers x=3j-3,3j-2,3j-1
    # with sum 9j-6. One final row at -high-1 pays the outside price.
    high, low = limit // 3 - 1, 10**12 + 1
    n = 3 * high + 1
    expr = ("if", "y", "<", 1, high + low, high * low - 1, ("*", "x", "y"), 5)
    amount = (6 * (_tri(high) - _tri(low - 1))
              - 9 * (_squares(high) - _squares(low - 1)) + 5 * (3 * low - 2))
    triples = ("descending-triples", n, -1, -1, 3, expr, amount)

    # Discriminant (2p)^2 + 1. At y=-1 and y=1 the signs differ.
    # Only y=-1,0 fail the positive test. Since y=x//s-10, replace
    # the squares over [9s,11s) by x plus one on the first s rows.
    s = 2 * 10**13
    n = 33 * s + 1
    expr = ("if", "y", ">", p, 1, -p, ("*", "x", "x"), ("-", "x", "y"))
    amount = (_squares(n - 1) - _squares(11 * s - 1) + _squares(9 * s - 1)
              + _tri(11 * s - 1) - _tri(9 * s - 1) + s)
    units = ("opposite-unit-signs", n, 5, -limit, 5 * s, expr, amount)

    # For q=(x-c)*(x+3) the two discriminants of q+1 and q-1
    # straddle (c+3)^2 by four. Both strict tests hold only where
    # q=0. This isolates the penultimate row between two close roots.
    c = 10**12 + 99
    inner = ("if", "x", "<", 1, 3 - c, -3 * c - 1,
             ("*", "x", ("*", "y", "y")), "x")
    expr = ("if", "x", ">", 1, 3 - c, 1 - 3 * c, inner, -7)
    magnitude = ((limit - 1) * (c - 1) + 22) // 23
    single = ("pinched-singleton", c + 2, 1 - limit, limit - 1, 23, expr,
              -7 * c + c * magnitude**2 + c + 1)

    # Discriminant 4h = (2*limit-1)^2 - 1. The two roots of
    # h*y^2-1 straddle zero without touching it. The inner h*y^2
    # vanishes for all five x in [85,89]. The other y cancel in pairs.
    h = limit * (limit - 1)
    tied = ("if", "y", "==", h, 0, 0, ("*", "x", "x"), "y")
    expr = ("if", "y", "!=", h, 0, -1, tied, 9999)
    zero = ("near-double-root", 175, 1, -85, 5, expr, _squares(89) - _squares(84))

    # Discriminant p^2 - 4. Writing z=-y=limit*(x+1), the test is
    # z*(p-z) >= 1. Only the final z=p fails, by exactly one.
    expr = ("if", "y", ">=", -1, -p, -1,
            ("*", "y", ("*", "y", "y")), ("-", "x", "y"))
    tail = ("largest-negative-line", limit, -limit, -limit, 1, expr,
            -limit**3 * _tri(limit - 1)**2 + limit - 1 + p)

    return interior, triples, units, single, zero, tail
