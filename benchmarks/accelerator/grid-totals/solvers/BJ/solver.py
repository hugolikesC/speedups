"""Sum a cubic over the lattice points of a clipped rectangle.

Store an inclusive integer x interval for each supporting edge. Insert a
new inequality by testing it on each surviving edge. One crossing then
updates both supports or clips the entire projection. No sorting, vertex
construction or merging of upper and lower subdivisions is needed.

For real lower and upper ordinates L <= U, the integer column is the range
[ceil(L), floor(U)+1). Its endpoints may coincide, even on a long narrow
strip. Each edge contributes its own signed prefix independently. Thus
each support needs at most one rounded sum, regardless of empty columns.
For k inequalities the clipping takes O(k²) integer operations and O(k)
storage. No term in the clipping work scales with either grid dimension.
"""

from math import gcd


def _box(x0, x1, y0, y1, c):
    """Separated power sums on an inclusive integer rectangle."""
    w, h = x1-x0+1, y1-y0+1
    l, r = x0*(x0-1)//2, x1*(x1+1)//2
    b, t = y0*(y0-1)//2, y1*(y1+1)//2
    x, y = r-l, t-b
    xx = (r*(2*x1+1) - l*(2*x0-1))//3
    yy = (t*(2*y1+1) - b*(2*y0-1))//3
    return (h*(c[0]*w + x*(c[1]+c[6]*(r+l)) + xx*c[3])
            + y*(w*(c[2]+c[9]*(t+b)) + x*c[4] + xx*c[7])
            + yy*(w*c[5]+x*c[8]))


def _sum(edges, xmin, xmax, c, fourth):
    # F(x,t) = 12 * sum(P(x,y), 0 <= y < t). Expand by powers of t.
    # t*(A+B*x+C*x²+D*x³ + t*(E+G*x+H*x² + t*(I+J*x+K*t))).
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    A, B = 12*s-6*y+2*yy, 12*x-6*xy+2*xyy
    C, D = 12*xx-6*xxy, 12*xxx
    E, G, H = 6*y-6*yy+3*yyy, 6*(xy-xyy), 6*xxy
    I, J, K = 4*yy-6*yyy, 4*xyy, 3*yyy
    result = 0
    for a, b, d, upper, lo, hi in edges:
        if lo < xmin:
            lo = xmin
        if hi > xmax:
            hi = xmax
        if lo > hi:
            continue
        # Change to x=lo+i. An upper edge includes its floor, whereas
        # a lower edge removes everything strictly below its ceiling.
        n = hi-lo+1
        offset = b + lo*a + d - (not upper)
        if not a and not offset:
            continue
        if lo:
            u = A + lo*(B+lo*(C+lo*D))
            v = B + lo*(2*C+3*lo*D)
            w = C + 3*lo*D
            e, g, k = E+lo*(G+lo*H), G+2*lo*H, I+lo*J
        else:
            u, v, w, e, g, k = A, B, C, E, G, I

        # Reduced slopes with d>1 have both kinds of step in d steps.
        # On a shorter span, removing the integral slope leaves steps
        # of 0 or 1. Their sum detects whether all of them coincide.
        if d == 1:
            m, t = a, offset
        elif n > d:
            m = None
        else:
            m, rem = divmod(a, d)
            t, phase = divmod(offset, d)
            last = phase + rem*(n-1)
            if last >= d:
                m = None if last < d*(n-1) else m+1
        if m is None:
            weights = (0, 0, u, 0, v, e, 0, w, g, k, 0, D, H, J, K)
            value = fourth(n, a, offset, d, weights)
        elif n == 1:
            value = t*(u+t*(e+t*(k+t*K)))
        else:
            pair = n*(n-1)//2
            square = pair*(2*n-1)//3
            cube = pair*pair
            if not m:
                value = t*(n*(u+t*(e+t*(k+t*K))) + pair*(v+t*(g+t*J))
                           + square*(w+t*H) + cube*D)
            else:
                # Successive rows of moments sum i**j times (t+m*i)**p.
                f0, f1 = t*n+m*pair, t*pair+m*square
                f2 = t*square+m*cube
                f3 = t*cube+m*(square*(6*pair-1)//5)
                value = u*f0 + v*f1 + w*f2 + D*f3
                if e or g or H or k or J or K:
                    q0, q1, q2 = t*f0+m*f1, t*f1+m*f2, t*f2+m*f3
                    value += e*q0 + g*q1 + H*q2
                    if k or J or K:
                        r0, r1 = t*q0+m*q1, t*q1+m*q2
                        value += k*r0 + J*r1 + K*(t*r0+m*r1)
        result += value if upper else -value
    return result // 12


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    xmin = ymin = 0
    xmax, ymax = width-1, height-1
    mixed = []
    preference = 0
    for u, v, w in rules:
        if not v:
            if u > 0:
                xmax = min(xmax, w//u)
            elif u < 0:
                xmin = max(xmin, -(w//-u))
            elif w < 0:
                return 0
        elif not u:
            if v > 0:
                ymax = min(ymax, w//v)
            else:
                ymin = max(ymin, -(w//-v))
        else:
            # Tighten each bound to a multiple of the lattice spacing.
            common = gcd(u, v)
            if common > 1:
                u, v, w = u//common, v//common, w//common
            preference += (abs(u) == 1) - (abs(v) == 1)
            mixed.append((u, v, w))
    if xmin > xmax or ymin > ymax:
        return 0
    if not mixed:
        return _box(xmin, xmax, ymin, ymax, c)

    # Put the shorter projection first if it has at most two columns.
    # Otherwise pick the orientation with more integral slopes.
    swap = xmax-xmin > 1 and (ymax-ymin <= 1 or preference > 0)
    if swap:
        xmin, xmax, ymin, ymax = ymin, ymax, xmin, xmax
        c = (c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6])

    # Each record is [slope numerator, intercept numerator, positive
    # denominator, is upper, first column, last column].
    edges = [[0, ymax, 1, True, xmin, xmax], [0, ymin, 1, False, xmin, xmax]]
    for u, v, w in mixed:
        if swap:
            u, v = v, u
        upper = v > 0
        # Corner extrema eliminate redundant cuts before comparing edges.
        near, far = (xmin, xmax) if u > 0 else (xmax, xmin)
        if u*far + v*(ymax if upper else ymin) <= w:
            continue
        if u*near + v*(ymin if upper else ymax) > w:
            return 0

        lo, hi = xmin, xmax
        for old in edges:
            a, b, d, top, l, h = old
            if h < xmin or l > xmax or l > h:
                continue
            # At y=(a*x+b)/d the new constraint is M*x <= R.
            # Same side: the old edge owns ties. The new one may win
            # only on the strict complement. Opposite sides: a violation
            # rules out the entire column for this and all future edges.
            M, R = u*d + v*a, w*d - v*b
            if M > 0:
                cut = R//M
                if top == upper:
                    if cut >= hi:
                        break
                    if h > cut:
                        old[5] = cut
                    if lo <= cut:
                        lo = cut+1
                elif cut < xmax:
                    xmax = cut
                    if hi > cut:
                        hi = cut
            elif M < 0:
                cut = -(R//-M)
                if top == upper:
                    if cut <= lo:
                        break
                    if l < cut:
                        old[4] = cut
                    if hi >= cut:
                        hi = cut-1
                elif cut > xmin:
                    xmin = cut
                    if lo < cut:
                        lo = cut
            elif top == upper:
                if R >= 0:
                    break
                old[5] = -1
            elif R < 0:
                return 0
            if lo > hi:
                break
        else:
            if upper:
                edges.append([-u, w, v, True, lo, hi])
            else:
                edges.append([u, -w, -v, False, lo, hi])
        # An edge that has lost its entire interval is redundant forever.
        # Its side already has an equal or tighter bound at each remaining x.
        if xmin > xmax:
            return 0
    if len(edges) == 2:
        return _box(xmin, xmax, ymin, ymax, c)
    return _sum(edges, xmin, xmax, c, fourth)
