"""Four rising bands with integer, nearly parallel and fractional edges.

The totals follow from column sums, symmetry and arithmetic progressions.
All endpoints in the inequalities are inclusive.
"""


def _triangle(n):
    return n*(n+1)//2


def _four_rows():
    # Each x from 2 to 18 has y = 3x+2 through 3x+5. The two weaker
    # parallel bounds do not change the rows. Summing x*y in a column
    # gives 12x²+14x. Remove x=1 from both ordinary power sums.
    sx = _triangle(18)-1
    sxx = 18*19*37//6-1
    return (
        "Four rows per column", 23, 61,
        ((6, -2, -3), (-3, 1, 5), (1, 0, 18),
         (3, -1, -2), (-1, 0, -2), (-9, 3, 17)),
        (0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
        12*sxx + 14*sx,
    )


def _clipped(n, m):
    # n*(y-x)+x <= n*(m+1)-1 means y-x <= m, since 0 <= x < n.
    # The other inequality says the same with x and y exchanged.
    # On each of the two diagonals at distance j, the n-j values of
    # x+y+1 average n. The cost (x+y+1)*(y-x)² vanishes at j=0.
    squares = m*(m+1)*(2*m+1)//6
    cubes = _triangle(m)**2
    limit = n*(m+1)-1
    return (
        "Diagonal band cut at both ends", n, n,
        ((1-n, n, limit), (n, 1-n, limit)),
        (0, 0, 0, 1, -2, 1, 1, -1, -1, 1),
        2*n*(n*squares-cubes),
    )


def _reflected(q, a):
    # q is a power of two and 0 < a < q is odd. Each column starts at
    # ceil(a*x/q) and contains exactly k=q-a consecutive rows. The last
    # row never exceeds a+k-1. For x>0 the product a*x is not divisible
    # by q, so the first rows at x and q-x sum to a+1. Pairing their
    # offsets j and k-1-j sends (x,y) to (q-x,q-y).
    #
    # Both terms of (y-x) + scale*(y-x)^3 cancel under this reflection.
    # Only column zero remains, with y from zero through k-1.
    k = q-a
    scale = 333_333
    linear = _triangle(k-1)
    return (
        "Only the first column survives", q, q,
        ((a, -q, 0), (-a, q, k*q-1)),
        (0, -1, 1, 0, 0, 0, -scale, 3*scale, -3*scale, scale),
        linear + scale*linear**2,
    )


def _thin(q, groups):
    # Set j=2x-y. The two edges are exactly -1 <= x-q*j <= 1.
    # For q>=3 the interior groups j=1..groups-1 each get three x
    # positions, with y=2x-j in the grid. Group zero gets x=0,1.
    # The last group gets only x=width-1. Each point costs (j+1)^3.
    width = q*groups
    slope = 2*q-1
    return (
        "Three points per interior group", width, 2*width,
        ((slope, -q, 1), (-slope, q, 1)),
        (1, 6, -3, 12, -12, 3, 8, -12, 6, -1),
        3*_triangle(groups)**2 - 1 + (groups+1)**3,
    )


def cases():
    return (_four_rows(),
            _clipped(10**15, 10**12 + 39),
            _reflected(1 << 49, (1 << 48) + 1),
            _thin(10**9 + 7, 400_000))
