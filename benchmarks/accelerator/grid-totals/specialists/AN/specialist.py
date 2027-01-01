"""Sum preparation seconds using actual sample counts X=x+1 and Y=y+1.

The staff cost consists of setup, labels on each axis and one fit check
per pair. With t connector counts from 1 through t, twice their total
at X is t*(A + B*X + (C + F*X)*t). The lower, ratio and flat boundaries
have closed forms. Only the two falling capacity limits can need cubic
floor sums, each on one contiguous interval.
"""


def _excluded(n, g, A, B, C, F):
    """Deduct the first floor((X-1)/g) connector counts in each column."""
    groups, tail = divmod(n, g)
    if not groups:
        return 0
    # For a full group j the count is j and the sum of X is
    # g²*j + g*(g+1)/2. The three moments of j end at groups-1.
    first = groups*(groups-1)//2
    second = first*(2*groups-1)//3
    total = (g*(A*first + C*second) + (g*(g+1)//2)*(B*first + F*second)
             + g*g*(B*second + F*first*first))
    if tail:
        sx = tail*(n+groups*g+1)//2
        total += groups*((A+C*groups)*tail + (B+F*groups)*sx)
    return total


def _ratio(n, p, A, B, C, F):
    """Sum the first floor(p*X/2) counts over X=1..n."""
    sx = n*(n+1)//2
    sxx = sx*(2*n+1)//3
    # First use p*X/2 without rounding. Carry four times the primitive.
    value = p*(2*A*sx + (2*B+p*C)*sxx + p*F*sx*sx)
    if p & 1:
        # Replace p*X by p*X-1 at odd X. The first k odd numbers
        # sum to k² and their squares sum to k*(4k²-1)/3.
        k = (n+1)//2
        kk = k*k
        value += ((C-2*A)*k + (F-2*B-2*p*C)*kk
                  - 2*p*F*(k*(4*kk-1)//3))
    return value//4


def _falling(lo, hi, u, v, limit, A, B, C, F, cubic):
    """Sum with t=floor((limit-u*X)/v) for lo < X <= hi."""
    size = hi-lo
    start = lo+1
    offset = limit-u*start
    if size <= 2:
        A += B*start
        C += F*start
        t = offset//v
        value = t*(A+C*t)
        if size == 2:
            t = (offset-u)//v
            value += t*(A+B+(C+F)*t)
        return value
    if v % u == 0:
        # A whole number of panels weighs as much as one connector.
        # Reverse X by writing j = origin-X. The count then becomes
        # floor((j-1)/g), exactly the same groups as the lower bound.
        g, origin = v//u, limit//u+1
        A += B*origin
        C += F*origin
        return (_excluded(origin-start, g, A, -B, C, -F)
                - _excluded(origin-hi-1, g, A, -B, C, -F))
    A += B*start
    C += F*start
    if u % v:
        terms = (0, 0, A, 0, B, C, 0, 0, F, 0)
        return cubic(size, -u, offset, v, terms)
    # Integral slope. Dot the quadratic factor of the primitive with
    # the sums of t, x*t and x²*t in the shifted coordinate x=X-start.
    t, slope = offset//v, -(u//v)
    sx = size*(size-1)//2
    sxx = sx*(2*size-1)//3
    return ((A+C*t)*(size*t + slope*sx)
            + (B+C*slope+F*t)*(t*sx + slope*sxx)
            + F*slope*(t*sxx + slope*sx*sx))


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    g, p = -rules[0][1], -rules[1][0]
    a, b, depth = rules[2]
    u, v, load = rules[3]
    base, panel, connector, _, F = c[:5]
    if width == 1:
        k = min(height, p//2, depth//b+1, load//v+1)
        return k*base + connector*(k*(k-1)//2)
    if height == 1:
        k = min(width, g, depth//a+1, load//u+1)
        return k*base + panel*(k*(k-1)//2)

    # Shift both budgets to include the first samples. All masses are
    # multiples of ten grams, so unused single grams never affect a fit.
    depth += a+b
    u, v, load = u//10, v//10, (load+u+v)//10
    C = connector-F
    B = 2*panel-F
    A = 2*(base-panel)-C

    # The real lower bound X/g is below p*X/2. Intersect it with the
    # three other ceilings. A remaining column without an integer Y
    # has its upper count exactly equal to the number excluded below.
    n = min(width, g*height, g*depth//(g*a+b), g*load//(g*u+v))
    value = -_excluded(n, g, A, B, C, F)

    # Upper slopes are in fixed decreasing order. Panel mass per
    # connector mass is below one, panel depth per connector depth
    # exceeds three. Each ceiling lasts until a later one undercuts it.
    end = min(n, 2*height//p, 2*load//(2*u+p*v), 2*depth//(2*a+p*b))
    value += _ratio(end, p, A, B, C, F)
    if end < n:
        flat = min(n, (load-v*height)//u, (depth-b*height)//a)
        if flat > end:
            sx = (flat-end)*(flat+end+1)//2
            value += height*((A+C*height)*(flat-end) + (B+F*height)*sx)
            end = flat
    if end < n:
        last = min(n, (v*depth-b*load)//(v*a-b*u))
        if last > end:
            value += _falling(end, last, u, v, load, A, B, C, F, cubic)
            end = last
        if end < n:
            value += _falling(end, n, a, b, depth, A, B, C, F, cubic)
    return value//2
