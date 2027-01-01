"""A paired floor sum split at the crossing of the unrounded lines.

On each side there are only two possibilities, a strict order or a tie.
Clip the possible residue ranks of the smaller denominator. A thin set
of ranks gives a few arithmetic progressions even when the phase drifts.
For a wide set, sum only the interval where ties are possible by a
discrete primitive. All work outside the supplied sums is bounded by
fixed small cutoffs and logarithmic integer arithmetic.
"""

from math import gcd


def _shift(c, t):
    """Coefficients after substituting x+t for x."""
    if not t:
        return c
    s, x, y, xx, xy, yy, u, v, w, z = c
    return (s+t*(x+t*(xx+t*u)), x+t*(2*xx+3*t*u), y+t*(xy+t*v),
            xx+3*t*u, xy+2*t*v, yy+t*w, u, v, w, z)


def _point(c, x, y):
    s, a, b, u, v, w, f, g, h, j = c
    return s + x*(a+x*(u+x*f)) + y*(b+x*(v+x*g)+y*(w+x*h+y*j))


def _progression(c, x, y, dx, dy, n):
    """Sum a cubic on n successive pairs with fixed increments."""
    if n == 1:
        return _point(c, x, y)
    # Double the coordinates and center them at X,Y. In the expansion
    # of 8*P((X+i*dx)/2,(Y+i*dy)/2), i runs from 1-n to n-1 by twos.
    # Odd powers cancel, and the mean of i^2 is (n^2-1)/3.
    X, Y = 2*x+(n-1)*dx, 2*y+(n-1)*dy
    s, a, b, u, v, w, f, g, h, j = c
    center = (8*s + X*(4*a+X*(2*u+X*f))
              + Y*(4*b+X*(2*v+X*g)+Y*(2*w+X*h+Y*j)))
    second = (dx*dx*(2*u+3*X*f+Y*g) + 2*dx*dy*(v+X*g+Y*h)
              + dy*dy*(2*w+X*h+3*Y*j))
    return n*(3*center+(n*n-1)*second)//24


def _ranks(lo, hi, slope, bias, line, unit, lower, strict, count, adjust, c):
    """Each selected residue can contribute on just one clipped interval."""
    a, b, d = line
    inv = pow(a, -1, d)
    first = 1 if strict else d-count+1
    rate = slope if strict else -slope
    answer = 0
    for rank in range(first, first+count):
        # Strict means slope*x+bias >= unit*rank. For a tie take its
        # integer complement. Intersect that half-line with [lo,hi).
        intercept = bias-unit*rank
        if not strict:
            intercept = -1-intercept
        start, stop = lo, hi
        if rate > 0:
            start = max(lo, -(intercept//rate))
        elif rate < 0:
            stop = min(hi, intercept//(-rate)+1)
        # When rate is zero all selected ranks apply on the entire side.
        residue = d-rank if lower else rank-1
        x = start + ((residue-b)*inv-start) % d
        if x < stop:
            y = (a*x+b)//d + adjust
            answer += _progression(c, x, y, d, a, (stop-1-x)//d+1)
    return answer


def _ties(n, low, high, c, cubic, fourth):
    # The higher floor is either the lower or its successor. A polynomial
    # F with F(t)-F(t-1) = 12*P(x,t) gives the tie charge times 12 as
    # F(low)-F(high-1), also for negative floor values.
    a, b, d = low
    p, q, r = high
    if n <= d or n <= r:
        # Consecutive increments take two adjacent integer values.
        # An integral mean over this window proves they are identical.
        # Against that affine floor a tie is just one linear inequality.
        for (s,t,w), (u,v,h), is_low in ((low,high,True), (high,low,False)):
            if n > w:
                continue
            y = t//w
            step, rem = divmod((s*(n-1)+t)//w-y, n-1)
            if rem:
                continue
            rate, bias = u-h*step, v-h*y
            if is_low:
                rate, bias = -rate, h-1-bias
            lo, hi = 0, n
            if rate > 0:
                lo = max(0, -(bias//rate))
            elif rate < 0:
                hi = min(n, bias//(-rate)+1)
            elif bias < 0:
                return 0
            return _progression(c,lo,y+step*lo,1,step,hi-lo) if lo < hi else 0
    s, x, y, xx, xy, yy, u, v, w, z = c
    f = (0, 0, 12*s+6*y+2*yy, 0, 12*x+6*xy+2*w, 6*(y+yy)+3*z,
         0, 12*xx+6*v, 6*(xy+w), 4*yy+6*z)
    if not (u or v or w or z):
        return (cubic(n,a,b,d,f) - cubic(n,p,q-r,r,f))//12
    f += (0, 12*u, 6*v, 4*w, 3*z)
    return (fourth(n,a,b,d,f,cubic) - fourth(n,p,q-r,r,f,cubic))//12


def solve(n, left, rel, right, yes, no, cubic, fourth):
    if not n:
        return 0
    if yes == no:
        return cubic(n, *left, yes) if any(yes) else 0
    # The active strict direction is y<z on the positive side and y>z
    # on the negative side. Inactive sides always pay the tie quote.
    active, tie = (no, yes) if rel in ("<=", ">=", "==") else (yes, no)
    pos, neg = rel not in (">", "<="), rel not in ("<", ">=")
    a, b, d = left
    p, q, r = right
    if n <= 5:
        ans = 0
        for x in range(n):
            y, z = (a*x+b)//d, (p*x+q)//r
            use = (pos and y < z) or (neg and y > z)
            ans += _point(active if use else tie, x, y)
        return ans

    # A discarded offset fraction cannot move an integer into the next bin.
    g = gcd(a, d)
    h = g if p == a and r == d else gcd(p, r)
    if g > 1:
        a, b, d = a//g, b//g, d//g
    if h > 1:
        p, q, r = p//h, q//h, r//h
    A, B = p*d-a*r, q*d-b*r

    def side(lo, hi, positive, enabled):
        length = hi-lo
        # The gap in units of 1/(d*r) spans at least a lower-line tick
        # for strict order and at most one bin minus an upper tick for a tie.
        slope, offset = (A, B) if positive else (-A, -B)
        near = offset + slope*(lo if slope >= 0 else hi-1)
        far = near + abs(slope)*(length-1)
        first, last = (r, d*(r-1)) if positive else (d, r*(d-1))
        if not enabled or far < first or near > last:
            return (active if enabled and near > last else tie), 0

        # Use the shorter reduced period W. For a lower-line residue u,
        # strict order requires gap >= unit*(W-u). For an upper-line
        # residue u it requires gap >= unit*u+1. Thus the first ranks
        # can be strict and the last ranks can tie, even across drift.
        lower = positive if d <= r else not positive
        width, unit = (d, r) if d <= r else (r, d)
        pad = 0 if lower else unit-1
        crosses, ties = (far+pad)//unit, width-(near+pad)//unit
        strict = crosses < ties and crosses <= 6
        base, extra = (tie, active) if strict else (active, tie)
        delta = tuple(u-v for u,v in zip(extra,base)) if any(base) else extra
        if strict or ties <= 6:
            # Selecting strict ranks implies crosses < width and hence
            # gap < d*r. The floors then differ by exactly one on a hit.
            # On a tie either line gives the original polynomial's y.
            adjust = (-1 if positive else 1) if strict and r < d else 0
            return base, _ranks(lo, hi, slope, offset+pad,
                               (a,b,d) if d <= r else (p,q,r), unit, lower,
                               strict, crosses if strict else ties, adjust, delta)

        # Rebase the interval of possible ties to avoid subtracting prefixes.
        m = length if far <= last else (last-near)//abs(slope)+1
        start = lo if slope >= 0 else hi-m
        if m <= 8:
            ans = 0
            for x in range(start, start+m):
                y = (a*x+b)//d
                if y == (p*x+q)//r:
                    ans += _point(delta, x, y)
            return base, ans
        low, high = (a,b+a*start,d), (p,q+p*start,r)
        if not positive:
            low, high = high, low
        if m == length and not any(tie):
            # A strict hit is itself a tie after shifting the other floor
            # a unit towards y. This saves the entire baseline calculation.
            low, high = ((p,high[1]-r,r),low) if positive else (high,(p,low[1]+r,r))
            base, delta = tie, active
        return base, _ties(m,low,high,_shift(delta,start),cubic,fourth)

    # A*x+B is d*r times the signed separation. Put zero on the positive side.
    if A > 0:
        k, positive = -(B//A), False
    elif A < 0:
        k, positive = B//(-A)+1, True
    else:
        k, positive = n, B >= 0
    if k <= 0:
        k, positive = n, not positive
    elif k > n:
        k = n
    first, ans = side(0,k,positive,pos if positive else neg)
    if k < n:
        second, correction = side(k,n,not positive,neg if positive else pos)
        ans += correction
        if first is second:  # charge one baseline across the crossing
            k = n
        elif any(second):
            ans += cubic(n-k,a,b+a*k,d,_shift(second,k))
    return ans + cubic(k,a,b,d,first) if any(first) else ans
