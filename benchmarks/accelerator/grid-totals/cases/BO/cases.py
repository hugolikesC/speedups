"""Integer diamonds, using the coordinates u=x+y and v=x-y.

A diamond of Manhattan radius r becomes two intervals of radius r in
u and v. A pair of integers in those intervals gives a lattice point
only when both have the same parity.
"""


def _translated(r):
    # Centre (r,r+1), radius r. The left, right and top vertices lie
    # on grid edges. Scale opposing pairs differently without moving them.
    s = 10**15 // 2
    t = s - 1
    rules = ((s, s, (3*r+1)*s), (-s, -s, -(r+1)*s),
             (t, -t, (r-1)*t), (-t, t, (r+1)*t))
    # Every ring j has 4j points. At horizontal offset +/-j the column
    # has 2(r-j)+1 points. Thus the squared offsets on either axis sum
    # to S = 2 sum j²(2r-2j+1), with j running from 1 through r.
    m = r * (r+1)
    count = 1 + 2*m
    squared = m * (m+1) // 3
    # For centre (a,b) all odd centred powers vanish by reflection.
    # Summing xy(x-y) gives (a-b)(a*b*count-S), where a-b = -1.
    c = (0, 0, 0, 0, 0, 0, 0, 1, -1, 0)
    return ("Translated diamond with signed costs", 2*r+1, 2*r+2,
            rules, c, squared - m*count)


def _half(r):
    # Centre (r-1/2,r-1/2), radius r. Each quadrant has offsets of
    # magnitudes i+1/2 and j+1/2 for i,j >= 0 with i+j <= r-1.
    rules = ((1, 1, 3*r-1), (-1, -1, 1-r), (1, -1, r), (-1, 1, r))
    # The sum of squared horizontal offsets over all four quadrants is
    # S = sum (2i+1)²(r-i) for 0 <= i < r. The cross term cancels,
    # so (x-y)² sums to 2S. Opposite points average x+y+1 to 2r.
    m = r * (r+1)
    squared = m * (2*m-1) // 6
    c = (0, 0, 0, 1, -2, 1, 1, -1, -1, 1)
    return ("Half steps on both axes", 2*r, 2*r, rules, c, 4*r*squared)


def _clipped(k):
    # Centre (k+1/2,k), radius k+1/2. The grid stops at x=k+1,
    # retaining both central columns but only one sloping flank.
    rules = ((1, -1, k+1), (-1, -1, -k), (1, 1, 3*k+1), (-1, 1, k))
    # Sum x(x+1)y. Every column has mean y=k and the first k+1
    # columns have 2x+1 entries. The sum of x(x+1)(2x+1) up to k
    # is k(k+1)²(k+2)/2 by taking successive differences.
    flank = k * (k+1)**2 * (k+2) // 2
    extra = (k+1) * (k+2) * (2*k+1)
    c = (0, 0, 0, 0, 1, 0, 0, 1, 0, 0)
    return ("Two full columns at the cut", k+2, 2*k+1,
            rules, c, k*(flank+extra))


def _gap(scale):
    # Centre (20.5,16.5), radius 1-1/scale. Each of the four nearest
    # integer points misses a different edge by one scaled unit.
    # The only possible integer u,v are 37 and 4, of opposite parity.
    s = scale
    rules = ((s, s, 38*s-1), (-s, -s, -36*s-1),
             (s, -s, 5*s-1), (-s, s, -3*s-1))
    c = (1, 1, 1, 0, 1, 0, 0, 0, 0, 0)
    return ("Four corners just out of reach", 42, 34, rules, c, 0)


def cases():
    return (_translated(10**15 // 2 - 1), _half(10**15 // 2),
            _clipped(10**12 + 37), _gap(10**15))
