"""Bill combined irrigation readings when both meters report the same period.

Each poll measures fresh litres from two lines at steady flow. The first
clock counts seconds from a billing boundary. The second counts microseconds
and can lead or lag that boundary. Mismatched polls await reconciliation.
The bill uses mills, or thousandths of a dollar.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    period_s = rng.choice((60, 120, 300))
    step_s = period_s // 5
    direction = rng.choice((-1, 1))
    # The second clock starts one to two polls out and drifts by one ppm.
    offset_us = direction * rng.randint(step_s + 1, 2 * step_s - 1) * 1_000_000
    step_us = step_s * (1_000_000 + direction)
    period_us = period_s * 1_000_000
    north_l = rng.randint(2, 6) * step_s
    south_l = rng.randint(1, 4) * step_s
    rate = rng.randint(1, 5)
    return n, step_s, period_s, step_us, offset_us, period_us, north_l, south_l, rate


def total(polls, step_s, period_s, step_us, offset_us, period_us, north_l, south_l, rate):
    mills = 0
    for i in range(polls):
        if (i * step_s) // period_s == (i * step_us + offset_us) // period_us:
            mills += (north_l + south_l) * rate
    return mills


def check(polls, step_s, period_s, step_us, offset_us, period_us, north_l, south_l, rate):
    # Intersect the two ranges of poll indices assigned to each billing period.
    accepted = 0
    for period in range((polls * step_s + period_s - 1) // period_s):
        first_s = (period * period_s + step_s - 1) // step_s
        end_s = ((period + 1) * period_s + step_s - 1) // step_s
        start_us = period * period_us - offset_us
        first_us = (start_us + step_us - 1) // step_us
        end_us = (start_us + period_us + step_us - 1) // step_us
        begin = max(first_s, first_us)
        end = min(end_s, end_us, polls)
        accepted += max(0, end - begin)
    return accepted * north_l * rate + accepted * south_l * rate
