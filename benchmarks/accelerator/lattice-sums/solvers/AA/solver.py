"""Integrate changes of charge on the intervals where floors can disagree.

Reduce the two denominators and measure the unrounded gap G = d*r*(V-U).
For y <= z, G < r-d*r guarantees rejection and G > -d guarantees acceptance
by the extreme possible fractional parts. Between these limits z is either
y-1 or y. Equality can have two such intervals, one on each side of G=0.

Translate x to the start of each interval. A whole interval now costs one
prefix per participating line, even when it sits deep inside a long job.
There are at most four such band calls and one background charge for equality.
"""

from math import gcd
from operator import lt, le, eq, ne, ge, gt

_TEST = {"<": lt, "<=": le, "==": eq, "!=": ne, ">=": ge, ">": gt}
_ZERO = (0,) * 10


def _reduced(a, b, d, n):
    # Dividing slope and divisor by their gcd permits flooring the
    # intercept first, including negative offsets.
    g = gcd(a, d)
    if g > 1:
        a, b, d = a//g, b//g, d//g
    if d >= n:
        # Adjacent increments differ by at most one. If their average
        # is integral the entire finite schedule is exactly affine.
        start = b//d
        step, rem = divmod((a*(n-1)+b)//d-start, n-1)
        if not rem:
            return step, start, 1
    return a, b, d


def _point(x, y, c):
    k, b, a, e, f, g, h, i, j, yyy = c
    return k + x*(b+x*(e+x*h)) + y*(a+x*(f+x*i)+y*(g+x*j+y*yyy))


def _tiny(lo, hi, a, b, d, p, q, r, yes, no, test):
    value = 0
    for x in range(lo, hi):
        y = (a*x+b)//d
        value += _point(x, y, yes if test(y, (p*x+q)//r) else no)
    return value


def _shift(c, k):
    """Return coefficients of c(x+k,y)."""
    s, x, y, u, v, w, h, i, j, yyy = c
    return (s+k*(x+k*(u+k*h)), x+k*(2*u+3*k*h), y+k*(v+k*i),
            u+3*k*h, v+2*k*i, w+k*j, h, i, j, yyy)


def _plain(lo, hi, a, b, d, c, cubic):
    if lo >= hi or c == _ZERO:
        return 0
    if hi == lo+1:
        return _point(lo, (a*lo+b)//d, c)
    if lo:
        b += a*lo
        c = _shift(c, lo)
    return cubic(hi-lo, a, b, d, c)


def _diff(c, e):
    return (c[0]-e[0], c[1]-e[1], c[2]-e[2], c[3]-e[3], c[4]-e[4],
            c[5]-e[5], c[6]-e[6], c[7]-e[7], c[8]-e[8], c[9]-e[9])


def _band(lo, hi, a, b, d, p, q, r, yes, no, cubic, fourth):
    """Here z is y or y-1. Only a tie earns yes."""
    n = hi-lo
    if n <= 8:
        return _tiny(lo, hi, a, b, d, p, q, r, yes, no, le) if n else 0
    if lo:
        b += a*lo
        q += p*lo
        if yes != _ZERO:
            yes = _shift(yes, lo)
        if no != _ZERO:
            no = _shift(no, lo)

    # Let F(t)-F(t-1) = 12*(yes-no)(x,t), including at negative t.
    # Both outcomes are then given by F(z) + 12*yes(x,y) - F(y).
    s, x, y, u, v, w, h, i, j, yyy = _diff(yes, no)
    t0, t1 = 12*s+6*y+2*w, 12*x+6*v+2*j
    t2, t3, t4, t5 = 6*y+6*w+3*yyy, 12*u+6*i, 6*v+6*j, 4*w+6*yyy
    f = (0, 0, t0, 0, t1, t2, 0, t3, t4, t5)
    if yes == _ZERO or no == _ZERO:
        # In the latter case 12*yes - F(y) simplifies to -F(y-1).
        if no == _ZERO:
            b -= d
        g = f
    else:
        g = (-12*yes[0], -12*yes[1], t0-12*yes[2], -12*yes[3],
             t1-12*yes[4], t2-12*yes[5], -12*yes[6], t3-12*yes[7],
             t4-12*yes[8], t5-12*yes[9])
    if h or i or j or yyy:
        tail = (0, 12*h, 6*i, 4*j, 3*yyy)
        return (fourth(n, p, q, r, f+tail, cubic)
                - fourth(n, a, b, d, g+tail, cubic)) // 12
    return (cubic(n, p, q, r, f) - cubic(n, a, b, d, g)) // 12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    (a, b, d), (p, q, r) = left, right
    if n == 1:
        y = b//d
        c = yes if _TEST[rel](y, q//r) else no
        return c[0]+y*(c[2]+y*(c[5]+y*c[9]))
    if n <= 4:
        return _tiny(0, n, a, b, d, p, q, r, yes, no, _TEST[rel])
    if yes == no:
        return _plain(0, n, a, b, d, yes, cubic)
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        q -= r
    equal = rel in ("==", "!=")

    a, b, d = _reduced(a, b, d, n)
    p, q, r = _reduced(p, q, r, n)

    drift = p*d - a*r
    if not drift:
        # Equal reduced slopes give a permutation of residues modulo d.
        if equal and q > b:
            yes, no, q = no, yes, q-d
        gap = b-q
        if gap <= 0 or gap >= d:
            return _plain(0, n, a, b, d, yes if gap <= 0 else no, cubic)
        if n % d == 0 and yes[1:] == no[1:]:
            return _plain(0, n, a, b, d, no, cubic) + (n//d)*(d-gap)*(yes[0]-no[0])
        if gap == 1 or gap == d-1:
            # Only one exceptional residue. Substitute x=x0+d*k and
            # y=y0+a*k there, so one ordinary cubic covers every exception.
            if gap == 1:
                yes, no, gap = no, yes, 0
            value = _plain(0, n, a, b, d, no, cubic)
            x = (gap-b)*pow(a, -1, d) % d
            if x >= n:
                return value
            y = (a*x+b)//d
            delta = _diff(yes, no)
            if x+d >= n:
                return value + _point(x, y, delta)
            k, u, v, e, f, w, h, i, j, yyy = _shift(delta, x)
            c = (k, u*d, v, e*d*d, f*d, w, h*d*d*d, i*d*d, j*d, yyy)
            return value + cubic((n-1-x)//d+1, a, y, 1, c)
        return _band(0, n, a, b, d, p, q, r, yes, no, cubic, fourth)

    # Compute cuts in increasing gap order and map them back to x.
    scale, low = d*r, q*d-b*r
    reverse = drift < 0
    if reverse:
        drift = -drift
        low -= drift*(n-1)
    high = low + drift*(n-1)
    if d == 1 or r == 1:
        # One real line is integral. Equality is a single closed band.
        lo = max(0, (r-scale-low+drift-1)//drift)
        hi = min(n, (scale-d-low)//drift+1) if equal else n
        if lo >= hi:
            return _plain(0, n, a, b, d, no, cubic)
        if hi-lo == n:
            return _plain(0, n, a, b, d, yes, cubic)
        if reverse:
            lo, hi = n-hi, n-lo
        return (_plain(0, n, a, b, d, no, cubic)
                + _plain(lo, hi, a, b, d, _diff(yes, no), cubic))

    if equal and low >= 0:
        yes, no, q = no, yes, q-r
        low, high = low-scale, high-scale
    elif equal and high > 0:
        # Equality straddles the crossing. Charge no once, then add only
        # the tie premium on either side. On the upper side compare to z-1.
        lo = max(0, (r-scale-low+drift-1)//drift)
        mid = (drift-1-low)//drift
        hi = min(n, (scale-d-low)//drift+1)
        l1, h1, l2, h2 = (n-mid, n-lo, n-hi, n-mid) if reverse else (lo, mid, mid, hi)
        if lo == 0 and hi == n:
            # No exterior to charge. Absorb both rates into the two bands.
            return (_band(l1, h1, a, b, d, p, q, r, yes, no, cubic, fourth)
                    + _band(l2, h2, a, b, d, p, q-r, r, no, yes, cubic, fourth))
        delta = _diff(yes, no)
        return (_plain(0, n, a, b, d, no, cubic)
                + _band(l1, h1, a, b, d, p, q, r, delta, _ZERO, cubic, fourth)
                + _band(l2, h2, a, b, d, p, q-r, r, _ZERO, delta, cubic, fourth))

    if low > -d or high < r-scale:
        return _plain(0, n, a, b, d, yes if low > -d else no, cubic)
    lo = max(0, (r-scale-low+drift-1)//drift)
    hi = min(n, (-d-low)//drift+1)
    if reverse:
        lo, hi, first, last = n-hi, n-lo, yes, no
    else:
        first, last = no, yes
    return (_plain(0, lo, a, b, d, first, cubic)
            + _band(lo, hi, a, b, d, p, q, r, yes, no, cubic, fourth)
            + _plain(hi, n, a, b, d, last, cubic))
