"""Final parcel counts on a finite accumulation conveyor."""

from random import Random


CAPACITY = 96
MOVES = (1, 2, 4, 8, -1, -2, -4, -8)


def cases(seed):
    draw = Random(seed).random

    def pick(limit):
        return int(draw() * limit)

    table = tuple(bytes(min(CAPACITY, max(0, level + move))
                        for level in range(CAPACITY + 1))
                  for move in MOVES)

    # Stratify the replay exercise by starting load, then mix the lane order.
    starts = list(range(CAPACITY + 1))
    for i in range(CAPACITY, 0, -1):
        j = pick(i + 1)
        starts[i], starts[j] = starts[j], starts[i]

    histories = []
    for initial in starts:
        length = 400 + pick(900)
        events = bytearray()
        while len(events) < length:
            # An inbound wave or a pickup wave changes the mix of requests.
            inbound = 2 + pick(7)
            size = min(length - len(events), 6 + pick(55))
            for _ in range(size):
                direction = 0 if pick(10) < inbound else 4
                ticket = pick(100)
                batch = (ticket >= 60) + (ticket >= 85) + (ticket >= 95)
                events.append(direction + batch)
        histories.append((initial, bytes(events)))
    return {"Parcels waiting on a sorting lane": (table, tuple(histories))}


def _final(initial, events, moves, capacity):
    # The empty suffix has net change zero and output range [0, capacity].
    net = high = low = 0
    for event in reversed(events):
        net += moves[event]
        if net > high:
            if net >= capacity + low:
                return capacity + low
            high = net
        elif net < low:
            if net + capacity <= high:
                return high
            low = net
    return min(capacity + low, max(high, initial + net))


def special(label, table, histories):
    """Recover the signed moves from the endpoints of each event row."""
    capacity = len(table[0]) - 1
    moves = tuple(row[0] + row[-1] - capacity for row in table)
    return tuple(_final(initial, events, moves, capacity)
                 for initial, events in histories)
