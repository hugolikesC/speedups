"""Reconstruct the route imprint and paper stock of onboard transfer printers."""

from random import Random


LABEL = "Onboard transfer printers - route imprint and paper stock"
CAPACITY = 50
STRIDE = CAPACITY + 1
LOAD = 4
SINGLE = 5
PAIR = 6
TRIPLE = 7


def _next(state, event):
    route, stock = divmod(state, STRIDE)
    if event < LOAD:
        route = event
    elif event == LOAD:
        stock = CAPACITY
    else:
        stock = max(0, stock - (event - LOAD))
    return route * STRIDE + stock


def _history(pick, length):
    # A depot with one main line, a secondary line and two local branches.
    route = (0, 0, 0, 0, 1, 1, 2, 3)[pick(8)]
    stock = CAPACITY if pick(5) < 3 else pick(STRIDE)
    initial = route * STRIDE + stock
    tickets_until_change = 1 + pick(70)
    events = bytearray()
    for _ in range(length):
        if not stock or (stock <= 4 and pick(5) == 0):
            events.append(LOAD)
            stock = CAPACITY
        elif tickets_until_change <= 0:
            route = (route + 1 + pick(3)) % 4
            events.append(route)
            tickets_until_change = 24 + pick(85)
        else:
            group = pick(100)
            wanted = 1 if group < 72 else 2 if group < 94 else 3
            sent = min(stock, wanted)
            events.append(LOAD + sent)
            stock -= sent
            tickets_until_change -= sent
    return initial, bytes(events)


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(_next(s, event) for s in range(4 * STRIDE))
                  for event in range(TRIPLE + 1))
    histories = []
    for count, low, high in ((34, 0, 10), (24, 32, 255), (14, 2600, 7200)):
        for _ in range(count):
            histories.append(_history(pick, low + pick(high - low + 1)))
    histories.sort(key=lambda _: draw())
    return {LABEL: (table, tuple(histories))}


def special(label, table, histories):
    """A route change leaves paper alone and a refill leaves the route alone."""
    answers = []
    for state, events in histories:
        if len(events) <= 32:
            for event in events:
                state = table[event][state]
            answers.append(state)
            continue

        route, stock = divmod(state, STRIDE)
        last = max(events.rfind(0), events.rfind(1), events.rfind(2), events.rfind(3))
        if last >= 0:
            route = events[last]
        start = events.rfind(LOAD) + 1
        if start:
            stock = CAPACITY
        used = (events.count(SINGLE, start) + 2 * events.count(PAIR, start)
                + 3 * events.count(TRIPLE, start))
        answers.append(route * STRIDE + max(0, stock - used))
    return tuple(answers)
