"""Remove translated corner triangles from unequal integer rectangles."""

from math import comb


def _powers(n):
    """Sums of powers zero through four over 0 <= i < n."""
    t = n*(n-1)//2
    s = t*(2*n-1)//3
    return n, t, s, t*t, s*(6*t-1)//5


def _northeast(w, h, k):
    # The corner distances i=w-1-x and j=h-1-y satisfy i+j < k
    # exactly on the deleted triangle. Both dimensions are at least k.
    # Its count, sum of i (or j), and sum of i*j are C(k+1,2),
    # C(k+1,3), C(k+1,4). These follow by summing along i+j=t,
    # where the three corresponding sums are t+1, C(t+1,2), C(t+1,3).
    X, Y = w-1, h-1
    rules = ((1, 1, X+Y-k),)
    c = (1, 0, 0, 0, 1, 0, 0, 0, 0, 0)
    whole = w*h + (w*X//2)*(h*Y//2)
    removed = ((1+X*Y)*comb(k+1, 2) - (X+Y)*comb(k+1, 3)
               + comb(k+1, 4))
    return "Upper right trim", w, h, rules, c, whole-removed


def _northwest(w, h, k, scale):
    # Keep y-x <= h-1-k. The scaled bound falls one unit short of
    # admitting the next diagonal, even for a scale near 10**15.
    rules = ((-scale, scale, scale*(h-k)-1),)
    c = (0, 0, 0, 0, 0, 0, -1, 3, -3, 1)
    _, x, xx, xxx, _ = _powers(w)
    _, y, yy, yyy, _ = _powers(h)
    whole = w*yyy - 3*x*yy + 3*xx*y - h*xxx
    # Weight (y-x)^3 is constant on a diagonal. For each r=1..k
    # the removed diagonal y-x=h-r contains exactly r points.
    _, a, b, d, e = _powers(k+1)
    removed = h**3*a - 3*h*h*b + 3*h*d - e
    return "One unit below the next diagonal", w, h, rules, c, whole-removed


def _stripe(h):
    # Opposite cuts leave only x+y=h-1 and x+y=h, with h points each.
    # The other two constraints are redundant and have fractional bounds.
    rules = ((-2, -2, 3-2*h), (1, 1, h), (-1, -1, 1-h), (3, 3, 3*h+2))
    c = (1, 0, 0, 0, 0, 0, 0, 10**6, -10**6, 0)
    # The cubic x*y*(x-y) cancels by reflection across x=y. The second
    # diagonal lacks the reflected endpoint (0,h), whose cubic is zero.
    return "Two surviving diagonals", h+1, h, rules, c, 2*h


def _southeast(m):
    w, h = 4*m+17, 2*m+31
    X = w-1
    rules = ((2, -3, 2*X-6*m),)
    c = (0, 0, 0, 0, 0, 0, -1, 0, 0, 0)
    # The deleted corner satisfies 2*(X-x)+3*y < 6*m. For distance
    # X-x=3*i+r, with i=0..m-1 and r=0,1,2, the number of deleted
    # rows is 2*(m-i)-floor(2*r/3). No row hits the far grid boundary.
    powers = _powers(m)
    removed = 0
    for r in (0, 1, 2):
        # Sum (a-2*i)*(b-3*i)^3 by taking weighted power sums of i.
        a, b = 2*m-(2*r)//3, X-r
        z0 = a*powers[0] - 2*powers[1]
        z1 = a*powers[1] - 2*powers[2]
        z2 = a*powers[2] - 2*powers[3]
        z3 = a*powers[3] - 2*powers[4]
        removed += b**3*z0 - 9*b*b*z1 + 27*b*z2 - 27*z3
    # The specified charge is negative x cubed.
    return "Three column phases", w, h, rules, c, removed-h*_powers(w)[3]


def cases():
    return (
        _northeast(13, 8, 5),
        _northwest(10**12+113, 10**15, 10**12+111, 10**15-37),
        _stripe(10**15-1),
        _southeast(2*10**14+11),
    )
