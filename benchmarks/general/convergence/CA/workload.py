"""Final balance for a product with a limited bin and backorder queue."""

from itertools import islice
from random import Random


LABEL = "Stock and backorders for replenished products"
STOCK = 144
BACKLOG = 48
CHANGES = (-1, -2, -6, -12, 1, 2, 6, 12)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    capacity = STOCK + BACKLOG
    table = tuple(bytes(min(capacity, max(0, state + d))
                        for state in range(capacity + 1)) for d in CHANGES)

    # Between regular batches, mix small orders, receipts and occasional cases.
    irregular = (0, 0, 0, 1, 2, 3, 4, 4, 5, 6, 7)

    def burst():
        return bytes(irregular[pick(len(irregular))] for _ in range(3 + pick(8)))

    histories = []
    for _ in range(60):
        initial = pick(capacity + 1)
        # Products can be received loose or by the carton, sold singly or in pairs.
        receipt = 4 if pick(4) == 0 else 6
        sale = 1 if pick(3) == 0 else 0
        sales_first = pick(2)
        events = bytearray()
        for _ in range(8 + pick(3)):
            inbound = 6 * (16 + pick(15))
            demand = 2 * (48 + pick(48))
            deliveries = bytes((receipt,)) * (inbound // CHANGES[receipt])
            orders = bytes((sale,)) * (demand // -CHANGES[sale])
            first, second = (orders, deliveries) if sales_first else (deliveries, orders)
            events.extend(first)
            events.extend(burst())
            events.extend(second)
            events.extend(burst())
        histories.append((initial, bytes(events)))
    return {LABEL: (table, tuple(histories))}


def _finish(state, events, table, cap, deltas, blocks):
    # The suffix seen so far maps x to clip(x + shift, low, high).
    low, high, shift = 0, cap, 0
    end = len(events)
    stop = max(7, end - 2 * cap)
    while end > stop:
        event = events[end - 1]
        change = deltas[event]
        if events.endswith(blocks[event], 0, end):
            change *= 8
            end -= 8
        else:
            end -= 1
        shift += change
        if change > 0:
            if shift >= high:
                return high
            if shift > low:
                low = shift
        else:
            top = shift + cap
            if top <= low:
                return low
            if top < high:
                high = top

    # Balanced traffic may never reach either limit. Replay the unexamined
    # prefix conventionally, then apply the saved suffix exactly once.
    for event in islice(events, end):
        state = table[event][state]
    result = state + shift
    return low if result < low else high if result > high else result


def special(label, table, histories):
    cap = len(table[0]) - 1
    # Positive increments survive at the low endpoint, negative at the high.
    deltas = tuple(row[0] + row[cap] - cap for row in table)
    blocks = tuple(bytes((i,)) * 8 for i in range(len(table)))
    return tuple(_finish(state, events, table, cap, deltas, blocks)
                 for state, events in histories)
