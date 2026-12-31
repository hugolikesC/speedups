"""Exact closed-form totals for a two-exposure conveyor camera."""


def _totals(schedule, end, length):
    """Event count and event-seconds in a nonempty window ending at end."""
    # Only the final second can trigger the shutter. Read either destination.
    final = schedule[end - 1]
    a = final[1][-1] + final[3][-1]
    if length == 1:
        return a, a
    b = schedule[end - 2][1][-1]
    if length == 2:
        return a + b, a + 2 * b
    c = schedule[end - 3][1][-1]
    if length == 3:
        return a + b + c, a + 2 * b + 3 * c
    d = schedule[end - 4][1][-1]
    if length == 4:
        return a + b + c + d, a + 2 * b + 3 * c + 4 * d
    e = schedule[end - 5][1][-1]
    if length == 5:
        return a + b + c + d + e, a + 2 * b + 3 * c + 4 * d + 5 * e
    f = schedule[end - 6][1][-1]
    return a + b + c + d + e + f, a + 2 * b + 3 * c + 4 * d + 5 * e + 6 * f


def advance(state, schedule, ticks):
    """Return all six counters without replaying the schedule."""
    if not ticks:
        return state
    frames, pending, age, last, tagged, delay = state
    # Busy phases end at second 2, 3 or 4. The quiet phase ends the period.
    busy = 2 if schedule[1][0][-1] else 3 if schedule[2][0][-1] else 4
    if ticks < busy:
        count, wait = _totals(schedule, ticks, ticks)
        return frames, pending + count, age + ticks * pending + wait, last, tagged, delay

    period = len(schedule)
    cycles, tail = divmod(ticks, period)
    busy_count, busy_wait = _totals(schedule, busy, busy)
    if cycles:
        quiet_count, quiet_wait = _totals(schedule, period, period - busy)
    else:
        quiet_count = quiet_wait = 0

    # The starting backlog is assigned exactly once, at the first shutter.
    tagged += pending + cycles * (busy_count + quiet_count)
    delay += age + busy * pending + cycles * (busy_wait + quiet_wait)
    frames += 2 * cycles
    if tail >= busy:
        frames += 1
        tagged += busy_count
        delay += busy_wait
        last = busy_count if cycles else busy_count + pending
        leftover = tail - busy
    else:
        last = quiet_count
        leftover = tail

    count, wait = _totals(schedule, tail, leftover) if leftover else (0, 0)
    return frames, count, wait, last, tagged, delay
