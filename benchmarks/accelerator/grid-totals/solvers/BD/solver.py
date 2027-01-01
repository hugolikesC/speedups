"""Exact cubic totals in a convex grid region.

Reduce parallel constraints to the tightest bound on each primitive
integer normal. If a linear form has at most three possible levels,
sum directly along its lattice lines. Otherwise build two lower
envelopes, one bounding y and one bounding -y. Clip their common
projection once so each surviving edge needs only a single sum,
even across changes of the opposite edge.
"""

from math import gcd


def _moments(lo, hi):
    # Consecutive integer powers, orders zero through three, inclusive.
    n = hi-lo+1
    m = hi+lo
    t = n*n-1
    return n, n*m//2, n*(3*m*m+t)//12, n*m*(m*m+t)//8


def _rectangle(x0, x1, y0, y1, c):
    n, x, xx, xxx = _moments(x0, x1)
    m, y, yy, yyy = _moments(y0, y1)
    return (n*(m*c[0] + y*c[2] + yy*c[5] + yyy*c[9])
            + x*(m*c[1] + y*c[4] + yy*c[8])
            + xx*(m*c[3] + y*c[7]) + xxx*m*c[6])


def _band(u, v, low, high, bounds, limit, c):
    """Sum on the few possible levels of u*x+v*y, without rounding edges."""
    if v < 0:
        u, v, low, high = -u, -v, -high, -low
    # For v>0, choose the unique starting x in [0,v). Every solution
    # then adds k*(v,-u). The vertical case has u=1 and runs up a column.
    dx, dy = (v, -u) if v else (0, 1)
    inverse = pow(u, -1, v) if v > 1 else 0
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    a, b, e = dx*dx, dx*dy, dy*dy
    base = 2*(xx*a + xy*b + yy*e)
    cx = 3*xxx*a + 2*xxy*b + xyy*e
    cy = xxy*a + 2*xyy*b + 3*yyy*e
    answer = 0
    for level in range(low, high+1):
        if v:
            i = level*inverse % v
            j = (level-u*i)//v
        else:
            i, j = level, 0
        lo, hi = 0, limit
        for (p, q), w in bounds.items():
            step = p*dx+q*dy
            left = w-p*i-q*j
            if step > 0:
                hi = min(hi, left//step)
            elif step < 0:
                lo = max(lo, -(left//(-step)))
            elif left < 0:
                hi = lo-1
            if hi < lo:
                break
        if hi < lo:
            continue
        # Double the coordinates about their midpoint (X,Y). Along the
        # line the offsets are (dx,dy)*t with t=1-n,3-n,...,n-1.
        # Odd powers cancel. Sum(t²)=n*(n²-1)/3 in the scaled cubic.
        n = hi-lo+1
        X, Y = 2*i+(lo+hi)*dx, 2*j+(lo+hi)*dy
        mid = (8*s + X*(4*x+X*(2*xx+X*xxx))
               + Y*(4*y+X*(2*xy+X*xxy)+Y*(2*yy+X*xyy+Y*yyy)))
        answer += n*(3*mid + (n*n-1)*(base + cx*X + cy*Y))
    return answer//24


def _chain(lines, lo, hi):
    if len(lines) == 1:
        return [(lo, *lines[0]), (hi+1, 0, 0, 1)]
    # Each line is (a*x+b)/d. Distinct slopes differ by at least
    # 1/10**30, so 100 fractional bits sort them exactly.
    lines.sort(key=lambda t: (t[0] << 100)//t[2], reverse=True)
    hull = []
    for a, b, d in lines:
        while hull:
            x, p, q, r = hull[-1]
            # First integer x where the new line is at least as tight.
            start = -((q*d-b*r)//(p*d-a*r))
            if start > x:
                break
            hull.pop()
        else:
            start = lo
        if start <= hi:
            hull.append((start, a, b, d))
    hull.append((hi+1, 0, 0, 1))
    return hull


def _projection(top, bottom, lo, hi):
    # The sum of the two minima is concave, so its nonnegative
    # superlevel set is one interval. Intersect with the integers.
    i = j = 0
    first, last = hi+1, lo-1
    while lo <= hi:
        _, a, b, d = top[i]
        _, p, q, r = bottom[j]
        u, v = top[i+1][0], bottom[j+1][0]
        stop = min(u, v)
        m, t = a*r+p*d, b*r+q*d
        left, right = lo, stop-1
        if m > 0:
            left = max(left, -(t//m))
        elif m < 0:
            right = min(right, t//(-m))
        elif t < 0:
            right = lo-1
        if left <= right:
            first = min(first, left)
            last = right
        i += u == stop
        j += v == stop
        lo = stop
    return first, last


def _edges(chain, lo, hi, upper, f, c, fourth):
    total = 0
    for k in range(len(chain)-1):
        start, a, b, d = chain[k]
        x = max(lo, start)
        end = min(hi+1, chain[k+1][0])
        if x >= end:
            continue
        # F uses an exclusive upper endpoint. For the bottom edge,
        # -floor(t/d) equals floor((-t+d-1)/d).
        if upper:
            b += d
        else:
            a, b = -a, d-1-b
        b += a*x
        n = end-x
        t = b//d
        if not a or (b+a*(n-1))//d == t:
            if t:
                total += 12*_rectangle(x, end-1, 0, t-1, c)
            continue
        # Translate only the x-dependent coefficients into local coordinates.
        if x:
            weights = (0, 0, f[2]+x*(f[4]+x*(f[7]+x*f[11])), 0,
                       f[4]+x*(2*f[7]+3*x*f[11]), f[5]+x*(f[8]+x*f[12]),
                       0, f[7]+3*x*f[11], f[8]+2*x*f[12], f[9]+x*f[13],
                       0, f[11], f[12], f[13], f[14])
        else:
            weights = f
        total += fourth(n, a, b, d, weights)
    return total


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    if not rules:
        return _rectangle(0, width-1, 0, height-1, c)
    bounds = {(1, 0): width-1, (-1, 0): 0, (0, 1): height-1, (0, -1): 0}
    prefer_rows = 0
    for u, v, w in rules:
        g = gcd(u, v)
        if not g:
            if w < 0:
                return 0
            continue
        if g > 1:
            # The left side is a multiple of g, even for negative data.
            u, v, w = u//g, v//g, w//g
        key = u, v
        old = bounds.get(key)
        if old is None:
            prefer_rows += (abs(u) == 1) - (abs(v) == 1)
        elif old <= w:
            continue
        bounds[key] = w
    if prefer_rows > 0:
        # Choose the orientation with more integral slopes. Each such
        # edge can be summed without a Euclidean descent.
        bounds = {(v, u): w for (u, v), w in bounds.items()}
        c = (c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6])
    x0, x1 = -bounds[-1, 0], bounds[1, 0]
    y0, y1 = -bounds[0, -1], bounds[0, 1]
    if x0 > x1 or y0 > y1:
        return 0
    if len(bounds) == 4:
        return _rectangle(x0, x1, y0, y1, c)
    top, bottom = [(0, y1, 1)], [(0, -y0, 1)]
    gap, band = 3, None
    if x1-x0 < gap:
        gap, band = x1-x0, (1, 0, x0, x1)
    if y1-y0 < gap:
        gap, band = y1-y0, (0, 1, y0, y1)
    for (u, v), w in bounds.items():
        if not u or not v:
            continue
        xmin, xmax = (x0, x1) if u > 0 else (x1, x0)
        ymin, ymax = (y0, y1) if v > 0 else (y1, y0)
        if u*xmax + v*ymax <= w:
            continue
        corner = u*xmin + v*ymin
        low = max(corner, -bounds.get((-u, -v), -corner))
        if low > w:
            return 0
        if w-low < gap:
            gap, band = w-low, (u, v, low, w)
        (top if v > 0 else bottom).append((-u, w, abs(v)))
    if len(top) == len(bottom) == 1:
        return _rectangle(x0, x1, y0, y1, c)
    if band:
        return _band(*band, bounds, max(width, height)-1, c)
    top, bottom = _chain(top, x0, x1), _chain(bottom, x0, x1)
    lo, hi = _projection(top, bottom, x0, x1)
    if lo > hi:
        return 0
    # F(x,t)=12*sum_{0<=y<t} P(x,y). A nonnegative real gap may
    # contain no integer. In that case both exclusive endpoints agree.
    s, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    f = (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*xyy, 6*y-6*yy+3*yyy,
         0, 12*xx-6*xxy, 6*xy-6*xyy, 4*yy-6*yyy, 0, 12*xxx, 6*xxy, 4*xyy, 3*yyy)
    return (_edges(top, lo, hi, True, f, c, fourth)
            - _edges(bottom, lo, hi, False, f, c, fourth))//12
