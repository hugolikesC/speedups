"""Reconstruct each rental kit's lending status and parts-check record."""

from random import Random


CHECKOUT = 0
CHECKIN = 1
RENEW = 2
HOLD = 3
CANCEL = 4
MISSING = 5
AUDIT_OK = 6


def _step(event, state):
    if event == CHECKOUT:
        uses = min(15, (state >> 4) + 1)
        return (uses << 4) | (state & 8) | 1
    if event == CHECKIN:
        return state & ~3
    if event == RENEW:
        return state + 1 if (state & 3) in (1, 2) else state
    if event == HOLD:
        return state | 4
    if event == CANCEL:
        return state & ~4
    if event == MISSING:
        return state | 8
    return state & 7  # A successful parts check clears the flag and use count.


def cases(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    table = tuple(bytes(_step(event, state) for state in range(256))
                  for event in range(7))
    histories = []
    for _ in range(48):
        length = 800 + pick(900)
        uses = pick(15)
        held = pick(4) == 0
        initial = (uses << 4) | (4 if held else 0)
        events = bytearray()
        while len(events) < length:
            if not held and pick(4) == 0:
                events.append(HOLD)
                held = True
            if held and pick(6) == 0:
                events.append(CANCEL)
            events.append(CHECKOUT)
            uses += 1
            if pick(3) == 0:
                events.append(RENEW)
                if pick(4) == 0:
                    events.append(RENEW)
            held = pick(3) == 0
            if held:
                events.append(HOLD)
            events.append(CHECKIN)
            missing = pick(40) == 0
            if missing:
                events.append(MISSING)
            if missing or uses >= 15:
                events.append(AUDIT_OK)
                uses = 0
        # The reporting cutoff can fall anywhere in a loan cycle.
        histories.append((initial, bytes(events[:length])))
    return {"rental-kit-lending-records": (table, tuple(histories))}


def special(label, table, histories):
    """Recover the four fields directly for this application's event rules."""
    answers = []
    for initial, events in histories:
        # A checkout starts a fresh loan and consumes any pending hold.
        start = events.rfind(CHECKOUT) + 1
        loan = 1 if start else initial & 3
        if loan and events.find(CHECKIN, start) >= 0:
            loan = 0
        elif 0 < loan < 3:
            loan = min(3, loan + events.count(RENEW, start))

        placed = events.rfind(HOLD, start)
        held = 0
        if placed >= 0 or (not start and initial & 4):
            if events.find(CANCEL, placed + 1) < 0:
                held = 4

        # Only checkouts and missing-part reports since the last audit matter.
        since = events.rfind(AUDIT_OK) + 1
        uses = (0 if since else initial >> 4) + events.count(CHECKOUT, since)
        missing = 0 if since else initial & 8
        if events.find(MISSING, since) >= 0:
            missing = 8
        answers.append((min(15, uses) << 4) | missing | held | loan)
    return tuple(answers)
