"""Remaining weekly room credits across independent booking histories."""

from random import Random


_ALLOWANCE = 160
_WEEK = 7 * 96


def _usage(rng, demand):
    # Each room has its own bookings. Intervals may coincide across rooms.
    occupied = bytearray(_WEEK)
    lengths = (1, 2, 2, 3, 4, 4, 6, 8)
    for day in range(5):
        opening = day * 96 + 32
        closing = opening + 40
        for _ in range(3):
            t = opening
            while t < closing:
                if rng.random() >= demand:
                    t += 1
                else:
                    length = lengths[int(rng.random() * len(lengths))]
                    end = min(t + length, closing)
                    for i in range(t, end):
                        occupied[i] += 1
                    t = end
    return occupied


def cases(seed):
    rng = Random(seed)
    table = tuple(bytes(max(0, left - rooms) for left in range(_ALLOWANCE + 1))
                  for rooms in range(4))
    table += (bytes([_ALLOWANCE]) * (_ALLOWANCE + 1),)

    histories = []
    for site in range(28):
        demand = 0.025 + 0.15 * rng.random()
        weeks = 1 + site % 7
        stream = bytearray()
        for week in range(weeks):
            if week:
                stream.append(4)
            stream.extend(_usage(rng, demand))

        # Export a contiguous reporting interval, often starting midweek.
        start = int(_WEEK * rng.random())
        end = (weeks - 1) * (_WEEK + 1) + 1 + int(_WEEK * rng.random())
        if weeks == 1 and end <= start:
            start, end = end - 1, start + 1
        initial = max(0, _ALLOWANCE - sum(stream[:start]))
        histories.append((initial, bytes(stream[start:end])))
    return {'Weekly room credits shared across three meeting rooms': (table, tuple(histories))}


def special(label, table, histories):
    full = table[4][0]
    answers = []
    for initial, events in histories:
        start = events.rfind(4) + 1
        balance = full if start else initial
        used = events.count(1, start) + 2 * events.count(2, start) + 3 * events.count(3, start)
        answers.append(max(0, balance - used))
    return tuple(answers)
