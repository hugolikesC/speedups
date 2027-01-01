"""Sum a cubic along a floor line by transposing its weighted unit strips."""


def solve(n, a, b, d, c):
    if not n:
        return 0
    c0, c1, c2, c3, c4, c5, c6, c7, c8, c9 = c
    if n == 1:
        y = b // d
        return c0 + y * (c2 + y * (c5 + y * c9))

    # Remove the terms independent of y. The remaining charge is the
    # signed sum of W(x,j) for 0 <= j < y, extended by reversal for y < 0.
    # W is the difference between the charges at j+1 and j.
    # W(x,j) = p + q*x + r*j + s*x*x + t*x*j + u*j*j.
    sx = n * (n - 1) // 2
    sx2 = sx * (2 * n - 1) // 3
    total = c0 * n + c1 * sx + c3 * sx2 + c6 * sx * sx
    cubic = c7 or c8 or c9
    mixed = c4 or c5 or cubic
    if not (mixed or c2):
        return total
    p, q, r = c2 + c5 + c9, c4 + c8, 2 * c5 + 3 * c9
    s, t, u = c7, 2 * c8, 3 * c9

    # Only try to shrink wide denominators. A leftover b % g contributes
    # less than one numerator unit after division, even when b is negative.
    if d >= 1 << 30 and a:
        from math import gcd
        g = gcd(a, d)
        if g > 1:
            a, b, d = a // g, b // g, d // g

    sign = 1
    while True:
        k, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d if a else 0
        # Sum full columns up to the affine ceiling Y = k*x + m.
        m = v + h
        sy = k * sx + m * n
        term = p * sy
        if mixed:
            sxy = k * sx2 + m * sx
            sy2 = k * sxy + m * sy
            term += q * sxy + r * ((sy2 - sy) // 2)
            if cubic:
                sx2y = k * sx * sx + m * sx2
                sxy2 = k * sx2y + m * sxy
                sy3 = k * sxy2 + m * sy2
                term += s * sx2y + t * ((sxy2 - sxy) // 2)
                term += u * ((2 * sy3 - 3 * sy2 + sy) // 6)
        total += sign * term
        if not h:
            return total

        # Remove the unfilled part. At height j it is exactly the prefix
        # x < (d*j + d - b + a - 1) // a. Transpose its coordinates,
        # replacing W(x,j) by W(x,j+k*x+v) with x now the inner variable.
        if cubic:
            slope = r + 2 * v * u
            p, q, r = p + v * (r + v * u), slope, q + k * slope + v * t
            s, t, u = u, t + 2 * k * u, s + k * (t + k * u)
        elif mixed:
            p, q, r = p + v * r, r, q + k * r
        n, a, b, d = h, d, d - b + a - 1, a
        sign = -sign
        sx = n * (n - 1) // 2
        if mixed:
            sx2 = sx * (2 * n - 1) // 3
