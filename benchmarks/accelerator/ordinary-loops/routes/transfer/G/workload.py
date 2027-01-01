"""Count beats when a stage wash and a spotlight accent share a cue.

A scene lasts n wash cycles. Its wash changes color at a chosen beat in
each cycle. The spotlight fires on the final beat of its own cycle after
an optional entrance delay. The spotlight cycle may be one beat shorter,
so the two patterns can drift into and out of sync. Beats start at zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Keep the end beat bounded. For very long scenes it is n itself.
    limit = min(10, max(1, 10_000_000 // max(1, n)))
    wash_gap = rng.randint(min(5, limit), limit)
    spot_gap = wash_gap - rng.randint(0, 1) if wash_gap >= 5 else wash_gap
    stop = n * wash_gap
    wash_start = rng.randrange(wash_gap)

    # A shorter cycle adds at most n // 4 accents. The entrance can
    # skip up to four cycles, always at most a quarter of the scene.
    skipped = rng.randint(0, min(4, n // 4))
    spot_start = (skipped + 1) * spot_gap - 1
    return wash_start, stop, wash_gap, spot_start, stop, spot_gap


def total(wash_start, wash_stop, wash_gap, spot_start, spot_stop, spot_gap):
    washes = range(wash_start, wash_stop, wash_gap)
    accents = range(spot_start, spot_stop, spot_gap)
    return sum(1 for beat in washes if beat in accents)


def check(wash_start, wash_stop, wash_gap, spot_start, spot_stop, spot_gap):
    """Merge the two cue schedules in beat order, advancing both on ties."""
    wash = wash_start
    spot = spot_start
    shared = 0
    while wash < wash_stop and spot < spot_stop:
        if wash < spot:
            wash += wash_gap
        elif spot < wash:
            spot += spot_gap
        else:
            shared += 1
            wash += wash_gap
            spot += spot_gap
    return shared
