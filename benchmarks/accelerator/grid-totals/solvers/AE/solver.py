"""Exact cubic costs on the integer points of an intersection of half-planes.

Project onto one axis, chosen before constructing either boundary. The upper
bound U on y and the upper bound V on -y are both lower envelopes of lines.
Their sum is concave, so U+V >= 0 selects one interval of integer columns.
In those columns the endpoints of the half-open integer range are

    -floor(V)  and  1 + floor(U).

Where a real interval contains no integer the endpoints coincide. Thus each
envelope can be integrated independently. A change of edge on one boundary
never splits an edge on the other. Translate x locally to use at most one
quartic callback per active sloping edge.
"""

from bisect import bisect_left


def _chain(lines, first, last):
    """Minimum of (a*x+b)/d, stored as (first integer x, a, b, d)."""
    if len(lines) == 1:
        return [(first, *lines[0])]
    if len(lines) == 2:
        # One sloping line and the grid cap. Favor the cap on ties.
        cap = lines[0][1]
        a, b, d = lines[1]
        offset = cap*d - b
        if a > 0:
            cut = -((-offset)//a)
            if cut <= first:
                return [(first, 0, cap, 1)]
            if cut <= last:
                return [(first, a, b, d), (cut, 0, cap, 1)]
        else:
            cut = offset//a + 1
            if cut > last:
                return [(first, 0, cap, 1)]
            if cut > first:
                return [(first, 0, cap, 1), (cut, a, b, d)]
        return [(first, a, b, d)]
    # Unequal slopes differ by at least 1/10**30 > 2**-100. This key
    # sorts them exactly, even with negative numerators or parallel lines.
    lines.sort(key=lambda e: (e[0] << 100) // e[2], reverse=True)
    hull = []
    for a, b, d in lines:
        while hull:
            i, p, q, r = hull[-1]
            # The new line wins for slope*x >= offset, slope >= 0.
            slope = p*d - a*r
            offset = b*r - q*d
            if offset <= slope*i:
                hull.pop()
            elif offset >= slope*last:
                break
            else:
                hull.append(((offset-1)//slope + 1, a, b, d))
                break
        else:
            hull.append((first, a, b, d))
    return hull


def _trim(top, bottom, x, limit, direction):
    """Move an infeasible endpoint inward by a necessary pairwise bound."""
    i = j = 0 if direction > 0 else -1
    while True:
        _, a, b, d = top[i]
        _, p, q, r = bottom[j]
        slope, offset = a*r + p*d, b*r + q*d
        if slope*x + offset >= 0:
            return x
        # Every feasible point needs this pair's sum to be nonnegative.
        # After the jump this pair passes, so any further failed test
        # must involve a new edge. Each chain is traversed monotonically.
        if direction*slope <= 0:
            return limit + direction
        x = -(offset//slope) if direction > 0 else offset//(-slope)
        if direction*(x-limit) > 0:
            return x
        key = (x+1,)
        i = bisect_left(top, key) - 1
        j = bisect_left(bottom, key) - 1


def _powers(lo, hi):
    """Sums of powers zero through three, inclusive."""
    a = lo*(lo-1)//2
    b = hi*(hi+1)//2
    return hi-lo+1, b-a, (b*(2*hi+1)-a*(2*lo-1))//3, (b-a)*(b+a)


def _primitive(c):
    # F(x,t) = 12 times the sum of c(x,y) for 0 <= y < t.
    k, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    return (0, 0, 12*k-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*(y-yy)+3*yyy,
            0, 12*xx-6*xxy, 6*(xy-xyy), 4*yy-6*yyy,
            0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)


def _edge_sum(chain, first, last, lower, weights, fourth):
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
    total = 0
    for start, a, b, d in reversed(chain):
        if start > last:
            continue
        if start < first:
            start = first
        if lower:
            a, b = -a, d-1-b  # floor((-a*x+d-1-b)/d) = -floor(V)
        else:
            b += d
        if not a or start == last:
            t = (a*start+b)//d
            if t:
                n, x, xx, xxx = _powers(start, last)
                total += t*(n*(A+t*(E+t*(H+t*J))) + x*(B+t*(F+t*I))
                            + xx*(C+t*G) + xxx*D)
        else:
            # Translate only the six coefficients affected by x -> x+s.
            s = start
            shifted = weights
            if s:
                shifted = (0, 0, A+s*(B+s*(C+s*D)), 0,
                           B+s*(2*C+3*s*D), E+s*(F+s*G), 0,
                           C+3*s*D, F+2*s*G, H+s*I, 0, D, G, I, J)
            total += fourth(last-s+1, a, b+a*s, d, shifted)
        if start == first:
            break
        last = start-1
    return total


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    x0, x1, y0, y1 = 0, width-1, 0, height-1
    mixed = []
    vote = 0
    for u, v, w in rules:
        if not v:
            if u > 0:
                x1 = min(x1, w//u)
            elif u < 0:
                x0 = max(x0, -(w//(-u)))
            elif w < 0:
                return 0
        elif not u:
            if v > 0:
                y1 = min(y1, w//v)
            else:
                y0 = max(y0, -(w//(-v)))
        else:
            # Extreme corners classify the rule over the current box.
            lo, hi = (x0, x1) if u > 0 else (x1, x0)
            bot, top = (y0, y1) if v > 0 else (y1, y0)
            umax, vmax = u*hi, v*top
            if umax + vmax <= w:
                continue
            umin, vmin = u*lo, v*bot
            if umin + vmin > w:
                return 0
            # A point must fit even with its other coordinate set to the
            # most favorable extreme. Tighten both axes using that corner.
            if umax + vmin > w:
                if u > 0:
                    x1 = (w-vmin)//u
                else:
                    x0 = -((w-vmin)//(-u))
            if umin + vmax > w:
                if v > 0:
                    y1 = (w-umin)//v
                else:
                    y0 = -((w-umin)//(-v))
            if x0 == x1 or y0 == y1:
                continue
            mixed.append((u, v, w))
            au, av = abs(u), abs(v)
            vote += (av > au) - (av < au)
    if x0 > x1 or y0 > y1:
        return 0
    if not mixed:
        m, x, xx, xxx = _powers(x0, x1)
        n, y, yy, yyy = _powers(y0, y1)
        return (n*(m*c[0]+x*c[1]+xx*c[3]+xxx*c[6])
                + y*(m*c[2]+x*c[4]+xx*c[7]) + yy*(m*c[5]+x*c[8]) + yyy*m*c[9])

    # Favor the axis giving smaller floor denominators, with the shorter
    # sweep breaking ties. Tiny sweeps override this arithmetic heuristic.
    dx, dy = x1-x0, y1-y0
    transpose = dy < dx if not vote or dx < 3 or dy < 3 else vote > 0
    if transpose:
        x0, x1, y0, y1 = y0, y1, x0, x1
        c = (c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6])
    above, below = [(0, y1, 1)], [(0, -y0, 1)]
    for u, v, w in mixed:
        if transpose:
            u, v = v, u
        if v > 0:
            above.append((-u, w, v))
        else:
            below.append((-u, w, -v))
    top = _chain(above, x0, x1)
    bottom = _chain(below, x0, x1)
    x0 = _trim(top, bottom, x0, x1, 1)
    if x0 > x1:
        return 0
    x1 = _trim(top, bottom, x1, x0, -1)
    weights = _primitive(c)
    value = _edge_sum(top, x0, x1, False, weights, fourth)
    if len(bottom) > 1 or bottom[0][1] or bottom[0][2]:
        value -= _edge_sum(bottom, x0, x1, True, weights, fourth)
    return value // 12
