"""One-call sums of a cubic in x and a rounded affine quantity y."""


def _linear(n, a, b, d):
    # Count unit strips above zero after removing the signed affine part.
    # Reversing both axes leaves another floor sum with positive sign.
    total = 0
    while True:
        m, a = divmod(a, d)
        v, b = divmod(b, d)
        total += n * ((n - 1) * m + 2 * v) // 2
        top = a * n + b
        if top < d:
            return total
        n, b = divmod(top, d)
        a, d = d, a


def _quadratic(n, a, b, d, p, q, r):
    # Twice the remaining cost is y*(p + 2*q*x + r*y).
    total = 0
    subtract = False
    while n > 1:
        m, a = divmod(a, d)
        v, b = divmod(b, d)
        height = (a * (n - 1) + b) // d
        h = v + height
        tri = n * (n - 1) // 2
        slope = q + m * r
        value = n * h * (p + h * r) + tri * (m * p + 2 * h * slope)
        if m:
            value += tri * (2 * n - 1) // 3 * m * (q + slope)
        total = total - value if subtract else total + value
        if not height:
            return total // 2
        p, q, r = p + (2 * v + 1) * r - slope, r, slope
        n, a, b, d = height, d, d - b + a - 1, a
        subtract = not subtract
    y = b // d
    value = y * (p + y * r)
    return (total - value if subtract else total + value) // 2


def _cubic(n, a, b, d, p, q, r, s, t, u):
    # Six times the remaining cost is
    # y*(p + 3*q*x + 3*s*x*x + 3*y*(r + t*x) + u*y*y).
    total = 0
    subtract = False
    while n > 1:
        m, a = divmod(a, d)
        v, b = divmod(b, d)
        height = (a * (n - 1) + b) // d
        h = v + height

        # With y=m*x+v+z the mixed cubic coefficients are 3*S and 3*T.
        # The x**3 coefficient is m*(S+stem+s), reusing both products.
        T = t + m * u
        stem = s + m * t
        S = stem + m * T
        mr = m * r
        slope = q + mr
        Q = slope + mr
        tri = n * (n - 1) // 2
        # Coefficients of 1, x, 3*x*x and x**3 on y=m*x+h.
        f0 = h * (p + h * (3 * r + h * u))
        f1 = m * p + 3 * h * (Q + h * T)
        f2 = m * slope + h * S
        f3 = m * (S + stem + s)
        value = n * f0 + tri * (f1 + (2 * n - 1) * f2 + tri * f3)
        total = total - value if subtract else total + value
        if not height:
            return total // 6

        # Strip j is missing on x < L = (d*j + d-b+a-1)//a.
        # Summing the cost increment over that prefix gives a new
        # polynomial in (j,L). The numerator of R has the parity of
        # q+t-s, initially even and updated to 2*(r+v*u).
        odd = 2 * v + 1
        R = (Q + odd * T - S) // 2
        p += 3 * (odd * r + v * (v + 1) * u - R) + u - S
        q, r = 2 * r + odd * u - T, R
        s, t, u = u, T, S
        n, a, b, d = height, d, d - b + a - 1, a
        subtract = not subtract
    y = b // d
    value = y * (p + y * (3 * r + y * u))
    return (total - value if subtract else total + value) // 6


def solve(n, a, b, d, c):
    if not n:
        return 0
    c0, c1, p, c3, q, r, c6, s, t, u = c
    if n <= 2:
        y = b // d
        start = c0 + y * (p + y * (r + y * u))
        if n == 1:
            return start
        # At index one all powers of x equal one.
        z = (a + b) // d
        return start + c0 + c1 + c3 + c6 + z * (p + q + s + z * (r + t + z * u))

    base = n * c0
    if c1 or c3 or c6:
        tri = n * (n - 1) // 2
        base += tri * (c1 + tri * c6)
        if c3:
            base += tri * (2 * n - 1) // 3 * c3
    if s or t or u:
        return base + _cubic(n, a, b, d, 6 * p, 2 * q, 2 * r, 2 * s, 2 * t, 6 * u)
    if q or r:
        return base + _quadratic(n, a, b, d, 2 * p, q, 2 * r)
    return base + p * _linear(n, a, b, d) if p else base
