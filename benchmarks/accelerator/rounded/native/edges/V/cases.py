"""Maximum offsets with flat outputs or exact integer steps."""


def cases():
    limit = 10**15
    rate = 10**6
    unit = limit // 4096
    cut = 1 << 20
    linear = (0, 0, 1, 0, 0, 0, 0, 0, 0, 0)
    quadratic = (rate, -rate, rate, rate, -rate, rate, 0, 0, 0, 0)
    cube = (0, 0, 0, 0, 0, 0, 0, 0, 0, rate)
    positive = (rate,) * 10
    # All monomials contribute positively when x >= 0 and y < 0.
    aligned = (rate, rate, -rate, rate, -rate, rate, rate, -rate, rate, -rate)
    mixed = (7, -rate, 11, rate, 13, -17, -19, 23, -rate, 29)
    return (
        (0, 0, -limit, 1, mixed),
        (1, 0, limit, 1, cube),
        # Test both signs at the eight-position cutoff and just outside.
        (8, 0, limit, unit, positive),
        (8, 0, -limit, unit, aligned),
        (8, 0, -limit, unit-1, aligned),
        (9, 0, limit, unit, positive),
        # The absolute sum crosses 2^62 between these two lengths.
        (4611, 0, -limit, 1, linear),
        (4612, 0, -limit, 1, linear),
        (cut, 0, limit, 3, mixed),
        (cut+1, 0, -limit, 3, mixed),
        (limit, 0, limit, limit, positive),
        (limit, 0, -limit, limit-1, quadratic),
        # Each of these two symmetric cubic sums must vanish.
        (3, limit, -limit, 1, cube),
        (3, -limit, limit, 1, cube),
        (8, unit, -limit, unit, aligned),
        (8, -unit, -limit, unit, aligned),
        (cut, limit, -limit, 1, quadratic),
        (cut+1, -limit, limit, 1, mixed),
        (limit, limit, limit, 1, positive),
        (limit, -limit, -limit, 1, aligned),
        (limit, 3, -limit, 3, mixed),
        (limit, -3, limit, 3, mixed),
        # Nonintegral slopes also give constant counts on these windows.
        (limit, 1, limit, limit, mixed),
        (limit-1, -1, -limit, limit-1, aligned),
    )
