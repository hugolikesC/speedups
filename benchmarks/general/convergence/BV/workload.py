"""Closing queue sizes for customer support callback desks."""

from random import Random


_LABEL = "Callback requests awaiting assignment at shift end"
_CAPACITY = 200
_MAX_BATCH = 12


def _table():
    rows = []
    for sign in (1, -1):
        for size in range(1, _MAX_BATCH + 1):
            change = sign * size
            rows.append(bytes(max(0, min(_CAPACITY, q + change))
                              for q in range(_CAPACITY + 1)))
    return tuple(rows)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Include nearly empty and nearly full handovers in the shift sample.
    starts = [0, 1, 2, _CAPACITY - 2, _CAPACITY - 1, _CAPACITY]
    interior = list(range(3, _CAPACITY - 2))
    while len(starts) < 72:
        starts.append(interior.pop(pick(len(interior))))

    histories = []
    while starts:
        initial = starts.pop(pick(len(starts)))
        target = 600 + pick(901)
        events = bytearray()
        while len(events) < target:
            # Demand and staffing vary over irregular stretches of activity.
            intake_percent = 20 + pick(61)
            span = min(target - len(events), 24 + pick(137))
            for _ in range(span):
                base = 0 if pick(100) < intake_percent else _MAX_BATCH
                size = 1 if pick(4) else 2 + pick(_MAX_BATCH - 1)
                events.append(base + size - 1)
        histories.append((initial, bytes(events)))
    return {_LABEL: (_table(), tuple(histories))}


def _closing(initial, events, table, changes, capacity):
    # A short suffix cannot span the queue's entire range.
    if len(events) * _MAX_BATCH < capacity:
        for event in events:
            initial = table[event][initial]
        return initial

    net = high = low = 0
    for event in reversed(events):
        net += changes[event]
        # The possible closing counts lie between high and capacity + low.
        # If a new extreme reaches the opposite bound, the answer is fixed.
        if net > high:
            if net >= capacity + low:
                return capacity + low
            high = net
        elif net < low:
            if net + capacity <= high:
                return high
            low = net

    return max(high, min(capacity + low, initial + net))


def special(label, table, histories):
    """Return the closing count for each independent shift, in input order."""
    capacity = len(table[0]) - 1
    # With clipped addition, the two endpoint images recover the signed change.
    changes = tuple(row[0] + row[-1] - capacity for row in table)
    return tuple(_closing(q, events, table, changes, capacity)
                 for q, events in histories)
