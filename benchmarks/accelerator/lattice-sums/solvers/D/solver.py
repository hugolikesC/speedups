"""Sum a paired-floor charge using disjoint intervals and shared coefficients.

Write U,V for the two rational lines and y,z for their floors. In the
narrow region where z is y or y-1, let P be the charge on a tie and Q
the charge one level down. If F(t)-F(t-1) = 12(P(t)-Q(t)), then

    12 * charge = F(z) + (12*P - F)(y).

This includes the default charge, so no third sum is needed. Choose F(0)
to absorb the pure x terms of P. Sometimes the entire left sum cancels.
For equality the other side of the crossing uses z-1 and swaps P with Q.
The two intervals never overlap and each needs at most two floor sums.
"""

from operator import lt, le, eq, ne, gt, ge, sub

_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">": gt, ">=": ge}
_ZERO = (0,) * 10


def _point(x, y, c):
    s, u, v, h, i, j, k, l, m, o = c
    return (s + x*(u + x*(h + x*k))
            + y*(v + x*(i + x*l) + y*(j + x*m + y*o)))


def _shift(c, t):
    """Translate x to t+x while the caller shifts each line's intercept."""
    s, u, v, h, i, j, k, l, m, o = c
    return (s + t*(u + t*(h + t*k)), u + t*(2*h + 3*t*k),
            v + t*(i + t*l), h + 3*t*k, i + 2*t*l, j + t*m, k, l, m, o)


def _single(start, stop, left, c, cubic):
    if not (c[1] or c[2] or any(c[3:])):
        return (stop-start)*c[0]
    a, b, d = left
    if stop == start+1:
        return _point(start, (start*a+b)//d, c)
    if start:
        c = _shift(c, start)
        b += start*a
    return cubic(stop-start, a, b, d, c)


def _mixed(start, stop, left, right, yes, no, cubic, fourth):
    """Here z equals y or y-1. Sum both polynomials on local coordinates."""
    a, b, d = left
    p, q, r = right
    n = stop-start
    if n <= 3:
        total = 0
        for t in range(start, stop):
            y = (t*a+b)//d
            total += _point(t, y, yes if y == (t*p+q)//r else no)
        return total
    if start:
        b += start*a
        q += start*p
        yes = _shift(yes, start)
        no = _shift(no, start)

    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = yes
    du, dv, dw = xxy-no[7], xyy-no[8], yyy-no[9]
    dy, dxy, dyy = y-no[2], xy-no[4], yy-no[5]
    # For differences independent of y, the primitive is just y times
    # the difference. This avoids scaling and division in a common case.
    if not (dy or dxy or dyy or du or dv or dw):
        scale = 1
        cy, cxy, cxxy = s-no[0], x-no[1], xx-no[3]
        rpoly = (s, x, cy, xx, cxy, 0, xxx, cxxy, 0, 0)
        lpoly = (0, 0, y-cy, 0, xy-cxy, yy, 0, xxy-cxxy, xyy, yyy)
    else:
        scale = 12
        cy = 12*(s-no[0]) + 6*dy + 2*dyy
        cxy = 12*(x-no[1]) + 6*dxy + 2*dv
        cyy = 6*(dy+dyy) + 3*dw
        cxxy = 12*(xx-no[3]) + 6*du
        cxyy = 6*(dxy+dv)
        cyyy = 4*dyy + 6*dw
        rpoly = (12*s, 12*x, cy, 12*xx, cxy, cyy, 12*xxx, cxxy, cxyy, cyyy)
        lpoly = (0, 0, 12*y-cy, 0, 12*xy-cxy, 12*yy-cyy, 0,
                 12*xxy-cxxy, 12*xyy-cxyy, 12*yyy-cyyy)

    dx = xxx-no[6]
    if dx or du or dv or dw:
        rpoly += (0, scale*dx, 6*du, 4*dv, 3*dw)
        lpoly += (0, -scale*dx, -6*du, -4*dv, -3*dw)
        result = fourth(n, p, q, r, rpoly, cubic) + fourth(n, a, b, d, lpoly, cubic)
    else:
        result = cubic(n, p, q, r, rpoly)
        if any(lpoly):
            result += cubic(n, a, b, d, lpoly)
    return result if scale == 1 else result // 12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    if yes == no:
        return _single(0, n, left, yes, cubic)
    a, b, d = left
    p, q, r = right
    if n <= 3:
        test = _TEST[rel]
        value = 0
        for x in range(n):
            y = (a*x+b)//d
            value += _point(x, y, yes if test(y, (p*x+q)//r) else no)
        return value

    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        q -= r
        right = p, q, r
    equality = rel in ("==", "!=")

    # A shared line with a phase shift needs only an offset comparison.
    if a == p and d == r:
        if equality and q > b:
            yes, no = no, yes
            q -= r
            right = p, q, r
        if q >= b or q <= b-d:
            return _single(0, n, left, yes if q >= b else no, cubic)
        if not a % d:
            return _single(0, n, left, yes if q//d == b//d else no, cubic)
        return _mixed(0, n, left, right, yes, no, cubic, fourth)

    # A whole slope leaves exactly one fractional phase to round away.
    if d != 1 and not a % d:
        a, b, d = a//d, b//d, 1
        left = a, b, d
    if r != 1 and not p % r:
        p, q, r = p//r, q//r, 1
        right = p, q, r

    # E = d*r*(V-U). Because fractional parts are at most (d-1)/d
    # and (r-1)/r, E > -d forces z >= y and E < r forces z <= y.
    slope = p*d-a*r
    origin = q*d-b*r
    unit = d*r
    end = origin + slope*(n-1)
    low, high = (origin, end) if slope >= 0 else (end, origin)
    if equality:
        if high < r:
            equality = False
        elif low > -d:
            # With z >= y throughout, a tie is the complement of y < z.
            equality = False
            yes, no = no, yes
            right = p, q-r, r
            origin -= unit
            low -= unit
            high -= unit

    # For y <= z, only r-unit <= E < 1-d is undecided. If equality
    # needs both bands, keep the guaranteed ties inside their union.
    lower = r-unit
    upper = unit-d+1 if equality else 1-d
    if high < lower:
        return _single(0, n, left, no, cubic)
    if low >= upper:
        return _single(0, n, left, no if equality else yes, cubic)
    if not slope:
        return _mixed(0, n, left, right, yes, no, cubic, fourth)

    if slope > 0:
        start = 0 if low >= lower else -((origin-lower)//slope)
        stop = n if high < upper else -((origin-upper)//slope)
        before, after = no, no if equality else yes
    else:
        start = 0 if high < upper else (origin-upper)//(-slope)+1
        stop = n if low >= lower else (origin-lower)//(-slope)+1
        before, after = (no if equality else yes), no

    if equality and start == stop:
        return _single(0, n, left, no, cubic)
    if equality and start and stop < n and any(no):
        # The two outside pieces share the same charge. Pay it once
        # everywhere, then keep only the tie correction in the middle.
        result = _single(0, n, left, no, cubic)
        yes, no = tuple(map(sub, yes, no)), _ZERO
    else:
        result = _single(0, start, left, before, cubic) if start else 0
        if stop < n:
            result += _single(stop, n, left, after, cubic)
    if not equality:
        if start < stop:
            result += _mixed(start, stop, left, right, yes, no, cubic, fourth)
        return result

    # If either line is integral, the entire remaining band is a tie.
    if d == 1 or r == 1:
        return result + _single(start, stop, left, yes, cubic)

    # Below the crossing z lies in {y-1,y}. Above, z-1 is in {y-1,y}.
    if slope > 0:
        mid = -(origin//slope)
        neg, pos = (start, mid), (mid, stop)
    else:
        mid = origin//(-slope) + 1
        pos, neg = (start, mid), (mid, stop)
    if neg[0] < neg[1]:
        result += _mixed(*neg, left, right, yes, no, cubic, fourth)
    if pos[0] < pos[1]:
        result += _mixed(*pos, left, (p, q-r, r), no, yes, cubic, fourth)
    return result
