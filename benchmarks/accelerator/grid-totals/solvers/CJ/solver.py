"""Sum a cubic inside a box clipped by closed half-planes.

Use two minimum envelopes U for y and V for -y. A column has a
nonempty real interval exactly when U+V >= 0. This concave gap gives
one interval of columns. Inside it the integer limits are -floor(V)
and floor(U), inclusive. A real slice containing no integer has equal
exclusive upper and inclusive lower limits, hence contributes zero.

Find the two ends of that interval, then integrate each envelope on its
own. A switch on one edge never splits a sum on the other edge. Shifting
the polynomial to each segment's start needs at most one call per sloping
segment, with no dependence on grid size in the number of calls.
"""


def _hull(lines, ceiling, lo, hi):
    """Descending slopes, with the first active integer x on each line."""
    if not lines:
        return [(lo, 0, ceiling, 1)]
    lines.append((0, 0, ceiling, 1))
    lines.sort(reverse=True)
    chain = []
    for _, a, b, d in lines:
        while chain:
            start, p, q, r = chain[-1]
            # New <= old exactly when slope*x >= gap. This test
            # handles parallels too. Every discarded line pops once.
            slope = p*d - a*r
            gap = b*r - q*d
            if gap <= slope*start:
                chain.pop()
                continue
            if gap <= slope*hi:
                chain.append(((gap+slope-1)//slope, a, b, d))
            break
        else:
            chain.append((lo, a, b, d))
    return chain


def _straight(lo, end, b, f, a=0):
    """Sum F(x,a*x+b) from power sums, without translating its origin."""
    if not (a or b):
        return 0
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = f
    l2 = lo*(lo-1)
    r2 = end*(end-1)
    one = (r2-l2) >> 1
    if not a:
        value = ((end-lo)*(A+b*(E+b*(H+b*J))) + one*(B+b*(F+b*I)))
        if C or G:
            value += (C+b*G)*((r2*(2*end-1)-l2*(2*lo-1))//6)
        if D:
            value += D*(one*(r2+l2) >> 1)
        return b*value

    # Substitute the integer line in F/t, a cubic. Its coefficients
    # multiply the four moments of x^k * (a*x + b).
    p0 = A+b*(E+b*(H+b*J))
    p1 = B+a*E+b*(F+2*a*H+b*(I+3*a*J))
    p2 = C+a*(F+a*H)+b*(G+a*(2*I+3*a*J))
    p3 = D+a*(G+a*(I+a*J))
    value = p0*(a*one+b*(end-lo))
    if p1 or p2 or p3:
        l3 = l2*(2*lo-1)
        r3 = r2*(2*end-1)
        two = (r3-l3)//6
        three = one*(r2+l2) >> 1
        value += p1*(a*two+b*one) + p2*(a*three+b*two)
        if p3:
            four = (r3*(3*r2-1)-l3*(3*l2-1))//30
            value += p3*(a*four+b*three)
    return value


def _edge(chain, lo, end, upper, f, fourth):
    """Read active pieces from right to left, clipping the first at lo."""
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = f
    answer = 0
    for k, a, b, d in reversed(chain):
        start = lo if k <= lo else k
        n = end-start
        # Upper exclusive = floor(U)+1. Lower inclusive = -floor(V).
        if upper:
            b += a*start+d
        else:
            a, b = -a, d-1-b-a*start
        # A rounded line has just two possible consecutive differences.
        # An integer average forces every difference to be that integer.
        # A full denominator of steps cannot pass unless d divides a.
        linear = n == 1 or a % d == 0
        if linear:
            slope = 0 if n == 1 else a//d
        elif n <= d:
            slope, rem = divmod((b+a*(n-1))//d - b//d, n-1)
            linear = not rem
        if linear:
            answer += _straight(start, end, b//d-slope*start, f, slope)
        else:
            weights = f
            if start:
                # x = start+i. Only six coefficients of F change.
                x = start
                weights = (0, 0, A+x*(B+x*(C+x*D)), 0,
                           B+x*(2*C+3*x*D), E+x*(F+x*G), 0,
                           C+3*x*D, F+2*x*G, H+x*I, 0, D, G, I, J)
            answer += fourth(n, a, b, d, weights)
        if k <= lo:
            break
        end = k
    return answer


def _line(lo, hi, a, b, d, c):
    """The only possible points lie on d*y = a*x+b."""
    from math import comb, gcd
    g = gcd(a, d)
    if b % g:
        return 0
    dx, dy = d//g, a//g
    x = lo + ((-b//g)*pow(dy, -1, dx)-lo) % dx
    if x > hi:
        return 0
    y, n = (a*x+b)//d, (hi-x)//dx+1
    # The cost along this progression is cubic. Sum its differences.
    vals = [0]*4
    for i in range(min(4, n)):
        vals[i] = (c[0]+x*(c[1]+x*(c[3]+x*c[6]))
                   + y*(c[2]+x*(c[4]+x*c[7])+y*(c[5]+x*c[8]+y*c[9])))
        x, y = x+dx, y+dy
    p, q, r, s = vals
    return n*p + comb(n, 2)*(q-p) + comb(n, 3)*(r-2*q+p) + comb(n, 4)*(s-3*r+3*q-p)


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo, hi = 0, width-1
    top, bottom = height-1, 0
    upper, lower = [], []
    for u, v, w in rules:
        if not v or height == 1:
            if u > 0:
                hi = min(hi, w//u)
            elif u < 0:
                lo = max(lo, -(w//(-u)))
            elif w < 0:
                return 0
            if lo > hi:
                return 0
        elif not u or width == 1:
            if v > 0:
                top = min(top, w//v)
            else:
                bottom = max(bottom, -(w//(-v)))
            if top < bottom:
                return 0
        else:
            # Screen against the box known so far. Later cuts can
            # only shrink it. Negative v gives a ceiling for -y.
            x0, x1 = (lo, hi) if u > 0 else (hi, lo)
            y0, y1 = (bottom, top) if v > 0 else (top, bottom)
            if u*x0 + v*y0 > w:
                return 0
            if u*x1 + v*y1 <= w:
                continue
            d = abs(v)
            # Distinct slopes differ by >= 1/10**30, so this integer
            # sort key separates them exactly. No floating-point ties.
            key = (-u << 100)//d
            (upper if v > 0 else lower).append((key, -u, w, d))

    # F(x,t) = 12 * sum of c(x,y) for 0 <= y < t. Polynomial extension
    # at negative t permits the same identities after any translation.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    f = (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy,
         0, 12*xx-6*xxy, 6*xy-6*xyy, 4*yy-6*yyy, 0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    if not upper and not lower:
        return (_straight(lo, hi+1, top+1, f) - _straight(lo, hi+1, bottom, f))//12

    up = _hull(upper, top, lo, hi)
    down = _hull(lower, -bottom, lo, hi)
    # Any one pair sum is an upper bound on U+V everywhere. Where it
    # fails we can jump straight to its first possible nonnegative x,
    # even across several changes of active line. Each failed retry
    # advances at least one chain, or proves the intersection empty.
    i = j = 0
    while True:
        _, a, b, d = up[i]
        _, p, q, r = down[j]
        slope = a*r + p*d
        offset = b*r + q*d
        if slope*lo + offset >= 0:
            break
        if slope <= 0:
            return 0
        lo = -(offset//slope)
        if lo > hi:
            return 0
        while i+1 < len(up) and up[i+1][0] <= lo:
            i += 1
        while j+1 < len(down) and down[j+1][0] <= lo:
            j += 1

    # Symmetric search from the right. Trim the popped pieces here
    # so summation starts at the correct final line on both chains.
    while True:
        _, a, b, d = up[-1]
        _, p, q, r = down[-1]
        slope = a*r + p*d
        offset = b*r + q*d
        if slope*hi + offset >= 0:
            break
        # The feasible lo lies to the left, so slope is negative.
        hi = offset//(-slope)
        while up[-1][0] > hi:
            up.pop()
        while down[-1][0] > hi:
            down.pop()

    # An identically zero pair bounds the entire feasible region.
    if not slope and not offset and a % d:
        return _line(lo, hi, a, b, d, c)
    total = _edge(up, lo, hi+1, True, f, fourth)
    if lower or bottom:
        total -= _edge(down, lo, hi+1, False, f, fourth)
    return total//12
