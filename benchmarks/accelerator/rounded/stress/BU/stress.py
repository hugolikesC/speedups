"""Exact checks for adding whole multiples of the denominator to a slope."""


def _paired(m, k):
    # Sum (y - 2*x)^3. At x = 2*j and 2*j+1 the two bases are
    # stride*j - 1 and stride*j + shift. Expand and sum over 0 <= j < m.
    shift = k - 2
    stride = 2 * shift + 1
    s1 = m * (m - 1) // 2
    s2 = s1 * (2 * m - 1) // 3
    s3 = s1 * s1
    answer = (2 * stride**3 * s3 + 3 * stride**2 * (shift - 1) * s2
              + 3 * stride * (shift**2 + 1) * s1 + (shift**3 - 1) * m)
    coeff = (0,) * 6 + (-8, 12, -6, 1)
    return "paired", (2 * m, 2 * k + 1, -1, 2, coeff), answer


def _cancel(d, k):
    # In y^2 * (y + k*x), the second factor is floor((x - 1)/d).
    # Only the first and last terms survive, with factors -1 and 1.
    coeff = (0,) * 8 + (k, 1)
    answer = (1 - k * (d + 1))**2 - 1
    return "cancel", (d + 2, 1 - k * d, -1, d, coeff), answer


def cases():
    limit = 10**15
    # limit = 3*k + 1 gives y values -1, k, 2*k, 3*k, 4*k+1.
    k = (limit - 1) // 3
    surge = (5, limit, -1, 3, (0,) * 9 + (-10**6,))
    cubes = 100 * k**3 + 48 * k**2 + 12 * k

    # limit = 7*h - 1 gives h-1, 0, -h, -2*h in x^2*y + x*y^2 - y^3.
    h = (limit + 1) // 7
    reverse = (4, -limit, limit, 7, (0,) * 7 + (1, 1, -1))
    total = 8 * h**3 + 17 * h**2 - 25 * h + 1
    return (
        ("surge", surge, -10**6 * cubes),
        ("reverse", reverse, total),
        _paired(limit // 2, (limit - 1) // 2),
        _cancel(10**10, 10**5),
    )
