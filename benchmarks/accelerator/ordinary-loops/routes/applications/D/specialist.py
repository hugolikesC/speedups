"""Count shared telescope starts by examining at most one cadence period."""

from math import lcm


def total(east_first, east_stop, east_step, west_first, west_stop, west_step):
    # West runs backwards, so its excluded endpoint is the lower one.
    low = max(east_first, west_stop + 1)
    stop = min(east_stop, west_first + 1)
    if low >= stop:
        return 0
    if east_step == 1 and west_step == -1:
        return stop - low

    # Align with the first east tick in the overlap. Two common ticks
    # must differ by a multiple of both gaps, and shifting a common tick
    # by their least common multiple preserves both phases.
    first = low + (east_first - low) % east_step
    period = lcm(east_step, -west_step)
    # A period contains at most abs(west_step) east ticks, at most nine.
    for tick in range(first, min(stop, first + period), east_step):
        if (west_first - tick) % west_step == 0:
            return 1 + (stop - 1 - tick) // period
    return 0
