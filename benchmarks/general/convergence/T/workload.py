"""Final worker credits for projects using a shared render farm."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(count):
        return int(draw() * count)

    # One credit covers one worker for a quarter hour.
    table = tuple(bytes(min(48, max(0, balance + 2 - used))
                        for balance in range(49)) for used in range(9))
    histories = []
    for _ in range(32):
        initial = pick(49)
        quarters = 96 * (14 + pick(14)) + pick(96)
        max_gap = 4 + pick(25)
        usage = bytearray()
        while len(usage) < quarters:
            usage.extend(b"\x00" * pick(max_gap + 1))
            workers = 1 + pick(8)
            duration = 1 + pick(12)
            usage.extend(bytes((workers,)) * duration)
        histories.append((initial, bytes(usage[:quarters])))
    return {"Shared render farm credit balances": (table, tuple(histories))}


def _balance(initial, events, grant, capacity):
    # The processed suffix maps x to x + shift clipped to [high, capacity + low].
    # Include the empty suffix in both extrema.
    shift = low = high = 0
    for used in reversed(events):
        shift += grant - used
        if shift > high:
            if shift - low >= capacity:
                return capacity + low
            high = shift
        elif shift < low:
            if high - shift >= capacity:
                return high
            low = shift

    result = initial + shift
    if result < high:
        return high
    if result > capacity + low:
        return capacity + low
    return result


def special(label, table, histories):
    """Use the application rule that event k measures k worker slots."""
    grant = table[0][0]
    capacity = len(table[0]) - 1
    return tuple(_balance(initial, events, grant, capacity)
                 for initial, events in histories)
