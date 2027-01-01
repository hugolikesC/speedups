"""Sum a cubic over a rectangular grid clipped by integer half-planes.

Build two lower envelopes, one bounding y above and one bounding -y
above. Project their real overlap onto the integer x axis. Within that
projection the first allowed row never exceeds one past the last row.
The difference of row primitives therefore handles even empty columns
on a thin diagonal. Each active edge is summed over its own interval.
"""


def _chain(edges, cap, lo, hi):
    """Return runs (first x, a, b, d) of the minimum of (a*x+b)/d."""
    flat = lo, 0, cap, 1
    if not edges:
        return [flat]
    if len(edges) == 1:
        a, b, d = edges[0]
        limit = cap*d-b
        first, last = a*lo, a*hi
        if first >= limit and last >= limit:
            return [flat]
        line = lo, a, b, d
        if first <= limit and last <= limit:
            return [line]
        if a > 0:
            return [line, (limit//a+1, 0, cap, 1)]
        return [flat, (limit//a+1, a, b, d)]

    # Slopes decrease as x grows. Distinct slopes differ by at least
    # 1/10**30, so scaling by 2**100 before flooring orders them exactly.
    edges.append((0, cap, 1))
    edges.sort(key=lambda line: (line[0] << 100)//line[2], reverse=True)
    chain = []
    for a, b, d in edges:
        while chain:
            start, p, q, r = chain[-1]
            delta = p*d-a*r
            gap = b*r-q*d
            # New line wins where delta*x >= gap. This comparison also
            # resolves parallel lines without dividing by zero.
            if gap <= delta*start:
                chain.pop()
                continue
            if gap < delta*hi:
                chain.append(((gap-1)//delta + 1, a, b, d))
            break
        else:
            chain.append((lo, a, b, d))
    return chain


def _moments(lo, hi):
    """Sums of powers zero through three on a closed integer interval."""
    top = hi*(hi+1)//2
    bottom = lo*(lo-1)//2
    linear = top-bottom
    return (hi-lo+1, linear, (top*(2*hi+1)-bottom*(2*lo-1))//3,
            linear*(top+bottom))


def _rectangle(x0, x1, y0, y1, c):
    if not any(c[1:]):
        return c[0]*(x1-x0+1)*(y1-y0+1)
    n, x, xx, xxx = _moments(x0, x1)
    m, y, yy, yyy = _moments(y0, y1)
    h, i, j, k, xy, f, u, v, w, t = c
    return (m*(h*n+i*x+k*xx+u*xxx) + y*(j*n+xy*x+v*xx)
            + yy*(f*n+w*x) + yyy*t*n)


def _piece(lo, hi, a, b, d, weights, fourth):
    """Sum the row primitive at t=floor((a*x+b)/d) over lo..hi."""
    if not a and not b:
        return 0
    A, B, C, G, D, E, H, F, I, J = weights
    if lo == hi:
        t = (a*lo+b)//d
        return t*(A+lo*(B+lo*(C+lo*G))
                  + t*(D+lo*(E+lo*H) + t*(F+lo*I+t*J)))
    if d != 1:
        offset = b+a*lo
        first = offset//d
        # Increments have just two consecutive possible values. They
        # are all equal iff the average increment is an integer.
        slope, residue = divmod((a*hi+b)//d-first, hi-lo)
        if residue:
            # Translate x once to avoid subtracting two long prefixes.
            if lo:
                A += lo*(B+lo*(C+lo*G))
                B += lo*(2*C+3*lo*G)
                C += 3*lo*G
                D += lo*(E+lo*H)
                E += 2*lo*H
                F += lo*I
            poly = (0, 0, A, 0, B, D, 0, C, E, F, 0, G, H, I, J)
            return fourth(hi-lo+1, a, offset, d, poly)
        a, b = slope, first-slope*lo

    # For an integral line, substitute t=a*x+b by Horner's rule.
    # The primitive has a factor t, leaving just four other coefficients.
    if not (B or D or C or E or F or G or H or I or J):
        return A*(hi-lo+1)*(2*b+a*(hi+lo))//2
    n, x, xx, xxx = _moments(lo, hi)
    if not a:
        return b*(n*(A+b*(D+b*(F+b*J))) + x*(B+b*(E+b*I))
                  + xx*(C+b*H) + xxx*G)
    p, q = F+b*J, I+a*J
    p0, p1, p2 = D+b*p, E+b*q+a*p, H+a*q
    result = ((A+b*p0)*(b*n+a*x) + (B+a*p0+b*p1)*(b*x+a*xx)
              + (C+a*p1+b*p2)*(b*xx+a*xxx))
    last = G+a*p2
    if last:
        high = hi*(hi+1)
        low = lo*(lo-1)
        fourth_power = (high*(2*hi+1)*(3*high-1) - low*(2*lo-1)*(3*low-1))//30
        result += last*(b*xxx+a*fourth_power)
    return result


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    # Sweep in the direction with more integral slopes. In particular,
    # x + k*y <= w then has a straight edge even for very large k.
    balance = 0
    for u, v, _ in rules:
        if u and v:
            balance += (v % u == 0) - (u % v == 0)
    transpose = balance > 0
    if transpose:
        width, height = height, width
        c = (c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6])
    lo, hi, top, bottom = 0, width-1, height-1, 0
    upper, lower = [], []
    for u, v, w in rules:
        if transpose:
            u, v = v, u
        if not v:
            if u > 0:
                hi = min(hi, w//u)
            elif u < 0:
                lo = max(lo, -(w//-u))
            elif w < 0:
                return 0
        elif not u:
            if v > 0:
                top = min(top, w//v)
            else:
                bottom = min(bottom, w//-v)
        else:
            chain = upper if v > 0 else lower
            den = abs(v)
            # An integral slope lets us round the intercept only once.
            if den > 1 and u % den == 0:
                chain.append((-u//den, w//den, 1))
            else:
                chain.append((-u, w, den))
    if lo > hi or -bottom > top:
        return 0
    if not upper and not lower:
        return _rectangle(lo, hi, -bottom, top, c)

    upper = _chain(upper, top, lo, hi)
    lower = _chain(lower, bottom, lo, hi)
    if len(upper) == len(lower) == 1 and not (upper[0][1] or lower[0][1]):
        return _rectangle(lo, hi, -bottom, top, c)
    # Walk the two chains backwards. For any active pair the upper
    # bounds on y and -y must sum to a nonnegative number. Each pair
    # imposes a global half-line in x. Pairs that are never active
    # together are implied by the smaller bounds that we do visit.
    i, j = len(upper)-1, len(lower)-1
    while True:
        x, a, b, d = upper[i]
        y, p, q, r = lower[j]
        slope, intercept = a*r+p*d, b*r+q*d
        if slope > 0:
            lo = max(lo, -(intercept//slope))
        elif slope < 0:
            hi = min(hi, intercept//-slope)
        elif intercept < 0:
            return 0
        if lo > hi:
            return 0
        if not (i or j):
            break
        if x >= y:
            i -= 1
        if y >= x:
            j -= 1

    # These are the coefficients of 12*sum(P(x,y), 0 <= y < t),
    # grouped by ascending positive power of t, then by power of x.
    h, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    weights = (12*h-6*y+2*yy, 12*x-6*xy+2*xyy, 12*xx-6*xxy, 12*xxx,
               6*y-6*yy+3*yyy, 6*xy-6*xyy, 6*xxy,
               4*yy-6*yyy, 4*xyy, 3*yyy)
    result = 0
    for chain, sign in ((upper, 1), (lower, -1)):
        end = hi
        for start, a, b, d in reversed(chain):
            if start > end:
                continue
            begin = max(lo, start)
            # Upper endpoint is floor(U)+1. Lower is -floor(V),
            # where V bounds -y above. Each is itself a floor.
            if sign > 0:
                result += _piece(begin, end, a, b+d, d, weights, fourth)
            else:
                result -= _piece(begin, end, -a, d-1-b, d, weights, fourth)
            if begin == lo:
                break
            end = begin-1
    return result//12
