"""Choose between cubic charges on two rounded lines.

Cut at the real gap's crossings of -1, 0, 1. Each remaining uncertain
interval admits just two integer gaps. Translate x to its own origin,
then combine the base charge and the change into two polynomial sums.
The two outer intervals each need at most one cubic sum. Each of the
two inner intervals needs at most two sums of degree at most four.
Only intervals of four points or fewer are enumerated.
"""

from operator import eq, ge, gt, le, lt, ne, sub

_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">": gt, ">=": ge}
_ZERO = (0,) * 10


def _value(c, x, y):
    return (c[0] + x*(c[1]+x*(c[3]+x*c[6]))
            + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9])))


def _shift(c, t):
    """Coefficients of P(t+x,y) in ascending total degree."""
    if c == _ZERO:
        return c
    a, b, e, f, g, h, i, j, k, l = c
    if not (b or f or g or i or j or k):
        return c
    return (a+t*(b+t*(f+t*i)), b+t*(2*f+3*t*i), e+t*(g+t*j),
            f+3*t*i, g+2*t*j, h+t*k, i, j, k, l)


def _plain(lo, hi, left, c, cubic):
    if lo == hi or c == _ZERO:
        return 0
    a, b, d = left
    if lo:
        b += a*lo
        if hi == lo+1:
            return _value(c, lo, b//d)
        c = _shift(c, lo)
    return cubic(hi-lo, a, b, d, c)


def _affine(a, b, d, lo, m):
    # After removing the nearest integer slope the residual is monotone.
    # Its endpoint residues must stay in the same cell. A nonintegral
    # slope cannot do so for more than d successive positions.
    step = a % d
    if not step:
        return a // d, b // d
    if m <= d:
        if step * 2 > d:
            step -= d
        span = step * (m-1)
        if -d < span < d:
            level, phase = divmod(b + step*lo, d)
            if 0 <= phase + span < d:
                return (a-step) // d, level
    return None


def _band(lo, hi, left, right, same, other, cubic, fourth):
    """Here w = floor(right) is either y or y-1. Pay same iff w == y."""
    a, b, d = left
    p, q, r = right
    m = hi-lo
    if m <= 4:
        amount = 0
        for x in range(lo, hi):
            y = (a*x+b)//d
            amount += _value(same if y == (p*x+q)//r else other, x, y)
        return amount

    # If one rounded line is affine the comparison reduces to u*x+v >= 0.
    affine = _affine(a, b, d, lo, m)
    if affine is not None:
        slope, intercept = affine
        u, v = p-r*slope, q-r*intercept
        left = (slope, intercept, 1)
    else:
        affine = _affine(p, q, r, lo, m)
        if affine is not None:
            slope, intercept = affine
            u, v = d*slope-a, d*(intercept+1)-1-b
    if affine is not None:
        if not u:
            return _plain(lo, hi, left, same if v >= 0 else other, cubic)
        if u > 0:
            cut = -(v//u)
            same, other = other, same
        else:
            cut = v//(-u)+1
        cut = max(lo, min(hi, cut))
        return (_plain(lo, cut, left, same, cubic)
                + _plain(cut, hi, left, other, cubic))

    if lo:
        b += a*lo
        q += p*lo
        same, other = _shift(same, lo), _shift(other, lo)

    # If F(y)-F(y-1) = 12*(same-other), the charge times 12 is
    # 12*same(y) - F(y) + F(w). This also holds at negative levels.
    A, B, C, D, E, F, G, H, I, J = map(sub, same, other)
    if not (C or E or F or G or H or I or J):
        # For a difference quadratic in x alone, a primitive is simply
        # the difference times the level. All coefficients stay unscaled.
        on_w = (0, 0, A, 0, B, 0, 0, D, 0, 0)
        on_y = (same[0], same[1], same[2]-A, same[3], same[4]-B,
                same[5], same[6], same[7]-D, same[8], same[9])
        cost = cubic(m, p, q, r, on_w)
        return cost if on_y == _ZERO else cost + cubic(m, a, b, d, on_y)

    y, xy, yy = 12*A+6*C+2*F, 12*B+6*E+2*I, 6*C+6*F+3*J
    xxy, xyy, yyy = 12*D+6*H, 6*E+6*I, 4*F+6*J
    on_w = (0, 0, y, 0, xy, yy, 0, xxy, xyy, yyy)
    on_y = (12*same[0], 12*same[1], 12*same[2]-y,
            12*same[3], 12*same[4]-xy, 12*same[5]-yy,
            12*same[6], 12*same[7]-xxy, 12*same[8]-xyy, 12*same[9]-yyy)
    if not (G or H or I or J):
        return (cubic(m, a, b, d, on_y) + cubic(m, p, q, r, on_w)) // 12
    on_w += (0, 12*G, 6*H, 4*I, 3*J)
    on_y += (0, -12*G, -6*H, -4*I, -3*J)
    return (fourth(m, a, b, d, on_y, cubic)
            + fourth(m, p, q, r, on_w, cubic)) // 12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    """Sum the selected charges over positions from zero through n-1."""
    if not n:
        return 0
    if yes == no:
        return _plain(0, n, left, yes, cubic)
    a, b, d = left
    p, q, r = right
    if n <= 4:
        test = _TEST[rel]
        amount = 0
        for x in range(n):
            y = (a*x+b)//d
            amount += _value(yes if test(y, (p*x+q)//r) else no, x, y)
        return amount

    # Reduce to <= or ==. A strict inequality uses a right level one lower.
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    equality = rel == "==" or rel == "!="
    if rel == "<" or rel == ">=":
        q -= r
        right = p, q, r
    if d == r:
        slope, first, unit = p-a, q-b, d
    else:
        slope, first, unit = p*d-a*r, q*d-b*r, d*r
    if not slope:
        if first <= -unit or (equality and first >= unit):
            return _plain(0, n, left, no, cubic)
        if first < 0:
            return _band(0, n, left, right, yes, no, cubic, fourth)
        if equality and first:
            return _band(0, n, left, (p, q-r, r), no, yes, cubic, fourth)
        return _plain(0, n, left, yes, cubic)

    # Locate cuts while walking from the largest real gap to the smallest.
    # A gap at most -1 rejects. In (-1,0) acceptance means equal floors.
    # In [0,1) equality means the right floor minus one differs from y.
    last = first + slope*(n-1)
    reverse = slope > 0
    if reverse:
        first, last = last, first
    else:
        slope = -slope
    if first <= -unit or (equality and last >= unit):
        return _plain(0, n, left, no, cubic)
    if not equality and last >= 0:
        return _plain(0, n, left, yes, cubic)
    if first < 0 and last > -unit:
        return _band(0, n, left, right, yes, no, cubic, fourth)
    if equality and last >= 0 and first < unit:
        return _band(0, n, left, (p, q-r, r), no, yes, cubic, fourth)

    middle = 0 if first < 0 else n if last >= 0 else first//slope + 1
    stop = n if last > -unit else (first+unit-1)//slope + 1
    start = (first-unit)//slope + 1 if equality and first >= unit else 0
    if not equality:
        start = middle
    if reverse:
        top, bottom = (n-start, n), (0, n-stop)
        pos, neg = (n-middle, n-start), (n-stop, n-middle)
    else:
        top, bottom = (0, start), (stop, n)
        pos, neg = (start, middle), (middle, stop)

    result = _plain(*top, left, no if equality else yes, cubic) if start else 0
    if stop < n:
        result += _plain(*bottom, left, no, cubic)
    if start < middle:
        result += _band(*pos, left, (p, q-r, r), no, yes, cubic, fourth)
    if middle < stop:
        result += _band(*neg, left, right, yes, no, cubic, fourth)
    return result
