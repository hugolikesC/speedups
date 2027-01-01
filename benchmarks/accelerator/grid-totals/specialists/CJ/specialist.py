"""Total printed ruling length for the tournament score sheet family.

For C=x+1 teams, a layout with R rounds costs
((p+q)*C² + q*C)*R + p*C². Twice the cost of all R from 1 through t
is therefore F(C,t) = C*t*((p+q)*C*t + (3p+q)*C + q*t + q).
Only the two endpoint counts t in each column are needed. Four sloping
edges and a possible horizontal segment cover the two margin bands.
"""

from math import gcd


def _edge(lo, hi, a, b, p, q, period, rise):
    """Sum F(x+1, floor((a*x+b)/q)) on this half-open edge interval."""
    A, B = p+q, 3*p+q
    n = hi-lo
    if n <= 12:
        value = 0
        for x in range(lo, hi):
            C = x+1
            t = (a*x+b)//q
            h = C*t
            value += h*(A*h+B*C+q*t+q)
        return value

    # Every period steps C increases by period and t by rise. The pitch
    # range gives period <= 12. The first extra progressions have one
    # more member than the remaining ones.
    full, extra = divmod(n, period)
    D = period*rise
    slope = 2*(B*period+q*rise)
    value = 0
    for count, start, length in ((full+1, lo, extra),
                                 (full, lo+extra, period-extra)):
        if not length:
            continue
        # Center each progression at its midpoint in doubled coordinates.
        # z=2*i-(count-1) has zero first and third sums. M2 and M4
        # are the sums of z² and z⁴ for i=0..count-1.
        M2 = count*(count*count-1)//3
        M4 = M2*(3*count*count-7)//5
        C = 2*(start+1) + (count-1)*period
        dt = (count-1)*rise
        value += length*M4*A*D*D
        for x in range(start, start+length):
            t = 2*((a*x+b)//q) + dt
            # Four times the product of the original coordinates is
            # H + J*z + D*z². The other factor in 16*F is A times
            # this quadratic plus L + slope*z. Keep only even terms.
            H = C*t
            J = C*rise + period*t
            L = 2*(B*C+q*t+2*q)
            product = A*H
            value += count*H*(product+L)
            value += M2*(J*(A*J+slope) + D*(2*product+L))
            C += 2
    return value // 16


def solve(width, height, rules, c, cubic, fourth):
    if not width or not height:
        return 0
    (p, q, upper), (_, _, neg), (_, _, left), (_, _, right) = rules
    low = -neg
    h = q*(height-1)
    # For X=p*x and Y=q*y the inclusive range of Y is
    # max(0, low-X, X-right) through min(h, upper-X, X+left).
    # Intersect the lower-vs-upper comparisons to project onto x.
    # A real interval without a multiple of q cancels in the subtraction.
    twice = 2*p
    lo = (max(0, -2*left, 2*(low-h), low-left) + twice-1)//twice
    hi = min(width, min(2*upper, 2*(h+right), upper+right)//twice + 1)
    if hi <= lo:
        return 0
    if hi-lo <= 4:
        # A narrow projection needs no subdivision. Factor the difference
        # of the two quadratic prefixes before multiplying by C.
        result = 0
        for x in range(lo, hi):
            X = p*x
            first = (max(0, low-X, X-right)+q-1)//q
            stop = min(h, upper-X, X+left)//q + 1
            C = x+1
            result += C*(stop-first)*(((p+q)*C+q)*(stop+first)+(3*p+q)*C+q)
        return result // 2
    g = gcd(p, q)
    period, rise = q//g, p//g

    # Upper prefix t = floor(Ymax/q)+1. The rising line is active until
    # either the height or the falling line becomes smaller.
    a = min(hi, max(lo, min(2*(h-left), upper-left)//twice + 1))
    b = min(hi, max(a, (upper-h)//p + 1))
    result = 0
    if lo < a:
        result += _edge(lo, a, p, left+q, p, q, period, rise)
    if a < b:
        # C=a+1 through b, all t=height round counts are available
        # before removing the lower prefix.
        start, end = a*(a+1)//2, b*(b+1)//2
        squares = (end*(2*b+1) - start*(2*a+1))//3
        result += height * (((p+q)*height+3*p+q)*squares
                            + q*(height+1)*(end-start))
    if b < hi:
        result += _edge(b, hi, -p, upper+q, p, q, period, -rise)

    # Lower prefix t = ceil(Ymin/q). Its middle segment has t=0.
    a = min(hi, max(lo, min(2*low, low+right)//twice + 1))
    b = min(hi, max(a, right//p + 1))
    if lo < a:
        result -= _edge(lo, a, -p, low+q-1, p, q, period, -rise)
    if b < hi:
        result -= _edge(b, hi, p, q-1-right, p, q, period, rise)
    return result // 2
