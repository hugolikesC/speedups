"""Time sums for fitting a line to regularly sampled sensor readings.

Tick zero is the trigger. Each recording starts well before it and ends
just before the positive tick stop. The short trace has a clock correction
in ticks. The long trace uses raw times and gives a sum in squared ticks.
"""


def corrected_time_sum(stop, correction):
    return sum(tick + correction for tick in range(-1_000_000, stop))


def squared_time_sum(stop):
    return sum(tick * tick for tick in range(-120_000_000_000, stop))


def witnesses():
    rows = []

    # Pair the first and last corrected times, then the second and
    # penultimate. Twice the total is the count times that common pair sum.
    first = -1_000_000
    for stop, correction in ((1, 0), (2, -3), (17, 6), (383, -1)):
        count = stop - first
        pair = first + stop - 1 + 2 * correction
        rows.append((corrected_time_sum, (stop,), {"correction": correction},
                     count * pair // 2))

    # Squaring the negative ticks gives the squares from 1 through past.
    # Tick zero contributes nothing. The last positive tick is stop - 1.
    past = 120_000_000_000
    before = past * (past + 1) * (2 * past + 1) // 6
    for stop in (1, 2, 19, 384):
        after = (stop - 1) * stop * (2 * stop - 1) // 6
        rows.append((squared_time_sum, (stop,), {}, before + after))

    return rows
