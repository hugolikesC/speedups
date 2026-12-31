"""Scaled quadratic guards with identical sets of excluded indices."""


def cases():
    # Both multiples of x(x-last) vanish only at the two endpoints.
    n = 10**15
    last = n - 1
    ends = ("*", ("if", "!=", 1, -last, 0, 7, -5),
                 ("if", "!=", -n, n * last, 0, 11, 13))
    ends_total = 77 * (n - 2) - 65 * 2

    # Positive multiples of (x-mid)^2 exclude mid once, even for strict >.
    mid = 10**9
    length = 2 * mid + 1
    k = 10**12
    point = ("*", ("if", "!=", 37, -74 * mid, 37 * mid**2, -13, 12),
                  ("if", ">", k, -2 * k * mid, k * mid**2, 17, 23))
    point_total = -221 * (length - 1) + 276

    # (2x-u)(2x-v) has half-integer roots. Both guards exclude [lo, hi).
    # The products are +90 outside and -90 inside, with one extra outside.
    size = 10**12 + 1
    lo, hi = 250_000_000_000, 750_000_000_000
    u, v = 2 * lo - 1, 2 * hi - 1
    b, c = -2 * (u + v), u * v
    scale = 10**6
    band = ("*", ("if", ">=", 4, b, c, 10, -15),
                 ("if", "<", -4 * scale, -b * scale, -c * scale, 9, 6))
    inside = hi - lo
    band_total = 90 * (size - inside) - 90 * inside

    return (
        ("bookends", n, ends, ends_total),
        ("double", length, point, point_total),
        ("band", size, band, band_total),
    )
