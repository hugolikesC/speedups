"""Sum cubic charges on two floors using endpoint classification.

Normalize the choice to a strict inequality or to inequality in either
direction. Let U,V be the exact lines and y,z their floors. For sign +1
test y < z, for sign -1 test y > z. The oriented gap sign*(V-U) is affine.
A nonpositive gap rejects, a gap of at least one accepts, and in between
z is either y or y+sign. Split a two-sided test once where V-U changes sign.

On a switching interval write P = yes - no. Choose R with zero constant
in t and R(x,y+sign)-R(x,y) = 12 P(x,y). Then the scaled charge is

    (12 no(x,y) - R(x,y)) + R(x,z).

The identity holds even at both edges of that interval. Absorbing the
default charge into the first line removes a separate pass. Rebase each
interval to start at zero, avoiding subtraction of two long prefix sums.
There are at most two switching intervals and two constant-choice intervals.
"""


from math import gcd
from operator import sub


_ZERO = (0,) * 10


def _compact(line, n):
    # Divide out any common grid spacing. Rounding the intercept down by
    # the same factor cannot move an integer sample over a grid line.
    a, b, d = line
    g = gcd(a, d)
    if g != 1:
        a, b, d = line = (a//g, b//g, d//g)
    if n <= d:
        # Every increment is u or u+1. An extreme endpoint displacement
        # proves they are all the same, including on a long plateau.
        u, rem = divmod(a, d)
        v, start = divmod(b, d)
        if start + rem*(n-1) < d:
            return u, v, 1
        if start >= (d-rem)*(n-1):
            return u+1, v, 1
    return line


def _shift(c, k):
    """Coefficients at (x+k,y). The floor intercept is shifted separately."""
    if c == _ZERO:
        return c
    t, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (t+k*(x+k*(xx+k*xxx)), x+k*(2*xx+3*k*xxx), y+k*(xy+k*xxy),
            xx+3*k*xxx, xy+2*k*xxy, yy+k*xyy, xxx, xxy, xyy, yyy)


def _fixed(lo, hi, left, c, cubic):
    if c == _ZERO or lo == hi:
        return 0
    a, b, d = left
    if lo:
        b += lo*a
        c = _shift(c, lo)
    return cubic(hi-lo, a, b, d, c)


def _mixed(lo, hi, left, right, yes, no, sign, cubic, fourth):
    n = hi - lo
    if not n:
        return 0
    a, b, d = left
    p, q, r = right
    if n <= 3:
        result = 0
        for x in range(lo, hi):
            y = (a*x+b)//d
            z = (p*x+q)//r
            # On this interval the only successful comparison is a non-tie.
            t, u, v, w, j, k, f, g, h, i = yes if y != z else no
            result += t+x*(u+x*(w+x*f))+y*(v+x*(j+x*g)+y*(k+x*h+y*i))
        return result
    if lo:
        b += lo*a
        q += lo*p
        yes, no = _shift(yes, lo), _shift(no, lo)

    # For a constant surcharge the primitive is just k*t. The entire
    # charge can move to z if its coefficient in no already equals k.
    if yes[1:] == no[1:]:
        k = sign * (yes[0] - no[0])
        if no[2] == k and not (no[4] or no[5] or no[7] or no[8] or no[9]):
            return cubic(n, p, q, r, no)
        base = (no[0], no[1], no[2]-k) + no[3:]
        inc = (0, 0, k, 0, 0, 0, 0, 0, 0, 0)
        return cubic(n, a, b, d, base) + cubic(n, p, q, r, inc)

    # R is a forward or backward discrete primitive in the floor variable.
    t, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = map(sub, yes, no)
    cy = sign*(12*t + 2*yy) - 6*y
    cxy = sign*(12*x + 2*xyy) - 6*xy
    cyy = sign*(6*y + 3*yyy) - 6*yy
    cxxy = sign*12*xx - 6*xxy
    cxyy = sign*6*xy - 6*xyy
    cyyy = sign*4*yy - 6*yyy

    t, x, y, xx, xy, yy, fx, fy, gy, hy = no
    ly, lxy, lyy = 12*y-cy, 12*xy-cxy, 12*yy-cyy
    lxxy, lxyy, lyyy = 12*fy-cxxy, 12*gy-cxyy, 12*hy-cyyy
    left_c = (12*t, 12*x, ly, 12*xx, lxy, lyy, 12*fx, lxxy, lxyy, lyyy)
    right_c = (0, 0, cy, 0, cxy, cyy, 0, cxxy, cxyy, cyyy)
    if xxx or xxy or xyy or yyy:
        f, g, h, i = sign*12*xxx, sign*6*xxy, sign*4*xyy, sign*3*yyy
        v = fourth(n, a, b, d, left_c + (0, -f, -g, -h, -i), cubic)
        w = fourth(n, p, q, r, right_c + (0, f, g, h, i), cubic)
    elif not (ly or lxy or lyy or lxxy or lxyy or lyyy):
        # A cancellation can leave only x powers on the first line.
        merged = (12*t, 12*x, cy, 12*xx, cxy, cyy, 12*fx, cxxy, cxyy, cyyy)
        return cubic(n, p, q, r, merged) // 12
    else:
        v = cubic(n, a, b, d, left_c)
        w = cubic(n, p, q, r, right_c)
    return (v+w) // 12


def _side(lo, hi, first, last, step, unit, sign, left, right, yes, no, cubic, fourth):
    # With one exact integer line the switch is just one affine threshold.
    if left[2] == 1 or right[2] == 1:
        smaller = left if sign > 0 else right
        threshold = unit if smaller[2] == 1 else 1
        if (first >= threshold) == (last >= threshold):
            return _fixed(lo, hi, left, yes if first >= threshold else no, cubic)
        if first < threshold:
            middle = lo + (threshold-first-1)//step + 1
            before, after = no, yes
        else:
            middle = lo + (first-threshold)//step + 1
            before, after = yes, no
        return (_fixed(lo, middle, left, before, cubic)
                + _fixed(middle, hi, left, after, cubic))

    if first >= unit and last >= unit:
        return _fixed(lo, hi, left, yes, cubic)
    if first <= 0 and last <= 0:
        return _fixed(lo, hi, left, no, cubic)

    # Only divide if a boundary is actually crossed. The two extreme
    # cases above include every zero-slope gap outside the switching band.
    result = 0
    if first < 0:
        cut = lo + (-first-1)//step + 1
        result = _fixed(lo, cut, left, no, cubic)
        lo = cut
    elif first > unit:
        cut = lo + (first-unit-1)//step + 1
        result = _fixed(lo, cut, left, yes, cubic)
        lo = cut
    if last < 0:
        cut = hi - ((-last-1)//step + 1)
        result += _fixed(cut, hi, left, no, cubic)
        hi = cut
    elif last > unit:
        cut = hi - ((last-unit-1)//step + 1)
        result += _fixed(cut, hi, left, yes, cubic)
        hi = cut
    return result + _mixed(lo, hi, left, right, yes, no, sign, cubic, fourth)


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    if yes == no:
        return _fixed(0, n, left, yes, cubic)
    if rel in ("<=", ">=", "=="):
        yes, no = no, yes

    left = _compact(left, n)
    right = _compact(right, n)
    a, b, d = left
    p, q, r = right
    if d == r:
        slope, first, unit = p-a, q-b, d
    else:
        slope, first, unit = p*d-a*r, q*d-b*r, d*r

    both = rel in ("==", "!=")
    if rel in (">", "<=") or (both and (first < 0 or (not first and slope < 0))):
        sign = -1
        slope, first = -slope, -first
    else:
        sign = 1
    last = first + slope*(n-1)
    step = abs(slope)
    if both and last < 0:
        # First position with nonpositive oriented gap starts the other side.
        mid = (first-1)//step + 1
        return (_side(0, mid, first, first-(mid-1)*step, step, unit, sign,
                      left, right, yes, no, cubic, fourth)
                + _side(mid, n, mid*step-first, -last, step, unit, -sign,
                        left, right, yes, no, cubic, fourth))
    return _side(0, n, first, last, step, unit, sign,
                 left, right, yes, no, cubic, fourth)
