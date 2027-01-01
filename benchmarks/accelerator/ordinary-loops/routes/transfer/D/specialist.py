"""Count unloading conflicts from one period of the two delivery schedules."""

from math import lcm


def total(sand_start, sand_stop, sand_gap, clay_start, clay_stop, clay_gap):
    """Both gaps are positive and no larger than seven days.

    In the common window, two conflicts must differ by a multiple of
    both gaps. One common period therefore contains at most one conflict.
    Once found, it repeats until the first exclusive stop.
    """
    low = max(sand_start, clay_start)
    stop = min(sand_stop, clay_stop)
    if low >= stop:
        return 0
    if sand_gap == clay_gap == 1:
        return stop - low

    # Align the less frequent deliveries to the first day in the window.
    # Only their dates in the first period need checking.
    if sand_gap >= clay_gap:
        start, gap, other, stride = sand_start, sand_gap, clay_start, clay_gap
    else:
        start, gap, other, stride = clay_start, clay_gap, sand_start, sand_gap
    first = low + (start - low) % gap
    period = lcm(gap, stride)
    for day in range(first, min(stop, low + period), gap):
        if (day - other) % stride == 0:
            return 1 + (stop - 1 - day) // period
    return 0
