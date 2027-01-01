"""Estimate how long two turnstile counts disagree on a stadium display.

During a gate test both turnstiles admit one person per cycle, staggered in
time. The display holds each pair of readings until the next poll. Staff
measure the time in milliseconds that it shows unequal admissions.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cycle_ms = rng.randint(1800, 2100)
    gap_ms = rng.randint(800, 1050)
    # Both counters start at zero with part of a cycle already elapsed.
    lag_ms = rng.randrange(cycle_ms - gap_ms)
    lead_ms = lag_ms + gap_ms
    poll_ms = rng.randint(725, 775)
    first_ms = rng.randrange(poll_ms)
    stop_ms = first_ms + n * poll_ms
    return first_ms, stop_ms, poll_ms, cycle_ms, lead_ms, lag_ms


def total(first_ms, stop_ms, poll_ms, cycle_ms, lead_ms, lag_ms):
    unequal_ms = 0
    for tick in range(first_ms, stop_ms, poll_ms):
        if (tick + lead_ms) // cycle_ms != (tick + lag_ms) // cycle_ms:
            unequal_ms += poll_ms
    return unequal_ms


def check(first_ms, stop_ms, poll_ms, cycle_ms, lead_ms, lag_ms):
    # Each admission at the leading gate opens a mismatch until the other
    # gate records that admission. Count poll times in each half-open gap.
    polls = 0
    for mark in range(cycle_ms, stop_ms + lead_ms, cycle_ms):
        start = max(first_ms, mark - lead_ms)
        end = min(stop_ms, mark - lag_ms)
        if start < end:
            last_poll = (end - 1 - first_ms) // poll_ms
            previous_poll = (start - 1 - first_ms) // poll_ms
            polls += last_poll - previous_poll
    return polls * poll_ms
