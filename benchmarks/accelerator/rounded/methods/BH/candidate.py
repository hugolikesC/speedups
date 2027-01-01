"""Exact totals of cubic prices involving one rounded quantity."""


def _linear(n, a, b, d):
    # Only sum(y) is needed. Count the remaining cells from the opposite edge.
    total = 0
    while n > 2:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        total += n * (u * (n - 1) + 2 * v) // 2
        top = a * n + b
        if top < d:
            return total
        n, b = divmod(top, d)
        a, d = d, a
    return total + b // d + ((a + b) // d if n == 2 else 0)


def solve(n, a, b, d, c):
    if n == 0:
        return 0
    c0, c1, c2, c3, c4, c5, c6, c7, c8, c9 = c
    if n <= 4:
        y = b // d
        first = c0 + y * (c2 + y * (c5 + c9 * y))
        if n == 1:
            return first
        y = (a + b) // d
        result = first + c0 + c1 + c3 + c6 + y * (c2 + c4 + c7 + y * (c5 + c8 + c9 * y))
        if n == 2:
            return result
        for x in range(2, n):
            y = (a * x + b) // d
            result += c0 + x * (c1 + x * (c3 + x * c6))
            result += y * (c2 + x * (c4 + x * c7) + y * (c5 + c8 * x + c9 * y))
        return result

    # Sum the ordinary polynomial once. A constant floor folds into it.
    if not a:
        y = b // d
        c0 += y * (c2 + y * (c5 + c9 * y))
        c1 += y * (c4 + c8 * y)
        c3 += y * c7
    tri = n * (n - 1) // 2
    base = c0 * n + c1 * tri
    if c3:
        base += c3 * tri * (2 * n - 1) // 3
    if c6:
        base += c6 * tri * tri
    if not a:
        return base
    cubic = c7 or c8 or c9
    if not (cubic or c4 or c5):
        return base + c2 * _linear(n, a, b, d) if c2 else base

    # Keep six times the remaining price in the integral basis
    # A*y + 2*B*x*y + 6*C*x*x*y + D*y*y + 6*E*x*y*y + 2*F*y*y*y.
    A, B, C, D, E, F = 6*c2, 3*c4, c7, 6*c5, c8, 3*c9
    acc = 0
    while n > 4:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        # y = u*x + v + sign*floor((a*x+b)/d). Choose the nearer integer
        # so the denominator after transposition is at most half as large.
        sign = 1
        if 2 * a > d:
            u, a, b, sign = u + 1, d - a, d - 1 - b, -1
        h = (a * (n - 1) + b) // d
        z = v + sign * h
        K = B + u * D
        # Begin with the price on the affine line y = u*x + z.
        if cubic:
            W = E + u * F
            M = C + u * (E + W)
            p0 = z * (A + z * (D + 2 * F * z))
            p1 = u * A + 2 * z * (K + 3 * z * W)
            p2 = u * (B + K) + 6 * z * M
            p3 = 2 * u * (3 * C + u * (2 * E + W))
            acc += p0 * n + tri * (p1 + tri * p3)
        else:
            p2 = u * (B + K)
            acc += n * z * (A + z * D) + tri * (u * A + 2 * z * K)
        if p2:
            acc += p2 * tri * (2 * n - 1) // 3
        if not h:
            return base + acc // 6

        # Subtract each strip's price increment on x in [0,L), where
        # L is the first position attaining strip t+1. Summing powers
        # 0, 1 and 2 of x gives a new price in t and L in the same basis.
        # The increment at t=0 is sign*(Q + 2*N*x + 6*M*x*x).
        q = 2 * v + sign
        if cubic:
            N = K + 3 * q * W
            Q = A + q * D + (6 * v * (v + sign) + 2) * F
            A, B, C = sign * (N - M - Q), 3 * W - D - 3 * q * F, -sign * F
            D, E, F = sign * (3 * M - N), -W, -sign * M
        else:
            A, B, D = sign * (K - A - q * D), -D, -sign * K
        n, a, b, d = h, d, d - b + a - 1, a
        tri = n * (n - 1) // 2

    # The final few terms need no further strip transformations.
    for x in range(n):
        y = (a * x + b) // d
        acc += y * (A + x * (2 * B + 6 * C * x) + y * (D + 6 * E * x + 2 * F * y))
    return base + acc // 6
