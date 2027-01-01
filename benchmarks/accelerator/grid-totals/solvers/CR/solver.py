"""Sum a cubic between two signed lower envelopes.

Every sloping rule caps either y or -y. Take the minimum of each set
of rational caps, U and V. At a given x, y runs from -floor(V) through
floor(U). If U+V < 0 there is no point. Otherwise floor(U)+floor(V)
is at least -1, so subtracting two polynomial prefixes also handles
empty columns inside arbitrarily narrow strips.

U+V is concave. Clip its nonnegative interval once, then integrate
each chain independently. Each active edge needs at most one floor
sum regardless of how many opposite edges it overlaps.
"""

from math import gcd


def _chain(rows, cap, lo, end):
    """Return (first integer x, a, b, d) for successive minima of (ax+b)/d."""
    sentinel = (end, 0, 0, 1)
    if not rows:
        return [(lo, 0, cap, 1), sentinel]
    ordered = []
    need_cap = True
    for u, v, w in rows:
        d = abs(v)
        # Since u*x+v*y is a multiple of g, flooring w/g preserves
        # exactly which grid points satisfy the rule.
        g = gcd(u, d)
        if g > 1:
            u, d, w = u//g, d//g, w//g
        a = -u
        low, high = a*lo + w, a*(end-1) + w
        if a < 0:
            low, high = high, low
        limit = cap*d
        if low >= limit:
            continue
        if high < limit+d:
            # This line rounds to at most cap throughout the interval.
            if len(rows) == 1:
                return [(lo, a, w, d), sentinel]
            need_cap = False
        # Distinct slopes differ by at least 1/10**30 > 2**-100.
        # This integer key orders decreasing slopes exactly. Reduced
        # parallel lines have the same a,d and sort by intercept.
        ordered.append(((u << 100)//d, a, d, w))
    if not ordered:
        return [(lo, 0, cap, 1), sentinel]
    if need_cap:
        ordered.append((0, 0, 1, cap))
    ordered.sort()
    chain = []
    previous = None
    for key, a, d, b in ordered:
        if key == previous:
            continue
        previous = key
        while chain:
            first, p, q, r = chain[-1]
            # First integer where the new line of smaller slope is no higher.
            start = -((q*d-b*r)//(p*d-a*r))
            if start > first:
                break
            chain.pop()
        else:
            start = lo
        if start < end:
            chain.append((start, a, b, d))
    chain.append(sentinel)
    return chain


def _clip(lo, end, upper, lower):
    """Intersect the global half-lines where each active pair sums to >= 0.

    This is necessary since each pair bounds U+V from above, and
    sufficient since a visited pair attains U+V at each remaining x.
    """
    i = j = 0
    while True:
        _, a, b, d = upper[i]
        _, p, q, r = lower[j]
        slope, intercept = a*r+p*d, b*r+q*d
        if slope > 0:
            if intercept < 0:
                lo = max(lo, -(intercept//slope))
        elif slope < 0:
            end = min(end, intercept//(-slope)+1)
        elif intercept < 0:
            return 0, 0
        if lo >= end:
            return 0, 0
        u, v = upper[i+1][0], lower[j+1][0]
        if u >= end and v >= end:
            return lo, end
        if u <= v:
            i += 1
        if v <= u:
            j += 1


def _powers(lo, end):
    """Sums of 1, x, x squared and x cubed over [lo,end)."""
    p = end*(end-1)//2
    q = lo*(lo-1)//2
    return end-lo, p-q, (p*(2*end-1)-q*(2*lo-1))//3, (p-q)*(p+q)


def _rectangle(lo, end, bottom, top, c):
    if not any(c[1:]):
        return (end-lo)*(top-bottom)*c[0]
    n, x, xx, xxx = _powers(lo, end)
    m, y, yy, yyy = _powers(bottom, top)
    return (n*(m*c[0]+y*c[2]+yy*c[5]+yyy*c[9]) + x*(m*c[1]+y*c[4]+yy*c[8])
            + xx*(m*c[3]+y*c[7]) + xxx*m*c[6])


def _primitive(c):
    """F(x,t) = 12 times the sum for 0 <= y < t from sums of powers."""
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy,
            0, 12*xx-6*xxy, 6*xy-6*xyy, 4*yy-6*yyy,
            0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)


def _translate(f, x):
    """Substitute x + local index instead of subtracting two prefixes."""
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = f
    return (0, 0, A+x*(B+x*(C+x*D)), 0, B+x*(2*C+3*x*D), E+x*(F+x*G),
            0, C+3*x*D, F+2*x*G, H+x*I, 0, D, G, I, J)


def _straight(lo, end, a, b, f):
    """Substitute t=a*x+b into F/t and contract with sums of t*x**j."""
    n, x, xx, xxx = _powers(lo, end)
    if not a:
        return b*(n*(f[2]+b*(f[5]+b*(f[9]+b*f[14])))
                  + x*(f[4]+b*(f[8]+b*f[13]))
                  + xx*(f[7]+b*f[12]) + xxx*f[11])
    k0, k1 = f[9]+b*f[14], f[13]+a*f[14]
    p, q, r = f[5]+b*k0, f[8]+a*k0+b*k1, f[12]+a*k1
    u, v = end*(end-1), lo*(lo-1)
    xxxx = (u*(2*end-1)*(3*u-1) - v*(2*lo-1)*(3*v-1))//30
    return ((f[2]+b*p)*(b*n+a*x) + (f[4]+a*p+b*q)*(b*x+a*xx)
            + (f[7]+a*q+b*r)*(b*xx+a*xxx) + (f[11]+a*r)*(b*xxx+a*xxxx))


def _sum(chain, lo, end, upper, f, fourth):
    total = 0
    for i in range(len(chain)-1):
        start, a, b, d = chain[i]
        if start >= end:
            break
        stop = chain[i+1][0]
        if stop <= lo:
            continue
        start, stop = max(start, lo), min(stop, end)
        # Upper prefix ends at floor(U)+1. Lower prefix ends at
        # -floor(V) = floor((-numerator+d-1)/d), including exact ties.
        if upper:
            b += d
        else:
            a, b = -a, d-1-b
        if d > 1:
            n, first = stop-start, b+a*start
            if n == 1:
                a, b, d = 0, first//d, 1
            elif n <= d:
                # An integral slope through both rounded endpoints
                # works throughout. The residual is affine and lies
                # in [0,d) at both ends, hence everywhere in between.
                y = first//d
                u, rem = divmod((first+a*(n-1))//d-y, n-1)
                if not rem:
                    a, b, d = u, y-u*start, 1
            if d > 1:
                total += fourth(n, a, first, d, _translate(f, start) if start else f)
                continue
        if a or b:
            total += _straight(start, stop, a, b, f)
    return total


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo = bottom = 0
    end, top = width, height
    positive, negative = [], []
    for rule in rules:
        u, v, w = rule
        if not v or height == 1:
            if u > 0:
                end = min(end, w//u+1)
            elif u < 0:
                lo = max(lo, -((-w)//u))
            elif w < 0:
                return 0
        elif not u or width == 1:
            if v > 0:
                top = min(top, w//v+1)
            else:
                bottom = max(bottom, -((-w)//v))
        elif v > 0:
            positive.append(rule)
        else:
            negative.append(rule)
    if lo >= end or bottom >= top:
        return 0
    if not positive and not negative:
        return _rectangle(lo, end, bottom, top, c)
    upper = _chain(positive, top-1, lo, end)
    lower = _chain(negative, -bottom, lo, end)
    if len(upper) == len(lower) == 2 and not (upper[0][1] or lower[0][1]):
        return _rectangle(lo, end, bottom, top, c)
    lo, end = _clip(lo, end, upper, lower)
    if lo >= end:
        return 0
    f = _primitive(c)
    total = _sum(upper, lo, end, True, f, fourth)
    if bottom or negative:
        total -= _sum(lower, lo, end, False, f, fourth)
    return total//12
