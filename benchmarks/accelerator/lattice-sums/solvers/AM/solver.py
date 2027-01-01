"""Charge the forced outer ranges and at most two uncertain bands.

Each band uses two sums on its own local coordinate interval. Fold the
ordinary charge into one primitive so no additional baseline sum is
needed. Rebase x only inside an interval, leaving its floor values intact.
"""
from math import gcd
from operator import lt, le, eq, ne, gt, ge

_REL = {"<": lt, "<=": le, "==": eq, "!=": ne, ">": gt, ">=": ge}
_ZERO = (0,) * 10


def _tiny(lo, hi, left, right, test, yes, no):
    a, b, d = left
    p, q, r = right
    ans = 0
    for x in range(lo, hi):
        y = (a*x+b)//d
        c = yes if test(y, (p*x+q)//r) else no
        ans += (c[0] + x*(c[1] + x*(c[3] + x*c[6]))
                + y*(c[2] + x*(c[4] + x*c[7]) + y*(c[5] + x*c[8] + y*c[9])))
    return ans


def _shift(c, t):
    # Substitute x+t in a cubic. Only six coefficients can change.
    if not t or c == _ZERO:
        return c
    b, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (b + t*(x + t*(xx + t*xxx)), x + t*(2*xx + 3*t*xxx),
            y + t*(xy + t*xxy), xx + 3*t*xxx, xy + 2*t*xxy, yy + t*xyy,
            xxx, xxy, xyy, yyy)


def _fixed(lo, hi, left, c, cubic):
    if lo == hi or c == _ZERO:
        return 0
    if hi < lo:
        lo, hi = hi, lo
    if c[1:] == (0,)*9:
        return (hi-lo)*c[0]
    a, b, d = left
    return cubic(hi-lo, a, b+a*lo, d, _shift(c, lo))


def _band(lo, hi, left, right, yes, no, cubic, fourth):
    # The supplied lines satisfy y-1 <= z <= y here. Only z=y pays yes.
    if hi < lo:
        lo, hi = hi, lo
    n = hi-lo
    if n <= 6:
        return _tiny(lo, hi, left, right, eq, yes, no)
    a, b, d = left
    p, q, r = right
    if lo:
        b += a*lo
        q += p*lo
        yes = _shift(yes, lo)
        no = _shift(no, lo)

    # For delta = yes - no, F(t)-F(t-1) = 12*delta(x,t).
    # Hence 12*yes(x,y)-F(y)+F(z) gives the desired charge times 12.
    s, x, y = yes[0]-no[0], yes[1]-no[1], yes[2]-no[2]
    if yes[3:] == (0,)*7 and no[3:] == (0,)*7:
        # For affine charges the primitive needs only three terms.
        # Double it to keep the coefficient of t*(t+1) integral.
        rhs = (0, 0, 2*s+y, 0, 2*x, y, 0, 0, 0, 0)
        lhs = (2*yes[0], 2*yes[1], 2*yes[2]-2*s-y, 0, -2*x, -y, 0, 0, 0, 0)
        return (cubic(n, a, b, d, lhs) + cubic(n, p, q, r, rhs))//2
    xx, xy, yy = yes[3]-no[3], yes[4]-no[4], yes[5]-no[5]
    xxx, xxy = yes[6]-no[6], yes[7]-no[7]
    xyy, yyy = yes[8]-no[8], yes[9]-no[9]
    f2 = 12*s + 6*y + 2*yy
    f4 = 12*x + 6*xy + 2*xyy
    f5 = 6*(y+yy) + 3*yyy
    f7 = 12*xx + 6*xxy
    f8 = 6*(xy+xyy)
    f9 = 4*yy + 6*yyy
    rhs = (0, 0, f2, 0, f4, f5, 0, f7, f8, f9)
    lhs = (12*yes[0], 12*yes[1], 12*yes[2]-f2, 12*yes[3],
           12*yes[4]-f4, 12*yes[5]-f5, 12*yes[6],
           12*yes[7]-f7, 12*yes[8]-f8, 12*yes[9]-f9)
    if xxx or xxy or xyy or yyy:
        rhs += (0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
        lhs += (0, -12*xxx, -6*xxy, -4*xyy, -3*yyy)
        return (fourth(n, a, b, d, lhs, cubic) + fourth(n, p, q, r, rhs, cubic))//12
    other = cubic(n, p, q, r, rhs)
    return (other + (cubic(n, a, b, d, lhs) if lhs != _ZERO else 0))//12


def _parallel(n, a, b, d, q, r, yes, no, cubic, fourth):
    # Equal rational slopes have the same reduced denominator. Rounding
    # the intercepts down on that finer integer lattice preserves both
    # floors, even with negative intercepts.
    g = gcd(a, d)
    period = d//g
    u, v, w = a//g, b//g, q//(r//period)
    left = u, v, period
    lag = v-w
    if lag == 0 or lag == period:
        return _fixed(0, n, left, no if lag else yes, cubic)
    if lag != 1 and lag != period-1:
        return _band(0, n, left, (u, w, period), yes, no, cubic, fourth)

    # z=y-1 exactly on residues below lag. If only one residue needs
    # correction, jump directly to its first occurrence, then sum its
    # progression x = start + period*k and y = initial + u*k.
    target = 0
    if lag != 1:
        yes, no = no, yes
        target = period-1
    base = _fixed(0, n, left, yes, cubic)
    start = (target-v)*pow(u, -1, period) % period
    if start >= n:
        return base
    count = 1 + (n-1-start)//period
    f = _shift(tuple(x-y for x, y in zip(no, yes)), start)
    t = period
    correction = (f[0], t*f[1], f[2], t*t*f[3], t*f[4], f[5],
                  t*t*t*f[6], t*t*f[7], t*f[8], f[9])
    return base + cubic(count, u, (u*start+v)//t, 1, correction)


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    if n <= 6:
        return _tiny(0, n, left, right, _REL[rel], yes, no)
    if yes == no:
        return _fixed(0, n, left, yes, cubic)
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    same = rel in ("==", "!=")
    a, b, d = left
    p, q, r = right
    if rel in ("<", ">="):
        q -= r
        right = (p, q, r)

    # Only <= and == remain. Measure the unrounded right minus left
    # in units of 1/scale. Inspect both ends before constructing cuts.
    # An integral slope makes that floor affine. In this case form an
    # integer margin. A nonnegative value means y <= z, and a value
    # in [0, scale) means y == z.
    exact = True
    if a % d == 0:
        drift, start, scale = p-r*(a//d), q-r*(b//d), r
    elif p % r == 0:
        drift, start, scale = d*(p//r)-a, d*(q//r+1)-b-1, d
    else:
        exact = False
        if d == r:
            drift, start, scale = p-a, q-b, d
        else:
            drift, start, scale = p*d-a*r, q*d-b*r, d*r
    end = start + drift*(n-1)
    if drift < 0:
        start, end, drift = end, start, -drift
        reverse = True
    else:
        reverse = False
    if exact:
        if end < 0 or (same and start >= scale):
            return _fixed(0, n, left, no, cubic)
        lo = 0 if start >= 0 else -(start//drift)
        hi = n if not same or end < scale else -((start-scale)//drift)
        if lo == hi:
            return _fixed(0, n, left, no, cubic)
        if reverse:
            lo, hi = n-hi, n-lo
        return (_fixed(0, lo, left, no, cubic) + _fixed(lo, hi, left, yes, cubic)
                + _fixed(hi, n, left, no, cubic))
    if end <= -scale or (same and start >= scale):
        return _fixed(0, n, left, no, cubic)
    if start >= 0 and (not same or end == 0):
        return _fixed(0, n, left, yes, cubic)
    if not drift:
        if start > 0:
            yes, no = no, yes
            q -= r
        return _parallel(n, a, b, d, q, r, yes, no, cubic, fourth)
    if start >= -scale and end <= 0:
        return _band(0, n, left, right, yes, no, cubic, fourth)
    if same and start >= 0 and end <= scale:
        return _band(0, n, left, (p, q-r, r), no, yes, cubic, fourth)

    # Drift is now positive. The uncertain negative band ends at the
    # first nonnegative difference. Equality also needs the positive band.
    i = (-scale-start)//drift + 1 if start < -scale else 0
    j = n if end <= 0 else 0 if start >= 0 else -(start//drift)
    k = j
    if same:
        k = n if end <= scale else -((start-scale)//drift)
        if i == k:
            return _fixed(0, n, left, no, cubic)
    first, last = 0, n
    if reverse:
        first, i, j, k, last = n, n-i, n-j, n-k, 0
    ans = _fixed(first, i, left, no, cubic)
    ans += _fixed(k, last, left, no if same else yes, cubic)
    if i != j:
        ans += _band(i, j, left, right, yes, no, cubic, fourth)
    if j != k:
        # Here z is y or y+1. Subtract one from z and exchange tariffs.
        ans += _band(j, k, left, (p, q-r, r), no, yes, cubic, fourth)
    return ans
