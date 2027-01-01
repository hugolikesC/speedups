"""Exact cubic costs on a rounded affine line."""


def _floors(n, a, b, d):
    # For a lone y term the unweighted floor sum needs no power sums.
    total = 0
    while True:
        if a < 0 or a >= d:
            q, a = divmod(a, d)
            total += q * (n * (n - 1) // 2)
        if b < 0 or b >= d:
            q, b = divmod(b, d)
            total += q * n
        end = a * n + b
        if end < d:
            return total
        if end < 2 * d:
            return total + (end - d) // a
        # Counting backwards from the top strip exchanges the two axes.
        n, b = divmod(end, d)
        a, d = d, a


def solve(n, a, b, d, c):
    if not n:
        return 0
    k, x, A, xx, B, C, xxx, D, E, F = c
    if n <= 2:
        y = b // d
        first = k + y * (A + y * (C + y * F))
        if n == 1:
            return first
        y = (a + b) // d
        return first + k + x + xx + xxx + y * (A + B + D + y * (C + E + y * F))
    t = n * (n - 1) // 2
    base = k * n + x * t
    if xx:
        base += xx * (t * (2 * n - 1) // 3)
    if xxx:
        base += xxx * t * t
    if not a:
        y = b // d
        return base + y * (n * (A + y * (C + y * F)) + t * (B + y * E)
                           + D * (t * (2 * n - 1) // 3))
    if not (B or C or D or E or F):
        return base + A * _floors(n, a, b, d) if A else base

    # Only y*(A+B*x+C*y+D*x*x+E*x*y+F*y*y) remains. Keep one fixed
    # denominator for the whole descent, including all transposed costs.
    cubic = D or E or F
    scale = 6 if cubic else 2
    A, B, C = scale * A, scale * B, scale * C
    D, E, F = scale * D, scale * E, scale * F
    total = 0
    while True:
        u, a = divmod(a, d)
        if 2 * a > d:
            # Negate the whole quotient exactly, using -floor(w/d)
            # = floor((d-1-w)/d). The residual slope is now at most half.
            u, a, b = -u - 1, d - a, d - 1 - b
            A, B, D, F = -A, -B, -D, -F
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d

        # Charge every x at its upper line y = u*x + v + h.
        w = v + h
        if not u:
            line = n * (A + w * (C + w * F)) + t * (B + w * E)
            if D:
                line += D * (t * (2 * n - 1) // 3)
            total += w * line
        else:
            s = t * (2 * n - 1) // 3
            total += (A + w * (C + w * F)) * (u * t + w * n)
            total += (B + u * C + w * (E + 2 * u * F)) * (u * s + w * t)
            if cubic:
                total += (D + u * (E + u * F)) * (u * t * t + w * s)
        if not h:
            break

        # At strip i, subtract the cost difference from y=u*x+v+i
        # to y+1 over the prefix x < floor((d*i+offset)/a).
        offset = d - b + a - 1
        if cubic:
            epsilon = E + 3 * u * F
            delta = D + u * (E + epsilon)
            gamma = C + 3 * v * F
            linear = B + 2 * (u * C + v * epsilon) + epsilon
            const = A + v * (C + gamma) + gamma + F
        else:
            delta = epsilon = 0
            gamma = C
            linear = B + 2 * u * C
            const = A + (2 * v + 1) * C

        # One or two strips cost only their prefix sums. No further
        # coefficient conversion or Euclidean reduction is needed.
        if h <= 2:
            length = offset // a
            tri = length * (length - 1) // 2
            total -= const * length + linear * tri
            if delta:
                total -= delta * (tri * (2 * length - 1) // 3)
            if h == 2:
                length = (offset + d) // a
                tri = length * (length - 1) // 2
                total -= (const + 2 * gamma + 6 * F) * length
                total -= (linear + 2 * epsilon) * tri
                if delta:
                    total -= delta * (tri * (2 * length - 1) // 3)
            break

        # Summing the difference over the prefix gives a polynomial in
        # (i, length). Absorb the minus sign into its six coefficients.
        # D and E remain multiples of three and B+E-D stays even.
        C = (delta - linear) // 2
        B = epsilon - 2 * gamma - 3 * F
        D, E, F = -3 * F, -epsilon, -delta // 3
        A = -const - C - F
        n, a, b, d = h, d, offset, a
        t = n * (n - 1) // 2
    return base + total // scale
