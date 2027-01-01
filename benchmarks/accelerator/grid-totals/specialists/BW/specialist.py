"""Basket orders with two stock constraints and two minimum shares.

All helpers use six times the cost (x+1)(y+1)(s*x+f*y). Both stock
lines pass through the integer forecast. Family baskets have a higher
apple-to-roll ratio than small ones. Integrating the stock boundaries
by row gives at most four apple and five roll residue classes in all.
The two share constraints each give a closed polynomial sum.
"""

from math import gcd


def _box(n, m, s, f):
    # Complete rectangle with n small counts and m family counts.
    return n*(n+1)*m*(m+1)*(s*(n-1) + f*(m-1))


def _ramp(n, j, s, f):
    # First n columns, through y=j*(x+1) inclusive. With X=x+1 the
    # column contributes X*(j*X+1)*(j*X+2)*((3*s+2*f*j)*X-3*s).
    # Sum powers 1 to 4, factoring the triangular number out of each.
    t = n*(n+1)//2
    odd = 2*n+1
    j2 = j*j
    high = odd*(j2*(6*t-1)+10) + 45*j*t
    low = j2*t + j*odd + 2
    return t*((3*s+2*f*j)*high - 45*s*low)//15


def _stock(lo, stop, a, b, stock, s, f):
    # For lo <= y < stop, x runs from zero through (stock-b*y)//a.
    # Let X be its number of choices. The sum over x is then
    # (y+1)*X*(X+1)*(3*f*y + 2*s*(X-1)).
    size = stop-lo
    f3, s2 = 3*f, 2*s
    if size <= 3*a:  # At most 15 rows. Avoid setting up polynomial sums.
        total = 0
        for y in range(lo, stop):
            x = (stock-b*y)//a
            total += (y+1)*(x+1)*(x+2)*(f3*y + s2*x)
        return total

    g = gcd(a, b)
    if g > 1:
        a, b, stock = a//g, b//g, stock//g
    # In one period of a rows, X decreases by b. Choose the base
    # period so copies 1..q are complete and copy zero has just its
    # last 'tail' rows. Other rows in copy zero can be at negative y
    # and serve only to set up the polynomial for subsequent copies.
    q, tail = divmod(size, a)
    base = lo+tail-a
    delta = f3*a - s2*b
    h = a*delta
    bb = b*b
    c0 = c1 = c2 = c3 = extra = 0
    for y in range(base, base+a):  # 1..5 residue classes
        x = (stock-b*y)//a + 1
        price = f3*y + s2*(x-1)
        # At copy i the product is
        # (p + r*i + h*i*i) * (v - z*i + bb*i*i).
        p = (y+1)*price
        r = (y+1)*delta + a*price
        v = x*(x+1)
        z = b*(2*x+1)
        item = p*v
        if y >= lo:
            extra += item
        c0 += item
        c1 += r*v - p*z
        c2 += h*v - r*z + p*bb
        c3 += r*bb - h*z

    t = q*(q+1)//2
    squares = t*(2*q+1)//3
    fourths = squares*(6*t-1)//5
    return extra + q*c0 + t*(c1 + t*c3) + squares*c2 + fourths*(a*h*bb)


def solve(width, height, rules, c, cubic, fourth):
    """Sum the generated market costs with a bounded number of operations."""
    if not width or not height:
        return 0
    (a, b, apples), (r, t, rolls), (_, _, k), (_, _, j) = rules
    s, f = c[1], c[2]

    # A column needs its real ceilings to reach y=x/k-1. Retaining
    # columns up to that crossing allows some empty integer slices.
    # On those the upper prefix and the subtracted prefix agree exactly.
    right = min(width-1, k*height, k*(apples+b)//(k*a+b),
                k*(rolls+t)//(k*r+t))
    n = right+1

    # The increasing share cap wins on an initial run of p columns.
    # The remaining top boundary is nonincreasing, so switch to rows.
    p = min(n, (height-1)//j, (apples+a)//(a+b*j), (rolls+r)//(r+t*j))
    total = _ramp(p, j, s, f) if p else 0
    if p < n:
        lo = min(height, (apples-a*right)//b+1, (rolls-r*right)//t+1)
        stop = height if lo == height else min(
            height, (apples-a*p)//b+1, (rolls-r*p)//t+1)
        # Extend rows left to x=0 and remove that rectangle once.
        total += _box(n, lo, s, f) - _box(p, stop, s, f)
        if lo < stop:
            # Stock lines meet at the integer forecast. Since b/a > t/r,
            # the apple cap on x is tighter above that family count.
            cross = (r*apples-a*rolls)//(r*b-a*t)
            if cross <= lo:
                total += _stock(lo, stop, a, b, apples, s, f)
            elif cross >= stop-1:
                total += _stock(lo, stop, r, t, rolls, s, f)
            else:
                total += _stock(lo, cross, r, t, rolls, s, f)
                total += _stock(cross, stop, a, b, apples, s, f)

    # Exclude x>k*(y+1). Exactly the first m rows can lose any points.
    # The other share cap always admits the removed part.
    if right > k:
        m = (right-1)//k
        total += _ramp(m, k, f, s) - _box(n, m, s, f)
    return total//6
