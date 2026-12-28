"""Closing inventory at bicycle rental stations with a fixed number of docks."""

from random import Random


_CAPACITY = 24
_MOVES = (-1, 1, -2, 2, -4, 4)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(min(_CAPACITY, max(0, stock + move))
                        for stock in range(_CAPACITY + 1)) for move in _MOVES)
    histories = []
    for _ in range(48):
        opening = 4 + pick(17)
        # Residential, mixed and business districts have different peak flows.
        bias = (pick(3) - 1) * (15 + pick(16))
        events = bytearray()
        for day in range(14):
            weekend = day % 7 >= 5
            peak = 0 if weekend else bias
            pair_percent = 18 if weekend else 7
            periods = ((18 + pick(21), peak), (15 + pick(19), 0),
                       (20 + pick(21), -peak), (6 + pick(15), 0))
            for count, direction in periods:
                for _ in range(count):
                    pair = pick(100) < pair_percent
                    pickup = pick(100) < 50 + direction
                    events.append((2 if pair else 0) + (0 if pickup else 1))
                # Some commuter peaks are followed by a scheduled van visit.
                if direction and pick(4) == 0:
                    events.append(5 if direction > 0 else 4)
        histories.append((opening, bytes(events)))
    return {"Closing inventory at bicycle rental stations": (table, tuple(histories))}


def _closing(initial, events, steps, capacity):
    # After a suffix the possible final inventories run from the greatest
    # suffix sum to capacity plus the least, until those limits meet.
    shift = greatest = least = 0
    for event in reversed(events):
        shift += steps[event]
        if shift > greatest:
            if shift - least >= capacity:
                return capacity + least
            greatest = shift
        elif shift < least:
            if greatest - shift >= capacity:
                return greatest
            least = shift

    value = initial + shift
    if value < greatest:
        return greatest
    upper = capacity + least
    return upper if value > upper else value


def special(label, table, histories):
    """Recover each signed move from the endpoints of its clipped translation."""
    capacity = len(table[0]) - 1
    steps = tuple(row[0] + row[-1] - capacity for row in table)
    return tuple(_closing(initial, events, steps, capacity) for initial, events in histories)
