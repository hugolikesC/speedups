"""Sum a cubic over a rectangular grid clipped by closed half-planes.

One oblique cut leaves full columns and a ramp. For several, take the
minimum bounds on y and -y. Their sum must be nonnegative. This clips
x to an interval on which each edge needs one sum, independent of the
opposite chain. In a thin column with no integer rows the upper and
lower prefix lengths coincide, so the two primitives cancel exactly.
"""

from math import gcd


def _box(l, r, b, t, c):
    """Product moments about the midpoint of each inclusive interval."""
    n, m, X, Y = r-l+1, t-b+1, l+r, b+t
    s, x, y, xx, xy, yy, u, v, w, z = c
    base = 2*s + X*x + Y*y
    if not (xx or xy or yy or u or v or w or z):
        return n*m*base//2
    # For 2*x-X the odd means vanish and the second mean is (n^2-1)/3.
    A, B = X*X, Y*Y
    P, Q = A+n*n-1, B+m*m-1
    return n*m*(12*base + 6*X*Y*xy + (P+2*A)*(2*xx+Y*v)
                + (Q+2*B)*(2*yy+X*w) + 3*(X*P*u+Y*Q*z))//24


def _strip(l, r, a, b, d, c, fourth, origin=0, down=False):
    """For each x, take floor((a*x+b)/d) rows from origin in one direction."""
    b += a*l
    span = r-l
    first, last = b//d, (a*span+b)//d
    if first == last:  # monotonicity certifies a rectangle
        if not first:
            return 0
        base = origin-first+1 if down else origin
        return _box(l, r, base, base+first-1, c)

    s, x, y, xx, xy, yy, u, v, w, z = c
    if not (x or y or xx or xy or yy or u or v or w or z):
        # Steps can take two consecutive values. An integer mean forces one.
        if (last-first) % span == 0:
            return s*(span+1)*(first+last)//2
        return fourth(span+1, a, b, d, (0, 0, s)+(0,)*12)
    # Translate once so a subinterval needs just one call.
    if l:
        s += l*(x+l*(xx+l*u))
        x += l*(2*xx+3*l*u)
        y += l*(xy+l*v)
        xx, xy, yy = xx+3*l*u, xy+2*l*v, yy+l*w
    if origin:
        h = origin
        s += h*(y+h*(yy+h*z))
        x += h*(xy+h*w)
        y += h*(2*yy+3*h*z)
        xx, xy, yy = xx+h*v, xy+2*h*w, yy+3*h*z
    if down:
        y, xy, v, z = -y, -xy, -v, -z
    # Sum local powers at y=0,...,T-1 using a common denominator of 12.
    f = (0, 0, 12*s-6*y+2*yy, 0, 12*x-6*xy+2*w, 6*(y-yy)+3*z,
         0, 12*xx-6*v, 6*(xy-w), 4*yy-6*z, 0, 12*u, 6*v, 4*w, 3*z)
    return fourth(span+1, a, b, d, f)//12


def _one(l, r, b, t, u, v, w, c, fourth):
    # Integrate along the smaller divisor. Measure each column from
    # the easier end so even a lower cut needs just one primitive.
    if abs(u) < abs(v):
        l, r, b, t, u, v = b, t, l, r, v, u
        c = (c[0], c[2], c[1], c[5], c[4], c[3], c[9], c[8], c[7], c[6])
    origin = b if v > 0 else t
    d = abs(v)
    any_row = w-v*origin
    full = any_row-d*(t-b)
    ans = 0
    if u > 0:
        r = min(r, any_row//u)
        last = min(r, full//u)
        if last >= l:
            ans = _box(l, last, b, t, c)
            l = last+1
    else:
        l = max(l, -(any_row//(-u)))
        first = max(l, -(full//(-u)))
        if first <= r:
            ans = _box(first, r, b, t, c)
            r = first-1
    if l <= r:
        ans += _strip(l, r, -u, any_row+d, d, c, fourth, origin, v < 0)
    return ans


def _chain(lines, l, r):
    """Minimum of real affine bounds at integer columns, in start order."""
    if len(lines) > 2:
        # Distinct slopes differ by at least 10^-30, greater than 2^-100.
        lines.sort(key=lambda e: (e[0]<<100)//e[2], reverse=True)
    elif len(lines) == 2 and lines[1][0] > 0:
        lines.reverse()  # the first line is horizontal
    edges = []
    for a, b, d in lines:
        while edges:
            start, p, q, h = edges[-1]
            rate, bias = p*d-a*h, q*d-b*h
            if not rate:
                if bias <= 0:
                    cut = r+1
                    break
            else:
                # First integer at which the new line is no higher.
                cut = -(bias//rate)
                if cut > start:
                    break
            edges.pop()
        else:
            cut = l
        if cut <= r:
            edges.append((cut, a, b, d))
    return edges


def _project(top, bottom, l, r):
    # An active pair imposes a necessary linear inequality everywhere.
    # Intersecting these suffices because every column has an active pair.
    i, j, exact = 0, 0, None
    while l <= r:
        _, a, b, d = top[i]
        _, p, q, h = bottom[j]
        slope, offset = a*h+p*d, b*h+q*d
        if slope > 0:
            l = max(l, -(offset//slope))
        elif slope < 0:
            r = min(r, offset//(-slope))
        elif offset < 0:
            return 1, 0, None
        elif not offset:
            exact = a, b, d  # opposite bounds force y=(a*x+b)/d globally
        x = top[i+1][0] if i+1 < len(top) else r+1
        y = bottom[j+1][0] if j+1 < len(bottom) else r+1
        if x > r and y > r:
            break
        i += x <= y
        j += y <= x
    return l, r, exact


def _line(l, r, a, b, d, c):
    """Only columns with a*x+b divisible by d lie on this exact edge."""
    g = gcd(a, d)
    if b % g:
        return 0
    a, b, d = a//g, b//g, d//g
    l += (-b*pow(a, -1, d)-l) % d
    if l > r:
        return 0
    n = (r-l)//d+1
    X = 2*l+(n-1)*d
    Y = (a*X+2*b)//d
    # Twice each point is (X+d*i,Y+a*i) for i=1-n,3-n,...,n-1.
    # In eight times the cubic only constant and square terms survive.
    s, x, y, xx, xy, yy, u, v, w, z = c
    k = 8*s+4*(x*X+y*Y)+X*X*(2*xx+u*X+v*Y)+Y*Y*(2*yy+w*X+z*Y)+2*xy*X*Y
    q = d*d*(2*xx+3*u*X+v*Y)+2*d*a*(xy+v*X+w*Y)+a*a*(2*yy+w*X+3*z*Y)
    return n*(3*k+(n*n-1)*q)//24


def _integrate(edges, l, r, upper, c, fourth):
    answer = 0
    for start, a, b, d in reversed(edges):
        if start > r:
            continue
        # The upper endpoint is floor(U)+1 exclusive. The lower is
        # ceil(-V) = -floor(V) inclusive, with V the bound on -y.
        a, b = (a, b+d) if upper else (-a, d-1-b)
        answer += _strip(max(l, start), r, a, b, d, c, fourth)
        if start <= l:
            break
        r = start-1
    return answer


def solve(width, height, rules, c, fourth):
    if not width or not height or not any(c):
        return 0
    l = b = 0
    r, t = width-1, height-1
    mixed = []
    for rule in rules:
        u, v, w = rule
        if u and v:
            mixed.append(rule)
        elif u > 0:
            r = min(r, w//u)
        elif u < 0:
            l = max(l, -(w//(-u)))
        elif v > 0:
            t = min(t, w//v)
        elif v < 0:
            b = max(b, -(w//(-v)))
        elif w < 0:
            return 0
    if l > r or b > t:
        return 0
    if not mixed:
        return _box(l, r, b, t, c)
    if len(mixed) == 1:
        return _one(l, r, b, t, *mixed[0], c, fourth)
    top, bottom = [(0, t, 1)], [(0, -b, 1)]
    for u, v, w in mixed:
        near, far = (l, r) if u > 0 else (r, l)
        low, high = (b, t) if v > 0 else (t, b)
        if u*near+v*low > w:
            return 0
        if u*far+v*high <= w:
            continue
        (top if v > 0 else bottom).append((-u, w, abs(v)))
    if len(top)+len(bottom) == 2:
        return _box(l, r, b, t, c)
    if len(top)+len(bottom) == 3:
        a, w, d = (top if len(top) == 2 else bottom)[1]
        return _one(l, r, b, t, -a, d if len(top) == 2 else -d, w, c, fourth)
    top, bottom = _chain(top, l, r), _chain(bottom, l, r)
    l, r, exact = _project(top, bottom, l, r)
    if l > r:
        return 0
    if exact:
        return _line(l, r, *exact, c)
    return (_integrate(top, l, r, True, c, fourth)
            - _integrate(bottom, l, r, False, c, fourth))
