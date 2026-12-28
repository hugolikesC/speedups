"""Closing stock or waiting demand for a small product bin."""

from random import Random


_LABEL = 'Product stock and backorders between inventory counts'
_BACKLOG = 16
_CAPACITY = 48
_MOVES = (-1, -2, -3, -4, -6, 1, 2, 6, 12, 24)


def _table():
    size = _BACKLOG + _CAPACITY + 1
    changes = tuple(bytes(min(size - 1, max(0, state + d)) for state in range(size))
                    for d in _MOVES)
    counts = tuple(bytes((state,)) * size for state in range(size))
    return changes + counts


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = _table()
    # Small orders are more frequent than boxes of four or six.
    orders = (0, 0, 0, 0, 0, 1, 1, 1, 2, 3, 4)
    histories = []
    for _ in range(48):
        initial = _BACKLOG + pick(45) - 6
        state = initial
        reorder = _BACKLOG + 8 + pick(13)
        usual = 5 + pick(4)
        events = bytearray()
        for quarter in range(3 + pick(2)):
            if quarter:
                # A joint physical count and order review replaces the balance.
                state = min(len(table[0]) - 1, max(0, state + pick(7) - 3))
                events.append(len(_MOVES) + state)
            for _ in range(58 + pick(8)):
                if state <= reorder and pick(7):
                    receipt = (7, 8, 8, 9, 9, 9, 9, 9)[pick(8)]
                    events.append(receipt)
                    state = table[receipt][state]
                for _ in range(usual - 1 + pick(3)):
                    order = orders[pick(len(orders))]
                    events.append(order)
                    state = table[order][state]
                if pick(6) == 0:
                    returned = 5 + pick(2)
                    events.append(returned)
                    state = table[returned][state]
        histories.append((initial, bytes(events)))
    return {_LABEL: (table, tuple(histories))}


def _closing(initial, events, table, moves, limit):
    # For the suffix already read, the final state from x is x + shift
    # clipped to [highest, limit + lowest]. Both extrema include zero.
    shift = highest = lowest = 0
    for event in reversed(events):
        delta = moves[event]
        if delta is None:
            initial = table[event][0]
            break
        shift += delta
        if shift > highest:
            highest = shift
            if highest - lowest >= limit:
                return limit + lowest
        elif shift < lowest:
            lowest = shift
            if highest - lowest >= limit:
                return highest
    return min(limit + lowest, max(highest, initial + shift))


def special(label, table, histories):
    limit = len(table[0]) - 1
    # A clipped translation has one endpoint at a bound. Constant rows
    # give a counted balance independent of all preceding transactions.
    moves = tuple(None if row[0] == row[-1] else row[0] + row[-1] - limit
                  for row in table)
    return tuple(_closing(initial, events, table, moves, limit)
                 for initial, events in histories)
