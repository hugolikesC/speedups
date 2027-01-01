"""Sum a cubic over clipped integer columns using two minimum envelopes.

Reflect the lower constraints in y=0. They now bound -y from above,
just as the other constraints bound y. Call the two minima U and V.
Real columns exist where U+V >= 0, a single interval by concavity.
There the admissible integers run from -floor(V) through floor(U).
Even on a thin strip these ends can miss by only one, so the difference
of the two polynomial prefixes is already zero on every empty column.

Once the projection is found, sum each chain separately. A breakpoint
on one side never requires another floor sum on the opposite side.
For k rules, sorting takes O(k log k) work. Each line enters a chain
once, and each active line needs at most one call to the summation
routine. Storage for the two chains is O(k).
"""


def _chain(lines, lo, hi):
    """Return the active minimum and its first integer x for each run."""
    if len(lines) == 1:
        return [(lo, *lines[0])]
    if len(lines) == 2:
        a, b, d = lines[0]
        p, q, r = lines[1]
        if a*r < p*d:
            lines.reverse()
    else:
        # Distinct slopes are separated by at least 1/10**30. Scaling
        # by 2**100 and taking floors therefore orders them exactly.
        lines.sort(key=lambda line: (line[0] << 100)//line[2], reverse=True)
    chain = []
    for a, b, d in lines:
        while chain:
            start, p, q, r = chain[-1]
            drop = p*d - a*r
            gap = b*r - q*d
            if gap <= drop*start:
                chain.pop()
                continue
            # The old line owns any tie inside its run. Parallel lines
            # that start higher can never take over.
            cut = gap//drop + 1 if drop else hi
            break
        else:
            cut = lo
        if cut < hi:
            chain.append((cut, a, b, d))
    return chain


def _projection(top, bottom, lo, hi):
    # Every pair must have nonnegative sum everywhere feasible. Check
    # just the pairs that attain the minimum somewhere, in merged order.
    i = j = 0
    limit = hi
    while True:
        _, a, b, d = top[i]
        _, p, q, r = bottom[j]
        slope = a*r + p*d
        offset = b*r + q*d
        if slope > 0:
            cut = -(offset//slope)
            if cut > lo:
                lo = cut
        elif slope < 0:
            cut = offset//(-slope) + 1
            if cut < hi:
                hi = cut
        elif offset < 0:
            return lo, lo
        if lo >= hi:
            return lo, lo
        up = top[i+1][0] if i+1 < len(top) else limit
        down = bottom[j+1][0] if j+1 < len(bottom) else limit
        if up >= hi and down >= hi:
            return lo, hi
        if up <= down:
            i += 1
        if down <= up:
            j += 1


def _moments(lo, hi):
    """Sums of powers zero through three on [lo,hi)."""
    a, b = lo*(lo-1)//2, hi*(hi-1)//2
    return hi-lo, b-a, (b*(2*hi-1)-a*(2*lo-1))//3, (b-a)*(b+a)


def _side(chain, reflect, lo, hi, weights, fourth):
    # The primitive P(x,t) is 12 times the sum for 0 <= y < t.
    # For the upper edge use floor(U)+1. For the reflected edge use
    # -floor(V), converting the negation to a floor at positive divisor.
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
    value = 0
    for start, a, b, d in reversed(chain):
        if start >= hi:
            continue
        if start < lo:
            start = lo
        if reflect:
            a, b = -a, d-1-b
        else:
            b += d
        n = hi-start
        if n == 1:
            x = start
            t = (a*x+b)//d
            value += t*(A+x*(B+x*(C+x*D)) +
                        t*(E+x*(F+x*G)+t*(H+x*I+t*J)))
        elif not a:
            t = b//d
            if t:
                _, x, xx, xxx = _moments(start, hi)
                value += t*(n*(A+t*(E+t*(H+t*J))) + x*(B+t*(F+t*I)) +
                            xx*(C+t*G) + xxx*D)
        elif d == 1:
            # For t=a*x+b substitute directly in P/t. Multiplication by
            # t then pairs each coefficient with two adjacent moments.
            h, i = H+b*J, I+a*J
            e, f, g = E+b*h, F+a*h+b*i, G+a*i
            l0, l1 = start*(start-1)//2, hi*(hi-1)//2
            q0, q1 = l0*(2*start-1)//3, l1*(2*hi-1)//3
            x, xx = l1-l0, q1-q0
            xxx = x*(l0+l1)
            value += ((A+b*e)*(b*n+a*x) + (B+a*e+b*f)*(b*x+a*xx)
                      + (C+a*f+b*g)*(b*xx+a*xxx))
            if D or g:
                xxxx = (q1*(6*l1-1) - q0*(6*l0-1))//5
                value += (D+a*g)*(b*xxx+a*xxxx)
        elif start:
            # Translate x only. One callback handles the whole run even
            # if it starts near the end of a very wide grid.
            h = start
            shifted = (0, 0, A+h*(B+h*(C+h*D)), 0, B+h*(2*C+3*h*D),
                       E+h*(F+h*G), 0, C+3*h*D, F+2*h*G, H+h*I,
                       0, D, G, I, J)
            value += fourth(n, a, b+a*h, d, shifted)
        else:
            value += fourth(n, a, b, d, weights)
        hi = start
        if hi == lo:
            break
    return value


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo, hi, low, high = 0, width, 0, height-1
    mixed = []
    for rule in rules:
        u, v, w = rule
        if not v or height == 1:
            if u > 0:
                hi = min(hi, w//u+1)
            elif u < 0:
                lo = max(lo, -(w//(-u)))
            elif w < 0:
                return 0
        elif not u or width == 1:
            if v > 0:
                high = min(high, w//v)
            else:
                low = max(low, -(w//(-v)))
        else:
            mixed.append(rule)
    if lo >= hi or low > high:
        return 0

    top, bottom = [(0, high, 1)], [(0, -low, 1)]
    for u, v, w in mixed:
        # The easier horizontal edge gives a necessary x bound. If the
        # harder one also passes at the worst x, the rule is redundant.
        if v > 0:
            easy, hard, target = low, high, top
        else:
            easy, hard, target = high, low, bottom
        bound = w - v*easy
        if u > 0:
            hi = min(hi, bound//u+1)
            worst = hi-1
        else:
            lo = max(lo, -(bound//(-u)))
            worst = lo
        if lo >= hi:
            return 0
        if u*worst + v*hard > w:
            # An integral slope lets us tighten the intercept exactly
            # for all grid points, including on the reflected side.
            den = abs(v)
            if den > 1 and u % den == 0:
                target.append((-u//den, w//den, 1))
            else:
                target.append((-u, w, den))

    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    if len(top) == len(bottom) == 1:
        m, p, q, r = _moments(lo, hi)
        n, t, u, v = _moments(low, high+1)
        return (m*(s*n+y*t+yy*u+yyy*v) + p*(x*n+xy*t+xyy*u)
                + q*(xx*n+xxy*t) + r*xxx*n)

    top = _chain(top, lo, hi)
    bottom = _chain(bottom, lo, hi)
    # Each edge already satisfies the opposite horizontal bound over
    # the clipped x range. Only two nonconstant sides need comparison.
    lower_moves = bottom[0][1] or len(bottom) > 1
    if lower_moves and (top[0][1] or len(top) > 1):
        lo, hi = _projection(top, bottom, lo, hi)
        if lo >= hi:
            return 0

    # Power sums give P(x,t+1) - P(x,t) = 12*c(x,t).
    weights = (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy,
               0, 12*xx-6*xxy, 6*xy-6*xyy, 4*yy-6*yyy,
               0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    result = _side(top, False, lo, hi, weights, fourth)
    if low or lower_moves:
        result -= _side(bottom, True, lo, hi, weights, fourth)
    return result//12
