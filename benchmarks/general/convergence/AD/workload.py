"""Replay customer service events to count pending priority callbacks."""

from random import Random


def cases(seed):
    draw = Random(seed).random
    capacity = 12
    arrivals = bytes(min(n + 1, capacity) for n in range(capacity + 1))
    openings = bytes(max(n - 1, 0) for n in range(capacity + 1))
    histories = []
    for _ in range(20):
        initial = int(draw() * (capacity + 1))
        events = bytearray()
        # Forty consecutive service hours with varying demand and staffing.
        for _ in range(40):
            volume = 64 + int(draw() * 57)
            request_share = (42 + int(draw() * 17)) / 100
            events.extend(0 if draw() < request_share else 1 for _ in range(volume))
        histories.append((initial, bytes(events)))
    return {"Pending priority callbacks": ((arrivals, openings), tuple(histories))}


def _pending(initial, events, table, steps, capacity):
    if len(events) < capacity:
        # Too few unit steps to erase the difference between empty and full.
        state = initial
        for event in events:
            state = table[event][state]
        return state

    # The suffix maps an incoming state x to x + net clipped to
    # [high, capacity + low]. Include the empty suffix in both extrema.
    low = high = net = 0
    for event in reversed(events):
        net += steps[event]
        if net > high:
            high = net
        elif net < low:
            low = net
        else:
            continue
        if high - low == capacity:
            return high
    return min(capacity + low, max(high, initial + net))


def special(label, table, histories):
    capacity = len(table[0]) - 1
    # At occupancy one, neither event clips its unit change.
    steps = tuple(row[1] - 1 for row in table)
    return tuple(_pending(initial, events, table, steps, capacity)
                 for initial, events in histories)
