"""Final inventory at a shared bicycle station from rental and return attempts."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    capacity = 96
    rent = bytes((0,)) + bytes(range(capacity))
    dock = bytes(range(1, capacity + 1)) + bytes((capacity,))
    histories = []
    for station in range(80 + pick(9)):
        # Include empty, full and nearly depleted or full openings.
        opening = (0, 1, capacity - 1, capacity)[station] if station < 4 else pick(capacity + 1)
        business_district = bool(pick(2))
        periods = 6 + pick(5)
        events = bytearray()
        for period in range(periods):
            if period == 1 or period == periods - 2:
                volume = 140 + pick(90)
                returns = 18 + pick(20)
                if (period == 1) == business_district:
                    returns = 100 - returns
            else:
                volume = 36 + pick(80)
                returns = 32 + pick(37)
            for _ in range(volume):
                events.append(pick(100) < returns)
        histories.append((opening, bytes(events)))
    return {"Bike rental station availability": ((rent, dock), tuple(histories))}


def _closing(table, capacity, opening, events):
    if len(events) <= 32:
        for code in events:
            opening = table[code][opening]
        return opening

    # Record imbalances at block boundaries from the close of business.
    blocks = []
    net = low = high = 0
    end = len(events)
    while end:
        start = end - 32 if end >= 32 else 0
        returns = events.count(1, start, end)
        rentals = end - start - returns
        blocks.append((start, end, rentals, returns))
        net += returns - rentals
        if net > high:
            high = net
        elif net < low:
            low = net
        if high - low >= capacity:
            # The retained suffix maps every starting inventory to one answer.
            opening = 0 if net == high else capacity
            break
        end = start

    stock = opening
    for start, end, rentals, returns in reversed(blocks):
        if rentals <= stock <= capacity - returns:
            stock += returns - rentals
        elif not rentals:
            stock = capacity
        elif not returns:
            stock = 0
        else:
            # Order matters when either boundary might reject a request.
            for code in events[start:end]:
                stock = table[code][stock]
    return stock


def special(label, table, histories):
    capacity = len(table[0]) - 1
    return tuple(_closing(table, capacity, start, events) for start, events in histories)
