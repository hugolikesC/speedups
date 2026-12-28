"""Remaining daily print allowances for departments sharing a print pool."""
from random import Random


STANDARD = 0
LARGE = 1
RENEW = 2
LIMIT = 200


def cases(seed):
    draw = Random(seed).random

    def pick(lo, hi):
        return lo + int(draw() * (hi - lo + 1))

    # Each page is a separate all-or-nothing request.
    table = (
        bytes(max(0, n - 1) for n in range(LIMIT + 1)),
        bytes(n - 2 if n >= 2 else n for n in range(LIMIT + 1)),
        bytes((LIMIT,)) * (LIMIT + 1),
    )

    histories = []
    for _ in range(120):
        initial = pick(0, LIMIT)
        pages = pick(288, 480)
        typical = pick(96, 384)
        left_today = pick(0, typical)
        large_percent = pick(5, 35)
        events = bytearray()
        while pages:
            if left_today == 0:
                events.append(RENEW)
                left_today = pick(3 * typical // 4, 5 * typical // 4)
            paper = LARGE if pick(0, 99) < large_percent else STANDARD
            count = min(pages, left_today, pick(1, 12))
            events.extend(bytes((paper,)) * count)
            left_today -= count
            pages -= count
        histories.append((initial, bytes(events)))
    return {"Daily print allowances for shared office printers": (table, tuple(histories))}


def special(label, table, histories):
    """Use the last renewal, demand and the terminal run of large sheets."""
    full = table[RENEW][0]
    answers = []
    emit = answers.append
    for initial, events in histories:
        start = events.rfind(RENEW) + 1
        credit = full if start else initial
        end = len(events)
        pages = end - start
        # After credit - 1 attempts at most one unit can still remain.
        if not credit or (pages >= credit and events.find(STANDARD, start + credit - 1) >= 0):
            emit(0)
            continue
        excess = pages + events.count(LARGE, start) - credit
        if excess <= 0:
            emit(-excess)
        elif excess % 2 == 0:
            emit(0)
        else:
            # One unit survives exactly when the final k requests are all
            # large sheets, where rejecting k sheets removes excess + 1 units.
            k = (excess + 1) // 2
            emit(int(events.find(STANDARD, end - k) < 0))
    return tuple(answers)
