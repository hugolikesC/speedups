"""Six exact sums where intersecting guards leave disconnected ranges."""


def _tri(n):
    """Sum the integers from 0 through n-1. Squaring gives the sum of cubes."""
    return n * (n - 1) // 2


def cases():
    """Return controls with answers derived from the surviving ranges."""
    rows = []
    x, y = "x", "y"
    limit = 10**15

    # Remove a closed middle interval from a closed outer one. Its first
    # boundary is just one past the outer start, leaving six known points.
    n = limit
    lo, hi = n - 1_000_013, n - 1
    u, v = lo + 1, n - 6
    price = ("*", x, ("*", y, y))
    tails = ("if", x, ">", 1, -u-v, u*v, price, 0)
    expr = ("if", x, "<=", 1, -lo-hi, lo*hi, tails, 0)
    answer = sum(i * ((2*i+1)//3)**2 for i in (lo, n-5, n-4, n-3, n-2, n-1))
    rows.append(("adjacent-large-roots", n, 2, 1, 3, expr, answer))

    # y = -floor(x/13). The first gate keeps five members of block lo.
    # The other tail has complete blocks h through m-1 and five of block m.
    m, lo, h = 57_000_000_000_012, 2_200_000_001, 45_900_000_000_001
    n = 13*m + 5
    cube = ("*", y, ("*", y, y))
    cost = ("-", cube, ("*", 2, y))
    tails = ("if", y, ">=", 1, lo+h, lo*h, cost, 0)
    expr = ("if", x, ">", 0, 1, -(13*lo+7), tails, 0)
    full = _tri(h)**2 - _tri(m)**2 + 2*(_tri(m)-_tri(h))
    answer = 5*(2*lo-lo**3) + 13*full + 5*(2*m-m**3)
    rows.append(("partial-reversed-blocks", n, -1, 12, 13, expr, answer))

    # Two independent exclusions in a product. At x=3k the surrounding
    # three y values are 5k-3, 5k-1, 5k+1. Neither y root is attained.
    # The product is x cubed outside the two closed holes [lo,hi] and [s,t].
    n = 400_000_000_000_019
    lo, hi = 50_000_000_000_000, 110_000_000_000_000
    s, t = 120_000_000_000_000, 330_000_000_000_000
    p, q = 5*(s//3)-2, 5*(t//3)
    first = ("if", x, "<", -1, lo+hi, -lo*hi, x, 0)
    second = ("if", y, ">", 1, -p-q, p*q, ("*", x, x), 0)
    expr = ("*", first, second)
    answer = _tri(lo)**2 + _tri(s)**2 - _tri(hi+1)**2 + _tri(n)**2 - _tri(t+1)**2
    rows.append(("two-holes-skipped-levels", n, 5, -2, 3, expr, answer))

    # The outer y test keeps [0,p] and [q,n) since y = ceil(x/4).
    # Their two inside endpoints replace x by -x*u and x*v respectively.
    h = 135_000_000_000_019
    n, u, v = 4*h+1, h//5, 4*h//5
    p, q = 4*u, 4*v-3
    xy = ("*", x, y)
    edge = ("if", y, "==", 1, -2*u, u*u, ("-", 0, xy), xy)
    main = ("if", x, "!=", 1, -p-q, p*q, x, edge)
    expr = ("if", y, ">=", 1, -u-v, u*v, main, 0)
    answer = _tri(p+1) + _tri(n) - _tri(q) - p*(u+1) + q*(v-1)
    rows.append(("opposite-edge-adjustments", n, 1, 3, 4, expr, answer))

    # y = -n*(x+1). The late threshold sits one above an occupied level.
    # The exact tie at -10**30 removes the final item. For j=x+1 the
    # signed cubic contributions remain on [8,14) and [n-3,n).
    n = limit
    early = ("if", x, "<=", 0, 1, -12, ("-", 0, cube), 0)
    late = ("if", y, "==", 0, 1, n*n, 0, cube)
    split = ("if", y, "<", 0, 1, n*(n-3)-1, late, early)
    expr = ("if", x, ">=", 0, 1, -7, split, 0)
    answer = n**3 * (_tri(14)**2 - _tri(8)**2 - _tri(n)**2 + _tri(n-3)**2)
    rows.append(("steep-terminal-tie", n, -n, -n, 1, expr, answer))

    # The outer false arm keeps x <= 9 or x >= 90. The y band [-1,51]
    # trims those tails to [7,9] and [90,94]. List the eight pairs by hand.
    price = ("*", ("+", x, 2), ("*", ("-", y, 1), ("+", y, 3)))
    band = ("if", y, "<=", 1, -50, -51, price, 0)
    expr = ("if", x, "<", 1, -99, 810, 0, band)
    pairs = ((7, -1), (8, 0), (9, 0), (90, 49), (91, 49), (92, 50),
             (93, 51), (94, 51))
    answer = sum((i+2)*(j-1)*(j+3) for i, j in pairs)
    rows.append(("trimmed-false-arm", 101, 3, -24, 5, expr, answer))

    return tuple(rows)
