"""Paired floors with two single-line sums per uncertain interval.

Order the unrounded gap so it increases with x. Its two unit bands
contain every possible change between equality and strict order. Shift
the origin to each band once, then combine the common cost with one
discrete primitive. Only the difference of the two charges needs a
primitive, so shared cubic terms require no fourth-degree arithmetic.
Two bands and two exterior intervals need at most six single-line
calls in total. Direct enumeration is limited to six points per band.
"""

from math import gcd


def _line(line, span):
    """Recognize integer-affine floors over this request, including plateaus."""
    a, b, d = line
    if d == 1:
        return line
    # The discarded fraction of the intercept is less than one unit
    # of the reduced numerator, so it cannot change any floor.
    g = gcd(a, d)
    if g > 1:
        line = a, b, d = a//g, b//g, d//g
    # Every increment is u or u+1. If the residual stays in [0,d)
    # relative to either line, both endpoints certify every interior x.
    if span < d:
        u, r = divmod(a, d)
        if r+r <= d:
            if r*span + b%d < d:
                return u, b//d, 1
        elif (d-r)*span <= b%d:
            return u+1, b//d, 1
    return line


def _shift(c, t):
    """Coefficients of P(x+t,y). The line intercept shifts separately."""
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (s+t*(x+t*(xx+t*xxx)), x+t*(2*xx+3*t*xxx), y+t*(xy+t*xxy),
            xx+3*t*xxx, xy+2*t*xxy, yy+t*xyy, xxx, xxy, xyy, yyy)


def _plain(lo, hi, left, c, cubic):
    if not any(c):
        return 0
    a, b, d = left
    if lo:
        c = _shift(c, lo)
        b += a*lo
    return cubic(hi-lo, a, b, d, c)


def _rare(n, left, gap, yes, no, cubic):
    """At most two exceptional residues for equal reduced slopes."""
    a, b, d = left
    # Moving the second floor by one interchanges agreement and
    # disagreement if its original offset was within a unit.
    if abs(gap)*2 > d:
        gap += d if gap < 0 else -d
        yes, no = no, yes
    total = _plain(0, n, left, yes, cubic)
    inv = pow(a, -1, d)
    delta = tuple(v-u for u, v in zip(yes, no))
    # For gap > 0 the exceptional residues are -gap,...,-1 modulo d.
    # For gap < 0 they are 0,...,-gap-1. Each gives one progression
    # x=t+d*i, y=floor((a*t+b)/d)+a*i because gcd(a,d)=1.
    for res in range(min(0, -gap), max(0, -gap)):
        t = (res-b)*inv % d
        if t < n:
            s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = _shift(delta, t)
            k = (n-1-t)//d + 1
            c = (s, x*d, y, xx*d*d, xy*d, yy, xxx*d*d*d, xxy*d*d, xyy*d, yyy)
            total += cubic(k, a, (a*t+b)//d, 1, c)
    return total


def _few(lo, hi, left, right, yes, no, below=True, above=True):
    a, b, d = left
    p, q, r = right
    total = 0
    for x in range(lo, hi):
        y = (a*x+b)//d
        z = (p*x+q)//r
        c = no if (below and z < y) or (above and z > y) else yes
        total += (c[0] + x*(c[1]+x*(c[3]+x*c[6]))
                  + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9])))
    return total


def _band(lo, hi, left, right, positive, yes, no, cubic, fourth):
    """Here equal floors choose yes and all other positions choose no."""
    n = hi-lo
    if n <= 6:
        return _few(lo, hi, left, right, yes, no)
    a, b, d = left
    p, q, r = right
    if positive:
        # z is y or y+1. After subtracting 1, equality selects no.
        q -= r
        yes, no = no, yes
    if lo:
        b += a*lo
        q += p*lo
        yes, no = _shift(yes, lo), _shift(no, lo)

    # Now z is y or y-1. F(x,t)-F(x,t-1)=k*(yes-no)(x,t).
    # The desired scaled charge is (k*yes-F)(x,y) + F(x,z).
    # The polynomial identity holds for negative t as well.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = yes
    S, X, Y = s-no[0], x-no[1], y-no[2]
    U, V, W = xx-no[3], xy-no[4], yy-no[5]
    A, B, C, D = xxx-no[6], xxy-no[7], xyy-no[8], yyy-no[9]
    if A or B or C or D:
        k = 12
        f2, f4, f5 = 12*S+6*Y+2*W, 12*X+6*V+2*C, 6*Y+6*W+3*D
        f7, f8, f9 = 12*U+6*B, 6*V+6*C, 4*W+6*D
    elif Y or V or W:
        k = 6
        f2, f4, f5 = 6*S+3*Y+W, 6*X+3*V, 3*(Y+W)
        f7, f8, f9 = 6*U, 3*V, 2*W
    else:
        # An x-only difference has primitive y times that difference.
        f = (0, 0, S, 0, X, 0, 0, U, 0, 0)
        g = (s, x, y-S, xx, xy-X, yy, xxx, xxy-U, xyy, yyy)
        return cubic(n, a, b, d, g) + cubic(n, p, q, r, f)

    f = (0, 0, f2, 0, f4, f5, 0, f7, f8, f9)
    g = (k*s, k*x, k*y-f2, k*xx, k*xy-f4, k*yy-f5,
         k*xxx, k*xxy-f7, k*xyy-f8, k*yyy-f9)
    if k == 6:
        return (cubic(n, a, b, d, g) + cubic(n, p, q, r, f))//6
    f += (0, 12*A, 6*B, 4*C, 3*D)
    g += (0, -12*A, -6*B, -4*C, -3*D)
    return (fourth(n, a, b, d, g, cubic) + fourth(n, p, q, r, f, cubic))//12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    if yes == no:
        return _plain(0, n, left, yes, cubic)
    # Normalize so equality pays yes. Below and above specify which
    # strict orders of z relative to y pay no.
    if rel in ("<", ">", "!="):
        yes, no = no, yes
    if left == right:
        return _plain(0, n, left, yes, cubic)
    below = rel not in ("<", ">=")
    above = rel not in (">", "<=")
    if n <= 6:
        return _few(0, n, left, right, yes, no, below, above)
    left = _line(left, n-1)
    right = _line(right, n-1)
    a, b, d = left
    p, q, r = right
    # A*x+B equals scale times (unrounded right minus unrounded left).
    A, B, scale = p*d-a*r, q*d-b*r, d*r
    exact = d == 1 or r == 1
    # For integer left, equality means 0 <= gap < scale. For integer
    # right it means -scale < gap <= 0, so shift the integer gap.
    if r == 1:
        B += scale-1
    reverse = A < 0
    if reverse:
        A, B = -A, scale-1-B if exact else -B
        below, above = above, below
    last = B + A*(n-1)
    low, high = (-1, scale-1) if exact else (-scale, 0)
    if (below and last <= low) or (above and B >= scale):
        return _plain(0, n, left, no, cubic)
    if (not below or B >= 0) and (not above or last <= high):
        return _plain(0, n, left, yes, cubic)

    # A remaining constant gap is inside an active unit band. Equal
    # reduced slopes have identical numerators and denominators.
    if not A:
        gap = q-b
        if min(abs(gap), d-abs(gap)) <= 2:
            return _rare(n, left, gap, yes, no, cubic)
        return _band(0, n, left, right, gap > 0, yes, no, cubic, fourth)

    # A band may include its outer boundary. Keep a whole band intact
    # when the first or last position lands exactly on that boundary.
    lo = (low-B)//A + 1 if below and B < (0 if exact else low) else 0
    hi = -((B-scale)//A) if above and last > (high if exact else scale) else n
    if lo == hi:
        return _plain(0, n, left, no, cubic)
    total = _plain(0, lo, left, no, cubic) if lo else 0
    if hi < n:
        total += _plain(hi, n, left, no, cubic)
    if exact:
        return total + _plain(lo, hi, left, yes, cubic)

    mid = 0 if B >= 0 else n if last <= 0 else -(B//A)
    if lo < mid:
        if below:
            total += _band(lo, mid, left, right, reverse, yes, no, cubic, fourth)
        else:
            total += _plain(lo, mid, left, yes, cubic)
    if mid < hi:
        if above:
            total += _band(mid, hi, left, right, not reverse, yes, no, cubic, fourth)
        else:
            total += _plain(mid, hi, left, yes, cubic)
    return total
