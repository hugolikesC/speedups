"""Sum a cubic tariff on an integer staircase by transposing its strips."""


def _linear(n, a, b, d):
    """Only the unweighted floor sum is needed in this case."""
    total = 0
    sign = 1
    while n > 1:
        m, a = divmod(a, d)
        flip = a + a > d
        if flip:
            # Round the slope up. The remaining floor now has opposite sign.
            m += 1
            a = d - a
            b = d - 1 - b
        if m:
            total += sign * m * n * (n - 1) // 2
        if flip:
            sign = -sign
        if b < 0 or b >= d:
            k, b = divmod(b, d)
            total += sign * k * n
        if not a:
            return total
        # Count each strip from the right. With a*n+b = d*h+r,
        # strip h-i contains floor((d*i+r)/a) points for 0 <= i < h.
        n, b = divmod(a * n + b, d)
        a, d = d, a
    return total + sign * (b // d) if n else total


def solve(n, a, b, d, c):
    if not n:
        return 0
    if n == 1:
        y = b // d
        return c[0] + y * (c[2] + y * (c[5] + y * c[9]))

    # Remove the part independent of the rounded quantity once.
    base = c[0] * n
    if c[1] or c[3] or c[6]:
        t = n * (n - 1) // 2
        base += c[1] * t
        if c[3]:
            base += c[3] * t * (2 * n - 1) // 3
        if c[6]:
            base += c[6] * t * t
    cubic = c[7] or c[8] or c[9]
    if not (cubic or c[4] or c[5]):
        return base + c[2] * _linear(n, a, b, d) if c[2] else base

    # Carry six times the remaining expression in the integral basis
    # p*y + 2*q*x*y + r*y^2 + 6*u*x^2*y + 6*v*x*y^2 + 2*w*y^3.
    p, q, r = 6 * c[2], 3 * c[4], 6 * c[5]
    u, v, w = c[7], c[8], 3 * c[9]
    total = 0
    while n > 1:
        m, a = divmod(a, d)
        k = 0
        if b < 0 or b >= d:
            k, b = divmod(b, d)
        # y = m*x+k +/- z, with z a nonnegative increasing staircase.
        # The identity -floor(t/d) = floor((d-1-t)/d) preserves ties.
        flip = a + a > d
        if flip:
            m += 1
            a, b = d - a, d - 1 - b
        h = (a * (n - 1) + b) // d
        j = k - h if flip else k + h

        # First charge the top z=h everywhere. Compute the moments
        # Y, xY, Y^2 and, if needed, x^2Y, xY^2, Y^3 for Y=m*x+j.
        if m or j:
            t = n * (n - 1) // 2
            squares = t * (2 * n - 1) // 3
            y = m * t + j * n
            xy = m * squares + j * t
            yy = m * xy + j * y
            total += p * y + 2 * q * xy + r * yy
            if cubic:
                xxy = m * t * t + j * squares
                xyy = m * xxy + j * xy
                total += 6 * (u * xxy + v * xyy) + 2 * w * (m * xyy + j * yy)
        if not h:
            break

        # Substitute k, then m*x, retaining only terms that depend on z.
        # If the intercept has no whole units its shift costs nothing.
        if cubic:
            if k:
                p += 2 * k * (r + 3 * w * k)
                q += 6 * v * k
                r += 6 * w * k
            if m:
                q += r * m
                u += m * (2 * v + w * m)
                v += w * m
            if flip:
                p, q, u, w = -p, -q, -u, -w
            # Subtract each missing strip i by summing the difference
            # P(x,i+1)-P(x,i) over x from zero to L(i)-1. The weights
            # in our basis absorb the halves and sixths of the power sums.
            edge = q + 3 * v
            p, q, r = edge - p - r - 2 * w - u, 3 * (v - w) - r, 3 * u - edge
            u, v, w = -w, -v, -u
        else:
            if k:
                p += 2 * k * r
            q += m * r
            if flip:
                p, q = -p, -q
            p, q, r = q - p - r, -r, -q

        # L(i) is the first x with z(x) >= i+1. Its denominator is
        # the residual slope, strictly positive here and at most d/2.
        n, a, b, d = h, d, d - b + a - 1, a
    if n == 1:
        # One final strip has index zero, so only pure y terms survive.
        y = b // d
        total += y * (p + y * (r + 2 * w * y))
    return base + total // 6
