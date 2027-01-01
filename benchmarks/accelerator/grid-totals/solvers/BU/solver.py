"""Endpoint pruning for a cubic sum inside a clipped integer grid.

Take minima of affine functions for the ceiling and for the negated
floor of the region. Trace only exposed lines, starting at the left.
The projected interval is found before rounding the two boundaries.
A separate pass per boundary avoids splitting one at every change of
the other. Translation gives at most one floor sum per sloping piece.

With m lines, each chain takes at most m changes of support and O(m)
live space. Its worst case is quadratic in m. Only the shortcut for
grids at most four cells across visits individual columns or rows.
"""


def _moments(lo, hi):
    """Power sums through cubes on an inclusive interval."""
    n = hi-lo+1
    s = n*(lo+hi)//2
    k = n*lo*hi + n*(n-1)*(2*n-1)//6
    return n, s, k, s*(hi*(hi+1)+lo*(lo-1))//2


def _thin(width, height, rules, c):
    """Clip at most four columns directly, allowing a swap of axes."""
    if height < width:
        width, height = height, width
        rules = [(v, u, w) for u, v, w in rules]
        z, y, x, yy, xy, xx, yyy, xyy, xxy, xxx = c
    else:
        z, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    total = 0
    for i in range(width):
        lo, hi = 0, height-1
        for u, v, w in rules:
            b = w-u*i
            if v > 0:
                hi = min(hi, b//v)
            elif v < 0:
                lo = max(lo, -(b//(-v)))
            elif b < 0:
                hi = -1
                break
        if lo <= hi:
            n, s, k, p = _moments(lo, hi)
            total += (n*(z+i*(x+i*(xx+i*xxx))) + s*(y+i*(xy+i*xxy))
                      + k*(yy+i*xyy) + p*yyy)
    return total


def _chain(lines, cap, lo, hi):
    """Return (inclusive end, slope, offset, divisor) for each minimum."""
    if not lines:
        return [(hi, 0, cap, 1)]
    if len(lines) == 1:
        a, b, d = lines[0]
        cut = (cap*d-b) // a
        if a > 0:
            if cut < lo:
                return [(hi, 0, cap, 1)]
            if cut < hi:
                return [(cut, a, b, d), (hi, 0, cap, 1)]
        else:
            if cut >= hi:
                return [(hi, 0, cap, 1)]
            if cut >= lo:
                return [(cut, 0, cap, 1), (hi, a, b, d)]
        return [(hi, a, b, d)]

    # Find the left winner. A line no better than the cap at both
    # endpoints cannot improve on it anywhere. Save right numerators.
    active = (0, cap, 1, cap)
    pool = [active]
    left = cap
    for a, b, d in lines:
        first = a*lo + b
        last = a*hi + b
        if first >= cap*d and last >= cap*d:
            continue
        line = (a, b, d, last)
        pool.append(line)
        if first*active[2] < left*d:
            active, left = line, first

    result = []
    while True:
        a, b, d, right = active
        candidates = []
        num, den = 0, 1
        for line in pool:
            p, q, r, last = line
            gap = right*r - last*d
            if gap <= 0:
                continue
            # At the current real contact the incumbent is minimal.
            # A challenger better at hi therefore has smaller slope.
            # The first crossing maximizes the distance back from hi.
            candidates.append(line)
            slope = a*r - p*d
            if gap*den > num*slope:
                num, den, winner = gap, slope, line
        if not num:
            result.append((hi, a, b, d))
            return result
        cut = hi + (-num)//den
        if cut >= lo:
            result.append((cut, a, b, d))
            lo = cut + 1
        # Even a switch between grid columns strictly lowers the value
        # at hi, so ties and pieces of zero integer width cannot cycle.
        active, pool = winner, candidates


def _sum(chain, lower, lo, hi, weights, fourth):
    """Sum 12 times the y-prefix at one boundary over the clipped interval."""
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
    total = 0
    for end, a, b, d in chain:
        if end < lo:
            continue
        if end > hi:
            end = hi
        # Prefix lengths are floor(upper)+1 and -floor(negated lower).
        if lower:
            a, b = -a, d-1-b
        else:
            b += d
        n = end - lo + 1
        offset = a*lo + b
        # Even a tilted boundary can round to one height. Its numerator
        # is monotone, so staying in one bin at both endpoints suffices.
        span = a*(n-1)
        if not span or (-d < span < d and 0 <= offset % d + span < d):
            t = offset // d
            if t:
                n, s, k, p = _moments(lo, end)
                total += t*(n*(A+t*(E+t*(H+t*J))) + s*(B+t*(F+t*I))
                            + k*(C+t*G) + p*D)
        else:
            # Translate x by lo to evaluate just this interval.
            if lo and (B or C or D or F or G or I):
                coeff = (0, 0, A+lo*(B+lo*(C+lo*D)), 0,
                         B+lo*(2*C+3*lo*D), E+lo*(F+lo*G), 0,
                         C+3*lo*D, F+2*lo*G, H+lo*I, 0, D, G, I, J)
            else:
                coeff = weights
            total += fourth(n, a, offset, d, coeff)
        if end == hi:
            break
        lo = end + 1
    return total


def solve(width, height, rules, c, fourth):
    """Sum the given cubic over the points satisfying all inclusive rules."""
    if not width or not height or not any(c):
        return 0
    if width <= 4 or height <= 4:
        return _thin(width, height, rules, c)
    lo = bottom = 0
    hi, top = width-1, height-1
    above, below = [], []
    for u, v, w in rules:
        if not v:
            if u > 0:
                hi = min(hi, w//u)
            elif u < 0:
                lo = max(lo, -(w//(-u)))
            elif w < 0:
                return 0
        elif not u:
            if v > 0:
                top = min(top, w//v)
            else:
                bottom = max(bottom, -(w//(-v)))
        elif v > 0:
            above.append((-u, w, v))
        else:
            below.append((-u, w, -v))
    if lo > hi or bottom > top:
        return 0
    if not above and not below:
        n, s, k, p = _moments(lo, hi)
        h, t, m, q = _moments(bottom, top)
        z, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
        return (h*(n*z+s*x+k*xx+p*xxx) + t*(n*y+s*xy+k*xxy)
                + m*(n*yy+s*xyy) + q*n*yyy)

    upper = _chain(above, top, lo, hi)
    lower = _chain(below, -bottom, lo, hi)
    # Every upper/lower pair imposes a global bound on x. It suffices
    # to use pairs active together, since one such pair is tightest at
    # every integer x. A zero gap keeps a possible lattice segment.
    i = j = 0
    while True:
        end1, a, b, d = upper[i]
        end2, p, q, r = lower[j]
        slope, offset = a*r+p*d, b*r+q*d
        if slope > 0:
            lo = max(lo, -(offset//slope))
        elif slope < 0:
            hi = min(hi, offset//(-slope))
        elif offset < 0:
            return 0
        if lo > hi:
            return 0
        if end1 >= hi and end2 >= hi:
            break
        if end1 <= end2:
            i += 1
        if end2 <= end1:
            j += 1

    # For remaining x the real bounds are ordered. A narrow empty
    # column gives equal integer prefix lengths and contributes zero.
    # These weights sum 12*c(x,y) from y=0 through y=t-1.
    z, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    weights = (0, 0, 12*z-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*(y-yy)+3*yyy,
               0, 12*xx-6*xxy, 6*(xy-xyy), 4*yy-6*yyy, 0,
               12*xxx, 6*xxy, 4*xyy, 3*yyy)
    value = _sum(upper, False, lo, hi, weights, fourth)
    if bottom or lower[0][1] or len(lower) > 1:
        value -= _sum(lower, True, lo, hi, weights, fourth)
    return value // 12
