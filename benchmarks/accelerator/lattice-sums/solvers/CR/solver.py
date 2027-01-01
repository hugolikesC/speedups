"""Compare rounded affine lines by charging their one-level disagreements.

Orient the unrounded gap so it never decreases. After possibly exchanging
the charges, the active event is a strict difference in one direction, or
a difference in either direction. In each uncertain interval the second
floor z is either y or y+s, where s is a fixed sign. Both strict tests
and equality can therefore use the same two single-line sums.

A nonempty uniform suffix pays its charge over the whole domain. Subtract
it from the other regions. The uniform prefix then needs at most one
more cubic, and for equality its adjustment vanishes. Within each band,
absorb the residual tie charge into the first line's coefficients. Shift
x to the start of the band so each line needs only one callback there.
There are at most five calls, independent of the joint period.
"""

from math import gcd
from operator import lt, le, gt, ge, eq, ne, sub

_COMPARE = {"<": lt, "<=": le, ">": gt, ">=": ge, "==": eq, "!=": ne}
_ZERO = (0,)*10


def _reduce(n, line):
    a, b, d = line
    if d >= n:
        # If the residual after removing a whole slope stays in a
        # single cell at both endpoints, it stays there throughout.
        u, rem = divmod(a, d)
        if rem+rem > d:
            u, rem = u+1, rem-d
        if 0 <= b%d + rem*(n-1) < d:
            return u, b//d, 1
    # Discarding the fractional part of b/g preserves the floor since
    # the reduced slope numerator and divisor are both integers.
    g = gcd(a, d)
    return line if g == 1 else (a//g, b//g, d//g)


def _point(c, x, y):
    a, b, e, f, g, h, i, j, k, m = c
    return (a + x*(b+x*(f+x*i)) + y*(e+x*(g+x*j)+y*(h+x*k+y*m)))


def _shift(c, t):
    # Replace x by x+t. The local line intercepts change separately.
    a, b, e, f, g, h, i, j, k, m = c
    return (a+t*(b+t*(f+t*i)), b+t*(2*f+3*t*i), e+t*(g+t*j),
            f+3*t*i, g+2*t*j, h+t*k, i, j, k, m)


def _band(lo, hi, sign, left, right, base, delta, cubic, fourth):
    a, b, d = left
    p, q, r = right
    n = hi-lo
    if n <= 2:
        result = 0
        for x in range(lo, hi):
            y = (a*x+b)//d
            result += _point(base, x, y)
            if y != (p*x+q)//r:
                result += _point(delta, x, y)
        return result
    if lo:
        b += a*lo
        q += p*lo
        if base is not _ZERO:
            base = _shift(base, lo)
        delta = _shift(delta, lo)

    c, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = delta
    s0, s1, s2, s3, s4, s5, s6, s7, s8, s9 = base
    if not (y or xy or yy or xxx or xxy or xyy or yyy):
        # Here sign*(z-y) itself selects the charge difference.
        u, v, w = sign*c, sign*x, sign*xx
        lc = (s0, s1, s2-u, s3, s4-v, s5, s6, s7-w, s8, s9)
        rc = (0, 0, u, 0, v, 0, 0, w, 0, 0)
        return cubic(n, a, b, d, lc) + cubic(n, p, q, r, rc)

    # H(t) has no pure x terms and H(t+sign)-H(t) = 12*delta(x,t).
    # Thus H(z)-H(y) gives the exact correction even for negative levels.
    # Its even and odd parts in sign use the same charge coefficients.
    u = sign*(12*c+2*yy)-6*y
    v = sign*(12*x+2*xyy)-6*xy
    w = sign*(6*y+3*yyy)-6*yy
    h = sign*12*xx-6*xxy
    i = sign*6*xy-6*xyy
    j = sign*4*yy-6*yyy
    lc = (12*s0, 12*s1, 12*s2-u, 12*s3, 12*s4-v, 12*s5-w,
         12*s6, 12*s7-h, 12*s8-i, 12*s9-j)
    rc = (0, 0, u, 0, v, w, 0, h, i, j)
    if not (xxx or xxy or xyy or yyy):
        return (cubic(n, a, b, d, lc) + cubic(n, p, q, r, rc))//12
    f, g, h, i = sign*12*xxx, sign*6*xxy, sign*4*xyy, sign*3*yyy
    lc += (0, -f, -g, -h, -i)
    rc += (0, f, g, h, i)
    return (fourth(n, a, b, d, lc, cubic) + fourth(n, p, q, r, rc, cubic))//12


def _single(n, a, b, d, diff, yes, no, cubic):
    # Equal reduced slopes have the same denominator. An intercept
    # difference of one selects just one residue of a*x+b. A difference
    # of d-1 selects its complement with the opposite direction.
    if abs(diff) != 1:
        yes, no = no, yes
        diff = -diff
    residue = -1 if diff > 0 else 0
    x = ((residue-b)*pow(a, -1, d)) % d
    result = cubic(n, a, b, d, no)
    if x >= n:
        return result
    y = (a*x+b)//d
    delta = tuple(map(sub, yes, no))
    if x+d >= n:
        return result + _point(delta, x, y)
    # The selected positions are x+d*i, with ordinates y+a*i.
    m = (n-1-x)//d+1
    c0, c1, c2, c3, c4, c5, c6, c7, c8, c9 = _shift(delta, x)
    dd = d*d
    costs = (c0, d*c1, c2, dd*c3, d*c4, c5, dd*d*c6, dd*c7, d*c8, c9)
    return result + cubic(m, a, y, 1, costs)


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    if yes == no:
        return cubic(n, *left, no)
    a, b, d = left
    p, q, r = right
    if n <= 3:
        cmp = _COMPARE[rel]
        result = 0
        for x in range(n):
            y = (a*x+b)//d
            result += _point(yes if cmp(y, (p*x+q)//r) else no, x, y)
        return result

    if rel in ("<=", ">=", "=="):
        yes, no = no, yes
    if left == right:
        return cubic(n, a, b, d, no)
    left = _reduce(n, left)
    right = _reduce(n, right)
    a, b, d = left
    p, q, r = right
    side = 1 if rel in ("<", ">=") else -1 if rel in (">", "<=") else 0
    gap, slope, unit = q*d-b*r, p*d-a*r, d*r
    sign, up, down = 1, r, d
    if slope < 0:
        gap, slope, sign, up, down, side = -gap, -slope, -1, d, r, -side
    last = gap + slope*(n-1)

    # Before orientation the fractional errors of left and right, in
    # units of 1/(d*r), lie in [0,unit-r] and [0,unit-d]. A positive
    # rounded gap therefore needs at least r and is forced above unit-d.
    # Reversing the orientation interchanges these two resolutions.
    start = up-1 if side > 0 else up-1-unit
    stop = 1-down if side < 0 else unit+1-down
    if last <= start:
        return cubic(n, a, b, d, no if side > 0 else yes)
    if gap >= stop:
        return cubic(n, a, b, d, no if side < 0 else yes)
    if gap > -down and last < up:
        return cubic(n, a, b, d, no)
    if not slope and abs(q-b) in (1, d-1):
        return _single(n, a, b, d, q-b, yes, no, cubic)

    # The divisions are reached only on a genuine crossing.
    lo = 0 if gap > start else (start-gap)//slope+1
    hi = n if last < stop else (stop-gap+slope-1)//slope
    if lo == hi and not side:
        return cubic(n, a, b, d, yes)
    delta = tuple(map(sub, yes, no))
    if hi < n:
        if side < 0:
            result = cubic(n, a, b, d, no)
            if lo:
                result += cubic(lo, a, b, d, delta)
            base = _ZERO
        else:
            result = cubic(n, a, b, d, yes)
            if lo and side:
                result -= cubic(lo, a, b, d, delta)
            base = tuple(map(sub, no, yes))
    else:
        result = cubic(lo, a, b, d, no if side > 0 else yes) if lo else 0
        base = no
    if lo == hi:
        return result
    if d == 1 or r == 1:
        # With an integral line, every remaining point is a tie.
        cost = _shift(base, lo) if lo else base
        return result + cubic(hi-lo, a, b+a*lo, d, cost)

    if side:
        mid = lo if side > 0 else hi
    else:
        mid = lo if gap >= 0 else hi if last <= 0 else -(gap//slope)
    if lo < mid:
        result += _band(lo, mid, -sign, left, right, base, delta, cubic, fourth)
    if mid < hi:
        result += _band(mid, hi, sign, left, right, base, delta, cubic, fourth)
    return result
