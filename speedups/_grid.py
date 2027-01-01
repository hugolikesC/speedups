"""Exact cubic sum on a grid clipped by closed half-planes.

Keep two lists of disjoint integer spans. One gives the least upper
bound on y, the other the least upper bound on -y. Their sum is concave,
so real feasibility projects to one interval. A feasible real column
may still be empty after rounding. Its two discrete prefixes then agree.

For m rules, the two hulls cost O(m log m) integer operations in total.
Each surviving sloping span needs at most one rounded polynomial sum.
A separate path handles up to three columns or rows without sorting.
"""


def _chain(lines, cap, left, right):
    """Minimum of (b-u*x)/d. Each entry starts at its first integer x."""
    if not lines:
        return [(left, 0, cap, 1), (right,)]
    lines.append((0, 0, cap, 1))
    lines.sort()
    spans = []
    for _, u, b, d in lines:
        while spans:
            start, v, e, f = spans[-1]
            # New line wins at x exactly when step*x >= gap.
            step = u*f - v*d
            gap = b*f - e*d
            if gap > step*start:
                break
            spans.pop()
        if not spans:
            start = left
        elif gap > step*(right - 1):
            # Includes parallel lines with a worse intercept.
            continue
        else:
            start = 1 + (gap - 1)//step
        spans.append((start, u, b, d))
    spans.append((right,))
    return spans


def _project(high, low, left, right):
    """Intersect x with each relevant pair's necessary half-line."""
    i = j = 0
    while True:
        _, u, b, d = high[i]
        _, v, e, f = low[j]
        # Even outside this pair's overlap its inequality is necessary.
        # Inside the overlap it is sufficient for a real vertical slice.
        slope = u*f + v*d
        offset = b*f + e*d
        if slope > 0:
            stop = offset//slope + 1
            if stop < right:
                right = stop
        elif slope < 0:
            start = -(offset//-slope)
            if start > left:
                left = start
        elif offset < 0:
            return 0, 0
        p = high[i+1][0]
        q = low[j+1][0]
        if left >= right or (right <= p and right <= q):
            return left, right
        if p <= q:
            i += 1
        if q <= p:
            j += 1


def _powers(start, stop):
    """Sums of powers 0 to 3 on [start, stop)."""
    a = start*(start-1)//2
    b = stop*(stop-1)//2
    return stop-start, b-a, (b*(2*stop-1) - a*(2*start-1))//3, (b-a)*(b+a)


def _thin(width, height, rules, c):
    """Clip at most three slices directly and sum each as a cubic."""
    flip = height < width
    if flip:
        width, height = height, width
        a, e, b, h, g, f, p, m, k, j = c
    else:
        a, b, e, f, g, h, j, k, m, p = c
    total = 0
    for x in range(width):
        start, stop = 0, height
        for u, v, w in rules:
            if flip:
                u, v = v, u
            z = w - u*x
            if v > 0:
                stop = min(stop, z//v + 1)
            elif v < 0:
                start = max(start, -(z//-v))
            elif z < 0:
                stop = 0
                break
        if start < stop:
            n, y, yy, yyy = _powers(start, stop)
            total += (n*(a+x*(b+x*(f+x*j))) + y*(e+x*(g+x*k))
                      + yy*(h+x*m) + yyy*p)
    return total


def _sum(spans, left, right, upper, poly, fourth):
    """Evaluate the prefix polynomial once per surviving edge span."""
    _, _, A, _, B, E, _, C, F, H, _, D, G, I, J = poly
    total = 0
    for i in range(len(spans)-1):
        start, u, b, d = spans[i]
        stop = spans[i+1][0]
        if start >= right:
            break
        if stop <= left:
            continue
        if start < left:
            start = left
        if stop > right:
            stop = right
        # The upper prefix ends after floor(U). The lower prefix ends
        # just before -floor(V), the first permitted integer.
        if upper:
            a, b = -u, b+d
        else:
            a, b = u, d-1-b
        if start + 1 == stop:
            t = (a*start + b)//d
            x = start
            total += t*(A+x*(B+x*(C+x*D)) + t*(E+x*(F+x*G)+t*(H+x*I+t*J)))
            continue
        if not a:
            t = b//d
            if t:
                n, x, xx, xxx = _powers(start, stop)
                total += t*(n*(A+t*(E+t*(H+t*J))) + x*(B+t*(F+t*I))
                            + xx*(C+t*G) + xxx*D)
            continue
        # Translate x to start at zero. This avoids a second Euclidean
        # reduction for a prefix which would just be subtracted again.
        if start:
            s = start
            weights = (0, 0, A+s*(B+s*(C+s*D)), 0, B+s*(2*C+3*s*D),
                       E+s*(F+s*G), 0, C+3*s*D, F+2*s*G, H+s*I,
                       0, D, G, I, J)
            b += a*s
        else:
            weights = poly
        total += fourth(stop-start, a, b, d, weights)
    return total


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    if rules and (width <= 3 or height <= 3):
        return _thin(width, height, rules, c)
    left, right = 0, width
    top, bottom = height-1, 0
    high, low = [], []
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
                top = min(top, w//v)
            else:
                bottom = max(bottom, -(w//-v))
        else:
            # A rule true at the maximizing corner cannot affect any
            # later subset of this box.
            if u*(right-1 if u > 0 else left) + v*(top if v > 0 else bottom) <= w:
                continue
            # Distinct fractions u/d differ by at least 1/10**30,
            # more than 2**-100. These integer sort keys are exact.
            if v > 0:
                high.append(((u << 100)//v, u, w, v))
            else:
                low.append(((u << 100)//-v, u, w, -v))
    if left >= right or bottom > top:
        return 0

    a, b, e, f, g, h, j, k, m, p = c
    if not high and not low:
        nx, x, xx, xxx = _powers(left, right)
        ny, y, yy, yyy = _powers(bottom, top+1)
        return (nx*(ny*a + y*e + yy*h + yyy*p) + x*(ny*b + y*g + yy*m)
                + xx*(ny*f + y*k) + xxx*ny*j)

    high = _chain(high, top, left, right)
    low = _chain(low, -bottom, left, right)
    left, right = _project(high, low, left, right)
    if left >= right:
        return 0

    # 12 times the discrete primitive P(x,t) = sum of c(x,y) for y<t
    # starting from y=0. Each power sum factors out one t.
    poly = (0, 0, 12*a-6*e+2*h, 0, 12*b-6*g+2*m, 6*e-6*h+3*p, 0,
            12*f-6*k, 6*g-6*m, 4*h-6*p, 0, 12*j, 6*k, 4*m, 3*p)
    total = _sum(high, left, right, True, poly, fourth)
    if len(low) > 2 or low[0][1] or low[0][2]:
        total -= _sum(low, left, right, False, poly, fourth)
    return total//12
