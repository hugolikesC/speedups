"""Off-site inventory and occupancy of a reusable tote pool."""

from itertools import accumulate
from random import Random


def label():
    return (
        "Totes away from the depot on scheduled weekday collection routes",
        "Totes away during a peak fortnight of individual parcel dispatches",
    )


def _calendar():
    return [bytearray([128]) * 1440 for _ in range(14)]


def cases(seed):
    sample = Random(seed).random

    def draw(n):
        return int(sample() * n)

    regular = _calendar()
    for monday in (0, 7):
        # A weekly route plan runs Monday through Friday. Empty totes
        # return on the following day at a fixed offset for each route.
        for slot in range(360, 1320, 30):
            depart = slot + draw(10)
            arrive = slot + 15 + draw(15)
            quantity = 4 + draw(21)
            for day in range(monday, monday + 5):
                regular[day][depart] += quantity
                regular[day + 1][arrive] -= quantity

    peak = _calendar()
    for day in range(14):
        for minute in range(360, 1320):
            quantity = draw(4)
            peak[day][minute] += quantity
            if quantity and day < 13:
                # At most 31 batches can return in one minute.
                peak[day + 1][minute + draw(31)] -= quantity

    return {
        "ordinary": ("motion", tuple(map(bytes, regular))),
        "adverse": ("motion", tuple(map(bytes, peak))),
    }


def special(payload):
    """Reduce each day to its balance change and occupancy from zero."""
    kind, frames = payload
    if kind != "motion":
        raise ValueError(kind)
    flags = b"\x01" * 128 + b"\x00" + b"\x01" * 127
    previous = None
    away = occupancy = 0
    answers = []
    for data in frames:
        n = len(data)
        if data != previous:
            if 8 * data.count(128) >= 7 * n:
                marks = data.translate(flags)
                i = marks.find(1)
                change = contribution = 0
                while i >= 0:
                    delta = data[i] - 128
                    change += delta
                    contribution += (n - i) * delta
                    i = marks.find(1, i + 1)
            else:
                change = sum(data) - 128 * n
                contribution = sum(accumulate(data)) - 64 * n * (n + 1)
            previous = data
        occupancy += n * away + contribution
        away += change
        answers.append((away, occupancy))
    return tuple(answers)
