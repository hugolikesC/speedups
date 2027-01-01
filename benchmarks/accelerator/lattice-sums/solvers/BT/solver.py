"""Compare two floors by isolating the narrow intervals that can switch.

An integer affine floor on the requested domain gives exact linear tests
even against a nonintegral line. Detect this both before partitioning and
on shorter ambiguous intervals. Otherwise integrate both possible charges
into two polynomial sums per interval. Callback ranges start locally at 0.
"""


def _linear(n, a, b, d):
    """Return an equivalent integral line when all n floors are affine."""
    if d == 1:
        return a, b, d
    r = a % d
    if not r:
        return a // d, b // d, 1
    if n <= d:
        # After removing the integer slope, steps are 0 or 1. Constant
        # steps occur iff the last residual floor equals 0 or n-1.
        # Among d consecutive steps there are r ones and d-r zeros.
        last = b % d + (n-1)*r
        if last < d:
            return a // d, b // d, 1
        if last >= (n-1)*d:
            return a // d + 1, b // d, 1
    return a, b, d


def _shift(c, s):
    """Coefficients of P(x+s, y)."""
    if not s:
        return c
    a, b, e, f, g, h, i, j, k, m = c
    return (a+s*(b+s*(f+s*i)), b+s*(2*f+3*s*i), e+s*(g+s*j),
            f+3*s*i, g+2*s*j, h+s*k, i, j, k, m)


def _point(x, y, c):
    return (c[0]+x*(c[1]+x*(c[3]+x*c[6]))
            + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9])))


def _charge(lo, hi, line, c, cubic):
    if lo == hi or not any(c):
        return 0
    a, b, d = line
    n = hi-lo
    if n == 1:
        return _point(lo, (a*lo+b)//d, c)
    if d != 1:
        if not lo:
            return cubic(n, a, b, d, c)
        return cubic(n, a, b+a*lo, d, _shift(c, lo))

    # Integral line. Sum directly in original coordinates by taking
    # moments of x, then multiplying adjacent moments by y = b + a*x.
    l, h = lo*(lo-1)//2, hi*(hi-1)//2
    t = h-l
    s = (h*(2*hi-1) - l*(2*lo-1))//3
    u = t*(h+l)
    ans = c[0]*n + c[1]*t + c[3]*s + c[6]*u
    if not a:
        return ans + b*(n*(c[2]+b*(c[5]+b*c[9])) + t*(c[4]+b*c[8]) + s*c[7])
    y, xy, xxy = b*n+a*t, b*t+a*s, b*s+a*u
    ans += c[2]*y + c[4]*xy + c[7]*xxy
    if c[5] or c[8] or c[9]:
        yy, xyy = b*y+a*xy, b*xy+a*xxy
        ans += c[5]*yy + c[8]*xyy + c[9]*(b*yy+a*xyy)
    return ans


def _strip(n, left, right, match, miss, cubic, fourth):
    # Here t=floor(right) is either y or y-1. Construct the backward
    # difference primitive F(x,y)-F(x,y-1) = 12*(match-miss)(x,y).
    # Then 12*match(x,y) - F(x,y) + F(x,t) handles both outcomes,
    # absorbing the base charge into the left sum.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = match
    dy, dxy, dyy = y-miss[2], xy-miss[4], yy-miss[5]
    h, i, j, k = xxx-miss[6], xxy-miss[7], xyy-miss[8], yyy-miss[9]
    u = 12*(s-miss[0]) + 6*dy + 2*dyy
    v = 12*(x-miss[1]) + 6*dxy + 2*j
    w = 6*dy + 6*dyy + 3*k
    p, q, r = 12*(xx-miss[3])+6*i, 6*(dxy+j), 4*dyy+6*k
    high = (0, 0, u, 0, v, w, 0, p, q, r)
    low = (12*s, 12*x, 12*y-u, 12*xx, 12*xy-v, 12*yy-w,
           12*xxx, 12*xxy-p, 12*xyy-q, 12*yyy-r)
    if h or i or j or k:
        high += (0, 12*h, 6*i, 4*j, 3*k)
        low += (0, -12*h, -6*i, -4*j, -3*k)
        return (fourth(n, *left, low, cubic) + fourth(n, *right, high, cubic)) // 12
    return (cubic(n, *left, low) + cubic(n, *right, high)) // 12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    # Normalize to <, <= or ==.
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    strict = rel in ("<", ">=")
    equal = rel in ("==", "!=")
    if n <= 3:
        a, b, d = left
        p, q, r = right
        ans = 0
        for x in range(n):
            y, z = (a*x+b)//d, (p*x+q)//r
            take = y == z if equal else y < z if strict else y <= z
            ans += _point(x, y, yes if take else no)
        return ans
    a, b, d = left = _linear(n, *left)
    if yes == no:
        return _charge(0, n, left, yes, cubic)
    p, q, r = right = _linear(n, *right)

    # G = scale*(right-left) before flooring. Work in increasing order
    # of G, mapping intervals back before summing in original x.
    slope, base, scale = p*d-a*r, q*d-b*r, d*r
    reverse = slope < 0
    if not slope:
        if not base:
            return _charge(0, n, left, no if strict else yes, cubic)
        last = base
    elif reverse:
        last, base = base, base+slope*(n-1)
        slope = -slope
    else:
        last = base + slope*(n-1)
    if last <= -scale or (strict and last <= 0):
        return _charge(0, n, left, no, cubic)
    if base >= scale or (not (strict or equal) and base >= 0):
        return _charge(0, n, left, no if equal else yes, cubic)
    if d != 1 and r != 1:
        # Parallel or slowly drifting schedules can stay in one strip.
        if -scale < base and last < 0:
            return _strip(n, left, right, yes, no, cubic, fourth)
        if 0 < base and last < scale:
            if equal:
                yes, no = no, yes
            return _strip(n, left, (p, q-r, r), yes, no, cubic, fourth)

    def cut(level):
        if level <= base:
            return 0
        if level > last:
            return n
        return (level-base-1)//slope+1

    def charge(l, h, c):
        if reverse:
            l, h = n-h, n-l
        return _charge(l, h, left, c, cubic)

    if d == 1 or r == 1:
        # Integer left gives y<=z iff G>=0. Integer right gives y<=z
        # iff G>-scale. Strict inequality shifts either test by scale.
        threshold = 0 if d == 1 else 1-scale
        lo = cut(threshold+scale if strict else threshold)
        hi = cut(threshold+scale) if equal else n
        if lo == hi:
            return _charge(0, n, left, no, cubic)
        return charge(0, lo, no) + charge(lo, hi, yes) + charge(hi, n, no)

    def band(l, h, shift, match, miss):
        if l == h:
            return 0
        if reverse:
            l, h = n-h, n-l
        count = h-l
        if count <= 3:
            value = 0
            for x in range(l, h):
                y = (a*x+b)//d
                c = match if y == (p*x+q+shift)//r else miss
                value += _point(x, y, c)
            return value
        ll, rr = left, (p, q+shift, r)
        if count < n:
            # A nonaffine schedule can still be affine on the band alone.
            ll = _linear(count, a, b+a*l, d)
            rr = _linear(count, p, q+shift+p*l, r)
            match, miss = _shift(match, l), _shift(miss, l)
            if ll[2] == 1 or rr[2] == 1:
                # The new invocation terminates at the integral test.
                return solve(count, ll, "<=", rr, match, miss, cubic, fourth)
        return _strip(count, ll, rr, match, miss, cubic, fourth)

    # For -scale < G <= 0, z is y-1 or y. For 0 < G < scale,
    # z-1 is y-1 or y, so the same primitive tests strict inequality.
    if equal:
        lo, mid, hi = cut(1-scale), cut(1), cut(scale)
        if lo == hi:
            return _charge(0, n, left, no, cubic)
        return (charge(0, lo, no) + charge(hi, n, no)
                + band(lo, mid, 0, yes, no) + band(mid, hi, -r, no, yes))
    lo, hi = (cut(1), cut(scale)) if strict else (cut(1-scale), cut(0))
    return (charge(0, lo, no) + charge(hi, n, yes)
            + band(lo, hi, -r if strict else 0, yes, no))
