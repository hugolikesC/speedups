"""Pair positive slopes immediately below and above whole price increments."""


def cases():
    limit = 10**15
    edge = 1 << 20
    dense = (10**6, -10**6) * 5
    units = (0, 0, -999983, 0, 0, 0, 0, 0, 0, 0)
    linear = (47, 2, -15, 11, -31, 29, -41, 0, 0, 0)
    # The net costs are 333333*(y-x)**3 and 37037*(y-3*x)**3.
    one = (0, 0, 0, 0, 0, 0, -333333, 999999, -999999, 333333)
    three = (0, 0, 0, 0, 0, 0, -999999, 999999, -333333, 37037)

    # Each row gives n, d, whole slope, distance from the multiple,
    # signed offset for the upper slope, and polynomial coefficients.
    r = 65537
    m, carry = divmod(1 << 64, r)
    d = (limit-r)//3
    rows = (
        (1, limit-1, 1, 1, -limit, dense),
        (8, 100000007, 585, 1, 100000007, dense),
        (9, 100000007, 9999999, 1, -limit, dense),
        (edge, edge-1, 1, 1, 1 << 39, units),
        (edge+1, edge-1, 1, 1, 1 << 39, units),
        (edge, edge//2-1, 2, 1, -edge//2, linear),
        # At x = limit-2 both rounded values equal x.
        (limit-1, limit-1, 1, 1, 2-limit, one),
        (limit, limit-1, 1, 1, 2-limit, one),
        (limit, (limit-1)//3, 3, 1, 0, three),
        (limit, d, 3, r, -(r*(limit-1) % d), three),
        (limit, 999999, 10**9, 1, limit, dense),
        # The two normalized final numerators straddle the 64-bit carry.
        (m+1, limit-r, 1, r, carry, dense),
    )
    return tuple((n, k*divisor + sign*gap, sign*b, divisor, c)
                 for n, divisor, k, gap, b, c in rows for sign in (-1, 1))
