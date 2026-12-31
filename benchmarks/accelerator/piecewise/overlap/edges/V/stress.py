"""Two isolated equality hits intersect a half-line in one, zero or two places."""


def cases():
    n = 10**15
    a, b = n - 17, n - 3
    # (x-a)(x-b) has discriminant 196 despite the large coefficients.
    # The final three indices include b, while a receives the earlier rate.
    last = ("*", ("if", "==", 1, -(a + b), a * b, 13, -3),
                 ("if", ">=", 0, 1, -b, -7, 11))
    last_sum = 13 * 11 + 13 * (-7) + 2 * (-3) * (-7) + (n - 4) * (-3) * 11

    m = 10**9 + 33
    p, q, k = 37, m - 1, 10**18
    # The strict prefix excludes both roots of -k(x-p)(x-q).
    # It has p ordinary indices. The suffix has two hits and m-p-2 others.
    prefix = ("*", ("if", "==", -k, k * (p + q), -k * p * q, -29, 4),
                   ("if", ">", 0, -1, p, 19, -5))
    prefix_sum = p * 4 * 19 + 2 * (-29) * (-5) + (m - p - 2) * 4 * (-5)

    h, step = 10**14, 10**15 + 7
    # A strict cut at h + 1/step includes both roots of x(x-h), zero and h.
    # Exactly h-1 ordinary indices precede the cut and h follow it.
    inside = ("*", ("if", "<", 0, step, -step * h - 1, 11, -11),
                   ("if", "==", 1, -h, 0, -7, 3))
    inside_sum = 2 * 11 * (-7) + (h - 1) * 11 * 3 + h * (-11) * 3

    return (("last", n, last, last_sum),
            ("prefix", m, prefix, prefix_sum),
            ("inside", 2 * h + 1, inside, inside_sum))
