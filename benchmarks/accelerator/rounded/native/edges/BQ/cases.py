"""Rounded costs with divisors and signed quotients near two word boundaries."""


def cases():
    mixed = (3, -5, 7, 11, -13, 17, -19, 999983, 999979, -1000000)
    # Compensate for replacing y by -y in exactly the odd powers of y.
    mirror = tuple(-v if j in (2, 4, 7, 9) else v for j, v in enumerate(mixed))
    quadratic = (0, 0, 0, 0, -3, 1000000, 0, 0, 0, 0)
    linear = (0, 0, -999983, 0, 0, 0, 0, 0, 0, 0)
    out = []
    for t in (2**31, 2**32):
        r = t // 2 - 1
        for d in (t - 1, t, t + 1):
            # The last residual numerator is d squared in both orientations.
            m, s = divmod(d * d, r)
            out.append((m + 1, r, s, d, mixed))
            out.append((m + 1, -r, d - 1 - s, d, mirror))

            # Three plateaus of d negative values after the initial zero.
            # The reflected reduction gives (n, a, b, d) = (3, d, d, 1).
            out.append((3 * d + 1, -1, 0, d, quadratic))

            # Make the initial slope and intercept quotients -d and d.
            # The narrower divisor keeps their numerators within bounds.
            scale = 2**17 - 1
            out.append((scale + 1, 1 - d * scale, (d + 1) * scale - 1, scale, linear))
    return tuple(out)
