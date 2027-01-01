"""Sum a cubic over a rectangular lattice clipped by integer half-planes.

Store the upper edge and the negative of the lower edge as two minima
of affine functions. Their sum is concave. Clip at the two ends where
the real column width is negative, then integrate each edge separately.
This avoids splitting a long edge every time the opposite edge changes.

Each line can win on only one connected interval of its envelope.
Scanning the candidate lines at each change takes O(m²)
comparisons and O(m) space for m rules. Each active interval needs at
most one quartic floor sum, even when it starts far from zero.
"""


def _winner(lines, x):
    best = lines[0]
    if len(lines) == 1:
        return best
    if len(lines) == 2:
        a, b, d = lines[1]
        return lines[1] if a*x + b < best[1]*d else best
    num, den = best[1], 1  # First line is the horizontal grid boundary.
    for line in lines:
        a, b, d = line
        t = a*x + b
        if t*den < num*d:
            best, num, den = line, t, d
    return best


def _end(x, step, limit, upper, lower):
    # A negative gap at x gives a necessary cut from the winning pair
    # alone. If the cut fails again, at least one winner has changed.
    while True:
        top = _winner(upper, x)
        bottom = _winner(lower, x)
        a, b, d = top
        p, q, r = bottom
        gap = (a*x + b)*r + (p*x + q)*d
        if gap >= 0:
            return x, top, bottom
        gain = step*(a*r + p*d)
        if gain <= 0:
            return None
        x -= step*(gap // gain)
        if (x - limit)*step > 0:
            return None


def _strip(start, stop, line, upper, weights, fourth):
    # The primitive sums y in [0,t). Use floor(top)+1 for an upper
    # edge and -floor(-bottom) for a lower edge. A narrow feasible
    # real interval with no integer gives equal t on both edges.
    a, b, d = line
    if upper:
        b += d
    else:
        a, b = -a, d-1-b
    n = stop - start
    b += a*start
    travel = a*(n-1)
    if not travel or (-d < travel < d and b//d == (b+travel)//d):
        # Monotonicity makes equal rounded endpoints a constant edge.
        t = b // d
        if not t:
            return 0
        _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
        s = n*(start+stop-1)//2
        total = n*(A + t*(E + t*(H + t*J))) + s*(B + t*(F + t*I))
        if C or G:
            total += (C + t*G)*(n*start*(stop-1) + n*(n-1)*(2*n-1)//6)
        if D:
            total += D*s*(s + start*(start-1))
        return t*total
    if start:
        # Translate x once instead of subtracting two floor sums.
        _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
        x = start
        A += x*(B + x*(C + x*D))
        B += x*(2*C + 3*x*D)
        C += 3*x*D
        E += x*(F + x*G)
        F += 2*x*G
        H += x*I
        weights = (0, 0, A, 0, B, E, 0, C, F, H, 0, D, G, I, J)
    return fourth(n, a, b, d, weights)


def _edge(lines, left, right, start, stop, upper, weights, fourth):
    if left is right:
        return _strip(start, stop, left, upper, weights, fourth)

    # At the intersection of the endpoint winners, ask which line
    # actually wins. If neither endpoint loses to a third line there,
    # linearity proves each wins all the way to the intersection from
    # its own side. Otherwise the new winner has strictly intermediate
    # slope. Solve its left interval first, saving the right for later.
    pending = [right]
    total = 0
    while pending:
        right = pending[-1]
        a, b, d = left
        p, q, r = right
        den = a*r - p*d  # positive because the slope decreases
        num = q*d - b*r
        if len(lines) > 2:
            score, divisor = a*q - p*b, 1  # minimum times den
            pivot = None
            for line in lines:
                if line is left or line is right:
                    continue
                u, v, z = line
                h = u*num + v*den
                if h*divisor < score*z:
                    pivot, score, divisor = line, h, z
            if pivot is not None:
                pending.append(pivot)
                continue
        # Give an exact tie to the left edge. Several real crossings
        # may share a single integer cut, leaving some lines unused.
        cut = num//den + 1
        if cut > start:
            total += _strip(start, cut, left, upper, weights, fourth)
            start = cut
        if start >= stop:
            return total
        left = pending.pop()
    return total + _strip(start, stop, left, upper, weights, fourth)


def _rectangle(lo, hi, bottom, top, c):
    # Sum powers in each coordinate once. For a run of n integers
    # starting at l the second moment is n*l*(l+n-1) plus that at l=0.
    base, cx, cy, cxx, cxy, cyy, cxxx, cxxy, cxyy, cyyy = c
    nx, ny = hi-lo+1, top-bottom+1
    if not (cx or cy or cxx or cxy or cyy or cxxx or cxxy or cxyy or cyyy):
        return base*nx*ny
    x = nx*(lo+hi)//2
    y = ny*(bottom+top)//2
    xx = nx*lo*hi + nx*(nx-1)*(2*nx-1)//6
    yy = ny*bottom*top + ny*(ny-1)*(2*ny-1)//6
    return (ny*(base*nx + cx*x + cxx*xx + cxxx*x*(x+lo*(lo-1)))
            + y*(cy*nx + cxy*x + cxxy*xx) + yy*(cyy*nx + cxyy*x)
            + cyyy*nx*y*(y+bottom*(bottom-1)))


def solve(width, height, rules, c, fourth):
    """Sum c(x,y) over the grid points satisfying every u*x + v*y <= w.

    The coefficient order is 1, x, y, x², xy, y², x³, x²y, xy², y³.
    The supplied fourth function adds the five degree-four terms.
    """
    if not width or not height or not any(c):
        return 0
    lo = bottom = 0
    hi, top = width-1, height-1
    upper, lower = [None], [None]
    for u, v, w in rules:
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
                bottom = max(bottom, -(w//-v))
        elif w >= u*(hi if u > 0 else lo) + v*(top if v > 0 else bottom):
            continue  # Redundant even on the current bounding rectangle.
        elif v > 0:
            upper.append((-u, w, v))
        else:
            lower.append((-u, w, -v))
    if lo > hi or bottom > top:
        return 0
    if len(upper) == len(lower) == 1:
        return _rectangle(lo, hi, bottom, top, c)
    upper[0] = (0, top, 1)
    lower[0] = (0, -bottom, 1)

    first = _end(lo, 1, hi, upper, lower)
    if first is None:
        return 0
    lo, ul, ll = first
    if lo == hi:
        top = (ul[0]*lo + ul[1]) // ul[2]
        bottom = -((ll[0]*lo + ll[1]) // ll[2])
        return _rectangle(lo, hi, bottom, top, c) if bottom <= top else 0
    # The left endpoint is feasible, so the right search must succeed.
    hi, ur, lr = _end(hi, -1, lo, upper, lower)

    # 12 times the discrete primitive in y. Its value at t=0 is zero.
    # t terms use 12, -6, 2 from the sums of 1, y and y² respectively.
    base, cx, cy, cxx, cxy, cyy, cxxx, cxxy, cxyy, cyyy = c
    weights = (0, 0, 12*base-6*cy+2*cyy,
               0, 12*cx-6*cxy+2*cxyy, 6*cy-6*cyy+3*cyyy,
               0, 12*cxx-6*cxxy, 6*cxy-6*cxyy, 4*cyy-6*cyyy,
               0, 12*cxxx, 6*cxxy, 4*cxyy, 3*cyyy)
    total = _edge(upper, ul, ur, lo, hi+1, True, weights, fourth)
    if ll is not lr or ll[0] or bottom:
        total -= _edge(lower, ll, lr, lo, hi+1, False, weights, fourth)
    return total // 12
