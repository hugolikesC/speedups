"""Assign equipment work orders to ISO weeks from their UTC timestamps."""

from datetime import date


_DAY = 86_400
_EPOCH_ORDINAL = 719_163  # Gregorian ordinal of 1970-01-01.


def label():
    return "ISO workweek labels for equipment orders"


def make(seed, n, k):
    if not n:
        return ()
    phase, start = divmod(seed, 20_000)
    first_day = 16_000 + start
    rows = []
    for i in range(n):
        day = first_day + i % k
        second = (28_800 + phase + 3 * i) % _DAY
        rows.append(b"%d" % (day * _DAY + second))
    return tuple(rows)


def prepare(item):
    return int(item) // _DAY


def finish(value):
    year, week, _ = date.fromordinal(_EPOCH_ORDINAL + value).isocalendar()
    return f"{year}-W{week:02d}"


def fast(items):
    # The epoch was a Thursday. Number weeks from the preceding Monday.
    shift = 3 * _DAY
    span = 7 * _DAY
    labels = {}
    output = []
    for second in map(int, items):
        week = (second + shift) // span
        label = labels.get(week)
        if label is None:
            # The Thursday of week zero is day zero.
            label = labels[week] = finish(7 * week)
        output.append(label)
    return tuple(output)
