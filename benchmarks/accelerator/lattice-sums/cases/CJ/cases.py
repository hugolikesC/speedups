"""Endpoint intersections of rounded lines. In the comments U and V are
the unrounded left and right values, respectively.
"""


def _even_ties(n):
    # n is a multiple of four. U=(x+1)/2 and V-U=(x-(n-1))/n.
    # At odd x, U is integral and the floors agree only at the final row.
    # At even x=2k, the half-unit margin gives a tie for k >= n/4.
    # Thus the y values on ties run once each from n/4 through n/2,
    # including the final odd position. Add their cubes to the base -x².
    left = (1, 1, 2)
    right = (n//2 + 1, 1 - n//2, n)
    yes = (0, 0, 0, -1, 0, 0, 0, 0, 0, 1)
    no = (0, 0, 0, -1, 0, 0, 0, 0, 0, 0)
    lo, hi = n//4, n//2
    cubes = (hi*(hi+1)//2)**2 - ((lo-1)*lo//2)**2
    answer = cubes - n*(n-1)*(2*n-1)//6
    return "Last odd tie", n, left, "==", right, yes, no, answer


def _negative_thirds(m):
    # The real lines meet at x=n, just outside the interval.
    # U=-x/3 and V-U=(x-n)/(3n) is negative but at least -1/3.
    # Only at x=3j does the right floor drop below the left one.
    # In particular the last gap -1/(3n) still matters at x=3m.
    # Each such row replaces 5 with 2 + x²y = 2 - 9j³.
    n = 3*m + 1
    left = (-1, 0, 3)
    right = (1-n, -n, 3*n)
    yes = (5, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    no = (2, 0, 0, 0, 0, 0, 0, 1, 0, 0)
    answer = 5*n - 3*(m+1) - 9*(m*(m+1)//2)**2
    return "One step short of intersection", n, left, "<=", right, yes, no, answer


def _coincident_floors(n):
    # U=-x+(x+1)/n, V=-x+(x+2)/(n+1). Their gap is
    # (n-1-x)/(n*(n+1)). The fractions both reach one at x=n-1.
    # Every pair of floors agrees, even on the last row, where both
    # increase by one relative to -x. So (x+y)^3 is zero except there.
    left = (1-n, 1, n)
    right = (-n, 2, n+1)
    yes = (10**6, 0, 0, 0, 0, 0, 0, 0, 0, -10**6)
    no = (0, 0, 0, 0, 0, 0, 1, 3, 3, 1)
    return "Different slopes with identical floors", n, left, "!=", right, yes, no, 1


def cases():
    # Opposite slopes meet at x=8 with U=V=1/2. The floors already
    # tie at x=7. Before those two ties, 2x+y takes the seven values
    # below. Each tie contributes -3x instead of the cube.
    yes = (0, 0, 0, 0, 0, 0, 8, 12, 6, 1)
    no = (0, -3, 0, 0, 0, 0, 0, 0, 0, 0)
    answer = (-2)**3 + 0**3 + 3**3 + 5**3 + 7**3 + 9**3 + 12**3 - 3*(7+8)
    small = ("Halfway meeting", 9, (1, -6, 4), "<", (-1, 10, 4), yes, no, answer)
    return (_even_ties(10**15), _negative_thirds(10**14),
            _coincident_floors(10**15 - 1), small)
