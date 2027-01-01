"""Sum the integer points of a grid cut by closed half-planes.

Store the upper edge U and the negated lower edge V as two minima of
rational lines. Their sum is concave, so U+V >= 0 selects one interval.
Walk the two envelopes together only to clip its ends. Then integrate
each chain independently. A switch on one side need not split a long
edge on the other. Each sloping edge costs at most one rounded sum.
"""

from math import gcd


def _chain(lines, lo, hi):
    # Each entry represents (w-u*x)/d. Increasing u/d is the order in
    # which edges can enter the minimum. The key scale 2**100 exceeds
    # every product of two divisors, so unequal slopes have distinct keys.
    hull = []
    for _, u, w, d in sorted(lines):
        while hull:
            start, p, q, r = hull[-1]
            gain = u*r - p*d
            gap = w*r - q*d
            # The new line is strictly lower when gain*x > gap.
            if gain*start >= gap:
                hull.pop()
                continue
            if gain*hi > gap:
                hull.append((gap//gain + 1, u, w, d))
            break
        else:
            hull.append((lo, u, w, d))
    return hull


def _clip(upper, lower, lo, hi):
    # An active pair imposes a necessary inequality on every column.
    # If an endpoint fails, jump to the first possible satisfying index.
    # The next failure must involve a different edge, so each cursor
    # advances at most the length of its chain.
    i = j = 0
    while lo <= hi:
        _, u, w, d = upper[i]
        _, p, q, r = lower[j]
        a = u*r + p*d
        b = w*r + q*d
        if a*lo <= b:
            break
        if a >= 0:
            return 1, 0
        lo = -(b//(-a))
        while i+1 < len(upper) and upper[i+1][0] <= lo:
            i += 1
        while j+1 < len(lower) and lower[j+1][0] <= lo:
            j += 1

    i, j = len(upper)-1, len(lower)-1
    while lo <= hi:
        _, u, w, d = upper[i]
        _, p, q, r = lower[j]
        a = u*r + p*d
        b = w*r + q*d
        if a*hi <= b:
            break
        if a <= 0:
            return 1, 0
        hi = b//a
        while upper[i][0] > hi and i:
            i -= 1
        while lower[j][0] > hi and j:
            j -= 1
    return lo, hi


def _sums(lo, hi):
    # Powers through degree three on an inclusive integer interval.
    n = hi-lo+1
    p = lo*(lo-1)//2
    q = hi*(hi+1)//2
    return n, q-p, (q*(2*hi+1) - p*(2*lo-1))//3, (q-p)*(q+p)


def _rectangle(lo, hi, bottom, top, c):
    if c[1:] == (0,)*9:
        return (hi-lo+1)*(top-bottom+1)*c[0]
    n, x, xx, xxx = _sums(lo, hi)
    m, y, yy, yyy = _sums(bottom, top)
    return (m*(n*c[0] + x*c[1] + xx*c[3] + xxx*c[6])
            + y*(n*c[2] + x*c[4] + xx*c[7])
            + yy*(n*c[5] + x*c[8]) + yyy*n*c[9])


def _straight(lo, hi, a, b, weights):
    # Substitute t=a*x+b into F/t by Horner's rule. For integral edges
    # this avoids both the local coordinate shift and the floor solver.
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
    n, x, xx, xxx = _sums(lo, hi)
    if not a:
        return b*(n*(A + b*(E + b*(H + b*J)))
                  + x*(B + b*(F + b*I)) + xx*(C + b*G) + xxx*D)
    H += b*J
    I += a*J
    E, F, G = E + b*H, F + a*H + b*I, G + a*I
    value = ((A + b*E)*(b*n + a*x) + (B + a*E + b*F)*(b*x + a*xx)
             + (C + a*F + b*G)*(b*xx + a*xxx))
    last = D + a*G
    if last:
        p = lo*(lo-1)//2
        q = p+x
        xxxx = (q*(2*hi+1)*(6*q-1) - p*(2*lo-1)*(6*p-1))//15
        value += last*(b*xxx + a*xxxx)
    return value


def _integrate(chain, lo, hi, lower, weights, fourth):
    result = 0
    end = hi + 1
    for start, u, w, d in reversed(chain):
        if start >= end:
            continue
        if start < lo:
            start = lo
        # Exclusive upper bound floor(U)+1 or lower bound -floor(V).
        if lower:
            a, b = u, d-1-w
        else:
            a, b = -u, w+d
        length = end-start
        if d == 1:
            if a or b:
                result += _straight(start, end-1, a, b, weights)
        elif length == 1:
            t = (a*start+b)//d
            if t:
                result += _straight(start, start, 0, t, weights)
        elif not start:
            result += fourth(length, a, b, d, weights)
        else:
            # Replace x by start+i. This avoids a second prefix evaluation.
            _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
            local = (0, 0, A + start*(B + start*(C + start*D)),
                     0, B + start*(2*C + 3*start*D), E + start*(F + start*G),
                     0, C + 3*start*D, F + 2*start*G, H + start*I,
                     0, D, G, I, J)
            result += fourth(length, a, b+a*start, d, local)
        if start == lo:
            break
        end = start
    return result


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo = bottom = 0
    hi, top = width-1, height-1
    mixed = []
    transpose = 0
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
        else:
            # The left side is divisible by g on the lattice. Rounding
            # the right side down in these units can close an empty band.
            g = gcd(u, v)
            if g > 1:
                u, v, w = u//g, v//g, w//g
            transpose += (abs(u) == 1) - (abs(v) == 1)
            mixed.append((u, v, w))
    if lo > hi or bottom > top:
        return 0
    if not mixed:
        return _rectangle(lo, hi, bottom, top, c)
    # Prefer the orientation giving more unit divisors.
    if transpose > 0:
        lo, hi, bottom, top = bottom, top, lo, hi
        c = (c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6])
    upper = [(0, 0, top, 1)]
    lower = [(0, 0, -bottom, 1)]
    for u, v, w in mixed:
        if transpose > 0:
            u, v = v, u
        # Clip against the easier horizontal extreme, and drop the rule
        # if even the harder extreme satisfies it everywhere.
        if v > 0:
            lines, d, easy, hard = upper, v, bottom, top
        else:
            lines, d, easy, hard = lower, -v, top, bottom
        bound = w - v*easy
        if u > 0:
            hi = min(hi, bound//u)
            worst = hi
        else:
            lo = max(lo, -(bound//(-u)))
            worst = lo
        if lo > hi:
            return 0
        if u*worst + v*hard > w:
            lines.append(((u << 100)//d, u, w, d))

    if len(upper) == len(lower) == 1:
        return _rectangle(lo, hi, bottom, top, c)
    up = _chain(upper, lo, hi) if len(upper) > 1 else [(lo, 0, top, 1)]
    down = _chain(lower, lo, hi) if len(lower) > 1 else [(lo, 0, -bottom, 1)]
    if len(upper) > 1 and len(lower) > 1:
        lo, hi = _clip(up, down, lo, hi)
        if lo > hi:
            return 0

    # F(x,t) is 12 times the sum over 0 <= y < t. Whenever U+V >= 0,
    # ceil(-V) <= floor(U)+1, including equality for a column with no
    # integer rows. The two primitives cancel exactly on such columns.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    weights = (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy,
               0, 12*xx-6*xxy, 6*xy-6*xyy, 4*yy-6*yyy,
               0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    result = _integrate(up, lo, hi, False, weights, fourth)
    if bottom or len(lower) > 1:
        result -= _integrate(down, lo, hi, True, weights, fourth)
    return result // 12
