"""Reconstruct which routes a transit ticket board should offer for sale."""

from random import Random


_LABEL = "Transit routes open for ticket sales"
# Report intervals measured in quarter hours of service.
_INTERVALS = (1, 1, 2, 2, 3, 4, 6, 8)


def _table():
    rows = []
    for route in range(8):
        bit = 1 << route
        rows.append(bytes(state & ~bit for state in range(256)))
        rows.append(bytes(state | bit for state in range(256)))
    return tuple(rows)


def _history(draw):
    initial = draw(256)
    # Some stations keep the last route under local control throughout.
    feeds = []
    for route, period in enumerate(_INTERVALS):
        if route == 7 and draw(4) == 0:
            continue
        feeds.append((2 * route, period, draw(period), 65 + draw(31)))

    # Complete service days and a final partial day at the point of recovery.
    periods = 72 * (12 + draw(5)) + 1 + draw(71)
    events = bytearray()
    for period in range(periods):
        daytime = period % 72
        demand = 30 if 8 <= daytime < 16 or 40 <= daytime < 52 else 0
        for code, interval, offset, availability in feeds:
            if period % interval == offset:
                open_for_sales = draw(100) < availability - demand
                events.append(code + open_for_sales)
    return initial, bytes(events)


def cases(seed):
    random = Random(seed).random

    def draw(bound):
        return int(random() * bound)

    return {_LABEL: (_table(), tuple(_history(draw) for _ in range(16)))}


def special(label, table, histories):
    """Use only the last report for each route, retaining unreported bits."""
    answers = []
    for state, events in histories:
        if len(events) <= 16:
            for event in events:
                state = table[event][state]
        else:
            last = events.rfind
            for closed in range(0, 16, 2):
                opened = closed + 1
                sale = last(opened)
                if last(closed, sale + 1) >= 0:
                    state = table[closed][state]
                elif sale >= 0:
                    state = table[opened][state]
        answers.append(state)
    return tuple(answers)
