"""Estimate how long each number of pizza oven positions is booked."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    """Return a booking log in entry order, including partial releases."""
    if n == 0:
        return horizon, ()
    state = seed & 0xffffffff

    def pick(limit):
        nonlocal state
        state = (1664525 * state + 1013904223) & 0xffffffff
        return (state * limit) >> 32

    # Concatenate 11-hour service windows, omitting the overnight closure.
    days = (n + 79) // 80
    minutes = days * 660
    times = (7, 8, 8, 9, 9, 10, 12, 14)
    sizes = (1, 1, 1, 2, 2, 3, 4)
    log = []
    for day in range(days):
        limit = (day + 1) * n // days
        outstanding = []
        while len(log) < limit:
            if outstanding and pick(10) == 0:
                index = pick(len(outstanding))
                start, stop, quantity = outstanding[index]
                released = 1 + pick(quantity)
                log.append((start, stop, -released))
                if quantity == released:
                    outstanding[index] = outstanding[-1]
                    outstanding.pop()
                else:
                    outstanding[index] = start, stop, quantity - released
                continue

            # Lunch runs from 11 to 14 and dinner from 17 to 22.
            opening, length = (0, 180) if pick(10) < 3 else (360, 300)
            duration = times[pick(len(times))]
            party = limit - len(log) >= 2 and pick(8) == 0
            batches = (4, 1 + pick(4)) if party else (sizes[pick(len(sizes))],)
            room = length - len(batches) * duration
            offset = (pick(room + 1) + pick(room + 1)) // 2
            if pick(4):
                offset -= offset % 5

            # Round the booking outwards. Two batches of a party share
            # one rounded handover so the first releases its positions
            # precisely when the second starts.
            minute = day * 660 + opening + offset
            start = minute * horizon // minutes
            for index, quantity in enumerate(batches):
                minute += duration
                rounding = minutes - 1 if index + 1 == len(batches) else minutes // 2
                stop = (minute * horizon + rounding) // minutes
                entry = start, stop, quantity
                log.append(entry)
                outstanding.append(entry)
                start = stop
    return horizon, tuple(log)


def direct(horizon, events):
    """Use one difference per tick for a short booking calendar."""
    if not horizon:
        return ()
    changes = [0] * (horizon + 1)
    for start, stop, positions in events:
        changes[start] += positions
        changes[stop] -= positions
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))
