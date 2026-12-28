"""Reconstruct the latest status of each tool kit in a rental fleet."""

from random import Random


OUT, HELD, FLAGGED = 1, 2, 4
ISSUE, RETURN, BOOK, CANCEL, REPORT, CLEAR, DEPOT = 0, 1, 2, 3, 4, 5, 6


def cases(seed):
    states = range(8)
    table = (
        bytes((s | OUT) & ~HELD for s in states),
        bytes(s & ~OUT for s in states),
        bytes(s | HELD for s in states),
        bytes(s & ~HELD for s in states),
        bytes(s | FLAGGED for s in states),
        bytes(s & ~FLAGGED for s in states),
        bytes(8),
    )
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    histories = []
    for _ in range(64):
        initial = pick(8)
        length = 768 + pick(769)
        remaining = 1 + pick(180)
        out = bool(initial & OUT)
        held = bool(initial & HELD)
        flagged = bool(initial & FLAGGED)
        log = bytearray()
        while len(log) < length:
            if not out:
                if flagged:
                    log.append(CLEAR)
                    flagged = False
                if not held and pick(3) == 0:
                    log.append(BOOK)
                    held = True
                if held and pick(6) == 0:
                    log.append(CANCEL)
                log.append(ISSUE)
                held = False

            # Another pickup can be booked before the current loan ends.
            if not held and pick(4) == 0:
                log.append(BOOK)
                held = True
            if not flagged and pick(10) == 0:
                log.append(REPORT)
                flagged = True

            remaining -= 1
            if remaining:
                log.append(RETURN)
            else:
                # A combined depot return, inspection and reassignment.
                log.append(DEPOT)
                held = flagged = False
                remaining = 120 + pick(61)
            out = False
        histories.append((initial, bytes(log[:length])))
    return {"Rental tool kit status": (table, tuple(histories))}


def special(label, table, histories):
    """Find the final writes affecting each flag in this application."""
    issue, returned, book, cancel, report, clear, depot = table
    answers = []
    for state, log in histories:
        start = log.rfind(DEPOT) + 1
        if start:
            state = depot[state]

        # The last issue also consumes every earlier pickup hold.
        i = log.rfind(ISSUE, start)
        after = start
        if i >= 0:
            state = issue[state]
            after = i + 1
        if state & OUT and log.find(RETURN, after) >= 0:
            state = returned[state]

        i = log.rfind(BOOK, after)
        if i >= 0:
            state = book[state]
            after = i + 1
        if state & HELD and log.find(CANCEL, after) >= 0:
            state = cancel[state]

        # An inspection flag survives ordinary returns and new issues.
        i = log.rfind(REPORT, start)
        if i >= 0:
            state = report[state]
            start = i + 1
        if state & FLAGGED and log.find(CLEAR, start) >= 0:
            state = clear[state]
        answers.append(state)
    return tuple(answers)
