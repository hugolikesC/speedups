"""Count workshop starts that agree with a visiting inspector's calendar."""

from math import lcm


def total(first, closing, bay_step, last, cutoff, visit_step):
    """The bay excludes closing, while the descending visits exclude cutoff."""
    low = max(first, cutoff + 1)
    high = min(closing - 1, last)
    if low > high:
        return 0
    if bay_step == 1 and visit_step == -1:
        return high - low + 1

    # Round up to a bay appointment and check one joint period at most.
    # Each period contains at most eight bay appointments in these calendars.
    start = low + (first - low) % bay_step
    period = lcm(bay_step, visit_step)
    for slot in range(start, min(start + period, high + 1), bay_step):
        if (last - slot) % (-visit_step) == 0:
            # Differences between shared slots are multiples of both steps,
            # so every subsequent match is exactly one joint period later.
            return 1 + (high - slot) // period
    return 0
