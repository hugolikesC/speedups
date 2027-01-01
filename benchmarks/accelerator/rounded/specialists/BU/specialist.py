"""Custom cladding area for the rising roof and a fixed panel height."""

from math import gcd


def solve(n, a, b, d, c):
    # The generator has 0 < rise a < panel height d. The width is a
    # multiple of 20, so each cut costs scale * (2 * residual + a).
    if not n:
        return 0
    scale = -c[2] // (2 * d)
    total = 0
    if n >= d:
        # One period visits b % g, b % g + g, ..., b % g + d - g once.
        g = gcd(a, d)
        tail = n % (d // g)
        total = (n - tail) * (a + 2 * (b % g) + d - g)
        if not tail:
            return scale * total
        n = tail

    # Remove the initial whole rows. Start with the uncut trapezoid.
    b %= d
    total += n * (a * n + 2 * b)
    panel = d
    twice_rows = 0
    while (top := a * n + b) >= d:
        # If top = h*d + r, row h-j fits in floor((r+j*d)/a) columns.
        # Sum the affine part directly and transpose the residual staircase.
        n, r = divmod(top, d)
        if n == 1:
            twice_rows += 2 * (r // a)
            break
        q, step = divmod(d, a)
        v, b = divmod(r, a)
        twice_rows += n * ((n - 1) * q + 2 * v)
        d, a = a, step
    return scale * (total - panel * twice_rows)
