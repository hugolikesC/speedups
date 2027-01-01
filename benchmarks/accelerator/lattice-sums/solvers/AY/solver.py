"""Intersect unit windows to charge a pair of rounded schedules.

For the real lines U,V, equality means the intersection of (U-1,U]
and (V-1,V] contains an integer. Only |V-U| < 1 can contribute.
The overlap is (U-1,V] for V < U and (V-1,U] otherwise.

Within a strip we fold the whole baseline charge into the left endpoint
polynomial. Translating x to each strip's start lets us use a single sum
per endpoint even when a strip starts far from zero.
"""

from math import gcd


def _shift(c, t):
    """Coefficients after replacing x by x+t."""
    if not t:
        return c
    s, u, v, g, h, i, j, k, m, w = c
    return (s+t*(u+t*(g+t*j)), u+t*(2*g+3*t*j), v+t*(h+t*k),
            g+3*t*j, h+2*t*k, i+t*m, j, k, m, w)


def _value(x, y, c):
    s, u, v, g, h, i, j, k, m, w = c
    return s+x*(u+x*(g+x*j)) + y*(v+x*(h+x*k)+y*(i+x*m+y*w))


def _tiny(lo, hi, left, right, match, yes, no):
    a, b, d = left
    p, q, r = right
    ans = 0
    for x in range(lo, hi):
        y = (a*x+b)//d
        z = (p*x+q)//r
        take = (y == z) if match else (y <= z)
        ans += _value(x, y, yes if take else no)
    return ans


def _fixed(lo, hi, left, c, cubic):
    n = hi-lo
    if not n or not any(c):
        return 0
    a, b, d = left
    b += lo*a
    if n == 1:
        return _value(lo, b//d, c)
    c = _shift(c, lo)
    if not (c[2] or c[4] or c[5] or c[7] or c[8] or c[9]):
        t = n*(n-1)//2
        return c[0]*n + t*(c[1]+t*c[6]) + c[3]*t*(2*n-1)//3
    return cubic(n, a, b, d, c)


def _band(lo, hi, left, right, same, lower, cubic, fourth):
    """Here z = y or y-1. Use 'same' at equality, 'lower' otherwise."""
    n = hi-lo
    if n <= 8:
        return _tiny(lo, hi, left, right, True, same, lower)
    a, b, d = left
    p, q, r = right
    b += lo*a
    q += lo*p
    same = _shift(same, lo)
    lower = _shift(lower, lo)

    # F(t) - F(t-1) = 12*(same(t)-lower(t)) at every signed t.
    # In either case 12*charge = 12*same(y) - F(y) + F(z).
    s, u, v, g, h, i, j, k, m, w = (e-f for e, f in zip(same, lower))
    f = (0, 0, 12*s+6*v+2*i, 0, 12*u+6*h+2*m, 6*v+6*i+3*w,
         0, 12*g+6*k, 6*h+6*m, 4*i+6*w)
    t = tuple(12*e-fx for e, fx in zip(same, f))
    if j or k or m or w:
        f += (0, 12*j, 6*k, 4*m, 3*w)
        t += (0, -12*j, -6*k, -4*m, -3*w)
        value = fourth(n, a, b, d, t, cubic) + fourth(n, p, q, r, f, cubic)
    else:
        value = cubic(n, p, q, r, f)
        if any(t):
            value += cubic(n, a, b, d, t)
    return value//12


def _straight(n, a, b, d):
    """An integer line fits if the endpoint residuals lie in [0,d)."""
    step, rem = divmod(a, d)
    if not rem:
        return step, b//d
    if n <= d:
        start, phase = divmod(b, d)
        if phase + (n-1)*rem < d:
            return step, start
        if phase >= (n-1)*(d-rem):
            return step+1, start
    return None


def _rare(n, left, right, yes, no, cubic):
    """Equal rates visit each remainder once per reduced period."""
    a, b, d = left
    _, q, r = right
    common = gcd(a, d)
    period, step = d//common, a//common
    # Reducing to a common denominator floors each scaled intercept.
    # A negative shift loses equality on a prefix of the remainders,
    # a positive one on a suffix. Use the shorter set or its complement.
    diff = q//(r//period) - b//common
    size, prefix = abs(diff), diff < 0
    if 2*size > period:
        size, prefix, yes, no = period-size, not prefix, no, yes
    if size > 3:
        return None
    ans = _fixed(0, n, left, yes, cubic)
    if size:
        stride = pow(step, -1, period)
        x = ((0 if prefix else period-size) - b//common)*stride % period
        delta = tuple(e-f for e, f in zip(no, yes))
        for _ in range(size):
            if x < n:
                # At x + period*i the floor increases by step*i.
                s, u, v, g, h, i, j, k, m, w = _shift(delta, x)
                t = period
                c = (s, u*t, v, g*t*t, h*t, i, j*t*t*t, k*t*t, m*t, w)
                ans += cubic((n-1-x)//t+1, step, (a*x+b)//d, 1, c)
            x = (x+stride) % period
    return ans


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    if yes == no:
        return _fixed(0, n, left, yes, cubic)
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    match = rel in ("==", "!=")
    a, b, d = left
    p, q, r = right
    if rel in ("<", ">="):
        q -= r
        right = p, q, r
    # Only y == z and y <= z remain.
    if n <= 8:
        return _tiny(0, n, left, right, match, yes, no)

    # Whenever either rounded line is affine, z-y itself is a single
    # floor. Its sign and zeros are then decided without a primitive.
    exact = _straight(n, a, b, d)
    if exact:
        k, h = exact
        A, B, D = p-k*r, q-h*r, r
    else:
        exact = _straight(n, p, q, r)
        if exact:
            k, h = exact
            A, B, D = k*d-a, h*d-b+d-1, d
        else:
            # Otherwise (A*x+B)/D is the unrounded difference V-U.
            A, B, D = p*d-a*r, q*d-b*r, d*r

    if not A:
        ambiguous = -D < B < 0 or (match and 0 < B < D)
        if exact or not ambiguous:
            take = B >= 0 and (not match or B < D)
            return _fixed(0, n, left, yes if take else no, cubic)
        rare = _rare(n, left, right, yes, no, cubic)
        if rare is not None:
            return rare
        if B > 0:
            right, yes, no = (p, q-r, r), no, yes
        return _band(0, n, left, right, yes, no, cubic, fourth)

    def cut(t):
        # First A*x+B >= t when increasing, first < t when decreasing.
        i = (t-B-1)//A+1 if A > 0 else (B-t)//(-A)+1
        return 0 if i < 0 else n if i > n else i

    mid = cut(0)
    low = mid if exact else cut(1-D)
    high = cut(D) if match else mid
    before, after = no, (no if match else yes)
    if A > 0:
        lo, hi = low, high
        neg, pos = (lo, mid), (mid, hi)
    else:
        lo, hi = high, low
        before, after = after, before
        pos, neg = (lo, mid), (mid, hi)

    if match and lo == hi:
        return _fixed(0, n, left, no, cubic)
    if match and lo and hi < n and any(no):
        # One full baseline replaces two disjoint exterior sums.
        answer = _fixed(0, n, left, no, cubic)
        yes = tuple(e-f for e, f in zip(yes, no))
        no = (0,)*10
    else:
        answer = _fixed(0, lo, left, before, cubic)
        answer += _fixed(hi, n, left, after, cubic)
    if neg[0] < neg[1]:
        answer += _band(*neg, left, right, yes, no, cubic, fourth)
    if pos[0] < pos[1]:
        if exact:
            answer += _fixed(*pos, left, yes, cubic)
        else:
            # z >= y here. Subtract one from z and exchange the roles.
            answer += _band(*pos, left, (p, q-r, r), no, yes, cubic, fourth)
    return answer
