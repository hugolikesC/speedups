"""Close the stock and backorder ledgers of independent parts bins."""

from random import Random


_LABEL = "Parts bin stock and backorders after a month of scans"
_BACKORDERS = 32
_CAPACITY = 96
_ORDER = 0
_RECEIPT = 1
_AUDIT = 2  # Add the verified state to obtain the event code.


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    top = _BACKORDERS + _CAPACITY
    states = range(top + 1)
    table = (
        bytes(max(0, s - 1) for s in states),
        bytes(min(top, s + 1) for s in states),
    ) + tuple(bytes([s]) * (top + 1) for s in states)

    def month():
        initial = _BACKORDERS - 12 + pick(85)
        level = initial
        delivery_day = pick(2)
        events = bytearray()
        for day in range(20):
            orders = 7 + pick(7)
            before = pick(orders + 1)
            after = orders - before
            shipment = 16 + pick(9) if day % 2 == delivery_day else 0
            events.extend(b"\x00" * before + b"\x01" * shipment + b"\x00" * after)

            # Model a physical count close to the expected balance.
            level = max(0, level - before)
            level = min(top, level + shipment)
            level = max(0, level - after)
            if pick(16) == 0:
                level = min(top, max(0, level + pick(5) - 2))
                events.append(_AUDIT + level)
        return initial, bytes(events)

    return {_LABEL: (table, tuple(month() for _ in range(120)))}


def special(label, table, histories):
    """Apply a verified balance, then count scans wherever clipping is impossible."""
    top = len(table[_ORDER]) - 1
    middle = top // 2
    answers = []
    for state, events in histories:
        start = len(events.rstrip(b"\x00\x01"))
        if start:
            # Every event other than an order or receipt has a constant row.
            state = table[events[start - 1]][state]

        size = len(events)
        while start < size:
            # Smaller blocks near either limit bound the cost of replay.
            room = state if state <= middle else top - state
            end = start + room + 16
            if end > size:
                end = size
            received = events.count(_RECEIPT, start, end)
            ordered = end - start - received
            if ordered <= state and state + received <= top:
                state += received - ordered
            elif not received:
                state = 0
            elif not ordered:
                state = top
            else:
                # At a limit the order of scans can affect the final balance.
                for event in events[start:end]:
                    state = table[event][state]
            start = end
        answers.append(state)
    return tuple(answers)
