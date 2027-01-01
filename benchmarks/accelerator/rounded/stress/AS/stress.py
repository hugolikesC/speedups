"""Rounded totals when the slope and denominator share a factor but the offset does not."""


def cases():
    # At x=0,3,6 the negative offset lowers an otherwise integral level.
    # The levels are -1,0,1,1,2,3,3. Sum y^3 + 3*y^2 - 2*x*y.
    small = (7, 12, -1, 18, (0, 0, 0, 0, -2, 3, 0, 0, 0, 1))
    shortfall = 63 + 3*25 - 2*46

    # The downward slope gives 3*y + 5*x equal to 3,5,4 in each
    # successive triple. Charge the cube of that residual.
    falling = (9, -20, 23, 12, (0, 0, 0, 0, 0, 0, 125, 225, 135, 27))
    descent = 3 * (3**3 + 5**3 + 4**3)

    # Consecutive indices 2j and 2j+1 yield 3j-1 and 3j+1.
    # Their joint charge for 11*y^3 - 7*x^2*y is
    # 426*j^3 - 84*j^2 + 149*j - 7.
    g = 10**14
    pairs = 5*g
    paired = (2*pairs, 3*g, -1, 2*g, (0, 0, 0, 0, 0, 0, 0, -7, 0, 11))
    tri = pairs * (pairs - 1) // 2
    squares = tri * (2*pairs - 1) // 3
    drift = 426*tri*tri - 84*squares + 149*tri - 7*pairs

    # The residual x+y is zero through k and one from k+1 through 2k.
    # The one-unit shortfall postpones the jump. The expanded charge
    # x*(x+y)^2 leaves just the sum of the final k indices.
    d = 10**15
    k = d // 20
    delayed = (2*k + 1, 10-d, d//2-1, d, (0, 0, 0, 0, 0, 0, 1, 2, 1, 0))
    late = k * (3*k + 1) // 2

    return (
        ("shortfall", small, shortfall),
        ("descent", falling, descent),
        ("drift", paired, drift),
        ("delayed", delayed, late),
    )
