"""Closing balances for products with limited shelf space and backorders."""

from random import Random


_BACKORDERS = 72
_SHELF = 144
_CHANGES = (-1, -2, -3, -4, -6, -12, 1, 2, 12, 24, 36, 48)
_LABEL = "Product stock and backorders with irregular deliveries"


def _history(draw, length):
    # Small purchases are common. Larger orders and returns are less frequent.
    customer = (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                1, 1, 1, 1, 1, 2, 2, 3, 4, 5, 6, 7)
    activity = 8 + int(12 * draw())
    events = bytearray()
    while len(events) < length:
        gap = 1 + int(2 * activity * draw())
        if draw() < 0.12:
            gap += activity
        for _ in range(min(gap, length - len(events))):
            events.append(customer[int(len(customer) * draw())])
        if len(events) < length:
            events.append(8 + int(4 * draw()))
    return bytes(events)


def cases(seed):
    limit = _BACKORDERS + _SHELF
    table = tuple(bytes(max(0, min(limit, s + change)) for s in range(limit + 1))
                  for change in _CHANGES)
    draw = Random(seed).random
    # Include both capacity limits, their neighbors and a zero balance.
    openings = (0, 1, limit - 1, limit, _BACKORDERS)
    openings += tuple(int((limit + 1) * draw()) for _ in range(91))
    histories = tuple((state, _history(draw, 384 + int(1280 * draw())))
                      for state in openings)
    return {_LABEL: (table, histories)}


def _closing(initial, events, changes, limit):
    # Before the bounds meet, the suffix sends x to x + total clipped
    # between peak and limit + trough. Include the empty suffix sum zero.
    total = peak = trough = 0
    for event in reversed(events):
        total += changes[event]
        if total > peak:
            if total - trough >= limit:
                return limit + trough
            peak = total
        elif total < trough:
            if peak - total >= limit:
                return peak
            trough = total
    return min(limit + trough, max(peak, initial + total))


def special(label, table, histories):
    """Evaluate any histories under the bounded additive stock rules."""
    limit = len(table[0]) - 1
    changes = tuple(row[0] + row[-1] - limit for row in table)
    largest = max(map(abs, changes))
    answers = []
    for initial, events in histories:
        if len(events) * largest < limit:
            # Even moves of maximum size cannot span the whole balance range.
            state = initial
            for event in events:
                state = table[event][state]
            answers.append(state)
        else:
            answers.append(_closing(initial, events, changes, limit))
    return tuple(answers)
