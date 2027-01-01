"""Sum a clipped cubic using jumps of the two supporting boundaries.

Store every nonvertical bound as (a*x+b)/d on y or on -y. Each side
takes a minimum. Their sum is concave, so nonnegative sections occupy
one interval. Find its ends by jumping to where the currently violated
pair first permits a column. Each further jump crosses a new edge.

Within this interval, sum each side independently. An edge stays intact
even when the opposite boundary changes. Each fractional edge needs just
one floor sum after translating x to the edge's own start. With k rules
the geometry costs O(k log k) operations and O(k) storage. The number of
floor sums is at most k and their lengths need no enumeration.
"""

from math import gcd


def _moments(first, last):
    """Power sums of degrees zero through three on an inclusive interval."""
    hi = last*(last+1)//2
    lo = first*(first-1)//2
    return (last-first+1, hi-lo, (hi*(2*last+1)-lo*(2*first-1))//3,
            (hi-lo)*(hi+lo))


def _chain(lines, ceiling, lo, hi):
    """Return (first integer x, a, b, d) for successive minimum lines."""
    if not lines:
        return [(lo, 0, ceiling, 1)]
    lines.append((0, 0, ceiling, 1))
    lines.sort(reverse=True)
    chain = []
    for _, a, b, d in lines:
        while chain:
            begin, p, q, r = chain[-1]
            # Numerator of old minus new. Slopes are in decreasing
            # order, so this difference never decreases.
            slope = p*d - a*r
            offset = q*d - b*r
            if slope*begin + offset >= 0:
                chain.pop()
                continue
            if slope*hi + offset > 0:
                # Positive slope here, including when the inputs have
                # parallel duplicates elsewhere. Ties may go either way.
                chain.append((-(offset//slope), a, b, d))
            break
        else:
            chain.append((lo, a, b, d))
    return chain


def _edge(start, n, a, b, d, weights, fourth):
    """Sum the scaled column primitive at a single integer boundary."""
    _, _, A, _, B, D, _, C, E, F, _, G, H, I, J = weights
    if start:
        b += a*start
        A += start*(B+start*(C+start*G))
        D += start*(E+start*H)
        F += start*I
        if n != 1:
            B += start*(2*C+3*start*G)
            C += 3*start*G
            E += 2*start*H
    if n == 1:
        t = b//d
        return t*(A+t*(D+t*(F+t*J)))

    if d != 1:
        if start:
            weights = (0, 0, A, 0, B, D, 0, C, E, F, 0, G, H, I, J)
        return fourth(n, a, b, d, weights)

    # For an integral line t=a*x+b the primitive factors into t times
    # a cubic in local x. The first four weighted moments suffice.
    pairs = n*(n-1)//2
    squares = pairs*(2*n-1)//3
    cubes = pairs*pairs
    k0 = A+b*(D+b*(F+b*J))
    if not a:
        return b*(n*k0 + pairs*(B+b*(E+b*I)) + squares*(C+b*H) + cubes*G)
    k1 = B+a*D+b*(E+2*a*F+b*(I+3*a*J))
    k2 = C+a*(E+a*F)+b*(H+a*(2*I+3*a*J))
    k3 = G+a*(H+a*(I+a*J))
    fourths = squares*(6*pairs-1)//5
    return (k0*(b*n+a*pairs) + k1*(b*pairs+a*squares)
            + k2*(b*squares+a*cubes) + k3*(b*cubes+a*fourths))


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo, hi = 0, width-1
    bottom, top = 0, height-1
    mixed = []
    prefer_rows = 0
    for u, v, w in rules:
        if not v:
            if u > 0:
                hi = min(hi, w//u)
            elif u < 0:
                lo = max(lo, -(w // (-u)))
            elif w < 0:
                return 0
        elif not u:
            if v > 0:
                top = min(top, w//v)
            else:
                bottom = max(bottom, -(w // (-v)))
        else:
            # The left side is a multiple of g, so rounding w down
            # before the geometric calculation is exact on the grid.
            g = gcd(u, v)
            if g > 1:
                u, v, w = u//g, v//g, w//g
            dx, dy = u*(width-1), v*(height-1)
            if (dx if dx < 0 else 0) + (dy if dy < 0 else 0) > w:
                return 0
            if (dx if dx > 0 else 0) + (dy if dy > 0 else 0) <= w:
                continue
            mixed.append((u, v, w))
            prefer_rows += (abs(u) == 1) - (abs(v) == 1)
    if lo > hi or bottom > top:
        return 0
    if not mixed:
        nx, x1, x2, x3 = _moments(lo, hi)
        ny, y1, y2, y3 = _moments(bottom, top)
        return (ny*(nx*c[0]+x1*c[1]+x2*c[3]+x3*c[6])
                + y1*(nx*c[2]+x1*c[4]+x2*c[7])
                + y2*(nx*c[5]+x1*c[8]) + y3*nx*c[9])

    # Swap axes if it gives more integral boundaries. This can eliminate
    # every floor callback for constraints with a unit x coefficient.
    swap = lo != hi and (bottom == top or prefer_rows > 0)
    if swap:
        lo, hi, bottom, top = bottom, top, lo, hi
        s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
        c = s, y, x, yy, xy, xx, yyy, xyy, xxy, xxx
    above, below = [], []
    for u, v, w in mixed:
        if swap:
            u, v = v, u
        a, d = -u, abs(v)
        # Different rational slopes differ by at least 1/10^30.
        # A 100-bit fractional key therefore orders them exactly.
        lines = above if v > 0 else below
        lines.append(((a << 100)//d, a, w, d))
    upper = _chain(above, top, lo, hi)
    lower = _chain(below, -bottom, lo, hi)

    # A pair permits some real y iff its two bounds sum to >= 0.
    # Jump past every excluded prefix without splitting either edge.
    i = j = 0
    while True:
        _, a, b, d = upper[i]
        _, p, q, r = lower[j]
        gap = (a*lo+b)*r + (p*lo+q)*d
        if gap >= 0:
            break
        drift = a*r + p*d
        if drift <= 0:
            return 0
        lo -= gap//drift
        if lo > hi:
            return 0
        while i+1 < len(upper) and upper[i+1][0] <= lo:
            i += 1
        while j+1 < len(lower) and lower[j+1][0] <= lo:
            j += 1

    # Apply the same argument from the right. Pop any edges now
    # completely outside the surviving projection.
    while True:
        _, a, b, d = upper[-1]
        _, p, q, r = lower[-1]
        gap = (a*hi+b)*r + (p*hi+q)*d
        if gap >= 0:
            break
        drift = a*r + p*d
        if drift >= 0:
            return 0
        hi += gap//(-drift)
        if hi < lo:
            return 0
        while upper[-1][0] > hi:
            upper.pop()
        while lower[-1][0] > hi:
            lower.pop()

    if lo == hi:
        # One column, including a possible isolated vertex.
        _, a, b, d = upper[-1]
        _, p, q, r = lower[-1]
        ymin, ymax = -((p*lo+q)//r), (a*lo+b)//d
        if ymin > ymax:
            return 0
        n, t, s, z = _moments(ymin, ymax)
        return (n*(c[0]+lo*(c[1]+lo*(c[3]+lo*c[6])))
                + t*(c[2]+lo*(c[4]+lo*c[7])) + s*(c[5]+lo*c[8]) + z*c[9])

    # F(x,t) = 12 times the cost over 0 <= y < t. For upper bound U
    # and bound V on -y use F(x,floor(U)+1) - F(x,-floor(V)).
    # U+V >= 0 implies floor(U)+1 >= -floor(V), including exact
    # cancellation when the real section contains no integer.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    weights = (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy,
               0, 12*xx-6*xxy, 6*xy-6*xyy, 4*yy-6*yyy,
               0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    total = 0
    for chain, sign in ((upper, 1), (lower, -1)):
        stop = hi+1
        for begin, a, b, d in reversed(chain):
            start = begin if begin > lo else lo
            if sign > 0:
                b += d
            else:
                a, b = -a, d-1-b
            if a or b:
                total += sign*_edge(start, stop-start, a, b, d, weights, fourth)
            if start == lo:
                break
            stop = start
    return total//12
