"""Squared clip duration errors after an archive changes its time scale."""


def generate(seed, n):
    """Place n cue marks one second apart on the original recording."""
    magnitude = 1 + abs(seed) % 50
    drift_us = -magnitude if seed < 0 else magnitude
    later = ("var", 0)
    earlier = ("var", 1)
    error_us = ("*", drift_us, ("-", later, earlier))
    return ((n,), (0, 1)), ("*", error_us, error_us)


def direct(bounds, expr):
    """Compare every possible clip once, using the supplied drift per gap."""
    (marks,), (offset, slope) = bounds
    drift_us = expr[1][1]
    total = 0
    for later in range(marks):
        for earlier in range(offset + slope * later):
            error_us = drift_us * (later - earlier)
            total += error_us * error_us
    return total
