"""Restore the current package and chute indicators of a sorting lane."""

from random import Random


EMPTY, WAITING, ROUTE_A, ROUTE_B, UNREADABLE = 0, 1, 2, 3, 4
ARRIVE, READ_A, READ_B, MISS, TRY_SEND, REMOVE = 0, 1, 2, 3, 4, 5
FULL_A, OPEN_A, FULL_B, OPEN_B = 6, 7, 8, 9


def _transition(event, state):
    phase, full = divmod(state, 4)
    if event == FULL_A:
        return state | 1
    if event == OPEN_A:
        return state & ~1
    if event == FULL_B:
        return state | 2
    if event == OPEN_B:
        return state & ~2

    if event == ARRIVE:
        phase = WAITING
    elif event == REMOVE:
        phase = EMPTY
    elif event == TRY_SEND:
        if (phase == ROUTE_A and not full & 1) or (phase == ROUTE_B and not full & 2):
            phase = EMPTY
    elif phase in (WAITING, UNREADABLE):
        if event == MISS:
            phase = UNREADABLE
        else:
            phase = ROUTE_A if event == READ_A else ROUTE_B
    return 4 * phase + full


def cases(seed):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    table = tuple(bytes(_transition(e, s) for s in range(20)) for e in range(10))

    def lane(length):
        # Most snapshots are taken between packages with both chutes open.
        phase = draw(100)
        if phase < 62:
            phase = EMPTY
        elif phase < 78:
            phase = WAITING
        elif phase < 90:
            phase = ROUTE_A
        elif phase < 98:
            phase = ROUTE_B
        else:
            phase = UNREADABLE
        initial = 4 * phase + int(draw(12) == 0) + 2 * int(draw(16) == 0)
        state = initial
        events = bytearray()
        while len(events) < length:
            phase, full = divmod(state, 4)
            if full & 1 and draw(6) == 0:
                event = OPEN_A
            elif full & 2 and draw(6) == 0:
                event = OPEN_B
            elif phase == EMPTY:
                event = ARRIVE
            elif phase == UNREADABLE and draw(4) == 0:
                event = REMOVE
            elif phase in (WAITING, UNREADABLE):
                if draw(12) == 0:
                    event = MISS
                else:
                    event = READ_A if draw(5) < 3 else READ_B
            elif full & (1 if phase == ROUTE_A else 2) and draw(6) == 0:
                event = REMOVE
            else:
                event = TRY_SEND
            events.append(event)
            state = table[event][state]
            # A successful delivery can fill the receiving chute.
            if (event == TRY_SEND and state < 4 and len(events) < length
                    and draw(24) == 0):
                sensor = FULL_A if phase == ROUTE_A else FULL_B
                events.append(sensor)
                state = table[sensor][state]
        return initial, bytes(events)

    # Different controllers last reported at different times.
    lengths = ([draw(17) for _ in range(32)]
               + [30 + draw(150) for _ in range(16)]
               + [1200 + draw(1300) for _ in range(12)]
               + [5000 + draw(3100) for _ in range(4)])
    for i in range(len(lengths) - 1, 0, -1):
        j = draw(i + 1)
        lengths[i], lengths[j] = lengths[j], lengths[i]
    histories = tuple(lane(n) for n in lengths)
    return {"Parcel sorting lane status": (table, histories)}


def special(label, table, histories):
    """Reconstruct the two chute flags before replaying the current package."""
    answers = []
    for state, events in histories:
        if len(events) > 64:
            cut = events.rfind(ARRIVE)
            if cut < 0:
                cut = events.rfind(REMOVE)
            if cut > 0:
                # Equal positions mean neither update occurred in this prefix.
                closed = events.rfind(FULL_A, 0, cut)
                opened = events.rfind(OPEN_A, 0, cut)
                if closed > opened:
                    state |= 1
                elif opened > closed:
                    state &= ~1
                closed = events.rfind(FULL_B, 0, cut)
                opened = events.rfind(OPEN_B, 0, cut)
                if closed > opened:
                    state |= 2
                elif opened > closed:
                    state &= ~2
                # The boundary event overwrites the old package phase.
                events = events[cut:]
        for event in events:
            state = table[event][state]
        answers.append(state)
    return tuple(answers)
