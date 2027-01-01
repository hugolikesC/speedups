"""Exact cubic charges on a rectangular grid clipped by integer half planes.

Work with the exclusive top and inclusive bottom of each column. Build the
minimum of the top lines and the minimum of the negated bottom lines before
rounding. Their sum is concave. Where positive, the two floors give counts
whose difference is nonnegative, including zero in a thin strip. Elsewhere
there can be no points. Clip the x range once so opposite edge changes never
split an otherwise intact sum. Each sloping span needs at most one callback.

With m rules, the two sorts take O(m log m) comparisons. Each line enters
and leaves its chain at most once. The merge and scratch space are linear
in m. Constant charges need only Euclidean floor sums. Affine spans use
power sums directly, even when a fractional slope happens to round straight.
"""


def _chain(lines, cap, left, right):
    """Minimum envelope as (first integer x, slope, intercept, divisor)."""
    if not lines:
        return [(left, 0, cap, 1)]
    if len(lines) == 1:
        lines.insert(0 if lines[0][0] < 0 else 1, (0, cap, 1))
    else:
        lines.append((0, cap, 1))
        # Different rational slopes are at least 1/10**30 apart. This key
        # preserves strict order even when both slopes round to one float.
        lines.sort(key=lambda e: (e[0] << 100) // e[2], reverse=True)
    chain = []
    for a, b, d in lines:
        while chain:
            x, p, q, s = chain[-1]
            rise = p*d - a*s
            gap = b*s - q*d
            if gap <= rise*x:
                chain.pop()
                continue
            start = right if not rise else (gap + rise - 1) // rise
            break
        else:
            start = left
        if start < right:
            chain.append((start, a, b, d))
    return chain


def _count(n, a, b, d):
    """Sum floors for a constant charge by exchanging levels and columns."""
    if not a:
        return n * (b // d)
    total = 0
    while True:
        slope, a = divmod(a, d)
        base, b = divmod(b, d)
        total += n * (2*base + (n-1)*slope) // 2
        # The residual is nonnegative and starts at zero. Reverse the
        # levels 1..floor((a*n+b)/d) and count columns reaching each one.
        if not a:
            return total
        n, b = divmod(a*n + b, d)
        if not n:
            return total
        a, d = d, a


def _box(left, right, bottom, top, c):
    """Use coordinate independence and symmetry about each midpoint."""
    nx, ny = right-left, top-bottom
    if not any(c[1:]):
        return nx*ny*c[0]
    h, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    # Twice the means and twelve times the variances. Third central
    # moments vanish, so all ten expectations have denominator dividing 24.
    a, b = left+right-1, bottom+top-1
    p, q = nx*nx-1, ny*ny-1
    aa, bb = a*a, b*b
    value = (24*h + 12*(a*x + b*y) + 6*a*b*xy
             + (3*aa+p)*(2*xx + b*xxy) + (3*bb+q)*(2*yy + a*xyy)
             + 3*(a*(aa+p)*xxx + b*(bb+q)*yyy))
    return nx*ny*value//24


def _edge(start, n, a, b, d, poly, fourth):
    """Sum the scaled primitive with the span translated to a local origin."""
    b += a*start
    if poly is None:
        return _count(n, a, b, d)
    A, B, C, D, E, F, G, H, I, J = poly

    # A floor is affine here if the residual steps are all zero or all
    # one. Its two endpoints suffice since each residual step is 0 or 1.
    r, phase = divmod(b, d)
    if n == 1 or not a:
        slope = 0
    else:
        slope, rem = divmod(a, d)
        last = phase + rem*(n-1)
        if last >= d:
            slope = slope + 1 if last >= d*(n-1) else None
    if slope == 0 and not r:
        return 0

    if start:
        A += start*(B + start*(C + start*D))
        B += start*(2*C + 3*start*D)
        C += 3*start*D
        E += start*(F + start*G)
        F += 2*start*G
        H += start*I
    if slope is None:
        weights = (0, 0, A, 0, B, E, 0, C, F, H, 0, D, G, I, J)
        return fourth(n, a, b, d, weights)

    one = n*(n-1)//2
    two = one*(2*n-1)//3
    three = one*one
    if not slope:
        return r*(n*(A + r*(E + r*(H + r*J))) + one*(B + r*(F + r*I))
                  + two*(C + r*G) + three*D)

    # Moment of x^i t^(k+1) = r times moment (i,k) plus slope
    # times moment (i+1,k). Only the triangular set through degree 4 matters.
    four = two*(6*one-1)//5
    y0, y1 = r*n + slope*one, r*one + slope*two
    y2, y3 = r*two + slope*three, r*three + slope*four
    z0, z1, z2 = r*y0 + slope*y1, r*y1 + slope*y2, r*y2 + slope*y3
    w0, w1 = r*z0 + slope*z1, r*z1 + slope*z2
    return (A*y0 + B*y1 + C*y2 + D*y3 + E*z0 + F*z1 + G*z2
            + H*w0 + I*w1 + J*(r*w0 + slope*w1))


def solve(width, height, rules, c, fourth):
    """Sum the cubic specified by c over all eligible points."""
    if not width or not height or not any(c):
        return 0
    left = bottom = 0
    right, top = width, height
    up, down = [], []
    for u, v, w in rules:
        if not v:
            if u > 0:
                right = min(right, w//u + 1)
            elif u < 0:
                left = max(left, -(w//-u))
            elif w < 0:
                return 0
        elif not u:
            if v > 0:
                top = min(top, w//v + 1)
            else:
                bottom = max(bottom, -(w//-v))
        else:
            # At the origin the left side is zero. Depending on w, one
            # extreme corner can prove the rule redundant or impossible.
            if w >= 0:
                if (u*(width-1) if u > 0 else 0) + (v*(height-1) if v > 0 else 0) <= w:
                    continue
            elif (u*(width-1) if u < 0 else 0) + (v*(height-1) if v < 0 else 0) > w:
                return 0
            if v > 0:
                up.append((-u, w+v, v))
            else:
                # Negate (u*x-w+|v|-1)/|v| before building the envelope.
                # Restore its sign before rounding down to the first row.
                down.append((-u, w+v+1, -v))
    if left >= right or bottom >= top:
        return 0
    if not up and not down:
        return _box(left, right, bottom, top, c)

    upper = _chain(up, top, left, right)
    lower = _chain(down, -bottom, left, right)

    # Each visited pair supplies a globally necessary cut m*x+k > 0.
    # Visiting all overlapping pairs suffices since some pair is active
    # at every x. Equality of the real lines gives no integer rows.
    i = j = 0
    while True:
        _, a, b, d = upper[i]
        _, p, q, s = lower[j]
        m, k = a*s + p*d, b*s + q*d
        if m > 0:
            left = max(left, (-k)//m + 1)
        elif m < 0:
            right = min(right, (k-1)//-m + 1)
        elif k <= 0:
            return 0
        if left >= right:
            return 0
        if i+1 == len(upper):
            if j+1 == len(lower):
                break
            j += 1
        elif j+1 == len(lower) or upper[i+1][0] <= lower[j+1][0]:
            i += 1
        else:
            j += 1

    # 12 times the sum over 0 <= y < t, grouped by increasing power
    # of t (starting at 1), then by increasing power of x.
    h, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    if any(c[1:]):
        poly = (12*h-6*y+2*yy, 12*x-6*xy+2*xyy, 12*xx-6*xxy, 12*xxx,
                6*y-6*yy+3*yyy, 6*xy-6*xyy, 6*xxy,
                4*yy-6*yyy, 4*xyy, 3*yyy)
    else:
        poly = None

    total = 0
    for sign, chain in ((1, upper), (-1, lower)):
        stop = right
        for start, a, b, d in reversed(chain):
            if start >= stop:
                continue
            if start < left:
                start = left
            if a or b:
                total += sign*_edge(start, stop-start, sign*a, sign*b, d, poly, fourth)
            if start == left:
                break
            stop = start
    return total*h if poly is None else total//12
