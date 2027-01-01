"""Ordered three-card displays for the two print lists.

The generated cost is 3xy(x+y-2), symmetric in the two processes.
Double all sums until the final division. The prefix through y=t at
fixed x is F(x,t) = x*t*(t+1)*(3*x+2*t-5). It vanishes at t=-1 and 0.
A column contributes F at the last included count less F at the last
excluded count. On the real projection those counts coincide whenever
a column contains no integer. Columns and rows at zero contribute zero.

The eight policies are in generator order. Their slopes have a fixed
order, even as the mask resolution varies. Only storage needs a floor
callback. For the two small rational slopes, exchange x and y to put
the same edge on an integer slope and use symmetry of the display count.
All direct loops have at most five iterations.
"""


def _box(x, y):
    # Sum of F over columns 1 through x at a constant height y.
    return x*(x+1)*y*(y+1)*(x+y-2)


def _edge(lo, hi, a, b):
    """Sum F(x, a*x+b) on an inclusive interval."""
    if lo > hi:
        return 0
    if hi-lo < 3:
        value = 0
        for x in range(lo, hi+1):
            t = a*x+b
            value += x*t*(t+1)*(3*x+2*t-5)
        return value

    # Sums of x through x^4. The polynomial after removing x is
    # (p+q*x+r*x^2) * ((2*b-5)+(3+2*a)*x).
    left, right = lo*(lo-1), hi*(hi+1)
    u, v = left*(2*lo-1), right*(2*hi+1)
    s1, s2 = (right-left)//2, (v-u)//6
    s3 = s1*(left+right)//2
    s4 = (v*(3*right-1)-u*(3*left-1))//30
    p, q, r = b*(b+1), a*(2*b+1), a*a
    return ((2*b-5)*(p*s1+q*s2+r*s3)
            + (3+2*a)*(p*s2+q*s3+r*s4))


def solve(width, height, rules, c, cubic, fourth):
    """Count all qualified print runs with a mixed display."""
    if width < 2 or height < 2:
        return 0
    catalog, limit, screen, digital, tray, spot, color, images = rules
    m, M = -catalog[2], limit[2]
    a, b, T = -screen[2], -digital[2], tray[2]
    d, e = spot[2], color[2]
    A, B, R = images
    C = height-1

    # Lower bounds on y are a-3x, m-x, (b-x)/3, 0, (x-d)/2.
    # Upper bounds are 2x+e, C, (R-Ax)/B, M-x, T-3x.
    # Project by comparing each lower bound with each upper bound.
    # For P = smaller list size, a,b,m <= P <= C,M,R/B and A < B.
    # In particular 68 percent of (A+B) exceeds B for every mask.
    # The limits from (x-d)/2 keep all decreasing upper bounds
    # nonnegative since d <= M,T/3,R/A. Up to x=P the catalog and
    # storage caps are at least P-x. Beyond P all decreasing lower
    # bounds have reached zero or less. Thus we need only compare
    # those lower bounds with 2x+e and T-3x, where T >= a.
    lo = max(1, (a-e+4)//5, (m-e+2)//3, (b-3*e+6)//7)
    hi = min(width-1, 2*C+d, (2*M+d)//3, (2*T+d)//7,
             (2*R+B*d)//(2*A+B), (T-m)//2, (3*T-b)//8)
    if lo > hi:
        return 0
    if hi-lo < 5:
        total = 0
        for x in range(lo, hi+1):
            t = min(2*x+e, C, (R-A*x)//B, M-x, T-3*x)
            s = max(-1, a-3*x-1, m-x-1, (b-x-1)//3, (x-d-1)//2)
            total += x*(t*(t+1)*(3*x+2*t-5)-s*(s+1)*(3*x+2*s-5))
        return total//2

    # Walk the upper edges in order of decreasing slope. Each end is
    # the last x where this edge is no higher than every later edge.
    total = 0
    start = lo
    end = min(hi, (C-e)//2, (R-B*e)//(2*B+A), (M-e)//3, (T-e)//5)
    if start <= end:
        total = _edge(start, end, 2, e)
        start = end+1
    if start <= hi and R-A*start >= B*C:
        end = min(hi, (R-B*C)//A, M-C, (T-C)//3)
        if start <= end:
            total += _box(end, C)-_box(start-1, C)
            start = end+1
    if start <= hi:
        end = min(hi, (B*M-R)//(B-A), (B*T-R)//(3*B-A))
        if start <= end:
            if end-start < 5:
                for x in range(start, end+1):
                    t = (R-A*x)//B
                    total += x*t*(t+1)*(3*x+2*t-5)
            else:
                # Translate x = start+i in F(x,t). One interval call.
                z = 3*start
                weights = (0, 0, start*(z-5), 0, 2*z-5, start*(z-3),
                           0, 3, 2*z-3, 2*start, 0, 0, 3, 2, 0)
                total += fourth(end-start+1, -A, R-A*start, B, weights)
            start = end+1
    if start <= hi:
        end = min(hi, (T-M)//2)
        if start <= end:
            total += _edge(start, end, -1, M)
            start = end+1
        if start <= hi:
            total += _edge(start, hi, -3, T)

    # The lower edges run in increasing slope order. Both stand minima
    # are between m and 2m. Thus the first possible switch from a-3x
    # is to m-x, at x=(a-m)/2. Subtract only strictly smaller y.
    end = min(hi, (a-m)//2)
    if lo <= end:
        total -= _edge(lo, end, -3, a-1)
        lo = end+1
    if lo <= hi:
        end = min(hi, (3*m-b)//2, (2*m+d)//3)
        if lo <= end:
            total -= _edge(lo, end, -1, m-1)
            lo = end+1
    if lo <= hi:
        end = min(hi, b, (2*b+3*d)//5)
        if lo <= end:
            # Exclude x+3y <= b-1. Up to row low every column is
            # excluded. From low+1 to high the right end is b-1-3y.
            low, high = (b-1-end)//3, (b-1-lo)//3
            total -= (_box(end, low)-_box(lo-1, high)
                      + _edge(low+1, high, -3, b-1))
            lo = end+1

    # The zero edge needs no correction. For x-2y > d the excluded
    # strip instead starts at column 2y+d+1 after the full rows.
    lo = max(lo, d+1)
    if lo <= hi:
        low, high = (lo-d-1)//2, (hi-d-1)//2
        total -= (_box(hi, high)-_box(lo-1, low)
                  - _edge(low+1, high, 2, d))
    return total//2
