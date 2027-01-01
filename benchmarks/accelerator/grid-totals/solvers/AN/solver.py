"""Sum a cubic on the integer grid clipped by linear half-planes.

Build minima U and N of rational lines for y and -y respectively. The
real vertical section [-N(x), U(x)] exists exactly when U+N >= 0.
This is a conjunction of affine inequalities, one per pair of lines.
At an infeasible endpoint its two active lines give a violated inequality.
Jump to the first column it allows and discard obsolete lines. Once both
ends pass, the entire intervening real projection passes by convexity.

Over this projection the integer range has endpoints -floor(N) inclusive,
floor(U)+1 exclusive. They can coincide, even on many scattered columns,
but cannot occur in reverse order. Integrate each chain independently,
without splitting an edge whenever the other chain changes.

For k constraints the hull construction costs O(k log(k+1)) integer
operations. Each clipping jump either finishes or advances a chain.
Only nonintegral edges need a floor sum, at most one per mixed rule.
"""


def _chain(lines, bound, lo, hi):
    """Starts of the minimum pieces on the inclusive integer interval."""
    if not lines:
        return [(lo, 0, bound, 1)]
    lines.append((0, 0, bound, 1))
    lines.sort(reverse=True)
    hull = []
    for _, a, b, d in lines:
        while hull:
            start, p, q, r = hull[-1]
            # The new line wins from delta*x >= offset onward. Equal
            # slopes need no special division. Ties may use either line.
            delta = p*d - a*r
            offset = b*r - q*d
            if offset <= delta*start:
                hull.pop()
                continue
            if offset <= delta*hi:
                hull.append(((offset-1)//delta+1, a, b, d))
            break
        else:
            hull.append((lo, a, b, d))
    return hull


def _clip(upper, lower, lo, hi):
    i = j = 0
    while True:
        while i+1 < len(upper) and upper[i+1][0] <= lo:
            i += 1
        while j+1 < len(lower) and lower[j+1][0] <= lo:
            j += 1
        _, a, b, d = upper[i]
        _, p, q, r = lower[j]
        slope = a*r + p*d
        offset = b*r + q*d
        if slope*lo + offset >= 0:
            break
        if slope <= 0:
            return 1, 0
        lo = -(offset // slope)
        if lo > hi:
            return 1, 0

    while True:
        while upper[-1][0] > hi:
            upper.pop()
        while lower[-1][0] > hi:
            lower.pop()
        _, a, b, d = upper[-1]
        _, p, q, r = lower[-1]
        slope = a*r + p*d
        offset = b*r + q*d
        if slope*hi + offset >= 0:
            return lo, hi
        # This pair already holds at lo. Only a negative slope can fail.
        hi = offset // -slope


def _integrate(chain, lower, lo, hi, weights, fourth):
    # The polynomial is t*(A+Bx+Cx²+Dx³+t*(E+Fx+Gx²+t*(H+Ix+Jt))).
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = weights
    total = 0
    end = hi + 1
    for start, a, b, d in reversed(chain):
        if start < lo:
            start = lo
        if lower:
            a, b = -a, d-1-b
        else:
            b += d
        n = end - start
        if 1 < n <= d:
            # A small residual slope may stay in one bin throughout
            # this piece. Check its two extrema after removing a line.
            whole, rem = divmod(a, d)
            if rem*2 > d:
                whole, rem = whole+1, rem-d
            offset, residue = divmod(b+rem*start, d)
            if 0 <= residue + rem*(n-1) < d:
                a, b, d = whole, offset, 1
        if not a and not b:
            pass
        elif n == 1:
            t = (a*start+b)//d
            total += t * (A + start*(B + start*(C + start*D))
                          + t*(E + start*(F + start*G) + t*(H + start*I + t*J)))
        elif d == 1:
            # The endpoint is affine. Substitute it into the factor
            # multiplying t and use ordinary power sums on [start,end).
            if a:
                h0, h1 = H+b*J, I+a*J
                e0, e1, e2 = E+b*h0, F+a*h0+b*h1, G+a*h1
                g0, g1 = A+b*e0, B+a*e0+b*e1
                g2, g3 = C+a*e1+b*e2, D+a*e2
            else:
                g0 = A+b*(E+b*(H+b*J))
                g1 = B+b*(F+b*I)
                g2, g3 = C+b*G, D
            left = start*(start-1)//2
            right = end*(end-1)//2
            s1 = right-left
            total += g0*(n*b+a*s1)
            if g1 or g2 or g3:
                x2 = right*(2*end-1)
                y2 = left*(2*start-1)
                s2 = (x2-y2)//3
                total += g1*(s1*b+a*s2)
                if g2 or g3:
                    s3 = s1*(right+left)
                    total += g2*(s2*b+a*s3)
                    if g3:
                        s4 = (x2*(6*right-1)-y2*(6*left-1))//15
                        total += g3*(s3*b+a*s4)
        elif not start:
            total += fourth(n, a, b, d, weights)
        else:
            # Translate only x. One floor sum now handles the whole
            # segment, avoiding a second prefix through earlier columns.
            k = start
            shifted = (0, 0, A+k*(B+k*(C+k*D)), 0, B+k*(2*C+3*k*D),
                       E+k*(F+k*G), 0, C+3*k*D, F+2*k*G, H+k*I,
                       0, D, G, I, J)
            total += fourth(n, a, b+a*k, d, shifted)
        if start == lo:
            break
        end = start
    return total


def _moments(lo, hi):
    """Four sums of powers on an inclusive integer interval."""
    l, r = lo*(lo-1)//2, hi*(hi+1)//2
    return hi-lo+1, r-l, (r*(2*hi+1)-l*(2*lo-1))//3, (r-l)*(r+l)


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo, hi, bottom, top = 0, width-1, 0, height-1
    mixed = []
    balance = 0
    for rule in rules:
        u, v, w = rule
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
        elif w < u*(hi if u > 0 else lo) + v*(top if v > 0 else bottom):
            mixed.append(rule)
            balance += (u % v != 0) - (v % u != 0)
    if lo > hi or bottom > top:
        return 0
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    if not mixed:
        m, a, b, e = _moments(lo, hi)
        n, p, q, f = _moments(bottom, top)
        return (n*(s*m + x*a + xx*b + xxx*e) + p*(y*m + xy*a + xxy*b)
                + q*(yy*m + xyy*a) + f*yyy*m)

    # Prefer the direction with more integral slopes. Exchanging axes
    # also exchanges the corresponding monomials of the charge.
    swap = balance > 0
    if swap:
        lo, hi, bottom, top = bottom, top, lo, hi
        x, y, xx, yy, xxx, xxy, xyy, yyy = y, x, yy, xx, yyy, xyy, xxy, xxx
    up, down = [], []
    for u, v, w in mixed:
        if swap:
            u, v = v, u
        # Rank slopes by an exact integer key. Distinct rational
        # slopes differ by at least 1/10**30, greater than 2**-100.
        lines = up if v > 0 else down
        a, d = -u, abs(v)
        if d != 1 and not a % d:
            # Integer slope allows rounding the offset before clipping.
            a, w, d = a//d, w//d, 1
        lines.append(((a << 100)//d, a, w, d))

    upper = _chain(up, top, lo, hi)
    lower = _chain(down, -bottom, lo, hi)
    lo, hi = _clip(upper, lower, lo, hi)
    if lo > hi:
        return 0

    # Twelve times the sum of c(x,y) for y=0..t-1. The four univariate
    # primitives are t, t*(t-1)/2, t*(t-1)*(2*t-1)/6 and t²*(t-1)²/4.
    if y or xy or yy or xxy or xyy or yyy:
        scale = 12
        weights = (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy,
                   0, 12*xx-6*xxy, 6*xy-6*xyy, 4*yy-6*yyy,
                   0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    else:
        scale = 1
        weights = (0, 0, s, 0, x, 0, 0, xx, 0, 0, 0, xxx, 0, 0, 0)
    answer = _integrate(upper, False, lo, hi, weights, fourth)
    if len(lower) != 1 or lower[0][1] or bottom:
        answer -= _integrate(lower, True, lo, hi, weights, fourth)
    return answer // scale
