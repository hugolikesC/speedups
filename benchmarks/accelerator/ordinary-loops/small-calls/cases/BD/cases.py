"""Check when the size of a rate argument predicts the work in a quote.

A range keeps its initial bounds as the rate changes. An inner range reads
the current rate on every row. A fixed schedule can be long even at rate
zero, and a pair of huge bounds can enclose only a few prices.
"""


def rising_quote(rate, change=1):
    total = 0
    for day in range(rate):
        total += (day + 1) * rate
        rate += change
    return total


def flat_grid(rows, rate):
    total = 0
    for row in range(rows):
        for column in range(rate):
            total += (row + column + 1) * rate
    return total


def changing_grid(rate, *, change=1):
    total = 0
    for row in range(rate):
        for column in range(rate):
            total += (row + column + 1) * rate
        rate += change
    return total


def fixed_schedule(rate, /, *, change=1):
    total = 0
    for day in range(4096):
        total += rate
        rate += change
    return total


def quote_span(start, rate, /):
    # The argument supplies the stop. The generator binds its own rate.
    return sum((rate - start + 1) * rate for rate in range(start, rate))


def cases():
    return [
        # Just above 19 squared and 20 squared, and around 384 visits.
        (rising_quote, (362,), {}),
        (rising_quote, (383, -1), {}),
        (rising_quote, (), {"change": 0, "rate": 384}),
        (rising_quote, (385,), {"change": 2}),
        (rising_quote, (401, -3), {}),
        (rising_quote, (385.0,), {}),  # range rejects a float.
        # The first square above 384 has side 20. Both factors are small.
        (flat_grid, (19, 19), {}),
        (flat_grid, (20, 20), {}),
        (flat_grid, (21, 21), {}),
        (flat_grid, (16,), {"rate": 24}),
        (flat_grid, (11, 35), {}),
        # The inner loop runs 376, 425, 210 and 1 times in total.
        (changing_grid, (16,), {}),
        (changing_grid, (17,), {}),
        (changing_grid, (20,), {"change": -1}),
        (changing_grid, (1,), {"change": 10**15}),
        (fixed_schedule, (1,), {}),
        (fixed_schedule, (0,), {"change": 2}),
        (fixed_schedule, (), {"rate": 2}),  # Positional-only argument.
        (quote_span, (10**15, 10**15 + 3), {}),
        (quote_span, (10**15, 0), {}),
    ]
