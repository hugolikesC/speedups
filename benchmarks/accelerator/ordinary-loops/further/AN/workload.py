"""Price a batch of kitchen timer checks with increasing test durations.

A lab compares the whole minutes displayed by an oven timer and a reference
timer. When the oven shows more minutes, the lab charges a base review fee
plus one credit per displayed oven minute. The oven logs microseconds and
the reference logs milliseconds.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    seconds = rng.choice((13, 17, 19, 23))
    reference_start = rng.randrange(60_000)
    reference_step = seconds * 1_000

    # The oven timer starts part of a minute ahead. The difference drifts
    # by a few microseconds with each increase in test duration.
    lead_ms = rng.randint(26_000, 34_000)
    drift_us = rng.choice((-4, -3, -2, -1, 1, 2, 3, 4))
    oven_start = (reference_start + lead_ms) * 1_000
    oven_step = seconds * 1_000_000 + drift_us
    base = rng.randint(5, 18)
    return n, oven_start, oven_step, reference_start, reference_step, base


def total(n, oven_start, oven_step, reference_start, reference_step, base):
    credits = 0
    for i in range(n):
        if (
            (oven_step * i + oven_start) // 60_000_000
            > (reference_step * i + reference_start) // 60_000
        ):
            credits += base + (oven_step * i + oven_start) // 60_000_000
    return credits


def check(n, oven_start, oven_step, reference_start, reference_step, base):
    if n == 0:
        return 0

    # Group tests by the displayed oven minute. Keep only the tests
    # before the reference reaches that minute, excluding exact ties.
    first_minute = oven_start // 60_000_000
    last_minute = (oven_start + oven_step * (n - 1)) // 60_000_000
    credits = 0
    for minute in range(first_minute, last_minute + 1):
        boundary = minute * 60_000_000 - oven_start
        first = max(0, (boundary + oven_step - 1) // oven_step)
        last_oven = (boundary + 60_000_000 - 1) // oven_step
        last_reference = (minute * 60_000 - reference_start - 1) // reference_step
        last = min(n - 1, last_oven, last_reference)
        if first <= last:
            credits += (last - first + 1) * (base + minute)
    return credits
