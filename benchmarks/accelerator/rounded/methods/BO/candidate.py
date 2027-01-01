"""Exact cubic sums along a line rounded down to whole units."""


def _floors(n, a, b, d):
    # For unit weights the reflected horizontal strips need no coefficients.
    total = 0
    while True:
        p, a = divmod(a, d)
        q, b = divmod(b, d)
        total += n * (p * (n - 1) + 2 * q) // 2
        n, b = divmod(a * n + b, d)
        if not n:
            return total
        a, d = d, a


def solve(n, a, b, d, c):
    if not n:
        return 0
    if n == 1:
        y = b // d
        return c[0] + y * (c[2] + y * (c[5] + y * c[9]))
    first = n * (n - 1) // 2
    fixed = c[0] * n + c[1] * first
    if c[3]:
        fixed += c[3] * (first * (2 * n - 1) // 3)
    if c[6]:
        fixed += c[6] * first * first
    cubic = c[7] or c[8] or c[9]
    if not (cubic or c[4] or c[5]):
        return fixed + c[2] * _floors(n, a, b, d) if c[2] else fixed

    # Six times the remaining polynomial is
    # y*(A + 6Bx + 3Cy + 6Dxx + 6Exy + 2Fyy).
    # This scaling absorbs every denominator in the strip sums.
    A, B, C = 6 * c[2], c[4], 2 * c[5]
    D, E, F = c[7], c[8], 3 * c[9]
    subtotal, sign = 0, 1
    while True:
        last = n - 1
        p, r = divmod(a, d)
        if 2 * r > d:
            # A smaller decreasing residual becomes increasing on reversal.
            # Substitute last-x in both the line and the polynomial.
            b += a * last
            p, r = -p - 1, d - r
            if cubic:
                A += 6 * last * (B + D * last)
                B = -B - 2 * D * last
                C += 2 * E * last
                E = -E
            else:
                A += 6 * last * B
                B = -B
        q, s = divmod(b, d)
        h = (r * last + s) // d
        top = q + h

        # Price the full line y=p*x+top. The factor multiplying y has
        # degree at most two, so only the first three power sums are needed.
        second = first * (2 * n - 1) // 3
        u = A + 3 * C * top
        v = 6 * B + 3 * C * p
        if cubic:
            u += 2 * F * top * top
            v += top * (6 * E + 4 * F * p)
            w = 6 * D + p * (6 * E + 2 * F * p)
            subtotal += sign * w * (p * first * first + top * second)
        subtotal += sign * (u * (p * first + top * n) + v * (p * second + top * first))
        if not h:
            return fixed + subtotal // 6

        # Re-express the polynomial in z = y - p*x - q, ignoring its
        # z-independent part because it cancels in the vertical difference.
        # Strip t subtracts the change from z=t to z=t+1 over x in [0,L).
        # Summing 1,x,x*x there gives the same scaled basis in (t,L).
        if cubic:
            A += 6 * q * (C + F * q)
            B += C * p + 2 * q * (E + F * p)
            C += 2 * F * q
            D += p * (2 * E + F * p)
            E += F * p
            A, B, C, D, F = (A + 3 * (C - B - E) + 2 * F + D,
                             C + F - E, B + E - D, F, D)
        else:
            B += C * p
            A, B, C = A + 6 * q * C + 3 * (C - B), C, B
        sign = -sign
        n, a, b, d = h, d, d - s + r - 1, r
        first = n * (n - 1) // 2
