"""Account for sample periods on a recorder whose trigger is tick zero.

The recording starts at a negative tick. The stop tick is excluded. Count
stored bytes, sum signed timestamps in nanoseconds for a mean, or sum
squared distances from the trigger in ticks squared.
"""


def stored_bytes(first, stop, width):
    return sum(width for tick in range(first, stop))


def timestamp_sum(first, stop, period, delay):
    return sum(tick * period + delay for tick in range(first, stop))


def squared_ticks(first, stop):
    return sum(tick * tick for tick in range(first, stop))


def witnesses():
    short = 10_000_000_001
    medium = 100_000_000_003
    full = 1_000_000_000_000_000

    # Ticks -k through -1 have sum -k(k+1)/2. Their squares are the
    # squares of 1 through k in reverse order. Each tick adds one delay.
    ticks = -(medium * (medium + 1) // 2)
    short_squares = short * (short + 1) * (2 * short + 1) // 6
    full_squares = full * (full + 1) * (2 * full + 1) // 6

    # A stop of -2 drops ticks -2 and -1. A stop of 3 adds 0, 1 and 2.
    # Both changes increase the tick sum by 3, but their effects on
    # the square sum are opposite.
    return [
        (stored_bytes, (-short, 0, 6), {}, 6 * short),
        (stored_bytes, (), {"first": -full, "stop": -1, "width": 3},
         3 * (full - 1)),
        (timestamp_sum, (-medium, 0, 5, 1), {}, 5 * ticks + medium),
        (timestamp_sum, (-medium, -2), {"period": 8, "delay": -2},
         8 * (ticks + 3) - 2 * (medium - 2)),
        (timestamp_sum, (), {"first": -medium, "stop": 3, "period": 4, "delay": 7},
         4 * (ticks + 3) + 7 * (medium + 3)),
        (squared_ticks, (-short, -2), {}, short_squares - 5),
        (squared_ticks, (-short,), {"stop": 3}, short_squares + 5),
        (squared_ticks, (), {"first": -full, "stop": 0}, full_squares),
    ]
