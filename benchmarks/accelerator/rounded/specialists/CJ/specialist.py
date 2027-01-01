"""Exact energy in the thermal printer's shared supply trace."""


def solve(n, a, b, d, c):
    # Each job has 0 < a <= 400 < d, 0 <= b < d and 0 <= n <= d.
    # Row loss is c0 + c2*y + c5*y*y. Even a full wedge crosses at
    # most 400 dot thresholds, regardless of the number of rows.
    base = n * c[0]
    height = (a * (n - 1) + b) // d
    if height <= 0:
        return base

    # Price every row at the widest stripe. For each added dot t+1,
    # remove its marginal cost from the rows preceding its first firing.
    unit = c[5]
    total = base + n * height * (c[2] + unit * height)
    first = d - b + a - 1
    if height == 1:
        return total - (c[2] + unit) * (first // a)

    # The correction at index t is A*y + 2*B*t*y + C*y*(y-1),
    # where y now counts preceding rows. This form survives transposition.
    A, B, C = -c[2] - unit, -unit, 0
    n, a, b, d = height, d, first, a
    while n > 2:
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        h = (a * (n - 1) + b) // d

        # Sum at the upper line y = u*t + w using sums of t and t^2.
        w = v + h
        s = n * (n - 1) // 2
        sy = n * w + u * s
        sty = s * w + u * (s * (2 * n - 1) // 3)
        cu = C * u
        total += (A + C * (w - 1)) * sy + (2 * B + cu) * sty
        if not h:
            return total

        # The marginal correction at residual level j is
        # A + 2*C*(v+j) + 2*(B+cu)*t. Subtract its prefix sum.
        A, B, C = -A - 2 * C * v, -C, -B - cu
        n, a, b, d = h, d, d - b + a - 1, a

    y = b // d
    total += y * (A + C * (y - 1))
    if n == 2:
        y = (a + b) // d
        total += y * (A + 2 * B + C * (y - 1))
    return total
