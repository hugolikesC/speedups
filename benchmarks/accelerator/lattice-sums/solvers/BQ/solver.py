"""Partition a signed affine gap once and evaluate each interval locally.

Normalize the drift to increasing order. The two outside intervals use
a single charge each. The middle can switch at every index, but it takes
at most two strips. Each strip needs only two sums, including its base
charge. Changing the origin avoids subtracting two prefixes per sum.
The two-strip case shares one outside charge. Thus at most five callback
calls are needed, regardless of the joint period.
"""


def _at(x, y, c):
    return (c[0] + x*(c[1] + x*(c[3] + x*c[6]))
            + y*(c[2] + x*(c[4] + x*c[7]) + y*(c[5] + x*c[8] + y*c[9])))


def _shift(c, t):
    # Substitute x=t+i, keeping y in the original units.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (s + t*(x + t*(xx + t*xxx)), x + t*(2*xx + 3*t*xxx),
            y + t*(xy + t*xxy), xx + 3*t*xxx, xy + 2*t*xxy,
            yy + t*xyy, xxx, xxy, xyy, yyy)


def _plain(start, length, a, b, d, c, cubic):
    if c == (0,)*10:
        return 0
    if start:
        b += start*a
        if length == 1:
            return _at(start, b//d, c)
        c = _shift(c, start)
    return cubic(length, a, b, d, c)


def _linearize(line, n):
    # The residual rises from fraction by rem each step. If it crosses
    # no multiple of d, or crosses one on every step, the floor is affine.
    a, b, d = line
    slope, rem = divmod(a, d)
    base, fraction = divmod(b, d)
    if fraction + rem*(n-1) < d:
        return slope, base, 1
    if fraction >= (d-rem)*(n-1):
        return slope+1, base, 1
    return line


def _strip(start, length, a, b, d, p, q, r, sign, tie, apart, cubic, fourth):
    # z-y is either zero or sign. Form F with
    # F(x,y+sign)-F(x,y) = 12*sign*(apart-tie)(x,y).
    # This polynomial identity also holds at negative levels. Its left
    # evaluation absorbs the tie charge, saving a separate cubic sum.
    if length == 1:
        y = (a*start+b)//d
        return _at(start, y, tie if y == (p*start+q)//r else apart)
    if start:
        b += start*a
        q += start*p
        tie = _shift(tie, start)
        apart = _shift(apart, start)

    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = tie
    u = apart[2] - y
    v = apart[4] - xy
    w = apart[5] - yy
    h = apart[6] - xxx
    i = apart[7] - xxy
    j = apart[8] - xyy
    k = apart[9] - yyy
    m = 6*sign
    scale = 2*m
    f2 = 12*(apart[0]-s) - m*u + 2*w
    f4 = 12*(apart[1]-x) - m*v + 2*j
    f5 = 6*u - m*w + 3*k
    f7 = 12*(apart[3]-xx) - m*i
    f8 = 6*v - m*j
    f9 = 4*w - m*k
    if a == p and d == r and (q-b == a or b-q == a):
        # For a one-step lead or lag, z(t) = y(t+step). Reindex its
        # sum. F(t-step,y)-F(t,y) is cubic, even for quartic F. Only
        # the two unmatched endpoints remain to be evaluated separately.
        step = 1 if q-b == a else -1
        combined = (scale*s, scale*x, scale*y + f7 - step*(f4 + 12*h),
                    scale*xx, scale*xy + 36*h - 2*step*f7,
                    scale*yy + 6*i - step*f8, scale*xxx,
                    scale*xxy - 36*step*h, scale*xyy - 12*step*i,
                    scale*yyy - 4*step*j)

        first = -1 if step == 1 else 0
        ends = 0
        for t in (first, first+length):
            z = (p*t + q)//r
            edge = z*(f2 + t*(f4 + t*(f7 + t*12*h))
                      + z*(f5 + t*(f8 + t*6*i) + z*(f9 + t*4*j + z*3*k)))
            ends = edge - ends
        base = cubic(length, a, b, d, combined) if any(combined) else 0
        return (base + step*ends) // scale
    left = (scale*s, scale*x, scale*y-f2, scale*xx, scale*xy-f4,
            scale*yy-f5, scale*xxx, scale*xxy-f7, scale*xyy-f8, scale*yyy-f9)
    right = (0, 0, f2, 0, f4, f5, 0, f7, f8, f9)
    if h or i or j or k:
        left += (0, -12*h, -6*i, -4*j, -3*k)
        right += (0, 12*h, 6*i, 4*j, 3*k)
        return (fourth(length, a, b, d, left, cubic)
                + fourth(length, p, q, r, right, cubic)) // scale
    return (cubic(length, a, b, d, left) + cubic(length, p, q, r, right)) // scale


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    if yes == no:
        return _plain(0, n, a, b, d, yes, cubic)
    p, q, r = right
    # Charges in order of the sign of z-y.
    low = yes if rel in (">", ">=", "!=") else no
    high = yes if rel in ("<", "<=", "!=") else no
    tie = yes if rel in ("<=", "==", ">=") else no
    if n == 1:
        y, z = b//d, q//r
        c = low if z < y else high if z > y else tie
        return c[0] + y*(c[2] + y*(c[5] + y*c[9]))
    if n <= 3:
        answer = 0
        for x in range(n):
            y, z = (a*x+b)//d, (p*x+q)//r
            answer += _at(x, y, low if z < y else high if z > y else tie)
        return answer

    # Remove constant fractional parts. An integral line eliminates both
    # ambiguous strips because its rounding error is exactly zero.
    if d != 1 and (d >= n or not a % d):
        a, b, d = _linearize(left, n)
    if r != 1 and (r >= n or not p % r):
        p, q, r = _linearize(right, n)

    # G = step*x + first = dr(z-y) + d*right_remainder - r*left_remainder.
    # Ties require r-dr <= G <= dr-d. Negative differences require G <= -d,
    # positive ones G >= r. Cancel the common factor for equal denominators.
    if d == r:
        step, first, size = p-a, q-b, d
        neg = pos = 1
    else:
        step, first, size = p*d-a*r, q*d-b*r, d*r
        neg, pos = d, r
    direction = 1
    if step < 0:
        direction = -1
        step, first = -step, -first
        low, high = high, low
        neg, pos = pos, neg
    last = first + step*(n-1)

    # When ties use an outside charge, that whole side is deterministic.
    lower = pos if low is tie else pos-size
    upper = 1-neg if high is tie else size-neg+1
    if first >= upper:
        return _plain(0, n, a, b, d, high, cubic)
    if last < lower:
        return _plain(0, n, a, b, d, low, cubic)
    if first > -neg and last < pos:
        return _plain(0, n, a, b, d, tie, cubic)
    # A constant gap can reach neither division.
    lo = 0 if first >= lower else (lower-1-first)//step + 1
    hi = n if last < upper else (upper-1-first)//step + 1

    result = 0
    if low is high and (lo or hi < n):
        # Equality and its complement share one charge on both ends.
        result = _plain(0, n, a, b, d, low, cubic)
        if lo == hi:
            return result
        tie = tuple(u-v for u, v in zip(tie, low))
        low = high = (0,)*10
    else:
        if lo:
            result = _plain(0, lo, a, b, d, low, cubic)
        if hi < n:
            result += _plain(hi, n-hi, a, b, d, high, cubic)

    if hi-lo <= 3:
        for x in range(lo, hi):
            y = (a*x+b)//d
            gap = direction*((p*x+q)//r - y)
            c = low if gap < 0 else high if gap > 0 else tie
            result += _at(x, y, c)
        return result

    # Here |G| < size, so the real values differ by less than one.
    # Their floors are equal or adjacent in the order given by G.
    # A zero difference works in either strip. If the whole middle
    # interval consists of forced ties, no primitive is needed at all.
    below = first + step*lo <= -neg
    above = first + step*(hi-1) >= pos
    if not below and not above:
        return result + _plain(lo, hi-lo, a, b, d, tie, cubic)
    if below:
        cut = -(first//step) if above else hi
        result += _strip(lo, cut-lo, a, b, d, p, q, r, -direction,
                         tie, low, cubic, fourth)
        lo = cut
    if above:
        result += _strip(lo, hi-lo, a, b, d, p, q, r, direction,
                         tie, high, cubic, fourth)
    return result
