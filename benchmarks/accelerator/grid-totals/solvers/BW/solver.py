"""Sum a cubic by integrating each surviving edge just once.

Let P be the maximum of the lower bounds on y, and Q the maximum
of the negated upper bounds. Both are convex piecewise linear functions.
Clip the x interval so P+Q <= 0 before rounding. On it the first row
is ceil(P) and the exclusive end is floor(-Q)+1. If a thin column has
no integer row these two counts coincide, giving zero automatically.

Integrating the two chains separately avoids splitting an edge at a
vertex of the opposite chain. A translation moves each segment to x=0.
An affine row count needs only power sums. Each other segment takes
one floor sum. For m rules, sorting and clipping use O(m log m)
arithmetic operations and the chains occupy O(m) space.
"""

from bisect import bisect_left
from math import gcd


def _chain(lines, lo, hi):
    """Integer starts of the successive maxima of (a*x+b)/d."""
    # Unequal slopes differ by at least 1/(10**15)**2 > 2**-100.
    # This integer sort key is exact even for almost parallel lines.
    lines.sort(key=lambda line: (line[0] << 100)//line[2])
    hull = []
    for a, b, d in lines:
        while hull:
            start, p, q, r = hull[-1]
            slope = a*r-p*d
            gain = b*r-q*d
            if slope:
                # First integer at which the steeper line wins or ties.
                cut = -(gain//slope)
                if cut > start:
                    break
            elif gain <= 0:
                cut = hi+1
                break
            hull.pop()
        else:
            cut = lo
        if cut <= hi:
            hull.append((cut, a, b, d))
    return hull


def _boundary(lower, upper, lo, hi, right):
    """Jump past every x ruled out by the current pair of active lines."""
    x = hi if right else lo
    while lo <= x <= hi:
        key = (x+1,)
        _, a, b, d = lower[bisect_left(lower, key)-1]
        _, p, q, r = upper[bisect_left(upper, key)-1]
        slope = a*r+p*d
        limit = -b*r-q*d
        if slope*x <= limit:
            return x
        # This pair gives a necessary inequality even beyond its own
        # segment. Each jump either finishes or changes the active pair.
        if right:
            if slope <= 0:
                break
            x = limit//slope
        else:
            if slope >= 0:
                break
            x = -((-limit)//slope)
    return None


def _primitive(c):
    """F(x,t) is 12 times the sum on 0 <= y < t, in callback order."""
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy,
            0, 12*xx-6*xxy, 6*xy-6*xyy, 4*yy-6*yyy,
            0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)


def _shift(f, s):
    """Replace x by x+s. F has no terms independent of t."""
    _, _, a, _, b, c, _, d, e, g, _, h, i, j, k = f
    return (0, 0, a+s*(b+s*(d+s*h)), 0, b+s*(2*d+3*s*h), c+s*(e+s*i),
            0, d+3*s*h, e+2*s*i, g+s*j, 0, h, i, j, k)


def _straight(n, t, f, step=0):
    """Sum F(x,t+step*x) by factoring out t+step*x."""
    _, _, a, _, b, c, _, d, e, g, _, h, i, j, k = f
    base = a+t*(c+t*(g+t*k))
    if n == 1:
        return t*base
    pairs = n*(n-1)//2
    squares = pairs*(2*n-1)//3
    p, q = b+t*(e+t*j), d+t*i
    if not step:
        return t*(n*base + pairs*(p+pairs*h) + squares*q)
    p += step*(c+t*(2*g+3*t*k))
    q += step*(e+2*t*j+step*(g+3*t*k))
    r = h+step*(i+step*(j+step*k))
    cubes = pairs*pairs
    fourths = squares*(6*pairs-1)//5
    return (base*(t*n+step*pairs) + p*(t*pairs+step*squares)
            + q*(t*squares+step*cubes) + r*(t*cubes+step*fourths))


def _integrate(chain, lo, hi, f, top, fourth):
    total = 0
    end = hi+1
    for start, a, b, d in reversed(chain):
        if start >= end:
            continue
        first = max(start, lo)
        n = end-first
        end = first
        if top:
            a, b = -a, d-b
        else:
            b += d-1
        b += a*first
        # An integral slope between the two rounded endpoints proves
        # the whole floor affine. The residual interpolates in [0,1).
        # With reduced d > 1 this is impossible across d or more steps.
        if d == 1:
            t, step, rem = b, a, 0
        elif n > d:
            t, step, rem = 0, 0, 1
        elif n == 1:
            t, step, rem = b//d, 0, 0
        else:
            t = b//d
            step, rem = divmod((b+a*(n-1))//d - t, n-1)
        if rem or t or step:
            weights = f if first == lo else _shift(f, first-lo)
            if rem:
                total += fourth(n, a, b, d, weights)
            else:
                total += _straight(n, t, weights, step)
        if first == lo:
            break
    return total


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo, hi, bottom, top = 0, width-1, 0, height-1
    mixed = []
    swap = 0
    for u, v, w in rules:
        if not v:
            if u > 0:
                hi = min(hi, w//u)
            elif u < 0:
                lo = max(lo, -((-w)//u))
            elif w < 0:
                return 0
        elif not u:
            if v > 0:
                top = min(top, w//v)
            else:
                bottom = max(bottom, -((-w)//v))
        else:
            # Tighten the right side to a multiple of the common divisor.
            common = gcd(u, v)
            if common > 1:
                u, v, w = u//common, v//common, w//common
            mixed.append((u, v, w))
            swap += (abs(u) == 1) - (abs(v) == 1)
    if lo > hi or bottom > top:
        return 0

    # Prefer the orientation with more integral slopes. Transposition
    # also exchanges the corresponding powers in the charge polynomial.
    transpose = lo < hi and (bottom == top or swap > 0)
    if transpose:
        lo, hi, bottom, top = bottom, top, lo, hi
        s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
        c = s, y, x, yy, xy, xx, yyy, xyy, xxy, xxx

    lower, upper = [(0, bottom, 1)], [(0, -top, 1)]
    for u, v, w in mixed:
        if transpose:
            u, v = v, u
        if lo == hi:
            rhs = w-u*lo
            if v > 0:
                top = min(top, rhs//v)
            else:
                bottom = max(bottom, -((-rhs)//v))
            if bottom > top:
                return 0
            continue
        # The extrema on this rectangle lie on opposite corners.
        if u*(hi if u > 0 else lo) + v*(top if v > 0 else bottom) <= w:
            continue
        if u*(lo if u > 0 else hi) + v*(bottom if v > 0 else top) > w:
            return 0
        if v > 0:
            upper.append((u, -w, v))
        else:
            lower.append((u, -w, -v))

    if len(lower) == len(upper) == 1:
        f = _primitive(c)
        if lo:
            f = _shift(f, lo)
        n = hi-lo+1
        total = _straight(n, top+1, f)
        if bottom:
            total -= _straight(n, bottom, f)
        return total//12

    lower = _chain(lower, lo, hi)
    upper = _chain(upper, lo, hi)
    lo = _boundary(lower, upper, lo, hi, False)
    if lo is None:
        return 0
    hi = _boundary(lower, upper, lo, hi, True)
    # Convexity guarantees all intervening columns are real-feasible.
    f = _primitive(c)
    if lo:
        f = _shift(f, lo)
    high = _integrate(upper, lo, hi, f, True, fourth)
    low = _integrate(lower, lo, hi, f, False, fourth)
    return (high-low)//12
