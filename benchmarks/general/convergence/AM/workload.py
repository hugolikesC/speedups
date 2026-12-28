"""Reconstruct which loading trolleys are on loan at each rental counter."""

from random import Random


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(state ^ (1 << trolley) for state in range(16))
                  for trolley in range(4))
    histories = []
    for _ in range(48):
        initial = pick(16)
        on_site = []
        on_loan = []
        for trolley in range(4):
            if initial & (1 << trolley):
                on_loan.append(trolley)
            else:
                on_site.append(trolley)

        events = bytearray()
        issue_percent = 40 + pick(21)
        for _ in range(800 + pick(801)):
            if not on_loan or (on_site and pick(100) < issue_percent):
                source, destination = on_site, on_loan
            else:
                source, destination = on_loan, on_site
            trolley = source.pop(pick(len(source)))
            destination.append(trolley)
            events.append(trolley)
        histories.append((initial, bytes(events)))
    return {"Trolley lending counter handovers": (table, tuple(histories))}


def special(label, table, histories):
    """Each completed handover flips one bit. Pairs cancel in any order."""
    m0, m1, m2, m3 = (row[0] for row in table)
    results = []
    for initial, events in histories:
        a = events.count(0) & 1
        b = events.count(1) & 1
        c = events.count(2) & 1
        d = (len(events) - a - b - c) & 1
        results.append(initial ^ (m0 * a) ^ (m1 * b) ^ (m2 * c) ^ (m3 * d))
    return tuple(results)
