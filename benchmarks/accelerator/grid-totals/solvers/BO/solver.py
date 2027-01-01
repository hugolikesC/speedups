"""Cubic lattice sums using two independently integrated boundaries.

Write U for the least upper bound on y, and V for the least upper
bound on -y. Where U+V >= 0 the integer column is the half-open range
[-floor(V), 1+floor(U)). Its endpoints can be equal but cannot be out
of order. Thus a column too narrow to contain any integer contributes
zero automatically. Where U+V < 0 even the real column is empty.

The feasible real projection is an interval. After trimming to that
interval, sum each boundary on its own spans. A vertex of one boundary
never forces an extra evaluation of the other.
"""

from bisect import bisect_left


def _chain(lines, cap, lo, hi):
    """Minimize affine bounds over integer columns lo through hi."""
    if not lines:
        return [(lo, 0, cap, 1)]
    lines.append((0, 0, cap, 1))
    lines.sort()
    chain = []
    for _, a, b, d in lines:
        # Slopes decrease. The candidate can only take a suffix away
        # from the last winner. Test both ends before doing any division.
        while chain:
            start, p, q, r = chain[-1]
            drop = p*d-a*r
            gap = b*r-q*d
            if gap >= hi*drop:
                break
            if gap <= start*drop:
                chain.pop()
                continue
            # Strict improvement starts here. Parallel lines were already
            # settled by the two endpoint tests.
            chain.append((gap//drop+1, a, b, d))
            break
        else:
            chain.append((lo, a, b, d))
    return chain


def _trim(top, bottom, x, limit, direction):
    """Move an infeasible endpoint directly to the next possible column."""
    idx = 0 if direction > 0 else -1
    _, a, b, d = top[idx]
    _, p, q, r = bottom[idx]
    while True:
        gap = (a*x+b)*r + (p*x+q)*d
        if gap >= 0:
            return x
        gain = direction*(a*r+p*d)
        if gain <= 0:
            return limit+direction
        # Every valid pair of coordinates must satisfy this particular
        # pair of bounds. Jumping to its first possible crossing is safe.
        x += direction*((-gap-1)//gain+1)
        if direction*(x-limit) > 0:
            return x
        # Either the pair now accepts x or at least one edge changed.
        # Hence the number of jumps is bounded by the two chain sizes.
        key = (x+1,)
        _, a, b, d = top[bisect_left(top, key)-1]
        _, p, q, r = bottom[bisect_left(bottom, key)-1]


def _powers(lo, hi):
    """First four power sums over the closed interval."""
    before = lo*(lo-1)//2
    after = hi*(hi+1)//2
    first = after-before
    return (hi-lo+1, first, (after*(2*hi+1)-before*(2*lo-1))//3,
            first*(after+before))


def _box(lo, hi, low, high, c):
    nx, x, xx, xxx = _powers(lo, hi)
    ny, y, yy, yyy = _powers(low, high)
    return (nx*(c[0]*ny+c[2]*y+c[5]*yy+c[9]*yyy)
            + x*(c[1]*ny+c[4]*y+c[8]*yy)
            + xx*(c[3]*ny+c[7]*y) + xxx*c[6]*ny)


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo, hi, low, high = 0, width-1, 0, height-1
    mixed = []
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
                high = min(high, w//v)
            else:
                low = max(low, -(w//-v))
        else:
            mixed.append((u, v, w))
    if lo > hi or low > high:
        return 0
    if not mixed:
        return _box(lo, hi, low, high, c)

    # A shorter outer axis bounds the lengths passed to the floor sums.
    swap = high-low < hi-lo
    if swap:
        lo, hi, low, high = low, high, lo, hi
        c = (c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6])
    if hi == lo:
        for u, v, w in mixed:
            if swap:
                u, v = v, u
            if v > 0:
                high = min(high, (w-u*lo)//v)
            else:
                low = max(low, -((w-u*lo)//-v))
        return _box(lo, hi, low, high, c) if low <= high else 0
    up, down = [], []
    for u, v, w in mixed:
        if swap:
            u, v = v, u
        # Prune a redundant half-plane at the worst rectangle corner.
        # Clip the outer interval using the most favorable y.
        best, worst = (low, high) if v > 0 else (high, low)
        if u > 0:
            if u*hi+v*worst <= w:
                continue
            hi = min(hi, (w-v*best)//u)
        else:
            if u*lo+v*worst <= w:
                continue
            lo = max(lo, -((w-v*best)//-u))
        if lo > hi:
            return 0
        d = abs(v)
        # Distinct slopes differ by at least 1/10**30. Scaling by
        # 2**100 before floor division therefore gives an exact sort key.
        group = up if v > 0 else down
        group.append(((u << 100)//d, -u, w, d))
    if not up and not down:
        return _box(lo, hi, low, high, c)

    top = _chain(up, high, lo, hi)
    bottom = _chain(down, -low, lo, hi)
    if up and down:
        # U+V is concave, so testing both trimmed ends suffices.
        lo = _trim(top, bottom, lo, hi, 1)
        if lo > hi:
            return 0
        hi = _trim(top, bottom, hi, lo, -1)
        if lo > hi:
            return 0

    # F(x,t) = 12 times the sum of the cost over 0 <= y < t.
    # Its coefficients of t, t², t³, t⁴ are cubics, quadratics,
    # linear functions and constants in x, respectively.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    A, B, C, D = 12*s-6*y+2*yy, 12*x-6*xy+2*xyy, 12*xx-6*xxy, 12*xxx
    E, F, G = 6*(y-yy)+3*yyy, 6*(xy-xyy), 6*xxy
    H, I, J = 4*yy-6*yyy, 4*xyy, 3*yyy
    answer = 0
    for sign, chain in ((1, top), (-1, bottom)):
        end = hi+1
        for start, a, b, d in reversed(chain):
            if start >= end:
                continue
            k = max(start, lo)
            if sign > 0:
                b += d
            else:
                # -floor(V) = floor((d-1-numerator)/d).
                a, b = -a, d-1-b
            if not a or end == k+1:
                t = (a*k+b)//d
                if t:
                    n, sx, sx2, sx3 = _powers(k, end-1)
                    answer += sign*t*(n*(A+t*(E+t*(H+t*J)))
                                      + sx*(B+t*(F+t*I)) + sx2*(C+t*G) + sx3*D)
            elif a % d == 0:
                # For t = p*x+q, F/t is a cubic in the original x.
                # Contract its coefficients with moments of t*x**j.
                p, q = a//d, b//d
                n, sx, sx2, sx3 = _powers(k, end-1)
                h0, h1 = H+q*J, I+p*J
                g0, g1, g2 = E+q*h0, F+p*h0+q*h1, G+p*h1
                part = ((A+q*g0)*(q*n+p*sx) + (B+p*g0+q*g1)*(q*sx+p*sx2)
                        + (C+p*g1+q*g2)*(q*sx2+p*sx3))
                lead = D+p*g2
                if lead:
                    m = k+end-1
                    z = n*n-1
                    # Center the interval at m/2. Odd centered moments vanish.
                    sx4 = n*(15*m*m*(m*m+2*z) + z*(3*z-4))//240
                    part += lead*(q*sx3+p*sx4)
                answer += sign*part
            else:
                # Shift x by k to pay for a single sum per active piece.
                # The floor numerator is shifted by exactly the same k.
                if k:
                    weights = (0, 0, A+k*(B+k*(C+k*D)), 0, B+k*(2*C+3*k*D),
                               E+k*(F+k*G), 0, C+3*k*D, F+2*k*G, H+k*I,
                               0, D, G, I, J)
                else:
                    weights = (0, 0, A, 0, B, E, 0, C, F, H, 0, D, G, I, J)
                answer += sign*fourth(end-k, a, b+a*k, d, weights)
            if k == lo:
                break
            end = k
    return answer//12
