"""Cubic totals on a clipped integer grid.

Keep two minima of affine lines on integer x. The upper chain U bounds
y, and the other chain V bounds -y. Real feasibility means U+V >= 0.
On that projection floor(U)+floor(V) >= -1, so the column from
-floor(V) through floor(U) is valid or empty. Empty columns cancel in
the discrete primitive, even when they alternate with nonempty columns.

Each upper/lower pair permits an interval of x, so their intersection
is an interval too. Cut only at pairs violated at its current endpoints.
Then sum each chain independently. A switch on one chain never splits
a run of the other, and a local x origin needs at most one floor sum
per run. For k rules the geometry takes O(k log k) work and O(k) space.
"""


def _moments(lo, hi):
    n = hi-lo+1
    s = n*(lo+hi)//2
    a = lo*(lo-1)
    b = hi*(hi+1)
    return n, s, n*(2*(lo*lo+lo*hi+hi*hi)+hi-lo)//6, s*(a+b)//2


def _rectangle(lo, hi, low, high, c):
    n, x, xx, xxx = _moments(lo, hi)
    m, y, yy, yyy = _moments(low, high)
    s, a, b, aa, ab, bb, aaa, aab, abb, bbb = c
    return (n*(m*s+y*b+yy*bb+yyy*bbb) + x*(m*a+y*ab+yy*abb)
            + xx*(m*aa+y*aab) + xxx*m*aaa)


def _slope(line):
    # Unequal slopes differ by at least 1/10^30. Scaling by 2^100
    # before integer division therefore preserves strict order.
    return (line[0] << 100)//line[2]


def _chain(lines, cap, lo, hi):
    if not lines:
        return [(lo, 0, cap, 1)]
    if len(lines) == 1:
        # A single sloping edge only competes with the horizontal cap.
        a, b, d = lines[0]
        cut = cap*d-b
        if a*(hi if a > 0 else lo) <= cut:
            return [(lo, a, b, d)]
        if a*(lo if a > 0 else hi) >= cut:
            return [(lo, 0, cap, 1)]
        if a > 0:
            return [(lo, a, b, d), (cut//a+1, 0, cap, 1)]
        return [(lo, 0, cap, 1), (cut//a+1, a, b, d)]
    lines.append((0, cap, 1))
    lines.sort(key=_slope, reverse=True)
    hull = []
    for a, b, d in lines:
        while hull:
            start, p, q, r = hull[-1]
            # The newcomer wins strictly where slope*x > offset.
            # Test both ends before dividing. Parallel lines never divide.
            slope = p*d-a*r
            offset = b*r-q*d
            if offset >= slope*hi:
                break
            if offset > slope*start:
                hull.append((offset//slope+1, a, b, d))
                break
            hull.pop()
        else:
            hull.append((lo, a, b, d))
    return hull


def _bound(top, bottom, x, limit, step):
    # Every upper/lower pair must allow x. Jump to the first integer
    # allowed by the current pair. Unless finished, each jump retires
    # at least one edge. The two searches start at opposite endpoints.
    i = j = 0 if step == 1 else -1
    while True:
        _, a, b, d = top[i]
        _, p, q, r = bottom[j]
        slope, offset = a*r+p*d, b*r+q*d
        if slope*x + offset >= 0:
            return x
        if step*slope <= 0:
            return limit+step
        if step == 1:
            x = -(offset//slope)
            if x > limit:
                return x
            while i+1 < len(top) and top[i+1][0] <= x:
                i += 1
            while j+1 < len(bottom) and bottom[j+1][0] <= x:
                j += 1
        else:
            x = offset//(-slope)
            if x < limit:
                return x
            while top[i][0] > x:
                i -= 1
            while bottom[j][0] > x:
                j -= 1


def _sum_chain(hull, lo, hi, lower, coeff, fourth):
    A, B, C, D, E, F, G, H, I, J = coeff
    result = 0
    stop = hi+1
    for start, a, b, d in reversed(hull):
        if stop <= lo:
            break
        if start >= stop:
            continue
        x = lo if start < lo else start
        n = stop-x
        stop = x
        b += a*x
        if lower:
            # -floor(V) = floor(-V + (d-1)/d).
            a, b = -a, d-1-b
        else:
            b += d
        if not a and b == 0:
            continue

        # Translate the coefficients of t, t², t³ to x + local index.
        if x:
            f = A + x*(B+x*(C+x*D))
            g = E + x*(F+x*G)
            h = H+x*I
            f1, f2, g1 = B+x*(2*C+3*x*D), C+3*x*D, F+2*x*G
        else:
            f, f1, f2, g, g1, h = A, B, C, E, F, H

        if not a or n == 1 or (-d < a < d and b//d == (b+a*(n-1))//d):
            t = b//d
            s = n*(n-1)//2
            result += t*(n*(f+t*(g+t*(h+t*J))) + s*(f1+t*(g1+t*I))
                         + s*(2*n-1)//3*(f2+t*G) + s*s*D)
        else:
            weights = (0, 0, f, 0, f1, g, 0, f2, g1, h, 0, D, G, I, J)
            result += fourth(n, a, b, d, weights)
    return result


def solve(width, height, rules, c, fourth):
    """Sum c over the clipped grid using the supplied quartic floor sum."""
    if not width or not height or not any(c):
        return 0
    lo, hi, low, high = 0, width-1, 0, height-1
    mixed = []
    for rule in rules:
        u, v, w = rule
        if not v:
            if u > 0:
                hi = min(hi, w//u)
            elif u < 0:
                lo = max(lo, -(w//(-u)))
            elif w < 0:
                return 0
        elif not u:
            if v > 0:
                high = min(high, w//v)
            else:
                low = max(low, -(w//(-v)))
        else:
            mixed.append(rule)
    if lo > hi or low > high:
        return 0

    if not mixed:
        return _rectangle(lo, hi, low, high, c)
    upper, lower = [], []
    for u, v, w in mixed:
        # Ignore constraints satisfied even at the worst corner.
        # Cut off x where even the best allowed y fails this rule.
        if v > 0:
            full, possible = w-v*high, w-v*low
        else:
            full, possible = w-v*low, w-v*high
        worst = u*(hi if u > 0 else lo)
        if worst <= full:
            continue
        if worst > possible:
            if u > 0:
                hi = possible//u
            else:
                lo = -(possible//(-u))
            if lo > hi:
                return 0
            if low == high:
                continue
        if v > 0:
            upper.append((-u, w, v))
        else:
            lower.append((-u, w, -v))
    if lo == hi:
        for a, b, d in upper:
            high = min(high, (a*lo+b)//d)
        for a, b, d in lower:
            low = max(low, -((a*lo+b)//d))
        if low > high:
            return 0
    if lo == hi or (not upper and not lower):
        return _rectangle(lo, hi, low, high, c)

    top = _chain(upper, high, lo, hi)
    bottom = _chain(lower, -low, lo, hi)
    if upper and lower:
        lo = _bound(top, bottom, lo, hi, 1)
        if lo > hi:
            return 0
        hi = _bound(top, bottom, hi, lo, -1)
        if lo > hi:
            return 0

    # F(x,t) = 12 times the sum of costs for y=0,...,t-1.
    # Its coefficient polynomials in x are stored in ascending order
    # for each positive power of t. The column is F(U_floor+1)-F(-V_floor).
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    coeff = (12*s-6*y+2*yy, 12*x-6*xy+2*xyy, 12*xx-6*xxy, 12*xxx,
             6*y-6*yy+3*yyy, 6*xy-6*xyy, 6*xxy,
             4*yy-6*yyy, 4*xyy, 3*yyy)
    result = _sum_chain(top, lo, hi, False, coeff, fourth)
    if lower or low:
        result -= _sum_chain(bottom, lo, hi, True, coeff, fourth)
    return result//12
