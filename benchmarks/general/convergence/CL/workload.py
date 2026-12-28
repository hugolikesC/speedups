"""Reconstruct a shop's local pick stock and backorder queue per product."""

from random import Random


_LABEL = "Product stock and backorders"


def _table():
    rows = []
    for stock_change, order_change in ((-1, 0), (-2, 0), (1, 0), (4, 0),
                                       (0, 1), (0, -1)):
        row = bytearray()
        for state in range(256):
            stock, orders = divmod(state, 16)
            stock = min(15, max(0, stock + stock_change))
            orders = min(15, max(0, orders + order_change))
            row.append(16 * stock + orders)
        rows.append(bytes(row))
    for count in range(16):
        rows.append(bytes(16 * count + state % 16 for state in range(256)))
    for count in range(16):
        rows.append(bytes(state - state % 16 + count for state in range(256)))
    return tuple(rows)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def pool(weights):
        return bytes(code for code, weight in enumerate(weights) for _ in range(weight))

    # On delivery days more cartons arrive and more pending orders close.
    sales_day = pool((51, 7, 5, 9, 17, 11))
    delivery_day = pool((34, 4, 8, 22, 10, 22))
    histories = []
    for _ in range(48):
        initial = 16 * pick(16) + pick(8)
        events = bytearray()
        for _ in range(44 + pick(27)):
            choices = delivery_day if pick(3) == 0 else sales_day
            for _ in range(16 + pick(13)):
                events.append(choices[pick(len(choices))])
            if pick(7) == 0:
                events.append(6 + pick(16))  # Physical shelf count
            if pick(10) == 0:
                events.append(22 + min(pick(16), pick(16)))  # Open order report
        histories.append((initial, bytes(events)))
    return {_LABEL: (_table(), tuple(histories))}


def special(label, table, histories):
    # Each feed changes only its own count. The last absolute report for
    # that feed supersedes its earlier movements, even across other reports.
    stock_moves = bytes(range(4))
    order_moves = bytes(range(4, 6))
    stock_feed = stock_moves + bytes(range(6, 22))
    order_feed = order_moves + bytes(range(22, 38))
    filters = ((stock_moves + order_feed, order_feed),
               (order_moves + stock_feed, stock_feed))

    answers = []
    for state, events in histories:
        for non_reports, other_feed in filters:
            # rstrip treats its argument as a set of individual byte values.
            start = len(events.rstrip(non_reports))
            if start:
                state = table[events[start - 1]][state]
            for event in events[start:].translate(None, other_feed):
                state = table[event][state]
        answers.append(state)
    return tuple(answers)
