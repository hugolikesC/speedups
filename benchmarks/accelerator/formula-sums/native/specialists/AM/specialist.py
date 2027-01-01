"""Total waste for dated ticket rolls with fixed usable capacity.

A show needing t positive tickets consumes 1 + (t - 1) // m rolls. Take
out the first show's roll count, leaving floors of a progression starting
at phase in [0, m). If its last numerator is top = h*m + r, level j*m
contributes 1 + (top - j*m) // step extra rolls counted from the last show.
Reading the h levels backwards gives h plus the floors of (m*i + r) / step
for 0 <= i < h. Removing whole multiples of step leaves a smaller problem.

This uses increasing bookings, less than one booking increment of spare
capacity on the first show, and no sharing of rolls across dates.
"""


def total(params) -> int:
    n = params["n"]
    if not n:
        return 0
    roll = params["roll"]
    m = params["usable"]
    first = params["first"]
    whole, phase = divmod(first - 1, m)
    first_waste = (whole + 1) * roll - first
    if n == 1:
        return first_waste

    step = params["step"]
    rise = (n - 1) * step
    # Start with the same roll count each day and subtract all extra sales.
    waste = n * first_waste - n * rise // 2
    top = phase + rise
    if top < 2 * m:
        # The second show already crosses the first level.
        return waste + (n - 1) * roll

    extra = 0
    while top >= m:
        levels, tail = divmod(top, m)
        if levels == 1:
            extra += 1 + tail // step
            break
        slope, next_step = divmod(m, step)
        offset, phase = divmod(tail, step)
        extra += levels * (1 + offset) + slope * (levels * (levels - 1) // 2)
        top = (levels - 1) * next_step + phase
        m, step = step, next_step
    return waste + roll * extra
