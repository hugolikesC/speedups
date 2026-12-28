"""Reconstruct the fractional watt-hour display of a USB power monitor."""

from random import Random


TICKS = 240
CLEAR = 101
LABEL = "USB power monitor watt-hour progress"


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    table = tuple(bytes((state + watts) % TICKS for state in range(TICKS))
                  for watts in range(CLEAR)) + (bytes(TICKS),)
    histories = []
    for _ in range(28):
        initial = draw(TICKS)
        events = bytearray()
        sessions = 2 + draw(2)
        for session in range(sessions):
            if session and draw(2):
                events.append(CLEAR)

            # Idle, sustained charging, a gradual taper and idle again.
            count = 600 + draw(841)
            start = draw(91)
            end = count - draw(121)
            taper = start + (end - start) * (45 + draw(36)) // 100
            power = (5, 10, 15, 18, 20, 30, 45, 65, 90, 100)[draw(10)]
            for i in range(count):
                if i < start or i >= end:
                    events.append(0)
                else:
                    watts = power
                    if i >= taper:
                        watts = power * (end - i) // (end - taper)
                    events.append(max(0, min(100, watts + draw(3) - 1)))
        histories.append((initial, bytes(events)))
    return {LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """Sum the watt samples since the last clear and reduce modulo one Wh."""
    period = len(table[0])
    clear = len(table) - 1
    out = []
    for initial, events in histories:
        last = events.rfind(clear)
        if last == -1:
            ticks = initial + sum(events)
        else:
            ticks = sum(events[last + 1:])
        out.append(ticks % period)
    return tuple(out)
