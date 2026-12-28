"""Reconstruct the location, parts ticket and audit tally of each lending kit."""

from random import Random


_LABEL = "Board game lending - kit location and piece checks"
_SHELF, _LOAN, _CART, _BENCH = 0, 1, 2, 3
_COMPLETE, _SHORT, _RESOLVED, _REPORTED = 4, 5, 6, 7
_LIMIT = 20


def _step(event, state):
    uses = state >> 3
    location = state & 3
    ticket = state & 4
    if event <= _BENCH:
        location = event
        if event == _LOAN:
            uses = min(uses + 1, _LIMIT)
    else:
        ticket = 4 if event in (_SHORT, _REPORTED) else 0
        if event in (_COMPLETE, _SHORT):
            uses = 0
    return uses * 8 + ticket + location


def _history(table, length, draw):
    # A snapshot typically finds a kit shelved or still on loan.
    r = draw(100)
    location = _SHELF if r < 68 else _LOAN if r < 88 else _CART if r < 97 else _BENCH
    ticket = 4 if location in (_CART, _BENCH) and draw(5) == 0 else 0
    state = initial = 8 * draw(_LIMIT + 1) + ticket + location
    events = bytearray()
    for _ in range(length):
        location = state & 3
        pending = state & 4
        uses = state >> 3
        if location == _SHELF:
            event = _BENCH if uses == _LIMIT or draw(40) == 0 else _LOAN
        elif location == _LOAN:
            event = _REPORTED if not pending and draw(40) == 0 else _CART
        elif location == _CART:
            if pending or uses == _LIMIT:
                event = _BENCH
            else:
                # A waiting group can borrow the returned kit immediately.
                event = _LOAN if draw(8) == 0 else _SHELF
        elif pending:
            event = _RESOLVED
        elif uses:
            event = _SHORT if draw(25) == 0 else _COMPLETE
        else:
            event = _SHELF
        events.append(event)
        state = table[event][state]
    return initial, bytes(events)


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    table = tuple(bytes(_step(e, s) for s in range(8 * (_LIMIT + 1)))
                  for e in range(8))
    # Recently imported kits, seasonal stock and long-running favorites.
    sizes = [draw(12) for _ in range(40)]
    sizes.extend(60 + draw(421) for _ in range(32))
    sizes.extend(1600 + draw(2001) for _ in range(24))
    for i in range(len(sizes) - 1, 0, -1):
        j = draw(i + 1)
        sizes[i], sizes[j] = sizes[j], sizes[i]
    histories = tuple(_history(table, n, draw) for n in sizes)
    return {_LABEL: (table, histories)}


def special(label, table, histories):
    answers = []
    for initial, events in histories:
        if len(events) < 32:
            state = initial
            for event in events:
                state = table[event][state]
            answers.append(state)
            continue

        # A full count resets only the tally and sets the ticket status.
        audit = events.rfind(_COMPLETE)
        audit = max(audit, events.rfind(_SHORT, audit + 1))
        start = audit + 1
        uses = events.count(_LOAN, start)
        if not start:
            uses += initial >> 3

        # Later ticket updates supersede the result of the count.
        status = max(audit, events.rfind(_RESOLVED, start), events.rfind(_REPORTED, start))
        ticket = (events[status] & 1) << 2 if status >= 0 else initial & 4

        location = initial & 3
        for event in reversed(events):
            if event < 4:
                location = event
                break
        answers.append(8 * min(_LIMIT, uses) + ticket + location)
    return tuple(answers)
