"""Reconcile available bikes at independent rental stations."""

from random import Random


_LABEL = "Bike rental availability after four weeks of station logs"
_CAPACITY = 24
_MOVES = (-1, 1, 4, -4)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    def traffic(log, count, rental_percent):
        for _ in range(count):
            log.append(0 if draw(100) < rental_percent else 1)

    table = tuple(bytes(max(0, min(_CAPACITY, n + move))
                        for n in range(_CAPACITY + 1)) for move in _MOVES)
    histories = []
    for _ in range(18):
        initial = draw(_CAPACITY + 1)
        # A residential station tends to issue bikes in the morning.
        # A destination station has the opposite weekday flow.
        bias = draw(51) - 25
        log = bytearray()
        for day in range(28):
            if day % 7 >= 5:
                traffic(log, 70 + draw(71), 50)
                continue
            traffic(log, 36 + draw(29), 50 + bias)
            if abs(bias) >= 10 and draw(100) < 45:
                log.append(2 if bias > 0 else 3)
            traffic(log, 28 + draw(25), 50)
            traffic(log, 36 + draw(29), 50 - bias)
            if abs(bias) >= 10 and draw(100) < 45:
                log.append(3 if bias > 0 else 2)
            traffic(log, 12 + draw(13), 50)
        histories.append((initial, bytes(log)))
    return {_LABEL: (table, tuple(histories))}


def _finish(initial, events, table, changes, capacity):
    if len(events) <= capacity:
        for code in events:
            initial = table[code][initial]
        return initial

    # Before convergence, the suffix maps x to x + net clipped to
    # [peak, capacity + trough]. Include the empty suffix in both extrema.
    net = peak = trough = 0
    for code in reversed(events):
        net += changes[code]
        if net > peak:
            if net >= capacity + trough:
                return capacity + trough
            peak = net
        elif net < trough:
            if net <= peak - capacity:
                return peak
            trough = net
    return min(capacity + trough, max(peak, initial + net))


def special(label, table, histories):
    """Use the station's clipped-addition rule, with no saved state."""
    capacity = len(table[0]) - 1
    changes = tuple(row[0] + row[-1] - capacity for row in table)
    return tuple(_finish(start, events, table, changes, capacity)
                 for start, events in histories)
