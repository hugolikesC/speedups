"""Pair two floor schedules by splitting their real gap at -1, 0 and 1.

Each uncertain interval is oriented so z is either y or y-1. Let A be
the charge at equality, B otherwise, and D=A-B. For a discrete primitive
F(t)-F(t-1)=D(t) the exact charge is A(y)-F(y)+F(z), with x implicit.
Merge A into the left sum. A quartic callback can be avoided whenever
D has degree at most two. Translation in x makes each interval a single
prefix per line. There are at most two uncertain and two constant-choice
intervals, regardless of the period or the number of changes of rule.
"""

from math import gcd


def _shift(c, k):
    """Substitute x+k in a cubic."""
    s, x, y, xx, xy, yy, u, v, w, t = c
    return (s + k*(x + k*(xx + k*u)), x + k*(2*xx + 3*k*u),
            y + k*(xy + k*v), xx + 3*k*u, xy + 2*k*v, yy + k*w, u, v, w, t)


def _value(c, x, y):
    return (c[0] + x*(c[1] + x*(c[3] + x*c[6]))
            + y*(c[2] + x*(c[4] + x*c[7]) + y*(c[5] + x*c[8] + y*c[9])))


def _edge(f, x, y):
    return y * (f[2] + x*(f[4] + x*(f[7] + x*f[11]))
                + y*(f[5] + x*(f[8] + x*f[12]) + y*(f[9] + x*f[13] + y*f[14])))


def _both(n, a, b, d, p, q, r, A, B, cubic, fourth, step=0):
    s, x, y, xx, xy, yy, u, v, w, t = A
    m, i, j = s-B[0], x-B[1], y-B[2]
    k, l, h = xx-B[3], xy-B[4], yy-B[5]
    U, V, W, T = u-B[6], v-B[7], w-B[8], t-B[9]
    if not step and not (U or V or W or T):
        # The common cubic terms stay on the left. If D depends only
        # on x, F=t*D and the scale factor is one.
        if not (j or l or h):
            left = (s, x, y-m, xx, xy-i, yy, u, v-k, w, t)
            right = (0, 0, m, 0, i, 0, 0, k, 0, 0)
            return cubic(n,a,b,d,left) + cubic(n,p,q,r,right)
        # Six clears the denominators of sums of t and t squared.
        f, g, e = 6*m + 3*j + h, 6*i + 3*l, 3*(j+h)
        left = (6*s, 6*x, 6*y-f, 6*xx, 6*xy-g, 6*yy-e,
                6*u, 6*(v-k), 6*w-3*l, 6*t-2*h)
        right = (0, 0, f, 0, g, e, 0, 6*k, 3*l, 2*h)
        return (cubic(n,a,b,d,left) + cubic(n,p,q,r,right)) // 6

    # With a one-sample displacement, the translated charge F(z)-F(y)
    # telescopes up to an x difference of F, which is at most cubic.
    # Step +/-2 encodes z=y(x+/-1)-1. Use B and the primitive F(t-1)
    # instead, omitting its t-independent part on both sides.
    sign = 6
    if step in (-2, 2):
        step //= 2
        sign = -6
        s, x, y, xx, xy, yy, u, v, w, t = B
    f = 12*m + sign*j + 2*h
    g = 12*i + sign*l + 2*W
    e = 6*j + sign*h + 3*T
    K, L, H = 12*k + sign*V, 6*l + sign*W, 4*h + sign*T
    U, V, W, T = 12*U, 6*V, 4*W, 3*T
    right = (0, 0, f, 0, g, e, 0, K, L, H, 0, U, V, W, T)
    if step:
        # Interior replacement F(x-step,y)-F(x,y), plus the two endpoints.
        left = (12*s, 12*x, 12*y+K-step*(g+U), 12*xx, 12*xy+3*U-2*step*K,
                12*yy+V-step*L, 12*u, 12*v-3*step*U, 12*w-2*step*V, 12*t-step*W)
        if step > 0:
            ends = _edge(right,n-1,(a*n+b)//d) - _edge(right,-1,b//d)
        else:
            ends = _edge(right,0,(b-a)//d) - _edge(right,n,(a*(n-1)+b)//d)
        return (cubic(n,a,b,d,left) + ends) // 12
    left = (12*s, 12*x, 12*y-f, 12*xx, 12*xy-g, 12*yy-e,
            12*u, 12*v-K, 12*w-L, 12*t-H, 0, -U, -V, -W, -T)
    return (fourth(n,a,b,d,left,cubic) + fourth(n,p,q,r,right,cubic)) // 12


def _fixed(n, a, b, d, c, cubic, start=0):
    if c == (0,)*10:
        return 0
    if start:
        return cubic(n, a, b+a*start, d, _shift(c,start))
    return cubic(n,a,b,d,c)


def _rare(n, a, b, d, residue, rare, common, cubic):
    """One exceptional residue. On it x and y advance by d and a."""
    result = _fixed(n,a,b,d,common,cubic)
    x = (residue-b) * pow(a,-1,d) % d
    if x >= n:
        return result
    y = (a*x+b)//d
    c = tuple(i-j for i,j in zip(rare,common))
    count = (n-1-x)//d + 1
    # The correction is cubic in the occurrence index. Sum its Newton
    # expansion, stopping early for constant, linear and quadratic fees.
    first = _value(c,x,y)
    result += count*first
    if count == 1 or not any(c[1:]):
        return result
    second = _value(c,x+d,y+a)
    pairs = count*(count-1)//2
    result += pairs*(second-first)
    if count == 2 or not any(c[3:]):
        return result
    third = _value(c,x+2*d,y+2*a)
    triples = pairs*(count-2)//3
    result += triples*(third-2*second+first)
    if count > 3 and any(c[6:]):
        last = _value(c,x+3*d,y+3*a)
        result += (triples*(count-3)//4)*(last-3*third+3*second-first)
    return result


def _strip(start, size, a, b, d, p, q, r, A, B, cubic, fourth):
    if size <= 4:
        value = 0
        for x in range(start, start+size):
            y = (a*x+b)//d
            value += _value(A if y == (p*x+q)//r else B, x, y)
        return value
    if start:
        b += a*start
        q += p*start
        A, B = _shift(A,start), _shift(B,start)
    return _both(size,a,b,d,p,q,r,A,B,cubic,fourth)


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    a, b, d = left
    if yes == no:
        return _fixed(n,a,b,d,yes,cubic)
    p, q, r = right
    if rel in (">", ">=", "!="):
        yes, no = no, yes
    if rel in ("<", ">="):
        q -= r
    equal = rel in ("==", "!=")
    # The scaled real gap is slope*x + start. Locate the intervals in
    # order of increasing gap, then map their indices back to original x.
    scale = d*r
    slope, start = p*d-a*r, q*d-b*r
    end = start + slope*(n-1)
    rev = slope < 0
    if rev:
        slope = -slope
        start, end = end, start
    if end <= -scale or (equal and start >= scale):
        return _fixed(n,a,b,d,no,cubic)
    if start >= 0 and (not equal or not end):
        return _fixed(n,a,b,d,yes,cubic)

    if not slope:
        if equal and start > 0:
            # In the upper strip, swapping outcomes and using z-1
            # tests equality by complementing y <= z-1.
            q -= r
            yes, no = no, yes
        if n <= 4:
            return _strip(0,n,a,b,d,p,q,r,yes,no,cubic,fourth)
        # On the reduced common denominator the discarded fractional
        # intercept cannot affect a floor. This can reveal exact ties.
        g = gcd(a,d)
        if g != 1:
            a, b, d = a//g, b//g, d//g
        if d != r:
            q = q*d//r
        gap = q-b
        if not gap or gap == -d:
            return _fixed(n,a,b,d,no if gap else yes,cubic)
        if gap == a:
            step = 1
        elif gap == -a:
            step = -1
        elif gap+d == a:
            step = 2
        elif gap+d == -a:
            step = -2
        # On the reduced grid y exceeds z iff (a*x+b) % d < -gap.
        elif gap == -1:
            return _rare(n,a,b,d,0,no,yes,cubic)
        elif gap == 1-d:
            return _rare(n,a,b,d,d-1,yes,no,cubic)
        else:
            step = 0
        return _both(n,a,b,d,a,q,d,yes,no,cubic,fourth,step)

    # First gap > -1, first gap >= 0, and (for equality) first gap >= 1.
    lo = 0 if start > -scale else (-scale-start)//slope + 1
    mid = 0 if start >= 0 else (n if end < 0 else (-start+slope-1)//slope)
    hi = (n if end < scale else (scale-start+slope-1)//slope) if equal else mid
    result = 0
    if lo:
        result = _fixed(lo,a,b,d,no,cubic,n-lo if rev else 0)
    if lo < mid:
        result += _strip(n-mid if rev else lo,mid-lo,a,b,d,p,q,r,
                         yes,no,cubic,fourth)
    if mid < hi:
        result += _strip(n-hi if rev else mid,hi-mid,a,b,d,p,q-r,r,
                         no,yes,cubic,fourth)
    if hi < n:
        result += _fixed(n-hi,a,b,d,no if equal else yes,cubic,0 if rev else hi)
    return result
