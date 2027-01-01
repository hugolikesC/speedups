"""Sum a cubic over clipped grid columns, using only active edges.

For each integer x, let U bound y above and N bound -y above. Both are
minima of rational affine functions. Insert constraints in their supplied
order. A new line wins where it lies below every active line, an interval
of columns. Splice just that interval into the corresponding envelope.

The real column is feasible where U+N >= 0. This set is an interval by
concavity. Starting at each end, an infeasible pair of active lines lets
us jump to the first column where that pair permits a solution. Each jump
finishes or crosses at least one edge start. A feasible real column can
still contain no integer. In that case floor(U)+1 equals -floor(N), so
the two discrete primitives cancel without any special search for points.

Integrate each envelope separately to avoid splitting one edge whenever
the other changes. For k constraints, clipping uses O(k²) integer work
and O(k) storage, followed by at most k+2 rounded polynomial sums.
"""

from bisect import bisect_left


def _insert(chain, width, p, q, r):
    """Insert (p*x+q)/r into a minimum envelope of (start,a,b,d)."""
    lo, hi = 0, width
    for _, a, b, d in chain:
        # New wins strictly if slope*x > offset. Leave ties with the old
        # line, so inserting duplicates does not fragment the envelope.
        slope = a*r - p*d
        offset = q*d - b*r
        if slope > 0:
            if slope*lo <= offset:
                lo = offset//slope + 1
                if lo >= hi:
                    return
        elif slope < 0:
            if slope*(hi-1) <= offset:
                hi = -(offset//(-slope))
                if hi <= lo:
                    return
        elif offset >= 0:
            return

    # The domain and all starts are integral. A tuple (lo,) sorts before
    # any existing segment starting at lo.
    i = bisect_left(chain, (lo,))
    edge = (lo, p, q, r)
    if hi == width:
        chain[i:] = [edge]
        return
    j = bisect_left(chain, (hi,), i)
    if j < len(chain) and chain[j][0] == hi:
        chain[i:j] = [edge]
    else:
        _, a, b, d = chain[j-1]
        chain[i:j] = [edge, (hi, a, b, d)]


def _domain(top, bottom, lo, hi):
    """Clip inclusive endpoints using globally valid affine bounds."""
    while lo <= hi:
        _, a, b, d = top[bisect_left(top, (lo+1,))-1]
        _, p, q, r = bottom[bisect_left(bottom, (lo+1,))-1]
        step, base = a*r+p*d, b*r+q*d
        if step*lo + base >= 0:
            break
        if step <= 0:
            return 0, 0
        lo = -(base//step)
    while lo <= hi:
        _, a, b, d = top[bisect_left(top, (hi+1,))-1]
        _, p, q, r = bottom[bisect_left(bottom, (hi+1,))-1]
        step, base = a*r+p*d, b*r+q*d
        if step*hi + base >= 0:
            return lo, hi+1
        if step >= 0:
            break
        hi = base//(-step)
    return 0, 0


def _integrate(chain, lo, end, upper, weights, fourth):
    result = 0
    for start, a, b, d in reversed(chain):
        if end == lo:
            break
        if start >= end:
            continue
        if start < lo:
            start = lo
        n = end-start
        end = start

        # The top primitive includes floor(U). The bottom primitive ends
        # just before -floor(N). Move x=0 to this segment's first column.
        b += a*start
        if upper:
            b += d
        else:
            a, b = -a, d-1-b
        if 0 <= b < d and 0 <= b + a*(n-1) < d:
            continue
        A, B, C, D, E, F, G, H, I, J = weights
        if start:
            A += start*(B + start*(C + start*D))
            B += start*(2*C + 3*start*D)
            C += 3*start*D
            E += start*(F + start*G)
            F += 2*start*G
            H += start*I
        if n == 1:
            v = b//d
            result += v*(A + v*(E + v*(H + v*J)))
            continue
        # If the residual never crosses an integer, even a rational
        # edge gives an affine sequence on this segment. Its increments
        # can only be u or u+1, so the endpoint test is exact.
        u, rem = divmod(a, d)
        v, phase = divmod(b, d)
        if rem and phase + rem*(n-1) >= d:
            if phase < (d-rem)*(n-1):
                coeff = (0, 0, A, 0, B, E, 0, C, F, H, 0, D, G, I, J)
                result += fourth(n, a, b, d, coeff)
                continue
            u += 1

        # Here t = u*x+v. Combine the polynomial in t from the inside
        # out, then apply the first four sums of powers.
        s1 = n*(n-1)//2
        s2 = s1*(2*n-1)//3
        s3 = s1*s1
        if not u:
            result += v*(n*(A + v*(E + v*(H + v*J)))
                         + s1*(B + v*(F + v*I)) + s2*(C + v*G) + s3*D)
        else:
            s4 = s2*(6*s1-1)//5
            g, h = H+v*J, I+u*J
            e, f, k = E+v*g, F+u*g+v*h, G+u*h
            result += ((n*v + u*s1)*(A + v*e)
                       + (s1*v + u*s2)*(B + u*e + v*f)
                       + (s2*v + u*s3)*(C + u*f + v*k)
                       + (s3*v + u*s4)*(D + u*k))
    return result


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    lo, hi = 0, width-1
    top = [(0, 0, height-1, 1)]
    bottom = [(0, 0, 0, 1)]
    for u, v, w in rules:
        if v > 0:
            _insert(top, width, -u, w, v)
        elif v < 0:
            _insert(bottom, width, -u, w, -v)
        else:
            if u > 0:
                hi = min(hi, w//u)
            elif u < 0:
                lo = max(lo, -(w//(-u)))
            elif w < 0:
                return 0
            if lo > hi:
                return 0
    lo, end = _domain(top, bottom, lo, hi)
    if lo >= end:
        return 0

    # 12 times the column sum for 0 <= y < t, grouped by powers of t
    # as t*(A+Bx+Cx²+Dx³ + t*(E+Fx+Gx² + t*(H+Ix+tJ))).
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    weights = (12*s-6*y+2*yy, 12*x-6*xy+2*xyy, 12*xx-6*xxy, 12*xxx,
               6*y-6*yy+3*yyy, 6*xy-6*xyy, 6*xxy, 4*yy-6*yyy, 4*xyy, 3*yyy)
    result = _integrate(top, lo, end, True, weights, fourth)
    if len(bottom) != 1 or bottom[0][1:] != (0, 0, 1):
        result -= _integrate(bottom, lo, end, False, weights, fourth)
    return result//12
