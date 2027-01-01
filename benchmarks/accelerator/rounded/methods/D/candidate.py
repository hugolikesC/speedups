"""Exact totals of cubic costs with one rounded linear quantity."""


def _units(n, a, b, d):
    """Sum just the rounded units, with no higher moments."""
    total = 0
    while True:
        if not 0 <= a < d:
            slope, a = divmod(a, d)
            total += n * (n - 1) * slope // 2
        if not 0 <= b < d:
            offset, b = divmod(b, d)
            total += n * offset
        top = a * n + b
        if top < d + a:
            return total
        # Count horizontal strips in reverse. If top = h*d + r, strip
        # h-i contains floor((d*i+r)/a) positions for 0 <= i < h.
        n, b = divmod(top, d)
        if n == 1:
            return total + b // a
        a, d = d, a


def solve(n, a, b, d, c):
    if not n:
        return 0
    base, x, y, xx, xy, yy, xxx, xxy, xyy, yyy = c
    if n == 1:
        z = b // d
        return base + z * (y + z * (yy + z * yyy))
    if n == 2:
        lo, hi = b // d, (a + b) // d
        return (2*base + x + xx + xxx + lo*(y + lo*(yy + lo*yyy))
                + hi*(y + xy + xxy + hi*(yy + xyy + hi*yyy)))

    total = base * n
    if x or xx or xxx:
        sx = n * (n - 1) // 2
        total += sx * (x + xxx * sx)
        if xx:
            total += xx * (sx * (2*n - 1) // 3)
    if not (xy or yy or xxy or xyy or yyy):
        return total + y * _units(n, a, b, d) if y else total

    # Binomial basis, with C(v,j) the falling factorial divided by j!.
    # y*(p + q*x + r*C(x,2)) + C(y,2)*(s + t*x) + u*C(y,3).
    p, q, r = y + yy + yyy, xy + xxy + xyy, 2*xxy
    s, t, u = 2*yy + 6*yyy, 2*xyy, 6*yyy
    cubic = r or t or u

    while True:
        m, a = divmod(a, d)
        k, b = divmod(b, d)
        sx = n * (n - 1) // 2
        if m or k:
            # Write y = v + z with v = m*x + k and 0 <= a,b < d.
            # First sum the cost of v alone, including signed offsets.
            sx2 = sx * (2*n - 1) // 3
            sv = m*sx + k*n
            sxv = m*sx2 + k*sx
            pairs = (m*sxv + (k-1)*sv) // 2
            total += p*sv + q*sxv + s*pairs
            if cubic:
                sx2v = m*sx*sx + k*sx2
                xpairs = (m*sx2v + (k-1)*sxv) // 2
                triples = (m*xpairs + (k-2)*pairs) // 3
                total += r*((sx2v-sxv)//2) + t*xpairs + u*triples

            # Vandermonde's identity leaves the coefficients of z.
            p += s*k
            q += s*m
            if cubic:
                p += u*k*(k-1)//2
                q += t*(m+k) + u*m*(m+2*k-1)//2
                r += m*(2*t + m*u)
                s += k*u
                t += m*u

        height = (a*(n-1) + b) // d
        if not height:
            return total
        intercept = d - b + a - 1
        if height == 1:
            # z is one on a suffix and zero before it.
            start = intercept // a
            before = start * (start-1) // 2
            total += p*(n-start) + q*(sx-before)
            if r:
                total += r*((sx*(n-2) - before*(start-2))//3)
            return total

        # Sum the complete rectangle, then subtract the missing prefixes.
        # Each C(x,i)*C(z,j) maps to C(strip,j-1)*C(prefix,i+1).
        h2 = height * (height-1) // 2
        total += height*(p*n + q*sx) + h2*s*n
        if cubic:
            total += (r*height*(sx*(n-2)//3) + t*sx*h2
                      + u*n*(h2*(height-2)//3))
            r, t, u = -u, -t, -r
        p, q, s = -p, -s, -q
        n, a, b, d = height, d, intercept, a
