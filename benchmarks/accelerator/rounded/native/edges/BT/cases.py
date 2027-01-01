"""Long runs with exactly one constant, linear, quadratic or cubic charge."""


def cases():
    limit = 10**15
    rate = 4612
    last_small = ((1 << 62) - 1) // rate
    aligned = limit - limit % (1 << 32)
    profiles = (
        (limit, limit, limit, 1, 10**6),
        (limit, -limit, -limit, 1, -(10**6)),
        # At n = aligned + 1 the low word of n*(n - 1) is just aligned.
        (aligned, -limit, limit - 1, limit, 1),
        (aligned + 1, limit - 1, -limit, limit, 1),
        # The constant term changes register width across this pair.
        (last_small, 0, -1, limit, -rate),
        (last_small + 1, 0, -1, limit, -rate),
    )
    return tuple(
        (n, a, b, d, (0,) * slot + (weight,) + (0,) * (9 - slot))
        for slot in (0, 1, 3, 6)
        for n, a, b, d, weight in profiles
    )
