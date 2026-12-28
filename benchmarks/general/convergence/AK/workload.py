"""Replay the boarding stop and direction on a circular bus ticket printer."""

from random import Random


_LABEL = "Loop bus ticket origin and direction"
_STOPS = 24


def _table():
    # Each stop has two codes, clockwise first and counterclockwise second.
    rows = []
    for distance in (1, 2, -1):
        row = bytearray()
        for stop in range(_STOPS):
            row.append(2 * ((stop + distance) % _STOPS))
            row.append(2 * ((stop - distance) % _STOPS) + 1)
        rows.append(bytes(row))
    rows.append(bytes(state ^ 1 for state in range(2 * _STOPS)))
    return tuple(rows)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    histories = []
    for _ in range(48):
        initial = draw(2 * _STOPS)
        events = bytearray()
        for shift in range(9 + draw(4)):
            if shift and draw(3) == 0:
                events.append(3)
            express = draw(4) == 0
            for _ in range(80 + draw(41)):
                if draw(128) == 0:
                    events.append(2)
                elif express and draw(4) == 0:
                    events.append(1)
                else:
                    events.append(0)
        histories.append((initial, bytes(events)))
    return {_LABEL: (_table(), tuple(histories))}


def special(label, table, histories):
    """Sum relative movements in each uninterrupted direction of travel."""
    stops = len(table[0]) // 2
    answers = []
    for initial, events in histories:
        stop, heading = divmod(initial, 2)
        # An explicit separator retains empty legs, including a final reversal.
        for leg_number, leg in enumerate(events.split(b"\x03"), heading):
            distance = len(leg) + leg.count(1) - 2 * leg.count(2)
            if leg_number & 1:
                stop -= distance
            else:
                stop += distance
        answers.append(2 * (stop % stops) + (leg_number & 1))
    return tuple(answers)
