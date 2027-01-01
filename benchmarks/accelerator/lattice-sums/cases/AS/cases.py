"""Equal rational slopes, with opposite-signed offsets one unit apart.

Adding one to a real line adds one to every floor, even where the line
is negative or hits an integer exactly. Each pair exercises this boundary
with the charge evaluated on the first line only.
"""


def _cubes(count, start, step):
    """Sum (start + step*j)**3 for j from zero through count-1."""
    s1 = count * (count - 1) // 2
    s2 = s1 * (2*count - 1) // 3
    return (count * start**3 + 3 * start**2 * step * s1
            + 3 * start * step**2 * s2 + step**3 * s1**2)


def _rows(limit, groups):
    # limit is even and congruent to 1 modulo 3.
    half = limit // 2
    other = (17, -3, 2, 0, 0, 0, 0, 0, 0, 0)

    # z = y+1. On the first half y=-1, then y=0 including x=half.
    # In the sum of (x+y)^3 replace (half-1)^3 by (-1)^3.
    shifted = (
        "Signed half-bin crossing", limit,
        (1, -half, limit), "<", (1, half, limit),
        (0, 0, 0, 0, 0, 0, 1, 3, 3, 1), other,
        (limit*(limit-1)//2)**2 - (half-1)**3 - 1,
    )

    # Distinct scales encode (1-x)/2 and (-1-x)/2, so z=y-1.
    # Here y=-(x//2) and the cube of x+2*y is the odd-position flag.
    n = limit - 1
    r = half - 1
    parity = (
        "Descending parity cancellation", n,
        (-half, half, limit), "==", (-r, -r, 2*r),
        other, (0, 0, 0, 0, 0, 0, -75000, -450000, -900000, -600000),
        -75000 * (n//2),
    )

    # z=y-1. With limit=3*q+1 and x=3*j+i, i=0,1,2, we have
    # y = -limit*j - q*i since floor((2-i)/3)=0. The first two
    # residue classes include an extra term at j=groups.
    n = 3*groups + 2
    q = limit // 3
    magnitudes = (_cubes(groups+1, 0, limit)
                  + _cubes(groups+1, q, limit)
                  + _cubes(groups, 2*q, limit))
    steep = (
        "Steep negative thirds", n,
        (-limit, 2, 3), "<=", (-limit, -1, 3),
        other, (0, 1, 0, 0, 0, 0, 0, 0, 0, 10**6),
        n*(n-1)//2 - 10**6 * magnitudes,
    )

    # The second line is (5*x+5)/8 so z=y+1. The square of
    # 5*x-3-8*y visits the squares of 0 through 7 once in each
    # eight positions. The final position has remainder five.
    remainder = (
        "Unequal scales and a final remainder", 97,
        (5, -3, 8), "!=", (15, 15, 24),
        (9, -30, 48, 25, -80, 64, 0, 0, 0, 0), other,
        12 * (7*8*15//6) + 5**2,
    )
    return shifted, parity, steep, remainder


def cases():
    return _rows(10**15, 10**14 + 7)
